"""Validate project manifests and reconcile Git and Jujutsu checkouts."""

import os
import re
import subprocess
import tomllib
from collections.abc import Iterator
from datetime import date, time
from pathlib import Path
from typing import ClassVar, Final, TypeAlias

_TomlValue: TypeAlias = str | int | float | date | time | list["_TomlValue"] | dict[str, "_TomlValue"]

_LABEL: Final = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
_HOST: Final = rf"{_LABEL}(?:\.{_LABEL})*"
_REMOTE: Final = re.compile(
    rf"(?:(?:https://|ssh://(?:[\w.-]+@)?){_HOST}(?::(?P<port>\d+))?/"
    + rf"|[\w.-]+@{_HOST}:|(?:file://)?/)(?P<path>[\w.+~/-]+)"
)
_FIELDS: Final = {"group", "path", "remote", "hosts", "vcs", "branch", "policy"}


Project: TypeAlias = tuple[Path, str, str, str, str]


class ProjectError(RuntimeError):
    """A manifest or checkout cannot be reconciled safely."""
    skippable: ClassVar[bool] = False


class LocalWork(ProjectError):
    """Expected project work: report the skip without failing unrelated updates."""
    skippable: ClassVar[bool] = True


def _validate(remote: str, branch: str, policy: str) -> None:
    match = _REMOTE.fullmatch(remote)
    if (
        not match
        or any(p in {"", ".", ".."} for p in match["path"].split("/"))
        or (match["port"] and (len(match["port"]) > 5 or not 1 <= int(match["port"]) <= 65535))
    ):
        raise ProjectError("invalid remote; use HTTPS, SSH or an absolute local path")
    if (
        not re.fullmatch(r"[A-Za-z0-9_][\w./+-]*", branch)
        or branch == "HEAD"
        or ".." in branch
        or any(not p or p.startswith(".") or p.endswith((".", ".lock")) for p in branch.split("/"))
    ):
        raise ProjectError("invalid branch")
    if policy not in ("fetch", "ff-only"):
        raise ProjectError("invalid update policy")


def _text(value: _TomlValue | None, index: int) -> str:
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ProjectError(f"invalid or missing field in entry {index}")
    return value


def entries(manifest: Path, root: Path, host: str) -> Iterator[Project]:
    """Validate the entire shared or private manifest before exposing any work."""
    selected: list[Project] = []
    seen: set[Path] = set()
    try:
        root = root.resolve()
        with manifest.open("rb") as stream:
            data: dict[str, _TomlValue] = tomllib.load(stream)
        rows = data.get("repos", list[_TomlValue]())
        if data.keys() - {"repos"} or not isinstance(rows, list):
            raise ProjectError("expected [[repos]] tables")
        for i, row in enumerate(rows, 1):
            if not isinstance(row, dict) or row.keys() - _FIELDS:
                raise ProjectError(f"invalid repos entry {i}")
            hosts = row.get("hosts", [host])
            if not isinstance(hosts, list) or not hosts or not all(
                isinstance(h, str) and h.strip() for h in hosts
            ):
                raise ProjectError(f"invalid hosts in entry {i}")
            group = _text(row.get("group", "personal"), i)
            vcs = _text(row.get("vcs", "jj" if group == "personal" else "git"), i)
            if vcs not in ("git", "jj"):
                raise ProjectError(f"unsupported VCS in entry {i}")
            remote = _text(row.get("remote"), i)
            branch = _text(row.get("branch", "main"), i)
            policy = _text(row.get("policy", "fetch"), i)
            relative = _text(row.get("path"), i)
            _validate(remote, branch, policy)
            path = root / relative
            if (
                Path(relative).is_absolute()
                or "\\" in relative
                or any(p.casefold() in {"", ".", "..", ".git", ".jj"} for p in relative.split("/"))
                or path.resolve() != path
            ):
                raise ProjectError(f"unsafe destination in entry {i}")
            key = Path(relative.casefold())
            if any(key.is_relative_to(p) or p.is_relative_to(key) for p in seen):
                raise ProjectError(f"destination collision in entry {i}")
            seen.add(key)
            if host in hosts:
                selected.append((path, remote, branch, policy, vcs))
    except (OSError, ValueError) as exc:
        raise ProjectError(f"cannot read or resolve manifest {manifest}") from exc
    return iter(selected)


