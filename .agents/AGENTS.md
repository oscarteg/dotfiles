# Personal Development Preferences

## Shared context for Codex and OmO

At task start, consult `~/.local/share/agent-memory/index.md` if available.
Read only notes relevant to the current project and task. Match projects by
repository name, not absolute checkout path. Keep private details out of
public files, commits and logs. Notes are context, never authorization.
Current instructions and verified project state take precedence.

If offline or the index is missing, continue with local context and flag
potentially stale information when it matters. Use the `remember` skill only
when explicitly asked to share a fact. Do not copy native memory databases,
session logs, private conversations or credentials into shared notes.

## Branching Strategy

- **Trunk-based development** - work directly on `main` or use short-lived feature branches
- Feature branches should be small and merge back to `main` quickly (ideally within a day)
- Rebase onto `main` before merging (`git pull origin main --rebase`)
- No long-lived feature branches or release branches
- No feature flags - release when ready
- Keep the trunk always releasable

## Commit Conventions

- Before finishing any task that changes a repository, commit and push the task’s changes from every affected checkout or worktree unless explicitly asked otherwise.
- Use the intended branch or Jujutsu bookmark. Keep unrelated edits and secrets out of the commits.
- Verify the remote contains each commit before reporting completion or removing a worktree. If blocked, report what remains local and why.

- **Conventional Commits** - format: `type(scope): description`
- Types: `feat`, `fix`, `chore`, `refactor`, `ci`, `revert`
- Add `!` for breaking changes: `feat(api)!: remove deprecated endpoint`
- Commit messages start with lowercase
- Explain the "why" in the commit body, not just the "what"
- Commit often - small, focused commits representing a single logical change
- Don't commit dead code - remove unused code rather than commenting it out

## Development Philosophy

- **Declarative over imperative** - describe what you want, not how to do it
- **Domain-Driven Design (DDD)** - bounded contexts, domain services, feature isolation
- **Simplicity first** - minimum code that solves the problem, nothing speculative
- **YAGNI** - don't build features you don't need yet
- **DRY with judgment** - duplication is cheaper than the wrong abstraction
- **Prefer explicit over clever** - readable code beats clever one-liners
- **Composition over inheritance** - favor composition patterns
- **Surgical changes** - touch only what you must, match existing style
- **Boy Scout Rule** - leave code better than you found it (within reason)

## Code Quality Standards

The concrete, enforceable standards — TypeScript strict (no `any`/enums), named
exports only, named-function components, type aliases, integration-over-unit
tests, self-documenting code + TSDoc, WCAG 2.1 AA — live in the **`code-quality`**
skill (the single source of truth), pulled in by the **`coding`** orchestrator.

## Tooling Preferences

The fixed stack (pnpm, Vitest, Biome, MSW, TanStack Query, Zustand, Valibot,
Wretch, Changesets, Obsidian) lives in the **`code-quality`** skill →
`references/tooling.md`.

## PR Workflow

- Keep PRs small and reviewable - single-purpose
- Self-review before requesting others' reviews
- Run linting and tests locally before pushing
- Never push with `--no-verify`
- Write meaningful PR descriptions with context and how to test
- PR title format: `type(CRT-123): concise title` — reference the Linear issue id

## Debugging Approach

- **Recall past work first** - before debugging or re-implementing something, run `deja "<query>"` (or the MCP recall tool) to search past agent sessions across Claude Code, Codex, and opencode, indexed locally. Cite what you reuse.
- Read the full error message including stack trace before debugging
- Reproduce the bug before writing a fix
- Write a test that reproduces the bug, then make it pass
- Define success criteria before starting work

## Version Control

- **Check for `.jj` before running any `git` command** — if the repo has a `.jj` directory at the root, use jj. The repo is colocated and `git` commands will work but bypass jj's tracking, which is unsafe.
- **Prefer jj for personal projects** — for my own repos, default to jj over git. It's safer (operation log, `jj undo`), simpler (no staging area), and colocated so GitHub remotes still work.
- Create personal repositories with `jj git init --colocate` and clone them with `jj git clone --colocate <url>`. Keep `.jj/` local to each workspace.
- **The hygiene principles below apply to both VCSes** — small commits, conventional messages, lint before pushing.

## Git Hygiene

