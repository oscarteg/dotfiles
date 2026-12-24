"""Run the CLI with disposable SSH peers and no network access."""

import unittest

from tests import test_dots


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.device = test_dots.DeviceTests()
        self.addCleanup(self.device.doCleanups)
        self.device.provision()
        self.log = self.device.home / "calls"
        self.settings = self.device.home / ".config/dots/local.toml"
        self.device.env["PATH"] = f"{self.device.home}:{self.device.env['PATH']}"
        binary = self.device.home / "deja"
        binary.write_text('#!/bin/sh\necho "$@" >> "$HOME/calls"\ntest "$3" != offline\n')
        binary.chmod(0o700)

    def configure(self, peers):
        with self.settings.open("a") as out:
            out.write(f"history_peers = {peers}\n")

    def test_history_is_opt_in(self):
        self.device.cli("sync")
        self.device.cli("history", expected=1)
        self.assertFalse(self.log.exists())

    def test_validate_all_before_transferring(self):
        self.configure(["mini", "--pull"])
        self.device.cli("history", expected=1)
        self.assertFalse(self.log.exists())

    def test_dirty_checkout_still_exchanges_with_online_peers(self):
        self.configure(["offline", "user@desktop"])
        (self.device.clone / ".aerospace.toml").write_text("local")
        self.device.cli("sync", expected=1)
        self.assertEqual(self.log.read_text().splitlines()[-2:], [
            "sync ssh user@desktop --pull --full", "sync ssh user@desktop --full",
        ])

    def test_partial_failure_does_not_record_success(self):
        self.configure(["offline", "mini"])
        self.device.cli("sync", expected=1)
        self.assertFalse((self.device.state / "last-success").exists())
        self.assertTrue((self.device.home / ".aerospace.toml").is_symlink())
        self.assertIn("sync ssh mini", self.log.read_text())

    def test_history_only(self):
        self.configure(["mini"])
        self.device.cli("history")
        self.assertEqual(self.log.read_text().splitlines(), [
            "stats", "sync ssh mini --pull --full", "sync ssh mini --full",
        ])
        self.assertFalse((self.device.home / ".aerospace.toml").exists())
