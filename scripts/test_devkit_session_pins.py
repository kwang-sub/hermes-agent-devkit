"""Exercise the plugin contract without touching an installed Hermes profile."""
import importlib.util
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import devkit_default_profile as profile


class SessionPinTests(unittest.TestCase):
    def setUp(self):
        plugin = Path(__file__).resolve().parents[1] / 'plugins/devkit-session-pins/__init__.py'
        spec = importlib.util.spec_from_file_location('devkit_session_pins', plugin)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.commands = {}

        def register_command(name, handler, description):
            self.commands[name] = handler

        module.register(SimpleNamespace(register_command=register_command))
        self.api = MagicMock()
        self.writer = self.api.open_persistence.return_value.__enter__.return_value.sessions
        self.reader = self.api.open_persistence_reader.return_value.__enter__.return_value.sessions
        self.enterContext(patch.dict(sys.modules, {
            'persistence_assembly': self.api,
            'persistence.conversation.sessions': SimpleNamespace(SessionQuery=dict, SessionWindow=dict),
        }))

    def test_profile_enables_pins_without_windows_mounts_and_respects_opt_out(self):
        with patch.dict(os.environ, HERMES_HOST_WORKSPACE_PATH=''):
            original = {'plugins': {'enabled': ['personal']}, 'quick_commands': {'custom': {}}}
            cfg = profile.desired(original, '/skills')
            self.assertEqual(cfg['plugins']['enabled'], ['personal', 'devkit-session-pins'])
            self.assertEqual(cfg['quick_commands'], original['quick_commands'])
            self.assertEqual(profile.desired(cfg, '/skills'), cfg)
            original['plugins']['disabled'] = ['devkit-session-pins']
            self.assertEqual(profile.desired(original, '/skills')['plugins'], original['plugins'])

    def test_only_requested_commands_and_exact_calling_session(self):
        self.assertEqual(set(self.commands), {'pin', 'pins', 'unpin'})
        for name, flag in [('pin', True), ('unpin', False)]:
            for origin in ('cli', 'local'):
                self.commands[name]('', session_id='current', platform=origin)
                self.writer.set_pinned.assert_called_once_with('current', flag)
                self.writer.reset_mock()
        self.api.open_persistence.assert_called_with(self.api.profile_scope.return_value)

    def test_deny_other_targets_remote_callers_and_missing_context_before_open(self):
        for handle in self.commands.values():
            for origin in ('telegram', 'discord', '', None):
                self.assertIn('로컬', handle('', session_id='current', platform=origin))
            self.assertIn('인자 없이', handle('other', session_id='current', platform='cli'))
        for name in ('pin', 'unpin'):
            self.assertIn('첫 대화', self.commands[name]('', platform='cli'))
        self.api.profile_scope.assert_not_called()

    def test_no_store_or_unsaved_chat_never_creates_a_session(self):
        self.api.store_exists.return_value = False
        self.assertIn('첫 대화', self.commands['pin']('', platform='cli', session_id='new'))
        self.assertIn('없습니다', self.commands['pins']('', platform='cli'))
        self.api.open_persistence.assert_not_called()
        self.api.open_persistence_reader.assert_not_called()
        self.api.store_exists.return_value = True
        self.writer.set_pinned.return_value = False
        self.assertIn('첫 대화', self.commands['pin']('', platform='cli', session_id='new'))
        self.writer.create.assert_not_called()

    def test_list_keeps_all_pins_without_reading_previews_or_marking_recent_as_pinned(self):
        def row(key, title, pinned):
            return SimpleNamespace(session=SimpleNamespace(session_id=key, title=title, pinned=pinned))

        self.reader.list_sessions.return_value = [
            row('recent', 'unrelated', False), row('aa', '차곡 개발', True), row('bb', None, True)]
        result = self.commands['pins']('', platform='local', session_id='aa')
        self.assertIn('차곡 개발 (현재)  /resume aa', result)
        self.assertIn('제목 없음  /resume bb', result)
        self.assertNotIn('unrelated', result)
        self.reader.list_sessions.assert_called_once_with(
            {'include_pinned': True, 'exclude_sources': ('tool',)}, {'limit': 1}, include_preview=False)
        self.api.open_persistence_reader.assert_called_once_with(self.api.profile_scope.return_value.profile_dir)
        self.api.open_persistence.assert_not_called()

    def test_empty_and_failure_are_distinct(self):
        self.reader.list_sessions.return_value = []
        self.assertIn('고정한 세션이 없습니다', self.commands['pins']('', platform='cli'))
        self.reader.list_sessions.side_effect = RuntimeError('private details')
        result = self.commands['pins']('', platform='cli')
        self.assertIn('저장소', result)
        self.assertNotIn('private details', result)


if __name__ == '__main__':
    unittest.main()
