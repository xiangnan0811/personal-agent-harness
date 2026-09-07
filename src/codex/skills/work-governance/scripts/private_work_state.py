#!/usr/bin/env python3
"""Maintain minimal private recovery state outside project repositories."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Iterator


SCHEMA_VERSION = 1
RETENTION_DAYS = 7
MAX_RECORDS = 200
MAX_RECORD_BYTES = 32 * 1024
MAX_STORE_BYTES = 2 * 1024 * 1024
STATE_DIR_NAME = "private-work-state"
ACTIVE_STATUSES = {"active", "blocked"}
ALL_STATUSES = {*ACTIVE_STATUSES, "completed"}
ID_PATTERN = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}$")
FIELD_LIMITS = {
    "goal": 500,
    "scope": 1000,
    "next_action": 500,
}
LIST_LIMITS = {
    "decision_refs": (20, 500),
    "evidence": (20, 1000),
    "blockers": (10, 1000),
}


class StateError(RuntimeError):
    """Raised when private state cannot be handled safely."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def format_time(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise StateError(f"Invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise StateError(f"Timestamp must include a timezone: {value!r}")
    return parsed.astimezone(UTC)


def default_state_root() -> Path:
    harness_home = os.environ.get("PERSONAL_AGENT_HARNESS_HOME")
    if harness_home:
        return Path(harness_home).expanduser() / STATE_DIR_NAME
    xdg_state_home = os.environ.get("XDG_STATE_HOME")
    if xdg_state_home:
        return Path(xdg_state_home).expanduser() / "personal-agent-harness" / STATE_DIR_NAME
    return Path.home() / ".local" / "state" / "personal-agent-harness" / STATE_DIR_NAME


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _lexical_absolute(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path.expanduser())))


def _is_reparse_point(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(metadata.st_mode):
        return True
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & reparse_flag)


def _assert_no_reparse_points(path: Path, label: str) -> None:
    absolute = _lexical_absolute(path)
    current = Path(absolute.anchor)
    parts = absolute.parts[1:]
    for index, part in enumerate(parts):
        current /= part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            break
        except OSError as exc:
            raise StateError(f"Cannot inspect {label}: {current}") from exc
        if _is_reparse_point(current):
            raise StateError(f"Refusing reparse-point {label}: {current}")
        if index < len(parts) - 1 and not stat.S_ISDIR(metadata.st_mode):
            raise StateError(f"Non-directory component in {label}: {current}")


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_state_root(state_root: Path, project: Path | None = None) -> Path:
    lexical_root = _lexical_absolute(state_root)
    _assert_no_reparse_points(lexical_root, "private state root")
    root = _resolved(lexical_root)
    if root.exists() and not root.is_dir():
        raise StateError(f"State root is not a normal directory: {root}")
    if project is not None:
        project_root = _resolved(project)
        if not project_root.is_dir():
            raise StateError(f"Project path is not a directory: {project_root}")
        if _is_within(root, project_root):
            raise StateError("Private state root must be outside the project repository")
    existing = root
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    for ancestor in (existing, *existing.parents):
        if (ancestor / ".git").exists():
            raise StateError("Private state root must not be inside a Git repository")
    return root


