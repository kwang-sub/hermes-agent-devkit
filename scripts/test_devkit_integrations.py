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


class JetBrainsTests(unittest.TestCase):
    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342', JETBRAINS_MCP_DB_METADATA='')
    def test_metadata_opt_in_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'config.yaml'
            profile.configure(root)
            original = profile.mapping(path)
            base = original['mcp_servers']['jetbrains']['tools']['include']
            self.assertEqual(len(base), 6)
            os.environ['JETBRAINS_MCP_DB_METADATA'] = 'true'
            profile.configure(root)
            servers = profile.mapping(path)['mcp_servers']
            self.assertEqual(set(servers), set(original['mcp_servers']))
            self.assertEqual(servers['context7'], original['mcp_servers']['context7'])
            self.assertEqual(servers['jetbrains']['tools']['include'], base + [
                'list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
                'list_schema_objects', 'get_database_object_description'])
            self.assertFalse(profile.configure(root)['default_config_changed'])
            os.environ['JETBRAINS_MCP_PORT'] = '64343'
            profile.configure(root)
            updated = profile.mapping(path)['mcp_servers']['jetbrains']
            self.assertEqual(updated['headers']['Host'], '127.0.0.1:64343')
            self.assertEqual(updated['tools'], servers['jetbrains']['tools'])
            os.environ['JETBRAINS_MCP_PORT'] = '64342'
            for value in ('false', '', 'typo'):
                os.environ['JETBRAINS_MCP_DB_METADATA'] = value
                profile.configure(root)
                self.assertEqual(profile.mapping(path), original)

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='', JETBRAINS_MCP_DB_METADATA='true')
    def test_metadata_requires_port_and_respects_custom_filters(self):
        managed = profile.jetbrains_server(64342, db_metadata=True)
        config = {'mcp_servers': {'jetbrains': managed}}
        profile.configure_jetbrains(config)
        self.assertEqual(config['mcp_servers'], {})
        os.environ['JETBRAINS_MCP_PORT'] = '64342'
        custom = profile.jetbrains_server(64342)
        custom['tools']['include'] = ['get_file_problems']
        config['mcp_servers']['jetbrains'] = custom
        profile.configure_jetbrains(config)
        self.assertEqual(config['mcp_servers']['jetbrains']['tools']['include'], ['get_file_problems'])


    @patch.dict(os.environ, JETBRAINS_MCP_PORT='')
    def test_boot_enable_change_and_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'config.yaml'
            profile.configure(root)
            original = profile.mapping(path)
            self.assertNotIn('jetbrains', original['mcp_servers'])
            for port in ('64342', '64343'):
                os.environ['JETBRAINS_MCP_PORT'] = port
                profile.configure(root)
                server = profile.mapping(path)['mcp_servers']['jetbrains']
                self.assertEqual(server['url'], f'http://host.docker.internal:{port}/stream')
                self.assertEqual(server['headers'], {'Host': f'127.0.0.1:{port}'})
                self.assertFalse(server['tools']['resources'] or server['tools']['prompts'])
                self.assertFalse(profile.configure(root)['default_config_changed'])
            os.environ['JETBRAINS_MCP_PORT'] = ''
            profile.configure(root)
            self.assertEqual(profile.mapping(path), original)

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342')
    def test_upgrade_only_original_server(self):
        old = profile.jetbrains_server(64342)
        del old['headers']
        servers = {'jetbrains': old}
        profile.configure_jetbrains({'mcp_servers': servers})
        self.assertEqual(servers['jetbrains']['headers'], {'Host': '127.0.0.1:64342'})
        custom = {'Host': 'localhost:64342', 'X-Custom': 'test'}
        servers['jetbrains']['headers'] = custom.copy()
        profile.configure_jetbrains({'mcp_servers': servers})
        self.assertEqual(servers['jetbrains']['headers'], custom)

    def test_invalid_port_does_not_keep_stale_endpoint(self):
        for value in ('0', '-1', '65536', '64342/other', '123@other'):
            with self.subTest(value=value), patch.dict(os.environ, JETBRAINS_MCP_PORT=value):
                config = {'mcp_servers': {'jetbrains': profile.jetbrains_server(64342)}}
                profile.configure_jetbrains(config)
                self.assertEqual(config['mcp_servers'], {})

    def test_preserve_user_servers_and_aliases(self):
        disabled = dict(profile.jetbrains_server(64342), enabled=False)
        alias = {'url': 'http://host.docker.internal:64343/stream/'}
        for key, entry in [('jetbrains', disabled), ('JetBrains', {'command': 'custom'}),
                           ('idea', alias), ('jetbrains', {'url': 'http://localhost:54321/sse'})]:
            with self.subTest(key=key), patch.dict(os.environ, JETBRAINS_MCP_PORT='64343'):
                config = {'mcp_servers': {key: entry}}
                profile.configure_jetbrains(config)
                self.assertEqual(config['mcp_servers'], {key: entry})


