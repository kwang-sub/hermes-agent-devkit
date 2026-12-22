"""Exercise both cache wrappers from an isolated DevKit installation."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class VerificationCommonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.scripts = self.root / "scripts/verification"
        self.scripts.mkdir(parents=True)
        for script in SOURCE.glob("*.py"):
            shutil.copy2(script, self.scripts)
        self.workspace = self.root / "my project"
        self.workspace.mkdir()
        self.source = self.workspace / "App.java"
        self.source.write_text("class App {}", encoding="utf-8")
        (self.workspace / "pom.xml").touch()
        (self.workspace / "build.gradle").touch()
        self.evidence = self.root / "evidence"
        self.engine = self.root / "engine.py"
        self.engine.write_text(
            "from pathlib import Path\n"
            "if Path('fail-verification').exists():\n"
            "    print('MAVEN_STATUS=BLOCKED')\n"
            "    print('GRADLE_STATUS=FAIL')\n"
            "    raise SystemExit(1)\n"
            "if Path('change-during-run').exists():\n"
            "    Path('my project/App.java').write_text('changed')\n"
            "print('MAVEN_STATUS=PASS')\n"
            "print('GRADLE_STATUS=PASS')\n",
            encoding="utf-8",
        )

    def verify(self, tool, scope="App.java", *, expected=0, no_reuse=False):
        result = subprocess.run(
            [
                sys.executable, "-I", "-B", str(self.scripts / f"{tool}_verification_cached.py"),
                "--workspace", str(self.workspace), "--scope-path", scope, "--mode", "COMPILE",
                "--engine", str(self.engine), "--evidence-root", str(self.evidence),
                *(["--no-reuse"] if no_reuse else []),
                *(["--", "-B", "compile"] if tool == "maven" else []),
            ],
            cwd=self.root, text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_scopes_are_tool_specific_and_common_code_invalidates_both(self):
        for tool, build_input in (("maven", "pom.xml"), ("gradle", "build.gradle")):
            with self.subTest(tool=tool):
                run = self.verify(tool)
                self.assertIn(f"VERIFICATION_SCOPE_PATHS=App.java,{build_input}\n", run.stdout)
                self.assertIn("VERIFICATION_EVIDENCE=REUSED", self.verify(tool).stdout)
        (self.workspace / "build.gradle").write_text("plugins {}", encoding="utf-8")
        self.assertIn("VERIFICATION_EVIDENCE=EXECUTED", self.verify("gradle").stdout)
        self.assertIn("VERIFICATION_EVIDENCE=REUSED", self.verify("maven").stdout)
        with (self.scripts / "verification_common.py").open("a", encoding="utf-8") as script:
            script.write("\n# new version\n")
        for tool in ("maven", "gradle"):
            self.assertIn("VERIFICATION_EVIDENCE=EXECUTED", self.verify(tool).stdout)

    def test_failed_forced_run_discards_the_previous_pass(self):
        flag = self.root / "fail-verification"
        for tool in ("maven", "gradle"):
            with self.subTest(tool=tool):
                self.verify(tool)
                flag.touch()
                failed = self.verify(tool, no_reuse=True, expected=1)
                self.assertIn("VERIFICATION_EVIDENCE=NOT_REUSABLE", failed.stdout)
                flag.unlink()
                self.assertIn("VERIFICATION_EVIDENCE=EXECUTED", self.verify(tool).stdout)

    def test_invalid_evidence_is_replaced_and_maven_permissions_retained(self):
        self.verify("maven")
        receipt, = self.evidence.rglob("*.json")
        for invalid in (b"[]", b"{", b"\xff", b'{"status":"PASS"}'):
            receipt.write_bytes(invalid)
            self.assertIn("VERIFICATION_EVIDENCE=EXECUTED", self.verify("maven").stdout)
            if os.name == "posix":
                self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)

    def test_rejects_outside_and_missing_files_before_verification(self):
        for scope in ("../engine.py", str(self.engine), "missing.java", "."):
            with self.subTest(scope=scope):
                self.assertIn("ERROR: scope path", self.verify("gradle", scope, expected=2).stderr)
        self.assertFalse(self.evidence.exists())

    def test_auto_scope_cannot_follow_symlink_outside_workspace(self):
        try:
            (self.workspace / "mvnw").symlink_to(self.engine)
        except OSError as exc:
            self.skipTest(f"symlink unavailable: {exc}")
        self.assertIn("escapes workspace", self.verify("maven", expected=2).stderr)

    def test_changes_during_run_invalidate_prior_pass(self):
        for tool in ("maven", "gradle"):
            with self.subTest(tool=tool):
                self.verify(tool)
                self.source.write_text("class Updated {}", encoding="utf-8")
                flag = self.root / "change-during-run"
                flag.touch()
                self.assertIn("VERIFICATION_EVIDENCE=INVALIDATED", self.verify(tool, expected=2).stdout)
                self.assertFalse(list(self.evidence.rglob("*.json")))
                flag.unlink()


if __name__ == "__main__":
    unittest.main()
