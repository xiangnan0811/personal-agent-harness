#!/usr/bin/env python3
"""Read-only source/history privacy preflight, with redacted findings."""
from __future__ import annotations

import argparse
import json
import re
import stat
import subprocess
from pathlib import Path


PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    # Interpolated API routes such as /users/${id} contain no personal username.
    "personal_path": re.compile(r"(?:[A-Z]:[\\/]Users[\\/][^\s\"'<>]+|/(?:home|Users)/(?!\$\{)[^\s\"'<>]+)", re.I),
    "credential": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-)[A-Za-z0-9_-]{20,}"),
    "credential_assignment": re.compile(r'''(?i)\b(?:api[_-]?key|password|access[_-]?token)\s*[=:]\s*["'][^"'\s]{8,}["']'''),
}
FIXTURE_EMAIL = re.compile(r"^[A-Z0-9._%+-]+@(?:example\.invalid|example\.com|example\.org)$", re.I)


def _keep_finding(kind: str, line: str) -> bool:
    if kind != "email":
        return True
    matches = PATTERNS["email"].findall(line)
    return any(not FIXTURE_EMAIL.fullmatch(item) for item in matches)


def inspect_text(text: str, deny_terms=(), *, ignore_fixture_emails: bool = False) -> list[tuple[int, str]]:
    result = []
    for number, line in enumerate(text.splitlines(), 1):
        result.extend(
            (number, kind)
            for kind, pattern in PATTERNS.items()
            if pattern.search(line) and (not ignore_fixture_emails or _keep_finding(kind, line))
        )
        if any(term.casefold() in line.casefold() for term in deny_terms if term):
            result.append((number, "private_term"))
    return result


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)


def is_linked(root: Path, path: Path) -> bool:
    for item in (path, *path.parents):
        if item == root:
            break
        try:
            metadata = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
            return True
    return False


def check(root: Path, revision: str | None = None, deny_terms=(), allowed_authors=()) -> list[dict]:
    root = root.resolve()
    findings = []
    if revision is None:
        paths = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")
        for raw in sorted(set(paths) - {b""}):
            relative = raw.decode("utf-8")
            path = root / relative
            findings.extend({"path": relative, "category": "filename_" + kind}
                            for _, kind in inspect_text(relative, deny_terms, ignore_fixture_emails=True))
            if is_linked(root, path):
                findings.append({"path": relative, "category": "symlink_review"})
                continue
            if not path.exists():
                continue
            data = path.read_bytes()
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                findings.append({"path": relative, "category": "binary_or_encoding_review"})
                continue
            findings.extend({"path": relative, "line": line, "category": kind}
                            for line, kind in inspect_text(text, deny_terms, ignore_fixture_emails=True))
    else:
        oid = git(root, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
        commits = git(root, "rev-list", oid).decode().splitlines()
        seen = set()
        for commit in commits:
            identities = git(root, "show", "-s", "--format=%an <%ae>%n%cn <%ce>", commit).decode().splitlines()
            if any(identity not in allowed_authors for identity in identities):
                findings.append({"commit": commit[:12], "category": "unapproved_commit_identity"})
            message = git(root, "show", "-s", "--format=%B", commit).decode("utf-8", errors="replace")
            findings.extend({"commit": commit[:12], "line": line, "category": kind}
                            for line, kind in inspect_text(message, deny_terms, ignore_fixture_emails=True))
            for entry in git(root, "ls-tree", "-rz", commit).split(b"\0"):
                if not entry:
                    continue
                meta, path = entry.split(b"\t", 1)
                findings.extend({"path": path.decode(), "category": "filename_" + category}
                                for _, category in inspect_text(path.decode(), deny_terms, ignore_fixture_emails=True))
                mode, kind, blob = meta.split()
                if kind != b"blob" or mode == b"120000":
                    findings.append({"path": path.decode(), "category": "external_content_review"})
                    continue
                if blob in seen:
                    continue
                seen.add(blob)
                try:
                    text = git(root, "cat-file", "blob", blob.decode()).decode("utf-8-sig")
                except UnicodeDecodeError:
                    findings.append({"path": path.decode(), "category": "binary_or_encoding_review"})
                    continue
                findings.extend({"commit": commit[:12], "path": path.decode(), "line": line, "category": category}
                                for line, category in inspect_text(text, deny_terms, ignore_fixture_emails=True))
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--revision")
    parser.add_argument("--deny-term", action="append", default=[])
    parser.add_argument("--allowed-author", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        findings = check(args.repo, args.revision, args.deny_term, args.allowed_author)
    except (OSError, ValueError, subprocess.CalledProcessError):
        print(json.dumps({"status": "error", "message": "Unable to complete public preflight"}))
        return 2
    print(json.dumps({"status": "needs_review" if findings else "pass", "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
