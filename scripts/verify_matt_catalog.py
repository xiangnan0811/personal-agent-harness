#!/usr/bin/env python3
"""Verify retained upstream assets and local source notices."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = Path("work-governance/references/matt-skills")


def original_bytes(text: str) -> bytes:
    # Undo the installed Markdown filename change before checking the recorded blob.
    return re.sub(r"(\]\([^\)\n]*)METHOD\.md(?=[)#])", r"\1SKILL.md", text).encode("utf-8")


def validate_snapshot(snapshot: Path) -> dict:
    catalog = json.loads((snapshot / "catalog.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{40}", catalog["commit"]), "Invalid upstream commit"
    assert catalog["repository"] == "https://github.com/mattpocock/skills"
    paths, sources = set(), set()
    for item in catalog["files"]:
        relative = PurePosixPath(item["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        assert item["path"] == re.sub(r"/SKILL\.md$", "/METHOD.md", item["upstream"])
        assert item["path"] not in paths and item["upstream"] not in sources
        paths.add(item["path"])
        sources.add(item["upstream"])
        path = snapshot / relative
        assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), path
        # read_bytes preserves CRLF drift; no silent normalization before hashing.
        data = original_bytes(path.read_bytes().decode("utf-8"))
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if item["path"] == "skills/engineering/wizard/template.sh":
            assert re.fullmatch(r"[0-9a-f]{40}", item["upstream_blob"]), "Missing Wizard provenance"
        assert digest == item["blob"], f"Retained content drift: {item['path']}"
    actual = {p.relative_to(snapshot).as_posix() for p in snapshot.rglob("*") if p.is_file()}
    assert actual == paths | {"catalog.json"}, "Snapshot inventory drift"
    assert "LICENSE" in paths, "Missing upstream license"
    assert not list(snapshot.rglob("SKILL.md")), "Nested unadapted skill discovery"
    validate_links(snapshot)
    return catalog


def validate_links(snapshot: Path) -> None:
    """Upstream references may return to their parent; examples are not dependencies."""
    for path in snapshot.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"(?ms)^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*$", "", text)
        # Remove code spans only outside link labels/targets. Example paths inside
        # backticks are output templates, not files shipped with a skill.
        text = re.sub(r"`[^`\n]*`", "", text)
        for link in re.findall(r"\]\(([^)]+)\)", text):
            parsed = urlsplit(link)
            if parsed.scheme in {"http", "https"} or not parsed.path:
                continue
            target = (path.parent / parsed.path).resolve()
            assert target.is_relative_to(snapshot.resolve()) and target.is_file(), f"{path}: {link}"


def validate_repository(root: Path = ROOT) -> dict:
    skills_root = root / "src/codex/skills"
    catalog = validate_snapshot(skills_root / SNAPSHOT)
    notices = (skills_root / SNAPSHOT.parent / "upstream-notices.md").read_text(encoding="utf-8")
    assert f"{catalog['repository']}/tree/{catalog['commit']}" in notices, "Matt source is missing"
    assert re.search(r"https://github\.com/cursor/plugins/tree/[0-9a-f]{40}/pstack\)", notices), "pstack source is missing"
    assert "Copyright (c) 2026 Matt Pocock" in notices and "Copyright (c) 2026 Lauren Tan" in notices
    assert "Permission is hereby granted" in notices, "Missing upstream license terms"
    return catalog


if __name__ == "__main__":
    result = validate_repository()
    print(f"Upstream resources: {len(result['files'])} retained files verified")
