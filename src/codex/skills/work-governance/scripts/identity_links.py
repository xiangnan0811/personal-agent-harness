"""Bounded local identity aliases; no project paths or remote URLs are stored."""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from pathlib import Path

MAX_LINKS = 200
MAX_BYTES = 32 * 1024


def _safe(path: Path) -> None:
    for part in (path, *path.parents):
        if not part.exists() and not part.is_symlink():
            continue
        metadata = part.lstat()
        if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
            raise ValueError("Identity links cannot traverse a link")


def read_links(root: Path) -> dict[str, str]:
    path = root / "identity-links.json"
    _safe(path)
    if not path.exists():
        return {}
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Invalid identity link file")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or len(value) > MAX_LINKS:
        raise ValueError("Invalid identity links")
    for key, target in value.items():
        if not all(isinstance(v, str) and re.fullmatch(r"[a-f0-9]{24}", v) for v in (key, target)):
            raise ValueError("Invalid identity key")
        if target in value:
            raise ValueError("Identity link chains and cycles are not allowed")
    return value


def resolve(root: Path, key: str) -> str:
    return read_links(root).get(key, key)


def add_link(root: Path, key: str, previous: str) -> None:
    """Caller holds the store lock and validates that records cannot be hidden."""
    links = read_links(root)
    if not all(re.fullmatch(r"[a-f0-9]{24}", v) for v in (key, previous)):
        raise ValueError("Invalid identity key")
    previous = links.get(previous, previous)
    if key == previous or key in links or key in links.values() or len(links) >= MAX_LINKS:
        raise ValueError("Identity already linked, conflicting, or link limit reached")
    links[key] = previous
    data = json.dumps(links, sort_keys=True).encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("Identity links exceed size limit")
    path = root / "identity-links.json"
    _safe(path)
    descriptor, name = tempfile.mkstemp(prefix=".identity-", dir=root)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
