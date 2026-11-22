from __future__ import annotations

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
RENAMED = {"handoff": "matt-handoff", "implement": "matt-implement"}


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
                providers = [self.seed_provider(home, name) for name in RENAMED]
                plan = installer.build_plan(home, ROOT)
                targets = {action["target"] for action in plan["actions"]}
                for old, renamed in RENAMED.items():
                    self.assertNotIn(f"skills/{old}", targets)
                    self.assertIn(f"skills/{renamed}", targets)
                installer.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                state = installer._load_state(home)
                manifest = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
                self.assertEqual({item["target"] for item in manifest["managed_directories"]},
                                 set(state["directories"]))
                self.assertEqual([], state["skipped_skills"])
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