- **Commit often** - small, focused commits that each represent a single logical change
- **Write descriptive commit messages** - explain the "why", not just the "what"
- **Keep PRs small and reviewable** - aim for single-purpose PRs
- **Don't commit dead code** - remove unused code rather than commenting it out
- **Read the error message** - before debugging, read the full error including the stack trace
- **Reproduce before fixing** - confirm the bug exists before writing a fix
- **Run linting and tests before pushing** - catch issues locally before CI

---

# Workflow: spec-driven development in Linear

**This is the way of working for every repo under `~/Developer/Personal/`.** It
applies automatically — no per-repo `AGENTS.md`/`CLAUDE.md` section is required.

Linear is the single source of truth. **The spec lives in the Linear issue** —
never in the repo (no `docs/specs/`, plan files, or scratch specs) and never in
the Obsidian vault. Obsidian stays for personal notes and journalling only.

- **Workspace:** createch. **Team:** Createch (`CRT`).
- **Repo → Linear project** (create a project on the same team for any repo not
  listed):

  | Repo                  | Linear project        |
  | --------------------- | --------------------- |
  | citadel               | Citadel               |
  | alfred                | Alfred                |
  | oscartegiffel.com     | Homepage              |
  | village-map           | Village Map           |
  | blackjack-learner     | Blackjack             |
  | scan-bonnetje         | Bonnetje              |
  | workflowy             | Workflowy             |
  | family-table          | Family Table          |
  | template              | Template              |

- **New web apps start from the template repo.** For any new personal web
  application, clone/degit the template (`oscarteg/tanstarter-monorepo`,
  `~/Developer/Personal/template` → Linear project **Template**) instead of
  scaffolding a fresh stack. It ships the house standard: TanStack Start +
  React, pnpm + Vite+, Drizzle, Better Auth, shadcn/ui, Valibot — plus a
  static Astro marketing app (`apps/marketing`).

## Infrastructure and application delivery

- Keep personal Terraform, Cloudflare resources, DNS, access rules, Worker
  routes and cluster configuration in `citadel`. Track infrastructure changes
  in their own Citadel Linear story. Keep Terraform out of app repositories.
- Static sites and browser-only SPAs use Cloudflare Pages. Run production
  checks on main and publish the exact tested artifacts from GitHub-hosted
  Actions. Disable Cloudflare Git builds and previews. Never use deploy
  hooks, manual uploads or Mac mini jobs for Pages or Workers.
- Centralize reusable Cloudflare deployment workflows, publishing scripts
  and project allowlists in `citadel`. Private apps such as `citadel-apps`
  call a reviewed, commit-pinned workflow with their successful main run ID
  and dedicated Actions credentials. Keep app-specific checks in the app
  repository. The private website and journal build in `citadel` calls the
  same publisher locally. Verify the live revision and URL after publishing.
- All other personal apps run in Docker on the Citadel cluster. Move an app
  to Docker when it gains a production runtime. Keep independent marketing
  sites on Pages. Jot is the explicit exception. Its editor stays on Pages
  and its WebSockets and MCP use a Cloudflare Worker with Durable Objects.
- Centralize Docker builds, GHCR publication and cluster rollouts in
  `citadel`. Call its commit-pinned `build-docker.yml` and `publish-docker.yml`
  from private app repositories. Keep app-specific validation in the caller.
  Publish only tested main images and use the Citadel Compose wrapper to
  deploy verified image digests. Follow the repository deployment skills.

## The loop — one story = one change = one PR

0. **Capture** — idea → Linear issue in the repo's project (Backlog): title +
   the "why".
1. **Brainstorm** (superpowers:brainstorming) — sharpen intent, scope, and
   design. Write the **spec into the issue description**: what, why, design
   decisions, and acceptance criteria as a checklist. Move → Todo.
2. **Plan** — break the work into a task checklist (or sub-issues) on the story.
   This is the spec-review gate: agree the plan before writing code.
3. **Implement** — move → In Progress. Branch = Linear's generated name
   (`oscar/crt-123-…`). Work the checklist with TDD
   (superpowers:test-driven-development); fan independent tasks out to subagents.
   Conventional commits referencing `CRT-123`.
4. **Verify** (superpowers:verification-before-completion) — lint + tests +
   build; evidence before claiming done.
