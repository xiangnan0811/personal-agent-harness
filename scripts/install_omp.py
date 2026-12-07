#!/usr/bin/env python3
"""Install the OMP adapter without taking ownership of the agent directory."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import stat
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
PLATFORM = "omp"
MANIFEST_PATH = REPO_ROOT / "harness" / "omp-manifest.json"
STATE_NAME = ".personal-agent-harness-state.json"
TRANSACTION_NAME = ".personal-agent-harness-transaction.json"
# OMP deliberately reuses the platform-neutral primitives that the Codex
# installer owns (path safety, locking, atomic writes, block editing, backup
# integrity) instead of duplicating them. Keep this name in sync with
# scripts/install_codex.py; the dependency fails with an explicit message.
BASE_MODULE_NAME = "install_codex.py"


def _load_codex_installer(base_dir: Path | None = None):
    directory = Path(__file__).resolve().parent if base_dir is None else base_dir
    path = directory / BASE_MODULE_NAME
    if not path.is_file():
        raise RuntimeError(
            f"Shared installer base is missing: {path}. "
            f"The OMP, AGY, and Pi adapters require scripts/{BASE_MODULE_NAME}."
        )
    spec = importlib.util.spec_from_file_location("install_codex", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ic = _load_codex_installer()
InstallError = ic.InstallError


def _manifest(repo_root: Path | None = None) -> dict[str, Any]:
    """Load the validated manifest of repo_root, or of this installer's checkout."""
    path = MANIFEST_PATH
    if repo_root is not None and ic._lexical_absolute(repo_root) != ic._lexical_absolute(REPO_ROOT):
        path = ic._lexical_absolute(repo_root) / "harness" / f"{PLATFORM}-manifest.json"
    return ic._validate_manifest(ic._read_json(path), platform=PLATFORM)


def _backup_manifest(metadata: dict[str, Any]) -> dict[str, Any]:
    stored = metadata.get("manifest")
    if stored is None:
        return _manifest()
    if not isinstance(stored, dict):
        raise InstallError("Invalid backup manifest")
    return ic._validate_manifest(stored, platform=PLATFORM)


def _source_ignores(manifest: dict[str, Any] | None = None) -> set[str]:
    return set((manifest or _manifest()).get("ignored_source_names") or [])


def _validate_variant_catalog(repo_root: Path, manifest: dict[str, Any]) -> None:
    """Reject variant roots not named by the full, unfiltered skill catalog."""
    relative = "src/omp/skills"
    root = ic._lexical_absolute(repo_root) / relative
    ic._assert_no_reparse_points(root, "managed source")
    if not root.exists():
        return
    root = ic._safe_source(repo_root, relative)
    if not root.is_dir():
        raise InstallError(f"Managed OMP variants root is not a directory: {root}")

    skills = ic._skill_names(manifest)
    try:
        for entry in root.iterdir():
            entry = ic._safe_source(repo_root, f"{relative}/{entry.name}")
            if entry.is_dir():
                if entry.name in ic.IGNORED_TREE_NAMES:
                    continue
                if entry.name not in skills:
                    raise InstallError(f"Unknown managed OMP variant skill: {entry}")
            elif entry.is_file() and (
                entry.name in ic.IGNORED_TREE_NAMES or entry.suffix.lower() in ic.IGNORED_TREE_SUFFIXES
            ):
                continue
            else:
                raise InstallError(f"Managed OMP variant is not a directory: {entry}")
    except OSError as exc:
        raise InstallError(f"Cannot inspect managed OMP variants root: {root}") from exc


def _effective_skill_sources(
    repo_root: Path, item: dict[str, Any], source: Path, ignored_names: set[str] | None,
) -> dict[str, Path] | None:
    """Resolve a sparse OMP variant over eligible canonical skill files."""
    target_parts = item["target"].split("/")
    if len(target_parts) != 2 or target_parts[0] != "skills":
        return None
    variant_relative = f"src/omp/skills/{target_parts[1]}"
    variant = ic._lexical_absolute(repo_root) / variant_relative
    ic._assert_no_reparse_points(variant, "managed source")
    if not variant.exists():
        return None
    variant = ic._safe_source(repo_root, variant_relative)
    if not variant.is_dir():
        raise InstallError(f"Managed OMP variant is not a directory: {variant}")

    copy_ignored = shutil.ignore_patterns(*ic.COPY_IGNORE_PATTERNS, *sorted(ignored_names or ()))
    base_files = {
        relative: path
        for path in ic._tree_files(source, ignored_names)
        for relative in [path.relative_to(source).as_posix()]
        if not any(copy_ignored("", [part]) for part in relative.split("/"))
    }
    base_directories = {
        parent.as_posix()
        for relative in base_files
        for parent in Path(relative).parents
        if parent != Path(".")
    }
    # Inspect the entire variant, including names the normal tree walker ignores.
    # They are not eligible replacements and must not acquire user-owned paths.
    def walk_error(error: OSError) -> None:
        raise InstallError(f"Cannot inspect managed OMP variant: {error.filename}") from error

    variant_files = ic._tree_files(variant)
    for current_name, directories, filenames in os.walk(
        variant, topdown=True, followlinks=False, onerror=walk_error,
    ):
        current = Path(current_name)
        for is_directory, names in ((True, directories), (False, filenames)):
            for name in names:
                child = current / name
                relative = child.relative_to(variant).as_posix()
                ic._safe_source(repo_root, f"{variant_relative}/{relative}")
                if (name in ic.IGNORED_TREE_NAMES or name in (ignored_names or set())
                        or copy_ignored("", [name])
                        or (not is_directory and child.suffix.lower() in ic.IGNORED_TREE_SUFFIXES)):
                    raise InstallError(f"Ignored name in managed OMP variant: {child}")
                allowed = base_directories if is_directory else base_files
                if relative not in allowed:
                    raise InstallError(f"Unknown managed OMP variant path: {child}")
    base_files.update({path.relative_to(variant).as_posix(): path for path in variant_files})
    return base_files


