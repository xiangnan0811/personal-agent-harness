#!/usr/bin/env python3
"""Preview or explicitly associate a moved project's existing private records."""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def link(kind: str, project: Path, previous: str, *, state_root: Path | None = None,
         apply: bool = False, expected_key: str | None = None,
         source_base: str | None = None) -> dict:
    skills = Path(__file__).resolve().parents[2]
    paths = {"memory": "project-memory/scripts/project_memory.py",
             "work-state": "work-governance/scripts/private_work_state.py",
             "adapter": "project-adapter/scripts/project_adapter.py"}
    module = load("linked_store", skills / paths[kind])
    links = load("identity_links", Path(__file__).with_name("identity_links.py"))
    default_work = state_root is None and kind == "work-state"
    if state_root is None:
        state_root = module.prepare_default_store(project, read_only=True) if default_work else module.default_state_root()
    root = module.validate_state_root(state_root, project)
    if not re.fullmatch(r"[a-f0-9]{24}", previous):
        raise ValueError("Invalid previous project key")
    if kind == "adapter":
        key = module.link_destination_key(project)
    else:
        key = module.project_key(project, root)

    def validate():
        old = links.resolve(root, previous)
        if links.resolve(root, key) != key or old == key:
            raise ValueError("Project already associated; refusing to replace its identity")
        if kind == "memory":
            occupied = module._load_index(root, key) is not None
            source = module._load_index(root, old)
            if source is not None:
                migrated = module._index_with_repo_sources(
                    project, source, old, default_source_base=source_base
                )
                for entry in migrated["entries"]:
                    module._resolve_indexed_source(
                        project,
                        entry["source"],
                        must_exist=True,
                        source_base="repo",
                    )
        elif kind == "adapter":
            git_root = module.inspect_workspace(project).git_root
            occupied = module._read_profile(module._record_path(root, key), git_root, key) is not None
            source = module._read_profile(module._record_path(root, old), git_root, old)
        else:
            records = module.list_records(root, persist=False)
            occupied = any(r["project_key"] == key for r in records)
            source = [r for r in records if r["project_key"] == old]
        if occupied or not source:
            raise ValueError("Destination has records or previous identity has no records; no automatic merge")
        return old

    old = validate()
    if apply:
        if expected_key != key:
            raise ValueError("Identity changed or --expected-key missing; inspect a new preview")
        if default_work:
            root = module.prepare_default_store(project)
            if module.project_key(project, root) != key:
                raise ValueError("Identity changed during migration; inspect a new preview")
        with module.state_lock(root):
            old = validate()
            if kind == "memory":
                module.persist_repo_sources(
                    root, project, old, default_source_base=source_base
                )
            links.add_link(root, key, old)
    return {"outcome": "linked" if apply else "preview", "project_key": key, "previous_key": old,
            "kind": kind, "records_moved": False}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("memory", "work-state", "adapter"), required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--previous-key", required=True)
    parser.add_argument("--state-root", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expected-key")
    parser.add_argument("--source-base", choices=("repo", "workspace"))
    args = parser.parse_args(argv)
    try:
        result = link(args.kind, args.project, args.previous_key, state_root=args.state_root,
                      apply=args.apply, expected_key=args.expected_key, source_base=args.source_base)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
