#!/usr/bin/env python3
"""Install the small Codex adapter without taking ownership of CODEX_HOME."""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import os
import re
import shutil
import errno
import stat
import sys
import tempfile
import time
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_NAME = ".personal-agent-harness-state.json"
BACKUP_DIR_NAME = ".personal-agent-harness-backups"
TRANSACTION_NAME = ".personal-agent-harness-transaction.json"
LOCK_NAME = ".personal-agent-harness-install.lock"
IGNORED_TREE_NAMES = {"__pycache__", ".DS_Store"}
IGNORED_TREE_SUFFIXES = {".pyc", ".pyo"}
STATE_FIELDS = {
    "schema_version",
    "harness_version",
    "installed_at",
    "source_repo",
    "directories",
    "blocks",
    "last_backup",
}
STATE_FIELDS_V2 = {*STATE_FIELDS, "skipped_skills"}
CLAUDE_MANUAL_BLOCK = {
    "file": "CLAUDE.md",
    "begin": "<!-- personal-agent-harness:begin -->",
    "end": "<!-- personal-agent-harness:end -->",
}
CLAUDE_MANUAL_BASELINES = {
    ("0.9.16", "3fbeffa1e767c67e6724bc3d8a315d860420e7ea"):
        "dbc4f75869a440f4c1a4cc4aa66b99283627337c7ff84fdd97332890ae6af931",
}
CLAUDE_MANUAL_REQUIRED_SKILLS = frozenset({
    "work-governance", "project-adapter", "project-memory",
    "independent-review", "pre-commit-review",
})
REQUIRED_SKILLS = frozenset({
    "work-governance", "project-adapter", "project-memory",
    "pah-review", "pre-commit-review",
})
CATALOG_CONSOLIDATION_VERSION = "0.11.0"
SKILL_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
BACKUP_FIELDS_V1 = {"schema_version", "previous_state", "directories", "blocks"}
BACKUP_FIELDS_V2 = {*BACKUP_FIELDS_V1, "manifest"}
HASH_PATTERN = re.compile(r"[0-9a-f]{64}")
SEMVER_PATTERN = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9]\d*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
MANIFEST_FIELDS = {
    "schema_version",
    "harness_version",
    "platform",
    "managed_directories",
    "managed_blocks",
    "excluded_targets",
}
# OMP, AGY and Pi keep user-owned entries with these names inside managed skills.
OPTIONAL_MANIFEST_FIELDS = {"ignored_source_names"}
MANIFEST_NAMES = {
    "codex": "manifest.json",
    "claude": "claude-manifest.json",
    "omp": "omp-manifest.json",
    "agy": "agy-manifest.json",
    "pi": "pi-manifest.json",
}
PLATFORM_LABELS = {"codex": "Codex", "claude": "Claude Code", "omp": "OMP", "agy": "AGY", "pi": "Pi"}
# Platforms whose historical state carries no platform field and is only
# attributable through its backup or entry block.
UNATTRIBUTED_STATE_REFUSED = frozenset({"omp", "agy", "pi"})
# Entry blocks identify a home's owner when installation state does not.
OWNER_BLOCKS = (
    ("codex", "AGENTS.md", "<!-- personal-harness:work-governance:begin -->",
     "<!-- personal-harness:work-governance:end -->"),
    ("claude", CLAUDE_MANUAL_BLOCK["file"], CLAUDE_MANUAL_BLOCK["begin"], CLAUDE_MANUAL_BLOCK["end"]),
    (None, "AGENTS.md", "<!-- personal-harness:begin -->", "<!-- personal-harness:end -->"),
)
# OMP, AGY and Pi share block markers; their bodies carry these phrases,
# including wording kept by historical installations.
SHARED_BLOCK_PHRASES = (
    ("omp", ("OMP Planner", "OMP's native Plan", "for OMP orchestration")),
    ("agy", ("Preserve built-in AGY skills", "AGY App/CLI diagnostics", "AGY CLI diagnostics")),
    ("pi", ("Pi ships without a mandatory Plan mode", "Pi's built-in tools")),
)


def _home_label(platform: str) -> str:
    return f"{PLATFORM_LABELS.get(platform, platform)} home"


