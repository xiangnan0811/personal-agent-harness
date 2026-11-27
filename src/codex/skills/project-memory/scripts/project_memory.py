#!/usr/bin/env python3
"""Maintain a bounded private index of authoritative project-memory sources."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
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
OPTIONAL_ENTRY_FIELDS = {"source_base"}
# Actionable next step reported alongside a non-success outcome, so an empty,
# unmatched, or incomplete result is not silently read as "no convention here".
SEED_HINT = (
    "No private index exists for this checkout. Current project authority must still be "
    "searched directly. Preview pointers from authority files with `seed --project <repo>`, "
    "then re-run with --apply."
)
NO_MATCH_HINT = (
    "No indexed pointer matches this query. Search current project authority directly; "
    "an unmatched index is not evidence that no convention exists."
)
DEGRADED_HINT = (
    "Some matching pointers are missing, so these results are incomplete. Repair the "
    "listed sources with register or audit before relying on them."
)
AUDIT_HINT = "Repair or retire the listed pointers with register, retire, or remove."
LINK_HINT = (
    "Records stored under a remote or root-commit key are not this checkout's memory. "
    "Associate them explicitly with link_identity.py --kind memory."
)
SEARCH_HINTS = {
    "no_index": SEED_HINT,
    "no_relevant_records": NO_MATCH_HINT,
    "degraded": DEGRADED_HINT,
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


_IDENTITY_MODULE = None


def _repo_identity():
    global _IDENTITY_MODULE
    if _IDENTITY_MODULE is None:
        path = Path(__file__).resolve().parents[2] / "work-governance" / "scripts" / "repo_identity.py"
        spec = importlib.util.spec_from_file_location("harness_repo_identity", path)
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
        project_root = inspect_workspace(project).git_root
        if _is_within(root, project_root):
            raise MemoryIndexError("Project-memory state must be outside the project repository")
    try:
        _repo_identity().assert_ignored_untracked(root)
    except _repo_identity().IdentityError as exc:
        raise MemoryIndexError(str(exc)) from exc
    return root


def inspect_workspace(project: Path):
    _assert_no_reparse_points(project, "project path")
    resolved = _resolved(project)
    if not resolved.is_dir():
        raise MemoryIndexError(f"Project path is not a directory: {resolved}")
    try:
        return _repo_identity().inspect_workspace(resolved)
    except _repo_identity().IdentityError as exc:
        raise MemoryIndexError(str(exc)) from exc


def project_key(project: Path, state_root: Path | None = None) -> str:
    identity = inspect_workspace(project)
    if state_root is None:
        return identity.repo_key
    return _index_key(state_root, identity)


def _index_key(state_root: Path, identity) -> str:
    key, kind = _select_index(state_root, identity)
    if kind == "foreign":
        return identity.repo_key
    return key


def _select_index(state_root: Path, identity) -> tuple[str, str]:
    local = _local_index_keys(state_root, identity)
    if local:
        return local[0], "local"
    for key in (identity.remote_key, identity.root_commit_key):
        if key and _index_path(state_root, key).exists():
            return key, "foreign"
    return identity.repo_key, "missing"


def _local_index_keys(state_root: Path, identity) -> list[str]:
    try:
        candidates = _repo_identity().lookup_keys(state_root, identity, include_remote=False)
    except _repo_identity().IdentityError as exc:
        raise MemoryIndexError(str(exc)) from exc
    keys: list[str] = []
    for key in candidates:
        if _index_path(state_root, key).exists() and key not in keys:
            keys.append(key)
    return keys


def _join_repo_source(workspace_rel: str, source: str) -> str:
    if not workspace_rel:
        return source
    return (PurePosixPath(workspace_rel) / source).as_posix()


def _anchor_verified(path: Path, anchor: str) -> bool:
    if not anchor or not path.is_file() or _is_reparse_point(path):
        return False
    return _heading_anchor_status(path, anchor) == "verified"


def _legacy_entry_repo_source(
    project: Path,
    entry: dict[str, Any],
    index_key: str,
    *,
    default_source_base: str | None = None,
) -> dict[str, Any]:
    """Rewrite a legacy pointer to a repo-relative path. Origin does not follow homonyms."""
    identity = inspect_workspace(project)
    source = entry["source"]
    declared = entry.get("source_base")
    if declared not in {"repo", "workspace"} and default_source_base in {"repo", "workspace"}:
        declared = default_source_base
    workspace_rel = identity.workspace_rel or ""
    nested_here = index_key == identity.legacy_cwd_key and bool(workspace_rel)
    if declared == "repo":
        return {**entry, "source_base": "repo"}
    if declared == "workspace" or nested_here:
        return {**entry, "source": _join_repo_source(workspace_rel, source), "source_base": "repo"}
    if not workspace_rel:
        return {**entry, "source_base": "repo"}
    repo_path = identity.git_root.joinpath(*PurePosixPath(source).parts)
    work_path = _resolved(project).joinpath(*PurePosixPath(source).parts)
    anchor = entry.get("anchor", "")
    repo_hit = _anchor_verified(repo_path, anchor)
    work_hit = _anchor_verified(work_path, anchor)
    try:
        same = repo_path.resolve() == work_path.resolve()
    except OSError:
        same = False
    if same:
        return {**entry, "source_base": "repo"}
    if work_hit and not repo_hit:
        return {**entry, "source": _join_repo_source(workspace_rel, source), "source_base": "repo"}
    if repo_hit and not work_hit:
        return {**entry, "source_base": "repo"}
    if work_hit and repo_hit or not anchor:
        raise MemoryIndexError(
            f"Ambiguous legacy source origin: {source}; pass --source-base repo or workspace"
        )
    raise MemoryIndexError(f"Indexed source is not a normal file: {source}")


def _index_with_repo_sources(
    project: Path,
    index: dict[str, Any],
    index_key: str,
    *,
    default_source_base: str | None = None,
) -> dict[str, Any]:
    entries = [
        _legacy_entry_repo_source(
            project, entry, index_key, default_source_base=default_source_base
        )
        for entry in index["entries"]
    ]
    return {
        "schema_version": index["schema_version"],
        "project_key": index["project_key"],
        "entries": entries,
        "updated_at": index["updated_at"],
    }


def persist_repo_sources(
    root: Path,
    project: Path,
    index_key: str,
    *,
    default_source_base: str | None = None,
) -> bool:
    """Write converted repo-relative sources. Caller holds the store lock."""
    index = _load_index(root, index_key)
    if index is None:
        return False
    migrated = _index_with_repo_sources(
        project, index, index_key, default_source_base=default_source_base
    )
    if migrated["entries"] == index["entries"]:
        return False
    _atomic_json_write(root, _index_path(root, index_key), migrated, index=True)
    return True


def _indexed_repo_source(entry: dict[str, Any], identity, index_key: str) -> str | None:
    if entry.get("source_base") == "repo":
        return entry["source"]
    if entry.get("source_base") == "workspace":
        if identity.workspace_rel:
            return _join_repo_source(identity.workspace_rel, entry["source"])
        return None
    if index_key == identity.legacy_cwd_key and identity.workspace_rel:
        return _join_repo_source(identity.workspace_rel, entry["source"])
    if index_key in {identity.repo_key, identity.legacy_root_key, identity.workspace_key}:
        return entry["source"]
    return None


def _source_base_for(entry: dict[str, Any], identity, index_key: str) -> str:
    if entry.get("source_base") in {"repo", "workspace"}:
        return entry["source_base"]
    if index_key == identity.legacy_cwd_key and identity.legacy_cwd_key != identity.legacy_root_key:
        return "workspace"
    return "repo"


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


def _resolve_indexed_source(
    project: Path,
    source: str,
    *,
    must_exist: bool,
    source_base: str = "repo",
) -> tuple[str, Path]:
    identity = inspect_workspace(project)
    if source_base == "workspace":
        return _normal_source(_resolved(project), source, must_exist=must_exist)
    return _normal_source(identity.git_root, source, must_exist=must_exist)


def _store_source(project: Path, source: str) -> tuple[str, str]:
    identity = inspect_workspace(project)
    _, resolved = _normal_source(_resolved(project), source, must_exist=True)
    try:
        return resolved.relative_to(identity.git_root).as_posix(), "repo"
    except ValueError:
        return PurePosixPath(source.replace("\\", "/")).as_posix(), "workspace"


def _heading_anchor_status(path: Path, anchor: str) -> str:
    if not anchor:
        return "skipped"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return "skipped"
    heading = re.compile(r"(?m)^#{1,6}\s+" + re.escape(anchor) + r"\s*$")
    if heading.search(text):
        return "verified"
    if re.search(rf"(?m)^{re.escape(anchor)}\s*$", text):
        return "verified"
    return "missing"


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
    with _repo_identity().process_lock(
        root,
        error_type=MemoryIndexError,
        busy_message="Project-memory store is busy",
        label="project-memory",
    ):
        yield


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
    if not isinstance(value, dict):
        raise MemoryIndexError("Invalid project-memory entry fields")
    extra = set(value) - ENTRY_FIELDS - OPTIONAL_ENTRY_FIELDS
    missing = ENTRY_FIELDS - set(value)
    if extra or missing:
        raise MemoryIndexError("Invalid project-memory entry fields")
    entry_id = value.get("id")
    if not isinstance(entry_id, str) or not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError("Project-memory entry has an invalid id")
    kind = value.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise MemoryIndexError(f"Unsupported project-memory kind: {kind!r}")
    status = value.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise MemoryIndexError(f"Unsupported project-memory status: {status!r}")
    topic = _validate_text("topic", value.get("topic"))
    scope = _validate_text("scope", value.get("scope"))
    source = _validate_text("source", value.get("source")).replace("\\", "/")
    relative = PurePosixPath(source)
    if relative.is_absolute() or ".." in relative.parts:
        raise MemoryIndexError(f"Unsafe indexed source: {source!r}")
    anchor = _validate_text("anchor", value.get("anchor", ""), allow_empty=True)
    keyword_values = value.get("keywords")
    if not isinstance(keyword_values, list):
        raise MemoryIndexError("Project-memory keywords must be a list of strings")
    keywords = _validate_keywords(keyword_values)
    replacement = value.get("superseded_by")
    if replacement is not None and (not isinstance(replacement, str) or not ID_PATTERN.fullmatch(replacement)):
        raise MemoryIndexError("superseded_by must be a project-memory entry id or null")
    if status == "current" and replacement is not None:
        raise MemoryIndexError("A current entry cannot have superseded_by")
    updated_at = value.get("updated_at")
    parse_time(updated_at)
    source_base = value.get("source_base")
    if source_base is not None and (
        not isinstance(source_base, str) or source_base not in {"repo", "workspace"}
    ):
        raise MemoryIndexError("Invalid project-memory source_base")
    validated = {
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
    if source_base is not None:
        validated["source_base"] = source_base
    return validated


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
    current_time = now or utc_now()
    entry = _prepare_entry(
        project,
        kind=kind,
        topic=topic,
        source=source,
        scope=scope,
        keywords=keywords,
        anchor=anchor,
        current_time=current_time,
    )
    created, entry_count = _store_entries(root, project, [entry], current_time)
    return {"entry": entry, "created": created[0], "entry_count": entry_count}


def _prepare_entry(
    project: Path,
    *,
    kind: str,
    topic: str,
    source: str,
    scope: str,
    keywords: Iterable[str] | None,
    anchor: str,
    current_time: datetime,
) -> dict[str, Any]:
    """Validate one pointer without writing; callers store it with _store_entries."""
    if not isinstance(kind, str) or kind not in KINDS:
        raise MemoryIndexError(f"Unsupported project-memory kind: {kind!r}")
    topic = _validate_text("topic", topic)
    scope = _validate_text("scope", scope)
    source, source_base = _store_source(project, source)
    anchor = _validate_text("anchor", anchor, allow_empty=True)
    keyword_list = _validate_keywords(keywords)
    return {
        "id": _entry_id(kind, topic, source, anchor),
        "kind": kind,
        "topic": topic,
        "keywords": keyword_list,
        "source": source,
        "source_base": source_base,
        "anchor": anchor,
        "scope": scope,
        "status": "current",
        "superseded_by": None,
        "updated_at": format_time(current_time),
    }


def _store_entries(
    root: Path, project: Path, entries: list[dict[str, Any]], current_time: datetime
) -> tuple[list[bool], int]:
    """Merge validated entries into the index with one atomic write."""
    with state_lock(root):
        key = project_key(project, root)
        index = _load_index(root, key) or _empty_index(key, current_time)
        by_id = {item["id"]: item for item in index["entries"]}
        created: list[bool] = []
        for entry in entries:
            created.append(entry["id"] not in by_id)
            by_id[entry["id"]] = entry
        if len(by_id) > MAX_ENTRIES:
            raise MemoryIndexError(f"Project-memory index exceeds {MAX_ENTRIES} entries")
        index["entries"] = sorted(by_id.values(), key=lambda item: (item["topic"].casefold(), item["id"]))
        index["updated_at"] = format_time(current_time)
        _atomic_json_write(root, _index_path(root, key), index, index=True)
    return created, len(index["entries"])


def _tokens(value: str) -> list[str]:
    return [token.casefold() for token in re.findall(r"[^\W_]+(?:[._/-][^\W_]+)*", value, re.UNICODE)]


def _stem(token: str) -> str:
    """Conservative English suffix folding, for lexical recall only.

    This is not linguistics: it only widens matching for common inflection
    (`tests`/`testing`/`tested` -> `test`, `policies` -> `policy`). Exact token
    equality is still checked first, so it can add matches but never remove one.
    Non-ASCII tokens are returned unchanged; those match by substring instead.
    """
    if len(token) <= 3 or not token.isascii():
        return token
    if token.endswith("ies"):
        return token[:-3] + "y"
    if token.endswith("sses"):
        return token[:-4] + "ss"
    if token.endswith("ss"):
        return token
    if token.endswith("ing") and len(token) > 5:
        return token[:-3]
    if token.endswith("ed") and len(token) > 4:
        return token[:-2]
    if token.endswith("s"):
        return token[:-1]
    return token


def _term_matches(term: str, value: str) -> bool:
    if any(ord(character) > 127 for character in term):
        return term in value
    tokens = set(_tokens(value))
    if term in tokens:
        return True
    stem = _stem(term)
    return any(_stem(token) == stem for token in tokens)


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
    identity = inspect_workspace(project)
    key, kind = _select_index(root, identity)
    query = _validate_text("query", query)
    if limit < 1 or limit > MAX_RESULTS:
        raise MemoryIndexError(f"Search limit must be between 1 and {MAX_RESULTS}")
    if kind == "foreign":
        return {
            "status": "ok",
            "outcome": "needs_link",
            "previous_key": key,
            "results": [],
            "stale_pointers": [],
            "degraded": False,
            "hint": LINK_HINT,
        }
    local_keys = _local_index_keys(root, identity)
    stale_pointers: list[dict[str, str]] = []
    if not local_keys:
        outcome = "no_index"
        results: list[dict[str, Any]] = []
        degraded = False
    else:
        ranked: list[tuple[int, dict[str, Any]]] = []
        seen_ids: set[str] = set()
        for index_key in local_keys:
            index = _load_index(root, index_key)
            if index is None:
                continue
            for entry in index["entries"]:
                if entry["status"] != "current" or entry["id"] in seen_ids:
                    continue
                score = _score(entry, query)
                if score <= 0:
                    continue
                try:
                    _resolve_indexed_source(
                        project,
                        entry["source"],
                        must_exist=True,
                        source_base=_source_base_for(entry, identity, index_key),
                    )
                except MemoryIndexError as exc:
                    stale_pointers.append(
                        {"id": entry["id"], "source": entry["source"], "error": str(exc)}
                    )
                    continue
                seen_ids.add(entry["id"])
                ranked.append((score, entry))
        ranked.sort(key=lambda item: (-item[0], item[1]["topic"].casefold(), item[1]["id"]))
        results = [{**entry, "score": score} for score, entry in ranked[:limit]]
        degraded = bool(stale_pointers)
        if results:
            outcome = "matches"
        elif stale_pointers:
            outcome = "degraded"
        else:
            outcome = "no_relevant_records"
    return {
        "status": "ok",
        "outcome": outcome,
        "results": results,
        "stale_pointers": stale_pointers,
        "degraded": degraded,
        "hint": DEGRADED_HINT if degraded else SEARCH_HINTS.get(outcome),
    }


def list_entries(state_root: Path, project: Path, *, include_inactive: bool = False) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project)
    key, kind = _select_index(root, identity)
    if kind == "foreign":
        return {"status": "ok", "outcome": "needs_link", "previous_key": key,
                "entries": [], "hint": LINK_HINT}
    local_keys = _local_index_keys(root, identity)
    if not local_keys:
        return {"status": "ok", "outcome": "no_index", "entries": [], "hint": SEED_HINT}
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index_key in local_keys:
        index = _load_index(root, index_key)
        if index is None:
            continue
        for entry in index["entries"]:
            if entry["id"] in seen:
                continue
            if not include_inactive and entry["status"] != "current":
                continue
            seen.add(entry["id"])
            entries.append(entry)
    return {"status": "ok", "outcome": "entries", "entries": entries}


def audit_index(state_root: Path, project: Path) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project)
    key, kind = _select_index(root, identity)
    issues: list[dict[str, str]] = []
    if kind == "foreign":
        return {"status": "ok", "outcome": "needs_link", "previous_key": key,
                "issues": [], "hint": LINK_HINT}
    local_keys = _local_index_keys(root, identity)
    if not local_keys:
        return {"status": "ok", "outcome": "no_index", "issues": [], "hint": SEED_HINT}
    seen: set[str] = set()
    for index_key in local_keys:
        index = _load_index(root, index_key)
        if index is None:
            continue
        for entry in index["entries"]:
            if entry["id"] in seen:
                continue
            seen.add(entry["id"])
            try:
                _, path = _resolve_indexed_source(
                    project,
                    entry["source"],
                    must_exist=True,
                    source_base=_source_base_for(entry, identity, index_key),
                )
            except MemoryIndexError as exc:
                issues.append({"id": entry["id"], "source": entry["source"], "error": str(exc)})
                continue
            if _heading_anchor_status(path, entry.get("anchor", "")) == "missing":
                issues.append(
                    {
                        "id": entry["id"],
                        "source": entry["source"],
                        "error": "Heading or exact-line anchor was not found",
                    }
                )
    return {
        "status": "ok",
        "outcome": "issues" if issues else "valid",
        "issues": issues,
        "hint": AUDIT_HINT if issues else None,
    }


SEED_FILES = (
    "AGENTS.md",
    "docs/architecture.md",
)
SEED_DIRECTORIES = (
    "docs/decisions",
    "docs/contracts",
)
SKIP_SEED_NAMES = {"readme.md", "readme.rst", "readme.txt"}


def _first_heading(path: Path) -> tuple[str, str]:
    """Return the full first non-blank heading and its exact-line anchor.

    A heading longer than the anchor limit gets no anchor, since a truncated
    anchor could never match the whole heading line during audit.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise MemoryIndexError(f"Cannot read seed source: {path}") from exc
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not match:
            continue
        title = match.group(1).strip()
        if title:
            return title, title if len(title) <= FIELD_LIMITS["anchor"] else ""
    return path.stem.replace("-", " ").strip() or path.stem, ""


