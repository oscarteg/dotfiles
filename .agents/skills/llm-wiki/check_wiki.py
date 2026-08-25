"""Structural check for Oscar's LLM wiki.

Usage: python3 check_wiki.py [sub-wiki ...]   (no args = every sub-wiki)
Exit code 1 when any problem is found.
"""

import re
import sys
from pathlib import Path

WIKI = Path(
    "/Users/oscar/Library/CloudStorage/ProtonDrive-oscartegiffel@protonmail.com-folder"
    "/Apps/Obsidian/personal/Journal of Everything/3-resources/wiki"
)
LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
ALLOWED_EXTERNAL = {"index", "AGENTS"}


def check(sub: Path) -> tuple[list[str], int, int]:
    problems: list[str] = []
    files = sorted(sub.rglob("*.md"))
    stems = {f.stem for f in files} | ALLOWED_EXTERNAL
    other_subs = {d.name for d in WIKI.iterdir() if d.is_dir() and d != sub}
    inbound: dict[str, int] = {f.stem: 0 for f in files}

    for f in files:
        text = f.read_text(encoding="utf-8")
        for target in LINK.findall(text):
            target = target.strip().replace("\\", "")
            head = target.split("/")[0]
            if "/" in target and head in other_subs:
                problems.append(f"{f.relative_to(WIKI)}: cross-wiki link [[{target}]]")
                continue
            name = target.split("/")[-1]
            if name not in stems:
                problems.append(f"{f.relative_to(WIKI)}: broken link [[{target}]]")
            elif name != f.stem and name in inbound:
                inbound[name] += 1
        in_layer = f.parent.name in {"pages", "sources"}
        if in_layer and not f.stem.endswith("-raw") and not text.startswith("---\n"):
            problems.append(f"{f.relative_to(WIKI)}: missing frontmatter")

    index_file = sub / "index.md"
    index_text = index_file.read_text(encoding="utf-8") if index_file.exists() else ""
    indexed = {t.strip().split("/")[-1] for t in LINK.findall(index_text)}
    pages = sorted((sub / "pages").glob("*.md"))
    sources = [s for s in (sub / "sources").glob("*.md") if not s.stem.endswith("-raw")]
    for p in pages:
        if p.stem not in indexed:
            problems.append(f"{p.relative_to(WIKI)}: not listed in index.md")
    for stem, count in inbound.items():
        if count == 0 and stem not in {"index", "log"} and stem not in indexed:
            problems.append(f"{sub.name}/{stem}: orphan (no inbound links)")
    for name in ("index.md", "log.md"):
        if not (sub / name).exists():
            problems.append(f"{sub.name}/{name}: missing")
    return problems, len(pages), len(sources)


def master_counts() -> dict[str, tuple[int, int]]:
    rows = {}
    text = (WIKI / "index.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^\| \[\[([\w-]+)/index\\?\|[^\]]*\]\] \|[^|]*\| (\d+) \| (\d+) \|", text, re.M):
        rows[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    return rows


def main() -> int:
    subs = [WIKI / a for a in sys.argv[1:]] or sorted(d for d in WIKI.iterdir() if d.is_dir())
    master = master_counts()
    failed = False
    for sub in subs:
        problems, n_pages, n_sources = check(sub)
        listed = master.get(sub.name)
        if listed is None:
            problems.append(f"{sub.name}: missing from master index.md")
        elif listed != (n_pages, n_sources):
            problems.append(f"{sub.name}: master index says {listed}, disk has ({n_pages}, {n_sources})")
        status = "OK " if not problems else "FAIL"
        print(f"[{status}] {sub.name}: {n_pages} pages, {n_sources} sources")
        for p in problems:
            print(f"    - {p}")
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