class InstallError(RuntimeError):
    """Raised when an installation cannot proceed without risking local data."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _lexical_absolute(path: Path) -> Path:
    absolute = os.path.abspath(os.fspath(path.expanduser()))
    if os.name == "nt" and not absolute.startswith("\\\\?\\"):
        if absolute.startswith("\\\\"):
            absolute = "\\\\?\\UNC\\" + absolute[2:]
        else:
            absolute = "\\\\?\\" + absolute
    return Path(absolute)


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
            raise InstallError(f"Cannot inspect {label}: {current}") from exc
        if _is_reparse_point(current):
            raise InstallError(f"Refusing reparse-point {label}: {current}")
        if index < len(parts) - 1 and not stat.S_ISDIR(metadata.st_mode):
            raise InstallError(f"Non-directory component in {label}: {current}")


def _validated_codex_home(codex_home: Path, *, label: str = "Installation home") -> Path:
    lexical = _lexical_absolute(codex_home)
    _assert_no_reparse_points(lexical, label)
    if not lexical.is_dir():
        raise InstallError(f"{label} is not a normal directory: {lexical}")
    return lexical.resolve(strict=True)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InstallError(f"Cannot read JSON file: {path}") from exc
    if not isinstance(value, dict):
        raise InstallError(f"Expected a JSON object: {path}")
    return value


def _validate_relative_path(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise InstallError(f"Invalid {label}")
    relative = Path(value)
    # Portable canonical names: reject Windows aliases even on a POSIX host.
    parts = value.split("/")
    if (relative.is_absolute() or not relative.parts or "\\" in value or ":" in value
            or any(p in {"", ".", ".."} or p.endswith((".", " ")) for p in parts)
            or any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", p) for p in parts)):
        raise InstallError(f"Unsafe {label}: {value!r}")
    return value


def _parse_semver(value: Any, label: str) -> tuple[tuple[int, int, int], tuple[tuple[int, int | str], ...] | None]:
    if not isinstance(value, str):
        raise InstallError(f"Invalid {label}")
    match = SEMVER_PATTERN.fullmatch(value)
    if match is None:
        raise InstallError(f"Invalid {label}: {value!r}")
    release = tuple(int(part) for part in match.group(1, 2, 3))
    prerelease_text = match.group(4)
    if prerelease_text is None:
        return release, None
    prerelease = tuple(
        (0, int(identifier)) if identifier.isdigit() else (1, identifier)
        for identifier in prerelease_text.split(".")
    )
    return release, prerelease


def _compare_semver(left: str, right: str) -> int:
    left_release, left_prerelease = _parse_semver(left, "harness version")
    right_release, right_prerelease = _parse_semver(right, "harness version")
    if left_release != right_release:
        return 1 if left_release > right_release else -1
    if left_prerelease is None or right_prerelease is None:
        if left_prerelease is right_prerelease:
            return 0
        return 1 if left_prerelease is None else -1
    for left_identifier, right_identifier in zip(left_prerelease, right_prerelease, strict=False):
        if left_identifier == right_identifier:
            continue
        if left_identifier[0] != right_identifier[0]:
            return -1 if left_identifier[0] == 0 else 1
        return 1 if left_identifier[1] > right_identifier[1] else -1
    if len(left_prerelease) == len(right_prerelease):
        return 0
    return 1 if len(left_prerelease) > len(right_prerelease) else -1


def _validate_hash_map(value: Any, label: str, *, relative_keys: bool) -> dict[str, str]:
    if not isinstance(value, dict):
        raise InstallError(f"Invalid installation state {label}")
    validated: dict[str, str] = {}
    for key, digest in value.items():
        if relative_keys:
            key = _validate_relative_path(key, f"installation state {label} key")
        elif not isinstance(key, str) or not key:
            raise InstallError(f"Invalid installation state {label} key")
        if not isinstance(digest, str) or HASH_PATTERN.fullmatch(digest) is None:
            raise InstallError(f"Invalid installation state {label} digest")
        validated[key] = digest
    return validated


def validate_skipped_skills(value: Any) -> list[str]:
    """Validate saved selection syntax independently of the current catalog."""
    if not isinstance(value, list):
        raise InstallError("Invalid skipped_skills: expected a list")
    seen: set[str] = set()
    for name in value:
        if not isinstance(name, str) or SKILL_NAME_PATTERN.fullmatch(name) is None:
            raise InstallError(f"Invalid skipped skill name: {name!r}")
        _validate_relative_path(name, "skipped skill name")
        if name in seen:
            raise InstallError(f"Duplicate skipped skill name: {name}")
        seen.add(name)
    return list(value)


def _skill_names(manifest: dict[str, Any]) -> set[str]:
    return {
        item["target"].split("/")[1]
        for item in manifest["managed_directories"]
        if item["target"].startswith("skills/") and len(item["target"].split("/")) == 2
    }


def resolve_skipped_skills(
    manifest: dict[str, Any], state: dict[str, Any] | None,
    requested: list[str] | None, *, platform: str,
) -> list[str]:
    """Resolve explicit replacement, saved selection, or the full catalog."""
    available = _skill_names(manifest)
    if requested is not None:
        # Validate before deduplication so malformed/non-string inputs fail closed.
        if not isinstance(requested, list):
            raise InstallError("Invalid skipped_skills: expected a list")
        for name in requested:
            validate_skipped_skills([name])
        selected = set(requested)
        unknown = selected - available
        if unknown:
            raise InstallError(f"Unknown skipped skill: {', '.join(sorted(unknown))}")
    elif state is not None and state["schema_version"] == 2:
        saved = set(validate_skipped_skills(state["skipped_skills"]))
        if ("pah-implement" in available and "independent-review" not in available
                and {"matt-implement", "implement-spec"} <= saved
                and _compare_semver(state["harness_version"], CATALOG_CONSOLIDATION_VERSION) < 0):
            saved.add("pah-implement")
        if "pr" in saved and "pr" not in available and "pah-pr" in available:
            saved.add("pah-pr")
        if "matt-handoff" in saved and "matt-handoff" not in available and "pah-handoff" in available:
            saved.add("pah-handoff")
        selected = saved & available
    else:
        selected = set()
    required = selected & REQUIRED_SKILLS
    if required:
        raise InstallError(f"Required skills cannot be skipped: {', '.join(sorted(required))}")
    return sorted(selected)


def select_skill_manifest(
    manifest: dict[str, Any], skipped_skills: list[str],
) -> dict[str, Any]:
    """Copy the available catalog without acquiring ownership of skipped skills.

    A managed block whose source file is named after a skill belongs to that
    skill, so skipping the skill also skips (or retires) its entry block.
    """
    skipped = resolve_skipped_skills(manifest, None, skipped_skills, platform="codex")
    result = copy.deepcopy(manifest)
    targets = {f"skills/{name}" for name in skipped}
    result["managed_directories"] = [
        item for item in result["managed_directories"] if item["target"] not in targets
    ]
    result["managed_blocks"] = [
        item for item in result["managed_blocks"] if Path(item["source"]).stem not in skipped
    ]
    return result


def _validate_state(value: dict[str, Any], path: Path, *, platform: str = "codex") -> dict[str, Any]:
    schema = value.get("schema_version")
    fields = STATE_FIELDS_V2 if schema == 2 else STATE_FIELDS
    if platform == "claude" and (value.get("platform") != "claude" or schema != 2):
        raise InstallError(f"Installation state is not owned by Claude Code: {path}")
    # Current states record their owner; historical Codex/OMP/AGY/Pi states omit it.
    if "platform" in value:
        if value["platform"] != platform:
            raise InstallError(f"Installation state is not owned by {PLATFORM_LABELS.get(platform, platform)}: {path}")
        fields = fields | {"platform"}
    if set(value) != fields:
        raise InstallError(f"Invalid installation state fields: {path}")
    if type(schema) is not int or schema not in {1, 2}:
        raise InstallError(f"Unsupported installation state schema: {path}")
    if schema == 2:
        validate_skipped_skills(value["skipped_skills"])
    for field in ("installed_at", "source_repo", "last_backup"):
        if not isinstance(value.get(field), str) or not value[field]:
            raise InstallError(f"Invalid installation state {field}: {path}")
    _parse_semver(value.get("harness_version"), "installation state harness_version")
    try:
        datetime.fromisoformat(value["installed_at"])
    except ValueError as exc:
        raise InstallError(f"Invalid installation state installed_at: {path}") from exc
    _validate_hash_map(value["directories"], "directories", relative_keys=True)
    _validate_hash_map(value["blocks"], "blocks", relative_keys=False)
    return value


def _validate_manifest(manifest: dict[str, Any], *, platform: str = "codex") -> dict[str, Any]:
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise InstallError("Unsupported manifest schema")
    if not MANIFEST_FIELDS <= set(manifest) <= MANIFEST_FIELDS | OPTIONAL_MANIFEST_FIELDS:
        raise InstallError("Invalid manifest fields")
    ignored = manifest.get("ignored_source_names", [])
    if (not isinstance(ignored, list) or len(set(map(str, ignored))) != len(ignored)
            or any(not isinstance(name, str) or not name or name in {".", ".."}
                   or "/" in name or "\\" in name for name in ignored)):
        raise InstallError("Invalid manifest ignored_source_names")
    _parse_semver(manifest.get("harness_version"), "manifest harness_version")
    if manifest.get("platform") != platform:
        raise InstallError("Unsupported manifest platform")

    directories = manifest.get("managed_directories")
    blocks = manifest.get("managed_blocks")
    exclusions = manifest.get("excluded_targets")
    if not isinstance(directories, list) or not directories:
        raise InstallError("Invalid manifest managed_directories")
    if not isinstance(blocks, list):
        raise InstallError("Invalid manifest managed_blocks")
    if not isinstance(exclusions, list):
        raise InstallError("Invalid manifest excluded_targets")

    directory_targets: set[str] = set()
    for item in directories:
        if not isinstance(item, dict) or set(item) != {"source", "target"}:
            raise InstallError("Invalid managed directory entry")
        _validate_relative_path(item["source"], "managed directory source")
        target = _validate_relative_path(item["target"], "managed directory target")
        if target in directory_targets:
            raise InstallError(f"Duplicate managed target: {target}")
        directory_targets.add(target)

    markers: set[str] = set()
    for item in blocks:
        if not isinstance(item, dict) or not {"source", "target", "begin", "end"}.issubset(item):
            raise InstallError("Invalid managed block entry")
        if set(item) - {"source", "target", "begin", "end", "insert_before"}:
            raise InstallError("Invalid managed block fields")
        _validate_relative_path(item["source"], "managed block source")
        target = _validate_relative_path(item["target"], "managed block target")
        if target in directory_targets:
            raise InstallError(f"Managed file target overlaps a directory target: {target}")
        for field in ("begin", "end"):
            if not isinstance(item[field], str) or not item[field]:
                raise InstallError(f"Invalid managed block {field}")
        if item["begin"] == item["end"]:
            raise InstallError("Managed block markers must differ")
        if item["begin"] in markers or item["end"] in markers:
            raise InstallError(f"Duplicate managed block marker: {item['begin']}")
        markers.update((item["begin"], item["end"]))
        insert_before = item.get("insert_before")
        if insert_before is not None and (not isinstance(insert_before, str) or not insert_before):
            raise InstallError("Invalid managed block insert_before")

    validated_exclusions: set[str] = set()
    for excluded in exclusions:
        excluded = _validate_relative_path(excluded, "excluded target")
        if excluded in validated_exclusions:
            raise InstallError(f"Duplicate excluded target: {excluded}")
        validated_exclusions.add(excluded)
    def overlaps(a: str, b: str) -> bool:
        a, b = a.casefold(), b.casefold()
        return a == b or a.startswith(b + "/") or b.startswith(a + "/")

    files = {item["target"] for item in blocks}
    targets = list(directory_targets) + list(files)
    reserved = {STATE_NAME, BACKUP_DIR_NAME, TRANSACTION_NAME, LOCK_NAME}
    for target in targets:
        if any(part.endswith(".harness-previous") for part in target.split("/")):
            raise InstallError(f"Managed target uses a reserved temporary name: {target}")
        if any(overlaps(target, excluded) for excluded in validated_exclusions | reserved):
            raise InstallError(f"Managed target overlaps an excluded or reserved target: {target}")
    for index, target in enumerate(targets):
        if any(overlaps(target, other) for other in targets[index + 1:]):
            raise InstallError(f"Overlapping managed targets: {target}")
    return manifest


def validate_install_layout(
    *,
    directory_targets: list[str],
    file_targets: list[str],
    exclusions: list[str],
    reserved: set[str],
) -> None:
    """Reject overlapping, excluded, or reserved managed targets."""
    validated_exclusions: set[str] = set()
    for excluded in exclusions:
        excluded = _validate_relative_path(excluded, "excluded target")
        if excluded in validated_exclusions:
            raise InstallError(f"Duplicate excluded target: {excluded}")
        validated_exclusions.add(excluded)

    def overlaps(a: str, b: str) -> bool:
        a, b = a.casefold(), b.casefold()
        return a == b or a.startswith(b + "/") or b.startswith(a + "/")

    seen_directories: set[str] = set()
    for target in directory_targets:
        target = _validate_relative_path(target, "managed directory target")
        if target in seen_directories:
            raise InstallError(f"Duplicate managed target: {target}")
        seen_directories.add(target)
    seen_files: set[str] = set()
    for target in file_targets:
        target = _validate_relative_path(target, "managed file target")
        if target in seen_directories:
            raise InstallError(f"Managed file target overlaps a directory target: {target}")
        if target in seen_files:
            raise InstallError(f"Duplicate managed target: {target}")
        seen_files.add(target)
    targets = list(seen_directories) + list(seen_files)
    blocked = validated_exclusions | reserved
    for target in targets:
        if any(part.endswith(".harness-previous") for part in target.split("/")):
            raise InstallError(f"Managed target uses a reserved temporary name: {target}")
        if any(overlaps(target, excluded) for excluded in blocked):
            raise InstallError(f"Managed target overlaps an excluded or reserved target: {target}")
    for index, target in enumerate(targets):
        if any(overlaps(target, other) for other in targets[index + 1 :]):
            raise InstallError(f"Overlapping managed targets: {target}")


def _load_manifest(repo_root: Path = REPO_ROOT, *, platform: str = "codex") -> dict[str, Any]:
    name = MANIFEST_NAMES.get(platform)
    if name is None:
        raise InstallError(f"Unsupported platform: {platform}")
    return _validate_manifest(_read_json(_lexical_absolute(repo_root) / "harness" / name), platform=platform)


def _safe_source(repo_root: Path, relative: str) -> Path:
    _validate_relative_path(relative, "source path")
    root = _lexical_absolute(repo_root)
    path = root / relative
    _assert_no_reparse_points(path, "managed source")
    try:
        path.resolve(strict=True).relative_to(root.resolve(strict=True))
    except (OSError, ValueError) as exc:
        raise InstallError(f"Missing or external managed source: {relative}") from exc
    return path


def _safe_target(codex_home: Path, relative: str) -> Path:
    _validate_relative_path(relative, "target path")
    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise InstallError(f"Unsafe target path: {relative}")
    home = _validated_codex_home(codex_home)
    target = home / relative_path
    _assert_no_reparse_points(target, "managed target")
    resolved = target.resolve(strict=False)
    try:
        resolved.relative_to(home)
    except ValueError as exc:
        raise InstallError(f"Target escapes the installation home: {relative}") from exc
    return target


def _skill_source_ignores(platform: str) -> set[str] | None:
    return {"agents"} if platform == "claude" else None


def _preserved_names(manifest: dict[str, Any]) -> set[str] | None:
    """User-owned entry names kept inside managed directories (OMP, AGY, Pi)."""
    return set(manifest.get("ignored_source_names") or ()) or None


def _source_ignores(manifest: dict[str, Any]) -> set[str] | None:
    """Source entries never installed: Claude drops Codex descriptors; followers keep user entries."""
    return _skill_source_ignores(manifest["platform"]) or _preserved_names(manifest)


def _tree_hash_entries(files: Iterable[tuple[str, Path]]) -> str:
    """Hash ordered relative paths and their source bytes using the tree framing."""
    digest = hashlib.sha256()
    for name, item in files:
        if _is_reparse_point(item):
            raise InstallError(f"Reparse points are not supported in managed directories: {item}")
        relative = name.encode("utf-8")
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        data = item.read_bytes()
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _tree_hash(path: Path, ignored_names: set[str] | None = None) -> str | None:
    if not path.exists():
        return None
    if _is_reparse_point(path) or not path.is_dir():
        raise InstallError(f"Managed directory target is not a normal directory: {path}")
    return _tree_hash_entries(
        (item.relative_to(path).as_posix(), item) for item in _tree_files(path, ignored_names)
    )


def _tree_files(path: Path, ignored_names: set[str] | None = None) -> list[Path]:
    ignored = IGNORED_TREE_NAMES | (ignored_names or set())
    files: list[Path] = []
    for current_name, directories, filenames in os.walk(path, topdown=True, followlinks=False):
        current = Path(current_name)
        kept_directories: list[str] = []
        for name in directories:
            child = current / name
            if _is_reparse_point(child):
                raise InstallError(f"Reparse points are not supported in managed directories: {child}")
            if name in ignored:
                continue
            kept_directories.append(name)
        directories[:] = kept_directories
        for name in filenames:
            item = current / name
            if _is_reparse_point(item) or not item.is_file():
                raise InstallError(f"Unsafe managed directory entry: {item}")
            if name in ignored or item.suffix.lower() in IGNORED_TREE_SUFFIXES:
                continue
            files.append(item)
    return sorted(files, key=lambda item: item.as_posix())


def _detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _block_text(begin: str, end: str, body: str, newline: str = "\n") -> str:
    normalized = body.replace("\r\n", "\n").rstrip("\n")
    return newline.join((begin, normalized.replace("\n", newline), end))


@dataclass(frozen=True)
class LocatedBlock:
    start: int
    end: int
    text: str


def _locate_block(text: str, begin: str, end: str) -> LocatedBlock | None:
    begin_pos = text.find(begin)
    end_pos = text.find(end)
    if begin_pos < 0 and end_pos < 0:
        return None
    if begin_pos < 0 or end_pos < 0 or end_pos < begin_pos:
        raise InstallError(f"Malformed managed block: {begin}")
    if text.find(begin, begin_pos + len(begin)) >= 0 or text.find(end, end_pos + len(end)) >= 0:
        raise InstallError(f"Duplicate managed block: {begin}")
    block_end = end_pos + len(end)
    return LocatedBlock(begin_pos, block_end, text[begin_pos:block_end])


def _upsert_block(text: str, item: dict[str, Any], body: str) -> str:
    begin = item["begin"]
    end = item["end"]
    newline = _detect_newline(text)
    desired = _block_text(begin, end, body, newline)
    located = _locate_block(text, begin, end)
    if located is not None:
        return text[: located.start] + desired + text[located.end :]

    # One newline after existing text, either before a later marker or at the
    # end, so removal can restore the original bytes exactly.
    insert_before = item.get("insert_before")
    if insert_before:
        marker_pos = text.find(insert_before)
        if marker_pos >= 0:
            prefix = text[:marker_pos]
            suffix = text[marker_pos:]
            separator = newline if prefix else ""
            return prefix + separator + desired + newline * 2 + suffix

    separator = newline if text else ""
    return text + separator + desired + newline


def _remove_or_restore_block(text: str, item: dict[str, Any], previous: str | None, *, exact: bool = False) -> str:
    located = _locate_block(text, item["begin"], item["end"])
    if previous is not None:
        newline = _detect_newline(text)
        replacement = previous if exact else previous.replace("\r\n", "\n").replace("\n", newline)
        if located is None:
            text = _upsert_block(text, item, _body_from_full_block(replacement, item))
            located = _locate_block(text, item["begin"], item["end"])
        return text[: located.start] + replacement + text[located.end :]
    if located is None:
        return text
    before = text[: located.start]
    after = text[located.end :]
    newline = _detect_newline(text)
    pair = newline * 2
    if after.startswith(pair) and after[len(pair):]:
        # Inserted before a later marker: drop the blank line that followed it.
        after = after[len(pair):]
    elif after.startswith(newline):
        # Appended at the end: drop the block's final newline.
        after = after[len(newline):]
        trimmed = before[: -len(newline)] if before.endswith(newline) else before
        if after and trimmed and not trimmed.endswith(newline):
            # Text added after the block later: keep the separator so the
            # original last line and that text stay on separate lines.
            return before + after
    else:
        return before + after
    if before.endswith(newline):
        # Drop the single separator added after existing text.
        before = before[: -len(newline)]
    return before + after


def _body_from_full_block(block: str, item: dict[str, Any]) -> str:
    located = _locate_block(block, item["begin"], item["end"])
    if located is None:
        raise InstallError(f"Backup block is malformed: {item['begin']}")
    inner = located.text[len(item["begin"]) : -len(item["end"])]
    return inner.strip("\r\n")


def _read_text_or_empty(path: Path) -> str:
    if not path.exists():
        return ""
    if _is_reparse_point(path) or not path.is_file():
        raise InstallError(f"Managed block target is not a normal file: {path}")
    return path.read_bytes().decode("utf-8")


def _state_path(codex_home: Path) -> Path:
    return _safe_target(codex_home, STATE_NAME)


def _manual_claude_state(value: dict[str, Any], path: Path) -> dict[str, Any]:
    baseline = (value.get("source_tag"), value.get("source_commit"))
    if (any(not isinstance(part, str) for part in baseline)
            or baseline not in CLAUDE_MANUAL_BASELINES or value.get("harness_version") != baseline[0]
            or value.get("skill_digest_algorithm") != "install_codex._tree_hash"
            or value.get("skills_root") != "skills"
            or value.get("entrypoint_block") != CLAUDE_MANUAL_BLOCK):
        raise InstallError(f"Unsupported Claude Code manual installation baseline: {path}")
    digests = value.get("skill_digests")
    _validate_hash_map(digests, "manual Claude skill digests", relative_keys=False)
    skipped = validate_skipped_skills(value.get("skipped_skills"))
    if (any(not SKILL_NAME_PATTERN.fullmatch(name) for name in digests)
            or set(skipped) & digests.keys()
            or not CLAUDE_MANUAL_REQUIRED_SKILLS <= digests.keys()):
        raise InstallError(f"Invalid manual Claude Code skill ownership: {path}")
    key = f"{CLAUDE_MANUAL_BLOCK['file']}::{CLAUDE_MANUAL_BLOCK['begin']}"
    return _validate_state({
        "schema_version": 2,
        "platform": "claude",
        "harness_version": value["harness_version"],
        "installed_at": value.get("installed_at"),
        "source_repo": value.get("source_repo"),
        "skipped_skills": skipped,
        "directories": {f"skills/{name}": digest for name, digest in digests.items()},
        "blocks": {key: CLAUDE_MANUAL_BASELINES[baseline]},
        "last_backup": value.get("backup"),
    }, path, platform="claude")


def _backup_manifest_platform(home: Path, backup: Any) -> str | None:
    """Read the owner recorded by a backup inside this home; unreadable backups identify nothing."""
    if not isinstance(backup, str) or not backup:
        return None
    try:
        root = _validated_backup_root(home, Path(backup))
        for name in ("backup.json", "metadata.json"):
            path = root / name
            if path.is_file() and not _is_reparse_point(path):
                manifest = _read_json(path).get("manifest")
                if isinstance(manifest, dict) and isinstance(manifest.get("platform"), str):
                    return manifest["platform"]
    except (InstallError, OSError):
        return None
    return None


def _recorded_platform(home: Path, raw_state: dict[str, Any] | None) -> str | None:
    """Owner recorded by unvalidated state: its field, manual Claude form, or its backup."""
    if raw_state is None:
        return None
    if isinstance(raw_state.get("platform"), str) and raw_state["platform"]:
        return raw_state["platform"]
    if "schema_version" not in raw_state and raw_state.get("entrypoint_block") == CLAUDE_MANUAL_BLOCK:
        return "claude"
    return _backup_manifest_platform(home, raw_state.get("last_backup"))


def _managed_block_platform(home: Path) -> str | None:
    """Identify an installation from a recognizable PAH entry block."""
    for owner, relative, begin, end in OWNER_BLOCKS:
        target = _safe_target(home, relative)
        if not target.is_file():
            continue
        located = _locate_block(_read_text_or_empty(target), begin, end)
        if located is None:
            continue
        if owner is not None:
            return owner
        for platform, phrases in SHARED_BLOCK_PHRASES:
            if any(phrase in located.text for phrase in phrases):
                return platform
    return None


def _foreign_home_error(platform: str, owner: str) -> InstallError:
    return InstallError(
        f"{_home_label(platform)} is already managed by the {PLATFORM_LABELS.get(owner, owner)} harness; "
        "refusing to modify another platform's installation. Use a separate home."
    )


def _require_owned_home(home: Path, raw_state: dict[str, Any] | None, platform: str) -> None:
    """Attribute the home before validating state so a foreign home is reported as such."""
    owner = _recorded_platform(home, raw_state) or _managed_block_platform(home)
    if owner is None and raw_state is not None and platform in UNATTRIBUTED_STATE_REFUSED:
        raise InstallError(
            "Existing harness state does not identify its platform and the managed block "
            f"is not recognizable; refusing to modify this {_home_label(platform)}. Restore the "
            "recorded backup or use a separate home."
        )
    if owner is not None and owner != platform:
        raise _foreign_home_error(platform, owner)


def _raw_state(codex_home: Path) -> tuple[Path, dict[str, Any] | None]:
    path = _state_path(codex_home)
    return path, (_read_json(path) if path.exists() else None)


def _validated_state(raw: dict[str, Any], path: Path, platform: str) -> dict[str, Any]:
    if platform == "claude" and "schema_version" not in raw:
        return _manual_claude_state(raw, path)
    return _validate_state(raw, path, platform=platform)


def _read_state(codex_home: Path, platform: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    path, raw = _raw_state(codex_home)
    _require_owned_home(codex_home, raw, platform)
    if raw is None:
        return None, None
    return _validated_state(raw, path, platform), raw


def _load_state(codex_home: Path, platform: str = "codex") -> dict[str, Any] | None:
    """Validate this platform's state without ownership checks (reporting and tests)."""
    path, raw = _raw_state(codex_home)
    return None if raw is None else _validated_state(raw, path, platform)


