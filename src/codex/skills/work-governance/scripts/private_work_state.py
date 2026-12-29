#!/usr/bin/env python3
"""Maintain minimal untracked, project-local private recovery state."""

from __future__ import annotations

import argparse
import errno
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import tempfile
import time
import uuid
from contextlib import ExitStack, contextmanager, nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Iterator


SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
MAX_RECORDS = 200
MAX_RECORD_BYTES = 32 * 1024
MAX_STORE_BYTES = 2 * 1024 * 1024
STATE_DIR_NAME = Path(".tmp/handoffs")
ACTIVE_STATUSES = {"active", "blocked"}
TERMINAL_STATUSES = {"completed", "cancelled"}
ALL_STATUSES = {*ACTIVE_STATUSES, *TERMINAL_STATUSES}
READ_ONLY_COMMANDS = frozenset({"show", "current", "list"})
# A read retries this many times before reporting that the store kept changing.
READ_ATTEMPTS = 3
# Short backoff so a concurrent commit can finish between attempts.
READ_BACKOFF_SECONDS = 0.005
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


_IDENTITY_MODULE = None


def _repo_identity():
    global _IDENTITY_MODULE
    if _IDENTITY_MODULE is None:
        spec = importlib.util.spec_from_file_location(
            "harness_repo_identity", Path(__file__).with_name("repo_identity.py")
        )
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        _IDENTITY_MODULE = module
    return _IDENTITY_MODULE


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


def default_state_root(project: Path) -> Path:
    return inspect_workspace(project).git_root / STATE_DIR_NAME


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
    try:
        containing = _repo_identity().git_toplevel(root)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc
    if containing is not None:
        if root == containing or _is_within(root, containing / ".git"):
            raise StateError("State root must not be the checkout root or its Git metadata")
        inspect_workspace(containing)
    if project is not None:
        _assert_no_reparse_points(project, "project path")
        identity = inspect_workspace(project)
        project_root = _resolved(project)
        if root == identity.git_root or _is_within(root, identity.git_root / ".git"):
            raise StateError("State root must not be the checkout root or its Git metadata")
        if _is_within(project_root, root):
            raise StateError("State root must not be an ancestor of the project")
    return root


def assert_writable_state_root(root: Path, project: Path | None = None) -> None:
    validated = validate_state_root(root, project)
    try:
        _repo_identity().assert_ignored_untracked(validated)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc


def _check_private_files(*paths: Path) -> None:
    try:
        for path in paths:
            _repo_identity().assert_ignored_file(path)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc


def _readable_state_root(root: Path, project: Path | None = None) -> Path:
    validated = validate_state_root(root, project)
    if validated.exists():
        assert_writable_state_root(validated, project)
    return validated


def inspect_workspace(project: Path):
    _assert_no_reparse_points(project, "project path")
    resolved = _resolved(project)
    if not resolved.is_dir():
        raise StateError(f"Project path is not a directory: {resolved}")
    try:
        return _repo_identity().inspect_workspace(resolved)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc


def project_key(project: Path, state_root: Path | None = None) -> str:
    identity = inspect_workspace(project)
    if state_root is None:
        return identity.repo_key
    try:
        return _repo_identity().resolve_key(state_root, identity.repo_key)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc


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


def export_handoff(project: Path, payload: bytes) -> dict[str, str]:
    """Publish validated handoff bytes once in checkout-local private storage."""
    if not payload:
        raise StateError("Handoff input must not be empty")
    if len(payload) > MAX_RECORD_BYTES:
        raise StateError(f"Handoff input exceeds {MAX_RECORD_BYTES} bytes")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StateError("Handoff input must be valid UTF-8") from exc
    if not text.lstrip("\ufeff").strip() or "\x00" in text:
        raise StateError("Handoff input requires nonempty Markdown text without NUL")

    root = _checkout_store(project)
    assert_writable_state_root(root, project)
    handoff_id = uuid.uuid4().hex
    path = root / f"{handoff_id}.md"
    _check_private_files(path)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    try:
        # Once O_EXCL creates the entry, rmdir cannot retire its parent. If an
        # empty store retired between mkdir and open, publish in its successor.
        for attempt in range(2):
            root.mkdir(mode=0o700, parents=True, exist_ok=True)
            _assert_no_reparse_points(root, "handoff directory")
            try:
                fd = os.open(path, flags, 0o600)
                break
            except FileNotFoundError:
                if attempt:
                    raise
                assert_writable_state_root(_checkout_store(project), project)
    except FileExistsError as exc:
        raise StateError(f"Handoff already exists: {path}") from exc
    except OSError as exc:
        raise StateError(f"Cannot create handoff {path}: {exc}") from exc

    owned_identity = None
    failure = None
    try:
        metadata = os.fstat(fd)
        owned_identity = (metadata.st_dev, metadata.st_ino)
        remaining = memoryview(payload)
        while remaining:
            written = os.write(fd, remaining)
            if written <= 0:
                raise OSError("Handoff write made no progress")
            remaining = remaining[written:]
    except OSError as exc:
        failure = exc
    try:
        os.close(fd)
    except OSError as exc:
        if failure is None:
            failure = exc
    if failure is not None:
        removed = False
        try:
            current = path.lstat()
            if (owned_identity is not None and owned_identity[1] != 0
                    and stat.S_ISREG(current.st_mode)
                    and (current.st_dev, current.st_ino) == owned_identity):
                path.unlink()
                removed = True
        except OSError:
            pass
        suffix = "partial file removed" if removed else f"file may be partial at {path}"
        raise StateError(f"Cannot write handoff {path}: {failure}; {suffix}") from failure
    return {"id": handoff_id, "path": str(path)}


def _remove_empty(path: Path) -> None:
    try:
        path.rmdir()
    except OSError as exc:
        if exc.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST):
            raise


@contextmanager
def _store_mutex(root: Path) -> Iterator[None]:
    # A directory lock leaves no sentinel in a new POSIX checkout. A contender
    # which opened the directory before retirement must not write via a new path.
    if os.name == "posix" and root.parts[-2:] == STATE_DIR_NAME.parts:
        import fcntl

        descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise StateError("Private state store is busy") from exc
            if not os.path.samestat(os.fstat(descriptor), root.lstat()):
                raise StateError("Private state directory changed during lock acquisition")
            if not os.path.lexists(root / ".store.lock"):
                yield
                return
            with _file_mutex(root):
                yield
        finally:
            os.close(descriptor)
    else:
        with _file_mutex(root):
            yield


