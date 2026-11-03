#!/usr/bin/env python3
"""Install the Grok adapter without taking ownership of GROK_HOME."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "harness" / "grok-manifest.json"
STATE_NAME = ".personal-agent-harness-state.json"
TRANSACTION_NAME = ".personal-agent-harness-transaction.json"
# Grok deliberately reuses the platform-neutral primitives that the Codex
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
            f"The Grok, OMP, and AGY adapters require scripts/{BASE_MODULE_NAME}."
        )
    spec = importlib.util.spec_from_file_location("install_codex", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ic = _load_codex_installer()
InstallError = ic.InstallError


def _manifest() -> dict[str, Any]:
    value = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if value.get("platform") != "grok" or value.get("schema_version") != 1:
        raise InstallError("Unsupported Grok harness manifest")
    ic._parse_semver(value.get("harness_version"), "manifest harness_version")
    if not isinstance(value.get("managed_directories"), list) or not value["managed_directories"]:
        raise InstallError("Invalid Grok managed_directories")
    if not isinstance(value.get("managed_files"), list) or not value["managed_files"]:
        raise InstallError("Invalid Grok managed_files")
    ignored = value.get("ignored_source_names") or []
    if not isinstance(ignored, list) or any(
        not isinstance(name, str) or not name or "/" in name or "\\" in name or name in {".", ".."}
        for name in ignored
    ):
        raise InstallError("Invalid Grok ignored_source_names")
    exclusions = value.get("excluded_targets") or []
    if not isinstance(exclusions, list):
        raise InstallError("Invalid Grok excluded_targets")
    ic.validate_install_layout(
        directory_targets=[item["target"] for item in value["managed_directories"]],
        file_targets=[item["target"] for item in value["managed_files"]],
        exclusions=exclusions,
        reserved={STATE_NAME, TRANSACTION_NAME, ic.BACKUP_DIR_NAME, ic.LOCK_NAME},
    )
    return value


def _source_ignores(manifest: dict[str, Any] | None = None) -> set[str]:
    return set((manifest or _manifest()).get("ignored_source_names") or [])


def _validate_home(home: Path) -> Path:
    return ic._validated_codex_home(home, label="Grok home")


def _state_path(home: Path) -> Path:
    return ic._safe_target(home, STATE_NAME)


def _load_state(home: Path) -> dict[str, Any] | None:
    path = _state_path(home)
    if not path.exists():
        return None
    value = ic._read_json(path)
    return _validate_state(value, path)


def _validate_state(value: dict[str, Any], path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InstallError(f"Invalid Grok installation state: {path}")
    version = value.get("schema_version")
    if type(version) is not int or version not in {1, 2}:
        raise InstallError(f"Unsupported Grok installation state: {path}")
    fields = {"schema_version", "harness_version", "installed_at", "source_repo",
              "directories", "files", "last_backup"}
    if version == 2:
        fields.add("skipped_skills")
        ic.validate_skipped_skills(value.get("skipped_skills"))
    if set(value) != fields:
        raise InstallError(f"Invalid Grok installation state fields: {path}")
    ic._parse_semver(value["harness_version"], "installation state harness_version")
    ic._validate_hash_map(value["directories"], "directories", relative_keys=True)
    ic._validate_hash_map(value["files"], "files", relative_keys=True)
    return value


def _transaction_path(home: Path) -> Path:
    return ic._safe_target(home, TRANSACTION_NAME)


def _ensure_idle(home: Path) -> None:
    if _transaction_path(home).exists():
        raise InstallError("Unfinished installation transaction; run recover --grok-home with this home first")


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
    return parked if parked.exists() else None


def _action_digest(home: Path, action: dict[str, Any], ignored_names: set[str] | None = None) -> str | None:
    target = ic._safe_target(home, action["target"])
    if action["kind"] == "directory":
        return ic._tree_hash(target, ignored_names=ignored_names) if target.exists() else None
    return _file_hash(target)


def _assert_recoverable(
    home: Path, actions: list[dict[str, Any]], manifest: dict[str, Any] | None = None,
) -> list[Path]:
    parked_paths: list[Path] = []
    record_path = _transaction_path(home)
    record = ic._read_json(record_path) if record_path.exists() else {}
    backup = ic._lexical_absolute(Path(record["backup"])) if record.get("backup") else None
    stashes = record.get("unmanaged_stashes") or {}
    for action in actions:
        ignored = _source_ignores(manifest)
        current = _action_digest(home, action, ignored)
        allowed = {action.get("current"), action.get("desired")}
        parked = _parked_dir(home, action)
        if parked is not None:
            parked_paths.append(parked)
            allowed.add(ic._tree_hash(parked, ignored_names=ignored))
            allowed.add(None)
        if current in allowed:
            continue
        stash = ic.recorded_unmanaged_stash(backup, stashes, action.get("target") or "")
        if (
            action.get("kind") == "directory"
            and stash is not None
            and ic.unmanaged_transaction_residue(ic._safe_target(home, action["target"]), stash, ignored)
        ):
            continue
        raise InstallError(
            f"Managed content changed since interruption; recovery refused: {action['target']}"
        )
    return parked_paths


def _relocate_parked(backup: Path, parked_paths: list[Path]) -> None:
    for parked in parked_paths:
        retained = backup / "interrupted"
        retained.mkdir(parents=True, exist_ok=True)
        destination = retained / parked.name
        if destination.exists():
            shutil.rmtree(destination)
        ic._replace_directory(parked, destination)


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


def _file_hash(path: Path) -> str | None:
    if not path.exists():
        return None
    if ic._is_reparse_point(path) or not path.is_file():
        raise InstallError(f"Managed file target is not a normal file: {path}")
    return ic._sha256(path.read_bytes())


def build_plan(
    home: Path, repo_root: Path = REPO_ROOT, *,
    _in_transaction: bool = False, skipped_skills: list[str] | None = None,
) -> dict[str, Any]:
    home = _validate_home(home)
    if not _in_transaction:
        _ensure_idle(home)
    manifest = _manifest()
    state = _load_state(home)
    skipped_skills = ic.resolve_skipped_skills(manifest, state, skipped_skills, platform="grok")
    manifest = ic.select_skill_manifest(manifest, skipped_skills)
    if state is not None and ic._compare_semver(state["harness_version"], manifest["harness_version"]) > 0:
        raise InstallError(
            f"Installed harness {state['harness_version']} is newer than candidate "
            f"{manifest['harness_version']}; use a newer source or the recorded rollback"
        )
    previous_directories = (state or {}).get("directories", {})
    previous_files = (state or {}).get("files", {})
    actions: list[dict[str, Any]] = []
    for item in manifest["managed_directories"]:
        source = ic._safe_source(repo_root, item["source"])
        if not source.is_dir():
            raise InstallError(f"Missing managed source directory: {source}")
        target = ic._safe_target(home, item["target"])
        ignores = _source_ignores(manifest)
        desired = ic._tree_hash(source, ignored_names=ignores)
        current = ic._tree_hash(target, ignored_names=ignores) if target.exists() else None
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
    for item in manifest["managed_files"]:
        source = ic._safe_source(repo_root, item["source"])
        if not source.is_file():
            raise InstallError(f"Missing managed source file: {source}")
        target = ic._safe_target(home, item["target"])
        desired = ic._sha256(source.read_bytes())
        current = _file_hash(target)
        expected = previous_files.get(item["target"])
        actions.append(
            {
                "kind": "file",
                "source": item["source"],
                "target": item["target"],
                "current": current,
                "desired": desired,
                "expected": expected,
                "status": ic._classify(current, desired, expected, target.exists()),
            }
        )
    _append_retired_actions(home, manifest, state, actions)
    payload = json.dumps(
        {
            "harness_version": manifest["harness_version"],
            "skipped_skills": skipped_skills,
            "home": str(home.resolve()),
            "actions": actions,
            "manifest_digest": ic._sha256(MANIFEST_PATH.read_bytes()),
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
        "grok_home": str(home),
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
    managed_files = {item["target"] for item in manifest["managed_files"]}
    for target, digest in state.get("directories", {}).items():
        if target in managed_dirs:
            continue
        path = ic._safe_target(home, target)
        current = ic._tree_hash(path, ignored_names=ignores) if path.exists() else None
        actions.append(
            {
                "kind": "directory",
                "source": target,
                "target": target,
                "current": current,
                "desired": None,
                "expected": digest,
                "status": "remove" if current == digest else "conflict",
            }
        )
    for target, digest in state.get("files", {}).items():
        if target in managed_files:
            continue
        path = ic._safe_target(home, target)
        current = _file_hash(path)
        actions.append(
            {
                "kind": "file",
                "source": target,
                "target": target,
                "current": current,
                "desired": None,
                "expected": digest,
                "status": "remove" if current == digest else "conflict",
            }
        )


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
        manifest = ic.select_skill_manifest(_manifest(), skipped_skills)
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
        backup = _unique_backup_dir(home)
        snapshot: dict[str, Any] = {"directories": {}, "files": {}, "created": []}
        for action in plan["actions"]:
            target = ic._safe_target(home, action["target"])
            if not target.exists():
                snapshot["created"].append(action["target"])
                continue
            if action["kind"] == "directory":
                stored = backup / "directories" / action["target"]
                ic._copy_directory_atomic(target, stored)
                snapshot["directories"][action["target"]] = ic._tree_hash(stored)
            else:
                stored = backup / "files" / action["target"]
                stored.parent.mkdir(parents=True, exist_ok=True)
                ic._atomic_write(stored, target.read_bytes())
                snapshot["files"][action["target"]] = ic._sha256(stored.read_bytes())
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
                    if target.is_dir():
                        shutil.rmtree(target)
                    elif target.is_file():
                        target.unlink()
                    continue
                source = ic._safe_source(repo_root, action["source"])
                if action["kind"] == "directory":
                    ignores = _source_ignores(manifest)
                    ic._copy_directory_atomic(
                        source,
                        target,
                        ignored_names=ignores,
                        preserve_names=ignores,
                    )
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    ic._atomic_write(target, source.read_bytes())
            new_state = {
                "schema_version": 2,
                "skipped_skills": skipped_skills,
                "harness_version": manifest["harness_version"],
                "installed_at": datetime.now(UTC).isoformat(),
                "source_repo": str(repo_root.resolve()),
                "directories": {
                    action["target"]: action["desired"]
                    for action in plan["actions"]
                    if action["kind"] == "directory" and action["status"] != "remove"
                },
                "files": {
                    action["target"]: action["desired"]
                    for action in plan["actions"]
                    if action["kind"] == "file" and action["status"] != "remove"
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
                parked = [_parked_dir(home, action) for action in plan["actions"]]
                _relocate_parked(backup, [path for path in parked if path is not None])
                _restore_backup(home, backup)
                _apply_previous_state(home, previous_state)
                _finish_transaction(home)
            except Exception:
                raise InstallError("Installation failed; run recover --grok-home") from exc
            if isinstance(exc, InstallError):
                raise
            raise InstallError(f"Installation failed; previous managed content was restored: {exc}") from exc
        return {"plan_id": plan["plan_id"], "backup": str(backup), "harness_version": manifest["harness_version"]}


def _verify_snapshot(backup: Path, metadata: dict[str, Any]) -> None:
    ic._verify_backup_integrity(backup, metadata)
    if metadata.get("previous_state") is not None:
        _validate_state(metadata["previous_state"], backup / "metadata.json")
    snapshot = metadata.get("snapshot", {})
    for relative, digest in snapshot.get("directories", {}).items():
        stored = backup / "directories" / relative
        if ic._tree_hash(stored) != digest:
            raise InstallError(f"Backup directory is corrupt; current install was not modified: {relative}")
    for relative, digest in snapshot.get("files", {}).items():
        stored = backup / "files" / relative
        if not stored.is_file() or ic._sha256(stored.read_bytes()) != digest:
            raise InstallError(f"Backup file is corrupt; current install was not modified: {relative}")


def _installed_matches_state(
    home: Path, state: dict[str, Any], manifest: dict[str, Any] | None = None,
) -> None:
    ignores = _source_ignores(manifest)
    for relative, digest in state.get("directories", {}).items():
        target = ic._safe_target(home, relative)
        current = ic._tree_hash(target, ignored_names=ignores) if target.exists() else None
        if current != digest:
            raise InstallError(f"Locally modified managed content will not be overwritten: {relative}")
    for relative, digest in state.get("files", {}).items():
        target = ic._safe_target(home, relative)
        current = _file_hash(target)
        if current != digest:
            raise InstallError(f"Locally modified managed content will not be overwritten: {relative}")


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


def _restore_backup(home: Path, backup: Path) -> None:
    metadata = ic._read_json(backup / "metadata.json")
    snapshot = metadata.get("snapshot", {})
    ignores = _source_ignores(metadata.get("manifest") or {})
    _verify_snapshot(backup, metadata)
    for relative in snapshot.get("created", []):
        target = ic._safe_target(home, relative)
        stash = ic.unmanaged_stash_dir(backup, relative)
        if target.is_dir():
            stored = ic.capture_unmanaged_for_restore(target, stash, ignores)
            if stored is not None:
                _set_unmanaged_stash(home, relative, stored)
            if target.exists():
                shutil.rmtree(target)
        elif target.is_file():
            target.unlink()
        _putback_unmanaged(home, backup, relative, ignores)
    for relative, digest in snapshot.get("directories", {}).items():
        stored = backup / "directories" / relative
        target = ic._safe_target(home, relative)
        stash = ic.unmanaged_stash_dir(backup, relative)
        if target.is_dir():
            parked = ic.capture_unmanaged_for_restore(target, stash, ignores)
            if parked is not None:
                _set_unmanaged_stash(home, relative, parked)
        ic._copy_directory_atomic(stored, target, ignored_names=ignores, preserve_names=ignores)
        _putback_unmanaged(home, backup, relative, ignores)
        if ic._tree_hash(target, ignored_names=ignores) != ic._tree_hash(stored, ignored_names=ignores):
            raise InstallError(f"Restored directory verification failed: {relative}")
    leftover = backup / "unmanaged"
    if leftover.exists():
        for stash in sorted({path.parent for path in leftover.rglob("*") if path.name in ignores}):
            relative = stash.relative_to(leftover).as_posix()
            _putback_unmanaged(home, backup, relative, ignores)
    for relative, digest in snapshot.get("files", {}).items():
        stored = backup / "files" / relative
        target = ic._safe_target(home, relative)
        ic._atomic_write(target, stored.read_bytes())
        if _file_hash(target) != digest:
            raise InstallError(f"Restored file verification failed: {relative}")


def _rollback_actions(state: dict[str, Any], metadata: dict[str, Any]) -> list[dict[str, Any]]:
    snapshot = metadata.get("snapshot") or {}
    manifest = metadata.get("manifest") or {}
    directories = snapshot.get("directories") or {}
    files = snapshot.get("files") or {}
    directory_targets = set(state.get("directories", {})) | set(directories)
    file_targets = set(state.get("files", {})) | set(files)
    declared_directories = {item["target"] for item in manifest.get("managed_directories", [])}
    for relative in snapshot.get("created", []):
        (directory_targets if relative in declared_directories else file_targets).add(relative)
    return [
        {
            "kind": kind,
            "target": relative,
            "current": state.get(field, {}).get(relative),
            "desired": previous.get(relative),
        }
        for kind, field, targets, previous in (
            ("directory", "directories", directory_targets, directories),
            ("file", "files", file_targets, files),
        )
        for relative in sorted(targets)
    ]


def rollback(home: Path) -> dict[str, Any]:
    with ic.installation_lock(home):
        home = _validate_home(home)
        _ensure_idle(home)
        state = _load_state(home)
        if state is None or not state.get("last_backup"):
            raise InstallError("No Grok harness backup is available")
        backup = ic._lexical_absolute(Path(state["last_backup"]))
        metadata = ic._read_json(backup / "metadata.json")
        _verify_snapshot(backup, metadata)
        _installed_matches_state(home, state, metadata.get("manifest") or {})
        previous = metadata.get("previous_state")
        actions = _rollback_actions(state, metadata)
        manifest = metadata.get("manifest") or {}
        for action in actions:
            if action["kind"] == "directory" and action["desired"] is not None:
                action["desired"] = ic._tree_hash(
                    backup / "directories" / action["target"], ignored_names=_source_ignores(manifest),
                )
            if _action_digest(home, action, _source_ignores(manifest)) != action["current"]:
                raise InstallError(
                    f"Locally modified managed content will not be overwritten: {action['target']}"
                )
        _write_transaction(home, backup, actions, restoring=True)
        try:
            _restore_backup(home, backup)
            _apply_previous_state(home, previous)
            _write_transaction(home, backup, actions, committed=True)
            _finish_transaction(home)
        except BaseException as exc:
            raise InstallError("Rollback failed; run recover --grok-home") from exc
        return {"restored_from": str(backup), "previous_version": (previous or {}).get("harness_version")}


def recover(home: Path) -> dict[str, Any]:
    with ic.installation_lock(home):
        home = _validate_home(home)
        path = _transaction_path(home)
        if not path.exists():
            raise InstallError("No unfinished installation transaction")
        record = ic._read_json(path)
        required = {"schema_version", "backup", "backup_digest", "actions"}
        if not required <= set(record) or record.get("schema_version") != 1:
            raise InstallError("Invalid transaction record")
        restoring = record.get("restoring") is True or record.get("phase") == "restore"
        if not restoring and (record.get("committed") is True or record.get("phase") == "cleanup"):
            _finish_transaction(home)
            return {"recovered_from": record["backup"], "previous_version": None, "committed": True}
        backup = ic._lexical_absolute(Path(record["backup"]))
        metadata_path = backup / "metadata.json"
        if ic._sha256(metadata_path.read_bytes()) != record["backup_digest"]:
            raise InstallError("Transaction backup changed")
        metadata = ic._read_json(metadata_path)
        actions = record["actions"]
        if not isinstance(actions, list):
            raise InstallError("Invalid transaction actions")
        parked = _assert_recoverable(home, actions, metadata.get("manifest") or {})
        _relocate_parked(backup, parked)
        _restore_backup(home, backup)
        _apply_previous_state(home, metadata.get("previous_state"))
        _finish_transaction(home)
        return {
            "recovered_from": str(backup),
            "previous_version": (metadata.get("previous_state") or {}).get("harness_version"),
        }


def _print_plan(plan: dict[str, Any]) -> None:
    print(f"Plan ID: {plan['plan_id']}")
    print(f"Harness version: {plan['harness_version']}")
    print(f"Grok home: {plan['grok_home']}")
    print(f"Skipped skills: {', '.join(plan['skipped_skills']) or '(none)'}")
    for action in plan["actions"]:
        print(f"- {action['status']:9} {action['kind']:9} {action['target']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "apply", "rollback", "recover"))
    parser.add_argument("--grok-home", type=Path, required=True)
    parser.add_argument("--expected-plan")
    parser.add_argument("--adopt-existing", action="store_true")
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
            plan = build_plan(args.grok_home, skipped_skills=skipped_skills)
            _print_plan(plan)
        elif args.command == "apply":
            if not args.expected_plan:
                parser.error("apply requires --expected-plan")
            result = apply_plan(
                args.grok_home,
                args.expected_plan,
                args.adopt_existing,
                allow_removals=args.allow_removals,
                skipped_skills=skipped_skills,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            result = recover(args.grok_home) if args.command == "recover" else rollback(args.grok_home)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command in {"plan", "apply"}:
            ic.print_project_reconciliation_notice(REPO_ROOT)
        return 0
    except (InstallError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