def _classify(current: str | None, desired: str, expected: str | None, exists: bool) -> str:
    if expected is None:
        return "adopt" if exists else "create"
    if current == desired:
        return "unchanged"
    if current == expected:
        return "update"
    return "conflict"


def _effective_manifest(codex_home: Path, manifest: dict[str, Any], state: dict[str, Any] | None,
                        repo_root: Path) -> dict[str, Any]:
    """Include retired targets for backup/removal; never infer lost block markers."""
    if state is None:
        return manifest
    directories = {item["target"] for item in manifest["managed_directories"]}
    blocks = {f"{item['target']}::{item['begin']}" for item in manifest["managed_blocks"]}
    retired_dirs = set(state["directories"]) - directories
    retired_blocks = set(state["blocks"]) - blocks
    if not retired_dirs and not retired_blocks:
        return manifest
    result = {**manifest, "managed_directories": list(manifest["managed_directories"]),
              "managed_blocks": list(manifest["managed_blocks"])}
    for target in sorted(retired_dirs):
        result["managed_directories"].append({"source": target, "target": target})
    if retired_blocks:
        backup = _validated_backup_root(codex_home, Path(state["last_backup"]), platform=manifest["platform"])
        _, old = _load_backup_metadata(backup, repo_root, platform=manifest["platform"])
        old_blocks = {f"{item['target']}::{item['begin']}": item for item in old["managed_blocks"]}
        if not retired_blocks <= old_blocks.keys():
            raise InstallError("Retired block markers unavailable; recover with the previous source first")
        result["managed_blocks"].extend(old_blocks[key] for key in sorted(retired_blocks))
    return _validate_manifest(result, platform=manifest["platform"])


