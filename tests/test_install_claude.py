from __future__ import annotations

import json
import os
import stat
import unittest
from pathlib import Path
from unittest.mock import patch

from test_installer import install_codex as installer
from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


class ClaudeInstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.state_path = self.home / installer.STATE_NAME
        self.rules = self.home / "CLAUDE.md"
        self.settings = self.home / "settings.json"
        self.settings.write_bytes(b'{"custom":true}\n')
        self.foreign = self.home / "skills/browser/SKILL.md"
        self.foreign.parent.mkdir(parents=True)
        self.foreign.write_bytes(b"unmanaged skill\n")

    def manual_installation(self):
        block = installer.CLAUDE_MANUAL_BLOCK
        body = (ROOT / "tests/fixtures/0.9.16/claude-manual-block.md").read_text(encoding="utf-8").rstrip("\n")
        self.rules.write_bytes(f"Personal notes.\r\n\r\n{body}\r\n".encode())
        version, commit = "0.9.16", "3fbeffa1e767c67e6724bc3d8a315d860420e7ea"
        self.assertEqual(installer.CLAUDE_MANUAL_BASELINES[version, commit], installer._sha256(body.encode()))
        digests = {}
        for name in ("work-governance", "project-adapter", "project-memory",
                     "independent-review", "pre-commit-review", "wayfinder"):
            directory = self.home / "skills" / name
            directory.mkdir()
            (directory / "SKILL.md").write_bytes(f"Previous {name}\n".encode())
            digests[name] = installer._tree_hash(directory)
        state = {
            "adapter": "manual Claude skills",
            "source_tag": version,
            "harness_version": version,
            "source_commit": commit,
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": "fixture",
            "skills_root": "skills",
            "skill_digest_algorithm": "install_codex._tree_hash",
            "skill_digests": digests,
            "entrypoint_block": block,
            "skipped_skills": ["code-review", "trellis-requirement-routing"],
            "backup": "backups/manual",
        }
        self.state_path.write_bytes((" \n" + json.dumps(state) + "\r\n").encode())
        return state

    def plan(self):
        return installer.build_plan(self.home, ROOT, platform="claude")

    def apply(self, plan, **kwargs):
        return installer.apply_plan(self.home, plan["plan_id"], repo_root=ROOT, platform="claude", **kwargs)

    def assert_user_files(self):
        self.assertEqual(b'{"custom":true}\n', self.settings.read_bytes())
        self.assertEqual(b"unmanaged skill\n", self.foreign.read_bytes())

    def test_manual_upgrade_idempotence_and_rollback(self):
        old = self.manual_installation()
        old_state_bytes = self.state_path.read_bytes()
        old_rules = self.rules.read_bytes()
        if os.name != "nt":
            self.rules.chmod(0o640)
        plan = self.plan()
        self.assertEqual(["trellis-requirement-routing"], plan["skipped_skills"])
        self.assertEqual({"skills/independent-review", "skills/wayfinder"},
                         {a["target"] for a in plan["actions"] if a["status"] == "remove"})
        with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
            self.apply(plan)
        self.apply(plan, allow_removals=True)
        if os.name != "nt":
            self.assertEqual(0o640, stat.S_IMODE(self.rules.stat().st_mode))
        self.assertTrue(self.apply(self.plan())["unchanged"])
        self.assertEqual("claude", json.loads(self.state_path.read_text())["platform"])
        self.assertFalse((self.home / "skills/trellis-requirement-routing").exists())
        self.assertFalse((self.home / "skills/wayfinder").exists())
        self.assertTrue((self.home / "skills/pah-review/SKILL.md").is_file())
        self.assertFalse((self.home / "skills/pah-review/agents/openai.yaml").exists())
        with self.assertRaises(installer.InstallError):
            installer.build_plan(self.home, ROOT)
        self.assert_user_files()

        with self.rules.open("ab") as output:
            output.write(b"\nLater personal notes.\n")
        installer.rollback(self.home, ROOT, platform="claude")
        self.assertEqual(old, json.loads(self.state_path.read_text()))
        self.assertEqual(old_state_bytes, self.state_path.read_bytes())
        self.assertEqual(old_rules + b"\nLater personal notes.\n", self.rules.read_bytes())
        if os.name != "nt":
            self.assertEqual(0o640, stat.S_IMODE(self.rules.stat().st_mode))
        for name, digest in old["skill_digests"].items():
            self.assertEqual(digest, installer._tree_hash(self.home / "skills" / name))
        self.assert_user_files()

    def test_fresh_rollback_restores_absent_file_and_preserves_later_text(self):
        self.apply(self.plan())
        self.assertTrue(self.rules.is_file())
        installer.rollback(self.home, ROOT, platform="claude")
        self.assertFalse(self.rules.exists())

        self.apply(self.plan())
        with self.rules.open("ab") as output:
            output.write(b"\nUser content added after install.\n")
        installer.rollback(self.home, ROOT, platform="claude")
        self.assertIn(b"User content added after install.", self.rules.read_bytes())
        self.assertNotIn(installer.CLAUDE_MANUAL_BLOCK["begin"].encode(), self.rules.read_bytes())

    def test_fresh_preview_filters_descriptors_only_for_claude(self):
        preview = installer.render_diff(self.home, self.plan(), ROOT, platform="claude")
        self.assertIn("+++ src/codex/skills/work-governance/SKILL.md", preview)
        self.assertNotIn("/agents/openai.yaml", preview)
        codex_plan = installer.build_plan(self.home, ROOT)
        codex_preview = installer.render_diff(self.home, codex_plan, ROOT)
        self.assertIn("+++ src/codex/skills/work-governance/agents/openai.yaml", codex_preview)

    def test_upgrade_of_owned_codex_descriptor_checks_edits_and_restores_bytes(self):
        self.apply(self.plan())
        target = "skills/work-governance"
        descriptor = self.home / target / "agents/openai.yaml"
        descriptor.parent.mkdir()
        old_bytes = (ROOT / "src/codex" / target / "agents/openai.yaml").read_bytes()
        descriptor.write_bytes(old_bytes)
        state = json.loads(self.state_path.read_bytes())
        state["directories"][target] = installer._tree_hash(self.home / target)
        self.state_path.write_text(json.dumps(state), encoding="utf-8")

        descriptor.write_bytes(old_bytes + b"# personal edit\n")
        with self.assertRaisesRegex(installer.InstallError, "modified managed content"):
            self.apply(self.plan())
        descriptor.write_bytes(old_bytes)
        plan = self.plan()
        preview = installer.render_diff(self.home, plan, ROOT, platform="claude")
        self.assertIn(f"--- {target}/agents/openai.yaml\n", preview)
        self.assertIn("-" + old_bytes.decode().splitlines()[0] + "\n", preview)
        self.apply(plan)
        self.assertFalse(descriptor.exists())
        self.assertTrue(self.apply(self.plan())["unchanged"])
        installer.rollback(self.home, ROOT, platform="claude")
        self.assertEqual(old_bytes, descriptor.read_bytes())

    @unittest.skipIf(os.name == "nt", "POSIX file modes")
    def test_interrupted_fresh_rollback_recovers_rules_mode(self):
        self.apply(self.plan())
        self.rules.chmod(0o640)
        with patch.object(installer, "_finish_transaction", side_effect=OSError("interrupted rollback")):
            with self.assertRaisesRegex(OSError, "interrupted rollback"):
                installer.rollback(self.home, ROOT, platform="claude")
        self.assertFalse(self.rules.exists())
        installer.recover(self.home, ROOT, platform="claude")
        self.assertIn(installer.CLAUDE_MANUAL_BLOCK["begin"].encode(), self.rules.read_bytes())
        self.assertEqual(0o640, stat.S_IMODE(self.rules.stat().st_mode))

    def test_manual_edits_refuse_migration(self):
        self.manual_installation()
        self.rules.write_bytes(self.rules.read_bytes().replace(b"Current instructions", b"Edited instructions"))
        skill = self.home / "skills/wayfinder/SKILL.md"
        skill.write_bytes(b"personal edits")
        plan = self.plan()
        self.assertEqual({"CLAUDE.md", "skills/wayfinder"},
                         {a["target"] for a in plan["actions"] if a["status"] == "conflict"})
        before = self.state_path.read_bytes()
        with self.assertRaisesRegex(installer.InstallError, "modified managed content"):
            self.apply(plan, allow_removals=True, adopt_existing=True)
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertFalse((self.home / installer.BACKUP_DIR_NAME).exists())

    def test_unknown_manual_hash_algorithm_refuses_without_backup(self):
        old = self.manual_installation()
        old["skill_digest_algorithm"] = "unknown"
        self.state_path.write_text(json.dumps(old), encoding="utf-8")
        with self.assertRaisesRegex(installer.InstallError, "Unsupported Claude Code manual"):
            self.plan()
        self.assertFalse((self.home / installer.BACKUP_DIR_NAME).exists())

    def test_interrupted_manual_takeover_recovers_original_state(self):
        old = self.manual_installation()
        plan = self.plan()
        start = installer._start_transaction

        def interrupt(home, backup, actions):
            start(home, backup, actions)
            action = next(item for item in actions if item["target"] == "skills/work-governance")
            installer._copy_directory_atomic(ROOT / action["source"], home / action["target"],
                                             ignored_names={"agents"})
            raise KeyboardInterrupt

        with patch.object(installer, "_start_transaction", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.apply(plan, allow_removals=True)
        with self.assertRaises(installer.InstallError):
            installer.recover(self.home, ROOT)
        restored = installer.recover(self.home, ROOT, platform="claude")
        self.assertEqual(old["harness_version"], restored["previous_version"])
        self.assertEqual(old, json.loads(self.state_path.read_text()))
        self.assertEqual(old["skill_digests"]["work-governance"],
                         installer._tree_hash(self.home / "skills/work-governance"))
        self.assertFalse((self.home / installer.TRANSACTION_NAME).exists())
        self.assert_user_files()
