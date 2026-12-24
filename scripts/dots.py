# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Run: scripts/dots doctor. Uses only Python's standard library for offline startup."""

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from scripts.links import CONFIG, HOME, ROOT, STATE, Profile, apply, save
from scripts.projects import ProjectError, entries, origin_url, reconcile, revision

LOCAL: Final = CONFIG / "local.toml"
MEMORY: Final = HOME / ".local/share/agent-memory"
LAST: Final = STATE / "last-success"
USAGE: Final = """Usage: dots doctor | apply [--adopt] | sync | history | upgrade [install|upgrade]
       dots init <omarchy|macbook|mac-mini> [project-root] [private-memory-remote]"""


def initialize(host: str, args: list[str]) -> None:
    """Pin trust to the current origin; updates cannot silently switch it."""
    if len(args) > 2 or host not in ("macbook", "mac-mini", "omarchy"):
        raise ProjectError(USAGE)
    if (host == "omarchy") != sys.platform.startswith("linux"):
        raise ProjectError("host does not match OS")
    default = "Projects" if host == "omarchy" else "Developer/Personal"
    projects = Path(args[0]).expanduser().resolve() if args else HOME / default
    origin = origin_url(ROOT)
    memory = args[1] if len(args) == 2 else ""
    for url in (origin, memory):
        if "://" in url and "@" in url and not url.startswith("ssh://"):
            raise ProjectError("use credential-free remotes")
    CONFIG.mkdir(exist_ok=True, parents=True, mode=0o700)
    with LOCAL.open("x") as out:
        for key, value in (("host", host), ("projects", str(projects)),
                           ("origin", origin), ("memory", memory)):
            _ = out.write(f"{key} = {json.dumps(value, ensure_ascii=False)}\n")
        _ = out.write("keep = []\n")
    print(f"Created {LOCAL}. Review dots doctor before applying.")


def checkouts(profile: Profile) -> list[tuple[Path, str, str, str]]:
    """Validate private and public destinations together before cloning."""
    paths = [ROOT, MEMORY]
    jobs: list[tuple[Path, str, str, str]] = []
    for manifest in (ROOT / "manifests/repos.toml", CONFIG / "repos.toml"):
        if manifest.parent == CONFIG and not manifest.exists():
            continue
        for job in entries(manifest, profile.projects, profile.host):
            path = job[0]
            key = Path(str(path).casefold())
            for other in paths:
                taken = Path(str(other).casefold())
                if key.is_relative_to(taken) or taken.is_relative_to(key):
                    raise ProjectError(f"overlapping checkout: {path}")
            paths.append(path)
            jobs.append(job)
    return jobs


def diagnostics() -> None:
    print("last successful sync:", LAST.read_text().strip() if LAST.exists() else "never")
    if (STATE / "last-report").exists():
        print("last run:", (STATE / "last-report").read_text().strip())
    manifest: dict[str, dict[str, str]] = tomllib.loads((ROOT / ".config/mise/config.toml").read_text())
    for tool, pin in manifest["tools"].items():
        binary = "rustc" if tool == "rust" else tool
        if not shutil.which(binary):
            print(f"missing tool on PATH: {binary} (pinned {pin})")
    peers = history_peers()
    print("Déjà Vu peers:", ", ".join(peers) or "disabled")
    if peers and not shutil.which("deja"):
        print("missing tool on PATH: deja")


def history_peers() -> list[str]:
    peers = tomllib.loads(LOCAL.read_text()).get("history_peers", [])
    if not isinstance(peers, list) or not all(
        isinstance(peer, str) and re.fullmatch(r"([\w.][\w.-]*@)?[\w][\w.-]*", peer)
        for peer in peers
    ):
        raise ProjectError("history_peers must be a list of SSH hosts or user@host names")
    return peers


def exchange_history(peers: list[str]) -> bool:
    # v0.6.0 shares export watermarks across destinations, even after failed transfers.
    if not peers:
        return True
    # Importing into a fresh 0.6.0 index can mark existing local files as indexed.
    # Build ours first. Pull first so remote export builds the peer's index too.
    try:
        subprocess.run(["deja", "stats"], stdout=subprocess.DEVNULL, check=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"cannot index Déjà Vu history: {error}", file=sys.stderr)
        return False
    success = True
    for peer in peers:
        for direction in (["--pull"], []):
            action = "pull" if direction else "push"
            print(f"Déjà Vu {action}: {peer}", flush=True)
            try:
                subprocess.run(["deja", "sync", "ssh", peer, *direction, "--full"],
                               check=True, timeout=600, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError) as error:
                print(f"history {action} failed for {peer}: {error}", file=sys.stderr)
                success = False
                break
    return success


