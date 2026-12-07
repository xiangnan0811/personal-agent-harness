from __future__ import annotations

import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import unittest
import zipfile

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def load_module():
    spec = importlib.util.spec_from_file_location("verify_release", ROOT / "scripts/verify_release.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


VR = load_module()


def git(root: Path, *args: str) -> bytes:
    # Keep fixture commits and `git archive` byte-identical to Git blobs even on Windows (core.autocrlf=true).
    return subprocess.check_output(["git", "-C", str(root), "-c", "core.autocrlf=false", *args], stderr=subprocess.PIPE)


class VerifyReleaseArchiveTests(unittest.TestCase):
    def make_repo(self, root: Path) -> Path:
        repo = root / "repo"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        (repo / "README.md").write_bytes(b"hello\n")
        script = repo / "tool.sh"
        script.write_bytes(b"#!/bin/sh\necho ok\n")
        if os.name != "nt":
            script.chmod(0o755)
        git(repo, "add", "README.md", "tool.sh")
        git(repo, "update-index", "--chmod=+x", "tool.sh")
        git(
            repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "init",
        )
        return repo

    def test_git_archives_verify_extract_and_report_resolved_commit(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = self.make_repo(root)
            head_sha = git(repo, "rev-parse", "HEAD").decode("ascii").strip()
            tar_path = root / "release.tar.gz"
            zip_path = root / "release.zip"
            tar_path.write_bytes(git(repo, "archive", "--format=tar.gz", "--prefix=pkg-1.0/", "HEAD"))
            zip_path.write_bytes(git(repo, "archive", "--format=zip", "--prefix=pkg-1.0/", "HEAD"))
            extract = root / "extracted"

            result = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/verify_release.py"),
                    "archives", "--repo", str(repo), "--revision", "HEAD",
                    "--tar", str(tar_path), "--zip", str(zip_path), "--extract-to", str(extract),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(0, result.returncode, result.stderr + result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual("pass", payload["status"])
            self.assertEqual(head_sha, payload["commit"])
            self.assertEqual("HEAD", payload["revision"])
            self.assertEqual(2, payload["archives"][0]["verified_files"])
            self.assertEqual(2, payload["archives"][0]["recorded_modes"])
            # Git ZIP records Unix mode for the executable (100755) and omits it for plain 100644.
            self.assertEqual(2, payload["archives"][1]["verified_files"])
            self.assertEqual(1, payload["archives"][1]["recorded_modes"])

            self.assertEqual(b"hello\n", (extract / "README.md").read_bytes())
            self.assertEqual(b"#!/bin/sh\necho ok\n", (extract / "tool.sh").read_bytes())
            if os.name != "nt":
                self.assertEqual(0o755, stat.S_IMODE((extract / "tool.sh").stat().st_mode))
                self.assertEqual(0o644, stat.S_IMODE((extract / "README.md").stat().st_mode))

            with self.assertRaises(VR.ReleaseVerifyError):
                VR.verify_archive(tar_path, VR.expected_tree(repo, head_sha), kind="tar", extract_to=extract)

    def test_archive_rejects_corrupt_gzip_streams_unsupported_zip_and_bad_modes(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = self.make_repo(root)
            expected = VR.expected_tree(repo, "HEAD")

            valid_tgz = git(repo, "archive", "--format=tar.gz", "--prefix=pkg/", "HEAD")

            # Single-open guarantee: tar.gz verification reads through one opened handle (no reopen TOCTOU)
            valid_tgz_path = root / "single-open.tar.gz"
            valid_tgz_path.write_bytes(valid_tgz)
            open_calls = 0
            real_open = Path.open

            def counting_open(self_path, *args, **kwargs):
                nonlocal open_calls
                if self_path == valid_tgz_path:
                    open_calls += 1
                return real_open(self_path, *args, **kwargs)

            from unittest.mock import patch
            with patch.object(Path, "open", counting_open):
                VR.verify_archive(valid_tgz_path, expected, kind="tar")
            self.assertEqual(1, open_calls)

            # Corrupt gzip trailer (truncated and bad CRC32) must be rejected
            truncated_tgz = root / "truncated.tar.gz"
            truncated_tgz.write_bytes(valid_tgz[:-8])
            with self.assertRaises(VR.ReleaseVerifyError):
                VR.verify_archive(truncated_tgz, expected, kind="tar")

            bad_crc_tgz = root / "bad-crc.tar.gz"
            corrupted_tgz = bytearray(valid_tgz)
            corrupted_tgz[-8] ^= 0xFF
            bad_crc_tgz.write_bytes(bytes(corrupted_tgz))
            with self.assertRaises(VR.ReleaseVerifyError):
                VR.verify_archive(bad_crc_tgz, expected, kind="tar")

            # ZIP missing Unix mode metadata for expected executable 100755
            no_mode_zip = root / "no-exec-mode.zip"
            with zipfile.ZipFile(no_mode_zip, "w") as archive:
                for rel, body in (("pkg/README.md", b"hello\n"), ("pkg/tool.sh", b"#!/bin/sh\necho ok\n")):
                    info = zipfile.ZipInfo(rel)
                    info.create_system = 0
                    info.external_attr = 0
                    archive.writestr(info, body)
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Missing POSIX executable mode metadata"):
                VR.verify_archive(no_mode_zip, expected, kind="zip")

            # Tar with unreadable 0o000 mode on a non-executable file
            zero_mode_tar = root / "zero-mode.tar.gz"
            with tarfile.open(zero_mode_tar, "w:gz") as archive:
                for rel, body, mode in (
                    ("pkg/README.md", b"hello\n", 0o000),
                    ("pkg/tool.sh", b"#!/bin/sh\necho ok\n", 0o755),
                ):
                    info = tarfile.TarInfo(rel)
                    info.size = len(body)
                    info.mode = mode
                    archive.addfile(info, io.BytesIO(body))
            zero_extract = root / "zero-extract"
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Unreadable file mode"):
                VR.verify_archive(zero_mode_tar, expected, kind="tar", extract_to=zero_extract)
            self.assertFalse(zero_extract.exists())

            # Extra directory under a different root prefix in ZIP
            bad_dir_zip = root / "bad-dir.zip"
            with zipfile.ZipFile(bad_dir_zip, "w") as archive:
                archive.writestr("other/", b"")
                info_plain = zipfile.ZipInfo("pkg/README.md")
                info_plain.create_system = 0
                archive.writestr(info_plain, b"hello\n")
                info_exec = zipfile.ZipInfo("pkg/tool.sh")
                info_exec.create_system = 3
                info_exec.external_attr = (stat.S_IFREG | 0o755) << 16
                archive.writestr(info_exec, b"#!/bin/sh\necho ok\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Inconsistent archive root prefix"):
                VR.verify_archive(bad_dir_zip, expected, kind="zip")

            # Corrupted ZIP member CRC handled cleanly by CLI, leaving no extracted tar directory behind
            good_tar = root / "good.tar.gz"
            good_tar.write_bytes(valid_tgz)
            corrupt_zip = root / "corrupt.zip"
            raw_zip = bytearray(git(repo, "archive", "--format=zip", "--prefix=pkg/", "HEAD"))
            marker = raw_zip.index(b"hello\n")
            raw_zip[marker] ^= 0xFF
            corrupt_zip.write_bytes(bytes(raw_zip))
            no_extract = root / "should-not-exist"
            cli = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/verify_release.py"),
                    "archives", "--repo", str(repo), "--revision", "HEAD",
                    "--tar", str(good_tar), "--zip", str(corrupt_zip), "--extract-to", str(no_extract),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(1, cli.returncode)
            self.assertIn("Release verification failed:", cli.stderr)
            self.assertNotIn("Traceback", cli.stderr)
            self.assertFalse(no_extract.exists())

            # Unsupported ZIP compression method (compress_type=99) caught cleanly by CLI
            unsupported_zip = root / "unsupported-method.zip"
            raw_zip2 = bytearray(git(repo, "archive", "--format=zip", "--prefix=pkg/", "HEAD"))
            # Patch compression method field in first local file header (offset 8) and central directory
            pos = 0
            while True:
                idx = raw_zip2.find(b"PK\x03\x04", pos)
                if idx < 0:
                    break
                struct.pack_into("<H", raw_zip2, idx + 8, 99)
                pos = idx + 4
            pos = 0
            while True:
                idx = raw_zip2.find(b"PK\x01\x02", pos)
                if idx < 0:
                    break
                struct.pack_into("<H", raw_zip2, idx + 10, 99)
                pos = idx + 4
            unsupported_zip.write_bytes(bytes(raw_zip2))
            cli2 = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/verify_release.py"),
                    "archives", "--repo", str(repo), "--revision", "HEAD", "--zip", str(unsupported_zip),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(1, cli2.returncode)
            self.assertIn("Release verification failed:", cli2.stderr)
            self.assertNotIn("Traceback", cli2.stderr)

    def test_archive_rejects_tampered_content_symlinks_aliases_and_case_collisions(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = self.make_repo(root)
            expected = VR.expected_tree(repo, "HEAD")

            # Tampered blob bytes in zip
            bad_zip = root / "tampered.zip"
            with zipfile.ZipFile(bad_zip, "w") as archive:
                archive.writestr("pkg/README.md", b"tampered\n")
                archive.writestr("pkg/tool.sh", b"#!/bin/sh\necho ok\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Blob hash mismatch"):
                VR.verify_archive(bad_zip, expected, kind="zip")

            # Symlink member in tar
            link_tar = root / "link.tar.gz"
            with tarfile.open(link_tar, "w:gz") as archive:
                info = tarfile.TarInfo("pkg/README.md")
                info.type = tarfile.SYMTYPE
                info.linkname = "/etc/passwd"
                archive.addfile(info)
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Non-regular file"):
                VR.verify_archive(link_tar, expected, kind="tar")

            # Unix symlink entry in zip
            link_zip = root / "link.zip"
            with zipfile.ZipFile(link_zip, "w") as archive:
                info = zipfile.ZipInfo("pkg/README.md")
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, b"hello\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "Non-regular file mode"):
                VR.verify_archive(link_zip, expected, kind="zip")

            # Path traversal, raw dot aliases, and Windows-reserved names (including superscript COM/LPT and root prefix)
            for unsafe in ("pkg/../README.md", "pkg/./README.md", "pkg/CON.txt", "pkg/trailing.", "COM\u00b9/README.md"):
                with self.subTest(member=unsafe):
                    unsafe_zip = root / "unsafe.zip"
                    with zipfile.ZipFile(unsafe_zip, "w") as archive:
                        archive.writestr(unsafe, b"hello\n")
                    with self.assertRaisesRegex(VR.ReleaseVerifyError, "Unsafe archive member"):
                        VR.verify_archive(unsafe_zip, expected, kind="zip")

            # File/directory collision at the same path
            clash_zip = root / "clash.zip"
            with zipfile.ZipFile(clash_zip, "w") as archive:
                info = zipfile.ZipInfo("pkg/README.md")
                info.create_system = 0
                archive.writestr(info, b"hello\n")
                archive.writestr("pkg/README.md/", b"")
                info_exec = zipfile.ZipInfo("pkg/tool.sh")
                info_exec.create_system = 3
                info_exec.external_attr = (stat.S_IFREG | 0o755) << 16
                archive.writestr(info_exec, b"#!/bin/sh\necho ok\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "File/directory path collision"):
                VR.verify_archive(clash_zip, expected, kind="zip")

            # File-level and directory-level case collisions
            for pair in (("pkg/README.md", "pkg/readme.md"), ("pkg/Docs/a.md", "pkg/docs/b.md")):
                with self.subTest(pair=pair):
                    case_zip = root / "case.zip"
                    with zipfile.ZipFile(case_zip, "w") as archive:
                        for rel in pair:
                            info = zipfile.ZipInfo(rel)
                            info.create_system = 0
                            archive.writestr(info, b"hello\n")
                    case_expected = {
                        rel.split("/", 1)[1]: expected["README.md"] for rel in pair
                    }
                    with self.assertRaisesRegex(VR.ReleaseVerifyError, "Case-colliding archive path"):
                        VR.verify_archive(case_zip, case_expected, kind="zip")

            # Symlinked ancestor of --extract-to is refused
            if os.name != "nt":
                real_dir = root / "real"
                real_dir.mkdir()
                linked = root / "linked"
                linked.symlink_to(real_dir)
                good_tar = root / "good2.tar.gz"
                good_tar.write_bytes(git(repo, "archive", "--format=tar.gz", "--prefix=pkg/", "HEAD"))
                with self.assertRaisesRegex(VR.ReleaseVerifyError, "reparse-point"):
                    VR.verify_archive(good_tar, expected, kind="tar", extract_to=linked / "out")
                self.assertFalse((real_dir / "out").exists())


class VerifyReleaseInstallerTests(unittest.TestCase):
    def make_prior_source(self, destination: Path) -> Path:
        """Build a self-contained prior-version 5-host source tree with a retired optional skill."""
        shutil.copytree(ROOT / "scripts", destination / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "src", destination / "src", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "harness", destination / "harness")
        # Historical sources had no OMP replacements; verify fallback on upgrade.
        variants = destination / "src/omp/skills"
        if variants.exists():
            shutil.rmtree(variants)
        retired = destination / "src/codex/skills/legacy-temp-skill"
        (retired / "agents").mkdir(parents=True)
        (retired / "SKILL.md").write_text(
            "---\nname: legacy-temp-skill\n"
            "description: Temporary prior-release skill retired in the candidate.\n---\n\nLegacy.\n",
            encoding="utf-8",
        )
        (retired / "agents/openai.yaml").write_text(
            'interface:\n  display_name: "Legacy"\n  short_description: "Legacy"\n'
            "policy:\n  allow_implicit_invocation: true\n",
            encoding="utf-8",
        )
        for manifest_name in VR.MANIFEST_NAMES.values():
            path = destination / "harness" / manifest_name
            data = json.loads(path.read_text(encoding="utf-8"))
            data["harness_version"] = "0.11.0"
            data["managed_directories"].append({
                "source": "src/codex/skills/legacy-temp-skill",
                "target": "skills/legacy-temp-skill",
            })
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return destination

    def test_fresh_installer_roundtrip_and_work_dir_guards(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            work_dir = root / "run"
            result = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/verify_release.py"),
                    "installers", "--source", str(ROOT), "--work-dir", str(work_dir),
                    "--hosts", "codex,claude",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(0, result.returncode, result.stderr + result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual("pass", payload["status"])
            self.assertEqual(["codex", "claude"], [item["host"] for item in payload["results"]])
            self.assertTrue((work_dir / "codex-installer.log").is_file())
            self.assertTrue((work_dir / "claude-installer.log").is_file())

            # Missing --source fails cleanly via CLI (no traceback)
            missing_cli = subprocess.run(
                [
                    sys.executable, "-B", str(ROOT / "scripts/verify_release.py"),
                    "installers", "--source", str(root / "does-not-exist"), "--work-dir", str(root / "never"),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(1, missing_cli.returncode)
            self.assertIn("Release verification failed:", missing_cli.stderr)
            self.assertNotIn("Traceback", missing_cli.stderr)
            self.assertFalse((root / "never").exists())

            # Refuses reusing an existing work directory (even if empty)
            existing_empty = root / "empty"
            existing_empty.mkdir()
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "already exists"):
                VR.verify_installers(ROOT, existing_empty, hosts=("codex",))

            # Refuses symlinked ancestor of work directory
            if os.name != "nt":
                real_dir = root / "real-work"
                real_dir.mkdir()
                linked = root / "linked-work"
                linked.symlink_to(real_dir)
                with self.assertRaisesRegex(VR.ReleaseVerifyError, "reparse-point"):
                    VR.verify_installers(ROOT, linked / "run", hosts=("codex",))
                self.assertFalse((real_dir / "run").exists())

    @unittest.skipIf(os.name == "nt", "POSIX directory modes")
    def test_snapshot_tree_detects_directory_mode_changes(self) -> None:
        with TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            skill_dir = home / "skills/handoff"
            skill_dir.mkdir(parents=True)
            (home / "AGENTS.md").write_bytes(b"sentinel\n")
            skill_dir.chmod(0o700)
            before = VR._snapshot_tree(home, "AGENTS.md")
            skill_dir.chmod(0o755)
            after = VR._snapshot_tree(home, "AGENTS.md")
            self.assertNotEqual(before, after)

    def test_upgrade_roundtrip_across_all_five_hosts_and_missing_installer_preflight(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            prior = self.make_prior_source(root / "prior-0.11.0")

            # Missing host installer in --previous-source fails before creating --work-dir
            incomplete = root / "incomplete-prior"
            shutil.copytree(prior, incomplete)
            (incomplete / "scripts/install_claude.py").unlink()
            aborted_work = root / "aborted-run"
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "lacks installer for claude"):
                VR.verify_installers(ROOT, aborted_work, previous_source=incomplete)
            self.assertFalse(aborted_work.exists())

            # Full 5-host upgrade + retirement + unchanged repeat + byte-exact rollback
            upgrade_work = root / "upgrade-run"
            results = VR.verify_installers(ROOT, upgrade_work, previous_source=prior)
            self.assertEqual(list(VR.HOSTS), [item["host"] for item in results])
            self.assertTrue(all(item["mode"] == "upgrade" and item["from_version"] == "0.11.0" for item in results))

    def test_unknown_omp_variant_is_rejected_before_work_directory_creation(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            for folder in ("scripts", "src", "harness"):
                shutil.copytree(ROOT / folder, source / folder, ignore=shutil.ignore_patterns("__pycache__"))
            typo = source / "src/omp/skills/work-governace"
            typo.mkdir(parents=True)
            (typo / "SKILL.md").write_bytes(b"intended OMP replacement\n")
            work_dir = root / "run"
            with self.assertRaises(VR.ReleaseVerifyError):
                VR.verify_installers(source, work_dir, hosts=("omp",))
            self.assertFalse(work_dir.exists())
            (typo / "SKILL.md").unlink()
            typo.rmdir()
            variants = source / "src/omp/skills"
            housekeeping = variants / ".DS_Store"
            housekeeping.write_bytes(b"harmless metadata\n")
            (variants / "__pycache__").mkdir()
            (variants / "generated.PyC").write_bytes(b"harmless bytecode\n")
            results = VR.verify_installers(source, work_dir, hosts=("omp",))
            self.assertEqual(["omp"], [item["host"] for item in results])

            housekeeping.unlink()
            try:
                housekeeping.symlink_to(root / "external", target_is_directory=False)
            except (OSError, NotImplementedError):
                pass  # Symlink creation is not always available on Windows.
            else:
                linked_run = root / "linked-run"
                with self.assertRaises(VR.ReleaseVerifyError):
                    VR.verify_installers(source, linked_run, hosts=("omp",))
                self.assertFalse(linked_run.exists())


    def test_payload_verifier_composes_only_eligible_omp_replacements(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            base = source / "src/codex/skills/demo"
            variant = source / "src/omp/skills/demo"
            installed = root / "home/skills/demo"
            for directory in (base, variant, installed):
                directory.mkdir(parents=True)
            (base / "SKILL.md").write_bytes(b"canonical\n")
            (base / "sibling.md").write_bytes(b"shared sibling\n")
            (variant / "SKILL.md").write_bytes(b"omp replacement\n")
            (installed / "SKILL.md").write_bytes(b"omp replacement\n")
            (installed / "sibling.md").write_bytes(b"shared sibling\n")
            manifest = {"harness_version": "0.11.6", "ignored_source_names": ["agents"],
                        "managed_directories": [{"source": "src/codex/skills/demo", "target": "skills/demo"}],
                        "managed_blocks": []}
            state = {"platform": "omp", "harness_version": "0.11.6",
                     "directories": {"skills/demo": VR._tree_digest({
                         "SKILL.md": b"omp replacement\n", "sibling.md": b"shared sibling\n"})}, "blocks": {}}
            state_path = root / "home" / VR.STATE_NAME
            state_path.write_text(json.dumps(state), encoding="utf-8")
            VR._assert_installed_payload(root / "home", source, "omp", manifest)
            (installed / "SKILL.md").write_bytes(b"canonical\n")
            state["directories"]["skills/demo"] = VR._tree_digest({
                "SKILL.md": b"canonical\n", "sibling.md": b"shared sibling\n"})
            state_path.write_text(json.dumps(state), encoding="utf-8")
            with self.assertRaises(VR.ReleaseVerifyError):
                VR._assert_installed_payload(root / "home", source, "omp", manifest)
            for platform in ("codex", "agy", "pi", "claude"):
                state["platform"] = platform
                state_path.write_text(json.dumps(state), encoding="utf-8")
                VR._assert_installed_payload(root / "home", source, platform, manifest)
            state["platform"] = "omp"
            state_path.write_text(json.dumps(state), encoding="utf-8")
            shutil.rmtree(variant)
            VR._assert_installed_payload(root / "home", source, "omp", manifest)
            variant.mkdir()
            for relative in ("unowned.md", "agents/openai.yaml"):
                extra = variant / relative
                extra.parent.mkdir(parents=True, exist_ok=True)
                extra.write_bytes(b"not eligible\n")
                with self.subTest(relative=relative), self.assertRaises(VR.ReleaseVerifyError):
                    VR._assert_installed_payload(root / "home", source, "omp", manifest)
                extra.unlink()
                if extra.parent != variant:
                    extra.parent.rmdir()

    def test_payload_checks_reject_malformed_installations(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            # First create a valid minimal manifest + source + installed home
            source = root / "src-root"
            (source / "src/codex/skills/demo").mkdir(parents=True)
            (source / "src/codex/skills/demo/SKILL.md").write_bytes(b"demo body\n")
            (source / "src/codex/agents-blocks").mkdir(parents=True)
            (source / "src/codex/agents-blocks/block.md").write_text("Rule line.\n", encoding="utf-8")
            manifest = {
                "harness_version": "0.11.6",
                "platform": "codex",
                "managed_directories": [{"source": "src/codex/skills/demo", "target": "skills/demo"}],
                "managed_blocks": [{
                    "source": "src/codex/agents-blocks/block.md",
                    "target": "AGENTS.md",
                    "begin": "<!-- begin -->",
                    "end": "<!-- end -->",
                }],
            }
            home = root / "home"
            (home / "skills/demo").mkdir(parents=True)
            (home / "skills/demo/SKILL.md").write_bytes(b"demo body\n")
            expected_block = "<!-- begin -->\nRule line.\n<!-- end -->"
            (home / "AGENTS.md").write_text("User.\n\n" + expected_block + "\n", encoding="utf-8")
            dir_digest = VR._tree_digest({"SKILL.md": b"demo body\n"})
            block_digest = VR.hashlib.sha256(expected_block.encode("utf-8")).hexdigest()
            valid_state = {
                "schema_version": 2,
                "platform": "codex",
                "harness_version": "0.11.6",
                "directories": {"skills/demo": dir_digest},
                "blocks": {"AGENTS.md::<!-- begin -->": block_digest},
            }
            (home / VR.STATE_NAME).write_text(json.dumps(valid_state), encoding="utf-8")
            # Valid baseline passes
            VR._assert_installed_payload(home, source, "codex", manifest)

            # 1. Extra unexpected file inside managed directory fails
            extra = home / "skills/demo/extra.txt"
            extra.write_bytes(b"unexpected\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "file inventory mismatch"):
                VR._assert_installed_payload(home, source, "codex", manifest)
            extra.unlink()

            # 2. Wrong directory digest in state fails
            bad_dir_state = dict(valid_state, directories={"skills/demo": "0" * 64})
            (home / VR.STATE_NAME).write_text(json.dumps(bad_dir_state), encoding="utf-8")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "state digest mismatch"):
                VR._assert_installed_payload(home, source, "codex", manifest)
            (home / VR.STATE_NAME).write_text(json.dumps(valid_state), encoding="utf-8")

            # 3. Wrong block digest in state fails
            bad_blk_state = dict(valid_state, blocks={"AGENTS.md::<!-- begin -->": "0" * 64})
            (home / VR.STATE_NAME).write_text(json.dumps(bad_blk_state), encoding="utf-8")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "state block digest mismatch"):
                VR._assert_installed_payload(home, source, "codex", manifest)
            (home / VR.STATE_NAME).write_text(json.dumps(valid_state), encoding="utf-8")

            # 4. Reversed block markers fail
            (home / "AGENTS.md").write_text("<!-- end -->\nRule line.\n<!-- begin -->\n", encoding="utf-8")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "malformed or missing block"):
                VR._assert_installed_payload(home, source, "codex", manifest)

            # 5. Expected body outside markers fails
            (home / "AGENTS.md").write_text("Rule line.\n<!-- begin -->\nOther.\n<!-- end -->\n", encoding="utf-8")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "delimited block mismatch"):
                VR._assert_installed_payload(home, source, "codex", manifest)

            # 6. Bare carriage returns inside block fail (must not be silently normalized by read_text)
            (home / "AGENTS.md").write_bytes(b"User.\n\n<!-- begin -->\rRule line.\r<!-- end -->\n")
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "delimited block mismatch"):
                VR._assert_installed_payload(home, source, "codex", manifest)

    def test_rejects_installer_that_exits_zero_without_installing_managed_payload(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            fake_source = root / "fake-source"
            shutil.copytree(ROOT / "harness", fake_source / "harness")
            shutil.copytree(ROOT / "src", fake_source / "src", ignore=shutil.ignore_patterns("__pycache__"))
            (fake_source / "scripts").mkdir()
            (fake_source / "scripts/install_codex.py").write_text(
                "import json, sys\n"
                "from pathlib import Path\n"
                "cmd = sys.argv[1]\n"
                "home = Path(sys.argv[sys.argv.index('--codex-home') + 1])\n"
                "ver = json.loads((Path(__file__).resolve().parents[1] / 'harness/manifest.json').read_text())['harness_version']\n"
                "if cmd == 'plan':\n"
                "    print('Plan ID: fake-plan')\n"
                "    print(f'Harness version: {ver}')\n"
                "    print('- unchanged directory skills/work-governance')\n"
                "elif cmd == 'apply':\n"
                "    (home / '.personal-agent-harness-state.json').write_text('{}', encoding='utf-8')\n"
                "elif cmd == 'rollback':\n"
                "    (home / '.personal-agent-harness-state.json').unlink(missing_ok=True)\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(VR.ReleaseVerifyError, "state harness_version|missing"):
                VR.verify_installers(fake_source, root / "fake-run", hosts=("codex",))


if __name__ == "__main__":
    unittest.main()
