---
name: llm-wiki
description: Use when Oscar wants information added to, consumed into, ingested into, queried from, or linted in his Obsidian LLM wiki (3-resources/wiki) — e.g. "zet dit in de wiki", "consumeer/ingest dit", "voeg toe aan mijn wiki", screenshots, photos, URLs, articles or pasted text meant for the wiki, "wat zegt de wiki over X", "lint de wiki". Applies from any working directory, not only inside the vault.
---

# LLM wiki

Oscar's Karpathy-style wiki lives in the personal vault. The **schema is the vault's `AGENTS.md`** (section *LLM Wiki workflow*) — this skill makes it reachable from any cwd and adds the rules for non-text sources. It never replaces the schema.

```
VAULT = /Users/oscar/Library/CloudStorage/ProtonDrive-oscartegiffel@protonmail.com-folder/Apps/Obsidian/personal/Journal of Everything
WIKI  = $VAULT/3-resources/wiki
```

## Before anything

1. Read `$VAULT/AGENTS.md` — sections **LLM Wiki workflow** and **Versiebeheer en veiligheid** (Proton Drive, no git, deleting = permanent).
2. Read `$WIKI/index.md` to see which sub-wikis exist.
3. For an existing target sub-wiki: read its `index.md`, `log.md` and one page + one source as style reference before writing.

## Proposal gate (ingest)

Write nothing in the vault until Oscar approves a proposal containing:

- key takeaways per source cluster
- target sub-wiki per cluster (existing, or **new** — new sub-wikis always need his OK)
- pages to create and pages to touch (never a blind "update the wiki")
- what is dropped and why

## Non-text sources (screenshots, photos, image PDFs)

1. **Order by capture date** so carousel slides stay together: `mdls -raw -name kMDItemContentCreationDate <file>`.
2. **Transcribe verbatim first** — per image: account, platform, carousel n/m, caption, full on-screen text; ignore UI chrome. Large sets: ~30 images per parallel subagent, output to a temp file.
3. **Triage** every image into exactly one bucket:
   - *wiki* — knowledge worth compiling
   - *personal/transactional* — bookings, payments, chats, dashboards, calls → never into the wiki
   - *unclear* — no text or caption-only → move to `<source folder>/onduidelijk/` (never delete)
4. **Raw layer = the transcript.** One source per post/carousel: `sources/<slug>-raw.md` (verbatim) + `sources/<slug>.md` (summary). No images into the vault unless Oscar asks.

URLs and pasted text follow the same rule: store the raw text as `<slug>-raw.md` — links rot and the vault has no history.

## Batch ingest across several sub-wikis

One subagent per sub-wiki, each writing **only** inside its own `$WIKI/<topic>/`. Give them a shared conventions brief (schema, templates in `$VAULT/_templates/wiki-*.md`, a worked example). The orchestrator alone edits `$WIKI/index.md` and `$WIKI/log.md`.

## Verify before claiming done

```bash
python3 ~/.agents/skills/llm-wiki/check_wiki.py            # all sub-wikis
python3 ~/.agents/skills/llm-wiki/check_wiki.py spanish    # one
```

Reports broken `[[wikilinks]]`, cross-sub-wiki links, pages missing from `index.md`, orphans, missing frontmatter, and page/source counts vs the master index. Fix everything it flags.

## Common mistakes

| Mistake | Fix |
|---|---|
| Working from `~/Downloads` or a repo and never reading the vault `AGENTS.md` | Step 1 is mandatory regardless of cwd |
| Wikilink into another sub-wiki | Relative markdown path in `## Sources`, or leave it out |
| Rewriting an existing page | Surgical edits; bump `updated`, extend `sources`, justify `confidence` changes |
| Linking to the screenshot/URL as the only source | Copy the text into `<slug>-raw.md` |
| Personal screenshots (payments, chats) filed as knowledge | Personal bucket — stays out |
| Forgetting master `index.md` counts / global `log.md` | Orchestrator updates both, then runs `check_wiki.py` |