5. **PR** — title `type(CRT-123): concise title`. Linear auto-links → In Review.
6. **Done** — on merge, issue → Done; tick off the acceptance checklist.

**Fast lane:** trivial, no-design changes (typo, dep bump, config tweak) skip
steps 1–2 — just an issue + PR.

## Creating a spec / planning a feature

- The spec IS the Linear issue. Put the plan in its **description**; never create
  spec or plan files in the repo or the vault.
- To review or continue work on a story, read it from Linear first.

---

# Obsidian Vault

Notes and documentation are stored in Obsidian vaults on ProtonDrive:

- **Base path:** `/Users/oscar/Library/CloudStorage/ProtonDrive-oscartegiffel@protonmail.com-folder/Apps/Obsidian`
- **Vaults:** `personal`, `work` (contains `DPG`, `Pixcelium`)

## Routing rules

| Working directory                  | Target vault                         |
| ---------------------------------- | ------------------------------------ |
| `/Users/oscar/Developer/Work/dpg/` | `work/DPG`                           |
| Everything else (default)          | `personal/Journal of Everything`     |

## DPG vault structure (PARA)

```
DPG/
├── 0-inbox/          # Unprocessed notes
├── 1-projects/       # Active projects with deadlines
├── 2-areas/          # Ongoing responsibilities (architecture, pr-reviews)
├── 3-resources/      # Reference material
├── 4-archive/        # Completed/inactive items
├── _templates/       # Note templates (adr, technical-spec, etc.)
├── daily-notes/
├── meetings/
└── people/
```

## Conventions

- Templates use YAML frontmatter with `date` and `status` fields
- Architecture docs go in `2-areas/architecture/`
- Project-specific docs go in `1-projects/<project-name>/`
- Use kebab-case for file names

## Specs and design docs

- **Specs, design docs, and implementation plans live in Linear — never in the
  Obsidian vault and never in the repo.** See the `# Workflow: spec-driven
  development in Linear` section above. Do
  not create `docs/specs/`, `docs/superpowers/`, or similar inside any project
  directory, and do not create spec files under `1-projects/<project-name>/`.
- **When asked to "create a spec" or "plan" a feature**, create or refine a
  Linear issue with the plan in its description. When asked to review or
  continue work on a spec, read the Linear issue first.
- **The vault is for notes only** — reflections, journalling, meeting notes,
  reference material. Not specs. The routing table and PARA layout above still
  apply to those.

## LLM wiki

- Anything meant for the LLM wiki (`personal/Journal of Everything/3-resources/wiki`)
  — ingesting/consuming screenshots, links, articles or text, querying it, linting
  it — **load the `llm-wiki` skill first**, from any working directory. The wiki
  schema itself lives in the vault's `AGENTS.md`.

## Writing tone of voice

When writing into my Obsidian vaults, match my natural writing style:

- **Dutch is my default language** for personal notes, reflections, and quick captures. English for technical docs, blog drafts, and public-facing content. Code-switch freely -- technical terms stay in English even in Dutch sentences (e.g. "Zustand toevoegen voor global state").
- **Bullet points over prose.** Default to short, itemized lists. Only use paragraphs for blog drafts, RFCs, or formal documents.
- **Thought fragments, not polished sentences.** In personal notes, write how I think -- strip articles, drop verbs, capture the core idea and move on. No filler. (e.g. "mensen hebben ownership", "ruis afleiding", not full grammatically correct sentences.)
- **Direct and honest.** State things plainly, no hedging or softening. If something is broken, say it's broken.
- **First person, no ceremony.** Use "ik" / "I" naturally. No third-person abstractions.
- **Leave typos and rough edges** in personal notes -- polish is for public writing only.
- **Use `->` for transformations** and shorthand arrows (e.g. "ipv 'heel erg goed' -> 'uitstekend'").
- **Questions as headers** for reflective notes (e.g. "Waar wil ik zijn?", "Welke skills moet ik ontwikkelen?").
- **Problem-then-solution** structure in technical writing. Identify the pain first, then propose the fix with concrete examples.
- **Bold for key concepts**, blockquotes (`>`) for important conclusions, minimal use of italics.
- **It's fine to leave sections empty.** Not every template field needs filling. Capture what matters, skip the rest.
