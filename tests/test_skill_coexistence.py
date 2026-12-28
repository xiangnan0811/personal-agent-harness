from __future__ import annotations

import copy
import errno
import importlib.util
import json
import os
import shutil
import stat
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
RENAMED = {"handoff": "pah-handoff", "implement": "pah-implement"}


def load_installer(platform: str):
    spec = importlib.util.spec_from_file_location(
        f"coexistence_install_{platform}", ROOT / "scripts" / f"install_{platform}.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


INSTALLERS = {platform: load_installer(platform) for platform in ("codex", "omp", "agy", "pi")}


class SkillCoexistenceTests(unittest.TestCase):
    def make_home(self) -> Path:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "home"
        home.mkdir()
        return home

    def install(self, installer, home: Path, **options) -> dict:
        plan = installer.build_plan(home, ROOT, **options)
        installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
        return installer._load_state(home)

    def seed_provider(self, home: Path, name: str) -> tuple[Path, bytes]:
        path = home / "skills" / name / "SKILL.md"
        path.parent.mkdir(parents=True)
        content = f"foreign {name} provider\n".encode("utf-8")
        path.write_bytes(content)
        return path, content

    @unittest.skipIf(os.name == "nt", "POSIX file modes")
    def test_follower_instruction_modes_survive_block_writes_and_recovery(self) -> None:
        for platform in ("omp", "agy", "pi"):
            with self.subTest(platform=platform):
                installer = INSTALLERS[platform]
                home = self.make_home()
                agents = home / "AGENTS.md"
                agents.write_bytes(b"Unmanaged instructions.\n")
                agents.chmod(0o644)
                self.install(installer, home)
                self.assertEqual(0o644, stat.S_IMODE(agents.stat().st_mode))
                agents.chmod(0o640)
                installer.rollback(home)
                self.assertEqual(0o640, stat.S_IMODE(agents.stat().st_mode))
                self.assertEqual(b"Unmanaged instructions.", agents.read_bytes().rstrip(b"\n"))

                agents.unlink()
                self.install(installer, home)
                self.assertEqual(0o600, stat.S_IMODE(agents.stat().st_mode))
                agents.chmod(0o644)
                original = agents.read_bytes()
                manifest = installer._manifest()
                manifest["managed_blocks"][0]["target"] = "PAH.md"
                with patch.object(installer, "_manifest", return_value=manifest):
                    plan = installer.build_plan(home, ROOT)
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, allow_removals=True)
                self.assertFalse(agents.exists())
                write = installer.ic._atomic_write

                def interrupt(target, data, **kwargs):
                    if target == agents:
                        raise OSError("interrupted block recreation")
                    write(target, data, **kwargs)

                with patch.object(installer.ic, "_atomic_write", side_effect=interrupt):
                    with self.assertRaisesRegex(installer.InstallError, "run recover"):
                        installer.rollback(home)
                installer.recover(home)
                self.assertEqual(original, agents.read_bytes())
                self.assertEqual(0o644, stat.S_IMODE(agents.stat().st_mode))
                self.assertFalse((home / "PAH.md").exists())

    def test_skipping_t3_code_keeps_ordinary_routing_available(self) -> None:
        for platform, installer in INSTALLERS.items():
            with self.subTest(platform=platform):
                home = self.make_home()
                state = self.install(installer, home, skipped_skills=["t3-code"])
                self.assertEqual(["t3-code"], state["skipped_skills"])
                self.assertFalse((home / "skills" / "t3-code").exists())
                self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
                entrypoints = {key.split("::", 1)[0] for key in state["blocks"]}
                rules = " ".join(
                    " ".join((home / entrypoint).read_text(encoding="utf-8").split())
                    for entrypoint in sorted(entrypoints)
                )
                self.assertIn("In T3 Code threads, read `t3-code` before routing if available.", rules)
                self.assertIn("If unavailable, continue normal PAH routing.", rules)

    def test_default_installs_renamed_catalog_without_owning_native_names(self) -> None:
        for platform, installer in INSTALLERS.items():
            with self.subTest(platform=platform):
                home = self.make_home()
                providers = [self.seed_provider(home, name) for name in (*RENAMED, "matt-handoff")]
                plan = installer.build_plan(home, ROOT)
                targets = {action["target"] for action in plan["actions"]}
                self.assertNotIn("skills/matt-handoff", targets)
                for old, renamed in RENAMED.items():
                    self.assertNotIn(f"skills/{old}", targets)
                    self.assertIn(f"skills/{renamed}", targets)
                installer.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                state = installer._load_state(home)
                manifest = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
                self.assertEqual({item["target"] for item in manifest["managed_directories"]},
                                 set(state["directories"]))
                self.assertEqual([], state["skipped_skills"])
                self.assertNotIn("skills/matt-handoff", state["directories"])
                for old, renamed in RENAMED.items():
                    self.assertNotIn(f"skills/{old}", state["directories"])
                    self.assertIn(f"skills/{renamed}", state["directories"])
                    self.assertEqual(
                        (ROOT / "src/codex/skills" / renamed / "SKILL.md").read_bytes(),
                        (home / "skills" / renamed / "SKILL.md").read_bytes(),
                    )
                self.assertTrue(all(
                    action["status"] == "unchanged"
                    for action in installer.build_plan(home, ROOT)["actions"]
                ))
                for path, content in providers:
                    self.assertEqual(content, path.read_bytes())
                installer.rollback(home)
                for path, content in providers:
                    self.assertEqual(content, path.read_bytes())
                for renamed in RENAMED.values():
                    self.assertFalse((home / "skills" / renamed).exists())

    def test_explicit_renamed_exclusions_preserve_foreign_targets(self) -> None:
        for platform, installer in INSTALLERS.items():
            with self.subTest(platform=platform):
                home = self.make_home()
                providers = [
                    self.seed_provider(home, name)
                    for name in (*RENAMED, *RENAMED.values())
                ]
                skipped = list(RENAMED.values())
                plan = installer.build_plan(home, ROOT, skipped_skills=skipped)
                targets = {action["target"] for action in plan["actions"]}
                for path, _ in providers:
                    self.assertNotIn(path.parent.relative_to(home).as_posix(), targets)
                installer.apply_plan(
                    home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped,
                )
                state = installer._load_state(home)
                self.assertEqual(sorted(skipped), state["skipped_skills"])
                for path, content in providers:
                    self.assertEqual(content, path.read_bytes())
                    self.assertNotIn(path.parent.relative_to(home).as_posix(), state["directories"])
                include = installer.build_plan(home, ROOT, skipped_skills=[])
                for renamed in skipped:
                    self.assertEqual("adopt", next(
                        action["status"] for action in include["actions"]
                        if action["target"] == f"skills/{renamed}"
                    ))
                with self.assertRaisesRegex(installer.InstallError, "adopt-existing"):
                    installer.apply_plan(home, include["plan_id"], repo_root=ROOT, skipped_skills=[])
                self.assertEqual(state, installer._load_state(home))
                installer.rollback(home)
                for path, content in providers:
                    self.assertEqual(content, path.read_bytes())

    def test_matt_handoff_saved_exclusion_survives_catalog_upgrade(self) -> None:
        cases = [(platform, installer, {}) for platform, installer in INSTALLERS.items()]
        cases.append(("claude", INSTALLERS["codex"], {"platform": "claude"}))
        for platform, installer, options in cases:
            with self.subTest(platform=platform):
                home = self.make_home()
                loader = "_load_manifest" if platform in ("codex", "claude") else "_manifest"
                manifest = (installer._load_manifest(ROOT, **options) if loader == "_load_manifest"
                            else installer._manifest(ROOT))
                legacy = copy.deepcopy(manifest)
                for item in legacy["managed_directories"]:
                    if item["target"] == "skills/pah-handoff":
                        item["target"] = "skills/matt-handoff"
                with patch.object(installer, loader, return_value=legacy):
                    plan = installer.build_plan(home, ROOT, skipped_skills=["matt-handoff"], **options)
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT,
                                         skipped_skills=["matt-handoff"], **options)

                foreign, content = self.seed_provider(home, "pah-handoff")
                plan = installer.build_plan(home, ROOT, **options)
                self.assertEqual(["pah-handoff"], plan["skipped_skills"])
                self.assertNotIn("skills/pah-handoff", {action["target"] for action in plan["actions"]})
                installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
                state = installer._load_state(home, **options)
                self.assertEqual(["pah-handoff"], state["skipped_skills"])
                self.assertEqual(content, foreign.read_bytes())
                with self.assertRaisesRegex(installer.InstallError, "Unknown skipped skill"):
                    installer.build_plan(home, ROOT, skipped_skills=["matt-handoff"], **options)
                include = installer.build_plan(home, ROOT, skipped_skills=[], **options)
                action = next(action for action in include["actions"]
                              if action["target"] == "skills/pah-handoff")
                self.assertEqual("adopt", action["status"])
                with self.assertRaisesRegex(installer.InstallError, "adopt-existing"):
                    installer.apply_plan(home, include["plan_id"], repo_root=ROOT,
                                         skipped_skills=[], **options)
                self.assertEqual(content, foreign.read_bytes())

    def test_matt_handoff_owned_upgrade_retires_and_rollback_restores(self) -> None:
        cases = [(platform, installer, {}) for platform, installer in INSTALLERS.items()]
        cases.append(("claude", INSTALLERS["codex"], {"platform": "claude"}))
        for platform, installer, options in cases:
            with self.subTest(platform=platform):
                home = self.make_home()
                loader = "_load_manifest" if platform in ("codex", "claude") else "_manifest"
                manifest = (installer._load_manifest(ROOT, **options) if loader == "_load_manifest"
                            else installer._manifest(ROOT))
                legacy = copy.deepcopy(manifest)
                for item in legacy["managed_directories"]:
                    if item["target"] == "skills/pah-handoff":
                        item["target"] = "skills/matt-handoff"
                with patch.object(installer, loader, return_value=legacy):
                    plan = installer.build_plan(home, ROOT, **options)
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
                previous = installer._load_state(home, **options)
                old = home / "skills/matt-handoff/SKILL.md"
                content = old.read_bytes()
                plan = installer.build_plan(home, ROOT, **options)
                self.assertEqual("remove", next(action["status"] for action in plan["actions"]
                                                if action["target"] == "skills/matt-handoff"))
                with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
                installer.apply_plan(home, plan["plan_id"], repo_root=ROOT,
                                     allow_removals=True, **options)
                self.assertFalse(old.exists())
                self.assertTrue((home / "skills/pah-handoff/SKILL.md").is_file())
                installer.rollback(home, **options)
                self.assertEqual(content, old.read_bytes())
                self.assertFalse((home / "skills/pah-handoff").exists())
                self.assertEqual(previous, installer._load_state(home, **options))

    def test_identical_foreign_content_still_requires_adoption(self) -> None:
        cases = [(platform, installer, {}) for platform, installer in INSTALLERS.items()]
        cases.append(("claude", INSTALLERS["codex"], {"platform": "claude"}))
        for platform, installer, options in cases:
            with self.subTest(platform=platform):
                home = self.make_home()
                target = home / "skills/pah-handoff"
                ignores = shutil.ignore_patterns("agents") if platform != "codex" else None
                shutil.copytree(ROOT / "src/codex/skills/pah-handoff", target, ignore=ignores)
                plan = installer.build_plan(home, ROOT, **options)
                action = next(action for action in plan["actions"] if action["target"] == "skills/pah-handoff")
                self.assertEqual(action["current"], action["desired"])
                self.assertEqual("adopt", action["status"])
                with self.assertRaisesRegex(installer.InstallError, "adopt-existing"):
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
                self.assertFalse((home / ".personal-agent-harness-state.json").exists())

    def test_follower_retirement_keeps_unmanaged_subdirectories(self) -> None:
        for platform in ("omp", "agy", "pi"):
            installer = INSTALLERS[platform]
            with self.subTest(platform=platform):
                home = self.make_home()
                previous = self.install(installer, home)
                personal = home / "skills/pah-handoff/agents/user.md"
                personal.parent.mkdir()
                personal.write_bytes(b"user content")
                selection = ["pah-handoff"]
                plan = installer.build_plan(home, ROOT, skipped_skills=selection)
                action = next(action for action in plan["actions"] if action["target"] == "skills/pah-handoff")
                self.assertEqual("conflict", action["status"])
                with self.assertRaises(installer.InstallError):
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=selection,
                                         allow_removals=True)
                self.assertEqual(b"user content", personal.read_bytes())
                self.assertTrue((personal.parent.parent / "SKILL.md").is_file())
                self.assertEqual(previous, installer._load_state(home))

    def test_retirement_cleanup_interruption_is_recoverable(self) -> None:
        for platform, installer in INSTALLERS.items():
            with self.subTest(platform=platform):
                home = self.make_home()
                previous = self.install(installer, home)
                shared = installer if platform == "codex" else installer.ic
                target = shared._lexical_absolute(home / "skills/pah-handoff")
                original_content = (target / "SKILL.md").read_bytes()
                selection = ["pah-handoff"]
                plan = installer.build_plan(home, ROOT, skipped_skills=selection)
                original_remove = shutil.rmtree

                def interrupt_cleanup(location, *args, **kwargs):
                    if Path(location).name == f".{target.name}.harness-previous":
                        (Path(location) / "SKILL.md").unlink()
                        raise OSError("interrupted retirement cleanup")
                    original_remove(location, *args, **kwargs)

                original_replace = shared._replace_directory

                def one_filesystem_only(source, destination):
                    if source == target and destination.parent != target.parent:
                        raise OSError(errno.EXDEV, "simulated skills mount")
                    original_replace(source, destination)

                with (patch.object(shutil, "rmtree", side_effect=interrupt_cleanup),
                      patch.object(shared, "_replace_directory", side_effect=one_filesystem_only),
                      patch.object(installer, "_restore_backup", side_effect=OSError("interrupted recovery"))):
                    with self.assertRaises(installer.InstallError):
                        installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=selection,
                                             allow_removals=True)
                self.assertFalse(target.exists())
                installer.recover(home)
                self.assertEqual(original_content, (target / "SKILL.md").read_bytes())
                self.assertEqual(previous, installer._load_state(home))

    def test_recovery_merges_legacy_parked_unmanaged_files_without_overwriting_user_edits(self) -> None:
        for platform in ("omp", "agy", "pi"):
            installer = INSTALLERS[platform]
            with self.subTest(platform=platform):
                home = self.make_home()
                state = self.install(installer, home)
                target = installer.ic._lexical_absolute(home / "skills/pah-handoff")
                parked = target.with_name(f".{target.name}.harness-previous")
                backup = Path(state["last_backup"])
                metadata = installer.ic._read_json(backup / "metadata.json")
                actions = installer._rollback_actions(state, metadata, backup)
                installer._write_transaction(home, backup, actions, restoring=True)
                target.rename(parked)
                shutil.copytree(parked, target)
                nested = Path("notes/agents")
                for root in (parked, target):
                    (root / nested).mkdir(parents=True)
                (parked / nested / "missing.md").write_bytes(b"recover from parked tree")
                (parked / nested / "edited.md").write_bytes(b"old content")
                (target / nested / "edited.md").write_bytes(b"user edit")

                original_replace = installer.ic._replace_directory

                def one_filesystem_only(source, destination):
                    if source == parked and backup in destination.parents:
                        raise OSError(errno.EXDEV, "simulated skills mount")
                    original_replace(source, destination)

                with patch.object(installer.ic, "_replace_directory", side_effect=one_filesystem_only):
                    installer.recover(home)
                self.assertFalse(parked.exists())
                self.assertFalse((target / "SKILL.md").exists())
                self.assertEqual(b"recover from parked tree", (target / nested / "missing.md").read_bytes())
                self.assertEqual(b"user edit", (target / nested / "edited.md").read_bytes())

    def test_rollback_recovery_keeps_edits_after_stashing_nested_files(self) -> None:
        for platform in ("omp", "agy", "pi"):
            installer = INSTALLERS[platform]
            with self.subTest(platform=platform):
                home = self.make_home()
                self.install(installer, home)
                skill = "skills/pah-handoff"
                target = installer.ic._lexical_absolute(home / skill)
                user_file = target / "notes/agents/user.md"
                user_file.parent.mkdir(parents=True)
                user_file.write_bytes(b"old content")
                original_retire = installer.ic.retire_directory
                original_putback = installer._putback_unmanaged

                def interrupt_before_retirement(path):
                    if path == target:
                        raise OSError("interrupted before retirement")
                    original_retire(path)

                def interrupt_after_retirement(root, backup, relative, ignores):
                    if relative == skill:
                        raise OSError("interrupted after retirement")
                    original_putback(root, backup, relative, ignores)

                with patch.object(installer.ic, "retire_directory", side_effect=interrupt_before_retirement):
                    with self.assertRaisesRegex(installer.InstallError, "recover"):
                        installer.rollback(home)
                user_file.write_bytes(b"user edit after the first interruption")
                with patch.object(installer, "_putback_unmanaged", side_effect=interrupt_after_retirement):
                    with self.assertRaisesRegex(OSError, "interrupted after retirement"):
                        installer.recover(home)
                self.assertFalse(target.exists())

                with patch.object(installer, "_apply_previous_state", side_effect=OSError("interrupted after putback")):
                    with self.assertRaisesRegex(OSError, "interrupted after putback"):
                        installer.recover(home)
                self.assertEqual(b"user edit after the first interruption", user_file.read_bytes())
                installer.recover(home)
                self.assertEqual(b"user edit after the first interruption", user_file.read_bytes())
                self.assertFalse((target / "SKILL.md").exists())
                self.assertFalse((home / installer.TRANSACTION_NAME).exists())

    def test_schema_one_owned_old_targets_require_retirement_and_rollback_safety(self) -> None:
        for platform, installer in INSTALLERS.items():
            with self.subTest(platform=platform):
                home = self.make_home()
                sentinel, sentinel_bytes = self.seed_provider(home, "native-only")
                loader = "_load_manifest" if platform == "codex" else "_manifest"
                manifest = (installer._load_manifest(ROOT) if platform == "codex"
                            else installer._manifest())
                legacy = copy.deepcopy(manifest)
                # Reuse current payload sources; only historical ownership/targets
                # matter to the installer migration and backup boundary under test.
                for item in legacy["managed_directories"]:
                    for old, renamed in RENAMED.items():
                        if item["target"] == f"skills/{renamed}":
                            item["target"] = f"skills/{old}"
                with patch.object(installer, loader, return_value=legacy):
                    previous = self.install(installer, home)
                old_payloads = {
                    old: (home / "skills" / old / "SKILL.md").read_bytes()
                    for old in RENAMED
                }
                previous["schema_version"] = 1
                previous.pop("skipped_skills")
                state_path = home / installer.STATE_NAME
                state_path.write_text(json.dumps(previous), encoding="utf-8")
                before = state_path.read_bytes()
                plan = installer.build_plan(home, ROOT)
                for old in RENAMED:
                    self.assertEqual("remove", next(
                        action["status"] for action in plan["actions"]
                        if action["target"] == f"skills/{old}"
                    ))
                self.assertEqual(before, state_path.read_bytes())
                with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                self.assertEqual(before, state_path.read_bytes())
                for old, content in old_payloads.items():
                    target = home / "skills" / old / "SKILL.md"
                    for missing in (False, True):
                        with self.subTest(old=old, missing=missing):
                            if missing:
                                target.unlink()
                            else:
                                target.write_bytes(content + b"\nlocal edits\n")
                            conflicted = installer.build_plan(home, ROOT)
                            self.assertEqual("conflict", next(
                                action["status"] for action in conflicted["actions"]
                                if action["target"] == f"skills/{old}"
                            ))
                            with self.assertRaises(installer.InstallError):
                                installer.apply_plan(
                                    home, conflicted["plan_id"], repo_root=ROOT,
                                    allow_removals=True,
                                )
                            self.assertEqual(before, state_path.read_bytes())
                            if missing:
                                self.assertFalse(target.exists())
                            else:
                                self.assertEqual(content + b"\nlocal edits\n", target.read_bytes())
                            target.write_bytes(content)
                result = installer.apply_plan(
                    home, plan["plan_id"], repo_root=ROOT, allow_removals=True,
                )
                metadata_name = "backup.json" if platform == "codex" else "metadata.json"
                backup = json.loads((Path(result["backup"]) / metadata_name).read_text())
                self.assertEqual(previous, backup["previous_state"])
                upgraded = installer._load_state(home)
                self.assertEqual(2, upgraded["schema_version"])
                for old, renamed in RENAMED.items():
                    self.assertFalse((home / "skills" / old).exists())
                    self.assertNotIn(f"skills/{old}", upgraded["directories"])
                    self.assertIn(f"skills/{renamed}", upgraded["directories"])
                # A new provider at either retired name must never be overwritten.
                for old in RENAMED:
                    replacement, content = self.seed_provider(home, old)
                    with self.assertRaises(installer.InstallError):
                        installer.rollback(home)
                    self.assertEqual(content, replacement.read_bytes())
                    self.assertEqual(upgraded, installer._load_state(home))
                    replacement.unlink()
                    replacement.parent.rmdir()
                installer.rollback(home)
                self.assertEqual(previous, json.loads(state_path.read_text()))
                self.assertEqual(sentinel_bytes, sentinel.read_bytes())
                for old, content in old_payloads.items():
                    self.assertEqual(content, (home / "skills" / old / "SKILL.md").read_bytes())
                for renamed in RENAMED.values():
                    self.assertFalse((home / "skills" / renamed).exists())


if __name__ == "__main__":
    unittest.main()
