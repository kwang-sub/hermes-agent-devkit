#!/usr/bin/env python3
"""Test optional image-patch rollback without an upstream Hermes checkout."""
from pathlib import Path
import sys
import tempfile
import unittest
from apply_optional_hermes_patch import apply_patch


class OptionalPatchTest(unittest.TestCase):
    def test_failure_restores_original_and_removes_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'hermes_cli/cli_agent_setup_mixin.py'
            helper = root / 'hermes_cli/devkit_approval_render.py'
            source.parent.mkdir()
            source.write_text('original')
            source.chmod(0o640)
            command = [sys.executable, '-c',
                       'from pathlib import Path; import sys; '
                       'Path(sys.argv[1]).write_text("changed"); '
                       'Path(sys.argv[2]).write_text("new"); sys.exit(1)',
                       str(source), str(helper)]
            for strict in (False, True):
                self.assertEqual(apply_patch(root, 'approval-render', command, strict), int(strict))
                self.assertEqual(source.read_text(), 'original')
                self.assertEqual(source.stat().st_mode & 0o777, 0o640)
                self.assertFalse(helper.exists())

    def test_success_retains_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'hermes_cli/cli_agent_setup_mixin.py'
            source.parent.mkdir()
            source.write_text('original')
            command = [sys.executable, '-c', 'from pathlib import Path; import sys; Path(sys.argv[1]).write_text("patched")', str(source)]
            self.assertEqual(apply_patch(root, 'approval-render', command, True), 0)
            self.assertEqual(source.read_text(), 'patched')


if __name__ == '__main__':
    unittest.main()
