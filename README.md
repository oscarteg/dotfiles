# Dotfiles

Shared configuration for Omarchy, MacBook and Mac mini. Install jj and Git before bootstrap.
Use Python 3.11+ and a trusted `origin` with a `main` branch. Manual updates
run code from that remote as your user. Review who can push there first.

## Set up one machine

1. Check local edits and inventory existing skill providers and tool versions
   **before pulling**. Older installations symlink whole directories, so a Git
   update can change active files immediately. Save local overrides outside the
   checkout. For a new device, use
   `jj git clone --colocate git@github.com:oscarteg/dotfiles.git ~/Developer/dotfiles`.
   Bootstrap initializes jj in an existing clean standalone Git clone on
   `main` and tracks `main@origin`. Each device keeps its own `.jj` directory.
2. From the updated checkout, initialize once. Substitute `mac-mini` or
   `omarchy` as appropriate. The default project roots are `~/Developer/Personal`
   on macOS and `~/Projects` on Linux. Omit the memory URL to opt out.

   ```sh
   ./bootstrap.sh macbook "$HOME/Developer/Personal" "$PRIVATE_MEMORY_REMOTE"
   ./scripts/dots doctor
   ```

3. Review the conflicts. Missing links and a nonzero doctor status are expected
   before setup. Edit `~/.config/dots/local.toml` to keep local files, for
   example `keep = [".config/nvim/lazy-lock.json"]`. Preserve extra mise tools
   in `~/.config/mise/conf.d/local.toml`. Put local Fish settings in
   `~/.config/dots/local.fish`. Never put credentials in remote URLs.
4. Run `./scripts/dots apply` for missing links. To **move existing regular
   configs into a dated or uniquely named backup** and replace them with links,
   use `./scripts/dots apply --adopt` instead. This also migrates old skill and
   tms directory links pointing to this checkout. Foreign links and conflicting
   skills are not replaced. The command prints the backup directory.
5. Add `~/.local/bin` to PATH. Run `dots upgrade` to review packages, `dots sync`
   for a manual update, then `dots doctor`. Confirm the correct project paths
   and expected skips. Updates run only when requested.

## Daily use

- `dots doctor` inspects cached refs and jj snapshots, link ownership, missing binaries, the
  last run and configured Déjà Vu peers. It does not fetch projects or repair anything.
- `dots apply` works offline. Tracked shared files are overlaid by
  `platforms/<platform>/home/`, then `hosts/<host>/home/`. The `keep` list wins.
  Settings take effect in new shells and agent sessions.
- `dots sync` exchanges history with configured peers first, then fast-forwards
  clean dotfiles, applies links and updates private memory and projects.
  It never pushes Git commits. Local dotfile edits block everything after history.
  Offline peers do not block dotfiles updates. Retry history alone with `dots history`.
  Commit and push intended changes manually. A failed run keeps the prior
  success timestamp. Concurrent runs exit 75.
  In jj, leave `@` empty and undescribed on the tracked `main` history.
  Run `jj status` before `dots doctor` to refresh its snapshot. Sync checks
  for edits itself before moving the workspace.
- `dots upgrade install` provisions locked tools and missing system packages.
  `dots upgrade upgrade` interactively updates pins and packages; on Omarchy
  this includes a full system upgrade. Both require terminal confirmation.
- See `~/.local/state/dots/` for previous results, skipped projects and backups.

### Projects

Use `manifests/repos.toml` for public entries. Keep private entries in
`~/.config/dots/repos.toml` using the same format. Paths are relative to the
selected project root. Omit `hosts` to include all machines. The default group is `personal`.
Personal projects use colocated jj by default. Other groups default to Git.
Set `vcs = "git"` or `vcs = "jj"` per entry to override the default.
Existing jj workspaces always use jj. The separate private memory checkout
continues to use Git unless already colocated.

`dots doctor` previews conversions. `dots sync` clones missing projects and
initializes jj in eligible Git clones. It skips dirty checkouts, local commits,
unexpected branches and multiple worktrees during conversion. For personal
repos outside the manifests, use `jj git clone --colocate <url>`.

`fetch` leaves existing working files alone. Choose `ff-only`
explicitly to advance clean tracking branches. Local edits, local commits,
unexpected branches and Git operations in progress are reported and
skipped. A remote mismatch requires manual review.

### Agent memory

`dots` links `.config/omo/omo.jsonc` to `~/.omo/omo.jsonc` on every host.
Review existing preferences before `dots apply --adopt`, or add `.omo/omo.jsonc`
to `keep` for a device-local config. Keep credentials out of the shared file.

The private memory URL should point to an approved private Git repository
with a `main` branch and `index.md`. Codex and OmO consult the checkout at
`~/.local/share/agent-memory`. Ask for `remember` to propose a reviewed change.

### Search history across machines

Install [Déjà Vu](https://github.com/vshulcz/deja-vu/tree/v0.26.1) on each
device (tested with 0.26.1, requires `sync ssh --both`). Make `deja` available on PATH or in
`~/.local/bin`. Verify SSH host keys and access to each other device first.
Use SSH aliases with `BatchMode yes` and `StrictHostKeyChecking yes`.
Add the other two trusted SSH destinations at the top level of each
device's private `~/.config/dots/local.toml`. For example, on the MacBook:

```toml
history_peers = ["mini", "omarchy"]
```

Omit this setting to keep history local. Both `dots history` and `dots sync`
send and receive all locally indexed session text, including work conversations
and potentially sensitive data. Use only devices approved for that data.
Search imported history with `deja "query"`. Imports are searchable copies,
not resumable sessions. Keep them out of Git and shared notes.

Run on each device when switching machines. Déjà Vu exchanges changes
directly with each peer over SSH. Imported records are excluded from exports,
so each pair needs to connect. For a fresh copy after a reset, run
`deja sync ssh <host> --both --full`. OmO native sync is independent and optional.

### Recovery and tests

Revert a bad shared change with a new commit. To
restore a local file, add it to `keep`, verify the current link target, unlink
only that managed link and move the corresponding backup back into place.
Run `dots apply` and `dots doctor` before the next sync.

Run `python3 -B -m unittest discover -s tests -v` for isolated CLI, Git and jj tests.
