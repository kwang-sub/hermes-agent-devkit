#!/usr/bin/env python3
"""Ensure scope optimization cannot silently skip implementation regressions."""
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import subprocess
import run_regression_tests as runner


class RegressionSelectionTest(unittest.TestCase):
    def setUp(self):
        self.core = runner.ROOT / 'scripts/test_devkit_session_approval.py'
        self.related = runner.ROOT / 'custom-skills/shared/dev-node-dependencies/tests/test_node_runtime.py'
        self.unrelated = runner.ROOT / 'scripts/test_unrelated_fixture.py'
        self.suites = [self.core, self.related, self.unrelated]

    def select(self, changed):
        with patch.object(Path, 'read_text', return_value=''):
            return runner.select_suites(self.suites, changed)

    def test_skill_only_selects_related_and_core(self):
        self.assertEqual(set(self.select(['custom-skills/shared/dev-node-dependencies/SKILL.md'])),
                         {self.core, self.related})

    def test_implementation_shared_policy_and_unknown_run_all(self):
        for paths in (None, [], ['AGENTS.md'], ['shared/AGENTS.common.md'],
                      ['scripts/update.py'], ['docs/guide.md', 'Dockerfile']):
            with self.subTest(paths=paths):
                self.assertEqual(self.select(paths), self.suites)

    def test_name_status_fallback(self):
        for stdout, expected in [('M\0docs/guide.md\0', ['docs/guide.md']),
                                 ('D\0docs/guide.md\0', None),
                                 ('A\0docs/guide.md\0', None),
                                 ('', None)]:
            with patch.object(subprocess, 'run', return_value=Mock(stdout=stdout)):
                self.assertEqual(runner.changed_paths('base'), expected)
        with patch.object(subprocess, 'run', side_effect=OSError):
            self.assertIsNone(runner.changed_paths('base'))


if __name__ == '__main__':
    unittest.main()
