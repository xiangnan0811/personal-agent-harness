"""Manifest synchronization across the platform skill catalogs."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sync_manifests", ROOT / "scripts" / "sync_manifests.py")
assert SPEC and SPEC.loader
sync_manifests = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sync_manifests
SPEC.loader.exec_module(sync_manifests)


class ManifestSyncTests(unittest.TestCase):
    def make_root(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        shutil.copytree(ROOT / "harness", root / "harness")
        return temporary, root

    def test_repository_manifests_are_synchronized(self) -> None:
        self.assertEqual({}, sync_manifests.compare(ROOT))

    def test_drift_is_detected(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        path = root / "harness" / "agy-manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["managed_directories"] = data["managed_directories"][:-1]
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        drift = sync_manifests.compare(root)
        self.assertIn("agy", drift)
        self.assertTrue(any("missing managed directory" in item for item in drift["agy"]))

    def test_pi_drift_is_detected(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        path = root / "harness" / "pi-manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["managed_directories"] = data["managed_directories"][1:]
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        drift = sync_manifests.compare(root)
        self.assertIn("pi", drift)
        self.assertTrue(any("missing managed directory" in item for item in drift["pi"]))

    def test_unexpected_entry_is_detected(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        path = root / "harness" / "omp-manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["managed_directories"].append({"source": "src/codex/skills/extra", "target": "skills/extra"})
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        drift = sync_manifests.compare(root)
        self.assertIn("omp", drift)
        self.assertTrue(any("unexpected managed directory" in item for item in drift["omp"]))

    def test_write_repairs_drift_and_is_idempotent(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        path = root / "harness" / "omp-manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["managed_directories"] = data["managed_directories"][1:]
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        self.assertEqual(["omp"], sync_manifests.write(root))
        self.assertEqual({}, sync_manifests.compare(root))
        repaired = path.read_bytes()
        self.assertEqual([], sync_manifests.write(root))
        self.assertEqual(repaired, path.read_bytes())

    def test_write_preserves_platform_specific_fields(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        for name in ("omp-manifest.json", "agy-manifest.json", "pi-manifest.json", "claude-manifest.json"):
            with self.subTest(manifest=name):
                before = json.loads((root / "harness" / name).read_text(encoding="utf-8"))
                sync_manifests.write(root)
                after = json.loads((root / "harness" / name).read_text(encoding="utf-8"))
                self.assertEqual(before, after)

    def test_missing_manifest_is_reported_without_traceback(self) -> None:
        temporary, root = self.make_root()
        self.addCleanup(temporary.cleanup)
        (root / "harness" / "agy-manifest.json").unlink()

        with self.assertRaises(sync_manifests.SyncError):
            sync_manifests.compare(root)
        self.assertEqual(2, sync_manifests.main(["--check", "--root", str(root)]))


if __name__ == "__main__":
    unittest.main()
