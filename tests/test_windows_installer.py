from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_installer import install_codex as installer
from windows_test_support import TemporaryDirectory


def extended_path(path: Path) -> Path:
    if os.name == "nt":
        text = str(path.absolute())
        if text.startswith("\\\\?\\"):
            return Path(text)
        if text.startswith("\\\\"):
            return Path("\\\\?\\UNC\\" + text[2:])
        return Path("\\\\?\\" + text)
    return path


def ordinary_path(path: Path) -> Path:
    text = str(path)
    if os.name == "nt" and text.upper().startswith("\\\\?\\UNC\\"):
        return Path("\\\\" + text[8:])
    if os.name == "nt" and text.startswith("\\\\?\\"):
        return Path(text[4:])
    return path


def windows_access_denied() -> PermissionError:
    error = PermissionError(13, "directory is temporarily in use")
    error.winerror = 5
    return error


class DirectoryReplacementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.source.mkdir()
        self.target.mkdir()
        (self.source / "SKILL.md").write_text("new", encoding="utf-8")
        (self.target / "SKILL.md").write_text("old", encoding="utf-8")

    def test_transient_windows_access_denial_installs_after_retry(self) -> None:
        replace = os.replace
        attempts = 0

        def temporarily_busy(source, target):
            nonlocal attempts
            if Path(target) == self.target and Path(source).name.startswith(".target."):
                attempts += 1
                if attempts == 1:
                    raise windows_access_denied()
            replace(source, target)

        with patch.object(installer.os, "replace", side_effect=temporarily_busy):
            installer._copy_directory_atomic(self.source, self.target)

        self.assertGreaterEqual(attempts, 2)
        self.assertEqual("new", (self.target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / ".target.harness-previous").exists())

    def test_persistent_windows_access_denial_restores_previous_directory(self) -> None:
        replace = os.replace
        attempts = 0

        def permanently_busy(source, target):
            nonlocal attempts
            if (Path(target) == self.target
                    and Path(source).name.startswith(".target.")
                    and not Path(source).name.endswith(".harness-previous")):
                attempts += 1
                raise windows_access_denied()
            replace(source, target)

        with patch.object(installer.os, "replace", side_effect=permanently_busy):
            with self.assertRaises(PermissionError):
                installer._copy_directory_atomic(self.source, self.target)

        self.assertGreaterEqual(attempts, 2)
        self.assertLess(attempts, 10)
        self.assertEqual("old", (self.target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / ".target.harness-previous").exists())

    def test_unrelated_permission_error_is_not_retried(self) -> None:
        replace = os.replace
        attempts = 0

        def denied(source, target):
            nonlocal attempts
            if (Path(target) == self.target
                    and not Path(source).name.endswith(".harness-previous")):
                attempts += 1
                raise PermissionError(13, "different error")
            replace(source, target)

        with patch.object(installer.os, "replace", side_effect=denied):
            with self.assertRaisesRegex(PermissionError, "different error"):
                installer._copy_directory_atomic(self.source, self.target)

        self.assertEqual(1, attempts)
        self.assertEqual("old", (self.target / "SKILL.md").read_text(encoding="utf-8"))


class LongPathInstallationTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows UNC path syntax")
    def test_unc_path_extension_is_idempotent(self) -> None:
        plain = Path("\\\\server\\share\\directory")
        extended = Path("\\\\?\\UNC\\server\\share\\directory")
        self.assertEqual(extended, installer._lexical_absolute(plain))
        self.assertEqual(extended, installer._lexical_absolute(extended))

    def test_fixture_cleanup_removes_deep_paths(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            deep = extended_path(root / ("a" * 80) / ("b" * 80) / ("c" * 80))
            deep.mkdir(parents=True)
            (deep / "file.txt").write_text("fixture", encoding="utf-8")
        self.assertFalse(extended_path(root).exists())

    def test_deep_backup_round_trip_from_an_ordinary_home_path(self) -> None:
        temporary_root = extended_path(Path(tempfile.gettempdir()))
        with tempfile.TemporaryDirectory(dir=temporary_root) as temporary:
            root = Path(temporary)
            home = root / ("parent-" + "p" * 80) / "home"
            home.mkdir(parents=True)
            relative = Path("n" * 35) / ("m" * 35) / ("p" * 35) / "deep.txt"
            repos = []
            for version in ("1.0.0", "2.0.0"):
                repo = root / ("repo-" + "r" * 60) / version
                (repo / "harness").mkdir(parents=True)
                skill = repo / "src" / "skill"
                (skill / relative).parent.mkdir(parents=True)
                (skill / "SKILL.md").write_text(version, encoding="utf-8")
                (skill / relative).write_text(version, encoding="utf-8")
                manifest = {
                    "schema_version": 1,
                    "harness_version": version,
                    "platform": "codex",
                    "managed_directories": [{"source": "src/skill", "target": "skills/skill"}],
                    "managed_blocks": [],
                    "excluded_targets": [],
                }
                (repo / "harness" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
                repos.append(ordinary_path(repo))

            selected_home = ordinary_path(home)
            for repo in repos:
                plan = installer.build_plan(selected_home, repo)
                result = installer.apply_plan(selected_home, plan["plan_id"], repo_root=repo)
            backup_file = Path(result["backup"]) / "directories" / "skills" / "skill" / relative
            self.assertGreater(len(str(ordinary_path(backup_file))), 260)
            self.assertEqual("1.0.0", extended_path(backup_file).read_text(encoding="utf-8"))
            self.assertEqual("2.0.0", (home / "skills" / "skill" / relative).read_text(encoding="utf-8"))

            state_path = home / installer.STATE_NAME
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["last_backup"] = str(ordinary_path(Path(state["last_backup"])))
            state_path.write_text(json.dumps(state), encoding="utf-8")
            installer.rollback(selected_home, repos[-1])
            self.assertEqual("1.0.0", (home / "skills" / "skill" / relative).read_text(encoding="utf-8"))

    @unittest.skipUnless(os.name == "nt", "Windows legacy backup path")
    def test_grok_and_omp_restore_long_backups_recorded_without_prefix(self) -> None:
        from test_install_agy import install_agy
        from test_install_grok import install_grok
        from test_install_omp import install_omp

        source = Path(__file__).resolve().parents[1]
        relative = Path(
            "directories/skills/work-governance/references/matt-skills/"
            "skills/engineering/diagnosing-bugs/scripts/hitl-loop.template.sh"
        )
        for name, module in (("grok", install_grok), ("omp", install_omp), ("agy", install_agy)):
            with self.subTest(platform=name), TemporaryDirectory() as temporary:
                home = Path(temporary) / ("parent-" + "p" * 48) / name
                home.mkdir(parents=True)
                plan = module.build_plan(home, source)
                module.apply_plan(home, plan["plan_id"], repo_root=source)
                state_path = home / module.STATE_NAME
                previous = json.loads(state_path.read_text(encoding="utf-8"))
                previous["schema_version"] = 1
                previous.pop("skipped_skills")
                state_path.write_text(json.dumps(previous), encoding="utf-8")

                plan = module.build_plan(home, source)
                result = module.apply_plan(home, plan["plan_id"], repo_root=source)
                backup = Path(result["backup"])
                self.assertGreater(len(str(ordinary_path(backup / relative))), 260)
                self.assertTrue((backup / relative).is_file())
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["last_backup"] = str(ordinary_path(Path(state["last_backup"])))
                state_path.write_text(json.dumps(state), encoding="utf-8")

                module.rollback(home)
                self.assertEqual(previous, module._load_state(home))

    @unittest.skipUnless(os.name == "nt", "Windows legacy transaction paths")
    def test_grok_and_omp_recover_unprefixed_long_transaction_and_stash_paths(self) -> None:
        from test_install_agy import install_agy
        from test_install_grok import install_grok
        from test_install_omp import install_omp

        source = Path(__file__).resolve().parents[1]
        for name, module in (("grok", install_grok), ("omp", install_omp), ("agy", install_agy)):
            with self.subTest(platform=name), TemporaryDirectory() as temporary:
                home = Path(temporary) / ("p" * 100) / ("q" * 100) / ("r" * 80) / name
                extended_path(home).mkdir(parents=True)
                plan = module.build_plan(home, source)
                module.apply_plan(home, plan["plan_id"], repo_root=source)
                custom = extended_path(home) / "skills/work-governance/agents/custom.yaml"
                custom.parent.mkdir(parents=True)
                custom.write_text("keep-local\n", encoding="utf-8")
                copytree = module.ic.shutil.copytree

                def partial_putback(src, dst, *args, **kwargs):
                    dest = Path(dst)
                    if dest.name == "agents" and "unmanaged" not in dest.parts:
                        dest.mkdir(parents=True, exist_ok=True)
                        (dest / "custom.yaml").write_bytes(b"keep")
                        raise OSError("disk write failed")
                    return copytree(src, dst, *args, **kwargs)

                with patch.object(module.ic.shutil, "copytree", side_effect=partial_putback):
                    with self.assertRaisesRegex(module.InstallError, "recover"):
                        module.rollback(home)
                self.assertEqual(b"keep", custom.read_bytes())

                transaction_path = extended_path(home) / module.TRANSACTION_NAME
                transaction = json.loads(transaction_path.read_text(encoding="utf-8"))
                transaction["backup"] = str(ordinary_path(Path(transaction["backup"])))
                self.assertGreater(len(transaction["backup"]), 260)
                self.assertTrue(transaction["unmanaged_stashes"])
                transaction["unmanaged_stashes"] = {
                    key: str(ordinary_path(Path(value)))
                    for key, value in transaction["unmanaged_stashes"].items()
                }
                self.assertTrue(all(len(value) > 260 for value in transaction["unmanaged_stashes"].values()))
                transaction_path.write_text(json.dumps(transaction), encoding="utf-8")

                with self.assertRaisesRegex(module.InstallError, "Unmanaged content"):
                    module._finish_transaction(home)
                self.assertTrue(transaction_path.exists())
                module.recover(home)
                self.assertEqual("keep-local\n", custom.read_text(encoding="utf-8"))
                self.assertFalse(transaction_path.exists())


if __name__ == "__main__":
    unittest.main()
