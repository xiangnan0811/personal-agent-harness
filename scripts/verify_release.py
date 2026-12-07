#!/usr/bin/env python3
"""Verify release source archives against Git and exercise isolated 5-host installers."""
from __future__ import annotations

import argparse
import bz2
import gzip
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
from typing import TextIO
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("codex", "claude", "omp", "agy", "pi")
MANIFEST_NAMES = {
    "codex": "manifest.json",
    "claude": "claude-manifest.json",
    "omp": "omp-manifest.json",
    "agy": "agy-manifest.json",
    "pi": "pi-manifest.json",
}
STATE_NAME = ".personal-agent-harness-state.json"
TRANSACTION_NAME = ".personal-agent-harness-transaction.json"
IGNORED_TREE_NAMES = {"__pycache__", ".DS_Store"}
IGNORED_TREE_SUFFIXES = {".pyc", ".pyo"}
RESERVED_WINDOWS_NAME = re.compile(
    r"^(?:con|prn|aux|nul|(?:com|lpt)[1-9\u00b9\u00b2\u00b3])(?:\..*)?$",
    re.IGNORECASE,
)


class ReleaseVerifyError(Exception):
    """Raised when an archive or isolated installer check fails."""


def _git_blob_sha1(body: bytes) -> str:
    return hashlib.sha1(f"blob {len(body)}\0".encode("ascii") + body).hexdigest()


def _lexical_absolute(path: Path) -> Path:
    absolute = os.path.abspath(os.fspath(path.expanduser()))
    if os.name == "nt" and not absolute.startswith("\\\\?\\"):
        if absolute.startswith("\\\\"):
            absolute = "\\\\?\\UNC\\" + absolute[2:]
        else:
            absolute = "\\\\?\\" + absolute
    return Path(absolute)


def _is_reparse_point(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(metadata.st_mode):
        return True
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & reparse_flag)


def _assert_no_reparse_points(path: Path, label: str) -> Path:
    absolute = _lexical_absolute(path)
    current = Path(absolute.anchor)
    parts = absolute.parts[1:]
    for index, part in enumerate(parts):
        current /= part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            break
        except OSError as exc:
            raise ReleaseVerifyError(f"Cannot inspect {label}: {current}") from exc
        if _is_reparse_point(current):
            raise ReleaseVerifyError(f"Refusing reparse-point {label}: {current}")
        if index < len(parts) - 1 and not stat.S_ISDIR(metadata.st_mode):
            raise ReleaseVerifyError(f"Non-directory component in {label}: {current}")
    return absolute


def _reserve_exclusive_directory(path: Path, label: str) -> Path:
    lexical = _assert_no_reparse_points(path, label)
    parent = lexical.parent
    if not parent.exists() or not parent.is_dir():
        raise ReleaseVerifyError(f"Parent directory for {label} does not exist: {parent}")
    try:
        lexical.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ReleaseVerifyError(f"{label.capitalize()} already exists: {lexical}")
    try:
        lexical.mkdir(mode=0o700) if os.name != "nt" else lexical.mkdir()
    except OSError as exc:
        raise ReleaseVerifyError(f"Unable to reserve {label}: {lexical}: {exc}") from exc
    return lexical.resolve(strict=True)


def resolve_commit(repo: Path, revision: str) -> str:
    """Resolve a Git revision once to its full commit SHA."""
    try:
        output = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise ReleaseVerifyError(f"Unable to resolve Git revision {revision}: {detail}") from exc
    commit = output.decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ReleaseVerifyError(f"Unexpected commit identifier for {revision}: {commit!r}")
    return commit