def _ensure_idle(codex_home: Path, *, platform: str = "codex") -> None:
    if _safe_target(codex_home, TRANSACTION_NAME).exists():
        raise InstallError(f"Unfinished installation transaction; run recover --{platform}-home with this home first")


def build_plan(
    codex_home: Path, repo_root: Path = REPO_ROOT, *, _in_transaction: bool = False,
    skipped_skills: list[str] | None = None, platform: str = "codex",
) -> dict[str, Any]:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    if not _in_transaction:
        _ensure_idle(codex_home, platform=platform)
    manifest = _load_manifest(repo_root, platform=platform)
    state, raw_state = _read_state(codex_home, platform)
    skipped_skills = resolve_skipped_skills(manifest, state, skipped_skills, platform=platform)
    manifest = select_skill_manifest(manifest, skipped_skills)
    if state is not None and _compare_semver(state["harness_version"], manifest["harness_version"]) > 0:
        raise InstallError(
            f"Installed harness {state['harness_version']} is newer than candidate "
            f"{manifest['harness_version']}; use a newer source or the recorded rollback"
        )
    previous_directories = (state or {}).get("directories", {})
    previous_blocks = (state or {}).get("blocks", {})
    actions: list[dict[str, Any]] = []
    effective = _effective_manifest(codex_home, manifest, state, repo_root)

    for item in manifest["managed_directories"]:
        source = _safe_source(repo_root, item["source"])
        if not source.is_dir():
            raise InstallError(f"Missing managed source directory: {source}")
        target = _safe_target(codex_home, item["target"])
        desired = _tree_hash(source, ignored_names=_skill_source_ignores(platform))
        current = _tree_hash(target)
        expected = previous_directories.get(item["target"])
        actions.append(
            {
                "kind": "directory",
                "source": item["source"],
                "target": item["target"],
                "current": current,
                "desired": desired,
                "expected": expected,
                "status": _classify(current, desired, expected, target.exists()),
            }
        )

    target_texts: dict[str, str] = {}
    for item in manifest["managed_blocks"]:
        target = _safe_target(codex_home, item["target"])
        text = target_texts.setdefault(item["target"], _read_text_or_empty(target))
        body = _safe_source(repo_root, item["source"]).read_text(encoding="utf-8")
        desired_full = _block_text(item["begin"], item["end"], body, _detect_newline(text))
        located = _locate_block(text, item["begin"], item["end"])
        current = _sha256(located.text.replace("\r\n", "\n").encode("utf-8")) if located else None
        desired = _sha256(desired_full.replace("\r\n", "\n").encode("utf-8"))
        key = f"{item['target']}::{item['begin']}"
        expected = previous_blocks.get(key)
        actions.append(
            {
                "kind": "block",
                "source": item["source"],
                "target": item["target"],
                "begin": item["begin"],
                "current": current,
                "desired": desired,
                "expected": expected,
                "status": _classify(current, desired, expected, located is not None),
            }
        )
        target_texts[item["target"]] = _upsert_block(text, item, body)

    current_keys = {(a["kind"], a["target"], a.get("begin")) for a in actions}
    for kind, items in (("directory", effective["managed_directories"]), ("block", effective["managed_blocks"])):
        for item in items:
            if (kind, item["target"], item.get("begin")) in current_keys:
                continue
            target = _safe_target(codex_home, item["target"])
            if kind == "directory":
                current = _tree_hash(target)
                expected = previous_directories[item["target"]]
            else:
                located = _locate_block(_read_text_or_empty(target), item["begin"], item["end"])
                current = _sha256(located.text.replace("\r\n", "\n").encode()) if located else None
                expected = previous_blocks[f"{item['target']}::{item['begin']}"]
            actions.append({"kind": kind, "source": item["source"], "target": item["target"],
                            **({"begin": item["begin"]} if kind == "block" else {}),
                            "current": current, "desired": None, "expected": expected,
                            "status": "remove" if current == expected else "conflict"})

    plan_core = {
        "schema_version": 1,
        "harness_version": manifest["harness_version"],
        f"{platform}_home": str(codex_home),
        "actions": actions,
        "skipped_skills": skipped_skills,
        "manifest_digest": _sha256(_json_bytes(effective)),
        "state_digest": _sha256(_json_bytes(raw_state)),
    }
    return {**plan_core, "plan_id": _sha256(_json_bytes(plan_core))[:20]}


def _atomic_write(path: Path, data: bytes, *, preserve_mode: bool = False, mode: int | None = None) -> None:
    _assert_no_reparse_points(path, "write target")
    path.parent.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(path, "write target")
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            if os.name != "nt":
                if preserve_mode and path.exists():
                    mode = stat.S_IMODE(path.stat().st_mode)
                if mode is not None:
                    os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _remove_fs_entry(path: Path, label: str) -> None:
    if not path.exists():
        return
    _assert_no_reparse_points(path, label)
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def retire_directory(target: Path) -> None:
    parked = target.with_name(f".{target.name}.harness-previous")
    _assert_no_reparse_points(parked, "previous directory")
    if parked.exists():
        raise InstallError(f"Previous directory requires transaction recovery: {parked}")
    _replace_directory(target, parked)
    shutil.rmtree(parked)


def settle_parked_directory(
    backup: Path, parked: Path, live: Path | None, *, preserve_names: set[str] | None = None,
) -> None:
    if live is not None:
        _replace_directory(parked, live)
    else:
        if preserve_names:
            target = parked.with_name(parked.name[1 : -len(".harness-previous")])
            if target.is_dir():
                preserve_unmanaged_entries(parked, target, preserve_names, merge=True)
        retained = Path(tempfile.mkdtemp(prefix="interrupted-", dir=backup))
        destination = retained / parked.name
        try:
            _replace_directory(parked, destination)
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            _tree_files(parked)
            _copy_tree(parked, destination, ignore_patterns=())
            shutil.rmtree(parked)


def unmanaged_entries_match(source: Path, dest: Path) -> bool:
    if not source.exists() or not dest.exists():
        return False
    if _is_reparse_point(source) or _is_reparse_point(dest):
        return False
    if source.is_dir() and dest.is_dir():
        return _tree_hash(source) == _tree_hash(dest)
    if source.is_file() and dest.is_file():
        return _sha256(source.read_bytes()) == _sha256(dest.read_bytes())
    return False


def unmanaged_paths(root: Path, names: set[str] | None) -> list[Path]:
    if not names or not root.is_dir():
        return []
    matches = []
    for directory, subdirectories, files in os.walk(root):
        relative = Path(directory).relative_to(root)
        matches.extend(relative / name for name in (*subdirectories, *files) if name in names)
        subdirectories[:] = [name for name in subdirectories if name not in names]
    return sorted(matches)


def _merge_missing_entries(source: Path, destination: Path) -> None:
    _assert_no_reparse_points(source, "unmanaged preserved content")
    _assert_no_reparse_points(destination, "unmanaged preserved content")
    if source.is_dir():
        if destination.exists() and not destination.is_dir():
            return
        destination.mkdir(parents=True, exist_ok=True)
        for child in source.iterdir():
            if child.name not in IGNORED_TREE_NAMES and child.suffix not in IGNORED_TREE_SUFFIXES:
                _merge_missing_entries(child, destination / child.name)
    elif source.is_file() and not destination.exists():
        _atomic_write(destination, source.read_bytes(), mode=stat.S_IMODE(source.stat().st_mode))


def preserve_unmanaged_entries(
    source_root: Path,
    dest_root: Path,
    names: set[str] | None,
    *,
    replace: bool = False,
    merge: bool = False,
) -> None:
    """Copy unmanaged names without following links. Caller owns dest_root."""
    for relative in unmanaged_paths(source_root, names):
        previous = source_root / relative
        restored = dest_root / relative
        if merge:
            _merge_missing_entries(previous, restored)
            continue
        if restored.exists() and not replace:
            continue
        _assert_no_reparse_points(previous, "unmanaged preserved content")
        if restored.exists():
            _remove_fs_entry(restored, "unmanaged preserved content")
        restored.parent.mkdir(parents=True, exist_ok=True)
        if previous.is_dir():
            _copy_tree(previous, restored)
        elif previous.is_file():
            shutil.copy2(previous, restored, follow_symlinks=False)