def update_projects(profile: Profile, memory: str, *, check: bool) -> bool:
    jobs = checkouts(profile)
    if memory:
        jobs.insert(0, (MEMORY, memory, "main", "ff-only"))
    else:
        print("private memory not configured")
    skipped: list[str] = []
    failed = False
    for path, remote, branch, policy in jobs:
        try:
            status = reconcile(path, remote, branch, policy, check=check)
            sha = revision(path)[:12] if (path / ".git").exists() or (path / ".jj").exists() else "-"
            print(f"{path.name} {sha}: {status}")
        except ProjectError as error:
            skipped.append(f"{path.name}: {error}")
            print("skipped:", skipped[-1])
            if path == MEMORY or not error.skippable:
                failed = True
    if not check:
        save(STATE / "skipped", "\n".join(skipped))
    return not failed


def run(args: list[str], *, refreshed: bool = False) -> int:
    if args[0] == "init" and len(args) >= 2:
        initialize(args[1], args[2:])
        return 0
    if not LOCAL.is_file():
        raise ProjectError(f"run ./bootstrap.sh <host> first; missing {LOCAL}")
    settings: dict[str, str | list[str]] = tomllib.loads(LOCAL.read_text())
    host = settings["host"]
    projects, origin = settings["projects"], settings["origin"]
    memory, keep = settings.get("memory", ""), settings.get("keep", [])
    if not isinstance(host, str) or not isinstance(projects, str) or not Path(projects).is_absolute():
        raise ProjectError("local.toml requires a host and an absolute project root")
    if not isinstance(memory, str) or not isinstance(origin, str) or not isinstance(keep, list):
        raise ProjectError("expected string remotes and a list of local paths")
    if host not in ("omarchy", "macbook", "mac-mini"):
        raise ProjectError("invalid host")
    profile = Profile(host, Path(projects).resolve(), frozenset(keep))
    print(f"host: {host}, projects: {profile.projects}", flush=True)
    if args[0] == "upgrade":
        return subprocess.call([ROOT / "scripts/packages", host, *args[1:]])
    if args in (["apply"], ["apply", "--adopt"]):
        backup = None
        if "--adopt" in args:
            backup = Path(tempfile.mkdtemp(prefix="backup-", dir=STATE))
            print(f"config backups: {backup}")
        return int(not apply(profile, check=False, backup=backup))
    if args not in (["doctor"], ["sync"]):
        raise ProjectError(USAGE)
    check = args == ["doctor"]
    if check:
        diagnostics()
    before = revision(ROOT)
    print(f"dotfiles: {before[:12]}")
    clean = True
    try:
        print(reconcile(ROOT, origin, "main", "ff-only", check=check or refreshed))
    except ProjectError as error:
        if not check:
            raise
        clean = False
        print(f"dotfiles blocked: {error}")
    if not check and not refreshed and before != revision(ROOT):
        # The parent holds the operation lock while the new revision applies.
        return subprocess.call(
            [sys.executable, "-B", "-c",
             "from scripts.dots import run; raise SystemExit(run(['sync'], refreshed=True))"],
            cwd=ROOT,
        )
    linked = apply(profile, check=check)
    updated = update_projects(profile, memory, check=check)
    return int(not (clean and linked and updated))


def main(args: list[str]) -> int:
    _ = os.umask(0o077)
    if not args or args == ["--help"]:
        print(USAGE)
        return 0
    if args[0] == "doctor":
        return run(args)
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another dots operation is running")
            return 75
        if args not in (["sync"], ["history"]) or not LOCAL.is_file():
            return run(args)
        peers = history_peers()
        if args == ["history"]:
            if not peers:
                raise ProjectError(f"set history_peers in {LOCAL} first")
            return int(not exchange_history(peers))

        save(STATE / "last-report", "incomplete; inspect dots doctor")
        history_ok = exchange_history(peers)
        result = run(args) or int(not history_ok)
        if not result:
            save(LAST, f"{datetime.now(UTC).isoformat()} {revision(ROOT)[:12]}")
        skipped = (STATE / "skipped").read_text().strip()
        report = ["failed" if result else "ok"]
        if skipped:
            report.append(f"skipped: {skipped}")
        if not history_ok:
            report.append("Déjà Vu transfer failed. Retry with dots history.")
        save(STATE / "last-report", "\n".join(report))
        return result


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"dots: {error}", file=sys.stderr)
        sys.exit(1)