@contextmanager
def _file_mutex(root: Path) -> Iterator[None]:
    # On Windows tidy may remove an empty store immediately before the first
    # sentinel is opened. Retry acquisition only, never replay the caller's work.
    with ExitStack() as stack:
        for attempt in range(2):
            try:
                stack.enter_context(_repo_identity().process_lock(
                    root, error_type=StateError, busy_message="Private state store is busy", label="private state"
                ))
                break
            except FileNotFoundError:
                if attempt or root.parts[-2:] != STATE_DIR_NAME.parts:
                    raise
                assert_writable_state_root(root)
                _secure_directory(root)
        yield


@contextmanager
def state_lock(root: Path, *, recover: bool = True) -> Iterator[None]:
    """Serialize CLI operations without leaving a stale lock after a crash."""
    root = validate_state_root(root)
    assert_writable_state_root(root)
    _secure_directory(root)
    with _store_mutex(root):
        _check_layout(root)
        if recover:
            _finish_pending_writes(root)
        yield


def _check_layout(root: Path, *, legacy: bool = False) -> None:
    """Never recover staged data through a linked directory or a nested checkout."""
    names = ("records", "extensions", "staging") + (("handoffs",) if legacy else ())
    for name in names:
        folder = root / name
        if _is_reparse_point(folder) or (folder.exists() and not folder.is_dir()):
            raise StateError(f"Unsafe recovery directory: {folder}")
        if not folder.exists():
            continue
        if os.path.lexists(folder / ".git"):
            raise StateError(f"Recovery crosses a Git boundary: {folder}")
        for item in folder.iterdir():
            if _is_reparse_point(item):
                raise StateError(f"Unsafe recovery entry: {item}")
            if name == "staging" and item.suffix in {".commit", ".ext", ".core", ".retire"} and not item.is_file():
                raise StateError(f"Invalid staged file: {item}")


def _has_state(root: Path) -> bool:
    return (os.path.lexists(root / "identity-links.json") or bool(_unfinished_writes(root))
            or any((root / "records").glob("*.json")) or any((root / "extensions").glob("*.json")))


def _merge_records(old: Path, root: Path) -> None:
    """Both stores are locked. Publish extensions first and retire cores first."""
    links = _repo_identity().load_identity_links()
    current = links.read_links(root)
    previous = links.read_links(old)
    merged = current | previous
    if (any(merged[key] != value for key, value in current.items())
            or merged.keys() & set(merged.values()) or len(merged) > links.MAX_LINKS):
        raise StateError(f"Conflicting or excessive identity links in {old} and {root}")
    sources = sorted((old / "records").glob("*.json"))
    names = {p.name for p in sources} | {p.name for p in (root / "records").glob("*.json")}
    if len(names) > MAX_RECORDS:
        raise StateError("Merged recovery exceeds record limit")
    transfers = []
    for source in sources:
        if not ID_PATTERN.fullmatch(source.stem) or not source.is_file():
            raise StateError(f"Unrecognized legacy record: {source}")
        core = root / "records" / source.name
        ext = _extension_path(old, source.stem)
        dest_ext = _extension_path(root, source.stem)
        if core.exists() and ext.exists() != dest_ext.exists():
            raise StateError(f"Conflicting record pair: {source} and {core}")
        if not core.exists() and dest_ext.exists() and not (ext.exists() and ext.samefile(dest_ext)):
            raise StateError(f"Unrelated destination extension: {dest_ext}")
        if ext.exists():
            transfers.append((ext, dest_ext))
        transfers.append((source, core))
    _check_store_budget(root, [(dst, src.stat().st_size) for src, dst in transfers])
    for src, dst in transfers:
        _check_private_files(dst)
        if dst.exists() and (not dst.is_file() or src.read_bytes() != dst.read_bytes()):
            raise StateError(f"Conflicting recovery data: {src} and {dst}")
    for source in sources:
        load_record(old, source.stem, persist=False)
    # Recovery after interruption between removal of the old core and extension.
    leftovers = []
    for ext in (old / "extensions").glob("*.json"):
        if not (old / "records" / ext.name).exists():
            dest = root / "extensions" / ext.name
            if (ID_PATTERN.fullmatch(ext.stem) and (root / "records" / ext.name).is_file()
                    and dest.is_file() and ext.is_file() and ext.read_bytes() == dest.read_bytes()):
                _check_private_files(root / "records" / ext.name, dest)
                leftovers.append(ext)
            else:
                raise StateError(f"Unpaired legacy extension: {ext}")
    for src, dst in transfers:
        if not dst.exists():
            _secure_directory(dst.parent)
            os.link(src, dst)
    if merged != current:
        _write_json_payload(root / "identity-links.json", json.dumps(merged, sort_keys=True).encode())
    if links.read_links(root) != merged:
        raise StateError("Cannot verify migrated identity links")
    for src, dst in reversed(transfers):
        if not src.samefile(dst) and src.read_bytes() != dst.read_bytes():
            raise StateError(f"Changed during migration: {src}")
        src.unlink()
    for ext in leftovers:
        ext.unlink()
    (old / "identity-links.json").unlink(missing_ok=True)


def _move_snapshots(old: Path, root: Path) -> None:
    for source in (old / "handoffs").glob("*.md"):
        if not source.is_file() or not (ID_PATTERN.fullmatch(source.stem) or re.fullmatch("[0-9a-f]{32}", source.stem)):
            continue
        dest = root / source.name
        alternate = root / f"legacy-{source.name}"
        # A previous attempt can have linked the alternate before the original
        # collision disappeared. Only inode identity proves publication.
        if _is_reparse_point(alternate) or _is_reparse_point(dest):
            raise StateError(f"Unsafe handoff destination for {source}")
        if alternate.exists() and source.samefile(alternate):
            dest = alternate
        elif dest.exists() and not source.samefile(dest):
            if not dest.is_file() or alternate.exists():
                raise StateError(f"Legacy handoff conflict: {source} and {dest}")
            dest = alternate
        _check_private_files(dest)
        if not os.path.lexists(dest):
            os.link(source, dest)
        if not source.samefile(dest):
            raise StateError(f"Cannot verify migrated handoff: {source}")
        print(f"Migrated handoff: {source} -> {dest}", file=sys.stderr)
        source.unlink()


