#!/usr/bin/env python3
"""Keep the platform manifests' managed skill directories in one place.

`harness/manifest.json` (Codex) owns the canonical skill list. Grok, OMP, and
AGY install the same generic skills and only differ in their extra entry
surfaces (`managed_files` for Grok, `managed_blocks` for OMP and AGY). Their
`managed_directories` must therefore stay identical to the Codex list.

Add or remove a skill in the Codex manifest, then run `--write` to propagate it,
or `--check` to fail a gate when the platform copies have drifted.

This is a source-maintenance helper, not an installer option.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CANONICAL_PLATFORM = "codex"
FOLLOWER_PLATFORMS = ("grok", "omp", "agy")
MANIFEST_RELATIVE = {
    "codex": "harness/manifest.json",
    "grok": "harness/grok-manifest.json",
    "omp": "harness/omp-manifest.json",
    "agy": "harness/agy-manifest.json",
}


class SyncError(Exception):
    pass


def manifest_path(root: Path, platform: str) -> Path:
    return root / MANIFEST_RELATIVE[platform]


def load_manifest(root: Path, platform: str) -> dict:
    path = manifest_path(root, platform)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SyncError(f"Manifest is missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SyncError(f"Manifest is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SyncError(f"Manifest is not an object: {path}")
    return data


def directory_pairs(data: dict, platform: str) -> list[tuple]:
    entries = data.get("managed_directories")
    if not isinstance(entries, list):
        raise SyncError(f"{platform} manifest has no managed_directories list")
    pairs = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise SyncError(f"{platform} manifest has a non-object directory entry")
        pairs.append((entry.get("source"), entry.get("target")))
    return pairs


def canonical_pairs(root: Path = ROOT) -> list[tuple]:
    return directory_pairs(load_manifest(root, CANONICAL_PLATFORM), CANONICAL_PLATFORM)


def describe_drift(actual: list[tuple], canonical: list[tuple]) -> list[str]:
    problems = []
    for source, target in canonical:
        if (source, target) not in actual:
            problems.append(f"missing managed directory {target} (from {source})")
    for source, target in actual:
        if (source, target) not in canonical:
            problems.append(f"unexpected managed directory {target} (from {source})")
    if not problems and actual != canonical:
        problems.append("same managed directories in a different order")
    return problems


def compare(root: Path = ROOT) -> dict[str, list[str]]:
    canonical = canonical_pairs(root)
    drift = {}
    for platform in FOLLOWER_PLATFORMS:
        actual = directory_pairs(load_manifest(root, platform), platform)
        problems = describe_drift(actual, canonical)
        if problems:
            drift[platform] = problems
    return drift


def write(root: Path = ROOT) -> list[str]:
    canonical_entries = load_manifest(root, CANONICAL_PLATFORM).get("managed_directories")
    if not isinstance(canonical_entries, list):
        raise SyncError("Codex manifest has no managed_directories list")
    changed = []
    for platform in FOLLOWER_PLATFORMS:
        path = manifest_path(root, platform)
        data = load_manifest(root, platform)
        if data.get("managed_directories") == canonical_entries:
            continue
        data["managed_directories"] = json.loads(json.dumps(canonical_entries))
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        changed.append(platform)
    return changed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="Report drift and exit non-zero (default)")
    mode.add_argument("--write", action="store_true",
                      help="Rewrite follower manifests from the Codex list")
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="Repository root containing harness/")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.write:
            changed = write(args.root)
            if changed:
                print(f"Updated managed_directories in: {', '.join(changed)}")
            else:
                print("Manifests already synchronized.")
            return 0
        drift = compare(args.root)
        if drift:
            for platform, problems in drift.items():
                for problem in problems:
                    print(f"{platform}: {problem}", file=sys.stderr)
            print("Manifest drift detected; run scripts/sync_manifests.py --write", file=sys.stderr)
            return 1
        print("Manifests synchronized.")
        return 0
    except SyncError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
