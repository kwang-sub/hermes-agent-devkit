#!/usr/bin/env python3
"""Bulk diff and Windows line-ending regression tests."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

DIFF_CHECK = ROOT / "scripts" / "hermes-diff-check.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          text=True, capture_output=True).stdout.strip()


class DiffCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        git(self.repo, "config", "user.email", "test@example.invalid")
        git(self.repo, "config", "user.name", "DevKit Test")
        git(self.repo, "config", "core.autocrlf", "false")
        (self.repo / "eol.txt").write_bytes(b"unchanged\n")
        (self.repo / "changed file.txt").write_bytes(b"original\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "base")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_bulk_whitespace_rejects_only_true_trailing_blanks(self) -> None:
        (self.repo / "eol.txt").write_bytes(b"unchanged\r\n")
        (self.repo / "changed file.txt").write_bytes(b"updated \r\n")
        command = [
            sys.executable, str(DIFF_CHECK), "--repo", str(self.repo),
            "--tracked", "changed file.txt", "--tracked", "eol.txt",
        ]
        proc = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("changed file.txt:1: trailing whitespace", proc.stdout)
        self.assertIn("WHITESPACE_ERROR_COUNT=1", proc.stdout)
        (self.repo / "changed file.txt").write_bytes(b"updated\r\n")
        proc = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
