import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import devkit_default_profile as profile


class Context7Tests(unittest.TestCase):
    def test_boot_and_key_rotation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, CONTEXT7_API_KEY=''):
            root = Path(tmp)
            path = root / 'config.yaml'
            profile.configure(root)
            original = profile.mapping(path)['mcp_servers']['context7']
            self.assertNotIn('headers', original)
            self.assertEqual(original['tools'], {'include': ['resolve-library-id', 'query-docs'],
                                                  'resources': False, 'prompts': False})
            self.assertEqual(original['timeout'], 30)
            os.environ['CONTEXT7_API_KEY'] = 'secret-for-testing'
            profile.configure(root)
            self.assertIn('Bearer ${CONTEXT7_API_KEY}', path.read_text())
            self.assertNotIn('secret-for-testing', path.read_text())
            os.environ['CONTEXT7_API_KEY'] = 'rotated-value'
            self.assertFalse(profile.configure(root)['default_config_changed'])
            os.environ['CONTEXT7_API_KEY'] = ''
            profile.configure(root)
            self.assertEqual(original, profile.mapping(path)['mcp_servers']['context7'])
            self.assertFalse(profile.configure(root)['default_config_changed'])

    def test_existing_servers(self):
        for key, server in [('context7', {'enabled': False}),
                            ('context7', {'url': 'https://example.invalid'}),
                            ('custom', {'url': profile.CONTEXT7_URL + '/'}),
                            ('custom', {'command': 'npx', 'args': ['@upstash/context7-mcp']})]:
            with self.subTest(key=key), patch.dict(os.environ, CONTEXT7_API_KEY='test'):
                before = {'mcp_servers': {key: server}}
                self.assertEqual(profile.desired(before, '/skills')['mcp_servers'], {key: server})
        cfg = {'mcp_servers': {'other': {'enabled': False}}}
        profile.configure_context7(cfg)
        self.assertIn('context7', cfg['mcp_servers'])
        self.assertFalse(cfg['mcp_servers']['other']['enabled'])
