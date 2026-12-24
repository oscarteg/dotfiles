"""Exercise the actual CLI against local remotes and a disposable home."""

import fcntl
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import final

from tests.test_projects import git


@final
class DeviceTests(unittest.TestCase):
    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.source = root / "remote"
        self.home = root / "device"
        self.home.mkdir()
        self.clone = self.home / "Projects/dotfiles"
        self.state = self.home / ".local/state/dots"
        self.agent = self.home / ".agents/skills"
        self.env = {
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
            "HOME": str(self.home),
            "TMPDIR": str(root),
        }
        self.host = "macbook" if os.uname().sysname == "Darwin" else "omarchy"

    def provision(self, *, colocated: bool = False) -> None:
        repo = Path(__file__).resolve().parents[1]
        _ = shutil.copytree(repo / "scripts", self.source / "scripts")
        _ = shutil.copy(repo / ".aerospace.toml", self.source)
        for name in ("skills", "repos"):
            manifest = self.source / f"manifests/{name}.toml"
            manifest.parent.mkdir(exist_ok=True)
            _ = manifest.write_text(f"{'provider' if name == 'skills' else 'repos'} = []\n")
        (self.source / ".config/tms").mkdir(parents=True)
        _ = shutil.copy(repo / ".config/tms/config.toml", self.source / ".config/tms")
        (self.source / ".config/omo").mkdir()
        _ = shutil.copy(repo / ".config/omo/omo.jsonc", self.source / ".config/omo")
        (self.source / ".agents/skills/example").mkdir(parents=True)
        _ = (self.source / ".agents/AGENTS.md").write_text("Shared")
        _ = (self.source / ".agents/skills/example/SKILL.md").write_text("Example")
        _ = git(self.source, "init", "-q", "-b", "main")
        _ = git(self.source, "config", "commit.gpgsign", "false")
        self.publish("initial")
        _ = git(self.home, "clone", "-q", str(self.source), str(self.clone))
        if colocated:
            for args in (["git", "init", "--colocate"], ["bookmark", "track", "main@origin"]):
                subprocess.run(["jj", *args], cwd=self.clone, env=self.env, check=True, timeout=15)
        self.cli("init", self.host)
        self.assertTrue((self.clone / ".jj").is_dir())

    def publish(self, message: str) -> None:
        _ = git(self.source, "add", ".")
        _ = git(self.source, "commit", "-qm", message)

    def cli(self, *args: str, expected: int = 0) -> None:
        result = subprocess.run(
            [self.clone / "scripts/dots", *args], env=self.env, cwd=self.home,
            capture_output=True, timeout=20, text=True, check=False,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_jj_sync_updates_links_and_preserves_local_work(self) -> None:
        self.provision(colocated=True)
        incoming = self.source / ".config/fish/functions/new.fish"
        incoming.parent.mkdir(parents=True)
        _ = incoming.write_text("echo new")
        self.publish("add function")
        self.cli("sync")
        linked = self.home / incoming.relative_to(self.source)
        self.assertEqual(linked.read_text(), "echo new")
        self.cli("sync")
        _ = linked.write_text("echo mine")
        _ = incoming.write_text("echo theirs")
        self.publish("edit function")
        self.cli("sync", expected=1)
        self.assertEqual(linked.read_text(), "echo mine")

    def test_sync_rolls_forward_and_reverts_only_owned_links(self) -> None:
        self.provision()
        self.cli("sync")
        external = self.agent / "external"
        external.mkdir()
        incoming = self.source / ".agents/skills/new"
        incoming.mkdir()
        _ = (incoming / "SKILL.md").write_text("Added")
        self.publish("add skill")
        self.cli("sync")
        self.assertEqual((self.agent / "new/SKILL.md").read_text(), "Added")
        _ = git(self.source, "revert", "--no-edit", "HEAD")
        self.cli("sync")
        self.assertFalse(os.path.lexists(self.agent / "new"))
        self.assertTrue(external.is_dir())
        self.assertTrue((self.agent / "example").is_symlink())

    def test_conflict_survives_adoption_and_config_has_backup(self) -> None:
        self.provision()
        skill = self.agent / "example"
        skill.mkdir(parents=True)
        _ = (skill / "SKILL.md").write_text("Installer")
        target = self.home / ".config/tms/config.toml"
        target.parent.mkdir(parents=True)
        _ = target.write_text("Old configuration")
        omo = self.home / ".omo/omo.jsonc"
        omo.parent.mkdir()
        _ = omo.write_text("Local preferences")
        self.cli("apply", "--adopt", expected=1)
        self.assertEqual(omo.readlink(), self.clone / ".config/omo/omo.jsonc")
        self.assertEqual([p.read_text() for p in self.state.glob("backup-*/.omo/omo.jsonc")], ["Local preferences"])
        self.assertEqual((skill / "SKILL.md").read_text(), "Installer")
        backups = list(self.state.glob("backup-*/.config/tms/config.toml"))
        self.assertEqual([p.read_text() for p in backups], ["Old configuration"])
        self.assertIn(str(self.home), target.read_text())

    def test_offline_never_applies_or_advances_success(self) -> None:
        self.provision()
        self.cli("sync")
        stamp = self.state / "last-success"
        before = stamp.read_text()
        (self.agent / "example").unlink()
        _ = self.source.rename(self.source.with_name("offline"))
        self.cli("sync", expected=1)
        self.assertEqual(stamp.read_text(), before)
        self.assertFalse(os.path.lexists(self.agent / "example"))

    def test_overlap_exits_before_writing_a_report(self) -> None:
        self.provision()
        with (self.state / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.cli("sync", expected=75)
        self.assertFalse((self.state / "last-report").exists())

    def test_read_only_doctor_does_not_apply_missing_config(self) -> None:
        self.provision()
        self.cli("doctor", expected=1)
        self.assertFalse(self.agent.exists())
        self.assertFalse((self.state / "tms.toml").exists())

    def test_host_precedence_and_rollback_restore_regular_file(self) -> None:
        self.provision()
        for parent in ("platforms/macos", "platforms/omarchy", f"hosts/{self.host}"):
            overlay = self.source / parent / "home"
            overlay.mkdir(parents=True)
            _ = (overlay / ".example").write_text(parent)
        self.publish("add host override")
        self.cli("sync")
        self.assertEqual((self.home / ".example").read_text(), f"hosts/{self.host}")
        local = self.home / ".codex/AGENTS.md"
        local.unlink()
        _ = local.write_text("Machine instructions")
        self.cli("apply", "--adopt")
        backup = next(self.state.glob("backup-*/.codex/AGENTS.md"))
        local.unlink()
        _ = backup.rename(local)
        self.cli("apply", expected=1)
        self.assertEqual(local.read_text(), "Machine instructions")