def _checkout_store(project: Path) -> Path:
    identity = inspect_workspace(project)
    root = validate_state_root(identity.git_root / STATE_DIR_NAME, project)
    expected = None if identity.identity_kind == "local_path" else identity.git_root
    try:
        if _repo_identity().git_toplevel(root) != expected:
            raise StateError(f"Recovery crosses a Git boundary: {root}")
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc
    return root


def tidy_store(project: Path) -> None:
    """Retire only an empty default store. Never detach an active writer's lock."""
    root = _checkout_store(project)
    if not root.exists():
        return
    assert_writable_state_root(root, project)
    if os.name != "posix" and not os.path.lexists(root / ".store.lock"):
        _remove_empty(root)
        return
    with _store_mutex(root):
        _check_layout(root)
        for folder in ("records", "extensions", "staging"):
            _remove_empty(root / folder)
        _remove_empty(root)


def prepare_default_store(project: Path, *, read_only: bool = False, warn: bool = True) -> Path:
    """Resolve only this checkout's predecessor. Never scan other clones or tool homes."""
    root = _checkout_store(project)
    old = root.parent.parent / ".agent-state"
    _assert_no_reparse_points(old, "legacy state root")
    if not old.exists() or (old.is_dir() and {p.name for p in old.iterdir()} == {".store.lock"}):
        return root
    if not old.is_dir() or os.path.lexists(old / ".git"):
        raise StateError(f"Unsafe legacy recovery directory: {old}")
    if root.exists():
        assert_writable_state_root(root, project)
        _check_layout(root)
    assert_writable_state_root(old, project)
    _check_layout(old, legacy=True)
    records = _has_state(old)
    snapshots = any((old / "handoffs").glob("*.md"))
    if read_only:
        if warn and (records or snapshots):
            print(f"Legacy recovery at {old}; prepare on authorized access", file=sys.stderr)
        if records:
            if _has_state(root):
                raise StateError("Mixed recovery stores: prepare before selecting a record")
            return old
        return root
    if records or snapshots:
        assert_writable_state_root(root, project)
        with state_lock(root):
            if records or os.path.lexists(old / ".store.lock"):
                with _file_mutex(old):
                    _check_layout(old, legacy=True)
                    _finish_pending_writes(old)
                    _merge_records(old, root)
                    for name in ("records", "extensions", "staging"):
                        _remove_empty(old / name)
                    _move_snapshots(old, root)
            else:
                _move_snapshots(old, root)
    _remove_empty(old / "handoffs")
    _remove_empty(old)
    if old.exists():
        remaining = [p.name for p in old.iterdir()]
        if remaining != [".store.lock"] or records or snapshots:
            print(f"Retained legacy entries in {old}: {', '.join(remaining)}", file=sys.stderr)
    return root


def _store_bytes(root: Path) -> int:
    total = 0
    for name in ("records", "extensions"):
        folder = root / name
        if not folder.exists():
            continue
        if _is_reparse_point(folder) or not folder.is_dir():
            raise StateError(f"Records path is not a normal directory: {folder}")
        for item in folder.glob("*.json"):
            if _is_reparse_point(item) or not item.is_file():
                raise StateError(f"Unsafe private state entry: {item}")
            total += item.stat().st_size
    return total


def _encode_json(value: dict[str, Any]) -> bytes:
    payload = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    if len(payload) > MAX_RECORD_BYTES:
        raise StateError(f"Private state record exceeds {MAX_RECORD_BYTES} bytes")
    return payload


def _published_bytes(root: Path, path: Path) -> int:
    """Bytes a path contributes to the published store today.

    Staging files live outside `records/` and `extensions/`, so `_store_bytes`
    never counted them and they contribute nothing here.
    """
    if path.parent not in {_records_dir(root), root / "extensions"}:
        return 0
    if _is_reparse_point(path) or not path.is_file():
        return 0
    return path.stat().st_size


def _check_store_budget(root: Path, planned: Iterable[tuple[Path, int]]) -> None:
    """Reject writes exceeding a complete record or the published store budget.

    One projection covers the whole write: every replaced published file is
    deducted and every new file is added before anything is staged. Measuring
    staged halves separately would let two individually acceptable writes exceed
    the limit together, and charging a staging path would reject an update that
    actually shrinks the store.
    """
    projected = _store_bytes(root)
    record_sizes: dict[str, int] = {}
    for path, size in planned:
        delta = size - _published_bytes(root, path)
        projected += delta
        if path.parent in {_records_dir(root), root / "extensions"}:
            record_id = path.stem
            if record_id not in record_sizes:
                record_sizes[record_id] = (
                    _published_bytes(root, _record_path(root, record_id))
                    + _published_bytes(root, _extension_path(root, record_id))
                )
            record_sizes[record_id] += delta
    if any(size > MAX_RECORD_BYTES for size in record_sizes.values()):
        raise StateError(f"Private state record exceeds {MAX_RECORD_BYTES} bytes")
    if projected > MAX_STORE_BYTES:
        raise StateError(f"Private state store exceeds {MAX_STORE_BYTES} bytes")


def _write_json_payload(path: Path, payload: bytes) -> None:
    _assert_no_reparse_points(path, "private state record")
    _check_private_files(path)
    _secure_directory(path.parent)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            _check_private_files(temporary)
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


def _atomic_json_write(path: Path, value: dict[str, Any]) -> None:
    payload = _encode_json(value)
    store_root = path.parent.parent
    _check_store_budget(store_root, [(path, len(payload))])
    _write_json_payload(path, payload)