def expected_tree(repo: Path, revision: str) -> dict[str, tuple[str, bool]]:
    """Return {posix_path: (git_blob_sha1, is_executable)} for a Git revision."""
    try:
        output = subprocess.check_output(
            ["git", "-C", str(repo), "ls-tree", "-r", "-z", "--", revision],
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise ReleaseVerifyError(f"Unable to read Git tree for {revision}: {detail}") from exc
    expected: dict[str, tuple[str, bool]] = {}
    for record in output.split(b"\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\t", 1)
        mode, kind, digest = metadata.decode("ascii").split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ReleaseVerifyError(f"Unsupported Git tree entry: {mode} {kind} {raw_path.decode('utf-8', errors='replace')}")
        expected[raw_path.decode("utf-8")] = (digest, mode == "100755")
    if not expected:
        raise ReleaseVerifyError(f"Empty Git tree for revision {revision}")
    return expected


def _validate_portable_parts(parts: list[str], raw_name: str) -> None:
    if not parts:
        raise ReleaseVerifyError(f"Unsafe archive member path: {raw_name}")
    for part in parts:
        if (part in ("", ".", "..") or ":" in part
                or part.endswith((".", " ")) or RESERVED_WINDOWS_NAME.fullmatch(part)):
            raise ReleaseVerifyError(f"Unsafe archive member path: {raw_name}")


def _parse_member_path(name: str, *, strip_components: int, is_dir: bool) -> tuple[str | None, list[str] | None]:
    if not name or "\\" in name or name.startswith("/"):
        raise ReleaseVerifyError(f"Unsafe archive member path: {name}")
    trimmed = name.rstrip("/") if is_dir else name
    if not trimmed or trimmed.endswith("/"):
        raise ReleaseVerifyError(f"Unsafe archive member path: {name}")
    raw_parts = trimmed.split("/")
    _validate_portable_parts(raw_parts, name)
    if len(raw_parts) < strip_components:
        raise ReleaseVerifyError(f"Archive member lacks expected prefix depth ({strip_components}): {name}")
    if len(raw_parts) == strip_components:
        if not is_dir:
            raise ReleaseVerifyError(f"Archive member lacks expected prefix depth ({strip_components}): {name}")
        prefix = "/".join(raw_parts[:strip_components]) if strip_components else None
        return prefix, None
    prefix = "/".join(raw_parts[:strip_components]) if strip_components else None
    return prefix, raw_parts[strip_components:]


def _open_verified_tar_stream(raw: io.BufferedIOBase) -> tarfile.TarFile:
    """Decompress and validate compressed TAR streams from one opened handle to prevent TOCTOU."""
    magic = raw.read(6)
    raw.seek(0)
    if magic.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=raw, mode="rb") as stream:
            payload = stream.read()
        return tarfile.open(fileobj=io.BytesIO(payload), mode="r:")
    if magic.startswith(b"BZh"):
        with bz2.BZ2File(raw, mode="rb") as stream:
            payload = stream.read()
        return tarfile.open(fileobj=io.BytesIO(payload), mode="r:")
    if magic == b"\xfd7zXZ\x00":
        with lzma.LZMAFile(raw, mode="rb") as stream:
            payload = stream.read()
        return tarfile.open(fileobj=io.BytesIO(payload), mode="r:")
    return tarfile.open(fileobj=raw, mode="r:")


def _tar_entries(archive: tarfile.TarFile):
    for entry in archive.getmembers():
        if entry.isdir():
            yield entry.name, True, (entry.mode & 0o7777) | stat.S_IFDIR, None
            continue
        if not entry.isfile():
            raise ReleaseVerifyError(f"Non-regular file entry in tar archive: {entry.name}")
        stream = archive.extractfile(entry)
        if stream is None:
            raise ReleaseVerifyError(f"Unable to read tar archive member: {entry.name}")
        with stream:
            yield entry.name, False, (entry.mode & 0o7777) | stat.S_IFREG, stream.read()


def _zip_entries(archive: zipfile.ZipFile):
    for entry in archive.infolist():
        raw_mode = (entry.external_attr >> 16) if entry.create_system == 3 else 0
        mode = raw_mode if raw_mode else None
        if entry.is_dir():
            yield entry.filename, True, mode, None
            continue
        yield entry.filename, False, mode, archive.read(entry)


def _validate_file_mode(name: str, relative: str, mode: int | None, expected_exec: bool) -> bool:
    if mode is None:
        if expected_exec:
            raise ReleaseVerifyError(f"Missing POSIX executable mode metadata for {relative}")
        return False
    if stat.S_IFMT(mode) and not stat.S_ISREG(mode):
        raise ReleaseVerifyError(f"Non-regular file mode for {name}")
    if mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
        raise ReleaseVerifyError(f"Special mode bits are not allowed for {relative}")
    if not (mode & stat.S_IRUSR):
        raise ReleaseVerifyError(f"Unreadable file mode for {relative}")
    if bool(mode & stat.S_IXUSR) != expected_exec:
        raise ReleaseVerifyError(f"Executable mode mismatch for {relative}")
    return True


def _record_hierarchy(rel_parts: list[str], is_dir: bool, seen: dict[str, tuple[str, str]]) -> None:
    for depth in range(1, len(rel_parts) + 1):
        exact = "/".join(rel_parts[:depth])
        kind = "dir" if (depth < len(rel_parts) or is_dir) else "file"
        folded = exact.casefold()
        existing = seen.get(folded)
        if existing is not None:
            existing_exact, existing_kind = existing
            if existing_exact != exact:
                raise ReleaseVerifyError(f"Case-colliding archive path: {exact!r} conflicts with {existing_exact!r}")
            if existing_kind != kind:
                raise ReleaseVerifyError(f"File/directory path collision in archive: {exact!r}")
        else:
            seen[folded] = (exact, kind)


