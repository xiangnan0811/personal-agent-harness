from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_grok", ROOT / "scripts" / "install_grok.py")
assert SPEC and SPEC.loader
install_grok = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_grok
SPEC.loader.exec_module(install_grok)


class InstallGrokTests(unittest.TestCase):
    def test_missing_home_reports_grok_and_is_not_created(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_grok.main(["plan", "--grok-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("Grok home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        home = Path(temporary.name) / ".grok"
        home.mkdir()
        (home / "config.toml").write_text("keep = true\n", encoding="utf-8")
        return temporary, home

    def test_install_copies_skills_and_rules_without_touching_config(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_grok.build_plan(home, ROOT)
        result = install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/grok-manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected, result["harness_version"])
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "work-governance" / "scripts" / "repo_identity.py").is_file())
        self.assertFalse((home / "skills" / "work-governance" / "agents" / "openai.yaml").exists())
        self.assertTrue((home / "rules" / "personal-agent-harness.md").is_file())
        rules = (home / "rules" / "personal-agent-harness.md").read_text(encoding="utf-8")
        self.assertIn("work-governance", rules)
        self.assertNotIn("$work-governance", rules)
        self.assertEqual("keep = true\n", (home / "config.toml").read_text(encoding="utf-8"))
        verified = install_grok.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_local_rule_edits_are_conflicts_and_rollback_removes_created_files(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_grok.build_plan(home, ROOT)
        install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "rules" / "personal-agent-harness.md"
        target.write_text(target.read_text(encoding="utf-8") + "\n# local overlay\n", encoding="utf-8")
        with self.assertRaisesRegex(install_grok.InstallError, "will not be overwritten"):
            later = install_grok.build_plan(home, ROOT)
            install_grok.apply_plan(home, later["plan_id"], repo_root=ROOT)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_grok.build_plan(empty, ROOT)
        install_grok.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        install_grok.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "rules" / "personal-agent-harness.md").exists())


    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_grok.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_grok.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_grok._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
