#!/usr/bin/env python3
"""Maintain a bounded private profile discovered without modifying a project."""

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
from typing import Any, Iterator


SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
STATE_DIR_NAME = "project-adapters"
MAX_RECORDS = 200
MAX_RECORD_BYTES = 32 * 1024
MAX_STORE_BYTES = 2 * 1024 * 1024
MAX_AUTHORITY_SOURCES = 16
MAX_BUILD_SOURCES = 16
MAX_COMMANDS = 12
MAX_SOURCE_CHARS = 300

PROFILE_FIELDS_V1 = {
    "schema_version",
    "project_key",
    "identity_kind",
    "status",
    "authority_sources",
    "build_sources",
    "stacks",
    "commands",
    "discovered_at",
    "updated_at",
}
PROFILE_FIELDS = {
    *PROFILE_FIELDS_V1,
    "repo_key",
    "workspace_rel",
}
IDENTITY_KINDS = {"explicit", "git_remote", "git_root_commit", "local_path", "local_git"}
COMMAND_KINDS = {"test", "build", "lint", "typecheck"}
STACK_NAMES = {"python", "node", "rust", "go", "java", "containers"}
AUTHORITY_CANDIDATES = (
    "AGENTS.md",
    "README.md",
    "README.rst",
    "README.txt",
    "CONTRIBUTING.md",
    "CONTRIBUTING.rst",
    "docs/architecture.md",
    "docs/decisions/README.md",
)
AUTHORITY_DIRECTORIES = (
    "docs/decisions",
    "docs/contracts",
)
SKIP_AUTHORITY_NAMES = {"readme.md", "readme.rst", "readme.txt"}
LINK_HINT = (
    "Profiles stored under a remote or root-commit key are not this checkout's profile. "
    "Preview the association with link_identity.py --kind adapter --project <path> "
    "--previous-key <previous_key>, then re-run with --apply --expected-key <project_key>."
)
BUILD_CANDIDATES = (
    "pyproject.toml",
    "pytest.ini",
    "tox.ini",
    "setup.cfg",
    "setup.py",
    "requirements.txt",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Dockerfile",
    "compose.yaml",
    "docker-compose.yml",
)


class AdapterError(RuntimeError):
    """Raised when private project discovery cannot proceed safely."""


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


def parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise AdapterError("Invalid project-adapter timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AdapterError(f"Invalid project-adapter timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise AdapterError("Project-adapter timestamp must include a timezone")
    return parsed.astimezone(UTC)


def default_state_root() -> Path:
    harness_home = os.environ.get("PERSONAL_AGENT_HARNESS_HOME")
    if harness_home:
        return Path(harness_home).expanduser() / STATE_DIR_NAME
    xdg_state_home = os.environ.get("XDG_STATE_HOME")
    if xdg_state_home:
        return Path(xdg_state_home).expanduser() / "personal-agent-harness" / STATE_DIR_NAME
    return Path.home() / ".local" / "state" / "personal-agent-harness" / STATE_DIR_NAME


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
    for index, part in enumerate(absolute.parts[1:]):
        current /= part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            break
        except OSError as exc:
            raise AdapterError(f"Cannot inspect {label}: {current}") from exc
        if _is_reparse_point(current):
            raise AdapterError(f"Refusing reparse-point {label}: {current}")
        if index < len(absolute.parts[1:]) - 1 and not stat.S_ISDIR(metadata.st_mode):
            raise AdapterError(f"Non-directory component in {label}: {current}")


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_project(project: Path) -> Path:
    project = _lexical_absolute(project)
    _assert_no_reparse_points(project, "project root")
    if not project.is_dir():
        raise AdapterError(f"Project is not a normal directory: {project}")
    return project.resolve(strict=True)


def validate_state_root(state_root: Path, project: Path | None = None) -> Path:
    root = _lexical_absolute(state_root)
    _assert_no_reparse_points(root, "project-adapter state root")
    resolved = root.resolve(strict=False)
    if resolved.exists() and not resolved.is_dir():
        raise AdapterError(f"State root is not a directory: {resolved}")
    if project is not None:
        project_root = inspect_workspace(project).git_root
        if _is_within(resolved, project_root) or _is_within(project_root, resolved):
            raise AdapterError("Project-adapter state must remain outside the project")
    try:
        _repo_identity().assert_ignored_untracked(resolved)
    except _repo_identity().IdentityError as exc:
        raise AdapterError(str(exc)) from exc
    return resolved


def _git_text(project: Path, *arguments: str) -> str | None:
    return _repo_identity().git_text(project, *arguments)


def inspect_workspace(project: Path, explicit_id: str | None = None):
    project = validate_project(project)
    try:
        return _repo_identity().inspect_workspace(project, explicit_id=explicit_id, git_text_fn=_git_text)
    except _repo_identity().IdentityError as exc:
        raise AdapterError(str(exc)) from exc


def project_identity(project: Path, explicit_id: str | None = None) -> tuple[str, str]:
    identity = inspect_workspace(project, explicit_id)
    return identity.repo_key, identity.identity_kind


def stored_identity(root: Path, project: Path, explicit_id: str | None = None) -> tuple[str, str]:
    """Reuse a pre-remote profile without writing during lookup; reject ambiguity."""
    identity = inspect_workspace(project, explicit_id)
    try:
        linked = _repo_identity().resolve_key(root, identity.workspace_key)
        if linked == identity.workspace_key:
            linked = _repo_identity().resolve_key(root, identity.repo_key)
            if linked == identity.repo_key:
                linked = identity.workspace_key
    except _repo_identity().IdentityError as exc:
        raise AdapterError(str(exc)) from exc
    if linked not in {identity.workspace_key, identity.repo_key}:
        profile = _read_profile(_record_path(root, linked), identity.git_root, linked)
        if profile is None:
            raise AdapterError("Linked project profile is missing")
        return linked, profile["identity_kind"]
    path = _profile_path(root, identity)
    if path.exists():
        return path.stem, identity.identity_kind
    fallbacks: list[tuple[str, str]] = []
    if identity.remote_key:
        fallbacks.append((identity.remote_key, "git_remote"))
    if identity.root_commit_key:
        fallbacks.append((identity.root_commit_key, "git_root_commit"))
    hits = [(key, kind) for key, kind in fallbacks if _record_path(root, key).exists()]
    if len(hits) > 1:
        raise AdapterError("Ambiguous project identity; use an explicit identity link")
    if len(hits) == 1:
        return hits[0]
    return identity.workspace_key, identity.identity_kind


def link_destination_key(project: Path, explicit_id: str | None = None) -> str:
    """Workspace identity that a new association should own, not a compatibility hit."""
    return inspect_workspace(project, explicit_id).workspace_key


def _already_linked(root: Path, identity, key: str) -> bool:
    try:
        return (
            _repo_identity().resolve_key(root, identity.workspace_key) == key
            or _repo_identity().resolve_key(root, identity.repo_key) == key
        )
    except _repo_identity().IdentityError:
        return False


def _profile_path(root: Path, identity) -> Path:
    workspace = _record_path(root, identity.workspace_key)
    if workspace.exists() or identity.workspace_rel:
        return workspace
    legacy = _record_path(root, identity.repo_key)
    if legacy.exists():
        return legacy
    return workspace


def _normal_source(root: Path, relative: str, *, must_exist: bool = True) -> tuple[str, Path]:
    if not isinstance(relative, str) or not relative or len(relative) > MAX_SOURCE_CHARS:
        raise AdapterError("Invalid project-relative source")
    value = PurePosixPath(relative.replace("\\", "/"))
    if value.is_absolute() or ".." in value.parts or not value.parts:
        raise AdapterError(f"Unsafe project-relative source: {relative!r}")
    path = root.joinpath(*value.parts)
    _assert_no_reparse_points(path, "project-adapter source")
    resolved = path.resolve(strict=False)
    if not _is_within(resolved, root):
        raise AdapterError(f"Project-adapter source escapes the project: {relative!r}")
    if must_exist and (not resolved.is_file() or _is_reparse_point(path)):
        raise AdapterError(f"Project-adapter source is not a normal file: {relative}")
    return value.as_posix(), resolved


def _walk_levels(project: Path, git_root: Path) -> list[tuple[str, Path]]:
    levels: list[tuple[str, Path]] = []
    current = project
    git_root = git_root.resolve()
    while True:
        try:
            relative = current.resolve().relative_to(git_root).as_posix()
        except ValueError:
            break
        prefix = "" if relative in {".", ""} else relative
        levels.append((prefix, current))
        if current.resolve() == git_root:
            break
        parent = current.parent
        if parent == current:
            break
        current = parent
    return levels


def _existing_sources(project: Path, candidates: tuple[str, ...], limit: int) -> list[str]:
    return _existing_sources_from(project, project, candidates, limit)


def _existing_sources_from(
    project: Path,
    git_root: Path,
    candidates: tuple[str, ...],
    limit: int,
) -> list[str]:
    sources: list[str] = []
    seen: set[str] = set()
    for prefix, level in _walk_levels(project, git_root):
        for relative in candidates:
            repo_relative = f"{prefix}/{relative}" if prefix else relative
            if repo_relative in seen:
                continue
            try:
                normalized, _ = _normal_source(git_root, repo_relative)
            except AdapterError:
                continue
            sources.append(normalized)
            seen.add(normalized)
            if len(sources) == limit:
                return sources
    if candidates is AUTHORITY_CANDIDATES or "AGENTS.md" in candidates:
        sources.extend(_authority_directory_sources(git_root, limit - len(sources), seen))
    return sources


def _authority_directory_sources(git_root: Path, remaining: int, seen: set[str]) -> list[str]:
    extra: list[str] = []
    if remaining <= 0:
        return extra
    for directory in AUTHORITY_DIRECTORIES:
        folder = git_root.joinpath(*PurePosixPath(directory).parts)
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            if not path.is_file() or _is_reparse_point(path):
                continue
            if path.name.casefold() in SKIP_AUTHORITY_NAMES:
                continue
            try:
                relative = path.resolve().relative_to(git_root.resolve()).as_posix()
                normalized, _ = _normal_source(git_root, relative)
            except (ValueError, AdapterError):
                continue
            if normalized in seen:
                continue
            extra.append(normalized)
            seen.add(normalized)
            if len(extra) == remaining:
                return extra
    return extra


def _stack_signals(build_sources: list[str]) -> list[str]:
    names = {PurePosixPath(item).name for item in build_sources}
    stacks: set[str] = set()
    if names & {"pyproject.toml", "pytest.ini", "tox.ini", "setup.cfg", "setup.py", "requirements.txt"}:
        stacks.add("python")
    if "package.json" in names:
        stacks.add("node")
    if "Cargo.toml" in names:
        stacks.add("rust")
    if "go.mod" in names:
        stacks.add("go")
    if names & {"pom.xml", "build.gradle", "build.gradle.kts"}:
        stacks.add("java")
    if names & {"Dockerfile", "compose.yaml", "docker-compose.yml"}:
        stacks.add("containers")
    return sorted(stacks)


def _package_manifest(build_sources: list[str]) -> str | None:
    for source in build_sources:
        name = PurePosixPath(source).name
        if name == "package.json":
            return source
    return None


def _node_commands(project: Path, build_sources: list[str]) -> list[dict[str, Any]]:
    manifest = _package_manifest(build_sources)
    if manifest is None:
        return []
    _, package_path = _normal_source(project, manifest)
    if package_path.stat().st_size > 256 * 1024:
        return []
    try:
        value = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    scripts = value.get("scripts", {}) if isinstance(value, dict) else {}
    if not isinstance(scripts, dict):
        return []
    lock_names = {PurePosixPath(item).name for item in build_sources}
    if "pnpm-lock.yaml" in lock_names:
        prefix = ["pnpm", "run"]
    elif "yarn.lock" in lock_names:
        prefix = ["yarn"]
    elif "bun.lock" in lock_names:
        prefix = ["bun", "run"]
    else:
        prefix = ["npm", "run"]
    commands: list[dict[str, Any]] = []
    for kind, names in (
        ("test", ("test",)),
        ("build", ("build",)),
        ("lint", ("lint", "check")),
        ("typecheck", ("typecheck", "type-check")),
    ):
        name = next((candidate for candidate in names if isinstance(scripts.get(candidate), str)), None)
        if name:
            commands.append({"kind": kind, "argv": [*prefix, name], "source": manifest})
    return commands


def _generated_commands(project: Path, build_sources: list[str]) -> list[dict[str, Any]]:
    commands = _node_commands(project, build_sources)
    names = set(build_sources)
    pytest_source = next(
        (item for item in build_sources if PurePosixPath(item).name in {"pytest.ini", "tox.ini", "pyproject.toml"}),
        None,
    )
    tests_dir = any(
        (project.joinpath(*PurePosixPath(item).parent.parts) / "tests").is_dir()
        for item in build_sources
        if "/" in item
    ) or (project / "tests").is_dir()
    if pytest_source and (
        PurePosixPath(pytest_source).name in {"pytest.ini", "tox.ini"} or tests_dir or "pyproject.toml" in names
    ):
        if PurePosixPath(pytest_source).name in {"pytest.ini", "tox.ini"} or tests_dir:
            commands.append({"kind": "test", "argv": ["python", "-m", "pytest"], "source": pytest_source})
    pyproject = next((item for item in build_sources if PurePosixPath(item).name == "pyproject.toml"), None)
    if pyproject:
        try:
            import tomllib

            _, pyproject_path = _normal_source(project, pyproject)
            value = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError, AdapterError):
            value = {}
        tool = value.get("tool", {}) if isinstance(value, dict) else {}
        if isinstance(tool, dict) and "ruff" in tool:
            commands.append({"kind": "lint", "argv": ["python", "-m", "ruff", "check", "."], "source": pyproject})
        if isinstance(tool, dict) and "mypy" in tool:
            commands.append({"kind": "typecheck", "argv": ["python", "-m", "mypy", "."], "source": pyproject})
    cargo = next((item for item in build_sources if PurePosixPath(item).name == "Cargo.toml"), None)
    if cargo and not any(command["kind"] == "test" for command in commands):
        commands.append({"kind": "test", "argv": ["cargo", "test"], "source": cargo})
    gomod = next((item for item in build_sources if PurePosixPath(item).name == "go.mod"), None)
    if gomod and not any(command["kind"] == "test" for command in commands):
        commands.append({"kind": "test", "argv": ["go", "test", "./..."], "source": gomod})
    unique: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    for command in commands:
        key = tuple(command["argv"])
        if key not in seen:
            seen.add(key)
            unique.append(command)
    return unique[:MAX_COMMANDS]