def verify_archive(
    archive_path: Path,
    expected: dict[str, tuple[str, bool]],
    *,
    kind: str,
    strip_components: int = 1,
    extract_to: Path | None = None,
) -> dict:
    """Verify a tar or zip archive matches the Git tree, optionally extracting verified files."""
    if kind not in ("tar", "zip"):
        raise ReleaseVerifyError(f"Unsupported archive kind: {kind}")
    if strip_components < 0:
        raise ReleaseVerifyError(f"strip_components must be non-negative: {strip_components}")

    created_extract = False
    extract_root: Path | None = None
    if extract_to is not None:
        if kind != "tar":
            raise ReleaseVerifyError("Extraction requires a tar archive so POSIX modes are preserved")
        extract_root = _reserve_exclusive_directory(extract_to, "extraction target")
        created_extract = True

    observed: set[str] = set()
    seen_hierarchy: dict[str, tuple[str, str]] = {}
    recorded_modes = 0
    root_prefix: str | None = None

    try:
        try:
            with archive_path.open("rb") as raw:
                if kind == "tar":
                    ctx = _open_verified_tar_stream(raw)
                    entry_iter = _tar_entries
                else:
                    ctx = zipfile.ZipFile(raw, "r")
                    entry_iter = _zip_entries
                with ctx as archive:
                    for name, is_dir, mode, body in entry_iter(archive):
                        prefix, rel_parts = _parse_member_path(name, strip_components=strip_components, is_dir=is_dir)
                        if strip_components:
                            if root_prefix is None:
                                root_prefix = prefix
                            elif prefix != root_prefix:
                                raise ReleaseVerifyError(f"Inconsistent archive root prefix: {prefix!r} != {root_prefix!r}")
                        if rel_parts is not None:
                            _record_hierarchy(rel_parts, is_dir, seen_hierarchy)
                        if is_dir:
                            if mode is not None and stat.S_IFMT(mode) and not stat.S_ISDIR(mode):
                                raise ReleaseVerifyError(f"Non-directory mode on directory entry: {name}")
                            continue
                        assert rel_parts is not None and body is not None
                        relative = "/".join(rel_parts)
                        if relative in observed:
                            raise ReleaseVerifyError(f"Duplicate archive entry: {relative}")
                        if relative not in expected:
                            raise ReleaseVerifyError(f"Unexpected archive entry: {relative}")
                        expected_digest, expected_exec = expected[relative]
                        if _git_blob_sha1(body) != expected_digest:
                            raise ReleaseVerifyError(f"Blob hash mismatch for {relative}")
                        if _validate_file_mode(name, relative, mode, expected_exec):
                            recorded_modes += 1
                        observed.add(relative)
                        if extract_root is not None:
                            target = extract_root / relative
                            _assert_no_reparse_points(target, f"extracted file {relative}")
                            if not target.resolve().is_relative_to(extract_root):
                                raise ReleaseVerifyError(f"Extraction path escaped target root: {relative}")
                            target.parent.mkdir(parents=True, exist_ok=True)
                            with target.open("xb") as output:
                                output.write(body)
                            if os.name != "nt":
                                target.chmod(0o755 if expected_exec else 0o644)
        except ReleaseVerifyError:
            raise
        except (
            OSError,
            tarfile.TarError,
            zipfile.BadZipFile,
            gzip.BadGzipFile,
            lzma.LZMAError,
            EOFError,
            zlib.error,
            NotImplementedError,
            RuntimeError,
        ) as exc:
            raise ReleaseVerifyError(f"Unable to verify {kind} archive {archive_path}: {exc}") from exc

        missing = sorted(set(expected) - observed)
        if missing:
            raise ReleaseVerifyError(
                f"Archive {archive_path.name} is missing {len(missing)} file(s): {', '.join(missing[:5])}"
            )
    except BaseException:
        if created_extract and extract_root is not None and extract_root.exists():
            shutil.rmtree(extract_root, ignore_errors=True)
        raise

    return {
        "archive": archive_path.name,
        "kind": kind,
        "verified_files": len(observed),
        "recorded_modes": recorded_modes,
        "extracted_to": str(extract_root) if extract_root is not None else None,
    }