def _validate_record(value: Any, expected_id: str | None = None) -> dict[str, Any]:
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise StateError("Unsupported private state record")
    schema = value["schema_version"]
    if schema not in {LEGACY_SCHEMA_VERSION, SCHEMA_VERSION}:
        raise StateError("Unsupported private state record")
    record = dict(value)
    if schema == LEGACY_SCHEMA_VERSION:
        record.setdefault("repo_key", record.get("project_key"))
        record.setdefault("workspace_key", record.get("project_key"))
        record.setdefault("workspace_rel", "")
        record.setdefault("revision", 1)
        record.setdefault("cancelled_at", None)
    record_id = record.get("id")
    if not isinstance(record_id, str) or not ID_PATTERN.fullmatch(record_id):
        raise StateError("Private state record has an invalid id")
    if expected_id is not None and record_id != expected_id:
        raise StateError("Private state filename and id do not match")
    project = record.get("project_key")
    if not isinstance(project, str) or not re.fullmatch(r"[0-9a-f]{24}", project):
        raise StateError("Private state record has an invalid project key")
    for field in ("repo_key", "workspace_key"):
        item = record.get(field)
        if not isinstance(item, str) or not re.fullmatch(r"[0-9a-f]{24}", item):
            raise StateError(f"Private state record has an invalid {field}")
    workspace_rel = record.get("workspace_rel", "")
    if not isinstance(workspace_rel, str) or len(workspace_rel) > 300:
        raise StateError("Private state record has an invalid workspace_rel")
    revision = record.get("revision", 1)
    if type(revision) is not int or revision < 1:
        raise StateError("Private state record has an invalid revision")
    record["revision"] = revision
    status = record.get("status")
    if not isinstance(status, str) or status not in ALL_STATUSES:
        raise StateError(f"Private state record has an invalid status: {status!r}")
    for name, limit in FIELD_LIMITS.items():
        allow_empty = name == "next_action" and status in TERMINAL_STATUSES
        _validate_text(name, record.get(name, ""), limit=limit, allow_empty=allow_empty)
    for name in LIST_LIMITS:
        items = record.get(name)
        if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            raise StateError(f"Private state record has an invalid {name} field")
        _validate_list(name, items)
    blockers = record["blockers"]
    if status == "blocked" and not blockers:
        raise StateError("Blocked private state must contain a blocker")
    if status == "active" and blockers:
        raise StateError("Active private state must not contain a blocker")
    for name in ("created_at", "updated_at"):
        if not isinstance(record.get(name), str):
            raise StateError(f"Private state record is missing {name}")
        parse_time(record[name])
    completed_at = record.get("completed_at")
    cancelled_at = record.get("cancelled_at")
    if status == "completed":
        if not isinstance(completed_at, str):
            raise StateError("Completed private state is missing completed_at")
        parse_time(completed_at)
        if cancelled_at is not None:
            raise StateError("Completed private state must not have cancelled_at")
    elif status == "cancelled":
        if not isinstance(cancelled_at, str):
            raise StateError("Cancelled private state is missing cancelled_at")
        parse_time(cancelled_at)
        if completed_at is not None:
            raise StateError("Cancelled private state must not have completed_at")
    else:
        if completed_at is not None:
            raise StateError("Active private state must not have completed_at")
        if cancelled_at is not None:
            raise StateError("Active private state must not have cancelled_at")
        record["cancelled_at"] = None
    return record


def _extension_path(root: Path, record_id: str) -> Path:
    return root / "extensions" / f"{record_id}.json"


def _schema1_projection(record: dict[str, Any]) -> dict[str, Any]:
    status = record["status"]
    blockers = list(record["blockers"])
    next_action = record["next_action"]
    completed_at = record.get("completed_at")
    if status == "cancelled":
        status = "blocked"
        if not blockers:
            blockers = ["cancelled"]
        if not next_action:
            next_action = "cancelled"
        completed_at = None
    return {
        "schema_version": 1,
        "id": record["id"],
        "project_key": record["project_key"],
        "goal": record["goal"],
        "scope": record["scope"],
        "status": status,
        "decision_refs": record["decision_refs"],
        "next_action": next_action,
        "evidence": record["evidence"],
        "blockers": blockers,
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
        "completed_at": completed_at,
    }


def _staging_dir(root: Path) -> Path:
    return root / "staging"


def _unfinished_writes(root: Path) -> list[Path]:
    """Report commit markers from an interrupted write without repairing them."""
    staging = _staging_dir(root)
    if not staging.exists() or _is_reparse_point(staging) or not staging.is_dir():
        return []
    return sorted([*staging.glob("*.commit"), *staging.glob("*.retire")])


def _finish_retirement(root: Path, marker: Path) -> None:
    core = _record_path(root, marker.stem)
    extension = _extension_path(root, marker.stem)
    if core.exists():
        # Reading with load_record would treat our own marker as an active writer.
        value, extra = _read_record_files(root, marker.stem)
        if extra is not None:
            value, _ = _reconcile_snapshot(value, extra, stable=True)
        record = _validate_record(value, marker.stem)
        if (record["status"] not in TERMINAL_STATUSES
                or str(record["revision"]) != marker.read_text(encoding="utf-8")):
            raise StateError(f"Changed record during retirement: {core}")
        core.unlink()
    extension.unlink(missing_ok=True)
    marker.unlink()


def _finish_pending_writes(root: Path) -> None:
    staging = _staging_dir(root)
    if not staging.exists():
        return
    for marker in staging.glob("*.retire"):
        if marker.with_suffix(".commit").exists():
            raise StateError(f"Conflicting staged operations for {marker.stem}")
        _finish_retirement(root, marker)
    for commit in list(staging.glob("*.commit")):
        record_id = commit.stem
        if not ID_PATTERN.fullmatch(record_id):
            continue
        core_tmp = staging / f"{record_id}.core"
        ext_tmp = staging / f"{record_id}.ext"
        _check_private_files(_extension_path(root, record_id), _record_path(root, record_id))
        if ext_tmp.is_file():
            os.replace(ext_tmp, _extension_path(root, record_id))
        if core_tmp.is_file():
            os.replace(core_tmp, _record_path(root, record_id))
        commit.unlink(missing_ok=True)
        core_tmp.unlink(missing_ok=True)
        ext_tmp.unlink(missing_ok=True)


def _write_full_record(root: Path, record: dict[str, Any]) -> None:
    root = validate_state_root(root)
    assert_writable_state_root(root)
    record = _validate_record(record)
    core = _schema1_projection(record)
    extra = {
        "schema_version": 2,
        "id": record["id"],
        "repo_key": record["repo_key"],
        "workspace_key": record["workspace_key"],
        "workspace_rel": record["workspace_rel"],
        "revision": record["revision"],
        "status": record["status"],
        "cancelled_at": record.get("cancelled_at"),
        "updated_at": record["updated_at"],
        "core_digest": _core_digest(core),
    }
    staging = _staging_dir(root)
    _secure_directory(staging)
    _secure_directory(_records_dir(root))
    _secure_directory(root / "extensions")
    record_id = record["id"]
    core_tmp = staging / f"{record_id}.core"
    ext_tmp = staging / f"{record_id}.ext"
    commit = staging / f"{record_id}.commit"
    core_payload = _encode_json(core)
    ext_payload = _encode_json(extra)
    # Both halves publish together, so they are measured as one record.
    _check_store_budget(
        root,
        [
            (_record_path(root, record_id), len(core_payload)),
            (_extension_path(root, record_id), len(ext_payload)),
        ],
    )
    _check_private_files(_record_path(root, record_id), _extension_path(root, record_id), commit)
    _write_json_payload(core_tmp, core_payload)
    _write_json_payload(ext_tmp, ext_payload)
    commit.write_text("1", encoding="utf-8")
    os.replace(ext_tmp, _extension_path(root, record_id))
    os.replace(core_tmp, _record_path(root, record_id))
    commit.unlink(missing_ok=True)


