"""Reconcile individual links without taking ownership of installer directories."""

import hashlib
import json
import os
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypedDict

from scripts.projects import jj

ROOT: Final = Path(__file__).resolve().parents[1]
HOME: Final = Path.home()
STATE: Final = HOME / ".local/state/dots"
CONFIG: Final = HOME / ".config/dots"
SKILL_ROOTS: Final = (HOME / ".agents/skills", HOME / ".claude/skills")


def save(path: Path, text: str) -> None:
    """Keep the previous state intact across interrupted writes."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.is_file() and path.read_text() == text:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as out:
        _ = out.write(text)
    os.replace(out.name, path)


@dataclass(frozen=True, slots=True)
class Profile:
    host: str
    projects: Path
    keep: frozenset[str]

    @property
    def platform(self) -> str:
        return "omarchy" if self.host == "omarchy" else "macos"


def tracked() -> list[Path]:
    if os.path.lexists(ROOT / ".jj"):
        files = jj(ROOT, "file", "list", "-T", 'path ++ "\\0"')
    else:
        files = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT, timeout=15
        ).decode()
    return [Path(name) for name in files.split("\0") if name]


class Provider(TypedDict):
    source: str
    revision: str
    hosts: list[str]
    skills: list[str]


def skill_links(profile: Profile, files: list[Path]) -> dict[Path, Path]:
    """Never claim an installed provider's name, even if a copy is tracked."""
    skills = {
        f.parent.name for f in files if len(f.parts) == 4
        and f.match(".agents/skills/*/SKILL.md") and (ROOT / f).is_file()
    }
    providers: dict[str, list[Provider]] = tomllib.loads((ROOT / "manifests/skills.toml").read_text())
    for provider in providers["provider"]:
        if profile.host not in provider["hosts"]:
            continue
        for name in provider["skills"]:
            entry = SKILL_ROOTS[0] / name / "SKILL.md"
            if not entry.is_file():
                print(f"external skill missing: {name} ({provider['source']})")
            elif entry.resolve() == ROOT / ".agents/skills" / name / "SKILL.md":
                continue
            elif provider["revision"].startswith("sha256:"):
                digest = hashlib.sha256(entry.read_bytes()).hexdigest()
                if provider["revision"] != f"sha256:{digest}":
                    print(f"external skill revision changed: {name}")
            if name in skills and any(
                (base / name).exists()
                and (base / name).resolve() != ROOT / ".agents/skills" / name
                for base in SKILL_ROOTS
            ):
                print(f"keeping external skill instead of repo copy: {name}")
                skills.remove(name)
    return {base / name: ROOT / ".agents/skills" / name
            for base in SKILL_ROOTS for name in sorted(skills)}


def desired(profile: Profile, check: bool) -> dict[Path, Path]:
    """Resolve shared, platform and host overlays before touching destinations."""
    files = tracked()
    result = skill_links(profile, files)
    result[HOME / ".local/bin/dots"] = ROOT / "scripts/dots"
    result[HOME / ".omo/omo.jsonc"] = ROOT / ".config/omo/omo.jsonc"
    for directory in (".codex", ".config/opencode"):
        result[HOME / directory / "AGENTS.md"] = ROOT / ".agents/AGENTS.md"
    for f in files:
        if f.as_posix() in {".gitconfig", ".jjconfig.toml", ".tmux.conf"}:
            result[HOME / f] = ROOT / f
        if f.parts[0] != ".config":
            continue
        if (ROOT / f).is_symlink():
            if profile.platform == "macos" and f.parts[1] == "fish" and (ROOT / f).exists():
                result[HOME / f] = ROOT / f
            continue
        if f.parts[1] in {"fish", "nvim", "ghostty", "omf", "tmux", "mise", "opencode"}:
            result[HOME / f] = ROOT / f
        if f.as_posix() == ".config/herdr/config.toml":
            result[HOME / f] = ROOT / f
    if profile.platform == "macos":
        result[HOME / ".aerospace.toml"] = ROOT / ".aerospace.toml"
    for layer in (Path("platforms") / profile.platform, Path("hosts") / profile.host):
        overlay = layer / "home"
        for f in files:
            if f.is_relative_to(overlay):
                result[HOME / f.relative_to(overlay)] = ROOT / f
    template = (ROOT / ".config/tms/config.toml").read_text()
    rendered = template.replace('"@PROJECTS@"', json.dumps(str(profile.projects), ensure_ascii=False))
    target = STATE / "tms.toml"
    if not check:
        save(target, rendered)
    elif not target.exists() or target.read_text() != rendered:
        print("project search path needs rendering")
    result[HOME / ".config/tms/config.toml"] = target
    return {dest: src for dest, src in result.items()
            if str(dest.relative_to(HOME)) not in profile.keep}


def safe_parent(dest: Path, source: Path) -> bool:
    # Older installs link entire folders. Never write through them.
    return dest.parent.resolve() == dest.parent or (
        dest.exists() and dest.resolve() == source.resolve()
    )


def apply(profile: Profile, *, check: bool, backup: Path | None = None) -> bool:
    """Adopt regular configs only on explicit request; never adopt skill conflicts."""
    links = desired(profile, check)
    if backup and not check:
        legacy = {base: ROOT / ".agents/skills" for base in SKILL_ROOTS}
        legacy[HOME / ".config/tms"] = ROOT / ".config/tms"
        for directory, expected in legacy.items():
            if (directory.is_symlink() and directory.resolve() == expected
                    and directory.parent.resolve() == directory.parent):
                old = backup / directory.relative_to(HOME)
                old.parent.mkdir(parents=True, exist_ok=True)
                _ = directory.rename(old)
    ledger = STATE / "skills.json"
    previous: list[str] = json.loads(ledger.read_text()) if ledger.exists() else []
    owned: list[str] = []
    changed = conflicts = 0
    for dest, source in links.items():
        skill = dest.parent in SKILL_ROOTS
        if not safe_parent(dest, source):
            print(f"conflict: linked parent of {dest}")
            conflicts += 1
            continue
        if dest.exists() and dest.resolve() == source.resolve():
            if skill and dest.is_symlink() and dest.readlink() == source and str(dest) in previous:
                owned.append(str(dest))
            continue
        if not source.exists():
            print(f"missing source: {source}")
            conflicts += 1
            continue
        if dest.is_symlink() or dest.exists():
            if (not backup or skill or dest == HOME / ".local/bin/dots"
                    or dest.is_symlink() or not dest.is_file()):
                print(f"conflict: {dest}")
                conflicts += 1
                continue
            saved = backup / dest.relative_to(HOME)
            saved.parent.mkdir(parents=True, exist_ok=True)
            _ = dest.rename(saved)
        if check:
            print(f"missing: {dest}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                dest.symlink_to(source)
            except OSError:
                if backup and not os.path.lexists(dest):
                    original = backup / dest.relative_to(HOME)
                    if original.exists():
                        _ = original.rename(dest)
                raise
            if skill:
                owned.append(str(dest))
        changed += 1
    for name in previous:
        path = Path(name)
        if path in links or path.parent not in SKILL_ROOTS or not path.is_symlink():
            continue
        if str(path.relative_to(HOME)) in profile.keep or path.parent.resolve() != path.parent:
            continue
        if path.readlink() == ROOT / ".agents/skills" / path.name:
            print(f"stale link: {path}")
            if not check:
                path.unlink()
            changed += 1
    if not check:
        save(ledger, json.dumps(sorted(owned)))
    print(f"links: {len(links)} requested, {changed} {'pending' if check else 'changed'}, {conflicts} conflicts")
    return not conflicts and not (check and changed)
