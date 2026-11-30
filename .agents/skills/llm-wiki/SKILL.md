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

1. Read `$VAULT/AGENTS.md` — sections **LLM Wiki workflow** and **Versiebeheer en veiligheid** (Proton Drive, scoped Git snapshots, deletion safety).
2. Read `$WIKI/index.md` to see which sub-wikis exist.
3. For an existing target sub-wiki: read its `index.md`, `log.md` and one page + one source as style reference before writing.

## Proposal gate (ingest)

Write nothing in the vault until Oscar approves a proposal containing:

- key takeaways per source cluster
- target sub-wiki per cluster (existing, or **new** — new sub-wikis always need his OK)
- pages to create and pages to touch (never a blind "update the wiki")
- useful images to preserve under `_attachments/`, unless Oscar requests content only
- what is dropped and why

## Non-text sources (screenshots, photos, image PDFs)

1. **Order by capture date** so carousel slides stay together: `mdls -raw -name kMDItemContentCreationDate <file>`.
2. **Transcribe verbatim first** — per image: account, platform, carousel n/m, caption, full on-screen text; ignore UI chrome. Large sets: ~30 images per parallel subagent, output to a temp file.
3. **Triage** every image into exactly one bucket:
   - *wiki* — knowledge worth compiling
   - *personal/transactional* — bookings, payments, chats, dashboards, calls → never into the wiki
   - *unclear* — no text or caption-only → move to `<source folder>/onduidelijk/` (never delete)
4. **Raw layer = the transcript plus useful images.** One source per post/carousel: `sources/<slug>-raw.md` + `sources/<slug>.md` (summary). Preserve informative images using the rules below; image copies supplement text and diagram analysis rather than replacing them.

URLs and pasted text follow the same rule: preserve the source in `<slug>-raw.md` within applicable reproduction limits — links rot.

## Preserve useful images

- Copy diagrams, charts, screenshots, and other images that carry source information by default. An explicit content-only request overrides this default. Skip decorative images, logos, ads, and duplicates; keep personal/transactional material out of the wiki.
- Store original image files under `$VAULT/_attachments/` with descriptive, source-prefixed names. Reuse an existing identical attachment instead of copying it again. Keep source files untouched. For PDFs, preserve useful figures or selected page images, not every page or the whole PDF.
- Embed each selected image in its raw source note using a relative Markdown image path with descriptive alt text. Record its origin URL or source filename and page, caption, and source order. Markdown paths keep attachments outside the sub-wiki's wikilink graph.
- Also embed useful public diagrams in the source summary with attribution and evidence limits. The public reader excludes raw notes; it publishes only PNG, JPEG, or WebP attachments explicitly embedded by approved pages. Treat that summary embed as publication of the image and review it for private content.
- Transcribe meaningful labels and describe relationships, axes, legends, and uncertainties. A saved diagram without an explanation is not complete ingestion.
- Verify each local embed resolves and open the saved image to check readability and correspondence to the source. Report inaccessible or omitted images rather than claiming they were preserved.

## Batch ingest across several sub-wikis

One subagent per sub-wiki, each writing **only** inside its own `$WIKI/<topic>/`. Give them a shared conventions brief (schema, templates in `$VAULT/_templates/wiki-*.md`, a worked example). The orchestrator alone edits `$WIKI/index.md` and `$WIKI/log.md`.

## Verify before claiming done

```bash
python3 ~/.agents/skills/llm-wiki/check_wiki.py            # all sub-wikis
python3 ~/.agents/skills/llm-wiki/check_wiki.py spanish    # one
```

Reports broken `[[wikilinks]]`, cross-sub-wiki links, pages missing from `index.md`, orphans, missing frontmatter, and page/source counts vs the master index. Fix everything it flags.

## Log and publish an approved ingestion

- Append to both the affected sub-wiki's `log.md` and `$WIKI/log.md`. For a URL source, record the consumption date, title, submitted URL, canonical URL if different, and source capture/summary references. Keep historical log entries intact.
- Commit and push the validated ingestion by default. Approval of the ingestion includes this publication step; an explicit local-only or no-push request overrides it.
- Read the Git skill, check whether the vault uses `.jj`, and inspect the branch, remote, working tree, and existing staged changes. The destination is only `main` on `oscarteg/journal-of-everything`. Never publish `archive/pre-github`, all branches, or a mirror.
- Review the exact ingestion diff for secrets and private material. Include only its source notes, concept edits, catalogs, logs, and copied attachments. Stage explicit paths, never the whole vault; preserve unrelated staged and unstaged work. If the same file has unrelated edits, isolate the ingestion hunks.
- Fetch `origin/main`, incorporate upstream changes without rewriting published history, and rerun affected checks if the content changes. Commit with the repository's conventional message format, push `main`, and verify the remote commit matches. If credentials or a conflict block publication, report the exact blocker without claiming success.
- A wiki push triggers the website rebuild. Observe the triggered workflow and Pages deployment where access permits; distinguish an accepted build request from a successful deployment. Report the commit and any pending or failed deployment.
- When publishing images, open the live source summary and verify the image actually loads at desktop and mobile widths; a saved local attachment alone does not prove publication.

## Common mistakes

| Mistake | Fix |
|---|---|
| Working from `~/Downloads` or a repo and never reading the vault `AGENTS.md` | Step 1 is mandatory regardless of cwd |
| Wikilink into another sub-wiki | Relative markdown path in `## Sources`, or leave it out |
| Rewriting an existing page | Surgical edits; bump `updated`, extend `sources`, justify `confidence` changes |
| Linking to the screenshot/URL as the only source | Copy the text into `<slug>-raw.md` |
| Personal screenshots (payments, chats) filed as knowledge | Personal bucket — stays out |
| Forgetting master `index.md` counts / global `log.md` | Orchestrator updates both, then runs `check_wiki.py` |
