# Dotfiles

Shared configuration for Omarchy, MacBook and Mac mini. Use a regular Git
checkout of `main`, Python 3.11+, Git and a trusted `origin`. Scheduled updates
run code from that remote as your user. Review who can push there first.

## Set up one machine

1. Check local edits and inventory existing skill providers and tool versions
   **before pulling**. Older installations symlink whole directories, so a Git
   update can change active files immediately. Save local overrides outside the
   checkout. If `.jj` exists, use a separate Git clone for dotfiles.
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
   and expected skips before running `dots schedule install` on that device.

## Daily use

- `dots doctor` inspects cached Git refs, link ownership, missing binaries, the
  last run and OmO status. It does not fetch projects or repair anything.
- `dots apply` works offline. Tracked shared files are overlaid by
  `platforms/<platform>/home/`, then `hosts/<host>/home/`. The `keep` list wins.
  Settings take effect in new shells and agent sessions.
- `dots sync` fast-forwards clean dotfiles, applies links, then updates private
  memory and projects. It never pushes. A dirty dotfiles checkout blocks the run.
  Commit and push intended changes manually. A failed run keeps the prior
  success timestamp. Concurrent runs exit 75.
- `dots upgrade install` provisions locked tools and missing system packages.
  `dots upgrade upgrade` interactively updates pins and packages; on Omarchy
  this includes a full system upgrade. Both require terminal confirmation.
  Neither runs on a timer.
- `dots schedule status` checks the login/15-minute user timer or LaunchAgent.
  `dots schedule remove` stops future runs. See `~/.local/state/dots/` for
  previous results, skipped projects, backups and `schedule.log`. After three
  consecutive failures the runner sends one desktop notification.

### Projects

Use `manifests/repos.toml` for public entries. Keep private entries in
`~/.config/dots/repos.toml` using the same format. Paths are relative to the
selected project root. Omit `hosts` to include all machines. Missing projects
are cloned; `fetch` leaves existing working files alone. Choose `ff-only`
explicitly to advance clean tracking branches. Local edits, local commits,
unexpected branches, operations in progress and jj checkouts are reported and
skipped. A remote mismatch requires manual review.

### Agent memory

The private memory URL should point to an approved private Git repository
with a `main` branch and `index.md`. Codex and OmO consult the checkout at
`~/.local/share/agent-memory`. Ask for `remember` to propose a reviewed change.
OmO native sync is separate: check `omo sync status`, sign in if needed,
then `omo sync enable`. Keep the recovery key in a password manager and
compare codes on both screens before approving another device. Don't copy
agent databases, sessions or authentication stores.

### Recovery and tests

Disable scheduling first. Revert a bad shared change with a new commit. To
restore a local file, add it to `keep`, verify the current link target, unlink
only that managed link and move the corresponding backup back into place.
Run `dots apply` and `dots doctor` before resuming the schedule.

Run `python3 -B -m unittest discover -s tests -v` for isolated CLI and Git tests.
