#!/usr/bin/env python3
"""Verify the offline Matt snapshot, complete entrypoint coverage and resources."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = Path("work-governance/references/matt-skills")


def installed_path(upstream: str) -> str:
    return re.sub(r"/agents/openai\.yaml$", "/UPSTREAM-OPENAI.yaml",
                  re.sub(r"/SKILL\.md$", "/METHOD.md", upstream))


def original_bytes(text: str) -> bytes:
    # The import changes Markdown links only, not prose or executable templates.
    return re.sub(r"(\]\([^\)\n]*)METHOD\.md(?=[)#])", r"\1SKILL.md", text).encode("utf-8")


def validate_snapshot(snapshot: Path) -> dict:
    catalog = json.loads((snapshot / "catalog.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{40}", catalog["commit"]), "Invalid upstream commit"
    assert catalog["repository"] == "https://github.com/mattpocock/skills"
    paths, sources = set(), set()
    for item in catalog["files"]:
        relative = PurePosixPath(item["path"])
        assert not relative.is_absolute() and ".." not in relative.parts
        assert item["path"] == installed_path(item["upstream"])
        assert item["path"] not in paths and item["upstream"] not in sources
        paths.add(item["path"])
        sources.add(item["upstream"])
        path = snapshot / relative
        assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), path
        # read_bytes preserves CRLF drift; no silent normalization before hashing.
        data = original_bytes(path.read_bytes().decode("utf-8"))
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert digest == item["blob"], f"Upstream content drift: {item['path']}"
    actual = {p.relative_to(snapshot).as_posix() for p in snapshot.rglob("*") if p.is_file()}
    assert actual == paths | {"catalog.json"}, "Snapshot inventory drift"
    assert "LICENSE" in paths, "Missing upstream license"
    methods = {p for p in sources if p.endswith("/SKILL.md")}
    mapped = set()
    names, entrypoints = set(), set()
    for skill in catalog["skills"]:
        source = f"skills/{skill['group']}/{skill['name']}/SKILL.md"
        assert source in methods and source not in mapped
        mapped.add(source)
        assert skill["method"] == installed_path(source)
        assert skill["name"] not in names and skill["entrypoint"] not in entrypoints
        names.add(skill["name"])
        entrypoints.add(skill["entrypoint"])
        assert skill["entrypoint"] == {"implement": "matt-implement", "handoff": "matt-handoff"}.get(
            skill["name"], skill["name"])
    assert methods == mapped, "An upstream skill lacks an entrypoint"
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
    manifest = json.loads((root / "harness/manifest.json").read_text(encoding="utf-8"))
    available = {item["target"] for item in manifest["managed_directories"]}
    for skill in catalog["skills"]:
        name = skill["entrypoint"]
        assert f"skills/{name}" in available, f"Not delivered: {name}"
        entry = (skills_root / name / "SKILL.md").read_text(encoding="utf-8")
        assert f"matt-skills/{skill['method']}" in entry, f"Unreachable method: {name}"
        assert "matt-compatibility.md" in entry, f"Missing adaptation: {name}"
    return catalog


if __name__ == "__main__":
    result = validate_repository()
    print(f"Matt catalog: {len(result['skills'])} skills, {len(result['files'])} pinned files verified")