def unmanaged_stash_dir(backup: Path, relative: str) -> Path:
    return backup / "unmanaged" / relative


def recorded_unmanaged_stash(
    backup: Path | None, stashes: dict[str, Any] | None, relative: str
) -> Path | None:
    recorded = (stashes or {}).get(relative)
    if isinstance(recorded, str) and recorded:
        path = _lexical_absolute(Path(recorded))
        if path.exists():
            return path
    if backup is None:
        return None
    stash = unmanaged_stash_dir(backup, relative)
    return stash if stash.exists() else None


def unmanaged_transaction_residue(target: Path, stash: Path, names: set[str] | None) -> bool:
    """True when live has no managed files and only this transaction's unmanaged leftover."""
    if not target.is_dir() or not stash.exists():
        return False
    if _tree_files(target, names):
        return False
    leftover = unmanaged_paths(target, names)
    if leftover:
        return all((stash / name).exists() for name in leftover)
    return bool(unmanaged_paths(stash, names))


def stash_unmanaged_entries(
    target: Path, names: set[str] | None, dest: Path, *, refresh_managed_target: bool = False,
) -> Path | None:
    if not names or not target.is_dir():
        return None
    if refresh_managed_target and _tree_files(target, names):
        _remove_fs_entry(dest, "unmanaged recovery copy")
    if dest.exists() and unmanaged_transaction_residue(target, dest, names):
        return dest
    if not unmanaged_paths(target, names):
        return None
    preserve_unmanaged_entries(target, dest, names)
    return dest


def unmanaged_putback_complete(stash: Path, target: Path, names: set[str] | None) -> bool:
    for name in unmanaged_paths(stash, names):
        source = stash / name
        if not source.exists():
            continue
        dest = target / name
        if not dest.exists() or not unmanaged_entries_match(source, dest):
            return False
    return True


def pending_unmanaged_stash(backup: Path) -> bool:
    root = backup / "unmanaged"
    if not root.exists():
        return False
    return any(path.is_file() for path in root.rglob("*"))


def _replace_directory(source: Path, target: Path) -> None:
    # Windows can briefly deny a directory rename while a child file is open.
    for delay in (0.05, 0.1, 0.2, 0.4):
        try:
            os.replace(source, target)
            return
        except PermissionError as exc:
            if getattr(exc, "winerror", None) != 5:
                raise
            time.sleep(delay)
    os.replace(source, target)


COPY_IGNORE_PATTERNS = ("__pycache__", "*.pyc", "*.pyo", ".DS_Store")


def _checked_copy_exclusions(directory: str | Path, names: list[str], *,
                             ignore_patterns: tuple[str, ...] = COPY_IGNORE_PATTERNS) -> set[str]:
    parent = Path(directory)
    _assert_no_reparse_points(parent, "directory copy source")
    ignored = shutil.ignore_patterns(*ignore_patterns)(directory, names)
    for name in names:
        if name not in ignored and _is_reparse_point(parent / name):
            raise InstallError(f"Refusing reparse-point in directory copy: {parent / name}")
    return ignored


def validate_preserved_entries(root: Path, names: set[str]) -> None:
    """Check live content rollback will preserve before any target is retired."""
    for relative in unmanaged_paths(root, names):
        source = root / relative
        _assert_no_reparse_points(source, "unmanaged preserved content")
        pending = [source] if source.is_dir() else []
        while pending:
            directory = pending.pop()
            entries = list(directory.iterdir())
            ignored = _checked_copy_exclusions(directory, [entry.name for entry in entries])
            pending.extend(entry for entry in entries if entry.name not in ignored and entry.is_dir())


def _copy_tree(
    source: Path, target: Path, *, ignore_patterns: tuple[str, ...] = COPY_IGNORE_PATTERNS,
    copy_function: Callable[[str, str], Any] = shutil.copy2,
) -> None:
    check_entries = partial(_checked_copy_exclusions, ignore_patterns=ignore_patterns)
    shutil.copytree(source, target, symlinks=True, ignore=check_entries, copy_function=copy_function)


def _copy_directory_atomic(
    source: Path,
    target: Path,
    *,
    ignored_names: set[str] | None = None,
    preserve_names: set[str] | None = None,
    source_files: dict[str, Path] | None = None,
    expected_digest: str | None = None,
) -> None:
    _assert_no_reparse_points(source, "managed source")
    _assert_no_reparse_points(target, "managed target")
    target.parent.mkdir(parents=True, exist_ok=True)
    _assert_no_reparse_points(target, "managed target")
    temporary = Path(tempfile.mkdtemp(prefix=f".{target.name}.", dir=target.parent))
    parked = target.with_name(f".{target.name}.harness-previous")
    _assert_no_reparse_points(parked, "previous directory")
    if parked.exists():
        temporary.rmdir()
        raise InstallError(f"Previous directory requires transaction recovery: {parked}")
    try:
        shutil.rmtree(temporary)
        def copy_effective(source_file: str, destination: str) -> Any:
            original = Path(source_file)
            selected = source_files.get(original.relative_to(source).as_posix(), original)
            if selected != original:
                _assert_no_reparse_points(selected, "managed source")
                if not selected.is_file():
                    raise InstallError(f"Managed source is not a regular file: {selected}")
            return shutil.copy2(selected, destination)

        _copy_tree(
            source, temporary, ignore_patterns=(*COPY_IGNORE_PATTERNS, *sorted(ignored_names or ())),
            copy_function=copy_effective if source_files is not None else shutil.copy2,
        )
        if expected_digest is not None and _tree_hash(temporary, ignored_names) != expected_digest:
            raise InstallError(f"Managed source changed since plan: {source}")
        _assert_no_reparse_points(target, "managed target")
        if target.exists():
            if not target.is_dir():
                raise InstallError(f"Managed target is not a directory: {target}")
            _replace_directory(target, parked)
            preserve_unmanaged_entries(parked, temporary, preserve_names)
        _replace_directory(temporary, target)
        if parked.exists():
            shutil.rmtree(parked)
    except BaseException:
        if parked.exists() and not target.exists():
            _replace_directory(parked, target)
        raise
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def _text_for_diff(path: Path) -> list[str]:
    if not path.exists():
        return []
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return [f"<binary sha256={_sha256(path.read_bytes())}>\n"]


def _directory_diff(source: Path, target: Path, source_label: str, target_label: str,
                    *, source_ignores: set[str] | None = None,
                    target_ignores: set[str] | None = None,
                    effective_sources: dict[str, Path] | None = None,
                    repo_root: Path | None = None) -> list[str]:
    source_files = effective_sources if effective_sources is not None else {
        item.relative_to(source).as_posix(): item for item in _tree_files(source, source_ignores)
    }
    target_files = (
        {item.relative_to(target).as_posix(): item for item in _tree_files(target, target_ignores)}
        if target.exists()
        else {}
    )
    output: list[str] = []
    for relative in sorted(source_files.keys() | target_files.keys()):
        before = _text_for_diff(target_files[relative]) if relative in target_files else []
        after = _text_for_diff(source_files[relative]) if relative in source_files else []
        if before == after:
            continue
        output.extend(
            difflib.unified_diff(
                before,
                after,
                fromfile=f"{target_label}/{relative}",
                tofile=(source_files[relative].relative_to(repo_root).as_posix()
                        if repo_root is not None and relative in source_files
                        else f"{source_label}/{relative}"),
            )
        )
    return output


def render_diff(codex_home: Path, plan: dict[str, Any], repo_root: Path = REPO_ROOT, *,
                platform: str = "codex",
                directory_sources: Callable[[dict[str, Any], Path, set[str] | None],
                                            dict[str, Path] | None] | None = None) -> str:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    manifest = _load_manifest(repo_root, platform=platform)
    output: list[str] = []
    for action in plan["actions"]:
        if action["desired"] is None:
            output.append(f"Remove managed {action['kind']}: {action['target']}\n")
            continue
        if action["status"] == "unchanged":
            continue
        if action["kind"] == "directory":
            item = next(item for item in manifest["managed_directories"] if item["target"] == action["target"])
            source = _safe_source(repo_root, item["source"])
            target = _safe_target(codex_home, item["target"])
            effective_sources = (directory_sources(item, source, _source_ignores(manifest))
                                 if directory_sources is not None else None)
            output.extend(_directory_diff(
                source, target, item["source"], item["target"],
                source_ignores=_source_ignores(manifest), target_ignores=_preserved_names(manifest),
                effective_sources=effective_sources,
                repo_root=_lexical_absolute(repo_root) if effective_sources is not None else None,
            ))
            continue
        item = next(
            item
            for item in manifest["managed_blocks"]
            if item["target"] == action["target"] and item["begin"] == action["begin"]
        )
        target = _safe_target(codex_home, item["target"])
        text = _read_text_or_empty(target)
        located = _locate_block(text, item["begin"], item["end"])
        before = located.text.splitlines(keepends=True) if located else []
        body = _safe_source(repo_root, item["source"]).read_text(encoding="utf-8")
        desired = _block_text(item["begin"], item["end"], body).splitlines(keepends=True)
        output.extend(
            difflib.unified_diff(
                before,
                desired,
                fromfile=f"{item['target']}::{item['begin']} (installed)",
                tofile=f"{item['source']} (source)",
            )
        )
    return "".join(output)