def _record_path(root: Path, key: str) -> Path:
    return root / "profiles" / f"{key}.json"


def _store_size(root: Path, replacing: Path | None = None) -> int:
    profiles = root / "profiles"
    if not profiles.exists():
        return 0
    total = 0
    for path in profiles.glob("*.json"):
        if replacing is not None and path == replacing:
            continue
        if _is_reparse_point(path) or not path.is_file():
            raise AdapterError(f"Unsafe project-adapter record: {path}")
        total += path.stat().st_size
    return total


@contextmanager
def state_lock(root: Path) -> Iterator[None]:
    _assert_no_reparse_points(root, "project-adapter state root")
    with _repo_identity().process_lock(
        root,
        error_type=AdapterError,
        busy_message="Timed out waiting for project-adapter state lock",
        label="project-adapter",
    ):
        yield


def _validate_command(value: Any, project: Path, *, must_exist: bool) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {"kind", "argv", "source"}:
        raise AdapterError("Invalid project-adapter command")
    if not isinstance(value["kind"], str) or value["kind"] not in COMMAND_KINDS:
        raise AdapterError("Invalid project-adapter command kind")
    argv = value["argv"]
    if not isinstance(argv, list) or not argv or len(argv) > 12:
        raise AdapterError("Invalid project-adapter command argv")
    if any(not isinstance(item, str) or not item or len(item) > 120 for item in argv):
        raise AdapterError("Invalid project-adapter command argument")
    source, _ = _normal_source(project, value["source"], must_exist=must_exist)
    return {"kind": value["kind"], "argv": argv, "source": source}


