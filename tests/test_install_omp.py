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
SPEC = importlib.util.spec_from_file_location("install_omp", ROOT / "scripts" / "install_omp.py")
assert SPEC and SPEC.loader
install_omp = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_omp
SPEC.loader.exec_module(install_omp)


class InstallOmpTests(unittest.TestCase):
    def test_missing_home_reports_omp_and_is_not_created(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_omp.main(["plan", "--omp-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("OMP home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        home = Path(temporary.name) / "agent"
        home.mkdir()
        (home / "config.yml").write_text("keep: true\n", encoding="utf-8")
        return temporary, home

    def test_install_copies_skills_and_inserts_agents_block(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Existing user notes\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        result = install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/omp-manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected, result["harness_version"])
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "work-governance" / "scripts" / "repo_identity.py").is_file())
        self.assertFalse((home / "skills" / "work-governance" / "agents" / "openai.yaml").exists())
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Existing user notes", agents)
        self.assertIn("<!-- personal-harness:begin -->", agents)
        self.assertIn("references/platform-adapters.md", agents)
        notes = (home / "skills/work-governance/references/platform-adapters.md").read_text(encoding="utf-8")
        self.assertIn("Native capabilities are candidates", notes)
        self.assertNotIn("$work-governance", agents)
        self.assertEqual("keep: true\n", (home / "config.yml").read_text(encoding="utf-8"))
        verified = install_omp.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_block_edits_conflict_and_rollback_restores_user_agents(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "AGENTS.md"
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                "# Personal agent harness",
                "# Personal agent harness\n# local overlay",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(install_omp.InstallError, "will not be overwritten"):
            later = install_omp.build_plan(home, ROOT)
            install_omp.apply_plan(home, later["plan_id"], repo_root=ROOT)
        with self.assertRaisesRegex(install_omp.InstallError, "Locally modified"):
            install_omp.rollback(home)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_omp.build_plan(empty, ROOT)
        install_omp.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        self.assertTrue((empty / "AGENTS.md").exists())
        install_omp.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "AGENTS.md").exists())

        self.assertEqual("keep: true\n", (home / "config.yml").read_text(encoding="utf-8"))


    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_omp.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_omp.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_omp._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