def _load_host_manifest(source: Path, host: str) -> dict:
    manifest_name = MANIFEST_NAMES[host]
    manifest_path = source / "harness" / manifest_name
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReleaseVerifyError(f"Unable to read {host} manifest in {source}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("harness_version"), str) or not payload["harness_version"]:
        raise ReleaseVerifyError(f"Invalid manifest or missing harness_version in {manifest_path}")
    return payload


def _resolve_existing_source(path: Path, label: str) -> Path:
    lexical = _assert_no_reparse_points(path, label)
    try:
        resolved = lexical.resolve(strict=True)
    except OSError as exc:
        raise ReleaseVerifyError(f"{label.capitalize()} does not exist or is inaccessible: {lexical}") from exc
    if not resolved.is_dir():
        raise ReleaseVerifyError(f"{label.capitalize()} is not a directory: {resolved}")
    return resolved


def _validate_omp_variant_root(source: Path, manifest: dict) -> None:
    """Check all variant owners against the full manifest without reading their contents."""
    variants = source / "src/omp/skills"
    _assert_no_reparse_points(variants, "OMP variant root")
    if not variants.exists():
        return
    if not variants.is_dir():
        raise ReleaseVerifyError(f"OMP variant root is not a directory: {variants}")
    names = {Path(item["target"]).name for item in manifest.get("managed_directories", [])}
    for skill in variants.iterdir():
        if _is_reparse_point(skill):
            raise ReleaseVerifyError(f"Invalid OMP variant skill: {skill}")
        if skill.is_dir():
            if skill.name in IGNORED_TREE_NAMES or skill.name in names:
                continue
        elif skill.is_file() and (skill.name in IGNORED_TREE_NAMES
                                  or skill.suffix.lower() in IGNORED_TREE_SUFFIXES):
            continue
        raise ReleaseVerifyError(f"Invalid OMP variant skill: {skill}")


def _preflight_source(source: Path, hosts: tuple[str, ...], label: str) -> dict[str, dict]:
    manifests: dict[str, dict] = {}
    for host in hosts:
        if host not in HOSTS:
            raise ReleaseVerifyError(f"Unsupported host: {host}")
        script = source / "scripts" / f"install_{host}.py"
        if not script.is_file():
            raise ReleaseVerifyError(f"{label} lacks installer for {host}: {script}")
        manifests[host] = _load_host_manifest(source, host)
        if host == "omp":
            _validate_omp_variant_root(source, manifests[host])
    return manifests


def _invoke_installer(
    source: Path,
    host: str,
    home: Path,
    log_handle: TextIO,
    env: dict[str, str],
    command: str,
    *options: str,
    timeout: int = 60,
) -> str:
    script = source / "scripts" / f"install_{host}.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), command, f"--{host}-home", str(home), *options],
        cwd=source,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log_handle.write(f"{source.name} {command} {options} exit={result.returncode}\n{result.stdout}{result.stderr}\n")
    log_handle.flush()
    if result.returncode != 0:
        raise ReleaseVerifyError(f"{host}/{source.name}/{command} failed: {result.stderr}{result.stdout}")
    return result.stdout


def _extract_plan_id(output: str) -> str:
    match = re.search(r"^Plan ID: (\S+)$", output, re.MULTILINE)
    if not match:
        raise ReleaseVerifyError("Installer plan output is missing Plan ID")
    return match.group(1)


def _plan_has_removals(output: str) -> bool:
    return any(re.match(r"^- remove\s+", line) for line in output.splitlines())


def _snapshot_tree(home: Path, entrypoint: str) -> dict[str, tuple]:
    """Capture entrypoint and full skills tree (entry types, bytes, POSIX modes, symlink targets)."""
    result: dict[str, tuple] = {}

    def record(path: Path) -> None:
        rel = path.relative_to(home).as_posix()
        meta = path.lstat()
        mode = stat.S_IMODE(meta.st_mode) if os.name != "nt" else None
        if stat.S_ISLNK(meta.st_mode):
            result[rel] = ("symlink", os.readlink(path))
        elif stat.S_ISDIR(meta.st_mode):
            result[rel] = ("dir", mode)
        elif stat.S_ISREG(meta.st_mode):
            result[rel] = ("file", mode, hashlib.sha256(path.read_bytes()).hexdigest())
        else:
            result[rel] = ("other", stat.S_IFMT(meta.st_mode))

    entry_path = home / entrypoint
    try:
        entry_path.lstat()
    except FileNotFoundError:
        pass
    else:
        record(entry_path)

    skills_dir = home / "skills"
    try:
        skills_meta = skills_dir.lstat()
    except FileNotFoundError:
        return result
    record(skills_dir)
    if stat.S_ISDIR(skills_meta.st_mode) and not stat.S_ISLNK(skills_meta.st_mode):
        for root, dirs, files in os.walk(skills_dir, followlinks=False):
            dirs.sort()
            files.sort()
            root_path = Path(root)
            for name in dirs:
                record(root_path / name)
            for name in files:
                record(root_path / name)
    return result


def _assert_no_transaction_residue(home: Path, host: str, phase: str) -> None:
    if (home / TRANSACTION_NAME).exists() or _is_reparse_point(home / TRANSACTION_NAME):
        raise ReleaseVerifyError(f"{host}: transaction file remained after {phase}")
    for root in (home, home / "skills"):
        if not root.is_dir():
            continue
        for entry in root.iterdir():
            if ".harness-previous" in entry.name:
                raise ReleaseVerifyError(f"{host}: parked directory remained after {phase}: {entry.name}")


def _parse_semver_tuple(version: str) -> tuple[int, int, int] | None:
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def _collect_tree_files(root: Path, ignored_names: set[str], label: str) -> dict[str, bytes]:
    """Collect regular non-ignored files under root, rejecting reparse points and special entries."""
    ignored = IGNORED_TREE_NAMES | ignored_names
    collected: dict[str, bytes] = {}
    for current_name, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        current = Path(current_name)
        kept: list[str] = []
        for name in sorted(directories):
            entry = current / name
            if _is_reparse_point(entry):
                raise ReleaseVerifyError(f"Unsafe symlink/reparse directory in {label}: {entry}")
            if name in ignored:
                continue
            kept.append(name)
        directories[:] = kept
        for name in sorted(filenames):
            entry = current / name
            if _is_reparse_point(entry) or not entry.is_file():
                raise ReleaseVerifyError(f"Unsafe entry in {label}: {entry}")
            if name in ignored or entry.suffix.lower() in IGNORED_TREE_SUFFIXES:
                continue
            collected[entry.relative_to(root).as_posix()] = entry.read_bytes()
    return collected


def _omp_expected_files(source: Path, item: dict, files: dict[str, bytes], ignored: set[str]) -> dict[str, bytes]:
    """Compose OMP replacements independently of the installer, including old-source fallback."""
    variant = source / "src/omp/skills" / Path(item["target"]).name
    base = source / item["source"]
    _assert_no_reparse_points(variant, "OMP variant source")
    if not variant.exists():
        return files
    if not variant.is_dir():
        raise ReleaseVerifyError(f"OMP variant source is not a directory: {variant}")
    for current_name, directories, filenames in os.walk(variant, topdown=True, followlinks=False):
        current = Path(current_name)
        for name in sorted(directories + filenames):
            entry = current / name
            rel = entry.relative_to(variant).as_posix()
            if _is_reparse_point(entry):
                raise ReleaseVerifyError(f"Unsafe OMP variant entry: {entry}")
            if name in IGNORED_TREE_NAMES | ignored or entry.suffix.lower() in IGNORED_TREE_SUFFIXES:
                raise ReleaseVerifyError(f"Ignored name in OMP variant: {entry}")
            if entry.is_dir():
                original = base / rel
                if _is_reparse_point(original) or not original.is_dir():
                    raise ReleaseVerifyError(f"OMP variant directory has no eligible source: {entry}")
                continue
            if not entry.is_file() or rel not in files:
                raise ReleaseVerifyError(f"OMP variant does not replace an eligible source file: {entry}")
            files[rel] = entry.read_bytes()
    return files


def _tree_digest(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for rel in sorted(files):
        encoded = rel.encode("utf-8")
        data = files[rel]
        digest.update(len(encoded).to_bytes(4, "big"))
        digest.update(encoded)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _expected_block_text(begin: str, end: str, body: str) -> str:
    normalized = body.replace("\r\n", "\n").rstrip("\n")
    return "\n".join((begin, normalized, end))


def _extract_delimited_block(text: str, begin: str, end: str, host: str, target: str) -> str:
    begin_pos = text.find(begin)
    end_pos = text.find(end)
    if begin_pos < 0 or end_pos < 0 or end_pos < begin_pos:
        raise ReleaseVerifyError(f"{host}: malformed or missing block {begin} in {target}")
    if text.find(begin, begin_pos + len(begin)) >= 0 or text.find(end, end_pos + len(end)) >= 0:
        raise ReleaseVerifyError(f"{host}: duplicate block markers for {begin} in {target}")
    return text[begin_pos : end_pos + len(end)].replace("\r\n", "\n")


def _assert_installed_payload(home: Path, source: Path, host: str, manifest: dict) -> None:
    state_path = home / STATE_NAME
    if not state_path.is_file() or _is_reparse_point(state_path):
        raise ReleaseVerifyError(f"{host}: installation state file missing after apply")
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReleaseVerifyError(f"{host}: unreadable installation state: {exc}") from exc
    if not isinstance(state, dict):
        raise ReleaseVerifyError(f"{host}: installation state is not a JSON object")

    expected_version = manifest["harness_version"]
    if state.get("harness_version") != expected_version:
        raise ReleaseVerifyError(
            f"{host}: state harness_version {state.get('harness_version')!r} != {expected_version!r}"
        )
    parsed_version = _parse_semver_tuple(expected_version)
    if parsed_version is not None and parsed_version >= (0, 11, 5):
        if state.get("platform") != host:
            raise ReleaseVerifyError(f"{host}: state platform {state.get('platform')!r} != {host!r}")
    elif "platform" in state and state["platform"] != host:
        raise ReleaseVerifyError(f"{host}: state platform {state.get('platform')!r} != {host!r}")

    # Source entries omitted when copying into target home:
    # - OMP/AGY/Pi ignore manifest.ignored_source_names (both source and installed tree).
    # - Claude omits Codex's `agents/` descriptors from source, while installed dirs have no ignored names.
    preserved_names = set(manifest.get("ignored_source_names") or ())
    source_ignored = preserved_names | ({"agents"} if host == "claude" else set())
    target_ignored = preserved_names

    state_dirs = state.get("directories")
    if not isinstance(state_dirs, dict):
        raise ReleaseVerifyError(f"{host}: state is missing directories map")
    expected_dir_targets = {item["target"] for item in manifest.get("managed_directories", [])}
    if set(state_dirs) != expected_dir_targets:
        missing = sorted(expected_dir_targets - set(state_dirs))
        extra = sorted(set(state_dirs) - expected_dir_targets)
        raise ReleaseVerifyError(f"{host}: state directories mismatch (missing={missing[:5]}, extra={extra[:5]})")

    for item in manifest.get("managed_directories", []):
        src_dir = source / item["source"]
        dst_dir = home / item["target"]
        if not dst_dir.is_dir() or _is_reparse_point(dst_dir):
            raise ReleaseVerifyError(f"{host}: missing managed directory {item['target']}")
        expected_files = _collect_tree_files(src_dir, source_ignored, f"{host} source {item['source']}")
        if host == "omp":
            expected_files = _omp_expected_files(source, item, expected_files, source_ignored)
        actual_files = _collect_tree_files(dst_dir, target_ignored, f"{host} installed {item['target']}")
        if set(actual_files) != set(expected_files):
            missing_files = sorted(set(expected_files) - set(actual_files))
            extra_files = sorted(set(actual_files) - set(expected_files))
            raise ReleaseVerifyError(
                f"{host}: file inventory mismatch in {item['target']} "
                f"(missing={missing_files[:5]}, extra={extra_files[:5]})"
            )
        for rel, expected_bytes in expected_files.items():
            if actual_files[rel] != expected_bytes:
                raise ReleaseVerifyError(f"{host}: content mismatch in {item['target']}/{rel}")
        expected_digest = _tree_digest(expected_files)
        if state_dirs.get(item["target"]) != expected_digest:
            raise ReleaseVerifyError(f"{host}: state digest mismatch for {item['target']}")

    state_blocks = state.get("blocks")
    if not isinstance(state_blocks, dict):
        raise ReleaseVerifyError(f"{host}: state is missing blocks map")
    expected_block_keys = {f"{item['target']}::{item['begin']}" for item in manifest.get("managed_blocks", [])}
    if set(state_blocks) != expected_block_keys:
        raise ReleaseVerifyError(f"{host}: state blocks mismatch")
    for item in manifest.get("managed_blocks", []):
        target_path = home / item["target"]
        if not target_path.is_file() or _is_reparse_point(target_path):
            raise ReleaseVerifyError(f"{host}: missing managed block target {item['target']}")
        installed_text = target_path.read_bytes().decode("utf-8")
        expected_block = _expected_block_text(
            item["begin"], item["end"], (source / item["source"]).read_bytes().decode("utf-8")
        )
        actual_block = _extract_delimited_block(installed_text, item["begin"], item["end"], host, item["target"])
        if actual_block != expected_block:
            raise ReleaseVerifyError(f"{host}: delimited block mismatch for {item['begin']} in {item['target']}")
        block_key = f"{item['target']}::{item['begin']}"
        expected_block_digest = hashlib.sha256(expected_block.encode("utf-8")).hexdigest()
        if state_blocks.get(block_key) != expected_block_digest:
            raise ReleaseVerifyError(f"{host}: state block digest mismatch for {block_key}")

    for item in manifest.get("managed_files", []):
        src_file = source / item["source"]
        dst_file = home / item["target"]
        if not dst_file.is_file() or _is_reparse_point(dst_file) or dst_file.read_bytes() != src_file.read_bytes():
            raise ReleaseVerifyError(f"{host}: missing or altered managed file {item['target']}")


def verify_installers(
    source: Path,
    work_dir: Path,
    *,
    previous_source: Path | None = None,
    hosts: tuple[str, ...] = HOSTS,
    timeout: int = 60,
) -> list[dict]:
    """Run isolated CLI plan/apply/repeat/rollback roundtrips across selected hosts."""
    if not hosts:
        raise ReleaseVerifyError("At least one host must be selected")
    source_dir = _resolve_existing_source(source, "candidate source")
    current_manifests = _preflight_source(source_dir, hosts, "Candidate source")

    previous_dir: Path | None = None
    previous_manifests: dict[str, dict] | None = None
    if previous_source is not None:
        previous_dir = _resolve_existing_source(previous_source, "previous source")
        previous_manifests = _preflight_source(previous_dir, hosts, "Previous source")

    run_root = _reserve_exclusive_directory(work_dir, "work directory")
    homes_root = run_root / "homes"
    tmp_root = run_root / "tmp"
    homes_root.mkdir(mode=0o700) if os.name != "nt" else homes_root.mkdir()
    tmp_root.mkdir(mode=0o700) if os.name != "nt" else tmp_root.mkdir()

    env = dict(os.environ)
    env["TMPDIR"] = str(tmp_root)
    env["TEMP"] = str(tmp_root)
    env["TMP"] = str(tmp_root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"

    results = []
    for host in hosts:
        manifest = current_manifests[host]
        current_version = manifest["harness_version"]
        previous_version = previous_manifests[host]["harness_version"] if previous_manifests is not None else None

        home = homes_root / host
        home.mkdir()
        log_path = run_root / f"{host}-installer.log"

        entrypoint = "CLAUDE.md" if host == "claude" else "AGENTS.md"
        rules = home / entrypoint
        rules.write_bytes(b"User instruction sentinel.\n")
        if os.name != "nt":
            rules.chmod(0o640)
        native = home / "skills" / "handoff" / "SKILL.md"
        native.parent.mkdir(parents=True)
        native.write_bytes(b"Native provider sentinel.\n")

        with log_path.open("x", encoding="utf-8") as log_handle:
            if previous_dir is not None and previous_manifests is not None:
                old_plan = _invoke_installer(previous_dir, host, home, log_handle, env, "plan", timeout=timeout)
                if f"Harness version: {previous_version}" not in old_plan:
                    raise ReleaseVerifyError(f"{host}: unexpected previous plan version (expected {previous_version})")
                _invoke_installer(
                    previous_dir, host, home, log_handle, env, "apply",
                    "--expected-plan", _extract_plan_id(old_plan), timeout=timeout,
                )
                _assert_no_transaction_residue(home, host, "previous apply")
                if os.name != "nt":
                    rules.chmod(0o640)
                old_state: bytes | None = (home / STATE_NAME).read_bytes()
            else:
                old_state = None
            old_files = _snapshot_tree(home, entrypoint)

            plan = _invoke_installer(source_dir, host, home, log_handle, env, "plan", timeout=timeout)
            if f"Harness version: {current_version}" not in plan:
                raise ReleaseVerifyError(f"{host}: unexpected candidate plan version (expected {current_version})")
            apply_args = ["--expected-plan", _extract_plan_id(plan)]
            if _plan_has_removals(plan):
                apply_args.append("--allow-removals")
            _invoke_installer(source_dir, host, home, log_handle, env, "apply", *apply_args, timeout=timeout)

            if b"User instruction sentinel." not in rules.read_bytes():
                raise ReleaseVerifyError(f"{host}: user entrypoint sentinel lost after apply")
            if os.name != "nt" and stat.S_IMODE(rules.stat().st_mode) != 0o640:
                raise ReleaseVerifyError(f"{host}: entrypoint POSIX mode changed after apply")
            if native.read_bytes() != b"Native provider sentinel.\n":
                raise ReleaseVerifyError(f"{host}: unmanaged native skill modified after apply")
            _assert_installed_payload(home, source_dir, host, manifest)
            _assert_no_transaction_residue(home, host, "apply")

            new_state = (home / STATE_NAME).read_bytes()
            new_files = _snapshot_tree(home, entrypoint)

            repeated = _invoke_installer(source_dir, host, home, log_handle, env, "plan", timeout=timeout)
            action_lines = [line for line in repeated.splitlines() if line.startswith("- ")]
            if not action_lines or not all(line.startswith("- unchanged ") for line in action_lines):
                raise ReleaseVerifyError(f"{host}: repeat plan was not completely unchanged")
            _invoke_installer(
                source_dir, host, home, log_handle, env, "apply",
                "--expected-plan", _extract_plan_id(repeated), timeout=timeout,
            )
            _assert_no_transaction_residue(home, host, "repeat apply")
            if new_state != (home / STATE_NAME).read_bytes() or new_files != _snapshot_tree(home, entrypoint):
                raise ReleaseVerifyError(f"{host}: repeat apply mutated state or installed files")

            _invoke_installer(source_dir, host, home, log_handle, env, "rollback", timeout=timeout)
            _assert_no_transaction_residue(home, host, "rollback")
            state_path = home / STATE_NAME
            if old_state is None:
                if state_path.exists() or _is_reparse_point(state_path):
                    raise ReleaseVerifyError(f"{host}: state file remained after fresh rollback")
            elif not state_path.is_file() or _is_reparse_point(state_path) or state_path.read_bytes() != old_state:
                raise ReleaseVerifyError(f"{host}: rollback did not restore previous state bytes")
            if _snapshot_tree(home, entrypoint) != old_files:
                raise ReleaseVerifyError(f"{host}: rollback did not restore exact file tree, bytes, and modes")

        results.append({
            "host": host,
            "mode": "upgrade" if previous_dir is not None else "fresh",
            "from_version": previous_version,
            "to_version": current_version,
            "log": str(log_path),
        })
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    archives_parser = subparsers.add_parser("archives", help="Verify tar.gz/zip release archives against a Git revision")
    archives_parser.add_argument("--repo", type=Path, default=ROOT)
    archives_parser.add_argument("--revision", required=True)
    archives_parser.add_argument("--tar", type=Path)
    archives_parser.add_argument("--zip", type=Path)
    archives_parser.add_argument("--strip-components", type=int, default=1)
    archives_parser.add_argument("--extract-to", type=Path)

    installers_parser = subparsers.add_parser("installers", help="Run isolated CLI installer roundtrips")
    installers_parser.add_argument("--source", type=Path, required=True)
    installers_parser.add_argument("--previous-source", type=Path)
    installers_parser.add_argument("--work-dir", type=Path, required=True)
    installers_parser.add_argument("--hosts", default=",".join(HOSTS))
    installers_parser.add_argument("--timeout", type=int, default=60)

    args = parser.parse_args(argv)
    try:
        if args.command == "archives":
            if args.tar is None and args.zip is None:
                raise ReleaseVerifyError("Specify at least one of --tar or --zip")
            if args.extract_to is not None and args.tar is None:
                raise ReleaseVerifyError("--extract-to requires --tar")
            commit = resolve_commit(args.repo, args.revision)
            expected = expected_tree(args.repo, commit)
            summaries = []
            # Verify ZIP before extracting TAR so a failing ZIP leaves no extracted tree behind.
            zip_summary = None
            if args.zip is not None:
                zip_summary = verify_archive(
                    args.zip, expected, kind="zip",
                    strip_components=args.strip_components,
                )
            if args.tar is not None:
                summaries.append(verify_archive(
                    args.tar, expected, kind="tar",
                    strip_components=args.strip_components, extract_to=args.extract_to,
                ))
            if zip_summary is not None:
                summaries.append(zip_summary)
            print(json.dumps({
                "status": "pass",
                "revision": args.revision,
                "commit": commit,
                "archives": summaries,
            }, indent=2))
            return 0

        selected_hosts = tuple(item.strip() for item in args.hosts.split(",") if item.strip())
        if not selected_hosts:
            raise ReleaseVerifyError("At least one host must be selected")
        results = verify_installers(
            args.source, args.work_dir,
            previous_source=args.previous_source, hosts=selected_hosts, timeout=args.timeout,
        )
        print(json.dumps({"status": "pass", "results": results}, indent=2))
        return 0
    except ReleaseVerifyError as exc:
        print(f"Release verification failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
