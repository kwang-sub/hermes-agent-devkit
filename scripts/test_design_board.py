"""Local-only CLI, health and s6 contracts. No Docker, network or real profile."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import design_plugins as dp
else:
    import design_plugins as dp


class BoardTest(unittest.TestCase):
    def setUp(self):
        for mock in (patch.dict(os.environ, {"HERMES_HOME": "/opt/data"}, clear=True),
                     patch.object(os, "geteuid", return_value=10000)):
            mock.start()
            self.addCleanup(mock.stop)
        self.native = [sys.executable, "-p", "default"]
        self.output = io.StringIO()

    def invoke(self, mode):
        with contextlib.redirect_stdout(self.output), contextlib.redirect_stderr(self.output):
            return dp.main([mode, "--hermes", sys.executable])

    def test_identity_and_status_required_without_redirect(self):
        with patch.object(dp.http.client, "HTTPConnection") as factory:
            connection = factory.return_value
            response = connection.getresponse.return_value
            for status, body, ok in [
                    (200, b'{"ok":true,"service":"mock-review"}', True),
                    (200, b'{"ok":1,"service":"mock-review"}', False),
                    (200, b'{"ok":true,"service":"dashboard"}', False),
                    (200, b'{"ok":true,"service":"mock-review"}' + b' ' * 4096, False),
                    (200, b'null', False), (200, b'not json', False),
                    (302, b'{"ok":true,"service":"mock-review"}', False)]:
                response.status, response.read.return_value = status, body
                self.assertIs(dp.board_healthy(), ok)
            connection.request.side_effect = ConnectionResetError()
            self.assertFalse(dp.board_healthy())
            factory.assert_called_with("127.0.0.1", 8790, timeout=2)
            connection.request.assert_called_with("GET", "/healthz")
            self.assertEqual(connection.close.call_count, factory.call_count)

    def test_preflight_does_not_install_or_serve(self):
        with patch.object(dp, "check_review_plugin"), patch.object(dp, "run") as run, \
             patch.object(dp, "board_healthy", side_effect=[True, False]), \
             patch.object(dp, "reconcile") as reconcile:
            self.assertEqual(self.invoke("preflight"), 0)
            run.assert_called_once_with(self.native + ["mockreview", "create", "--help"], capture=True, timeout=60)
            self.assertEqual(self.invoke("preflight"), 1)
            self.assertIn("/healthz", self.output.getvalue())
            reconcile.assert_not_called()

    def test_missing_cli_stops_before_http(self):
        with patch.object(dp, "check_review_plugin"), patch.object(dp, "run", side_effect=dp.SetupError("exit 2")), \
             patch.object(dp, "board_healthy") as health:
            self.assertEqual(self.invoke("preflight"), 1)
            self.assertIn("mockreview create --help", self.output.getvalue())
            health.assert_not_called()

    def test_explicit_opt_out_inhibits_cli_and_boot(self):
        with patch.object(dp, "run", return_value="Hermes 0.22.0"), patch.object(dp, "reconcile", return_value=False), \
             patch.object(dp, "check_review_cli") as cli, patch.object(dp, "installed_dir", return_value=None), \
             patch.object(dp, "plugin_disabled", return_value=True), patch.object(dp.os, "execv") as start:
            self.assertEqual(self.invoke("ensure"), 20)
            self.assertEqual(self.invoke("serve"), 78)
            cli.assert_not_called()
            start.assert_not_called()

    def test_ensure_checks_cli_before_service_activation(self):
        with patch.object(dp, "run", return_value="Hermes Agent v0.22.0\nPython: 3.12.2") as run, \
             patch.object(dp, "reconcile", return_value=True), patch.object(dp, "board_healthy", return_value=False):
            self.assertEqual(self.invoke("ensure"), 0)
            self.assertEqual(run.call_args.args[0], self.native + ["mockreview", "create", "--help"])

    def test_old_hermes_cannot_pass_on_python_version(self):
        with patch.object(dp, "run", return_value="Hermes Agent v0.21.9\nPython: 3.12.2"), \
             patch.object(dp, "reconcile") as reconcile:
            self.assertEqual(self.invoke("ensure"), 1)
            reconcile.assert_not_called()

    def test_unrelated_missing_plugin_does_not_hide_board_health(self):
        with patch.object(dp, "installed_dir", side_effect=lambda h, n: Path(n) if n == "mock-review" else None), \
             patch.object(dp, "check_config"), patch.object(dp, "plugin_disabled", return_value=False), \
             patch.object(dp, "plugin_enabled", return_value=True), patch.object(dp, "verify_pin"), \
             patch.object(dp, "check_review_cli"), patch.object(dp, "board_healthy", return_value=True):
            self.assertEqual(self.invoke("status"), 1)
            status = json.loads(self.output.getvalue())
            self.assertFalse(status["static_installation_ready"])
            self.assertTrue(status["mockreview_cli"])
            self.assertTrue(status["container_health"])

    def test_s6_slot_requires_this_containers_authorization_and_boot_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = (dp.ROOT / "docker/devkit-review.sh").read_text()
            script = script.replace("/var/lib/devkit", tmp).replace("/run/devkit-ready", str(root / "ready"))
            script = script.replace("/package/admin/s6/command/s6-svc", "/bin/echo")
            script = script.replace("/command/s6-setuidgid", "/bin/echo").replace("cd /opt/data", "cd " + tmp)
            def service(*args):
                return subprocess.run(["sh", "-c", script, "test", *args], text=True, capture_output=True)
            self.assertNotEqual(service("start").returncode, 0)
            (root / "ready").touch()
            self.assertEqual(service("run").returncode, 78)
            self.assertEqual(service("finish", "78").returncode, 125)
            self.assertEqual(service("start").stdout.strip(), "-u /run/service/devkit-mock-review")
            for _ in range(2):
                self.assertEqual(service("run").stdout.strip(),
                                 "hermes /opt/hermes/.venv/bin/python /opt/devkit/scripts/design_plugins.py serve")
            self.assertEqual(service("stop").stdout.strip(), "-d /run/service/devkit-mock-review")
            self.assertEqual(service("run").returncode, 78)


if __name__ == "__main__":
    unittest.main()