def _seed_keywords(title: str) -> list[str]:
    keywords: list[str] = []
    seen: set[str] = set()
    for token in _tokens(title):
        if not token or len(token) > MAX_KEYWORD_CHARS:
            continue
        key = token.casefold()
        if key in seen:
            continue
        seen.add(key)
        keywords.append(token)
        if len(keywords) == 8:
            break
    return keywords


def _seed_sources(project: Path) -> list[str]:
    identity = inspect_workspace(project)
    root = identity.git_root
    found: list[str] = []
    for relative in SEED_FILES:
        try:
            stored, path = _resolve_indexed_source(root, relative, must_exist=True)
        except MemoryIndexError:
            continue
        if path.name.casefold() in SKIP_SEED_NAMES:
            continue
        found.append(stored)
    for directory in SEED_DIRECTORIES:
        folder = root.joinpath(*PurePosixPath(directory).parts)
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            if not path.is_file() or _is_reparse_point(path):
                continue
            if path.name.casefold() in SKIP_SEED_NAMES:
                continue
            try:
                stored = path.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                continue
            found.append(stored)
    unique: list[str] = []
    seen: set[str] = set()
    for item in found:
        if item in seen:
            continue
        seen.add(item)
        unique.append(item)
    return unique


def seed_index(
    state_root: Path,
    project: Path,
    *,
    apply: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project)
    existing: set[str] = set()
    for index_key in _local_index_keys(root, identity):
        loaded = _load_index(root, index_key)
        if loaded is None:
            continue
        for entry in loaded["entries"]:
            if entry["status"] != "current":
                continue
            canonical = _indexed_repo_source(entry, identity, index_key)
            if canonical:
                existing.add(canonical)
    candidates: list[dict[str, Any]] = []
    for source in _seed_sources(project):
        path = identity.git_root.joinpath(*PurePosixPath(source).parts)
        title, anchor = _first_heading(path)
        kind = "major_decision" if source.startswith("docs/decisions/") else "current_contract"
        candidates.append(
            {
                "kind": kind,
                "topic": title[: FIELD_LIMITS["topic"]].strip(),
                "source": source,
                "scope": source,
                "keywords": _seed_keywords(title),
                "anchor": anchor,
                "already_indexed": source in existing,
            }
        )
    if not apply:
        return {
            "status": "ok",
            "outcome": "preview",
            "candidates": candidates,
            "registered": [],
        }
    # Validate every pending pointer before the single write, so one bad source
    # cannot leave a partially seeded index behind.
    current_time = now or utc_now()
    registered = [
        _prepare_entry(
            identity.git_root,
            kind=item["kind"],
            topic=item["topic"],
            source=item["source"],
            scope=item["scope"],
            keywords=item["keywords"],
            anchor=item["anchor"],
            current_time=current_time,
        )
        for item in candidates
        if not item["already_indexed"]
    ]
    if registered:
        _store_entries(root, identity.git_root, registered, current_time)
    return {
        "status": "ok",
        "outcome": "seeded",
        "candidates": candidates,
        "registered": registered,
    }


