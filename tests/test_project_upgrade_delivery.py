"""CLI delivery boundaries; agent semantic reconciliation needs session evidence."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
PROCEDURE = Path("src/codex/skills/work-governance/references/upgrade-selection.md")


class ProjectUpgradeDeliveryTests(unittest.TestCase):
    def test_cli_points_to_selected_source_without_claiming_or_mutating_project(self) -> None:
        for platform in ("codex", "omp", "agy", "pi", "claude"):
            with self.subTest(platform=platform), TemporaryDirectory() as temporary:
                root = Path(temporary)
                home = root / "home"
                home.mkdir()
                project = root / "consumer"
                module = project / "service"
                module.mkdir(parents=True)
                files = {
                    project / "AGENTS.md": b"Read workflow.md for project instructions.\n",
                    project / "workflow.md": b"Historical PAH workflow; local edits must survive.\n",
                    module / "AGENTS.md": b"Keep the independent service verification rule.\n",
                }
                for path, content in files.items():
                    path.write_bytes(content)

                def run(command: str, *args: str) -> subprocess.CompletedProcess:
                    return subprocess.run(
                        [sys.executable, "-B", str(ROOT / f"scripts/install_{platform}.py"),
                         command, f"--{platform}-home", str(home), *args],
                        cwd=module, text=True, capture_output=True, check=False,
                    )

                def assert_notice(result: subprocess.CompletedProcess) -> None:
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertIn("project reconciliation was not performed", result.stderr)
                    self.assertIn(str((ROOT / PROCEDURE).resolve()), result.stderr)
                    self.assertNotIn(str(project / PROCEDURE), result.stderr)

                planned = run("plan")
                assert_notice(planned)
                self.assertEqual([], list(home.iterdir()))
                match = re.search(r"^Plan ID: (\w+)$", planned.stdout, re.MULTILINE)
                self.assertIsNotNone(match, planned.stdout)

                refused = run("apply", "--expected-plan", "stale-plan")
                self.assertEqual(2, refused.returncode)
                self.assertEqual("", refused.stdout)
                self.assertNotIn("follow the selected source procedure", refused.stderr)
                self.assertEqual([], list(home.iterdir()))

                applied = run("apply", "--expected-plan", match.group(1))
                assert_notice(applied)
                result = json.loads(applied.stdout)
                self.assertTrue(result["backup"])
                for name in ("upgrade-selection.md", "project-upgrade.md"):
                    installed = home / "skills/work-governance/references" / name
                    source = ROOT / PROCEDURE.parent / name
                    self.assertEqual(source.read_bytes(), installed.read_bytes())

                repeated = run("plan")
                assert_notice(repeated)
                actions = [line for line in repeated.stdout.splitlines() if line.startswith("- ")]
                self.assertTrue(actions)
                self.assertTrue(all(line.startswith("- unchanged") for line in actions))
                repeat_id = re.search(r"^Plan ID: (\w+)$", repeated.stdout, re.MULTILINE).group(1)
                unchanged = run("apply", "--expected-plan", repeat_id)
                assert_notice(unchanged)
                self.assertTrue(json.loads(unchanged.stdout)["unchanged"])

                restored = run("rollback")
                self.assertEqual(0, restored.returncode, restored.stderr)
                self.assertTrue(json.loads(restored.stdout)["restored_from"])
                self.assertNotIn("follow the selected source procedure", restored.stderr)
                self.assertEqual(files, {p: p.read_bytes() for p in project.rglob("*") if p.is_file()})


if __name__ == "__main__":
    unittest.main()