def _render_diff(home: Path, plan: dict[str, Any], repo_root: Path = REPO_ROOT) -> str:
    def directory_sources(item: dict[str, Any], source: Path, ignored_names: set[str] | None):
        return _effective_skill_sources(repo_root, item, source, ignored_names)

    return ic.render_diff(home, plan, repo_root, platform=PLATFORM, directory_sources=directory_sources)


def _validate_home(home: Path) -> Path:
    return ic._validated_codex_home(home, label="OMP home")


def _state_path(home: Path) -> Path:
    return ic._safe_target(home, STATE_NAME)


def _transaction_path(home: Path) -> Path:
    return ic._safe_target(home, TRANSACTION_NAME)


def _ensure_idle(home: Path) -> None:
    if _transaction_path(home).exists():
        raise InstallError("Unfinished installation transaction; run recover --omp-home with this home first")


def _write_transaction(
    home: Path,
    backup: Path,
    actions: list[dict[str, Any]],
    *,
    committed: bool = False,
    restoring: bool = False,
) -> None:
    if restoring:
        committed = False
    existing: dict[str, str] = {}
    path = _transaction_path(home)
    if path.exists():
        existing = dict(ic._read_json(path).get("unmanaged_stashes") or {})
    ic._atomic_write(
        path,
        json.dumps(
            {
                "schema_version": 1,
                "backup": str(backup),
                "backup_digest": ic._sha256((backup / "metadata.json").read_bytes()),
                "actions": actions,
                "committed": committed,
                "restoring": restoring,
                "phase": "restore" if restoring else ("cleanup" if committed else "apply"),
                "unmanaged_stashes": existing,
            },
            ensure_ascii=False,
        ).encode()
        + b"\n",
    )


def _finish_transaction(home: Path) -> None:
    path = _transaction_path(home)
    if path.exists():
        record = ic._read_json(path)
        backup = ic._lexical_absolute(Path(record["backup"])) if record.get("backup") else None
        if backup is not None and ic.pending_unmanaged_stash(backup):
            raise InstallError("Unmanaged content has not been restored; run recover")
        stashes = record.get("unmanaged_stashes") or {}
        if any(ic._lexical_absolute(Path(location)).exists() for location in stashes.values()):
            raise InstallError("Unmanaged content has not been restored; run recover")
    path.unlink(missing_ok=True)


def _set_unmanaged_stash(home: Path, relative: str, stash: Path | None) -> None:
    path = _transaction_path(home)
    if not path.exists():
        return
    record = ic._read_json(path)
    stashes = dict(record.get("unmanaged_stashes") or {})
    if stash is None:
        stashes.pop(relative, None)
    else:
        stashes[relative] = str(stash)
    record["unmanaged_stashes"] = stashes
    ic._atomic_write(path, json.dumps(record, ensure_ascii=False).encode() + b"\n")


def _putback_unmanaged(home: Path, backup: Path, relative: str, ignores: set[str]) -> None:
    stash = ic.unmanaged_stash_dir(backup, relative)
    target = ic._safe_target(home, relative)
    if not stash.exists():
        return
    ic.preserve_unmanaged_entries(stash, target, ignores, replace=True)
    if not ic.unmanaged_putback_complete(stash, target, ignores):
        raise InstallError(f"Unmanaged content was not restored: {relative}")
    shutil.rmtree(stash)
    _set_unmanaged_stash(home, relative, None)


def _apply_previous_state(home: Path, previous: dict[str, Any] | None) -> None:
    if previous is None:
        _state_path(home).unlink(missing_ok=True)
    else:
        ic._atomic_write(_state_path(home), json.dumps(previous, ensure_ascii=False, indent=2).encode() + b"\n")


def _parked_dir(home: Path, action: dict[str, Any]) -> Path | None:
    if action.get("kind") != "directory":
        return None
    target = ic._safe_target(home, action["target"])
    parked = target.with_name(f".{target.name}.harness-previous")
    ic._assert_no_reparse_points(parked, "previous directory")
    return parked if parked.exists() else None


