"""Run with python3 -B -m unittest discover -s tests -p test_projects.py."""

import os
import subprocess
import tempfile
import unittest
from functools import cached_property
from pathlib import Path
from unittest.mock import patch

from scripts.projects import entries, reconcile


class Sandbox(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {
            "PATH": os.environ["PATH"],
            "HOME": str(root),
            "TMPDIR": str(root),
            "XDG_CONFIG_HOME": str(root),
        }, clear=True))
        return root


class ManifestTests(Sandbox):
    first: str = '[[repos]]\npath="Team/app"\nremote="git@example.org:team/app.git"\n'

    @property
    def file(self) -> Path:
        return self.root / "private.toml"

    def test_selects_host_and_defaults_to_fetch(self) -> None:
        _ = self.file.write_text(
            self.first + 'group="team"\n[[repos]]\nhosts=["macbook"]\n'
            + 'path="other"\nremote="https://example.org/other.git"\n'
            + 'branch="release/1"\npolicy="ff-only"\nvcs="git"\n'
        )
        shared = (self.root / "Team/app", "git@example.org:team/app.git", "main", "fetch", "git")
        other = (self.root / "other", "https://example.org/other.git", "release/1", "ff-only", "git")
        self.assertEqual(list(entries(self.file, self.root, "omarchy")), [shared])
        self.assertEqual(list(entries(self.file, self.root, "macbook")), [shared, other])

    def test_personal_projects_default_to_jj(self) -> None:
        for extra, expected in [("", "jj"), ('vcs="git"', "git"), ('vcs="jj"', "jj")]:
            self.file.write_text(self.first + 'group="personal"\n' + extra)
            self.assertEqual(next(entries(self.file, self.root, "macbook"))[-1], expected)

    def test_invalid_later_entry_blocks_first_even_on_another_host(self) -> None:
        (self.root / "link").symlink_to(self.root.parent)
        valid = 'path="other"\nremote="ssh://git@example.org/team/repo.git"\n'
        for row in [
            *(valid.replace("other", p) for p in (
                "../escape", "/absolute", "link/repo", "Team/app", "team/app/sub", "Team", ".git",
            )),
            *(f'path="other"\nremote="{url}"' for url in (
                "ext::command", "--upload-pack=bad", "https://secret@example.org/x",
                "ssh://-bad/path", "relative/path", "https:///nohost",
            )),
            valid + 'branch="../bad"', valid + 'policy="pull"', valid + 'vcs="svn"',
        ]:
            with self.subTest(row=row), self.assertRaises(RuntimeError):
                _ = self.file.write_text(self.first + '[[repos]]\nhosts=["macbook"]\n' + row)
                _ = next(entries(self.file, self.root, "omarchy"))


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org", *args],
        cwd=repo, text=True, timeout=10,
    ).strip()


def revision(repo: Path, content: str) -> str:
    _ = (repo / "note").write_text(content)
    _ = git(repo, "add", "note")
    _ = git(repo, "commit", "-qm", content)
    return git(repo, "rev-parse", "HEAD")


