"""Repository and workspace identity. Remote identifies a repo, not a product."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import sys
import re
import stat
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator


GitText = Callable[..., str | None]


class IdentityError(RuntimeError):
    """Raised when repository or workspace identity cannot be established safely."""


@dataclass(frozen=True)
class WorkspaceIdentity:
    repo_key: str
    identity_kind: str
    git_root: Path
    workspace_rel: str
    workspace_key: str
    legacy_cwd_key: str
    legacy_root_key: str
    remote_key: str | None
    root_commit_key: str | None


def _lexical_absolute(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path.expanduser())))


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


_GIT_ISOLATION_UNSET = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_PREFIX",
    "GIT_NAMESPACE",
    "GIT_LITERAL_PATHSPECS",
    "GIT_GLOB_PATHSPECS",
    "GIT_NOGLOB_PATHSPECS",
    "GIT_ICASE_PATHSPECS",
)


def _isolated_git_env() -> dict[str, str]:
    env = os.environ.copy()
    for name in _GIT_ISOLATION_UNSET:
        env.pop(name, None)
    return env


def git_text(project: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            timeout=5,
            check=False,
            env=_isolated_git_env(),
        )
    except (FileNotFoundError, OSError, subprocess.SubprocessError, UnicodeError):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def _assert_directory_path(path: Path) -> Path:
    """Reject lexical links/non-directories and return the nearest existing directory."""
    absolute = _lexical_absolute(path)
    existing = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        candidate = existing / part
        try:
            metadata = candidate.lstat()
        except FileNotFoundError:
            break
        except OSError as exc:
            raise IdentityError(f"Cannot inspect directory path: {candidate}") from exc
        attributes = getattr(metadata, "st_file_attributes", 0)
        if stat.S_ISLNK(metadata.st_mode) or (
            attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise IdentityError(f"Refusing reparse-point directory path: {candidate}")
        if not stat.S_ISDIR(metadata.st_mode):
            raise IdentityError(f"Non-directory component in directory path: {candidate}")
        existing = candidate
    return existing


def git_toplevel(path: Path) -> Path | None:
    current = _assert_directory_path(path)
    for candidate in (current, *current.parents):
        marker = candidate / ".git"
        try:
            metadata = marker.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise IdentityError(f"Cannot inspect Git metadata: {marker}") from exc
        attributes = getattr(metadata, "st_file_attributes", 0)
        if stat.S_ISLNK(metadata.st_mode) or (
            attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise IdentityError(f"Refusing reparse-point Git metadata: {marker}")
        if not (stat.S_ISDIR(metadata.st_mode) or stat.S_ISREG(metadata.st_mode)):
            raise IdentityError(f"Invalid Git metadata: {marker}")
        return candidate
    return None


def _git_result(project: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(project), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            timeout=5,
            check=False,
            env=_isolated_git_env(),
        )
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise IdentityError(f"Cannot establish Git storage safety: {project}") from exc


def assert_ignored_untracked(root: Path) -> None:
    """Prove an in-worktree directory boundary is ignored and has no indexed entries.

    This is a nonmutating preflight, not a race-proof filesystem boundary.
    The nearest lexical Git marker wins, including malformed nested metadata.
    """
    _assert_ignored_path(_lexical_absolute(root), directory=True)


def assert_ignored_file(path: Path) -> None:
    """Check the exact file name before creation, including in nested worktrees."""
    absolute = _lexical_absolute(path)
    try:
        metadata = absolute.lstat()
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise IdentityError(f"Cannot inspect private file: {absolute}") from exc
    else:
        if not stat.S_ISREG(metadata.st_mode) or (
            getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise IdentityError(f"Private storage is not a normal file: {absolute}")
    _assert_ignored_path(absolute, directory=False)


def _assert_ignored_path(absolute: Path, *, directory: bool) -> None:
    existing = _assert_directory_path(absolute if directory else absolute.parent)
    containing = git_toplevel(existing)
    if containing is None:
        return
    probe = _git_result(existing, "rev-parse", "--show-toplevel")
    if probe.returncode != 0 or not probe.stdout.strip():
        raise IdentityError("Git repository metadata exists but its worktree cannot be established")
    discovered = _lexical_absolute(Path(probe.stdout.strip()))
    if discovered != containing:
        raise IdentityError("Git worktree does not match the nearest repository metadata")
    if absolute == containing or ".git" in absolute.relative_to(containing).parts:
        raise IdentityError("Private storage must not be the checkout root or Git metadata")
    relative = absolute.relative_to(containing).as_posix()
    target = relative + "/" if directory else relative
    if target.startswith(":"):
        target = "./" + target
    # Non-verbose output excludes negated matches. A matching rule alone is insufficient.
    ignored = _git_result(containing, "check-ignore", "--no-index", "--", target)
    if ignored.returncode == 1 or (ignored.returncode == 0 and not ignored.stdout):
        kind = "directory" if directory else "file"
        raise IdentityError(f"Private storage {kind} must be ignored by its Git worktree: {absolute}")
    if ignored.returncode != 0:
        raise IdentityError(f"Cannot check Git ignore rules for private storage: {absolute}")
    indexed = _git_result(containing, "ls-files", "-z", "--", f":(literal){relative}")
    if indexed.returncode != 0:
        raise IdentityError(f"Cannot check Git index for private storage: {absolute}")
    if indexed.stdout:
        raise IdentityError(f"Private storage contains tracked Git entries: {absolute}")


def _hash_key(*parts: str) -> str:
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:24]


def _legacy_path_key(path: Path) -> str:
    normalized = os.path.normcase(str(_resolved(path))).replace("\\", "/")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def repo_key_from_basis(kind: str, basis: str) -> str:
    return _hash_key(kind, basis)


def workspace_key_for(repo_key: str, git_root: Path, workspace_rel: str) -> str:
    checkout_digest = hashlib.sha256(
        os.path.normcase(str(_resolved(git_root))).replace("\\", "/").encode("utf-8")
    ).hexdigest()[:16]
    relative = "" if workspace_rel in {".", ""} else workspace_rel
    return _hash_key(repo_key, checkout_digest, relative)


def inspect_workspace(
    project: Path,
    *,
    explicit_id: str | None = None,
    git_text_fn: GitText | None = None,
) -> WorkspaceIdentity:
    _assert_directory_path(project)
    resolved = _resolved(project)
    if not resolved.is_dir():
        raise IdentityError(f"Project path is not a directory: {resolved}")
    git_meta = git_toplevel(resolved)
    git_root = git_meta or resolved
    if git_meta is not None:
        discovered = _git_result(resolved, "rev-parse", "--show-toplevel")
        if (discovered.returncode != 0 or not discovered.stdout.strip()
                or _lexical_absolute(Path(discovered.stdout.strip())) != git_meta):
            raise IdentityError(
                "Git repository metadata exists but repository identity could not be established"
            )
    try:
        relative = resolved.relative_to(git_root).as_posix()
    except ValueError:
        relative = ""
    if relative in {".", ""}:
        relative = ""
    probe = git_text_fn or git_text
    remote = probe(git_root, "config", "--get", "remote.origin.url")
    root_commit = probe(git_root, "rev-list", "--max-parents=0", "--all")
    remote_key = _hash_key("git-remote", remote.casefold()) if remote else None
    root_commit_key = None
    if root_commit:
        commits = sorted(line.strip() for line in root_commit.splitlines() if line.strip())
        if commits:
            root_commit_key = _hash_key("git-root", commits[0])
    if explicit_id is not None:
        explicit_id = explicit_id.strip()
        if not explicit_id or len(explicit_id) > 160:
            raise IdentityError("Explicit project id must contain 1 to 160 characters")
        repo_key = _hash_key("explicit", explicit_id)
        kind = "explicit"
    elif git_meta is not None:
        common = probe(git_root, "rev-parse", "--git-common-dir")
        if not common:
            raise IdentityError(
                "Git repository metadata exists but repository identity could not be established"
            )
        candidate = Path(common)
        if not candidate.is_absolute():
            candidate = git_root / candidate
        common_path = _resolved(candidate)
        repo_key = _hash_key("local-git", os.path.normcase(str(common_path)).replace("\\", "/"))
        kind = "local_git"
    else:
        repo_key = _hash_key("local-path", os.path.normcase(str(git_root)))
        kind = "local_path"
    workspace_key = workspace_key_for(repo_key, git_root, relative)
    return WorkspaceIdentity(
        repo_key=repo_key,
        identity_kind=kind,
        git_root=git_root,
        workspace_rel=relative,
        workspace_key=workspace_key,
        legacy_cwd_key=_legacy_path_key(resolved),
        legacy_root_key=_legacy_path_key(git_root),
        remote_key=remote_key,
        root_commit_key=root_commit_key,
    )


def load_identity_links():
    path = Path(__file__).with_name("identity_links.py")
    spec = importlib.util.spec_from_file_location("harness_identity_links", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def resolve_key(state_root: Path, key: str) -> str:
    alias = state_root / "identity-links.json"
    if not alias.exists():
        return key
    try:
        return load_identity_links().resolve(state_root, key)
    except (ValueError, OSError) as exc:
        raise IdentityError(f"Cannot resolve project identity: {exc}") from exc


def lookup_keys(state_root: Path, identity: WorkspaceIdentity, *, include_remote: bool = False) -> list[str]:
    """Local checkout keys first. Remote is never an automatic merge across clones."""
    ordered: list[str] = []
    keys = [
        identity.repo_key,
        identity.workspace_key,
        identity.legacy_root_key,
        identity.legacy_cwd_key,
    ]
    if include_remote:
        keys.append(identity.remote_key)
        keys.append(identity.root_commit_key)
    for key in keys:
        if not key:
            continue
        linked = resolve_key(state_root, key)
        for candidate in (linked, key):
            if candidate not in ordered:
                ordered.append(candidate)
    return ordered


def compact_baseline(project: Path, *, git_text_fn: GitText | None = None) -> list[str]:
    identity = inspect_workspace(project, git_text_fn=git_text_fn)
    probe = git_text_fn or git_text
    items: list[str] = []
    head = probe(identity.git_root, "rev-parse", "HEAD")
    if head and re.fullmatch(r"[0-9a-f]{40}", head):
        items.append(f"baseline:head={head[:12]}")
    branch = probe(identity.git_root, "branch", "--show-current")
    if branch and "\n" not in branch and len(branch) <= 200:
        items.append(f"baseline:branch={branch}")
    if identity.workspace_rel:
        items.append(f"baseline:module={identity.workspace_rel}")
    return items


def recorded_head(evidence: list[str]) -> str | None:
    for item in evidence:
        if item.startswith("baseline:head=") and re.fullmatch(r"baseline:head=[0-9a-f]{7,40}", item):
            return item.split("=", 1)[1]
    return None


def head_matches(project: Path, evidence: list[str], *, git_text_fn: GitText | None = None) -> bool | None:
    """Whether the recorded HEAD still matches the current HEAD.

    Deliberately narrower than "the recorded baseline still applies". Branch,
    module, staged content, unstaged edits, and untracked files are not compared,
    so a True result is not evidence that an earlier verification still holds and
    must not be reused as one. `None` means the evidence carries no usable HEAD.
    """
    recorded = recorded_head(evidence)
    if recorded is None:
        return None
    current = compact_baseline(project, git_text_fn=git_text_fn)
    current_head = recorded_head(current)
    if current_head is None:
        return None
    return current_head.startswith(recorded) or recorded.startswith(current_head)


@contextmanager
def process_lock(
    root: Path,
    *,
    error_type: type[Exception] = IdentityError,
    busy_message: str = "Private store is busy",
    label: str = "private store",
) -> Iterator[None]:
    """OS-owned exclusive lock. Process exit releases it; no stale-file unlinking."""
    lock_path = root / ".store.lock"
    try:
        assert_ignored_file(lock_path)
    except IdentityError as exc:
        raise error_type(f"Cannot use {label} lock: {exc}") from exc
    root.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+b")
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise error_type(busy_message) from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()
