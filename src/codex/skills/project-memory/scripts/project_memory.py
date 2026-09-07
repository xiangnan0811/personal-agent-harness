#!/usr/bin/env python3
"""Maintain a bounded private index of authoritative project-memory sources."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Iterator


SCHEMA_VERSION = 1
STATE_DIR_NAME = "project-memory"
MAX_ENTRIES = 128
MAX_INDEX_BYTES = 128 * 1024
MAX_STORE_BYTES = 4 * 1024 * 1024
MAX_RESULTS = 5
KINDS = {"current_contract", "major_decision"}
STATUSES = {"current", "superseded", "historical"}
ID_PATTERN = re.compile(r"^[0-9a-f]{16}$")
INDEX_FIELDS = {"schema_version", "project_key", "entries", "updated_at"}
ENTRY_FIELDS = {
    "id",
    "kind",
    "topic",
    "keywords",
    "source",
    "anchor",
    "scope",
    "status",
    "superseded_by",
    "updated_at",
}
FIELD_LIMITS = {
    "topic": 160,
    "scope": 500,
    "source": 300,
    "anchor": 160,
    "query": 500,
}
MAX_KEYWORDS = 20
MAX_KEYWORD_CHARS = 80


class MemoryIndexError(RuntimeError):
    """Raised when a project-memory index cannot be handled safely."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def format_time(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise MemoryIndexError(f"Invalid project-memory timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise MemoryIndexError(f"Project-memory timestamp must include a timezone: {value!r}")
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
            raise MemoryIndexError(f"Cannot inspect {label}: {current}") from exc
        if _is_reparse_point(current):
            raise MemoryIndexError(f"Refusing reparse-point {label}: {current}")
        if index < len(parts) - 1 and not stat.S_ISDIR(metadata.st_mode):
            raise MemoryIndexError(f"Non-directory component in {label}: {current}")


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_state_root(state_root: Path, project: Path | None = None) -> Path:
    lexical_root = _lexical_absolute(state_root)
    _assert_no_reparse_points(lexical_root, "project-memory state root")
    root = _resolved(lexical_root)
    if root.exists() and not root.is_dir():
        raise MemoryIndexError(f"State root is not a normal directory: {root}")
    if project is not None:
        project_root = _resolved(project)
        if not project_root.is_dir():
            raise MemoryIndexError(f"Project path is not a directory: {project_root}")
        if _is_within(root, project_root):
            raise MemoryIndexError("Project-memory state must be outside the project repository")
    existing = root
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    for ancestor in (existing, *existing.parents):
        if (ancestor / ".git").exists():
            raise MemoryIndexError("Project-memory state must not be inside a Git repository")
    return root