class CheckoutTests(Sandbox):
    @cached_property
    def source(self) -> tuple[Path, str]:
        remote = self.root / "source"
        remote.mkdir()
        _ = git(remote, "init", "-q", "-b", "main")
        return remote, revision(remote, "base")

    @property
    def remote(self) -> Path:
        return self.source[0]

    @property
    def base(self) -> str:
        return self.source[1]

    @property
    def path(self) -> Path:
        return self.root / "projects" / "repo"

    def sync(self, policy: str = "ff-only", *, check: bool = False) -> str:
        return reconcile(self.path, str(self.remote), "main", policy, check=check)

    def test_jj_clone_and_repeat_sync(self) -> None:
        reconcile(self.path, str(self.remote), "main", "fetch", "jj", check=False)
        self.assertTrue((self.path / ".jj").is_dir())
        self.assertTrue((self.path / ".git").is_dir())
        revision(self.remote, "next")
        self.sync()
        self.assertEqual((self.path / "note").read_text(), "next")

    def test_migration_protects_edits_and_preserves_fetch_only(self) -> None:
        self.sync()
        args = (self.path, str(self.remote), "main", "fetch", "jj")
        self.assertIn("jj", reconcile(*args, check=True))
        self.assertFalse((self.path / ".jj").exists())
        note = self.path / "note"
        note.write_text("local")
        with self.assertRaisesRegex(RuntimeError, "dirty"):
            reconcile(*args, check=False)
        self.assertFalse((self.path / ".jj").exists())
        note.write_text("base")
        revision(self.remote, "next")
        reconcile(*args, check=False)
        self.assertTrue((self.path / ".jj").is_dir())
        self.assertEqual(note.read_text(), "base")
        self.assertIn("behind", self.sync(check=True))

    def test_jj_migration_skips_local_commits_and_worktrees(self) -> None:
        self.sync()
        args = (self.path, str(self.remote), "main", "fetch", "jj")
        revision(self.path, "mine")
        with self.assertRaisesRegex(RuntimeError, "local commits"):
            reconcile(*args, check=False)
        git(self.path, "worktree", "add", "--detach", str(self.root / "other"))
        with self.assertRaisesRegex(RuntimeError, "worktrees"):
            reconcile(*args, check=False)
        self.assertFalse((self.path / ".jj").exists())

    def test_missing_check_does_not_create_parents(self) -> None:
        self.assertIn("missing", self.sync(check=True))
        self.assertFalse(self.path.parent.exists())

    def test_check_does_not_fetch_or_refresh_index(self) -> None:
        _ = self.sync()
        _ = revision(self.remote, "new")
        index = self.path / ".git/index"
        (self.path / "note").touch()
        before = index.stat().st_mtime_ns
        self.assertIn("cached", self.sync(check=True))
        self.assertEqual(index.stat().st_mtime_ns, before)
        self.assertFalse((self.path / ".git/FETCH_HEAD").exists())
        self.assertEqual(git(self.path, "rev-parse", "origin/main"), self.base)

    def test_fetch_only_then_opt_in_fast_forward(self) -> None:
        self.path.mkdir(parents=True)
        _ = self.sync("fetch")
        new = revision(self.remote, "new")
        self.assertIn("behind", self.sync("fetch"))
        self.assertEqual(git(self.path, "rev-parse", "origin/main"), new)
        self.assertEqual((self.path / "note").read_text(), "base")
        self.assertIn("fast-forward", self.sync())
        self.assertEqual(git(self.path, "rev-parse", "HEAD"), new)
        self.assertEqual((self.path / "note").read_text(), "new")
        self.assertIn("up to date", self.sync())

    def test_never_clone_over_files_or_run_git_on_jj(self) -> None:
        self.path.mkdir(parents=True)
        note = self.path / "note"
        _ = note.write_text("mine")
        with self.assertRaisesRegex(RuntimeError, "non-empty"):
            _ = self.sync()
        (self.path / ".jj").mkdir()
        (self.path / ".git").mkdir()
        with patch.dict(os.environ, PATH=""), self.assertRaisesRegex(RuntimeError, "jj"):
            _ = self.sync()
        self.assertEqual(note.read_text(), "mine")

    def test_operation_or_local_changes_block_update(self) -> None:
        _ = self.sync()
        _ = revision(self.remote, "new")
        for name in ("MERGE_HEAD", "rebase-merge", "sequencer", "CHERRY_PICK_HEAD", "BISECT_LOG"):
            marker = self.path / ".git" / name
            marker.touch()
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "operation"):
                _ = self.sync()
            marker.unlink()
        (self.path / "untracked").touch()
        with self.assertRaisesRegex(RuntimeError, "dirty"):
            _ = self.sync()
        (self.path / "untracked").unlink()
        _ = (self.path / "note").write_text("mine")
        with self.assertRaisesRegex(RuntimeError, "dirty"):
            _ = self.sync()
        self.assertEqual((self.path / "note").read_text(), "mine")
        self.assertEqual(git(self.path, "rev-parse", "HEAD"), self.base)

    def test_wrong_origin_tracking_feature_and_detached_skip_before_fetch(self) -> None:
        _ = self.sync()
        _ = revision(self.remote, "new")
        with self.assertRaisesRegex(RuntimeError, "origin"):
            _ = reconcile(self.path, str(self.root / "elsewhere"), "main", "fetch", check=False)
        _ = git(self.path, "branch", "--unset-upstream")
        with self.assertRaisesRegex(RuntimeError, "tracking"):
            _ = self.sync()
        _ = git(self.path, "switch", "-qc", "feature")
        with self.assertRaisesRegex(RuntimeError, "feature"):
            _ = self.sync()
        _ = git(self.path, "switch", "-q", "--detach")
        with self.assertRaisesRegex(RuntimeError, "detached"):
            _ = self.sync()
        self.assertEqual(git(self.path, "rev-parse", "origin/main"), self.base)

    def test_ahead_and_diverged_preserve_local_history(self) -> None:
        _ = self.sync()
        local = revision(self.path, "mine")
        with self.assertRaisesRegex(RuntimeError, "ahead"):
            _ = self.sync()
        _ = revision(self.remote, "theirs")
        with self.assertRaisesRegex(RuntimeError, "diverged"):
            _ = self.sync()
        self.assertEqual(git(self.path, "rev-parse", "HEAD"), local)
        self.assertEqual((self.path / "note").read_text(), "mine")

    def test_offline_never_merges_stale_tracking_ref(self) -> None:
        _ = self.sync()
        _ = revision(self.remote, "new")
        _ = self.sync("fetch")
        _ = self.remote.rename(self.root / "offline")
        with self.assertRaisesRegex(RuntimeError, "fetch"):
            _ = self.sync()
        self.assertEqual(git(self.path, "rev-parse", "HEAD"), self.base)
