"""게시와 정리 진입점의 공통 검사 및 독립 배포 검증."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


GIT_SKILLS = Path(__file__).resolve().parents[2]
PUBLISH = GIT_SKILLS / "dev-git-publish/scripts"
CLEANUP = GIT_SKILLS / "dev-git-cleanup/scripts"
SHARED = GIT_SKILLS.parent / "_lib/devkit_git.py"
with patch.object(sys, "path", [str(PUBLISH), str(CLEANUP), *sys.path]):
    import cleanup_lib as cleanup
    import pr_publish_lib as publish


class GitChecksTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root)

    def test_only_unstaged_utf8_line_endings_are_noise(self):
        original = {
            "한 글.txt": "가\n".encode(), "windows": b"x\r\n", "binary": b"x\0\n",
            "invalid": b"\xff\n", "space": b"x\n", "staged": b"x\n", "mixed": b"x\n",
        }
        for name, data in original.items():
            (self.root / name).write_bytes(data)
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base")
        for name, data in original.items():
            (self.root / name).write_bytes(data.replace(b"\n", b"\r\n"))
        (self.root / "windows").write_bytes(b"x\n")
        (self.root / "space").write_bytes(b"x \r\n")
        (self.root / "mixed").write_bytes(b"changed\n")
        self.git("add", "staged", "mixed")
        (self.root / "mixed").write_bytes(b"changed\r\n")
        (self.root / "new").write_bytes(b"x\r\n")
        pending = self.git("diff", "--cached", "--binary")
        for semantic, noise in (publish.classify_changed_rows(self.root, []), cleanup.classify_worktree_status(self.root)):
            self.assertEqual({row[1] for row in noise}, {"한 글.txt", "windows"})
            self.assertEqual({row[1] for row in semantic}, {"binary", "invalid", "space", "staged", "mixed", "new"})
        self.assertEqual(self.git("diff", "--cached", "--binary"), pending)
        self.assertEqual((self.root / "mixed").read_bytes(), b"changed\r\n")

    @unittest.skipIf(os.name == "nt", "Symlinks require explicit privileges on Windows")
    def test_symlink_to_equivalent_content_is_not_noise(self):
        tracked = self.root / "file"
        tracked.write_bytes(b"x\n")
        self.git("add", "file")
        tracked.unlink()
        (self.root / "target").write_bytes(b"x\r\n")
        tracked.symlink_to("target")
        for lib in (publish, cleanup):
            self.assertFalse(lib.is_eol_only_worktree_change(self.root, (" M", "file", None)))

    def test_head_failure_keeps_skill_specific_error(self):
        for lib, error in ((publish, publish.PublishError), (cleanup, cleanup.CleanupError)):
            with self.assertRaises(error):
                lib.head_sha(self.root)

    def test_standalone_bundles_never_import_from_target_or_pythonpath(self):
        (self.root / "devkit_git.py").write_text("raise AssertionError('untrusted helper')")
        for original, entry in ((PUBLISH, "prepare_publish.py"), (CLEANUP, "prepare_cleanup.py")):
            scripts = self.root / original.parent.name / "scripts"
            shutil.copytree(original, scripts, ignore=shutil.ignore_patterns("__pycache__"))
            command = [sys.executable, str(scripts / entry), "--help"]
            env = {**os.environ, "PYTHONPATH": str(self.root)}
            missing = subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True)
            self.assertEqual(missing.returncode, 2, missing.stderr)
            self.assertIn("STATUS=blocked", missing.stderr)
            self.assertIn("devkit_git.py", missing.stderr)
            shutil.copyfile(SHARED, scripts / SHARED.name)
            bundled = subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True)
            self.assertEqual(bundled.returncode, 0, bundled.stderr)


if __name__ == "__main__":
    unittest.main()