def _reject_parked_directories(home: Path, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        parked = _parked_dir(home, action)
        if parked is not None:
            raise InstallError(f"Pre-existing temporary directory; no transaction started: {parked}")


def _block_end(action: dict[str, Any], manifest: dict[str, Any] | None = None) -> str | None:
    end = action.get("end")
    if isinstance(end, str) and end:
        return end
    begin = action.get("begin")
    target = action.get("target")
    for item in (manifest or {}).get("managed_blocks", []):
        if item.get("target") == target and item.get("begin") == begin:
            item_end = item.get("end")
            if isinstance(item_end, str) and item_end:
                return item_end
    return None


def _action_digest(home: Path, action: dict[str, Any], manifest: dict[str, Any] | None = None) -> str | None:
    if action["kind"] == "directory":
        target = ic._safe_target(home, action["target"])
        return ic._tree_hash(target, ignored_names=_source_ignores(manifest)) if target.exists() else None
    if action["kind"] == "block":
        end = _block_end(action, manifest)
        if not end:
            raise InstallError(f"Managed block action is missing end: {action['target']}")
        return _current_block_hash(
            home, {"target": action["target"], "begin": action["begin"], "end": end}
        )
    return None


def _assert_recoverable(
    home: Path, actions: list[dict[str, Any]], manifest: dict[str, Any] | None = None,
    *, created: list[str] | tuple[str, ...] = (),
) -> list[tuple[Path, Path | None]]:
    parked_paths: list[tuple[Path, Path | None]] = []
    record_path = _transaction_path(home)
    record = ic._read_json(record_path) if record_path.exists() else {}
    backup = ic._lexical_absolute(Path(record["backup"])) if record.get("backup") else None
    stashes = record.get("unmanaged_stashes") or {}
    ignores = _source_ignores(manifest)
    for action in actions:
        current = _action_digest(home, action, manifest)
        allowed = {action.get("current"), action.get("desired")}
        parked = _parked_dir(home, action)
        if parked is not None:
            restore_live = current is None and ic._tree_hash(parked, ignored_names=ignores) in allowed
            parked_paths.append((parked, ic._safe_target(home, action["target"]) if restore_live else None))
            if restore_live:
                allowed.add(None)
        if current in allowed:
            continue
        if action["kind"] == "directory" and action["target"] in created:
            target = ic._safe_target(home, action["target"])
            if ic.unmanaged_paths(target, ignores) and not ic._tree_files(target, ignores):
                continue
        stash = ic.recorded_unmanaged_stash(backup, stashes, action.get("target") or "")
        if (
            action.get("kind") == "directory"
            and stash is not None
            and ic.unmanaged_transaction_residue(ic._safe_target(home, action["target"]), stash, ignores)
        ):
            continue
        raise InstallError(
            f"Managed content changed since interruption; recovery refused: {action['target']}"
        )
    return parked_paths


def _unique_backup_dir(home: Path) -> Path:
    parent = ic._safe_target(home, ic.BACKUP_DIR_NAME)
    parent.mkdir(parents=True, exist_ok=True)
    for _ in range(64):
        name = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
        path = parent / name
        try:
            path.mkdir()
            return path
        except FileExistsError:
            continue
    raise InstallError("Cannot allocate a unique backup directory")


def _current_block_text(home: Path, item: dict[str, Any]) -> str | None:
    target = ic._safe_target(home, item["target"])
    if not target.exists():
        return None
    located = ic._locate_block(ic._read_text_or_empty(target), item["begin"], item["end"])
    return located.text if located else None


def _load_state(home: Path) -> dict[str, Any] | None:
    path = _state_path(home)
    if not path.exists():
        return None
    value = ic._read_json(path)
    return _validate_state(value, path)


def _owned_state(home: Path) -> dict[str, Any] | None:
    """Attribute the home before validating state so foreign homes report their owner."""
    path = _state_path(home)
    raw = ic._read_json(path) if path.exists() else None
    ic._require_owned_home(home, raw, PLATFORM)
    return None if raw is None else _validate_state(raw, path)


def _managed_block_platform(home: Path) -> str | None:
    return ic._managed_block_platform(home)


def _platform_from_manifest(manifest: Any) -> str | None:
    if not isinstance(manifest, dict):
        return None
    platform = manifest.get("platform")
    return platform if isinstance(platform, str) else None


def _validate_state(value: dict[str, Any], path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InstallError(f"Invalid OMP installation state: {path}")
    return ic._validate_state(value, path, platform=PLATFORM)


def _block_key(item: dict[str, Any]) -> str:
    return f"{item['target']}::{item['begin']}"


def _current_block_hash(home: Path, item: dict[str, Any]) -> str | None:
    target = ic._safe_target(home, item["target"])
    if not target.exists():
        return None
    text = ic._read_text_or_empty(target)
    located = ic._locate_block(text, item["begin"], item["end"])
    if located is None:
        return None
    return ic._sha256(located.text.replace("\r\n", "\n").encode("utf-8"))


def build_plan(
    home: Path, repo_root: Path = REPO_ROOT, *,
    _in_transaction: bool = False, skipped_skills: list[str] | None = None,
) -> dict[str, Any]:
    home = _validate_home(home)
    if not _in_transaction:
        _ensure_idle(home)
    manifest = _manifest(repo_root)
    state = _owned_state(home)
    _validate_variant_catalog(repo_root, manifest)
    skipped_skills = ic.resolve_skipped_skills(manifest, state, skipped_skills, platform=PLATFORM)
    manifest = ic.select_skill_manifest(manifest, skipped_skills)
    if state is not None and ic._compare_semver(state["harness_version"], manifest["harness_version"]) > 0:
        raise InstallError(
            f"Installed harness {state['harness_version']} is newer than candidate "
            f"{manifest['harness_version']}; use a newer source or the recorded rollback"
        )
    previous_directories = (state or {}).get("directories", {})
    previous_blocks = (state or {}).get("blocks", {})
    actions: list[dict[str, Any]] = []
    for item in manifest["managed_directories"]:
        source = ic._safe_source(repo_root, item["source"])
        if not source.is_dir():
            raise InstallError(f"Missing managed source directory: {source}")
        target = ic._safe_target(home, item["target"])
        effective_sources = _effective_skill_sources(repo_root, item, source, _source_ignores(manifest))
        desired = (ic._tree_hash(source, ignored_names=_source_ignores(manifest))
                   if effective_sources is None
                   else ic._tree_hash_entries(sorted(effective_sources.items())))
        current = ic._tree_hash(target, ignored_names=_source_ignores(manifest)) if target.exists() else None
        expected = previous_directories.get(item["target"])
        actions.append(
            {
                "kind": "directory",
                "source": item["source"],
                "target": item["target"],
                "current": current,
                "desired": desired,
                "expected": expected,
                "status": ic._classify(current, desired, expected, target.exists()),
            }
        )
    for item in manifest["managed_blocks"]:
        source = ic._safe_source(repo_root, item["source"])
        if not source.is_file():
            raise InstallError(f"Missing managed block source: {source}")
        body = source.read_text(encoding="utf-8")
        desired_full = ic._block_text(item["begin"], item["end"], body)
        desired = ic._sha256(desired_full.replace("\r\n", "\n").encode("utf-8"))
        current = _current_block_hash(home, item)
        expected = previous_blocks.get(_block_key(item))
        target = ic._safe_target(home, item["target"])
        located = None
        if target.exists():
            located = ic._locate_block(ic._read_text_or_empty(target), item["begin"], item["end"])
        actions.append(
            {
                "kind": "block",
                "source": item["source"],
                "target": item["target"],
                "begin": item["begin"],
                "end": item["end"],
                "current": current,
                "desired": desired,
                "expected": expected,
                "status": ic._classify(current, desired, expected, located is not None),
            }
        )
    _append_retired_actions(home, manifest, state, actions)
    payload = json.dumps(
        {
            "harness_version": manifest["harness_version"],
            "skipped_skills": skipped_skills,
            "home": str(home.resolve()),
            "actions": actions,
            "manifest_digest": ic._sha256(ic._json_bytes(manifest)),
            "state_digest": ic._sha256(json.dumps(state, sort_keys=True, separators=(",", ":")).encode())
            if state
            else None,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "plan_id": hashlib.sha256(payload).hexdigest()[:16],
        "harness_version": manifest["harness_version"],
        "skipped_skills": skipped_skills,
        "omp_home": str(home),
        "actions": actions,
    }


def _append_retired_actions(
    home: Path,
    manifest: dict[str, Any],
    state: dict[str, Any] | None,
    actions: list[dict[str, Any]],
) -> None:
    if not state:
        return
    ignores = _source_ignores(manifest)
    managed_dirs = {item["target"] for item in manifest["managed_directories"]}
    managed_blocks = {_block_key(item) for item in manifest["managed_blocks"]}
    for target, digest in state.get("directories", {}).items():
        if target in managed_dirs:
            continue
        path = ic._safe_target(home, target)
        current = ic._tree_hash(path, ignored_names=ignores) if path.exists() else None
        unmanaged = bool(ic.unmanaged_paths(path, ignores))
        actions.append(
            {
                "kind": "directory",
                "source": target,
                "target": target,
                "current": current,
                "desired": None,
                "expected": digest,
                "status": "remove" if current == digest and not unmanaged else "conflict",
                **({"reason": "retired skill contains unmanaged entries"} if unmanaged else {}),
            }
        )
    for key, digest in state.get("blocks", {}).items():
        if key in managed_blocks:
            continue
        target, begin = key.split("::", 1)
        end = _retired_block_end(home, state, target, begin, manifest)
        item = {"target": target, "begin": begin, "end": end or ""}
        current = _current_block_hash(home, item) if end else None
        action = {
            "kind": "block",
            "source": target,
            "target": target,
            "begin": begin,
            "current": current,
            "desired": None,
            "expected": digest,
            "status": "remove" if current == digest else "conflict",
        }
        if end:
            action["end"] = end
        actions.append(action)


def _retired_block_end(
    home: Path,
    state: dict[str, Any],
    target: str,
    begin: str,
    manifest: dict[str, Any],
) -> str | None:
    end = _block_end({"target": target, "begin": begin}, manifest)
    if end:
        return end
    backup = state.get("last_backup")
    if not backup:
        return None
    try:
        metadata_path = ic._validated_backup_root(home, Path(backup), platform=PLATFORM) / "metadata.json"
    except InstallError:
        return None
    if not metadata_path.is_file():
        return None
    metadata = ic._read_json(metadata_path)
    info = (metadata.get("snapshot") or {}).get("blocks") or {}
    stored = info.get(f"{target}::{begin}")
    if isinstance(stored, dict):
        marker = stored.get("end")
        if isinstance(marker, str) and marker:
            return marker
    return _block_end({"target": target, "begin": begin}, metadata.get("manifest") or {})


def apply_plan(
    home: Path,
    expected_plan: str,
    adopt_existing: bool = False,
    repo_root: Path = REPO_ROOT,
    *,
    allow_removals: bool = False,
    skipped_skills: list[str] | None = None,
) -> dict[str, Any]:
    # Reject stale plans and selection changes before even creating the lock file.
    plan = build_plan(home, repo_root, skipped_skills=skipped_skills)
    if plan["plan_id"] != expected_plan:
        raise InstallError(f"Plan changed: expected {expected_plan}, current {plan['plan_id']}")
    with ic.installation_lock(home):
        home = _validate_home(home)
        # Revalidate under the lock using the same resolved selection.
        plan = build_plan(home, repo_root, skipped_skills=plan["skipped_skills"])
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
        if any(action["status"] == "remove" for action in plan["actions"]) and not allow_removals:
            raise InstallError("Retired components require explicit --allow-removals")
        skipped_skills = plan["skipped_skills"]
        manifest = ic.select_skill_manifest(_manifest(repo_root), skipped_skills)
        previous_state = _load_state(home)
        if (
            previous_state is not None
            and previous_state["harness_version"] == plan["harness_version"]
            and previous_state["schema_version"] == 2
            and previous_state["skipped_skills"] == skipped_skills
            and all(action["status"] == "unchanged" for action in plan["actions"])
        ):
            return {
                "plan_id": plan["plan_id"],
                "backup": previous_state["last_backup"],
                "harness_version": plan["harness_version"],
                "unchanged": True,
            }
        _reject_parked_directories(home, plan["actions"])
        backup = _unique_backup_dir(home)
        snapshot: dict[str, Any] = {"directories": {}, "blocks": {}, "created": []}
        for action in plan["actions"]:
            target = ic._safe_target(home, action["target"])
            if action["kind"] == "directory":
                if not target.exists():
                    snapshot["created"].append(action["target"])
                    continue
                stored = backup / "directories" / action["target"]
                ic._copy_directory_atomic(target, stored)
                snapshot["directories"][action["target"]] = ic._tree_hash(stored)
            elif action["kind"] == "block":
                snapshot["blocks"][_block_key({"target": action["target"], "begin": action["begin"]})] = {
                    "target": action["target"],
                    "begin": action["begin"],
                    "end": action["end"],
                    "previous": _current_block_text(
                        home, {"target": action["target"], "begin": action["begin"], "end": action["end"]}
                    ),
                    "created_file": not target.exists(),
                    **({"mode": stat.S_IMODE(target.stat().st_mode)}
                       if os.name != "nt" and target.exists() else {}),
                }
        metadata = {
            "schema_version": 1,
            "backup_format": ic.BACKUP_FORMAT,
            "previous_state": previous_state,
            "snapshot": snapshot,
            "manifest": manifest,
        }
        ic._atomic_write(backup / "metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2).encode() + b"\n")
        ic._write_backup_integrity(backup, metadata, snapshot)
        _write_transaction(home, backup, plan["actions"], committed=False)
        try:
            for action in plan["actions"]:
                if action["status"] == "unchanged":
                    continue
                target = ic._safe_target(home, action["target"])
                if action["status"] == "remove":
                    if action["kind"] == "directory" and target.is_dir():
                        ic.retire_directory(target)
                    elif action["kind"] == "block" and target.is_file():
                        item = {
                            "begin": action["begin"],
                            "end": action.get("end", ""),
                            "target": action["target"],
                        }
                        text = ic._remove_or_restore_block(ic._read_text_or_empty(target), item, None)
                        if text.strip():
                            ic._atomic_write(target, text.encode("utf-8"), preserve_mode=True)
                        else:
                            target.unlink()
                    continue
                source = ic._safe_source(repo_root, action["source"])
                if action["kind"] == "directory":
                    ignores = _source_ignores(manifest)
                    effective_sources = _effective_skill_sources(repo_root, action, source, ignores)
                    ic._copy_directory_atomic(
                        source,
                        target,
                        ignored_names=ignores,
                        preserve_names=ignores,
                        source_files=effective_sources,
                        expected_digest=action["desired"],
                    )
                else:
                    body = source.read_text(encoding="utf-8")
                    text = ic._read_text_or_empty(target)
                    item = {
                        "begin": action["begin"],
                        "end": action["end"],
                        "target": action["target"],
                    }
                    text = ic._upsert_block(text, item, body)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    ic._atomic_write(target, text.encode("utf-8"), preserve_mode=True)
            new_state = {
                "schema_version": 2,
                "platform": PLATFORM,
                "skipped_skills": skipped_skills,
                "harness_version": manifest["harness_version"],
                "installed_at": datetime.now(UTC).isoformat(),
                "source_repo": str(repo_root.resolve()),
                "directories": {
                    action["target"]: action["desired"]
                    for action in plan["actions"]
                    if action["kind"] == "directory" and action["status"] != "remove"
                },
                "blocks": {
                    f"{action['target']}::{action['begin']}": action["desired"]
                    for action in plan["actions"]
                    if action["kind"] == "block" and action["status"] != "remove"
                },
                "last_backup": str(backup),
            }
            ic._atomic_write(_state_path(home), json.dumps(new_state, ensure_ascii=False, indent=2).encode() + b"\n")
            verified = build_plan(
                home, repo_root, _in_transaction=True, skipped_skills=skipped_skills,
            )
            if any(action["status"] != "unchanged" for action in verified["actions"]):
                raise InstallError("Post-apply verification failed")
            _write_transaction(home, backup, plan["actions"], committed=True)
            _finish_transaction(home)
        except BaseException as exc:
            try:
                _write_transaction(home, backup, plan["actions"], restoring=True)
                for parked, live in _assert_recoverable(home, plan["actions"], manifest, created=snapshot["created"]):
                    ic.settle_parked_directory(backup, parked, live, preserve_names=_source_ignores(manifest))
                _restore_backup(home, backup)
                _apply_previous_state(home, previous_state)
                _finish_transaction(home)
            except Exception:
                raise InstallError("Installation failed; run recover --omp-home") from exc
            if isinstance(exc, InstallError):
                raise
            raise InstallError(f"Installation failed; previous managed content was restored: {exc}") from exc
        return {"plan_id": plan["plan_id"], "backup": str(backup), "harness_version": manifest["harness_version"]}


def _verify_snapshot(backup: Path, metadata: dict[str, Any]) -> None:
    ic._verify_backup_integrity(backup, metadata)
    _backup_manifest(metadata)
    if metadata.get("previous_state") is not None:
        _validate_state(metadata["previous_state"], backup / "metadata.json")
    snapshot = metadata.get("snapshot", {})
    for block in snapshot.get("blocks", {}).values():
        if "mode" in block and (type(block["mode"]) is not int or not 0 <= block["mode"] <= 0o7777):
            raise InstallError("Invalid file mode in block backup")
    for relative, digest in snapshot.get("directories", {}).items():
        stored = ic._validated_backup_source(backup, f"directories/{relative}")
        if ic._tree_hash(stored) != digest:
            raise InstallError(f"Backup directory is corrupt; current install was not modified: {relative}")
    for relative, digest in snapshot.get("files", {}).items():
        stored = backup / "files" / ic._validate_relative_path(relative, "backup file")
        ic._assert_no_reparse_points(stored, "backup file")
        if not stored.is_file() or ic._sha256(stored.read_bytes()) != digest:
            raise InstallError(f"Backup file is corrupt; current install was not modified: {relative}")


def _installed_matches_state(home: Path, state: dict[str, Any], manifest: dict[str, Any]) -> None:
    ignores = _source_ignores(manifest)
    for relative, digest in state.get("directories", {}).items():
        target = ic._safe_target(home, relative)
        current = ic._tree_hash(target, ignored_names=ignores) if target.exists() else None
        if current != digest:
            raise InstallError(f"Locally modified managed content will not be overwritten: {relative}")
        ic.validate_preserved_entries(target, ignores)
    for item in manifest.get("managed_blocks", []):
        key = _block_key(item)
        expected = state.get("blocks", {}).get(key)
        current = _current_block_hash(home, item)
        if expected is not None and current != expected:
            raise InstallError(f"Locally modified managed content will not be overwritten: {item['target']}")


def _restore_created_target(home: Path, backup: Path, relative: str, manifest: dict[str, Any]) -> None:
    target = ic._safe_target(home, relative)
    ignores = _source_ignores(manifest)
    if not target.exists():
        _putback_unmanaged(home, backup, relative, ignores)
        return
    if target.is_dir():
        stash = ic.unmanaged_stash_dir(backup, relative)
        stored = ic.stash_unmanaged_entries(target, ignores, stash, refresh_managed_target=True)
        if stored is not None:
            _set_unmanaged_stash(home, relative, stored)
        if target.exists():
            ic.retire_directory(target)
        _putback_unmanaged(home, backup, relative, ignores)
        return
    if not target.is_file():
        return
    items = [item for item in manifest.get("managed_blocks", []) if item.get("target") == relative]
    if not items:
        target.unlink()
        return
    text = ic._read_text_or_empty(target)
    for item in items:
        text = ic._remove_or_restore_block(text, item, None)
    if text.strip():
        target.parent.mkdir(parents=True, exist_ok=True)
        ic._atomic_write(target, text.encode("utf-8"), preserve_mode=True)
    elif target.exists():
        target.unlink()


def _previous_block_text(
    backup: Path,
    snapshot: dict[str, Any],
    item: dict[str, Any],
    info: dict[str, Any],
) -> str | None:
    previous = info.get("previous")
    if isinstance(previous, str):
        return previous
    target = item.get("target")
    begin = item.get("begin")
    end = item.get("end")
    files = snapshot.get("files") or {}
    if not isinstance(target, str) or not begin or not end or target not in files:
        return None
    stored = backup / "files" / target
    if not stored.is_file():
        return None
    old_text = stored.read_text(encoding="utf-8")
    located = ic._locate_block(old_text, begin, end)
    return located.text if located else None


def _rollback_actions(state: dict[str, Any], metadata: dict[str, Any], backup: Path) -> list[dict[str, Any]]:
    snapshot = metadata.get("snapshot") or {}
    manifest = metadata.get("manifest") or {}
    directories = snapshot.get("directories") or {}
    blocks = snapshot.get("blocks") or {}
    actions: list[dict[str, Any]] = []
    directory_targets = set(state.get("directories", {})) | set(directories)
    block_files = {item["target"] for item in manifest.get("managed_blocks", [])}
    directory_targets.update(set(snapshot.get("created", [])) - block_files)
    for relative in sorted(directory_targets):
        desired = (
            ic._tree_hash(backup / "directories" / relative, ignored_names=_source_ignores(manifest))
            if relative in directories else None
        )
        actions.append(
            {
                "kind": "directory",
                "target": relative,
                "current": state.get("directories", {}).get(relative),
                "desired": desired,
            }
        )
    block_keys = set(state.get("blocks", {})) | set(blocks)
    for item in manifest.get("managed_blocks", []):
        if item["target"] in snapshot.get("files", {}) or item["target"] in snapshot.get("created", []):
            block_keys.add(_block_key(item))
    for key in sorted(block_keys):
        digest = state.get("blocks", {}).get(key)
        target, begin = key.split("::", 1)
        info = blocks.get(key) if isinstance(blocks.get(key), dict) else {}
        end = _block_end({"target": target, "begin": begin, "end": info.get("end")}, manifest)
        previous = _previous_block_text(
            backup,
            snapshot,
            {"target": target, "begin": begin, "end": end},
            info,
        )
        if isinstance(previous, str):
            desired = ic._sha256(previous.replace("\r\n", "\n").encode("utf-8"))
        else:
            desired = None
        action = {
            "kind": "block",
            "target": target,
            "begin": begin,
            "current": digest,
            "desired": desired,
        }
        if end:
            action["end"] = end
        actions.append(action)
    return actions


def _restore_backup(home: Path, backup: Path) -> None:
    metadata = ic._read_json(backup / "metadata.json")
    snapshot = metadata.get("snapshot", {})
    _verify_snapshot(backup, metadata)
    manifest = _backup_manifest(metadata)
    ignores = _source_ignores(manifest)
    for relative in snapshot.get("created", []):
        _restore_created_target(home, backup, relative, manifest)
    for relative, digest in snapshot.get("directories", {}).items():
        stored = backup / "directories" / relative
        target = ic._safe_target(home, relative)
        ic._copy_directory_atomic(stored, target, ignored_names=ignores if target.exists() else None,
                                  preserve_names=ignores)
        _putback_unmanaged(home, backup, relative, ignores)
        if ic._tree_hash(target, ignored_names=ignores) != ic._tree_hash(stored, ignored_names=ignores):
            raise InstallError(f"Restored directory verification failed: {relative}")
    for relative, digest in snapshot.get("files", {}).items():
        stored = backup / "files" / relative
        if not stored.is_file() or ic._sha256(stored.read_bytes()) != digest:
            raise InstallError(f"Backup file is corrupt; current install was not modified: {relative}")
        old_text = stored.read_text(encoding="utf-8")
        target = ic._safe_target(home, relative)
        text = ic._read_text_or_empty(target)
        for item in manifest.get("managed_blocks", []):
            if item.get("target") != relative:
                continue
            located = ic._locate_block(old_text, item["begin"], item["end"])
            previous = located.text if located else None
            text = ic._remove_or_restore_block(text, item, previous)
        if text.strip():
            target.parent.mkdir(parents=True, exist_ok=True)
            ic._atomic_write(target, text.encode("utf-8"), preserve_mode=True)
        elif target.exists() and relative in snapshot.get("created", []):
            target.unlink()
    for info in snapshot.get("blocks", {}).values():
        item = {"begin": info["begin"], "end": info["end"], "target": info["target"]}
        target = ic._safe_target(home, info["target"])
        if not target.exists() and info.get("previous") is None:
            continue
        text = ic._read_text_or_empty(target)
        text = ic._remove_or_restore_block(text, item, info.get("previous"))
        if not text.strip() and info.get("created_file"):
            if target.exists():
                target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            ic._atomic_write(target, text.encode("utf-8"), preserve_mode=True, mode=info.get("mode"))


def rollback(home: Path) -> dict[str, Any]:
    home = _validate_home(home)
    with ic.installation_lock(home):
        _ensure_idle(home)
        state = _owned_state(home)
        if state is None or not state.get("last_backup"):
            raise InstallError("No OMP harness backup is available")
        backup = ic._validated_backup_root(home, Path(state["last_backup"]), platform=PLATFORM)
        ic._assert_no_reparse_points(backup / "metadata.json", "backup metadata")
        metadata = ic._read_json(backup / "metadata.json")
        manifest = _backup_manifest(metadata)
        _installed_matches_state(home, state, manifest)
        _verify_snapshot(backup, metadata)
        previous = metadata.get("previous_state")
        actions = _rollback_actions(state, metadata, backup)
        for action in actions:
            if _action_digest(home, action, manifest) != action["current"]:
                raise InstallError(
                    f"Locally modified managed content will not be overwritten: {action['target']}"
                )
        _reject_parked_directories(home, actions)
        _write_transaction(home, backup, actions, restoring=True)
        try:
            _restore_backup(home, backup)
            _apply_previous_state(home, previous)
            _write_transaction(home, backup, actions, committed=True)
            _finish_transaction(home)
        except BaseException as exc:
            raise InstallError("Rollback failed; run recover --omp-home") from exc
        return {"restored_from": str(backup), "previous_version": (previous or {}).get("harness_version")}


def recover(home: Path) -> dict[str, Any]:
    home = _validate_home(home)
    with ic.installation_lock(home):
        path = _transaction_path(home)
        if not path.exists():
            raise InstallError("No unfinished installation transaction")
        record = ic._read_json(path)
        required = {"schema_version", "backup", "backup_digest", "actions"}
        if not required <= set(record) or record.get("schema_version") != 1:
            raise InstallError("Invalid transaction record")
        transaction_owner = ic._transaction_owner(home, record)
        if transaction_owner is not None and transaction_owner != PLATFORM:
            raise ic._foreign_home_error(PLATFORM, transaction_owner)
        restoring = record.get("restoring") is True or record.get("phase") == "restore"
        committed_cleanup = not restoring and (
            record.get("committed") is True or record.get("phase") == "cleanup"
        )
        backup = ic._lexical_absolute(Path(record["backup"]))
        if not committed_cleanup:
            backup = ic._validated_backup_root(home, backup, platform=PLATFORM)
        metadata_path = backup / "metadata.json"
        # Never move a parked directory before confirming the restore source.
        if not committed_cleanup and not metadata_path.is_file():
            raise InstallError("Transaction backup metadata is unavailable")
        if metadata_path.is_file() and ic._sha256(metadata_path.read_bytes()) != record["backup_digest"]:
            raise InstallError("Transaction backup changed")
        metadata = ic._read_json(metadata_path) if metadata_path.is_file() else {}
        state_path = _state_path(home)
        state = ic._read_json(state_path) if state_path.exists() else None
        # The current state's own backup may be damaged; that must not block
        # recovery of this transaction, so unreadable backups identify nothing.
        state_owner = ic._recorded_platform(home, state) or _managed_block_platform(home)
        if state is not None and state_owner is None and not committed_cleanup:
            if metadata.get("previous_state") != state:
                raise InstallError(
                    "Installation state does not identify its platform and does not match "
                    "the transaction's previous state; refusing to recover this agent home"
                )
        manifest_owner = _platform_from_manifest(metadata.get("manifest"))
        if manifest_owner is not None and state_owner is not None and manifest_owner != state_owner:
            # A historical cross-platform install may still be in apply, or may
            # have restored the previous state before committing the transaction.
            # Trust the mismatch only when that state matches exactly.
            previous_state_matches = metadata.get("previous_state") == state
            if not previous_state_matches:
                raise InstallError(
                    "Transaction and installation state identify different platforms; "
                    "refusing to recover this agent home"
                )
        owner = manifest_owner or state_owner
        if owner is None:
            raise InstallError(
                "Unfinished transaction does not identify its platform; refusing to recover. "
                "Restore the recorded backup or use a separate agent home."
            )
        if owner != PLATFORM:
            raise ic._foreign_home_error(PLATFORM, owner)
        if state is not None:
            _validate_state(state, state_path)
        if committed_cleanup:
            _finish_transaction(home)
            return {"recovered_from": record["backup"], "previous_version": None, "committed": True}
        actions = record["actions"]
        if not isinstance(actions, list):
            raise InstallError("Invalid transaction actions")
        _verify_snapshot(backup, metadata)
        manifest = _backup_manifest(metadata)
        created = metadata.get("snapshot", {}).get("created", ())
        for parked, live in _assert_recoverable(home, actions, manifest, created=created):
            ic.settle_parked_directory(backup, parked, live, preserve_names=_source_ignores(manifest))
        _restore_backup(home, backup)
        _apply_previous_state(home, metadata.get("previous_state"))
        _finish_transaction(home)
        return {
            "recovered_from": str(backup),
            "previous_version": (metadata.get("previous_state") or {}).get("harness_version"),
        }


def _print_plan(plan: dict[str, Any]) -> None:
    ic._print_plan(plan, platform=PLATFORM)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "apply", "rollback", "recover"))
    parser.add_argument("--omp-home", type=Path, required=True, help="Native agent directory, usually ~/.omp/agent")
    parser.add_argument("--expected-plan")
    parser.add_argument("--adopt-existing", action="store_true")
    parser.add_argument("--show-diff", action="store_true")
    parser.add_argument("--allow-removals", action="store_true")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--skip-skill", action="append", dest="skipped_skills", metavar="NAME")
    selection.add_argument("--all-skills", action="store_true")
    args = parser.parse_args(argv)
    if args.command not in {"plan", "apply"} and (args.skipped_skills is not None or args.all_skills):
        parser.error("skill selection is only supported for plan/apply")
    skipped_skills = [] if args.all_skills else args.skipped_skills
    try:
        if args.command == "plan":
            plan = build_plan(args.omp_home, skipped_skills=skipped_skills)
            _print_plan(plan)
            if args.show_diff:
                rendered = _render_diff(args.omp_home, plan)
                print("\n" + (rendered if rendered else "No managed differences."))
        elif args.command == "apply":
            if not args.expected_plan:
                parser.error("apply requires --expected-plan")
            result = apply_plan(
                args.omp_home,
                args.expected_plan,
                args.adopt_existing,
                allow_removals=args.allow_removals,
                skipped_skills=skipped_skills,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            result = recover(args.omp_home) if args.command == "recover" else rollback(args.omp_home)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command in {"plan", "apply"}:
            ic.print_project_reconciliation_notice(REPO_ROOT)
        return 0
    except (InstallError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
