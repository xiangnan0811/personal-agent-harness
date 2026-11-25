"""Complete offline coverage and rejection of damaged or incomplete imports."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from windows_test_support import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("matt_validator", ROOT / "scripts/verify_matt_catalog.py")
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)
SOURCE = ROOT / "src/codex/skills" / VERIFY.SNAPSHOT


class MattCatalogTests(unittest.TestCase):
    def test_snapshot_bytes_survive_autocrlf_checkout(self):
        for attributes in (True, False):
            with self.subTest(attributes=attributes), TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes() if attributes else b"")
                relative = Path("src/codex/skills") / VERIFY.SNAPSHOT / "LICENSE"
                target = root / relative
                target.parent.mkdir(parents=True)
                expected = (SOURCE / "LICENSE").read_bytes()
                target.write_bytes(expected)
                for args in (("init", "-q"), ("config", "core.autocrlf", "true"),
                             ("add", ".gitattributes", relative.as_posix())):
                    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
                target.unlink()  # Force checkout to produce new working-tree bytes.
                subprocess.run(["git", "-C", str(root), "checkout-index", "--all"],
                               check=True, capture_output=True)
                self.assertEqual(expected if attributes else expected.replace(b"\n", b"\r\n"),
                                 target.read_bytes())

    def test_catalog_expansion_preserves_selection_native_providers_and_rollback(self):
        original_names = {
            "pre-commit-review", "work-governance", "grill-with-docs", "project-memory",
            "project-adapter", "bounded-subagent-orchestration", "independent-review",
            "trellis-requirement-routing", "setup-project", "to-spec", "to-tickets",
            "matt-implement", "implement-spec", "matt-handoff", "retro", "diagnosing-bugs",
            "tdd", "codebase-design", "improve-codebase-architecture", "prototype",
        }
        with TemporaryDirectory() as temporary:
            previous = Path(temporary) / "previous"
            shutil.copytree(ROOT / "src", previous / "src")
            shutil.copytree(ROOT / "harness", previous / "harness")
            for path in (previous / "harness").glob("*manifest.json"):
                manifest = json.loads(path.read_text(encoding="utf-8"))
                manifest["managed_directories"] = [item for item in manifest["managed_directories"]
                    if Path(item["target"]).name in original_names]
                path.write_text(json.dumps(manifest), encoding="utf-8")
            for platform in ("codex", "omp", "agy", "pi"):
                with self.subTest(platform=platform):
                    spec = importlib.util.spec_from_file_location(
                        f"matt_upgrade_{platform}", ROOT / f"scripts/install_{platform}.py")
                    installer = importlib.util.module_from_spec(spec)
                    sys.modules[spec.name] = installer
                    spec.loader.exec_module(installer)
                    home = Path(temporary) / platform
                    home.mkdir()
                    native = home / "skills/handoff/SKILL.md"
                    native.parent.mkdir(parents=True)
                    native.write_bytes(b"native provider")
                    manifest_name = "manifest.json" if platform == "codex" else f"{platform}-manifest.json"
                    old_manifest = json.loads((previous / "harness" / manifest_name).read_text(encoding="utf-8"))
                    # OMP/AGY/Pi bind their manifest location at module load; model
                    # an earlier catalog without changing that production contract.
                    loader = "_load_manifest" if platform == "codex" else "_manifest"
                    with patch.object(installer, loader, return_value=old_manifest):
                        plan = installer.build_plan(home, previous, skipped_skills=["prototype"])
                        installer.apply_plan(home, plan["plan_id"], repo_root=previous, skipped_skills=["prototype"])
                    self.assertEqual(19, len(installer._load_state(home)["directories"]))
                    plan = installer.build_plan(home, ROOT)
                    self.assertEqual(["prototype"], plan["skipped_skills"])
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                    state = installer._load_state(home)
                    current_manifest = json.loads(
                        (ROOT / "harness" / manifest_name).read_text(encoding="utf-8"))
                    self.assertEqual(len(current_manifest["managed_directories"]) - 1,
                                     len(state["directories"]))
                    for name in ("ask-matt", "wayfinder", "teach", "chief-of-staff", "software-factory",
                                 "setup-pre-commit"):
                        self.assertTrue((home / "skills" / name / "SKILL.md").is_file())
                    VERIFY.validate_snapshot(home / "skills" / VERIFY.SNAPSHOT)
                    self.assertTrue(all(a["status"] == "unchanged"
                                        for a in installer.build_plan(home, ROOT)["actions"]))
                    self.assertEqual(b"native provider", native.read_bytes())
                    installer.rollback(home)
                    state = installer._load_state(home)
                    self.assertEqual(["prototype"], state["skipped_skills"])
                    self.assertEqual(19, len(state["directories"]))
                    self.assertFalse((home / "skills/ask-matt").exists())
                    self.assertFalse((home / "skills/software-factory").exists())
                    self.assertEqual(b"native provider", native.read_bytes())

    def test_all_pinned_skills_and_resources_are_delivered(self):
        catalog = VERIFY.validate_repository(ROOT)
        self.assertEqual(39, len(catalog["skills"]))
        counts = {group: sum(s["group"] == group for s in catalog["skills"])
                  for group in ("engineering", "productivity", "in-progress", "misc")}
        self.assertEqual({"engineering": 20, "productivity": 7, "in-progress": 8, "misc": 4}, counts)

    def test_snapshot_damage_cannot_pass_as_complete(self):
        for damage in ("missing_resource", "changed_template", "unmapped_skill", "extra_entrypoint", "escape"):
            with self.subTest(damage=damage), TemporaryDirectory() as temporary:
                snapshot = Path(temporary) / "snapshot"
                shutil.copytree(SOURCE, snapshot)
                index = snapshot / "catalog.json"
                catalog = json.loads(index.read_text(encoding="utf-8"))
                if damage == "missing_resource":
                    (snapshot / "skills/engineering/ask-matt/PHASE-BOUNDARIES.md").unlink()
                elif damage == "changed_template":
                    path = snapshot / "skills/engineering/wizard/template.sh"
                    path.write_bytes(path.read_bytes() + b"echo changed\n")
                elif damage == "unmapped_skill":
                    catalog["skills"] = [s for s in catalog["skills"] if s["name"] != "wayfinder"]
                    index.write_text(json.dumps(catalog), encoding="utf-8")
                elif damage == "extra_entrypoint":
                    (snapshot / "SKILL.md").write_text("unadapted entry", encoding="utf-8")
                else:
                    catalog["files"][0]["path"] = "../outside"
                    index.write_text(json.dumps(catalog), encoding="utf-8")
                with self.assertRaises(AssertionError):
                    VERIFY.validate_snapshot(snapshot)

    def test_snapshot_link_examples_are_not_dependencies_but_missing_resources_are(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "METHOD.md"
            source.write_text("[Section](#section)\n```md\n[Output](missing.md)\n```\n"
                              "Example `[Output](missing.md)`\n[Resource](resource.md)\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                VERIFY.validate_links(root)
            (root / "resource.md").write_text("[Parent](METHOD.md)\n", encoding="utf-8")
            VERIFY.validate_links(root)


if __name__ == "__main__":
    unittest.main()