def _validate_profile(value: Any, project: Path, key: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AdapterError("Invalid project-adapter profile fields")
    if type(value.get("schema_version")) is not int:
        raise AdapterError("Unsupported project-adapter schema")
    schema = value["schema_version"]
    if schema == LEGACY_SCHEMA_VERSION:
        expected_fields = PROFILE_FIELDS_V1
    elif schema == SCHEMA_VERSION:
        expected_fields = PROFILE_FIELDS
    else:
        raise AdapterError("Unsupported project-adapter schema")
    if set(value) != expected_fields:
        raise AdapterError("Invalid project-adapter profile fields")
    if (value.get("project_key") != key
            or not isinstance(value.get("identity_kind"), str)
            or value["identity_kind"] not in IDENTITY_KINDS):
        raise AdapterError("Invalid project-adapter identity")
    if value.get("status") != "current":
        raise AdapterError("Invalid project-adapter status")
    if schema == SCHEMA_VERSION:
        repo_key = value.get("repo_key")
        workspace_rel = value.get("workspace_rel")
        if not isinstance(repo_key, str) or not re.fullmatch(r"[0-9a-f]{24}", repo_key):
            raise AdapterError("Invalid project-adapter repo key")
        if not isinstance(workspace_rel, str) or len(workspace_rel) > 300:
            raise AdapterError("Invalid project-adapter workspace_rel")
        if ".." in PurePosixPath(workspace_rel).parts or PurePosixPath(workspace_rel).is_absolute():
            raise AdapterError("Invalid project-adapter workspace_rel")
    validated = dict(value)
    for field, limit in (("authority_sources", MAX_AUTHORITY_SOURCES), ("build_sources", MAX_BUILD_SOURCES)):
        sources = value.get(field)
        if (not isinstance(sources, list) or len(sources) > limit
                or any(not isinstance(source, str) for source in sources)
                or len(sources) != len(set(sources))):
            raise AdapterError(f"Invalid project-adapter {field}")
        validated[field] = [_normal_source(project, source, must_exist=False)[0] for source in sources]
    stacks = value.get("stacks")
    if (
        not isinstance(stacks, list)
        or any(not isinstance(item, str) for item in stacks)
        or stacks != sorted(set(stacks))
        or any(item not in STACK_NAMES for item in stacks)
    ):
        raise AdapterError("Invalid project-adapter stacks")
    commands = value.get("commands")
    if not isinstance(commands, list) or len(commands) > MAX_COMMANDS:
        raise AdapterError("Invalid project-adapter commands")
    validated["commands"] = [_validate_command(command, project, must_exist=False) for command in commands]
    discovered_at = parse_time(value.get("discovered_at"))
    updated_at = parse_time(value.get("updated_at"))
    if updated_at < discovered_at:
        raise AdapterError("Project-adapter update precedes discovery")
    return validated


def _read_profile(path: Path, project: Path, key: str) -> dict[str, Any] | None:
    if not path.exists():
        return None
    if _is_reparse_point(path) or not path.is_file() or path.stat().st_size > MAX_RECORD_BYTES:
        raise AdapterError(f"Project-adapter record is not a normal bounded file: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdapterError(f"Cannot read project-adapter record: {path}") from exc
    return _validate_profile(value, project, key)


def _write_profile(root: Path, path: Path, profile: dict[str, Any]) -> None:
    data = json.dumps(profile, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"
    if len(data) > MAX_RECORD_BYTES:
        raise AdapterError(f"Project-adapter profile exceeds {MAX_RECORD_BYTES} bytes")
    profile_count = sum(1 for item in (root / "profiles").glob("*.json") if item != path)
    if profile_count >= MAX_RECORDS:
        raise AdapterError(f"Project-adapter store exceeds {MAX_RECORDS} profiles")
    if _store_size(root, replacing=path) + len(data) > MAX_STORE_BYTES:
        raise AdapterError(f"Project-adapter store exceeds {MAX_STORE_BYTES} bytes")
    path.parent.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(path, "project-adapter record")
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def discover(
    state_root: Path,
    project: Path,
    *,
    explicit_id: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    project = validate_project(project)
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project, explicit_id)
    current_time = now or utc_now()
    authority_sources = _existing_sources_from(
        project, identity.git_root, AUTHORITY_CANDIDATES, MAX_AUTHORITY_SOURCES
    )
    build_sources = _existing_sources_from(project, identity.git_root, BUILD_CANDIDATES, MAX_BUILD_SOURCES)
    with state_lock(root):
        key, identity_kind = stored_identity(root, project, explicit_id)
        if (
            identity_kind in {"git_remote", "git_root_commit"}
            and key in {identity.remote_key, identity.root_commit_key}
            and not _already_linked(root, identity, key)
        ):
            return {
                "status": "ok",
                "outcome": "needs_link",
                "previous_key": key,
                "profile": None,
                "hint": LINK_HINT,
            }
        path = _record_path(root, key)
        if not path.exists():
            previous = None
        else:
            previous = _read_profile(path, identity.git_root, key)
        profile = {
            "schema_version": SCHEMA_VERSION,
            "project_key": key,
            "repo_key": identity.repo_key,
            "workspace_rel": identity.workspace_rel,
            "identity_kind": identity_kind,
            "status": "current",
            "authority_sources": authority_sources,
            "build_sources": build_sources,
            "stacks": _stack_signals(build_sources),
            "commands": _generated_commands(identity.git_root, build_sources),
            "discovered_at": previous["discovered_at"] if previous else format_time(current_time),
            "updated_at": format_time(current_time),
        }
        _write_profile(root, path, profile)
    return {"status": "ok", "outcome": "updated" if previous else "created", "profile": profile}


def show(state_root: Path, project: Path, *, explicit_id: str | None = None) -> dict[str, Any]:
    project = validate_project(project)
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project, explicit_id)
    key, identity_kind = stored_identity(root, project, explicit_id)
    if (
        identity_kind in {"git_remote", "git_root_commit"}
        and key in {identity.remote_key, identity.root_commit_key}
        and not _already_linked(root, identity, key)
    ):
        return {
            "status": "ok",
            "outcome": "needs_link",
            "previous_key": key,
            "profile": None,
            "hint": LINK_HINT,
        }
    profile = _read_profile(_record_path(root, key), identity.git_root, key)
    if profile is None:
        for previous_key in (identity.remote_key, identity.root_commit_key):
            if previous_key and _record_path(root, previous_key).exists():
                return {
                    "status": "ok",
                    "outcome": "needs_link",
                    "previous_key": previous_key,
                    "profile": None,
                    "hint": LINK_HINT,
                }
    return {
        "status": "ok",
        "outcome": "profile" if profile else "no_adapter",
        "profile": profile,
    }


def audit(state_root: Path, project: Path, *, explicit_id: str | None = None) -> dict[str, Any]:
    project = validate_project(project)
    root = validate_state_root(state_root, project)
    identity = inspect_workspace(project, explicit_id)
    key, _ = stored_identity(root, project, explicit_id)
    path = _record_path(root, key)
    if not path.exists():
        return {"status": "ok", "outcome": "no_adapter", "issues": []}
    try:
        profile = _read_profile(path, identity.git_root, key)
    except AdapterError as exc:
        return {"status": "ok", "outcome": "issues", "issues": [str(exc)]}
    if profile is None:
        return {"status": "ok", "outcome": "no_adapter", "issues": []}
    issues: list[str] = []
    authority_sources = _existing_sources_from(
        project, identity.git_root, AUTHORITY_CANDIDATES, MAX_AUTHORITY_SOURCES
    )
    build_sources = _existing_sources_from(project, identity.git_root, BUILD_CANDIDATES, MAX_BUILD_SOURCES)
    if profile["authority_sources"] != authority_sources:
        issues.append("Authority-source pointers are stale")
    if profile["build_sources"] != build_sources:
        issues.append("Build-source pointers are stale")
    if profile["stacks"] != _stack_signals(build_sources):
        issues.append("Stack signals are stale")
    if profile["commands"] != _generated_commands(identity.git_root, build_sources):
        issues.append("Command entrypoints are stale")
    if issues:
        return {"status": "ok", "outcome": "stale", "issues": issues}
    return {"status": "ok", "outcome": "valid", "issues": []}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("discover", "show", "audit"):
        command = subparsers.add_parser(name)
        command.add_argument("--state-root", type=Path, default=default_state_root())
        command.add_argument("--project", type=Path, required=True)
        command.add_argument("--project-id")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "discover":
            result = discover(args.state_root, args.project, explicit_id=args.project_id)
        elif args.command == "show":
            result = show(args.state_root, args.project, explicit_id=args.project_id)
        else:
            result = audit(args.state_root, args.project, explicit_id=args.project_id)
        print(json.dumps({"result": result}, ensure_ascii=False, indent=2))
        return 0
    except AdapterError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