class PathTests(unittest.TestCase):
    def setUp(self):
        import importlib.util
        from types import SimpleNamespace
        src = Path(__file__).resolve().parents[1] / 'plugins/devkit-paths/__init__.py'
        spec = importlib.util.spec_from_file_location('devkit_paths', src)
        plugin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(plugin)
        hooks = {}
        plugin.register(SimpleNamespace(register_hook=hooks.__setitem__))
        self.hook = hooks['pre_tool_call']
        self.enterContext(patch.dict(os.environ, {
            'HERMES_HOST_WORKSPACE_PATH': 'D:/Workspace',
            'HERMES_CONTAINER_WORKSPACE_PATH': '/projects',
            'HERMES_HOST_TEMP_PATH': 'C:/Users/me/AppData/Local/Temp',
            'HERMES_WINDOWS_TEMP_CONTAINER_PATH': '/mnt/c/Users/me/AppData/Local/Temp',
        }))

    def test_profile_preserves_user_plugins(self):
        cfg = {'plugins': {'enabled': ['mine']}}
        result = profile.desired(cfg, '/skills')
        self.assertEqual(result['plugins']['enabled'], ['mine', 'devkit-paths'])
        self.assertEqual(profile.desired(result, '/skills'), result)
        cfg['plugins']['disabled'] = ['devkit-paths']
        self.assertEqual(profile.desired(cfg, '/skills')['plugins'], cfg['plugins'])

    def test_workspace(self):
        for prefix in ('d:/workspace/', 'D:\\WORKSPACE\\', '/mnt/d/workspace/',
                       '/run/desktop/mnt/host/d/workspace/', 'file:///D:/Workspace/'):
            for tool in ('read_file', 'write_file', 'patch', 'search_files'):
                with self.subTest(prefix=prefix, tool=tool):
                    original = prefix + '한글 폴더/File.java'
                    args = {'path': original, 'content': 'D:/unchanged'}
                    self.assertEqual(self.hook(tool, args), {'action': 'modify',
                                     'args': {'path': '/projects/한글 폴더/File.java'}})
                    self.assertEqual(args['path'], original)
        self.assertEqual(self.hook('terminal', {'workdir': 'D:/workspace', 'command': 'pwd'}),
                         {'action': 'modify', 'args': {'workdir': '/projects'}})

    def test_only_structured_arguments(self):
        for tool, args in [('terminal', {'command': 'echo D:/Workspace'}),
                           ('patch', {'patch': 'D:/Workspace/a.txt'}),
                           ('mcp_remote', {'path': 'D:/Workspace'}),
                           ('read_file', {'path': './src'}), ('read_file', {'path': '/projects/file'}),
                           ('vision_analyze', {'image_url': 'https://example.org/file.png'})]:
            self.assertIsNone(self.hook(tool, args))

    def test_invalid_paths(self):
        for path in ['E:/missing', 'D:/Workspace-old', '/mnt/d/workspace/../outside',
                     'D:relative', '//host/share/file', 'D:/Workspace/../Workspace']:
            with self.subTest(path=path):
                self.assertEqual(self.hook('read_file', {'path': path})['action'], 'block')

    def test_read_only_temp(self):
        path = 'C:/Users/me/AppData/Local/Temp/test file.png'
        for tool, key in [('vision_analyze', 'image_url'), ('video_analyze', 'video_url')]:
            result = self.hook(tool, {key: path})
            self.assertEqual(result['args'][key], '/mnt/c/Users/me/AppData/Local/Temp/test file.png')
        for tool in ('patch', 'write_file'):
            self.assertEqual(self.hook(tool, {'path': path})['action'], 'block')

    def test_nonstandard_temp_with_nested_binds(self):
        os.environ.update(HERMES_HOST_TEMP_PATH='D:/workspace/temp',
                          HERMES_WINDOWS_TEMP_CONTAINER_PATH='/tmp/readonly')
        self.assertEqual(self.hook('read_file', {'path': 'D:/workspace/temp/x'})['args']['path'],
                         '/tmp/readonly/x')
        self.assertEqual(self.hook('write_file', {'path': 'D:/workspace/temp/x'})['action'], 'block')


