#!/usr/bin/env python3
"""Maintain a bounded private profile discovered without modifying a project."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Iterator


SCHEMA_VERSION = 1
STATE_DIR_NAME = "project-adapters"
MAX_RECORDS = 200
MAX_RECORD_BYTES = 32 * 1024
MAX_STORE_BYTES = 2 * 1024 * 1024
MAX_AUTHORITY_SOURCES = 16
MAX_BUILD_SOURCES = 16
MAX_COMMANDS = 12
MAX_SOURCE_CHARS = 300
LOCK_TIMEOUT_SECONDS = 10
LOCK_STALE_SECONDS = 60

PROFILE_FIELDS = {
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
IDENTITY_KINDS = {"explicit", "git_remote", "git_root_commit", "local_path"}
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


def _inside_git_repository(path: Path) -> bool:
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return True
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
        project = validate_project(project)
        if _is_within(resolved, project) or _is_within(project, resolved):
            raise AdapterError("Project-adapter state must remain outside the project")
    if _inside_git_repository(resolved):
        raise AdapterError("Project-adapter state root inside a Git repository is rejected")
    return resolved


def _git_text(project: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, OSError, subprocess.SubprocessError, UnicodeError):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def project_identity(project: Path, explicit_id: str | None = None) -> tuple[str, str]:
    project = validate_project(project)
    if explicit_id is not None:
        explicit_id = explicit_id.strip()
        if not explicit_id or len(explicit_id) > 160:
            raise AdapterError("Explicit project id must contain 1 to 160 characters")
        basis = f"explicit\0{explicit_id}"
        kind = "explicit"
    else:
        remote = _git_text(project, "config", "--get", "remote.origin.url")
        root_commit = _git_text(project, "rev-list", "--max-parents=0", "--all")
        if remote:
            basis = f"git-remote\0{remote.casefold()}"
            kind = "git_remote"
        elif root_commit:
            commits = sorted(line.strip() for line in root_commit.splitlines() if line.strip())
            basis = f"git-root\0{commits[0]}"
            kind = "git_root_commit"
        else:
            basis = f"local-path\0{os.path.normcase(str(project))}"
            kind = "local_path"
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:24], kind


def stored_identity(root: Path, project: Path, explicit_id: str | None = None) -> tuple[str, str]:
    """Reuse a pre-remote profile without writing during lookup; reject ambiguity."""
    key, kind = project_identity(project, explicit_id)
    alias_path = root / "identity-links.json"
    _assert_no_reparse_points(alias_path, "identity links")
    linked = key
    if alias_path.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("harness_identity_links", Path(__file__).resolve().parents[2] / "work-governance/scripts/identity_links.py")
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            linked = module.resolve(root, key)
        except (ValueError, OSError) as exc:
            raise AdapterError(f"Cannot resolve project identity: {exc}") from exc
    if linked != key:
        profile = _read_profile(_record_path(root, linked), project, linked)
        if profile is None:
            raise AdapterError("Linked project profile is missing")
        return linked, profile["identity_kind"]
    if explicit_id is None and kind == "git_remote":
        roots = _git_text(project, "rev-list", "--max-parents=0", "--all")
        if roots:
            candidates = sorted(set(roots.splitlines()))
            legacy = hashlib.sha256(f"git-root\0{candidates[0]}".encode()).hexdigest()[:24]
            if _record_path(root, legacy).exists():
                if len(candidates) != 1 or _record_path(root, key).exists():
                    raise AdapterError("Ambiguous project identity; use an explicit identity link")
                return legacy, "git_root_commit"
    return key, kind


def _normal_source(project: Path, relative: str, *, must_exist: bool = True) -> tuple[str, Path]:
    if not isinstance(relative, str) or not relative or len(relative) > MAX_SOURCE_CHARS:
        raise AdapterError("Invalid project-relative source")
    value = PurePosixPath(relative.replace("\\", "/"))
    if value.is_absolute() or ".." in value.parts or not value.parts:
        raise AdapterError(f"Unsafe project-relative source: {relative!r}")
    path = project.joinpath(*value.parts)
    _assert_no_reparse_points(path, "project-adapter source")
    resolved = path.resolve(strict=False)
    if not _is_within(resolved, project):
        raise AdapterError(f"Project-adapter source escapes the project: {relative!r}")
    if must_exist and (not resolved.is_file() or _is_reparse_point(path)):
        raise AdapterError(f"Project-adapter source is not a normal file: {relative}")
    return value.as_posix(), resolved


def _existing_sources(project: Path, candidates: tuple[str, ...], limit: int) -> list[str]:
    sources: list[str] = []
    for relative in candidates:
        try:
            normalized, _ = _normal_source(project, relative)
        except AdapterError:
            continue
        sources.append(normalized)
        if len(sources) == limit:
            break
    return sources


def _stack_signals(build_sources: list[str]) -> list[str]:
    names = set(build_sources)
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


def _node_commands(project: Path, build_sources: list[str]) -> list[dict[str, Any]]:
    if "package.json" not in build_sources:
        return []
    _, package_path = _normal_source(project, "package.json")
    if package_path.stat().st_size > 256 * 1024:
        return []
    try:
        value = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    scripts = value.get("scripts", {}) if isinstance(value, dict) else {}
    if not isinstance(scripts, dict):
        return []
    if "pnpm-lock.yaml" in build_sources:
        prefix = ["pnpm", "run"]
    elif "yarn.lock" in build_sources:
        prefix = ["yarn"]
    elif "bun.lock" in build_sources:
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
            commands.append({"kind": kind, "argv": [*prefix, name], "source": "package.json"})
    return commands


def _generated_commands(project: Path, build_sources: list[str]) -> list[dict[str, Any]]:
    commands = _node_commands(project, build_sources)
    names = set(build_sources)
    if "pytest.ini" in names or "tox.ini" in names or (project / "tests").is_dir():
        source = "pytest.ini" if "pytest.ini" in names else "tox.ini" if "tox.ini" in names else "pyproject.toml"
        if source in names:
            commands.append({"kind": "test", "argv": ["python", "-m", "pytest"], "source": source})
    if "pyproject.toml" in names:
        try:
            import tomllib

            value = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            value = {}
        tool = value.get("tool", {}) if isinstance(value, dict) else {}
        if isinstance(tool, dict) and "ruff" in tool:
            commands.append({"kind": "lint", "argv": ["python", "-m", "ruff", "check", "."], "source": "pyproject.toml"})
        if isinstance(tool, dict) and "mypy" in tool:
            commands.append({"kind": "typecheck", "argv": ["python", "-m", "mypy", "."], "source": "pyproject.toml"})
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
    root.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(root, "project-adapter state root")
    lock = root / ".lock"
    deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
    while True:
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > LOCK_STALE_SECONDS:
                    lock.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                raise AdapterError("Timed out waiting for project-adapter state lock")
            time.sleep(0.05)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def _validate_command(value: Any, project: Path, *, must_exist: bool) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {"kind", "argv", "source"}:
        raise AdapterError("Invalid project-adapter command")
    if value["kind"] not in COMMAND_KINDS:
        raise AdapterError("Invalid project-adapter command kind")
    argv = value["argv"]
    if not isinstance(argv, list) or not argv or len(argv) > 12:
        raise AdapterError("Invalid project-adapter command argv")
    if any(not isinstance(item, str) or not item or len(item) > 120 for item in argv):
        raise AdapterError("Invalid project-adapter command argument")
    source, _ = _normal_source(project, value["source"], must_exist=must_exist)
    return {"kind": value["kind"], "argv": argv, "source": source}


def _validate_profile(value: Any, project: Path, key: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != PROFILE_FIELDS:
        raise AdapterError("Invalid project-adapter profile fields")
    if type(value.get("schema_version")) is not int or value["schema_version"] != SCHEMA_VERSION:
        raise AdapterError("Unsupported project-adapter schema")
    if value.get("project_key") != key or value.get("identity_kind") not in IDENTITY_KINDS:
        raise AdapterError("Invalid project-adapter identity")
    if value.get("status") != "current":
        raise AdapterError("Invalid project-adapter status")
    validated = dict(value)
    for field, limit in (("authority_sources", MAX_AUTHORITY_SOURCES), ("build_sources", MAX_BUILD_SOURCES)):
        sources = value.get(field)
        if not isinstance(sources, list) or len(sources) > limit or len(sources) != len(set(sources)):
            raise AdapterError(f"Invalid project-adapter {field}")
        validated[field] = [_normal_source(project, source, must_exist=False)[0] for source in sources]
    stacks = value.get("stacks")
    if (
        not isinstance(stacks, list)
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
    key, identity_kind = stored_identity(root, project, explicit_id)
    path = _record_path(root, key)
    current_time = now or utc_now()
    authority_sources = _existing_sources(project, AUTHORITY_CANDIDATES, MAX_AUTHORITY_SOURCES)
    build_sources = _existing_sources(project, BUILD_CANDIDATES, MAX_BUILD_SOURCES)
    with state_lock(root):
        key, identity_kind = stored_identity(root, project, explicit_id)
        path = _record_path(root, key)
        previous = _read_profile(path, project, key)
        profile = {
            "schema_version": SCHEMA_VERSION,
            "project_key": key,
            "identity_kind": identity_kind,
            "status": "current",
            "authority_sources": authority_sources,
            "build_sources": build_sources,
            "stacks": _stack_signals(build_sources),
            "commands": _generated_commands(project, build_sources),
            "discovered_at": previous["discovered_at"] if previous else format_time(current_time),
            "updated_at": format_time(current_time),
        }
        _write_profile(root, path, profile)
    return {"status": "ok", "outcome": "updated" if previous else "created", "profile": profile}


def show(state_root: Path, project: Path, *, explicit_id: str | None = None) -> dict[str, Any]:
    project = validate_project(project)
    root = validate_state_root(state_root, project)
    key, _ = stored_identity(root, project, explicit_id)
    profile = _read_profile(_record_path(root, key), project, key)
    return {
        "status": "ok",
        "outcome": "profile" if profile else "no_adapter",
        "profile": profile,
    }


def audit(state_root: Path, project: Path, *, explicit_id: str | None = None) -> dict[str, Any]:
    project = validate_project(project)
    root = validate_state_root(state_root, project)
    key, _ = stored_identity(root, project, explicit_id)
    path = _record_path(root, key)
    if not path.exists():
        return {"status": "ok", "outcome": "no_adapter", "issues": []}
    try:
        profile = _read_profile(path, project, key)
    except AdapterError as exc:
        return {"status": "ok", "outcome": "issues", "issues": [str(exc)]}
    if profile is None:
        return {"status": "ok", "outcome": "no_adapter", "issues": []}
    issues: list[str] = []
    authority_sources = _existing_sources(project, AUTHORITY_CANDIDATES, MAX_AUTHORITY_SOURCES)
    build_sources = _existing_sources(project, BUILD_CANDIDATES, MAX_BUILD_SOURCES)
    if profile["authority_sources"] != authority_sources:
        issues.append("Authority-source pointers are stale")
    if profile["build_sources"] != build_sources:
        issues.append("Build-source pointers are stale")
    if profile["stacks"] != _stack_signals(build_sources):
        issues.append("Stack signals are stale")
    if profile["commands"] != _generated_commands(project, build_sources):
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