def project_key(project: Path, state_root: Path | None = None) -> str:
    resolved = _resolved(project)
    if not resolved.is_dir():
        raise StateError(f"Project path is not a directory: {resolved}")
    normalized = os.path.normcase(str(resolved)).replace("\\", "/")
    key = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    if state_root is None:
        return key
    alias_path = state_root / "identity-links.json"
    _assert_no_reparse_points(alias_path, "identity links")
    if not alias_path.exists():
        return key
    import importlib.util
    spec = importlib.util.spec_from_file_location("harness_identity_links", Path(__file__).with_name("identity_links.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        return module.resolve(state_root, key)
    except (ValueError, OSError) as exc:
        raise StateError(f"Cannot resolve project identity: {exc}") from exc


def _validate_text(name: str, value: str, *, limit: int, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise StateError(f"{name} must be text")
    normalized = value.strip()
    if not normalized and not allow_empty:
        raise StateError(f"{name} must not be empty")
    if len(normalized) > limit:
        raise StateError(f"{name} exceeds {limit} characters")
    return normalized


def _validate_list(name: str, values: Iterable[str] | None) -> list[str]:
    maximum_items, maximum_chars = LIST_LIMITS[name]
    normalized = [_validate_text(name, item, limit=maximum_chars) for item in (values or [])]
    if len(normalized) > maximum_items:
        raise StateError(f"{name} exceeds {maximum_items} items")
    if len(normalized) != len(set(normalized)):
        raise StateError(f"{name} contains duplicate items")
    return normalized


def _records_dir(root: Path) -> Path:
    return root / "records"


def _record_path(root: Path, record_id: str) -> Path:
    if not ID_PATTERN.fullmatch(record_id):
        raise StateError(f"Invalid state id: {record_id!r}")
    return _records_dir(root) / f"{record_id}.json"


def _secure_directory(path: Path) -> None:
    _assert_no_reparse_points(path, "private state directory")
    path.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(path, "private state directory")
    try:
        path.chmod(0o700)
    except OSError:
        pass


@contextmanager
def state_lock(root: Path) -> Iterator[None]:
    """Serialize CLI operations without leaving a stale lock after a crash."""
    _secure_directory(root)
    lock_path = root / ".store.lock"
    if lock_path.exists() and (_is_reparse_point(lock_path) or not lock_path.is_file()):
        raise StateError(f"Private state lock is not a normal file: {lock_path}")
    handle = lock_path.open("a+b")
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise StateError("Private state store is busy") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()


def _store_bytes(records: Path) -> int:
    if not records.exists():
        return 0
    if _is_reparse_point(records) or not records.is_dir():
        raise StateError(f"Records path is not a normal directory: {records}")
    total = 0
    for item in records.glob("*.json"):
        if _is_reparse_point(item) or not item.is_file():
            raise StateError(f"Unsafe private state entry: {item}")
        total += item.stat().st_size
    return total


def _atomic_json_write(path: Path, value: dict[str, Any]) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    if len(payload) > MAX_RECORD_BYTES:
        raise StateError(f"Private state record exceeds {MAX_RECORD_BYTES} bytes")
    _assert_no_reparse_points(path, "private state record")
    records = _records_dir(path.parent.parent)
    existing_size = path.stat().st_size if path.exists() else 0
    total_size = _store_bytes(records)
    if total_size - existing_size + len(payload) > MAX_STORE_BYTES:
        raise StateError(f"Private state store exceeds {MAX_STORE_BYTES} bytes")
    _secure_directory(path.parent)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            temporary.chmod(0o600)
        except OSError:
            pass
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _validate_record(value: Any, expected_id: str | None = None) -> dict[str, Any]:
    if (
        not isinstance(value, dict)
        or type(value.get("schema_version")) is not int
        or value["schema_version"] != SCHEMA_VERSION
    ):
        raise StateError("Unsupported private state record")
    record_id = value.get("id")
    if not isinstance(record_id, str) or not ID_PATTERN.fullmatch(record_id):
        raise StateError("Private state record has an invalid id")
    if expected_id is not None and record_id != expected_id:
        raise StateError("Private state filename and id do not match")
    project = value.get("project_key")
    if not isinstance(project, str) or not re.fullmatch(r"[0-9a-f]{24}", project):
        raise StateError("Private state record has an invalid project key")
    status = value.get("status")
    if status not in ALL_STATUSES:
        raise StateError(f"Private state record has an invalid status: {status!r}")
    for name, limit in FIELD_LIMITS.items():
        allow_empty = name == "next_action" and status == "completed"
        _validate_text(name, value.get(name, ""), limit=limit, allow_empty=allow_empty)
    for name in LIST_LIMITS:
        items = value.get(name)
        if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            raise StateError(f"Private state record has an invalid {name} field")
        _validate_list(name, items)
    blockers = value["blockers"]
    if status == "blocked" and not blockers:
        raise StateError("Blocked private state must contain a blocker")
    if status == "active" and blockers:
        raise StateError("Active private state must not contain a blocker")
    for name in ("created_at", "updated_at"):
        if not isinstance(value.get(name), str):
            raise StateError(f"Private state record is missing {name}")
        parse_time(value[name])
    completed_at = value.get("completed_at")
    if status == "completed":
        if not isinstance(completed_at, str):
            raise StateError("Completed private state is missing completed_at")
        parse_time(completed_at)
    elif completed_at is not None:
        raise StateError("Active private state must not have completed_at")
    return value


def load_record(root: Path, record_id: str) -> dict[str, Any]:
    _assert_no_reparse_points(root, "private state root")
    path = _record_path(root, record_id)
    if not path.is_file() or _is_reparse_point(path):
        raise StateError(f"Private state record not found: {record_id}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StateError(f"Cannot read private state record: {record_id}") from exc
    return _validate_record(value, record_id)


def list_records(root: Path, project: Path | None = None) -> list[dict[str, Any]]:
    _assert_no_reparse_points(root, "private state root")
    records = _records_dir(root)
    if not records.exists():
        return []
    if _is_reparse_point(records) or not records.is_dir():
        raise StateError(f"Records path is not a normal directory: {records}")
    expected_project = project_key(project, root) if project is not None else None
    result: list[dict[str, Any]] = []
    for path in sorted(records.glob("*.json")):
        if _is_reparse_point(path) or not path.is_file():
            raise StateError(f"Unsafe private state entry: {path}")
        record = load_record(root, path.stem)
        if expected_project is None or record["project_key"] == expected_project:
            result.append(record)
    return sorted(result, key=lambda item: item["updated_at"], reverse=True)


def prune_completed(root: Path, *, now: datetime | None = None) -> list[str]:
    threshold = (now or utc_now()).astimezone(UTC) - timedelta(days=RETENTION_DAYS)
    removed: list[str] = []
    for record in list_records(root):
        if record["status"] != "completed":
            continue
        completed_at = parse_time(record["completed_at"])
        if completed_at <= threshold:
            _record_path(root, record["id"]).unlink()
            removed.append(record["id"])
    return removed


def create_record(
    root: Path,
    *,
    project: Path,
    goal: str,
    scope: str,
    next_action: str,
    decision_refs: Iterable[str] | None = None,
    evidence: Iterable[str] | None = None,
    blockers: Iterable[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    timestamp = (now or utc_now()).astimezone(UTC)
    normalized_goal = _validate_text("goal", goal, limit=FIELD_LIMITS["goal"])
    normalized_scope = _validate_text("scope", scope, limit=FIELD_LIMITS["scope"])
    matching = next(
        (
            record
            for record in list_records(root, project)
            if record["status"] in ACTIVE_STATUSES
            and record["goal"] == normalized_goal
            and record["scope"] == normalized_scope
        ),
        None,
    )
    if matching is not None:
        raise StateError(f"Matching active private state already exists: {matching['id']}")
    if len(list_records(root)) >= MAX_RECORDS:
        raise StateError(f"Private state store has reached its {MAX_RECORDS}-record limit")
    record_id = f"{timestamp.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    normalized_blockers = _validate_list("blockers", blockers)
    record = {
        "schema_version": SCHEMA_VERSION,
        "id": record_id,
        "project_key": project_key(project, root),
        "goal": normalized_goal,
        "scope": normalized_scope,
        "status": "blocked" if normalized_blockers else "active",
        "decision_refs": _validate_list("decision_refs", decision_refs),
        "next_action": _validate_text("next_action", next_action, limit=FIELD_LIMITS["next_action"]),
        "evidence": _validate_list("evidence", evidence),
        "blockers": normalized_blockers,
        "created_at": format_time(timestamp),
        "updated_at": format_time(timestamp),
        "completed_at": None,
    }
    _validate_record(record)
    _atomic_json_write(_record_path(root, record_id), record)
    return record


def update_record(
    root: Path,
    record_id: str,
    *,
    goal: str | None = None,
    scope: str | None = None,
    status: str | None = None,
    next_action: str | None = None,
    decision_refs: Iterable[str] | None = None,
    evidence: Iterable[str] | None = None,
    blockers: Iterable[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    record = load_record(root, record_id).copy()
    if record["status"] == "completed":
        raise StateError("Completed private state is immutable")
    if goal is not None:
        record["goal"] = _validate_text("goal", goal, limit=FIELD_LIMITS["goal"])
    if scope is not None:
        record["scope"] = _validate_text("scope", scope, limit=FIELD_LIMITS["scope"])
    if next_action is not None:
        record["next_action"] = _validate_text("next_action", next_action, limit=FIELD_LIMITS["next_action"])
    if decision_refs is not None:
        record["decision_refs"] = _validate_list("decision_refs", decision_refs)
    if evidence is not None:
        record["evidence"] = _validate_list("evidence", evidence)
    if blockers is not None:
        record["blockers"] = _validate_list("blockers", blockers)
    if status is not None:
        if status not in ACTIVE_STATUSES:
            raise StateError("Use the complete command to mark private state completed")
        record["status"] = status
    elif blockers is not None:
        record["status"] = "blocked" if record["blockers"] else "active"
    record["updated_at"] = format_time((now or utc_now()).astimezone(UTC))
    _validate_record(record)
    matching = next(
        (
            candidate
            for candidate in list_records(root)
            if candidate["id"] != record_id
            and candidate["status"] in ACTIVE_STATUSES
            and candidate["project_key"] == record["project_key"]
            and candidate["goal"] == record["goal"]
            and candidate["scope"] == record["scope"]
        ),
        None,
    )
    if matching is not None:
        raise StateError(f"Matching active private state already exists: {matching['id']}")
    _atomic_json_write(_record_path(root, record_id), record)
    return record


def complete_record(
    root: Path,
    record_id: str,
    *,
    evidence: Iterable[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    record = load_record(root, record_id).copy()
    if record["status"] == "completed":
        return record
    if evidence is not None:
        record["evidence"] = _validate_list("evidence", evidence)
    if not record["evidence"]:
        raise StateError("Completed private state requires at least one evidence item")
    timestamp = (now or utc_now()).astimezone(UTC)
    record.update(
        {
            "status": "completed",
            "next_action": "",
            "blockers": [],
            "updated_at": format_time(timestamp),
            "completed_at": format_time(timestamp),
        }
    )
    _validate_record(record)
    _atomic_json_write(_record_path(root, record_id), record)
    return record


def current_record(root: Path, project: Path) -> dict[str, Any] | None:
    return next((record for record in list_records(root, project) if record["status"] in ACTIVE_STATUSES), None)


def _add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--state-root", type=Path, default=default_state_root())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="Create one minimal recovery record")
    _add_common_options(create)
    create.add_argument("--project", type=Path, required=True)
    create.add_argument("--goal", required=True)
    create.add_argument("--scope", required=True)
    create.add_argument("--next-action", required=True)
    create.add_argument("--decision-ref", action="append", dest="decision_refs")
    create.add_argument("--evidence", action="append")
    create.add_argument("--blocker", action="append", dest="blockers")

    show = subparsers.add_parser("show", help="Read one record by id")
    _add_common_options(show)
    show.add_argument("id")

    current = subparsers.add_parser("current", help="Read the most recently updated active record for a project")
    _add_common_options(current)
    current.add_argument("--project", type=Path, required=True)

    listing = subparsers.add_parser("list", help="List compact state summaries")
    _add_common_options(listing)
    listing.add_argument("--project", type=Path)

    update = subparsers.add_parser("update", help="Replace selected fields on an active record")
    _add_common_options(update)
    update.add_argument("id")
    update.add_argument("--goal")
    update.add_argument("--scope")
    update.add_argument("--status", choices=sorted(ACTIVE_STATUSES))
    update.add_argument("--next-action")
    update.add_argument("--decision-ref", action="append", dest="decision_refs")
    update.add_argument("--clear-decision-refs", action="store_true")
    update.add_argument("--evidence", action="append")
    update.add_argument("--clear-evidence", action="store_true")
    update.add_argument("--blocker", action="append", dest="blockers")
    update.add_argument("--clear-blockers", action="store_true")

    complete = subparsers.add_parser("complete", help="Complete a record and start its retention period")
    _add_common_options(complete)
    complete.add_argument("id")
    complete.add_argument("--evidence", action="append")

    prune = subparsers.add_parser("prune", help="Delete completed records older than seven days")
    _add_common_options(prune)
    return parser


def _summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": record["id"],
        "status": record["status"],
        "goal": record["goal"],
        "next_action": record["next_action"],
        "updated_at": record["updated_at"],
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    project = getattr(args, "project", None)
    try:
        root = validate_state_root(args.state_root, project)
        with state_lock(root):
            removed = prune_completed(root)
            if args.command == "create":
                result: Any = create_record(
                    root,
                    project=args.project,
                    goal=args.goal,
                    scope=args.scope,
                    next_action=args.next_action,
                    decision_refs=args.decision_refs,
                    evidence=args.evidence,
                    blockers=args.blockers,
                )
            elif args.command == "show":
                result = load_record(root, args.id)
            elif args.command == "current":
                result = current_record(root, args.project)
            elif args.command == "list":
                result = [_summary(record) for record in list_records(root, args.project)]
            elif args.command == "update":
                for clear, values, name in (
                    (args.clear_decision_refs, args.decision_refs, "decision references"),
                    (args.clear_evidence, args.evidence, "evidence"),
                    (args.clear_blockers, args.blockers, "blockers"),
                ):
                    if clear and values:
                        raise StateError(f"Cannot set and clear {name} in the same update")
                if args.clear_decision_refs:
                    args.decision_refs = []
                if args.clear_evidence:
                    args.evidence = []
                if args.clear_blockers:
                    args.blockers = []
                if all(
                    value is None
                    for value in (
                        args.goal,
                        args.scope,
                        args.status,
                        args.next_action,
                        args.decision_refs,
                        args.evidence,
                        args.blockers,
                    )
                ):
                    raise StateError("update requires at least one field")
                result = update_record(
                    root,
                    args.id,
                    goal=args.goal,
                    scope=args.scope,
                    status=args.status,
                    next_action=args.next_action,
                    decision_refs=args.decision_refs,
                    evidence=args.evidence,
                    blockers=args.blockers,
                )
            elif args.command == "complete":
                result = complete_record(root, args.id, evidence=args.evidence)
            else:
                result = {"removed": removed}
        print(json.dumps({"result": result, "pruned": removed}, ensure_ascii=False, indent=2))
        return 0
    except StateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