@unittest.skipUnless(Path('/opt/hermes/plugins/devkit-paths/plugin.yaml').is_file(),
                     'DevKit image required')
class ImageTests(unittest.TestCase):
    def test_native_discovery_and_dispatch(self):
        for enabled in ('false', 'true'):
            with self.subTest(db_metadata=enabled):
                self.check_native_tools(enabled)

    def check_native_tools(self, enabled):
        # Run in a fresh process so the mocked profile does not affect other CLI tests.
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HERMES_HOME=tmp, HERMES_HOST_WORKSPACE_PATH='D:/workspace', JETBRAINS_MCP_PORT='64342',
                       JETBRAINS_MCP_DB_METADATA=enabled, HERMES_CONTAINER_WORKSPACE_PATH='/workspace', CONTEXT7_API_KEY='')
            with patch.dict(os.environ, env):
                profile.configure(Path(tmp))
            subprocess.run([sys.executable, '-c', """
from hermes_cli.plugins import discover_plugins, _dispatch_pre_tool_call_hooks
from tools.mcp.handlers import _make_tool_filter
from tools.mcp.transport import _load_mcp_config
discover_plugins(force=True)
blocked, args = _dispatch_pre_tool_call_hooks('read_file', {'path': 'D:/workspace/src/App.java'})
assert not blocked and args['path'] == '/workspace/src/App.java', (blocked, args)
blocked, args = _dispatch_pre_tool_call_hooks('read_file', {'path': 'E:/unmounted'})
assert blocked, 'unmounted drive was accepted'
config = _load_mcp_config()['context7']
allowed = _make_tool_filter('context7', config)
assert allowed('resolve-library-id') and allowed('query-docs') and not allowed('unexpected')
idea = _load_mcp_config()['jetbrains']
assert idea['url'] == 'http://host.docker.internal:64342/stream'
import httpx
request = httpx.Request('POST', idea['url'], headers=idea['headers'])
assert request.url.host == 'host.docker.internal'
assert request.headers['host'] == '127.0.0.1:64342'
assert 'Host' not in config.get('headers', {})
allowed = _make_tool_filter('jetbrains', idea)
for name in ('get_project_modules', 'get_project_dependencies', 'get_symbol_info',
             'get_file_problems', 'analyze_calls', 'search_symbol'):
    assert allowed(name), name
import os
for name in ('list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
             'list_schema_objects', 'get_database_object_description'):
    assert allowed(name) == (os.environ['JETBRAINS_MCP_DB_METADATA'] == 'true'), name
for name in ('execute_terminal_command', 'execute_run_configuration', 'apply_patch',
             'rename_refactoring', 'execute_sql_query', 'build_project', 'tool', 'unknown',
             'execute_tool', 'execute_cross_db_query', 'preview_table_data', 'fetch_query_result',
             'list_recent_sql_queries', 'cancel_sql_query', 'create_database_connection',
             'edit_database_connection', 'test_database_connection', 'introspect_schema'):
    assert not allowed(name), name
"""], env=env, check=True, timeout=60)


if __name__ == '__main__':
    unittest.main()
