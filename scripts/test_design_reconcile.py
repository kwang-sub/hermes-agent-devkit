"""Exercise automatic plugin setup with a temporary profile and a simulated Hermes CLI."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

if __package__:
    from . import design_plugins as dp
else:
    import design_plugins as dp


class ReconcileTests(unittest.TestCase):
    native = ["hermes", "-p", "default"]

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.pack = dp.load_pack()
        self.defaults = self.pack["config"]["mock-review"]
        self.config = {"model": "keep", "plugins": {"enabled": [], "entries": {}}}
        self.commands = []
        for mock in (patch.dict(os.environ, {}, clear=True), patch.object(dp, "verify_pin"),
                     patch.object(dp, "run", side_effect=self.simulate)):
            mock.start()
            self.addCleanup(mock.stop)
        self.save()

    def save(self):
        (self.home / "config.yaml").write_text(yaml.safe_dump(self.config), encoding="utf-8")

    def register(self, name, directory=None):
        root = self.home / "plugins" / (directory or name)
        root.mkdir(parents=True)
        (root / "plugin.yaml").write_text(f"name: {name}\n", encoding="utf-8")

    def simulate(self, argv, **kwargs):
        self.assertEqual(argv[:3], self.native)
        cmd = argv[3:]
        self.commands.append(cmd)
        plugins = self.config["plugins"]
        if cmd[:2] == ["plugins", "install"]:
            row = next(row for row in self.pack["plugins"] if row["repo"] == cmd[2])
            self.assertEqual(cmd[3:], ["--ref", row["ref"], "--no-enable"])
            self.register(dp.IDENTITIES[cmd[2]])
        elif cmd[:2] == ["plugins", "validate"]:
            self.assertTrue(Path(cmd[2]).is_dir())
        elif cmd[:2] == ["config", "set"]:
            key = cmd[2].split(".")[-1]
            self.assertEqual(cmd[2], f"plugins.entries.mock-review.settings.{key}")
            entry = plugins["entries"].setdefault("mock-review", {})
            entry.setdefault("settings", {})[key] = yaml.safe_load(cmd[3])
            self.save()
        elif cmd[:2] == ["plugins", "enable"]:
            plugins["enabled"].append(cmd[2])
            self.save()
        else:
            self.fail(f"Unexpected native command: {cmd}")
        return ""

    def reconcile(self):
        self.save()
        return dp.reconcile(self.home, self.pack, self.native)

    def test_fresh_then_reuse_without_reinstall_reenable_or_backup(self):
        self.assertTrue(self.reconcile())
        self.assertEqual(self.config["plugins"]["enabled"], list(dp.IDENTITIES.values()))
        self.assertEqual(self.config["plugins"]["entries"]["mock-review"]["settings"], self.defaults)
        self.commands.clear()
        with patch.object(dp, "backup_config") as backup:
            self.assertTrue(dp.reconcile(self.home, self.pack, self.native))
            backup.assert_not_called()
        self.assertEqual(self.commands, [])

    def test_only_incomplete_plugins_and_absent_settings_are_repaired(self):
        self.register("mock-review", "hermes-mock-review")
        self.register("tabella")
        state = self.config["plugins"]
        state["enabled"] = ["hermes-mock-review", "other"]
        settings = {**self.defaults, "devices": ["desktop"]}
        settings.pop("wake_toolsets")
        state["entries"]["mock-review"] = {"settings": settings}
        self.assertTrue(self.reconcile())
        self.assertEqual([c[2] for c in self.commands if c[1] == "enable"], ["tabella", "hardlight-ui"])
        self.assertEqual([c[3] for c in self.commands if c[1] == "set"], ["[]"])
        self.assertFalse(any("mock-review" in c[2] for c in self.commands if c[0] == "plugins"))
        self.assertEqual(settings, {**self.defaults, "devices": ["desktop"]})

    def test_disabled_alias_wins_and_skips_board_settings(self):
        state = self.config["plugins"]
        state["disabled"] = ["hermes-mock-review"]
        state["enabled"] = ["mock-review"]
        state["entries"]["mock-review"] = {"settings": {"autostart": True}}
        self.assertFalse(self.reconcile())
        self.assertFalse(any("mock-review" in c[2] for c in self.commands))
        self.assertEqual(state["disabled"], ["hermes-mock-review"])
        self.assertIn("tabella", state["enabled"])

    def test_other_disabled_plugin_does_not_block_board(self):
        self.register("tabella", "custom-dir")
        self.config["plugins"]["disabled"] = ["custom-dir"]
        self.assertTrue(self.reconcile())
        self.assertNotIn("tabella", self.config["plugins"]["enabled"])

    def test_pin_conflict_stops_before_install_or_config_changes(self):
        self.register("hardlight-ui")
        dp.verify_pin.side_effect = dp.SetupError("drift")
        with self.assertRaisesRegex(dp.SetupError, "drift"):
            self.reconcile()
        self.assertFalse((self.home / "devkit-state").exists())
        self.assertEqual(self.commands, [])

    def test_legacy_flat_settings_are_preserved_and_backfilled(self):
        entry = dict(self.defaults)
        self.config["plugins"]["entries"]["mock-review"] = entry
        self.assertTrue(self.reconcile())
        self.assertEqual(entry, {**self.defaults, "settings": self.defaults})

    def test_flat_legacy_and_native_conflicts_are_all_refused(self):
        for data in ({"host": "localhost"}, {"config": {"wake_required": True}},
                     {"settings": {"public_base": "https://example.invalid"}}):
            with self.subTest(data=data), self.assertRaises(dp.SetupError):
                self.config["plugins"]["entries"]["mock-review"] = data
                self.reconcile()
        self.assertEqual(self.commands, [])

    def test_override_cannot_change_runtime_config(self):
        for env in ({"MOCKREVIEW_CONFIG": "/elsewhere"}, {"MOCKREVIEW_LOCAL_BASE": "http://127.0.0.1:8790 #other"}):
            with self.subTest(env=env), patch.dict(os.environ, env), self.assertRaises(dp.SetupError):
                self.reconcile()
        self.assertEqual(self.commands, [])

    def test_native_refusal_is_not_bypassed(self):
        dp.run.side_effect = dp.SetupError("consent required")
        with self.assertRaisesRegex(dp.SetupError, "consent required"):
            self.reconcile()
        self.assertEqual(dp.run.call_count, 1)
        self.assertEqual(self.config["plugins"]["enabled"], [])

    def test_disabling_during_download_is_not_undone(self):
        def user_opt_out(argv, **kwargs):
            self.simulate(argv, **kwargs)
            if argv[3:5] == ["plugins", "install"]:
                self.config["plugins"]["disabled"] = ["mock-review"]
                self.save()

        dp.run.side_effect = user_opt_out
        with self.assertRaisesRegex(dp.SetupError, "disabled"):
            self.reconcile()
        self.assertIsNone(dp.installed_dir(self.home, "mock-review"))
        self.assertEqual(self.config["plugins"]["entries"], {})
        self.assertNotIn("mock-review", self.config["plugins"]["enabled"])
        self.assertEqual(self.config["plugins"]["disabled"], ["mock-review"])


if __name__ == "__main__":
    unittest.main()