def _core_digest(core: dict[str, Any]) -> str:
    """Bind an extension to the exact core content it was written with."""
    payload = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _core_observation_payload(core: dict[str, Any]) -> str:
    return json.dumps(
        {
            "updated_at": core.get("updated_at"),
            "status": core.get("status"),
            "next_action": core.get("next_action"),
            "goal": core.get("goal"),
            "scope": core.get("scope"),
            "blockers": core.get("blockers"),
            "evidence": core.get("evidence"),
            "completed_at": core.get("completed_at"),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _observation_revision(extra_revision: object, core: dict[str, Any]) -> int:
    base = extra_revision + 1 if type(extra_revision) is int and extra_revision >= 1 else 2
    digest = hashlib.sha256(_core_observation_payload(core).encode("utf-8")).hexdigest()
    mix = int(digest[:8], 16) or 1
    return base + mix


def _persist_observation(root: Path, record: dict[str, Any], *, core_digest: str | None = None) -> None:
    """Rewrite the extension so it matches this record.

    `core_digest` must be the digest of the core as it exists on disk: the
    reconciled record can differ from that core, and binding the projection
    instead would leave a repaired extension permanently unmatchable.
    """
    extra = {
        "schema_version": 2,
        "id": record["id"],
        "repo_key": record["repo_key"],
        "workspace_key": record["workspace_key"],
        "workspace_rel": record["workspace_rel"],
        "revision": record["revision"],
        "status": record["status"],
        "cancelled_at": record.get("cancelled_at"),
        "updated_at": record["updated_at"],
        "core_digest": core_digest if core_digest is not None
        else _core_digest(_schema1_projection(record)),
    }
    try:
        _atomic_json_write(_extension_path(root, record["id"]), extra)
    except (OSError, StateError):
        return


def _read_record_files(root: Path, record_id: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Read the core record and its optional extension as one candidate snapshot."""
    path = _record_path(root, record_id)
    if not path.is_file() or _is_reparse_point(path):
        raise StateError(f"Private state record not found: {record_id}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StateError(f"Cannot read private state record: {record_id}") from exc
    if not isinstance(value, dict):
        raise StateError(f"Private state record must be a JSON object: {record_id}")
    extension_path = _extension_path(root, record_id)
    _assert_no_reparse_points(extension_path, "private state extension")
    try:
        metadata = extension_path.lstat()
    except FileNotFoundError:
        return value, None
    except OSError as exc:
        raise StateError(f"Cannot inspect private state extension: {record_id}") from exc
    if not stat.S_ISREG(metadata.st_mode):
        raise StateError(f"Invalid private state extension: {record_id}")
    try:
        extra = json.loads(extension_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StateError(f"Cannot read private state extension: {record_id}") from exc
    if not isinstance(extra, dict):
        raise StateError(f"Private state extension must be a JSON object: {record_id}")
    if (extra.get("id") != record_id or type(extra.get("schema_version")) is not int
            or extra["schema_version"] != SCHEMA_VERSION
            or not isinstance(extra.get("status"), str) or extra["status"] not in ALL_STATUSES
            or type(extra.get("revision")) is not int or extra["revision"] < 1
            or ("core_digest" in extra and (not isinstance(extra["core_digest"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", extra["core_digest"])))):
        raise StateError(f"Invalid private state extension: {record_id}")
    if "updated_at" in extra:
        try:
            if not isinstance(extra["updated_at"], str):
                raise StateError("Expected timestamp text")
            parse_time(extra["updated_at"])
        except StateError as exc:
            raise StateError(f"Invalid private state extension timestamp: {record_id}") from exc
    return value, extra


def _reconcile_snapshot(value: dict[str, Any], extra: dict[str, Any], *,
                        stable: bool) -> tuple[dict[str, Any], bool]:
    """Merge an extension into its core record.

    Returns the merged value and whether the pair disagrees the way a schema 1
    file written by an older helper can disagree with a newer extension.
    """
    # The digest is computed from the core exactly as stored, before any
    # extension-only field is merged into it.
    declared = extra.get("core_digest")
    witnessed = isinstance(declared, str)
    digest_matches = witnessed and declared == _core_digest(value)
    timestamp_matches = (extra.get("updated_at") == value.get("updated_at")
                         or (extra.get("updated_at") is None and extra.get("status") == value.get("status")))
    for field in ("repo_key", "workspace_key", "workspace_rel"):
        if field in extra:
            value[field] = extra[field]
    if digest_matches or (not witnessed and timestamp_matches):
        for field in ("revision", "status", "cancelled_at"):
            if field in extra:
                value[field] = extra[field]
        return value, False
    if not stable:
        return value, True
    if extra["status"] == "cancelled" and value.get("status") != "completed":
        # The blocked projection alone cannot prove that an older helper resumed work.
        cancelled = extra.get("cancelled_at")
        updated = value.get("updated_at")
        if (not isinstance(cancelled, str) or not isinstance(updated, str)
                or parse_time(updated) <= parse_time(cancelled)):
            raise StateError("Cancelled extension conflicts with its core; inspect the record")
    value["revision"] = _observation_revision(extra.get("revision", 1), value)
    if value.get("status") != "cancelled":
        value["cancelled_at"] = None
    return value, True


def load_record(root: Path, record_id: str, *, persist: bool = True) -> dict[str, Any]:
    """Read one record from a snapshot whose consistency is witnessed.

    The core file and its extension are separate, and a writer replaces them one
    at a time while its `.commit` marker exists. A read therefore checks that
    marker immediately before and after the pair, and treats an inconsistent pair
    as a legacy schema 1 record only when no write was in flight and the same
    pair was read twice. A newer extension also carries a digest of the core it
    was written with, which detects a mixed pair directly instead of inferring it
    from a possibly equal timestamp. `persist=False` keeps a read-only caller
    from writing the legacy reconciliation.
    """
    root = _readable_state_root(root)
    previous: str | None = None
    for attempt in range(READ_ATTEMPTS):
        in_flight = bool(_unfinished_writes(root))
        value, extra = _read_record_files(root, record_id)
        in_flight = in_flight or bool(_unfinished_writes(root))
        if not in_flight:
            if extra is None:
                return _validate_record(value, record_id)
            signature = json.dumps([value, extra], sort_keys=True, ensure_ascii=False)
            on_disk_digest = _core_digest(value)
            stable = signature == previous
            merged, legacy_mismatch = _reconcile_snapshot(value, extra, stable=stable)
            if not legacy_mismatch:
                return _validate_record(merged, record_id)
            if stable:
                record = _validate_record(merged, record_id)
                if persist:
                    _persist_observation(root, record, core_digest=on_disk_digest)
                return record
            previous = signature
        if attempt + 1 < READ_ATTEMPTS:
            time.sleep(READ_BACKOFF_SECONDS)
    if _unfinished_writes(root):
        raise StateError(
            "Private state has an unfinished write from a concurrent or interrupted "
            "operation; retry shortly, or run a mutating command (create, update, "
            "complete, cancel, or prune) to complete recovery"
        )
    raise StateError(f"Private state kept changing while reading {record_id}; retry the command")


def list_records(root: Path, project: Path | None = None, *, persist: bool = True) -> list[dict[str, Any]]:
    root = _readable_state_root(root, project)
    records = _records_dir(root)
    if not records.exists():
        return []
    if _is_reparse_point(records) or not records.is_dir():
        raise StateError(f"Records path is not a normal directory: {records}")
    keys: set[str] | None = None
    if project is not None:
        identity = inspect_workspace(project)
        keys = set(_repo_identity().lookup_keys(root, identity, include_remote=False))
        keys.add(project_key(project, root))
    result: list[dict[str, Any]] = []
    for path in sorted(records.glob("*.json")):
        if _is_reparse_point(path) or not path.is_file():
            raise StateError(f"Unsafe private state entry: {path}")
        record = load_record(root, path.stem, persist=persist)
        if keys is None or record["project_key"] in keys or record.get("repo_key") in keys:
            result.append(record)
    return sorted(result, key=lambda item: item["updated_at"], reverse=True)


def _check_legacy_retirement(root: Path, record_id: str) -> None:
    # prepare holds this same lock until it retires both legacy names.
    old = root.parent.parent / ".agent-state"
    for source in (_record_path(old, record_id), _extension_path(old, record_id)):
        _assert_no_reparse_points(source.parent, "legacy state directory")
        try:
            source.lstat()
        except FileNotFoundError:
            continue
        raise StateError(f"Legacy recovery remains for {record_id}; run prepare before pruning")


def prune_completed(root: Path, *, record_id: str | None = None,
                    expected_revision: int | None = None) -> list[str]:
    """Caller holds the store lock and establishes that retention is no longer needed."""
    root = validate_state_root(root)
    assert_writable_state_root(root)
    if record_id is None and expected_revision is None:
        # Reconcile legacy observations without expiring unrelated work.
        list_records(root)
        return []
    if record_id is None or expected_revision is None:
        raise StateError("Targeted prune requires both --id and --expected-revision")
    if root.parts[-2:] == STATE_DIR_NAME.parts:
        try:
            checkout = _repo_identity().git_toplevel(root)
        except _repo_identity().IdentityError as exc:
            raise StateError(str(exc)) from exc
        if checkout is None or root == checkout / STATE_DIR_NAME:
            _check_legacy_retirement(root, record_id)
    marker = _staging_dir(root) / _record_path(root, record_id).with_suffix(".retire").name
    pending = _unfinished_writes(root)
    if pending:
        if pending != [marker] or marker.read_text(encoding="utf-8") != str(expected_revision):
            raise StateError("Unfinished operation does not match the requested retirement")
    else:
        record = load_record(root, record_id, persist=False)
        if record["status"] not in TERMINAL_STATUSES:
            raise StateError("Cannot prune unfinished work")
        if record["revision"] != expected_revision:
            raise StateError("revision conflict: inspect the terminal record before pruning")
        _write_json_payload(marker, str(expected_revision).encode())
    _finish_retirement(root, marker)
    for directory in (_records_dir(root), root / "extensions", _staging_dir(root)):
        _remove_empty(directory)
    if root.parts[-2:] == STATE_DIR_NAME.parts:
        _remove_empty(root)
    return [record_id]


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
    root = validate_state_root(root, project)
    assert_writable_state_root(root, project)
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
    identity = inspect_workspace(project)
    merged_evidence = list(evidence or [])
    for item in _repo_identity().compact_baseline(project):
        if item not in merged_evidence:
            merged_evidence.append(item)
    record = {
        "schema_version": SCHEMA_VERSION,
        "id": record_id,
        "project_key": project_key(project, root),
        "repo_key": identity.repo_key,
        "workspace_key": identity.workspace_key,
        "workspace_rel": identity.workspace_rel,
        "revision": 1,
        "goal": normalized_goal,
        "scope": normalized_scope,
        "status": "blocked" if normalized_blockers else "active",
        "decision_refs": _validate_list("decision_refs", decision_refs),
        "next_action": _validate_text("next_action", next_action, limit=FIELD_LIMITS["next_action"]),
        "evidence": _validate_list("evidence", merged_evidence),
        "blockers": normalized_blockers,
        "created_at": format_time(timestamp),
        "updated_at": format_time(timestamp),
        "completed_at": None,
        "cancelled_at": None,
    }
    _write_full_record(root, record)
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
    expected_revision: int | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(root)
    assert_writable_state_root(root)
    record = load_record(root, record_id).copy()
    if record["status"] in TERMINAL_STATUSES:
        raise StateError("Completed private state is immutable" if record["status"] == "completed" else "Cancelled private state is immutable")
    current_revision = int(record.get("revision", 1))
    if expected_revision is None:
        raise StateError("update requires expected_revision")
    if expected_revision != current_revision:
        raise StateError(
            f"revision conflict: expected {expected_revision}, actual {current_revision}"
        )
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
        if not isinstance(status, str) or status not in ACTIVE_STATUSES:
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
    record["schema_version"] = SCHEMA_VERSION
    record["revision"] = current_revision + 1
    record.setdefault("cancelled_at", None)
    _write_full_record(root, record)
    return record


def complete_record(
    root: Path,
    record_id: str,
    *,
    evidence: Iterable[str] | None = None,
    expected_revision: int | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(root)
    assert_writable_state_root(root)
    record = load_record(root, record_id).copy()
    if record["status"] == "completed":
        return record
    if record["status"] == "cancelled":
        raise StateError("Cancelled private state cannot be completed")
    current_revision = int(record.get("revision", 1))
    if expected_revision is None:
        raise StateError("complete requires expected_revision")
    if expected_revision != current_revision:
        raise StateError(
            f"revision conflict: expected {expected_revision}, actual {current_revision}"
        )
    if evidence is not None:
        record["evidence"] = _validate_list("evidence", evidence)
    if not record["evidence"]:
        raise StateError("Completed private state requires at least one evidence item")
    timestamp = (now or utc_now()).astimezone(UTC)
    record.update(
        {
            "schema_version": SCHEMA_VERSION,
            "status": "completed",
            "next_action": "",
            "blockers": [],
            "revision": current_revision + 1,
            "updated_at": format_time(timestamp),
            "completed_at": format_time(timestamp),
            "cancelled_at": None,
        }
    )
    _write_full_record(root, record)
    return record


def cancel_record(
    root: Path,
    record_id: str,
    *,
    expected_revision: int | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(root)
    assert_writable_state_root(root)
    record = load_record(root, record_id).copy()
    if record["status"] == "cancelled":
        return record
    if record["status"] == "completed":
        raise StateError("Completed private state cannot be cancelled")
    current_revision = int(record.get("revision", 1))
    if expected_revision is None:
        raise StateError("cancel requires expected_revision")
    if expected_revision != current_revision:
        raise StateError(
            f"revision conflict: expected {expected_revision}, actual {current_revision}"
        )
    timestamp = (now or utc_now()).astimezone(UTC)
    record.update(
        {
            "schema_version": SCHEMA_VERSION,
            "status": "cancelled",
            "next_action": "",
            "blockers": [],
            "revision": current_revision + 1,
            "updated_at": format_time(timestamp),
            "completed_at": None,
            "cancelled_at": format_time(timestamp),
        }
    )
    _write_full_record(root, record)
    return record


def _summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": record["id"],
        "status": record["status"],
        "goal": record["goal"],
        "scope": record.get("scope", ""),
        "workspace_rel": record.get("workspace_rel", ""),
        "next_action": record["next_action"],
        "revision": record.get("revision", 1),
        "updated_at": record["updated_at"],
    }


def _legacy_record_in_checkout(record: dict[str, Any], identity) -> bool:
    """Whether a schema 1 record was created under this checkout's path.

    Schema 1 records predate repository keys: loading one seeds `repo_key` from
    `project_key`, which is a hash of the path that created it. Comparing that
    against a repository key would report the record's own directory as another
    project, so legacy records are matched by either local legacy key instead.
    """
    if record.get("schema_version") != LEGACY_SCHEMA_VERSION:
        return False
    return record.get("project_key") in {identity.legacy_cwd_key, identity.legacy_root_key}


def _record_in_workspace(record: dict[str, Any], identity) -> bool:
    """Whether a record belongs to this exact workspace, including legacy keys."""
    if record.get("workspace_key") == identity.workspace_key:
        return True
    return (
        record.get("workspace_key") in {None, record.get("project_key")}
        and record.get("project_key") == identity.legacy_cwd_key
    )


def _resolved_key(root: Path, key: str | None) -> str | None:
    """Resolve one established identity link without writing state."""
    if not key:
        return None
    try:
        return _repo_identity().resolve_key(root, key)
    except _repo_identity().IdentityError as exc:
        raise StateError(str(exc)) from exc


def _same_repo(root: Path, identity, record: dict[str, Any]) -> bool:
    """Repository-level affiliation, honoring legacy keys and identity links."""
    if _record_in_workspace(record, identity) or _legacy_record_in_checkout(record, identity):
        return True
    record_repo = record.get("repo_key") or record.get("project_key")
    if not record_repo:
        return False
    return _resolved_key(root, record_repo) == _resolved_key(root, identity.repo_key)


def _workspace_matches(root: Path, identity, record: dict[str, Any]) -> bool:
    """Whether a record's workspace is provably this one.

    Only the record's own workspace key, or an identity link that maps it, proves
    a match. A repository-level association never does: it does not identify the
    checkout that recorded the work, so an equal module path cannot distinguish a
    relocated workspace from a sibling worktree.
    """
    if _record_in_workspace(record, identity):
        return True
    if _legacy_record_in_checkout(record, identity):
        # A legacy path key names the directory that created the record, so any
        # other directory in this checkout is a different workspace.
        return False
    record_workspace = record.get("workspace_key") or record.get("project_key")
    return _resolved_key(root, record_workspace) == _resolved_key(root, identity.workspace_key)


def resolve_current(
    root: Path,
    project: Path,
    *,
    record_id: str | None = None,
    goal: str | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    identity = inspect_workspace(project)
    if record_id:
        record = load_record(root, record_id, persist=persist)
        head_matches = _repo_identity().head_matches(project, record.get("evidence") or [])
        if record["status"] in TERMINAL_STATUSES:
            # A finished record is history: `show` reads it, but it is never the
            # active work of any workspace.
            return {
                "outcome": "inactive",
                "record": None,
                "candidates": [_summary(record)],
                "head_matches": head_matches,
            }
        if not _same_repo(root, identity, record):
            # Knowing an id is not a reason to continue work that belongs to
            # another repository. The summary stays visible for traceability.
            return {
                "outcome": "other_project",
                "record": None,
                "candidates": [_summary(record)],
                "head_matches": head_matches,
            }
        return {
            "outcome": "current",
            "record": record,
            "candidates": [_summary(record)],
            "head_matches": head_matches,
            "workspace_match": _workspace_matches(root, identity, record),
        }
    active = [record for record in list_records(root, project, persist=persist) if record["status"] in ACTIVE_STATUSES]
    if goal:
        active = [record for record in active if record["goal"] == goal]
    workspace_hits = [record for record in active if _record_in_workspace(record, identity)]
    if not workspace_hits:
        previous = _resolved_key(root, identity.repo_key) or identity.repo_key
        if previous != identity.repo_key:
            # Links are flattened to the oldest key, so a record created at an
            # intermediate location is matched through its own resolved key.
            # Records under this repository's current key were made by another
            # checkout of it (a sibling worktree), not by a previous location.
            workspace_hits = [
                record
                for record in active
                if record.get("repo_key") != identity.repo_key
                and _resolved_key(root, record.get("repo_key")) == previous
                and record.get("workspace_rel", "") == identity.workspace_rel
            ]
    pool = workspace_hits
    if not pool:
        return {"outcome": "none", "record": None, "candidates": [], "head_matches": None}
    if len(pool) == 1:
        record = pool[0]
        return {
            "outcome": "current",
            "record": record,
            "candidates": [_summary(record)],
            "head_matches": _repo_identity().head_matches(project, record.get("evidence") or []),
            "workspace_match": _workspace_matches(root, identity, record),
        }
    return {
        "outcome": "ambiguous",
        "record": None,
        "candidates": [_summary(record) for record in pool],
        "head_matches": None,
    }


def current_record(root: Path, project: Path, *, record_id: str | None = None, goal: str | None = None) -> dict[str, Any] | None:
    resolved = resolve_current(root, project, record_id=record_id, goal=goal)
    if resolved["outcome"] == "current":
        return resolved["record"]
    if resolved["outcome"] == "ambiguous":
        raise StateError("Multiple active private state records; pass --id or a unique --goal")
    return None


def _add_common_options(parser: argparse.ArgumentParser, *, require_project: bool = False) -> None:
    parser.add_argument("--state-root", type=Path, default=None)
    parser.add_argument("--project", type=Path, required=require_project)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="Create one minimal recovery record")
    _add_common_options(create, require_project=True)
    create.add_argument("--goal", required=True)
    create.add_argument("--scope", required=True)
    create.add_argument("--next-action", required=True)
    create.add_argument("--decision-ref", action="append", dest="decision_refs")
    create.add_argument("--evidence", action="append")
    create.add_argument("--blocker", action="append", dest="blockers")

    show = subparsers.add_parser("show", help="Read one record by id")
    _add_common_options(show)
    show.add_argument("id")

    current = subparsers.add_parser("current", help="Resolve the active recovery record for a workspace")
    _add_common_options(current, require_project=True)
    current.add_argument("--id")
    current.add_argument("--goal")
    export = subparsers.add_parser("export-handoff", help="Export a Markdown handoff to private storage")
    export.add_argument("--project", type=Path, required=True)
    prepare = subparsers.add_parser("prepare", help="Migrate checkout-local legacy recovery before pickup")
    prepare.add_argument("--project", type=Path, required=True)
    tidy = subparsers.add_parser("tidy", help="Remove empty default recovery directories under lock")
    tidy.add_argument("--project", type=Path, required=True)

    listing = subparsers.add_parser("list", help="List compact state summaries")
    _add_common_options(listing)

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
    update.add_argument("--expected-revision", type=int, required=True)

    cancel = subparsers.add_parser("cancel", help="Cancel an active record without marking it completed")
    _add_common_options(cancel)
    cancel.add_argument("id")
    cancel.add_argument("--expected-revision", type=int, required=True)

    complete = subparsers.add_parser("complete", help="Complete a record with evidence")
    _add_common_options(complete)
    complete.add_argument("id")
    complete.add_argument("--evidence", action="append")
    complete.add_argument("--expected-revision", type=int, required=True)

    prune = subparsers.add_parser("prune", help="Reconcile state or retire a verified terminal record")
    _add_common_options(prune)
    prune.add_argument("--id")
    prune.add_argument("--expected-revision", type=int)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    project = args.project
    if project is None and args.state_root is None:
        parser.error("Default recovery storage requires --project")
    try:
        if args.command == "export-handoff":
            try:
                payload = sys.stdin.buffer.read(MAX_RECORD_BYTES + 1)
            except OSError as exc:
                raise StateError(f"Cannot read handoff input: {exc}") from exc
            result = export_handoff(project, payload)
            print(json.dumps({"result": result, "pruned": []}, ensure_ascii=True, indent=2))
            return 0
        if args.command == "tidy":
            tidy_store(project)
            print(json.dumps({"result": {}, "pruned": []}))
            return 0
        if args.command == "prepare":
            root = prepare_default_store(project)
            print(json.dumps({"result": {"path": str(root)}, "pruned": []}))
            return 0
        read_only = args.command in READ_ONLY_COMMANDS
        selected_root = args.state_root
        targeted = args.command == "prune" and (args.id is not None or args.expected_revision is not None)
        if targeted and (args.id is None or args.expected_revision is None):
            raise StateError("Targeted prune requires both --id and --expected-revision")
        if selected_root is None:
            selected_root = _checkout_store(project) if targeted else prepare_default_store(project, read_only=read_only)
        root = _readable_state_root(selected_root, project)
        if read_only and _unfinished_writes(root):
            raise StateError(
                "Private state has an unfinished write from a concurrent or "
                "interrupted operation; retry shortly, or run a mutating command "
                "(create, update, complete, cancel, or prune) to complete recovery"
            )
        store = nullcontext() if read_only else state_lock(root, recover=not targeted)
        with store:
            removed = []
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
                result = load_record(root, args.id, persist=not read_only)
            elif args.command == "current":
                result = resolve_current(
                    root, args.project, record_id=args.id, goal=args.goal,
                    persist=not read_only,
                )
            elif args.command == "list":
                result = [
                    _summary(record)
                    for record in list_records(root, args.project, persist=not read_only)
                ]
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
                    expected_revision=args.expected_revision,
                )
            elif args.command == "cancel":
                result = cancel_record(
                    root, args.id, expected_revision=args.expected_revision
                )
            elif args.command == "complete":
                result = complete_record(
                    root,
                    args.id,
                    evidence=args.evidence,
                    expected_revision=args.expected_revision,
                )
            else:
                removed = prune_completed(root, record_id=args.id, expected_revision=args.expected_revision)
                result = {"removed": removed}
        if read_only and args.state_root is None and prepare_default_store(project, read_only=True, warn=False) != root:
            raise StateError("Recovery store changed during lookup; retry in the current checkout")
        print(json.dumps({"result": result, "pruned": removed}, ensure_ascii=False, indent=2))
        return 0
    except (StateError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