def _backup_current(
    codex_home: Path,
    repo_root: Path,
    manifest: dict[str, Any],
    state: dict[str, Any] | None,
    actions: list[dict[str, Any]],
) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    backup_root = _safe_target(codex_home, f"{BACKUP_DIR_NAME}/{timestamp}")
    backup_root.mkdir(parents=True, exist_ok=False)
    _assert_no_reparse_points(backup_root, "backup directory")
    changed_targets = {(action["kind"], action["target"]) for action in actions if action["status"] != "unchanged"}
    metadata: dict[str, Any] = {
        "schema_version": 3,
        "manifest": manifest,
        "previous_state": state,
        "directories": {},
        "blocks": {},
    }
    if state is not None and "schema_version" not in state and manifest["platform"] == "claude":
        metadata["previous_state_text"] = _state_path(codex_home).read_bytes().decode("utf-8")

    for item in manifest["managed_directories"]:
        if ("directory", item["target"]) not in changed_targets:
            continue
        target = _safe_target(codex_home, item["target"])
        backup_relative = Path("directories") / item["target"]
        metadata["directories"][item["target"]] = {"present": target.exists(), "backup": backup_relative.as_posix()}
        if target.exists():
            _tree_files(target)
            backup_target = backup_root / backup_relative
            backup_target.parent.mkdir(parents=True, exist_ok=True)
            _copy_tree(target, backup_target)

    cached_text: dict[str, str] = {}
    for item in manifest["managed_blocks"]:
        if ("block", item["target"]) not in changed_targets:
            continue
        target = _safe_target(codex_home, item["target"])
        text = cached_text.setdefault(item["target"], _read_text_or_empty(target))
        located = _locate_block(text, item["begin"], item["end"])
        key = f"{item['target']}::{item['begin']}"
        metadata["blocks"][key] = {
            "target": item["target"],
            "begin": item["begin"],
            "end": item["end"],
            "insert_before": item.get("insert_before"),
            "previous": located.text if located else None,
            "created_file": not target.exists(),
            **({"mode": stat.S_IMODE(target.stat().st_mode)} if target.exists() and os.name != "nt" else {}),
        }

    _atomic_write(backup_root / "backup.json", json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    integrity = {"metadata": _sha256(_json_bytes(metadata)), "actions_digest": _sha256(_json_bytes(actions)), "directories": {
        target: _tree_hash(backup_root / entry["backup"]) if entry["present"] else None
        for target, entry in metadata["directories"].items()
    }}
    _atomic_write(backup_root / "integrity.json", _json_bytes(integrity))
    return backup_root


BACKUP_INTEGRITY_FIELDS = {"metadata", "directories", "files"}
# Backups written at this format always carry an integrity sidecar. A backup
# without the marker predates the sidecar and keeps an explicit compatibility
# path, so a missing sidecar on a current backup is an error rather than a
# silent downgrade to legacy handling.
BACKUP_FORMAT = 2


def _write_backup_integrity(backup_root: Path, metadata: dict[str, Any], snapshot: dict[str, Any]) -> None:
    """Bind a backup's metadata to the content digests it records."""
    integrity = {
        "metadata": _sha256(_json_bytes(metadata)),
        "directories": dict(snapshot.get("directories", {})),
        "files": dict(snapshot.get("files", {})),
    }
    _atomic_write(backup_root / "integrity.json", _json_bytes(integrity))


def _backup_format(metadata: dict[str, Any]) -> int:
    declared = metadata.get("backup_format")
    if declared is None:
        return 1
    if type(declared) is not int or declared < 1:
        raise InstallError("Backup format marker is invalid")
    return declared


def _verify_backup_integrity(backup_root: Path, metadata: dict[str, Any]) -> None:
    """Require the sidecar for the current format; keep older backups readable."""
    declared = _backup_format(metadata)
    path = backup_root / "integrity.json"
    if not path.exists():
        if declared >= BACKUP_FORMAT:
            raise InstallError(
                f"Backup is missing its integrity sidecar: {path.name}"
            )
        return
    _assert_no_reparse_points(path, "backup integrity")
    integrity = _read_json(path)
    snapshot = metadata.get("snapshot", {})
    if (set(integrity) != BACKUP_INTEGRITY_FIELDS
            or not isinstance(integrity.get("metadata"), str)
            or HASH_PATTERN.fullmatch(integrity["metadata"]) is None
            or integrity["metadata"] != _sha256(_json_bytes(metadata))):
        raise InstallError("Backup metadata integrity check failed")
    if (integrity.get("directories") != snapshot.get("directories", {})
            or integrity.get("files") != snapshot.get("files", {})):
        raise InstallError("Backup content integrity map is invalid")


def _validate_backup_metadata(
    metadata: dict[str, Any],
    metadata_path: Path,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    schema_version = metadata.get("schema_version")
    if type(schema_version) is not int or schema_version not in {1, 2, 3}:
        raise InstallError(f"Unsupported backup metadata schema: {metadata_path}")
    expected_fields = BACKUP_FIELDS_V1 if schema_version == 1 else BACKUP_FIELDS_V2
    if schema_version == 3 and manifest["platform"] == "claude" and "previous_state_text" in metadata:
        expected_fields = expected_fields | {"previous_state_text"}
    if set(metadata) != expected_fields:
        raise InstallError(f"Invalid backup metadata fields: {metadata_path}")
    if schema_version >= 2:
        stored_manifest = metadata["manifest"]
        if not isinstance(stored_manifest, dict):
            raise InstallError(f"Invalid backup manifest: {metadata_path}")
        manifest = _validate_manifest(stored_manifest, platform=manifest["platform"])
    previous_state = metadata["previous_state"]
    if previous_state is not None:
        if not isinstance(previous_state, dict):
            raise InstallError(f"Invalid previous installation state: {metadata_path}")
        if manifest["platform"] == "claude" and "schema_version" not in previous_state:
            _manual_claude_state(previous_state, metadata_path)
        else:
            _validate_state(previous_state, metadata_path, platform=manifest["platform"])
    if "previous_state_text" in metadata:
        text = metadata["previous_state_text"]
        try:
            matching_state = isinstance(text, str) and json.loads(text) == previous_state
        except ValueError:
            matching_state = False
        if previous_state is None or "schema_version" in previous_state or not matching_state:
            raise InstallError(f"Invalid legacy installation state text: {metadata_path}")

    directories = metadata["directories"]
    if not isinstance(directories, dict):
        raise InstallError(f"Invalid backup directory metadata: {metadata_path}")
    allowed_directories = {item["target"] for item in manifest["managed_directories"]}
    for relative, entry in directories.items():
        relative = _validate_relative_path(relative, "backup directory target")
        if relative not in allowed_directories or not isinstance(entry, dict):
            raise InstallError(f"Unknown backup directory target: {relative}")
        if set(entry) != {"present", "backup"} or type(entry.get("present")) is not bool:
            raise InstallError(f"Invalid backup directory entry: {relative}")
        expected = (Path("directories") / relative).as_posix()
        if entry.get("backup") != expected:
            raise InstallError(f"Invalid backup source for managed directory: {relative}")

    blocks = metadata["blocks"]
    if not isinstance(blocks, dict):
        raise InstallError(f"Invalid backup block metadata: {metadata_path}")
    allowed_blocks = {f"{item['target']}::{item['begin']}": item for item in manifest["managed_blocks"]}
    block_fields = {"target", "begin", "end", "insert_before", "previous"}
    for key, entry in blocks.items():
        item = allowed_blocks.get(key) if isinstance(key, str) else None
        if (item is None or not isinstance(entry, dict)
                or set(entry) - {"created_file", "mode"} != block_fields
                or type(entry.get("created_file", False)) is not bool
                or ("mode" in entry and (type(entry["mode"]) is not int or not 0 <= entry["mode"] <= 0o7777))
                or (entry.get("created_file") and entry["previous"] is not None)):
            raise InstallError(f"Invalid backup block entry: {key!r}")
        for field in ("target", "begin", "end", "insert_before"):
            if entry[field] != item.get(field):
                raise InstallError(f"Backup block does not match the manifest: {key}")
        if entry["previous"] is not None and not isinstance(entry["previous"], str):
            raise InstallError(f"Invalid previous backup block: {key}")
    return metadata


def _load_backup_metadata(
    backup_root: Path,
    repo_root: Path = REPO_ROOT,
    *, platform: str = "codex",
) -> tuple[dict[str, Any], dict[str, Any]]:
    metadata_path = backup_root / "backup.json"
    _assert_no_reparse_points(metadata_path, "backup metadata")
    metadata = _read_json(metadata_path)
    schema_version = metadata.get("schema_version")
    if type(schema_version) is not int or schema_version not in {1, 2, 3}:
        raise InstallError(f"Unsupported backup metadata schema: {metadata_path}")
    if schema_version >= 2:
        stored_manifest = metadata.get("manifest")
        if not isinstance(stored_manifest, dict):
            raise InstallError(f"Invalid backup manifest: {metadata_path}")
        manifest = _validate_manifest(stored_manifest, platform=platform)
    else:
        manifest = _load_manifest(repo_root, platform=platform)
    metadata = _validate_backup_metadata(metadata, metadata_path, manifest)
    if schema_version == 3 or (backup_root / "integrity.json").exists():
        integrity_path = backup_root / "integrity.json"
        _assert_no_reparse_points(integrity_path, "backup integrity")
        integrity = _read_json(integrity_path)
        if (set(integrity) != {"metadata", "directories", "actions_digest"}
                or not isinstance(integrity["actions_digest"], str)
                or HASH_PATTERN.fullmatch(integrity["actions_digest"]) is None
                or integrity["metadata"] != _sha256(_json_bytes(metadata))):
            raise InstallError("Backup metadata integrity check failed")
        digests = integrity["directories"]
        if not isinstance(digests, dict) or set(digests) != set(metadata["directories"]):
            raise InstallError("Backup directory integrity map is invalid")
        for target, entry in metadata["directories"].items():
            source = _validated_backup_source(backup_root, entry["backup"]) if entry["present"] else None
            actual = _tree_hash(source) if source is not None else None
            if actual != digests[target]:
                raise InstallError(f"Backup content integrity check failed: {target}")
    return metadata, manifest


def _validated_backup_source(backup_root: Path, relative: str) -> Path:
    _validate_relative_path(relative, "backup source")
    source = backup_root / relative
    _assert_no_reparse_points(source, "backup source")
    try:
        source.resolve(strict=True).relative_to(backup_root.resolve(strict=True))
    except (FileNotFoundError, ValueError) as exc:
        raise InstallError(f"Backup source is missing or outside the backup directory: {source}") from exc
    if not source.is_dir():
        raise InstallError(f"Backup source is not a normal directory: {source}")
    _tree_files(source)
    return source


def _validated_backup_root(codex_home: Path, backup_root: Path, *, platform: str = "codex") -> Path:
    backup_parent = _safe_target(codex_home, BACKUP_DIR_NAME)
    backup_root = _lexical_absolute(backup_root)
    _assert_no_reparse_points(backup_root, "backup directory")
    try:
        backup_root.resolve(strict=True).relative_to(backup_parent.resolve(strict=True))
    except (FileNotFoundError, ValueError) as exc:
        raise InstallError(f"Backup directory is outside {_home_label(platform)}: {backup_root}") from exc
    if not backup_root.is_dir():
        raise InstallError(f"Backup directory is not a normal directory: {backup_root}")
    return backup_root


@contextmanager
def installation_lock(codex_home: Path):
    """OS-owned lock: process termination releases it without a stale-lock timer."""
    path = _safe_target(codex_home, LOCK_NAME)
    with path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if not handle.tell():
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
            raise InstallError("Another installation or recovery is in progress") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _reject_parked_directories(home: Path, actions: list[dict[str, Any]]) -> None:
    """Refuse foreign parked directories before any backup or transaction exists."""
    for action in actions:
        if action["kind"] == "directory":
            target = _safe_target(home, action["target"])
            parked = target.with_name(f".{target.name}.harness-previous")
            _assert_no_reparse_points(parked, "previous directory")
            if parked.exists():
                raise InstallError(f"Pre-existing temporary directory; no transaction started: {parked}")


def _start_transaction(home: Path, backup: Path, actions: list[dict[str, Any]]) -> None:
    _reject_parked_directories(home, actions)
    _atomic_write(_safe_target(home, TRANSACTION_NAME), _json_bytes({
        "schema_version": 1, "backup": str(backup), "actions": actions,
        "backup_digest": _sha256((backup / "backup.json").read_bytes()),
    }))


def _finish_transaction(home: Path) -> None:
    _safe_target(home, TRANSACTION_NAME).unlink(missing_ok=True)


def _action_digest(home: Path, action: dict[str, Any], manifest: dict[str, Any]) -> str | None:
    target = _safe_target(home, action["target"])
    if action["kind"] == "directory":
        return _tree_hash(target)
    item = next(b for b in manifest["managed_blocks"]
                if b["target"] == action["target"] and b["begin"] == action["begin"])
    located = _locate_block(_read_text_or_empty(target), item["begin"], item["end"])
    return _sha256(located.text.replace("\r\n", "\n").encode()) if located else None


def _transaction_owner(home: Path, record: dict[str, Any]) -> str | None:
    """Owner recorded by a transaction's backup, in the current or follower format."""
    return _backup_manifest_platform(home, record.get("backup"))


def recover(codex_home: Path, repo_root: Path = REPO_ROOT, *, platform: str = "codex") -> dict[str, Any]:
    home = _validated_codex_home(codex_home, label=_home_label(platform))
    with installation_lock(home):
        path = _safe_target(home, TRANSACTION_NAME)
        if not path.exists():
            raise InstallError("No unfinished installation transaction")
        record = _read_json(path)
        owner = _transaction_owner(home, record)
        if owner is not None and owner != platform:
            raise _foreign_home_error(platform, owner)
        if (set(record) != {"schema_version", "backup", "backup_digest", "actions"}
                or type(record["schema_version"]) is not int or record["schema_version"] != 1):
            raise InstallError("Invalid transaction record")
        backup = _validated_backup_root(home, Path(record["backup"]), platform=platform)
        metadata, manifest = _load_backup_metadata(backup, repo_root, platform=platform)
        if record["backup_digest"] != _sha256((backup / "backup.json").read_bytes()):
            raise InstallError("Transaction backup changed")
        actions = record["actions"]
        if (not isinstance(actions, list) or metadata["schema_version"] != 3
                or _sha256(_json_bytes(actions)) != _read_json(backup / "integrity.json")["actions_digest"]):
            raise InstallError("Invalid transaction actions")
        block_items = {f"{b['target']}::{b['begin']}": b for b in manifest["managed_blocks"]}
        directories = {d["target"] for d in manifest["managed_directories"]}
        parked_paths: list[tuple[Path, Path | None]] = []
        for action in actions:
            target = _safe_target(home, action["target"])
            allowed = {action["current"], action["desired"]}
            if action["kind"] == "directory" and action["target"] in directories:
                current = _tree_hash(target)
                parked = target.with_name(f".{target.name}.harness-previous")
                _assert_no_reparse_points(parked, "previous directory")
                if parked.exists():
                    digest = _tree_hash(parked)
                    restore_live = current is None and digest in allowed and action["target"] in metadata["directories"]
                    parked_paths.append((parked, target if restore_live else None))
                    if restore_live:
                        allowed.add(None)
            elif action["kind"] == "block":
                item = block_items.get(f"{action['target']}::{action['begin']}")
                if item is None:
                    raise InstallError("Unknown transaction block")
                located = _locate_block(_read_text_or_empty(target), item["begin"], item["end"])
                current = _sha256(located.text.replace("\r\n", "\n").encode()) if located else None
            else:
                raise InstallError("Unknown transaction target")
            if current not in allowed:
                raise InstallError(f"Managed content changed since interruption; recovery refused: {action['target']}")
        # All content and backup checks precede writes. Preserve outside-block edits.
        for parked, live in parked_paths:
            settle_parked_directory(backup, parked, live)
        _restore_backup(home, backup, repo_root, platform=platform)
        _finish_transaction(home)
        return {"recovered_from": str(backup), "previous_version": (metadata["previous_state"] or {}).get("harness_version")}


def apply_plan(
    codex_home: Path, expected_plan: str, adopt_existing: bool = False,
    repo_root: Path = REPO_ROOT, *, allow_removals: bool = False,
    skipped_skills: list[str] | None = None, platform: str = "codex",
) -> dict[str, Any]:
    # Reject stale plans and selection changes before even creating the lock file.
    # _apply_plan rebuilds the plan under the lock to catch intervening changes.
    plan = build_plan(codex_home, repo_root, skipped_skills=skipped_skills, platform=platform)
    if plan["plan_id"] != expected_plan:
        raise InstallError(f"Plan changed: expected {expected_plan}, current {plan['plan_id']}")
    with installation_lock(codex_home):
        try:
            return _apply_plan(
                codex_home, expected_plan, adopt_existing, repo_root,
                allow_removals=allow_removals, skipped_skills=plan["skipped_skills"], platform=platform,
            )
        except OSError as exc:
            raise InstallError(f"Installation preparation failed; check transaction status: {exc}") from exc


def _apply_plan(
    codex_home: Path,
    expected_plan: str,
    adopt_existing: bool = False,
    repo_root: Path = REPO_ROOT,
    *, allow_removals: bool = False, skipped_skills: list[str] | None = None, platform: str = "codex",
) -> dict[str, Any]:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    plan = build_plan(codex_home, repo_root, skipped_skills=skipped_skills, platform=platform)
    if plan["plan_id"] != expected_plan:
        raise InstallError(f"Plan changed: expected {expected_plan}, current {plan['plan_id']}")
    conflicts = [action for action in plan["actions"] if action["status"] == "conflict"]
    if conflicts:
        targets = ", ".join(action["target"] for action in conflicts)
        raise InstallError(f"Locally modified managed content will not be overwritten: {targets}")
    adoptions = [action for action in plan["actions"] if action["status"] == "adopt"]
    if adoptions and not adopt_existing:
        targets = ", ".join(action["target"] for action in adoptions)
        raise InstallError(f"Existing unmanaged content requires --adopt-existing: {targets}")
    if any(a["status"] == "remove" for a in plan["actions"]) and not allow_removals:
        raise InstallError("Retired components require explicit --allow-removals")

    skipped_skills = plan["skipped_skills"]
    manifest = select_skill_manifest(_load_manifest(repo_root, platform=platform), skipped_skills)
    previous_state, raw_previous_state = _read_state(codex_home, platform)
    if (previous_state is not None and previous_state["harness_version"] == plan["harness_version"]
            and raw_previous_state.get("schema_version") == 2
            and previous_state["skipped_skills"] == skipped_skills
            and all(a["status"] == "unchanged" for a in plan["actions"])):
        return {"plan_id": plan["plan_id"], "backup": previous_state["last_backup"],
                "harness_version": plan["harness_version"], "unchanged": True}
    manifest = _effective_manifest(codex_home, manifest, previous_state, repo_root)
    _reject_parked_directories(codex_home, plan["actions"])
    backup = _backup_current(codex_home, repo_root, manifest, raw_previous_state, plan["actions"])
    _start_transaction(codex_home, backup, plan["actions"])

    try:
        for item in manifest["managed_directories"]:
            action = next(
                action
                for action in plan["actions"]
                if action["kind"] == "directory" and action["target"] == item["target"]
            )
            if action["status"] == "unchanged":
                continue
            if action["status"] == "remove":
                target = _safe_target(codex_home, item["target"])
                retire_directory(target)
                continue
            source = _safe_source(repo_root, item["source"])
            target = _safe_target(codex_home, item["target"])
            _copy_directory_atomic(source, target, ignored_names=_skill_source_ignores(platform))

        grouped_blocks: dict[str, list[dict[str, Any]]] = {}
        for item in manifest["managed_blocks"]:
            grouped_blocks.setdefault(item["target"], []).append(item)
        for relative, items in grouped_blocks.items():
            target = _safe_target(codex_home, relative)
            text = _read_text_or_empty(target)
            changed = False
            for item in items:
                action = next(
                    action
                    for action in plan["actions"]
                    if action["kind"] == "block"
                    and action["target"] == item["target"]
                    and action["begin"] == item["begin"]
                )
                if action["status"] == "unchanged":
                    continue
                if action["status"] == "remove":
                    text = _remove_or_restore_block(text, item, None)
                    changed = True
                    continue
                body = _safe_source(repo_root, item["source"]).read_text(encoding="utf-8")
                text = _upsert_block(text, item, body)
                changed = True
            if changed:
                _atomic_write(target, text.encode("utf-8"), preserve_mode=True)

        # Check the original plan while it still contains retired targets.
        for action in plan["actions"]:
            if _action_digest(codex_home, action, manifest) != action["desired"]:
                raise InstallError(f"Post-install action verification failed: {action['target']}")

        new_state = {
            "schema_version": 2,
            "platform": platform,
            "skipped_skills": skipped_skills,
            "harness_version": manifest["harness_version"],
            "installed_at": datetime.now(UTC).isoformat(),
            "source_repo": str(repo_root.resolve()),
            "directories": {
                action["target"]: action["desired"] for action in plan["actions"] if action["kind"] == "directory" and action["desired"] is not None
            },
            "blocks": {
                f"{action['target']}::{action['begin']}": action["desired"]
                for action in plan["actions"]
                if action["kind"] == "block" and action["desired"] is not None
            },
            "last_backup": str(backup),
        }
        _atomic_write(_state_path(codex_home), json.dumps(new_state, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
        verified = build_plan(
            codex_home, repo_root, _in_transaction=True, skipped_skills=skipped_skills, platform=platform,
        )
        not_clean = [action for action in verified["actions"] if action["status"] != "unchanged"]
        intended = {(a["kind"], a["target"], a.get("begin")): a["desired"] for a in plan["actions"]}
        not_clean.extend(a for a in verified["actions"]
                         if a["current"] != intended[(a["kind"], a["target"], a.get("begin"))])
        if not_clean:
            raise InstallError("Post-install verification failed")
    except BaseException as exc:
        try:
            _restore_backup(codex_home, backup, repo_root, platform=platform)
            _finish_transaction(codex_home)
        except Exception as restore_exc:
            raise InstallError(
                f"Installation failed and automatic restore also failed; run recover --{platform}-home "
                f"with this home: {restore_exc}"
            ) from exc
        if isinstance(exc, InstallError):
            raise
        raise InstallError(f"Installation failed; previous managed content was restored: {exc}") from exc
    _finish_transaction(codex_home)
    return {"plan_id": plan["plan_id"], "backup": str(backup), "harness_version": manifest["harness_version"]}


def _restore_backup(codex_home: Path, backup_root: Path, repo_root: Path = REPO_ROOT, *,
                    platform: str = "codex") -> dict[str, Any] | None:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    backup_root = _validated_backup_root(codex_home, backup_root, platform=platform)
    metadata, manifest = _load_backup_metadata(backup_root, repo_root, platform=platform)

    directory_operations: list[tuple[Path, Path | None]] = []
    for relative, entry in metadata.get("directories", {}).items():
        target = _safe_target(codex_home, relative)
        _assert_no_reparse_points(target, "managed target")
        if target.exists():
            if not target.is_dir():
                raise InstallError(f"Managed target is not a directory: {target}")
        source = _validated_backup_source(backup_root, entry["backup"]) if entry["present"] else None
        directory_operations.append((target, source))

    block_outputs: list[tuple[Path, str | None, int | None]] = []
    block_items = {f"{item['target']}::{item['begin']}": item for item in manifest["managed_blocks"]}
    grouped: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for key, entry in metadata.get("blocks", {}).items():
        item = block_items[key]
        grouped.setdefault(item["target"], []).append((item, entry))
    for relative, entries in grouped.items():
        target = _safe_target(codex_home, relative)
        text = _read_text_or_empty(target)
        for item, entry in reversed(entries):
            text = _remove_or_restore_block(text, item, entry.get("previous"), exact="previous_state_text" in metadata)
        remove_created = any(entry.get("created_file") for _, entry in entries) and not text.strip()
        mode = next((entry["mode"] for _, entry in entries if "mode" in entry), None)
        block_outputs.append((target, None if remove_created else text, mode))

    for target, source in directory_operations:
        if source is not None:
            _copy_directory_atomic(source, target)
        elif target.exists():
            retire_directory(target)
    for target, text, mode in block_outputs:
        if text is None:
            target.unlink(missing_ok=True)
        else:
            _atomic_write(target, text.encode("utf-8"), preserve_mode=True, mode=mode)

    for target, source in directory_operations:
        if _tree_hash(target) != (_tree_hash(source) if source else None):
            raise InstallError(f"Restored directory verification failed: {target}")
    for target, text, _ in block_outputs:
        if (text is None and target.exists()) or (text is not None and _read_text_or_empty(target) != text):
            raise InstallError(f"Restored block verification failed: {target}")

    previous_state = metadata.get("previous_state")
    if previous_state is None:
        _state_path(codex_home).unlink(missing_ok=True)
    else:
        text = metadata.get("previous_state_text")
        if text is None:
            text = json.dumps(previous_state, ensure_ascii=False, indent=2) + "\n"
        _atomic_write(_state_path(codex_home), text.encode("utf-8"))
    return previous_state


def rollback(codex_home: Path, repo_root: Path = REPO_ROOT, *, platform: str = "codex") -> dict[str, Any]:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    with installation_lock(codex_home):
        return _rollback(codex_home, repo_root, platform=platform)


def _rollback(codex_home: Path, repo_root: Path = REPO_ROOT, *, platform: str = "codex") -> dict[str, Any]:
    codex_home = _validated_codex_home(codex_home, label=_home_label(platform))
    _ensure_idle(codex_home, platform=platform)
    state, raw_state = _read_state(codex_home, platform)
    if state is None or "schema_version" not in raw_state or not state.get("last_backup"):
        raise InstallError("No installed release is available to roll back")

    backup_root = _validated_backup_root(codex_home, Path(state["last_backup"]), platform=platform)
    metadata, manifest = _load_backup_metadata(backup_root, repo_root, platform=platform)
    changed_targets: list[str] = []
    for item in manifest["managed_directories"]:
        expected = state["directories"].get(item["target"])
        if _tree_hash(_safe_target(codex_home, item["target"])) != expected:
            changed_targets.append(item["target"])
    for item in manifest["managed_blocks"]:
        key = f"{item['target']}::{item['begin']}"
        expected = state["blocks"].get(key)
        text = _read_text_or_empty(_safe_target(codex_home, item["target"]))
        located = _locate_block(text, item["begin"], item["end"])
        current = _sha256(located.text.replace("\r\n", "\n").encode("utf-8")) if located else None
        if current != expected:
            changed_targets.append(item["target"])
    if changed_targets:
        targets = ", ".join(dict.fromkeys(changed_targets))
        raise InstallError(f"Managed content changed after installation; rollback refused: {targets}")

    actions: list[dict[str, Any]] = []
    for relative, entry in metadata["directories"].items():
        desired = _tree_hash(backup_root / entry["backup"]) if entry["present"] else None
        actions.append({"kind": "directory", "target": relative, "current": state["directories"].get(relative),
                        "desired": desired, "status": "update"})
    for key, entry in metadata["blocks"].items():
        previous = entry["previous"]
        desired = _sha256(previous.replace("\r\n", "\n").encode()) if previous is not None else None
        actions.append({"kind": "block", "target": entry["target"], "begin": entry["begin"],
                        "current": state["blocks"].get(key), "desired": desired, "status": "update"})
    _reject_parked_directories(codex_home, actions)
    undo = _backup_current(codex_home, repo_root, manifest, state, actions)
    _start_transaction(codex_home, undo, actions)
    previous_state = _restore_backup(codex_home, backup_root, repo_root, platform=platform)
    _finish_transaction(codex_home)
    return {"restored_from": str(backup_root), "previous_version": (previous_state or {}).get("harness_version")}


def _print_plan(plan: dict[str, Any], *, platform: str = "codex") -> None:
    print(f"Plan ID: {plan['plan_id']}")
    print(f"Harness version: {plan['harness_version']}")
    print(f"{_home_label(platform)}: {plan[f'{platform}_home']}")
    print(f"Skipped skills: {', '.join(plan['skipped_skills']) or '(none)'}")
    print_review_owner_transition(plan)
    for action in plan["actions"]:
        suffix = f" [{action['begin']}]" if action["kind"] == "block" else ""
        if reason := action.get("reason"):
            suffix += f" ({reason})"
        print(f"- {action['status']:9} {action['kind']:9} {action['target']}{suffix}")


def print_review_owner_transition(plan: dict[str, Any]) -> None:
    selected = {action["target"]: action["desired"] is not None for action in plan["actions"]}
    if selected.get("skills/pah-review"):
        for previous in ("independent-review", "code-review"):
            if selected.get(f"skills/{previous}") is False:
                print(f"Required review skill: {previous} -> pah-review")
                break


def print_project_reconciliation_notice(repo_root: Path) -> None:
    """Keep CLI home success distinct from the agent's consumer-project work."""
    procedure = repo_root / "src/codex/skills/work-governance/references/upgrade-selection.md"
    print(
        "Tool-home operation only; project reconciliation was not performed. "
        "For the invoking consumer project, follow the selected source procedure: "
        f"{procedure.resolve()}",
        file=sys.stderr,
    )


def main(argv: list[str] | None = None, *, platform: str = "codex") -> int:
    parser = argparse.ArgumentParser(description=f"Install the {PLATFORM_LABELS.get(platform, platform)} PAH adapter.")
    parser.add_argument("command", choices=("plan", "apply", "rollback", "recover"))
    parser.add_argument(f"--{platform}-home", dest="tool_home", type=Path, required=True)
    parser.add_argument("--expected-plan")
    parser.add_argument("--adopt-existing", action="store_true")
    parser.add_argument("--show-diff", action="store_true")
    parser.add_argument("--allow-removals", action="store_true")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--skip-skill", action="append", dest="skipped_skills", metavar="NAME")
    selection.add_argument("--all-skills", action="store_const", const=[], dest="skipped_skills")
    args = parser.parse_args(argv)
    if args.command not in {"plan", "apply"} and args.skipped_skills is not None:
        parser.error("--skip-skill and --all-skills are only valid for plan/apply")

    try:
        if args.command == "plan":
            plan = build_plan(args.tool_home, skipped_skills=args.skipped_skills, platform=platform)
            _print_plan(plan, platform=platform)
            if args.show_diff:
                rendered = render_diff(args.tool_home, plan, platform=platform)
                print("\n" + (rendered if rendered else "No managed differences."))
        elif args.command == "apply":
            if not args.expected_plan:
                parser.error("apply requires --expected-plan")
            result = apply_plan(
                args.tool_home, args.expected_plan, args.adopt_existing,
                allow_removals=args.allow_removals, skipped_skills=args.skipped_skills, platform=platform,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            operation = recover if args.command == "recover" else rollback
            result = operation(args.tool_home, platform=platform)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command in {"plan", "apply"}:
            print_project_reconciliation_notice(REPO_ROOT)
        return 0
    except (InstallError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