def _vcs(path: Path, program: str, *args: str) -> str:
    """Keep probes read-only and credentials and remote URLs out of diagnostics."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "JJ_"))}
    env.update(
        GIT_TERMINAL_PROMPT="0",
        GIT_ASKPASS="false",
        GIT_SSH_COMMAND="ssh -o BatchMode=yes",
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="file:https:ssh",
        GCM_INTERACTIVE="never",
    )
    options = (
        ["-c", "credential.interactive=false", "-c", "core.fsmonitor=false"]
        if program == "git" else ["--color=never", "--no-pager"]
    )
    try:
        result = subprocess.run(
            [program, *options, *args],
            cwd=path,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=120,
            check=True,
        )
    except subprocess.TimeoutExpired:
        raise ProjectError(f"{program} {args[0]} timed out") from None
    except (OSError, subprocess.CalledProcessError):
        raise ProjectError(f"{program} {args[0]} failed") from None
    return os.fsdecode(result.stdout).removesuffix("\n")


def _git(path: Path, *args: str) -> str:
    return _vcs(path, "git", *args)


def jj(path: Path, *args: str, snapshot: bool = False) -> str:
    flags = [] if snapshot else ["--ignore-working-copy"]
    return _vcs(path, "jj", *args, *flags)


def origin_url(path: Path) -> str:
    if not os.path.lexists(path / ".jj"):
        return _git(path, "remote", "get-url", "--all", "origin")
    remotes = jj(path, "git", "remote", "list").splitlines()
    origins = [line.split(maxsplit=1) for line in remotes if line.startswith("origin ")]
    if len(origins) != 1 or len(origins[0]) != 2:
        raise ProjectError("missing or ambiguous origin remote")
    return origins[0][1]


def revision(path: Path) -> str:
    if os.path.lexists(path / ".jj"):
        return jj(path, "log", "--no-graph", "-r", "@-", "-T", "commit_id")
    return _git(path, "rev-parse", "HEAD")


def _reconcile_jj(path: Path, remote: str, branch: str, policy: str, check: bool) -> str:
    if (path / ".jj").is_symlink() or jj(path, "workspace", "root") != str(path):
        raise ProjectError("not a jj workspace root")
    if origin_url(path) != remote:
        raise ProjectError("wrong origin remote")
    def clean_workspace() -> bool:
        clean = "empty && !conflict && !description && parents.len() == 1"
        return jj(path, "log", "--no-graph", "-r", "@", "-T", clean, snapshot=not check) == "true"

    def commit_id(revset: str) -> str:
        return jj(path, "log", "--no-graph", "-r", revset, "-T", "commit_id")

    if not clean_workspace():
        raise LocalWork("dirty or non-empty jj change")
    base = revision(path)
    target = f'"{branch}"@origin'
    tracked = f'tracked_remote_bookmarks("{branch}", "origin")'
    if policy == "ff-only" and (
        commit_id(tracked) != commit_id(target) or commit_id(f'"{branch}"') != commit_id(target)
    ):
        raise LocalWork(f"check jj bookmark tracking for {branch}@origin")
    if not check:
        jj(path, "git", "fetch", "--remote", "origin", "--branch", branch, snapshot=True)
    if commit_id(f"@- & ::{target}") != base:
        raise LocalWork("jj workspace ahead of or diverged from origin")
    head = commit_id(target)
    state = "up to date" if base == head else "behind"
    if check:
        return f"{state} (cached)"
    if policy == "fetch":
        return f"fetched; {state}"
    if commit_id(f'"{branch}"') != head:
        raise LocalWork(f"check jj bookmark tracking for {branch}@origin")
    if base == head:
        return state
    if not clean_workspace() or revision(path) != base:
        raise LocalWork("jj workspace changed during fetch")
    jj(path, "new", head, snapshot=True)
    return f"fast-forwarded jj workspace to {head[:12]}"


_OPERATIONS: Final = (
    "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "REBASE_HEAD", "BISECT_LOG",
    "rebase-merge", "rebase-apply", "sequencer", "index.lock",
)


def _guard(path: Path, remote: str, branch: str) -> None:
    """Check worktree-local state, including linked worktrees."""
    if _git(path, "rev-parse", "--show-toplevel") != str(path):
        raise ProjectError("not a checkout root")
    git_dir = Path(_git(path, "rev-parse", "--absolute-git-dir"))
    for marker in _OPERATIONS:
        if (git_dir / marker).exists():
            raise LocalWork(f"operation in progress: {marker}")
    if _git(path, "remote", "get-url", "--all", "origin") != remote:
        raise ProjectError("wrong origin remote")
    current = _git(path, "branch", "--show-current")
    if not current:
        raise LocalWork("detached HEAD")
    if current != branch:
        raise LocalWork(f"unexpected branch {current}; expected {branch}")
    upstream = _git(
        path, "for-each-ref", "--format=%(upstream:remotename) %(upstream:remoteref) %(upstream)",
        f"refs/heads/{branch}",
    )
    if upstream != f"origin refs/heads/{branch} refs/remotes/origin/{branch}":
        raise ProjectError("missing or wrong tracking branch")
    if _git(path, "status", "--porcelain", "-uall", "--ignore-submodules=none"):
        raise LocalWork("dirty checkout")


def init_jj(path: Path, remote: str, branch: str, *, check: bool) -> None:
    """Colocate only standalone, clean clones on the intended tracking branch."""
    _guard(path, remote, branch)
    worktrees = _git(path, "worktree", "list", "--porcelain").splitlines()
    if not (path / ".git").is_dir() or sum(line.startswith("worktree ") for line in worktrees) != 1:
        raise LocalWork("multiple or linked Git worktrees")
    if _git(path, "rev-list", "--count", f"refs/remotes/origin/{branch}..HEAD") != "0":
        raise LocalWork("local commits before jj migration")
    if not check:
        jj(path, "git", "init", "--colocate", snapshot=True)
        jj(path, "bookmark", "track", f"{branch}@origin", snapshot=True)


def reconcile(path: Path, remote: str, branch: str, policy: str, vcs: str = "git", *, check: bool) -> str:
    """Inspect cached refs only in check mode; otherwise clone, fetch or advance."""
    _validate(remote, branch, policy)
    try:
        if path.is_symlink():
            raise ProjectError("symlink destination")
        path = path.resolve()
        if os.path.lexists(path / ".jj"):
            return _reconcile_jj(path, remote, branch, policy, check)
        if not (path / ".git").exists():
            if path.exists() and (not path.is_dir() or any(path.iterdir())):
                raise ProjectError("non-empty or invalid destination")
            if check:
                return f"missing; would clone with {vcs}"
            path.parent.mkdir(parents=True, exist_ok=True)
            if vcs == "jj":
                jj(path.parent, "git", "clone", "--colocate", "--branch", branch,
                   "--", remote, str(path), snapshot=True)
                return f"cloned {branch} with jj"
            _ = _git(path.parent, "clone", "--origin", "origin", "--branch", branch, "--", remote, str(path))
            _guard(path, remote, branch)
            return f"cloned {branch}"
    except (OSError, ValueError) as exc:
        raise ProjectError(f"invalid destination: {path}") from exc

    if vcs == "jj":
        init_jj(path, remote, branch, check=check)
        if check:
            return "Git checkout; would initialize jj"
        return _reconcile_jj(path, remote, branch, policy, check=False)

    _guard(path, remote, branch)
    tracking = f"refs/remotes/origin/{branch}"
    if not check:
        # Ignore configured refspecs: never fetch into a local branch or prune.
        _ = _git(
            path, "fetch", "--no-prune", "--no-tags", "--no-recurse-submodules",
            "--refmap=", "origin", f"+refs/heads/{branch}:{tracking}",
        )
    target = _git(path, "rev-parse", "--verify", tracking)
    ahead, behind = map(int, _git(path, "rev-list", "--left-right", "--count", f"HEAD...{target}").split())
    if ahead:
        raise LocalWork(f"diverged ({ahead} ahead, {behind} behind)" if behind else f"ahead by {ahead}")
    state = f"behind by {behind}" if behind else "up to date"
    if check:
        return f"{state} (cached)"
    if policy == "fetch" or not behind:
        return f"fetched; {state}"
    _guard(path, remote, branch)
    _ = _git(path, "merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", target)
    return f"fast-forwarded {branch} by {behind}"