def _entry_index(
    root: Path, project: Path, identity, entry_id: str
) -> tuple[str, dict[str, Any]]:
    found: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for key in _local_index_keys(root, identity):
        index = _load_index(root, key)
        if index is None:
            continue
        entry = next((item for item in index["entries"] if item["id"] == entry_id), None)
        if entry is None:
            continue
        found.append((key, index, entry))
    if not found:
        raise MemoryIndexError(f"Project-memory entry not found: {entry_id}")
    for key, index, entry in found:
        try:
            _resolve_indexed_source(
                project,
                entry["source"],
                must_exist=True,
                source_base=_source_base_for(entry, identity, key),
            )
            return key, index
        except MemoryIndexError:
            continue
    return found[0][0], found[0][1]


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
    identity = inspect_workspace(project)
    if not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError(f"Invalid project-memory entry id: {entry_id!r}")
    if not isinstance(status, str) or status not in {"superseded", "historical"}:
        raise MemoryIndexError("Retired status must be superseded or historical")
    if superseded_by is not None and not ID_PATTERN.fullmatch(superseded_by):
        raise MemoryIndexError("superseded_by must be a project-memory entry id")
    current_time = now or utc_now()
    with state_lock(root):
        key, index = _entry_index(root, project, identity, entry_id)
        entry = next(item for item in index["entries"] if item["id"] == entry_id)
        entry["status"] = status
        entry["superseded_by"] = superseded_by
        entry["updated_at"] = format_time(current_time)
        index["updated_at"] = format_time(current_time)
        _atomic_json_write(root, _index_path(root, key), index, index=True)
    return entry


def remove_entry(state_root: Path, project: Path, entry_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project)
    if not ID_PATTERN.fullmatch(entry_id):
        raise MemoryIndexError(f"Invalid project-memory entry id: {entry_id!r}")
    current_time = now or utc_now()
    with state_lock(root):
        key, index = _entry_index(root, project, identity, entry_id)
        index["entries"] = [item for item in index["entries"] if item["id"] != entry_id]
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

    seed = subparsers.add_parser("seed")
    _add_common(seed)
    seed.add_argument("--apply", action="store_true")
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
        elif args.command == "seed":
            result = seed_index(args.state_root, args.project, apply=args.apply)
        else:
            result = remove_entry(args.state_root, args.project, args.entry_id)
        print(json.dumps({"result": result}, ensure_ascii=False, indent=2))
        return 0
    except MemoryIndexError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
