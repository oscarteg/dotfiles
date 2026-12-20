# Keep Omarchy, MacBook and Mac mini in sync

**Status: implemented; device rollout in progress.** See [setup and recovery](README.md).
Checked items are implemented in the repository or verified on Omarchy.
Cross-device checks stay open until run on both Macs. Each machine can work
offline and catch up independently after a push.

## What goes where

| State | Source of truth | How it travels |
| --- | --- | --- |
| Shared configuration, instructions and skills | This repo | Git and managed symlinks |
| Development tools | Pinned mise versions and a tracked lockfile | Install for each OS and CPU |
| System packages and apps | Platform and host manifests | Explicit local installation |
| Project checkouts | Each project's remote | Clone, fetch and guarded fast-forward |
| Knowledge both Codex and OmO should retain | Private `agent-memory` repo | Reviewed Markdown commits |
| OmO's own memories | OmO | Native encrypted device sync |
| Codex's own memories | Local Codex installation | Promote selected lessons to shared Markdown |

Never mirror entire home directories, `~/.codex`, `~/.omo`, `.git` or `.jj`.
Keep credentials, SSH private keys, recovery keys, sessions, databases, caches,
dependencies and build outputs out of both shared repositories.

## Rollout

### 1. Inventory each machine and enroll OmO

- [ ] Record the dotfiles revision, local edits, existing skill link targets,
      project roots, package lists and agent instruction files on each host.
      Back up conflicting files before changing ownership.
- [ ] Run `omo sync status` on each device. On the first device, sign in with
      `omo login` if needed, run `omo sync enable` and store the recovery key
      in 1Password.
- [ ] Sign in to the same account on the other two devices and enable sync.
      Compare the codes on both screens before running `omo sync approve`
      on an enrolled device. Check status again on all three.
- [ ] Save a harmless test fact in OmO for the same project on one machine.
      Confirm recall on the other two, even with different checkout paths.
      If recall fails, check project identity before assuming device enrollment
      is enough. Confirm an unrelated project does not receive the fact.

### 2. Share instructions and skills without replacing local directories

The old bootstrap replaced whole skill directories. Omarchy mixes repo-owned
links with distribution and installer-owned skills. Schedule `dots sync`, not
initial provisioning or adoption.

- [x] Consolidate portable instructions from `.config/opencode/AGENTS.md` into
      `.agents/AGENTS.md`. Link the shared file into `~/.codex/AGENTS.md` and
      `~/.config/opencode/AGENTS.md`. Keep project rules in each project's
      `AGENTS.md` and agent-specific instructions separate where necessary.
- [x] Keep `.agents/skills/` canonical. Link each managed skill into
      `~/.agents/skills/` and `~/.claude/skills/`. Verify discovery from a
      project outside dotfiles in both Codex and OmO before adding other links.
- [x] Record external skill sources, revisions and applicable hosts in
      `manifests/skills.toml`. Preserve Omarchy and installer-owned links.
      Report name collisions instead of overwriting them. Remove stale links
      only if they are known to be managed and still point to the old target.

### 3. Share durable knowledge between Codex and OmO

- [ ] Create a private `agent-memory` repository and clone it to
      `~/.local/share/agent-memory/` on approved devices. Keep its contents
      outside this dotfiles checkout.
- [x] Add `index.md` linking to `personal/`, `projects/`, `decisions/` and
      `lessons/`. Key project notes by stable project name, not absolute path.
      Link to authoritative project docs or Linear rather than copying specs.
- [x] Tell both agents to consult the index and relevant notes at task start.
      Treat notes as context, not permission to act. If the repo is missing or
      offline, continue with available local context and flag stale information.
- [x] Add a shared `remember` skill. On request, propose a concise, dated
      fact with scope and source. Review for secrets, stale duplicates and
      work confidentiality before committing and pushing. Never export raw
      conversations or automatically publish generated memories.
- [ ] Test both directions: save a reviewed lesson with Codex on the MacBook
      and recall it in a fresh OmO session on Linux. Then publish a correction
      from OmO and verify Codex on the Mac mini reads the updated note.

### 4. Separate shared configuration from platform and host settings

- [x] Apply configuration in this order: shared files, `platforms/macos/` or
      `platforms/omarchy/`, then `hosts/macbook/`, `hosts/mac-mini/` or
      `hosts/omarchy/`. Select the host locally. Keep untracked overrides for
      sensitive settings.
- [x] Move Homebrew paths and macOS-only compiler options out of shared Fish
      settings. Replace hard-coded `/Users/...` project paths in the session
      manager with the selected host's project root.
- [x] Compare the active mise config with `.config/mise/config.toml` before
      linking it. Pin shared tool versions and track a lockfile covering the
      actual platforms. Separate Homebrew, App Store and Arch package lists.
      Keep laptop-only applications and monitor layouts host-specific.

### 5. Manage project checkouts safely

- [x] Add `manifests/repos.toml` with remote, group, relative destination,
      applicable devices, VCS and update policy per project. Resolve destinations
      under a local project root. Validate remotes and reject path collisions.
- [x] Clone missing projects only into empty destinations. Fetch existing
      projects without changing working files by default. For opted-in Git
      projects, fast-forward only a clean checkout on its expected tracking
      branch with no local commits or operation in progress.
- [x] Detect `.jj` before using Git. Use jj-native operations for those repos
      or report them as skipped until supported. Report dirty, ahead, diverged,
      detached and feature-branch checkouts. Never auto-stash, reset, rebase,
      switch branches, delete projects or push local work.

### 6. Add commands, then enable scheduling

| Command | Responsibility |
| --- | --- |
| `dots doctor` | Report the host, last successful sync, revisions, link conflicts, missing tools, project drift and OmO sync status without changing state. |
| `dots apply` | Apply the selected profiles and repair owned links. A second run should make no changes. |
| `dots sync` | Update clean dotfiles and private knowledge checkouts by fast-forward, apply trusted configuration and reconcile the project manifest. |
| `dots upgrade` | Explicitly review and update tool pins, locks and platform packages. Never run unattended. |

- [ ] Implement and test the commands manually on each host. Keep initial
      provisioning separate from routine sync. If the dotfiles update fails,
      skip applying changes and report the reason.
- [x] Prevent overlapping runs. Record success and skipped items separately.
      Offline or failed runs must not advance the last successful sync time.
- [ ] Run `dots sync` at login and every 15 minutes using a systemd user timer
      on Omarchy and a per-user LaunchAgent on each Mac. Keep logs local and
      notify on persistent failures, not on every successful check.

## Acceptance and recovery

- [ ] Push one shared skill change. After each device's next successful sync,
      confirm all three report the same dotfiles revision and discover the new
      skill. Confirm Omarchy-specific skills still work and stay off the Macs.
- [ ] Verify both memory tests above in fresh sessions. Check that shared
      knowledge still works when native agent memory is unavailable.
- [ ] Test a dirty checkout, a diverged branch, a conflicting local skill and
      an offline laptop. Confirm local work survives, `dots doctor` explains
      each skip and the laptop catches up after reconnecting.
- [ ] Rehearse rollback: disable scheduling, revert the offending shared change
      with a new commit, restore any backed-up local files and rerun `dots apply`
      followed by `dots doctor`. Leave project work and agent databases intact.
