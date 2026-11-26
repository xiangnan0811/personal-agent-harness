"""Selective upstream delivery, retirement, and offline resource integrity."""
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

    def test_catalog_migration_preserves_selection_native_providers_and_rollback(self):
        fixtures = ROOT / "tests/fixtures/0.10.0/skills"
        retired = {path.name for path in fixtures.iterdir()}
        historical_required = {"work-governance", "project-adapter", "project-memory",
                               "independent-review", "pre-commit-review"}
        selections = {
            "codex": [],
            "omp": ["code-review", "implement-spec", "matt-implement", "pr", "prototype"],
            "agy": ["matt-implement", "prototype"],
            "pi": ["code-review", "prototype"],
            "claude": ["pr"],
        }
        with TemporaryDirectory() as temporary:
            previous = Path(temporary) / "previous"
            shutil.copytree(ROOT / "src", previous / "src")
            shutil.copytree(ROOT / "harness", previous / "harness")
            shutil.copytree(fixtures, previous / "src/codex/skills", dirs_exist_ok=True)
            for platform, skipped in selections.items():
                with self.subTest(platform=platform):
                    base = "codex" if platform == "claude" else platform
                    spec = importlib.util.spec_from_file_location(
                        f"matt_upgrade_{platform}", ROOT / f"scripts/install_{base}.py")
                    installer = importlib.util.module_from_spec(spec)
                    sys.modules[spec.name] = installer
                    spec.loader.exec_module(installer)
                    shared = installer if base == "codex" else installer.ic
                    options = {"platform": "claude"} if platform == "claude" else {}
                    home = Path(temporary) / platform
                    home.mkdir()
                    native = home / "skills/handoff/SKILL.md"
                    native.parent.mkdir(parents=True)
                    native.write_bytes(b"native provider")
                    manifest_name = "manifest.json" if platform == "codex" else f"{platform}-manifest.json"
                    old_manifest = json.loads((previous / "harness" / manifest_name).read_text(encoding="utf-8"))
                    old_manifest["harness_version"] = "0.10.0"
                    old_manifest["managed_directories"] = [
                        item for item in old_manifest["managed_directories"]
                        if item["target"] not in {"skills/pah-review", "skills/pah-pr", "skills/pah-implement"}
                    ] + [{"source": f"src/codex/skills/{name}", "target": f"skills/{name}"} for name in sorted(retired)]
                    loader = "_load_manifest" if base == "codex" else "_manifest"
                    with (patch.object(installer, loader, return_value=old_manifest),
                          patch.object(shared, "REQUIRED_SKILLS", historical_required)):
                        plan = installer.build_plan(home, previous, skipped_skills=skipped, **options)
                        installer.apply_plan(home, plan["plan_id"], repo_root=previous, skipped_skills=skipped, **options)
                    state_path = home / installer.STATE_NAME
                    before = json.loads(state_path.read_bytes())
                    expected_skipped = set(skipped) - retired
                    if "pr" in skipped:
                        expected_skipped.add("pah-pr")
                    if {"matt-implement", "implement-spec"} <= set(skipped):
                        expected_skipped.add("pah-implement")
                    plan = installer.build_plan(home, ROOT, **options)
                    self.assertEqual(sorted(expected_skipped), plan["skipped_skills"])
                    self.assertEqual({f"skills/{name}" for name in retired - set(skipped)},
                                     {a["target"] for a in plan["actions"] if a["status"] == "remove"})
                    foreign_files = []
                    for old in {"code-review", "pr"} & set(skipped):
                        foreign = home / "skills" / old / "SKILL.md"
                        foreign.parent.mkdir()
                        foreign.write_bytes(b"personal provider")
                        foreign_files.append(foreign)
                    with self.assertRaisesRegex(RuntimeError, "allow-removals"):
                        installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, **options)
                    self.assertEqual(before, json.loads(state_path.read_bytes()))
                    installer.apply_plan(home, plan["plan_id"], repo_root=ROOT, allow_removals=True, **options)
                    state = json.loads(state_path.read_bytes())
                    self.assertIn("skills/pah-review", state["directories"])
                    self.assertEqual("pr" not in skipped, "skills/pah-pr" in state["directories"])
                    for foreign in foreign_files:
                        self.assertEqual(b"personal provider", foreign.read_bytes())
                    self.assertEqual("pah-implement" not in expected_skipped, "skills/pah-implement" in state["directories"])
                    self.assertFalse({f"skills/{name}" for name in retired} & state["directories"].keys())
                    VERIFY.validate_snapshot(home / "skills" / VERIFY.SNAPSHOT)
                    self.assertTrue(all(a["status"] == "unchanged"
                                        for a in installer.build_plan(home, ROOT, **options)["actions"]))
                    self.assertEqual(b"native provider", native.read_bytes())
                    installer.rollback(home, **options)
                    for foreign in foreign_files:
                        self.assertEqual(b"personal provider", foreign.read_bytes())
                    self.assertEqual(before, json.loads(state_path.read_bytes()))
                    for target, digest in before["directories"].items():
                        ignored = installer._source_ignores() if base != "codex" else None
                        self.assertEqual(digest, shared._tree_hash(home / target, ignored_names=ignored))
                    self.assertFalse((home / "skills/pah-implement").exists())
                    self.assertEqual(b"native provider", native.read_bytes())

    def test_retained_resources_have_pinned_provenance(self):
        catalog = VERIFY.validate_repository(ROOT)
        self.assertIn("skills/productivity/teach/SKILL.md", {item["upstream"] for item in catalog["files"]})
        self.assertNotIn("skills", catalog)

    def test_snapshot_damage_cannot_pass_as_complete(self):
        for damage in ("missing_resource", "changed_template", "unmapped_resource", "extra_entrypoint", "escape"):
            with self.subTest(damage=damage), TemporaryDirectory() as temporary:
                snapshot = Path(temporary) / "snapshot"
                shutil.copytree(SOURCE, snapshot)
                index = snapshot / "catalog.json"
                catalog = json.loads(index.read_text(encoding="utf-8"))
                if damage == "missing_resource":
                    (snapshot / "skills/productivity/teach/MISSION-FORMAT.md").unlink()
                elif damage == "changed_template":
                    path = snapshot / "skills/engineering/wizard/template.sh"
                    path.write_bytes(path.read_bytes() + b"echo changed\n")
                elif damage == "unmapped_resource":
                    catalog["files"] = catalog["files"][:-1]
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
