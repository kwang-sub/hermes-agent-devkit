import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import devkit_default_profile as profile


@patch.dict(os.environ, JETBRAINS_MCP_PORT='', DATAGRIP_MCP_PORT='')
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


@patch.dict(os.environ, DATAGRIP_MCP_PORT='')
class JetBrainsTests(unittest.TestCase):
    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342')
    def test_default_tools_and_legacy_upgrade(self):
        code = ['get_project_modules', 'get_project_dependencies', 'get_symbol_info',
                'search_symbol', 'analyze_calls', 'get_file_problems']
        schema = ['list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
                  'list_schema_objects', 'get_database_object_description']
        expected = code + schema + ['test_database_connection', 'introspect_schema']
        for old in (None, code, code + schema):
            with self.subTest(old=old):
                servers = {}
                if old:
                    servers['jetbrains'] = profile.jetbrains_server(64342)
                    servers['jetbrains']['tools']['include'] = old
                config = {'mcp_servers': servers}
                profile.configure_jetbrains(config)
                self.assertEqual(servers['jetbrains']['tools']['include'], expected)
                profile.configure_jetbrains(config)
                self.assertEqual(servers['jetbrains']['tools']['include'], expected)

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='')
    def test_metadata_requires_port_and_respects_custom_filters(self):
        managed = profile.jetbrains_server(64342)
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
                self.assertEqual(len(server['tools']['include']), 13)
                self.assertFalse(server['tools']['resources'] or server['tools']['prompts'])
                self.assertFalse(profile.configure(root)['default_config_changed'])
            os.environ['JETBRAINS_MCP_PORT'] = ''
            profile.configure(root)
            self.assertEqual(profile.mapping(path), original)

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342')
    def test_upgrade_only_original_server(self):
        old = profile.jetbrains_server(64342)
        old['tools']['include'] = old['tools']['include'][:6]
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

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342', DATAGRIP_MCP_PORT='64343')
    def test_independent_db_only_endpoint_and_swapped_ports(self):
        expected = ['list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
                    'list_schema_objects', 'get_database_object_description', 'test_database_connection',
                    'introspect_schema']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for idea_port, db_port in [('64342', '64343'), ('64343', '64342'), ('', '64342')]:
                os.environ.update(JETBRAINS_MCP_PORT=idea_port, DATAGRIP_MCP_PORT=db_port)
                profile.configure(root)
                servers = profile.mapping(root / 'config.yaml')['mcp_servers']
                if idea_port:
                    self.assertEqual(servers['jetbrains'], profile.jetbrains_server(int(idea_port)))
                else:
                    self.assertNotIn('jetbrains', servers)
                db = servers['datagrip']
                self.assertEqual(db['url'], f'http://host.docker.internal:{db_port}/stream')
                self.assertEqual(db['headers'], {'Host': f'127.0.0.1:{db_port}'})
                self.assertEqual(db['tools'], {'include': expected, 'resources': False, 'prompts': False})
                self.assertFalse(profile.configure(root)['default_config_changed'])

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342', DATAGRIP_MCP_PORT='64343')
    def test_datagrip_disabled_invalid_or_colliding_removes_only_managed_endpoint(self):
        for value in ('', '0', '65536', '64342', '64343/stream', '123@other'):
            with self.subTest(port=value):
                config = {'mcp_servers': {}}
                profile.configure_jetbrains(config)
                self.assertIn('datagrip', config['mcp_servers'])
                with patch.dict(os.environ, DATAGRIP_MCP_PORT=value):
                    profile.configure_jetbrains(config)
                self.assertEqual(config['mcp_servers'], {'jetbrains': profile.jetbrains_server(64342)})

    @patch.dict(os.environ, JETBRAINS_MCP_PORT='64342', DATAGRIP_MCP_PORT='64343')
    def test_datagrip_preserves_custom_servers_without_disabling_intellij(self):
        limited = profile.jetbrains_server(64343, db_only=True)
        limited['tools']['include'] = ['list_database_connections']
        for name, entry in [('datagrip', limited), ('DataGrip', {'command': 'custom'}),
                            ('datagrip', dict(profile.jetbrains_server(64343, db_only=True), enabled=False)),
                            ('another', {'url': 'http://host.docker.internal:64343/stream/'})]:
            with self.subTest(name=name):
                config = {'mcp_servers': {name: entry}}
                profile.configure_jetbrains(config)
                self.assertEqual(config['mcp_servers'], {name: entry, 'jetbrains': profile.jetbrains_server(64342)})

    def test_code_analysis_is_optional_and_uses_the_mounted_guide(self):
        root = Path(__file__).resolve().parents[1]
        guide = Path('shared/references/jetbrains-code-analysis.md')
        text = (root / guide).read_text(encoding='utf-8')
        for name in profile.JETBRAINS_CODE_TOOLS:
            self.assertIn(f'`{name}`', text)
        for skill in ('dev-project-pattern', 'dev-spring-feature', 'dev-spring-test', 'dev-change-review'):
            with self.subTest(skill=skill):
                path, = (root / 'custom-skills').glob(f'*/{skill}/SKILL.md')
                _, header, body = path.read_text(encoding='utf-8').split('---', 2)
                self.assertIn(f'/opt/data/{guide.as_posix()}', body)
                self.assertIn(f'`{skill}`', text)
                required = profile.yaml.safe_load(header)['metadata']['hermes']['requires_tools']
                self.assertFalse(any('jetbrains' in tool or tool.startswith('mcp') for tool in required))
                self.assertFalse(any(name in body for name in profile.JETBRAINS_CODE_TOOLS))

    def test_skills_reference_the_mounted_metadata_guide(self):
        root = Path(__file__).resolve().parents[1]
        guide = Path('shared/references/jetbrains-db-metadata.md')
        text = (root / guide).read_text(encoding='utf-8')
        for name in profile.jetbrains_server(64342)['tools']['include'][len(profile.JETBRAINS_CODE_TOOLS):]:
            self.assertIn(f'`{name}`', text)
        for skill in ('dev-session-policy', 'dev-db-schema', 'dev-db-query', 'dev-db-performance',
                      'dev-db-migration', 'dev-spring-data', 'dev-infra-topology', 'dev-project-pattern'):
            with self.subTest(skill=skill):
                path, = (root / 'custom-skills').glob(f'*/{skill}/SKILL.md')
                self.assertIn(f'/opt/data/{guide.as_posix()}', path.read_text(encoding='utf-8'))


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
        self.assertEqual(result['plugins']['enabled'], ['mine', 'devkit-session-pins', 'devkit-paths'])
        self.assertEqual(profile.desired(result, '/skills'), result)
        cfg['plugins']['disabled'] = ['devkit-session-pins']
        self.assertEqual(profile.desired(cfg, '/skills')['plugins']['enabled'], ['mine', 'devkit-paths'])
        cfg['plugins']['disabled'] = ['devkit-paths', 'devkit-session-pins']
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

    def test_host_project_argument_only(self):
        args = {'projectPath': '/projects/nextapp', 'filePath': 'src/App.java',
                'queryText': 'select /projects/nextapp', 'connectionId': 'db'}
        result = self.hook('mcp__jetbrains__list_database_connections', args)
        self.assertEqual(result, {'action': 'modify', 'args': {'projectPath': 'D:/Workspace/nextapp'}})
        self.assertEqual(args['projectPath'], '/projects/nextapp')
        self.assertEqual(self.hook('mcp__datagrip__list_database_connections', args), result)
        for tool in ('mcp__datagrip_remote__read', 'mcp__jetbrains_remote__read', 'mcp__context7__query-docs', 'terminal'):
            self.assertIsNone(self.hook(tool, args))
        for value in ('D:/Workspace/demo', 'src/demo', 'https://example.org', None):
            self.assertIsNone(self.hook('mcp__jetbrains__get_file_problems', {'projectPath': value}))
        self.assertIsNone(self.hook('mcp__jetbrains__get_file_problems', {'filePath': 'src/App.java'}))

    def test_code_analysis_preserves_the_worktree_and_relative_file(self):
        args = {'projectPath': '/projects/.worktrees/demo/feature', 'filePath': 'src/App.java'}
        for name in profile.JETBRAINS_CODE_TOOLS:
            with self.subTest(tool=name):
                result = self.hook(f'mcp__jetbrains__{name}', args)
                self.assertEqual(result, {'action': 'modify', 'args': {
                    'projectPath': 'D:/Workspace/.worktrees/demo/feature'}})
                self.assertEqual(args['filePath'], 'src/App.java')

    def test_bidirectional_mounts_without_plugin(self):
        from devkit_mount_paths import to_container, to_host
        for source, target in [('D:/Workspace', '/projects'),
                               ('D:/Workspace/한글 프로젝트', '/projects/한글 프로젝트'),
                               ('C:/Users/me/AppData/Local/Temp/demo', '/mnt/c/Users/me/AppData/Local/Temp/demo')]:
            self.assertEqual(to_container(source), target)
            self.assertEqual(to_host(target), source)
        self.assertEqual(to_host('file:///projects/a%20b'), 'D:/Workspace/a b')
        os.environ['HERMES_WINDOWS_TEMP_CONTAINER_PATH'] = '/projects/cache'
        self.assertEqual(to_host('/projects/cache/a'), 'C:/Users/me/AppData/Local/Temp/a')
        with self.assertRaises(ValueError):
            to_host('/projects/cache/a', writing=True)
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(to_host('/projects/demo'))

    def test_host_path_escape_and_unmapped_container_path(self):
        for path in ('/projects-old', '/Projects/demo', '/projects/../secret', '/etc',
                     'file:///projects/%2e%2e/x', '/projects/D:/secret', r'/projects/..\secret'):
            with self.subTest(path=path):
                for server in ('jetbrains', 'datagrip'):
                    result = self.hook(f'mcp__{server}__list_database_connections', {'projectPath': path})
                    self.assertEqual(result['action'], 'block')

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
    def test_native_session_pin_round_trip(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            profile.configure(Path(tmp))
            subprocess.run([sys.executable, '-c', """
from hermes_cli.plugin_command_dispatch import invoke_plugin_command
from hermes_cli.plugins import discover_plugins, get_plugin_command_handler
from persistence.conversation.sessions import NewSession
from persistence_assembly import open_persistence, profile_scope

discover_plugins(force=True)
target, recent = '20261201_100000_11111111', '20261201_110000_22222222'
with open_persistence(profile_scope()) as store:
    for sid in (target, recent):
        store.sessions.create(NewSession(session_id=sid, source='cli'))
    store.sessions.set_title(target, '차곡 개발')

def run(name, sid):
    handler = get_plugin_command_handler(name)
    assert handler, name
    return invoke_plugin_command(handler, '', platform='cli', session_id=sid, session_key=sid, source=None)

run('pin', target)
run('pin', target)
listing = run('pins', recent)
assert '차곡 개발' in listing and listing.count('/resume ' + target) == 1 and recent not in listing, listing
with open_persistence(profile_scope()) as store:
    assert store.sessions.get(target).pinned and not store.sessions.get(recent).pinned
run('unpin', target)
assert '고정한 세션이 없습니다' in run('pins', recent)
with open_persistence(profile_scope()) as store:
    assert not store.sessions.get(target).pinned and store.sessions.get_title(target) == '차곡 개발'
"""], env=dict(os.environ, HERMES_HOME=tmp), check=True, timeout=60)

    def test_native_discovery_and_dispatch(self):
        # Run in a fresh process so the mocked profile does not affect other CLI tests.
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HERMES_HOME=tmp, HERMES_HOST_WORKSPACE_PATH='D:/workspace', JETBRAINS_MCP_PORT='64342',
                       DATAGRIP_MCP_PORT='64343', HERMES_CONTAINER_WORKSPACE_PATH='/workspace', CONTEXT7_API_KEY='')
            with patch.dict(os.environ, env):
                profile.configure(Path(tmp))
            subprocess.run([sys.executable, '-c', """
from hermes_cli.plugins import discover_plugins, _dispatch_pre_tool_call_hooks
from tools.mcp.handlers import _make_tool_filter
from tools.mcp.schema import mcp_prefixed_tool_name
from tools.mcp.transport import _load_mcp_config
discover_plugins(force=True)
blocked, args = _dispatch_pre_tool_call_hooks('read_file', {'path': 'D:/workspace/src/App.java'})
assert not blocked and args['path'] == '/workspace/src/App.java', (blocked, args)
blocked, args = _dispatch_pre_tool_call_hooks('read_file', {'path': 'E:/unmounted'})
assert blocked, 'unmounted drive was accepted'
for server, tool in [('jetbrains', 'list_database_connections'), ('jetbrains', 'get_file_problems'),
                     ('datagrip', 'list_database_connections')]:
    original = {'projectPath': '/workspace/nextapp', 'filePath': 'src/App.java'}
    blocked, args = _dispatch_pre_tool_call_hooks(mcp_prefixed_tool_name(server, tool), original)
    assert not blocked and args == {'projectPath': 'D:/workspace/nextapp', 'filePath': 'src/App.java'}, (blocked, args)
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
db = _load_mcp_config()['datagrip']
assert db['url'] == 'http://host.docker.internal:64343/stream'
assert db['headers'] == {'Host': '127.0.0.1:64343'}
assert len(db['tools']['include']) == 7
db_allowed = _make_tool_filter('datagrip', db)
allowed = _make_tool_filter('jetbrains', idea)
for name in ('get_project_modules', 'get_project_dependencies', 'get_symbol_info',
             'get_file_problems', 'analyze_calls', 'search_symbol'):
    assert allowed(name) and not db_allowed(name), name
assert len(idea['tools']['include']) == 13
for name in ('list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
             'list_schema_objects', 'get_database_object_description', 'test_database_connection',
             'introspect_schema'):
    assert allowed(name) and db_allowed(name), name
for name in ('execute_terminal_command', 'execute_run_configuration', 'apply_patch',
             'rename_refactoring', 'execute_sql_query', 'build_project', 'tool', 'unknown',
             'execute_tool', 'execute_cross_db_query', 'preview_table_data', 'fetch_query_result',
             'list_recent_sql_queries', 'cancel_sql_query', 'create_database_connection',
             'edit_database_connection', 'delete_database_connection'):
    assert not allowed(name) and not db_allowed(name), name
"""], env=env, check=True, timeout=60)


if __name__ == '__main__':
    unittest.main()