def project_key(project: Path, state_root: Path | None = None) -> str:
    resolved = _resolved(project)
    if not resolved.is_dir():
        raise MemoryIndexError(f"Project path is not a directory: {resolved}")
    normalized = os.path.normcase(str(resolved)).replace("\\", "/")
    key = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    if state_root is None:
        return key
    alias_path = state_root / "identity-links.json"
    _assert_no_reparse_points(alias_path, "identity links")
    if not alias_path.exists():
        return key
    import importlib.util
    spec = importlib.util.spec_from_file_location("harness_identity_links", Path(__file__).resolve().parents[2] / "work-governance/scripts/identity_links.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        return module.resolve(state_root, key)
    except (ValueError, OSError) as exc:
        raise MemoryIndexError(f"Cannot resolve project identity: {exc}") from exc


def _validate_text(name: str, value: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise MemoryIndexError(f"{name} must be text")
    normalized = value.strip()
    if not normalized and not allow_empty:
        raise MemoryIndexError(f"{name} must not be empty")
    limit = FIELD_LIMITS[name]
    if len(normalized) > limit:
        raise MemoryIndexError(f"{name} exceeds {limit} characters")
    return normalized


def _validate_keywords(values: Iterable[str] | None) -> list[str]:
    keywords: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        if not isinstance(value, str):
            raise MemoryIndexError("keyword must be text")
        normalized = value.strip()
        if not normalized:
            raise MemoryIndexError("keyword must not be empty")
        if len(normalized) > MAX_KEYWORD_CHARS:
            raise MemoryIndexError(f"keyword exceeds {MAX_KEYWORD_CHARS} characters")
        key = normalized.casefold()
        if key in seen:
            raise MemoryIndexError("keywords contain duplicates")
        seen.add(key)
        keywords.append(normalized)
    if len(keywords) > MAX_KEYWORDS:
        raise MemoryIndexError(f"keywords exceed {MAX_KEYWORDS} items")
    return keywords


def _normal_source(project: Path, source: str, *, must_exist: bool) -> tuple[str, Path]:
    normalized = _validate_text("source", source).replace("\\", "/")
    relative = PurePosixPath(normalized)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise MemoryIndexError(f"Unsafe project-relative source: {source!r}")
    project_root = _resolved(project)
    candidate = project_root.joinpath(*relative.parts)
    _assert_no_reparse_points(candidate, "indexed source")
    resolved = candidate.resolve(strict=False)
    if not _is_within(resolved, project_root):
        raise MemoryIndexError(f"Indexed source escapes the project: {source!r}")
    if must_exist and (not candidate.is_file() or _is_reparse_point(candidate)):
        raise MemoryIndexError(f"Indexed source is not a normal file: {normalized}")
    return relative.as_posix(), candidate


def _secure_directory(path: Path) -> None:
    _assert_no_reparse_points(path, "project-memory directory")
    path.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(path, "project-memory directory")
    try:
        path.chmod(0o700)
    except OSError:
        pass


@contextmanager
def state_lock(root: Path) -> Iterator[None]:
    """Serialize index operations without retaining a stale lock after a crash."""
    _secure_directory(root)
    lock_path = root / ".store.lock"
    if lock_path.exists() and (_is_reparse_point(lock_path) or not lock_path.is_file()):
        raise MemoryIndexError(f"Project-memory lock is not a normal file: {lock_path}")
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
            raise MemoryIndexError("Project-memory store is busy") from exc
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


def _index_path(root: Path, key: str) -> Path:
    return root / "indexes" / f"{key}.json"


def _store_bytes(root: Path) -> int:
    total = 0
    for folder_name in ("indexes",):
        folder = root / folder_name
        if not folder.exists():
            continue
        if _is_reparse_point(folder) or not folder.is_dir():
            raise MemoryIndexError(f"Unsafe project-memory folder: {folder}")
        for item in folder.glob("*.json"):
            if _is_reparse_point(item) or not item.is_file():
                raise MemoryIndexError(f"Unsafe project-memory entry: {item}")
            total += item.stat().st_size
    return total


def _atomic_json_write(root: Path, path: Path, value: dict[str, Any], *, index: bool = False) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    if index and len(payload) > MAX_INDEX_BYTES:
        raise MemoryIndexError(f"Project-memory index exceeds {MAX_INDEX_BYTES} bytes")
    _assert_no_reparse_points(path, "project-memory file")
    existing_size = path.stat().st_size if path.exists() else 0
    if _store_bytes(root) - existing_size + len(payload) > MAX_STORE_BYTES:
        raise MemoryIndexError(f"Project-memory store exceeds {MAX_STORE_BYTES} bytes")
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


def _entry_id(kind: str, topic: str, source: str, anchor: str) -> str:
    identity = "\0".join((kind, topic.casefold(), source.casefold(), anchor.casefold()))
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]


def _validate_entry(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != ENTRY_FIELDS:
        raise MemoryIndexError("Invalid project-memory entry fields")
    entry_id = value.get("id")
    if not isinstance(entry_id, str) or not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError("Project-memory entry has an invalid id")
    kind = value.get("kind")
    if kind not in KINDS:
        raise MemoryIndexError(f"Unsupported project-memory kind: {kind!r}")
    status = value.get("status")
    if status not in STATUSES:
        raise MemoryIndexError(f"Unsupported project-memory status: {status!r}")
    topic = _validate_text("topic", value.get("topic"))
    scope = _validate_text("scope", value.get("scope"))
    source = _validate_text("source", value.get("source")).replace("\\", "/")
    relative = PurePosixPath(source)
    if relative.is_absolute() or ".." in relative.parts:
        raise MemoryIndexError(f"Unsafe indexed source: {source!r}")
    anchor = _validate_text("anchor", value.get("anchor", ""), allow_empty=True)
    keywords = _validate_keywords(value.get("keywords"))
    replacement = value.get("superseded_by")
    if replacement is not None and (not isinstance(replacement, str) or not ID_PATTERN.fullmatch(replacement)):
        raise MemoryIndexError("superseded_by must be a project-memory entry id or null")
    if status == "current" and replacement is not None:
        raise MemoryIndexError("A current entry cannot have superseded_by")
    updated_at = value.get("updated_at")
    parse_time(updated_at)
    return {
        "id": entry_id,
        "kind": kind,
        "topic": topic,
        "keywords": keywords,
        "source": relative.as_posix(),
        "anchor": anchor,
        "scope": scope,
        "status": status,
        "superseded_by": replacement,
        "updated_at": updated_at,
    }


def _validate_index(value: Any, expected_key: str) -> dict[str, Any]:
    if (
        not isinstance(value, dict)
        or set(value) != INDEX_FIELDS
        or type(value.get("schema_version")) is not int
        or value["schema_version"] != SCHEMA_VERSION
    ):
        raise MemoryIndexError("Unsupported project-memory index")
    if value.get("project_key") != expected_key:
        raise MemoryIndexError("Project-memory filename and project key do not match")
    entries = value.get("entries")
    if not isinstance(entries, list):
        raise MemoryIndexError("Project-memory entries must be a list")
    if len(entries) > MAX_ENTRIES:
        raise MemoryIndexError(f"Project-memory index exceeds {MAX_ENTRIES} entries")
    normalized = [_validate_entry(entry) for entry in entries]
    ids = [entry["id"] for entry in normalized]
    if len(ids) != len(set(ids)):
        raise MemoryIndexError("Project-memory index contains duplicate ids")
    updated_at = value.get("updated_at")
    parse_time(updated_at)
    return {
        "schema_version": SCHEMA_VERSION,
        "project_key": expected_key,
        "entries": normalized,
        "updated_at": updated_at,
    }


def _load_index(root: Path, key: str) -> dict[str, Any] | None:
    path = _index_path(root, key)
    if not path.exists():
        return None
    if _is_reparse_point(path) or not path.is_file():
        raise MemoryIndexError(f"Project-memory index is not a normal file: {path}")
    if path.stat().st_size > MAX_INDEX_BYTES:
        raise MemoryIndexError(f"Project-memory index exceeds {MAX_INDEX_BYTES} bytes")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MemoryIndexError(f"Cannot read project-memory index: {path}") from exc
    return _validate_index(value, key)


def _empty_index(key: str, now: datetime) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "project_key": key,
        "entries": [],
        "updated_at": format_time(now),
    }


def register_entry(
    state_root: Path,
    project: Path,
    *,
    kind: str,
    topic: str,
    source: str,
    scope: str,
    keywords: Iterable[str] | None = None,
    anchor: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    if kind not in KINDS:
        raise MemoryIndexError(f"Unsupported project-memory kind: {kind!r}")
    topic = _validate_text("topic", topic)
    scope = _validate_text("scope", scope)
    source, _ = _normal_source(project, source, must_exist=True)
    anchor = _validate_text("anchor", anchor, allow_empty=True)
    keyword_list = _validate_keywords(keywords)
    current_time = now or utc_now()
    entry = {
        "id": _entry_id(kind, topic, source, anchor),
        "kind": kind,
        "topic": topic,
        "keywords": keyword_list,
        "source": source,
        "anchor": anchor,
        "scope": scope,
        "status": "current",
        "superseded_by": None,
        "updated_at": format_time(current_time),
    }
    with state_lock(root):
        key = project_key(project, root)
        index = _load_index(root, key) or _empty_index(key, current_time)
        by_id = {item["id"]: item for item in index["entries"]}
        is_new = entry["id"] not in by_id
        by_id[entry["id"]] = entry
        if len(by_id) > MAX_ENTRIES:
            raise MemoryIndexError(f"Project-memory index exceeds {MAX_ENTRIES} entries")
        index["entries"] = sorted(by_id.values(), key=lambda item: (item["topic"].casefold(), item["id"]))
        index["updated_at"] = format_time(current_time)
        _atomic_json_write(root, _index_path(root, key), index, index=True)
    return {"entry": entry, "created": is_new, "entry_count": len(index["entries"])}


def _tokens(value: str) -> list[str]:
    return [token.casefold() for token in re.findall(r"[^\W_]+(?:[._/-][^\W_]+)*", value, re.UNICODE)]


def _term_matches(term: str, value: str) -> bool:
    if any(ord(character) > 127 for character in term):
        return term in value
    return term in set(_tokens(value))


def _phrase_matches(phrase: str, value: str) -> bool:
    if any(ord(character) > 127 for character in phrase):
        return phrase in value
    return re.search(rf"(?<![\w]){re.escape(phrase)}(?![\w])", value, re.IGNORECASE) is not None


def _score(entry: dict[str, Any], query: str) -> int:
    query_folded = query.casefold()
    terms = _tokens(query)
    fields = {
        "topic": entry["topic"].casefold(),
        "keywords": " ".join(entry["keywords"]).casefold(),
        "anchor": entry["anchor"].casefold(),
        "scope": entry["scope"].casefold(),
        "source": entry["source"].casefold(),
    }
    strong_names = ("topic", "keywords", "scope")
    score = 12 if any(_phrase_matches(query_folded, fields[name]) for name in strong_names) else 0
    has_strong_signal = score > 0
    matched_keywords = {
        keyword.casefold()
        for keyword in entry["keywords"]
        if _phrase_matches(keyword.casefold(), query_folded)
    }
    if matched_keywords:
        score += 7 * len(matched_keywords)
        has_strong_signal = True
    weights = {"topic": 6, "keywords": 5, "anchor": 4, "scope": 2, "source": 1}
    for term in terms:
        for name, weight in weights.items():
            if not _term_matches(term, fields[name]):
                continue
            score += weight
            if name in strong_names or (name == "source" and any(separator in term for separator in ("/", "."))):
                has_strong_signal = True
    return score if has_strong_signal else 0


def search_index(
    state_root: Path,
    project: Path,
    query: str,
    *,
    limit: int = MAX_RESULTS,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    query = _validate_text("query", query)
    if limit < 1 or limit > MAX_RESULTS:
        raise MemoryIndexError(f"Search limit must be between 1 and {MAX_RESULTS}")
    index = _load_index(root, key)
    if index is None:
        outcome = "no_index"
        results: list[dict[str, Any]] = []
    else:
        ranked: list[tuple[int, dict[str, Any]]] = []
        for entry in index["entries"]:
            if entry["status"] != "current":
                continue
            score = _score(entry, query)
            if score <= 0:
                continue
            _normal_source(project, entry["source"], must_exist=True)
            ranked.append((score, entry))
        ranked.sort(key=lambda item: (-item[0], item[1]["topic"].casefold(), item[1]["id"]))
        results = [{**entry, "score": score} for score, entry in ranked[:limit]]
        outcome = "matches" if results else "no_relevant_records"
    return {"status": "ok", "outcome": outcome, "results": results}


def list_entries(state_root: Path, project: Path, *, include_inactive: bool = False) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    index = _load_index(root, key)
    if index is None:
        return {"status": "ok", "outcome": "no_index", "entries": []}
    entries = index["entries"] if include_inactive else [item for item in index["entries"] if item["status"] == "current"]
    return {"status": "ok", "outcome": "entries", "entries": entries}


def audit_index(state_root: Path, project: Path) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    issues: list[dict[str, str]] = []
    index = _load_index(root, key)
    if index is None:
        return {"status": "ok", "outcome": "no_index", "issues": []}
    for entry in index["entries"]:
        try:
            _normal_source(project, entry["source"], must_exist=True)
        except MemoryIndexError as exc:
            issues.append({"id": entry["id"], "source": entry["source"], "error": str(exc)})
    return {"status": "ok", "outcome": "issues" if issues else "valid", "issues": issues}


def retire_entry(
    state_root: Path,
    project: Path,
    entry_id: str,
    *,
    status: str,
    superseded_by: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    if not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError(f"Invalid project-memory entry id: {entry_id!r}")
    if status not in {"superseded", "historical"}:
        raise MemoryIndexError("Retired status must be superseded or historical")
    if superseded_by is not None and not ID_PATTERN.fullmatch(superseded_by):
        raise MemoryIndexError("superseded_by must be a project-memory entry id")
    current_time = now or utc_now()
    with state_lock(root):
        key = project_key(project, root)
        index = _load_index(root, key)
        if index is None:
            raise MemoryIndexError("Project-memory index does not exist")
        entry = next((item for item in index["entries"] if item["id"] == entry_id), None)
        if entry is None:
            raise MemoryIndexError(f"Project-memory entry not found: {entry_id}")
        entry["status"] = status
        entry["superseded_by"] = superseded_by
        entry["updated_at"] = format_time(current_time)
        index["updated_at"] = format_time(current_time)
        _atomic_json_write(root, _index_path(root, key), index, index=True)
    return entry


def remove_entry(state_root: Path, project: Path, entry_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    key = project_key(project, root)
    if not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError(f"Invalid project-memory entry id: {entry_id!r}")
    current_time = now or utc_now()
    with state_lock(root):
        key = project_key(project, root)
        index = _load_index(root, key)
        if index is None:
            raise MemoryIndexError("Project-memory index does not exist")
        original = len(index["entries"])
        index["entries"] = [item for item in index["entries"] if item["id"] != entry_id]
        if len(index["entries"]) == original:
            raise MemoryIndexError(f"Project-memory entry not found: {entry_id}")
        index["updated_at"] = format_time(current_time)
        _atomic_json_write(root, _index_path(root, key), index, index=True)
    return {"removed": entry_id, "entry_count": len(index["entries"])}


def _add_common(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--state-root", type=Path, default=default_state_root())
    subparser.add_argument("--project", type=Path, required=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    register = subparsers.add_parser("register")
    _add_common(register)
    register.add_argument("--kind", choices=sorted(KINDS), required=True)
    register.add_argument("--topic", required=True)
    register.add_argument("--source", required=True)
    register.add_argument("--scope", required=True)
    register.add_argument("--keyword", action="append", default=[])
    register.add_argument("--anchor", default="")

    search = subparsers.add_parser("search")
    _add_common(search)
    search.add_argument("--query", required=True)
    search.add_argument("--limit", type=int, default=MAX_RESULTS)

    listing = subparsers.add_parser("list")
    _add_common(listing)
    listing.add_argument("--include-inactive", action="store_true")

    audit = subparsers.add_parser("audit")
    _add_common(audit)

    retire = subparsers.add_parser("retire")
    _add_common(retire)
    retire.add_argument("entry_id")
    retire.add_argument("--status", choices=("superseded", "historical"), required=True)
    retire.add_argument("--superseded-by")

    remove = subparsers.add_parser("remove")
    _add_common(remove)
    remove.add_argument("entry_id")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "register":
            result = register_entry(
                args.state_root,
                args.project,
                kind=args.kind,
                topic=args.topic,
                source=args.source,
                scope=args.scope,
                keywords=args.keyword,
                anchor=args.anchor,
            )
        elif args.command == "search":
            result = search_index(args.state_root, args.project, args.query, limit=args.limit)
        elif args.command == "list":
            result = list_entries(args.state_root, args.project, include_inactive=args.include_inactive)
        elif args.command == "audit":
            result = audit_index(args.state_root, args.project)
        elif args.command == "retire":
            result = retire_entry(
                args.state_root,
                args.project,
                args.entry_id,
                status=args.status,
                superseded_by=args.superseded_by,
            )
        else:
            result = remove_entry(args.state_root, args.project, args.entry_id)
        print(json.dumps({"result": result}, ensure_ascii=False, indent=2))
        return 0
    except MemoryIndexError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
