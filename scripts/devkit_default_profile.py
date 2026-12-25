#!/usr/bin/env python3
"""Transactional default-only migration. No board, OAuth, memory or session writes.

Configure runs at ordinary boot; apply is reserved for explicit legacy migration.
Plan/configure-plan/status are read-only. Backups and a durable journal survive both success and
failure. Legacy role homes are renamed, never deleted or merged with archives.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import closing, contextmanager
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tempfile

try:
    import hermes_yaml as yaml
except ModuleNotFoundError as exc:
    if exc.name != 'hermes_yaml':
        raise
    import yaml

ROLES = ('orchestrator', 'coder', 'reviewer')
RETIRED_LEGACY_PATHS = {
    ('core', 'dev-favorite-session'), ('core', 'dev-project-setup'),
    ('shared', 'dev-analysis-report'), ('shared', 'dev-figma-design'), ('shared', 'dev-design-reference'),
}
RETIRED_ROLE_SKILLS = frozenset(('dev-workflow-orchestrate', 'dev-direct-flow', 'dev-workspace-dispatch',
    'dev-implement-plan', 'dev-code-review', 'dev-review-cycle', 'dev-flow-model-policy',
    'dev-skill-preflight', 'dev-task-recovery', 'dev-project-bootstrap', 'dev-project-resolve',
    'dev-breakdown', 'dev-tech-dispatch', 'sdlc-review'))
RETIRED = RETIRED_ROLE_SKILLS | {name for _, name in RETIRED_LEGACY_PATHS}
TOOLSETS = ('hermes-cli', 'kanban')
AUTOLOAD = 'dev-session-policy'
STATE_DIR = 'devkit-state'
# Historical data stays in place; only new transactions use STATE_DIR.
LEGACY_STATE_DIR = 'devkit-lite'
STATE_DIRS = (LEGACY_STATE_DIR, STATE_DIR)
RENAMED_SKILLS = {
    'dev-lite-session': AUTOLOAD,
    'dev-session': AUTOLOAD,
    'dev-lite-review': 'dev-change-review',
    'dev-review': 'dev-change-review',
    'dev-feature-docs': 'dev-docs-feature',
    'git-pr-publish': 'dev-git-publish',
    'git-workspace-cleanup': 'dev-git-cleanup',
    'dev-infrastructure': 'dev-infra-topology',
    'dev-official-docs-context': 'dev-docs-reference',
    'dev-document-author': 'dev-docs-author',
}

# Frozen locations of the skills shipped before the category layout. Discovery of
# current and future skills is native to Hermes; this table is only for old configs.
MERGED_SKILLS = {
    'dev-api-contract': ('api', 'api/dev-api-spec'),
    'dev-data-feature': ('data', 'workflow/dev-project-pattern'),
    'dev-spring-guidelines': ('backend', 'backend/dev-spring-feature'),
    'dev-frontend-guidelines': ('frontend', 'frontend/dev-frontend-feature'),
}
LEGACY_SKILL_PATHS = {
    (old_group, name): MERGED_SKILLS[name][1] if name in MERGED_SKILLS else f'{category}/{name}'
    for old_group, category, names in (
        ('core', 'workflow', ('dev-session-policy', 'dev-change-review', 'dev-project-pattern', 'dev-work-intake')),
        ('core', 'git', ('dev-git-init', 'dev-git-publish', 'dev-git-cleanup', 'dev-worktree-create', 'dev-worktree-remove')),
        ('core', 'docs', ('dev-docs-feature',)),
        ('shared', 'docs', ('dev-docs-reference', 'dev-docs-author')),
        ('shared', 'api', ('dev-api-contract', 'dev-api-docs', 'dev-api-spec')),
        ('shared', 'backend', ('dev-java-guidelines', 'dev-kotlin-guidelines', 'dev-spring-data',
                               'dev-spring-feature', 'dev-spring-guidelines', 'dev-spring-refactor', 'dev-spring-test')),
        ('shared', 'frontend', ('dev-frontend-feature', 'dev-frontend-guidelines', 'dev-frontend-test',
                                'dev-nextjs-feature', 'dev-node-dependencies', 'dev-typescript-guidelines', 'dev-ui-ux')),
        ('shared', 'data', ('dev-data-feature', 'dev-data-modeling', 'dev-db-migration',
                            'dev-db-performance', 'dev-db-query', 'dev-db-schema')),
        ('shared', 'infra', ('dev-infra-topology',)),
    )
    for name in names
}


def safe_path(root: Path, relative: str) -> Path:
    """Reject symlink ancestors, not just the final entry (including broken links)."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Persistent data root must be an existing non-symlink directory')
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('Invalid managed relative path')
    p = root
    for part in rel.parts:
        p /= part
        if p.is_symlink():
            raise ValueError('Symlink in managed migration path: ' + relative)
    return p


def mapping(path: Path) -> dict:
    if not path.exists():
        return {}
    if not path.is_file():
        raise ValueError('Configuration must be a regular file')
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError('Configuration must be a YAML mapping')
    return data


def list_value(data: dict, key: str) -> list[str]:
    value = data.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
        raise ValueError('Expected a string list: ' + key)
    return value


def fields(doc: dict) -> dict:
    skills = doc.get('skills') or {}
    if not isinstance(skills, dict):
        raise ValueError('skills must be a mapping')
    return {'dirs': list_value(skills, 'external_dirs'),
            'autoload': list_value(skills, 'auto_load'), 'tools': list_value(doc, 'toolsets')}


def migrated_skill_name(name: str) -> str | None:
    """Accept bare IDs or known qualified old locations; leave unrelated namespaces alone."""
    for old, (category, target) in MERGED_SKILLS.items():
        if name == old:
            return target.split('/')[-1]
        if name in (category + '/' + old, category + ':' + old):
            return target
    for separator in ('/', ':'):
        group, found, skill = name.partition(separator)
        if found and group in ('lite', 'core', 'shared'):
            old_group = 'core' if group == 'lite' else group
            if (old_group, skill) in RETIRED_LEGACY_PATHS:
                return None
            return LEGACY_SKILL_PATHS.get((old_group, RENAMED_SKILLS.get(skill, skill)), name)
    return None if name in RETIRED else RENAMED_SKILLS.get(name, name)


def migrated_skill_dir(path: str, skills_root: str) -> str | None:
    """Rewrite only registrations under the configured or historical default mount."""
    normalized = Path(os.path.normpath(path))
    target = Path(skills_root)
    for old_root in sorted({target, Path('/opt/custom-skills')}, key=lambda p: len(p.parts), reverse=True):
        if not normalized.is_relative_to(old_root):
            continue
        parts = normalized.relative_to(old_root).parts
        if not parts:
            return str(target)
        group, *children = parts
        if children and children[0] in MERGED_SKILLS:
            category, destination = MERGED_SKILLS[children[0]]
            if group == category:
                return str(target.joinpath(destination, *children[1:]))
        if group in ROLES:
            return None
        if group not in ('lite', 'core', 'shared'):
            return path
        if not children:
            return str(target)
        if children[0] in RETIRED_ROLE_SKILLS:
            return None
        old = f'{group}/{children[0]}'
        new = migrated_skill_name(old)
        if new is None:
            return None
        return path if new == old else str(target.joinpath(new, *children[1:]))
    return path


def migrated_names(names: list[str]) -> list[str]:
    mapped = (migrated_skill_name(name) for name in names)
    return list(dict.fromkeys(name for name in mapped if name is not None))


def migrate_disabled(value):
    """Support native list settings and scalar/stringified lists saved by hermes config set."""
    names = value
    if isinstance(value, str):
        names = [value]
        if value.lstrip().startswith('['):
            try:
                names = ast.literal_eval(value.strip())
            except (ValueError, SyntaxError):
                return value
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return value
    # A disabled companion must not disable the entire entry skill.
    obsolete = set(MERGED_SKILLS) | {
        group + sep + old for old, (category, _) in MERGED_SKILLS.items()
        for group in ('shared', category) for sep in (':', '/')
    }
    if any(name.strip() in obsolete for name in names):
        names = [name for name in names if name.strip() not in obsolete]
        return migrated_names([name.strip() for name in names])
    if all(migrated_skill_name(name.strip()) == name.strip() for name in names):
        return value
    return migrated_names([name.strip() for name in names])


CONTEXT7_URL = 'https://mcp.context7.com/mcp'


def configure_context7(config: dict) -> None:
    """Only reconcile our exact defaults. Respect aliases and manual/disabled servers."""
    servers = config.setdefault('mcp_servers', {})
    if not isinstance(servers, dict):
        return
    for name, server in servers.items():
        if name == 'context7':
            continue
        if str(name).casefold() == 'context7' or (
            isinstance(server, dict) and
            (str(server.get('url', '')).rstrip('/') == CONTEXT7_URL or
             '@upstash/context7-mcp' in str(server.get('args', [])))
        ):
            return
    anonymous = {
        'url': CONTEXT7_URL, 'timeout': 30, 'connect_timeout': 10, 'lazy': True,
        'tools': {'include': ['resolve-library-id', 'query-docs'],
                  'resources': False, 'prompts': False},
    }
    authenticated = {**anonymous, 'headers': {'Authorization': 'Bearer ${CONTEXT7_API_KEY}'}}
    if 'context7' not in servers or servers['context7'] in (anonymous, authenticated):
        servers['context7'] = authenticated if os.getenv('CONTEXT7_API_KEY', '').strip() else anonymous


JETBRAINS_CODE_TOOLS = (
    'get_project_modules', 'get_project_dependencies', 'get_symbol_info',
    'search_symbol', 'analyze_calls', 'get_file_problems',
)
JETBRAINS_SCHEMA_TOOLS = (
    'list_database_connections', 'list_database_schemas', 'list_schema_object_kinds',
    'list_schema_objects', 'get_database_object_description',
)
JETBRAINS_DB_TOOLS = (*JETBRAINS_SCHEMA_TOOLS, 'test_database_connection', 'introspect_schema')
IDE_PORTS = {'jetbrains': 'JETBRAINS_MCP_PORT', 'datagrip': 'DATAGRIP_MCP_PORT'}


def jetbrains_server(port: int, *, db_only: bool = False) -> dict:
    tools = JETBRAINS_DB_TOOLS if db_only else JETBRAINS_CODE_TOOLS + JETBRAINS_DB_TOOLS
    return {
        'url': f'http://host.docker.internal:{port}/stream',
        # Docker routes to the Windows host. Each IDE expects its loopback authority.
        'headers': {'Host': f'127.0.0.1:{port}'},
        'connect_timeout': 5, 'timeout': 30, 'lazy': True,
        'tools': {'include': list(tools), 'resources': False, 'prompts': False},
    }


def _managed_jetbrains_server(name: str, current: dict) -> bool:
    match = re.fullmatch(r'http://host\.docker\.internal:([0-9]{1,5})/stream', str(current.get('url')))
    if not match:
        return False
    expected = jetbrains_server(int(match[1]), db_only=name == 'datagrip')
    if current == expected:
        return True
    # Only IntelliJ had legacy defaults. Never upgrade DataGrip to code tools.
    if name != 'jetbrains':
        return False
    expected['tools']['include'] = [*JETBRAINS_CODE_TOOLS, *JETBRAINS_SCHEMA_TOOLS]
    if current == expected:
        return True
    expected['tools']['include'] = list(JETBRAINS_CODE_TOOLS)
    if 'headers' not in current:
        del expected['headers']
    return current == expected


def configure_jetbrains(config: dict) -> None:
    servers = config.get('mcp_servers')
    if not isinstance(servers, dict):
        return
    # Release both managed endpoints before resolving aliases or swapped ports.
    for name in IDE_PORTS:
        current = servers.get(name)
        if isinstance(current, dict) and _managed_jetbrains_server(name, current):
            del servers[name]

    for name, variable in IDE_PORTS.items():
        port = os.getenv(variable, '').strip()
        if not port or any(str(key).casefold() == name for key in servers):
            continue
        if not re.fullmatch(r'[0-9]{1,5}', port) or not 1 <= int(port) <= 65535:
            print(f'[WARN] {variable} must be a port between 1 and 65535. Skipping {name}.', file=sys.stderr)
            continue
        server = jetbrains_server(int(port), db_only=name == 'datagrip')
        if any(isinstance(entry, dict) and str(entry.get('url', '')).rstrip('/') == server['url']
               for entry in servers.values()):
            print(f'[WARN] {variable} is already in use by another MCP server. Skipping {name}.', file=sys.stderr)
            continue
        servers[name] = server


def configure_plugins(config: dict) -> None:
    plugins = config.setdefault('plugins', {})
    if not isinstance(plugins, dict):
        return
    disabled = plugins.get('disabled', [])
    enabled = plugins.get('enabled', [])
    if not isinstance(enabled, list) or not isinstance(disabled, list):
        return
    managed = ['devkit-session-pins']
    if os.getenv('HERMES_HOST_WORKSPACE_PATH'):
        managed.append('devkit-paths')
    for name in managed:
        if name not in disabled and name not in enabled:
            plugins.setdefault('enabled', enabled).append(name)


def desired(doc: dict, skills_root: str) -> dict:
    result = copy.deepcopy(doc)
    before = fields(doc)
    skills = result.setdefault('skills', {})
    if skills is None:
        skills = result['skills'] = {}
    dirs = (migrated_skill_dir(p, skills_root) for p in before['dirs'])
    skills['external_dirs'] = list(dict.fromkeys(
        [path for path in dirs if path is not None] + [str(Path(skills_root))]))
    autoload = migrated_names(before['autoload'])
    if f'workflow/{AUTOLOAD}' in autoload or f'workflow:{AUTOLOAD}' in autoload:
        # Older boots always appended the bare policy, even when explicitly pinned by path.
        autoload = [name for name in autoload if name != AUTOLOAD]
    elif AUTOLOAD not in autoload:
        autoload.append(AUTOLOAD)
    skills['auto_load'] = autoload
    if 'disabled' in skills:
        skills['disabled'] = migrate_disabled(skills['disabled'])
    by_platform = skills.get('platform_disabled')
    if isinstance(by_platform, dict):
        for platform, value in by_platform.items():
            by_platform[platform] = migrate_disabled(value)
    result['toolsets'] = list(dict.fromkeys(before['tools'] + list(TOOLSETS)))
    kanban = result.get('kanban')
    if kanban is None:
        kanban = result['kanban'] = {}
    if not isinstance(kanban, dict):
        raise ValueError('kanban must be a mapping')
    # Native, supported switch. No model override or task lifecycle mutation.
    kanban['dispatch_in_gateway'] = False
    configure_context7(result)
    configure_jetbrains(result)
    configure_plugins(result)
    return result


_ACTIVE_TASK_SQL = "SELECT status, COUNT(*) FROM tasks WHERE status IN ('running','review') GROUP BY status"
_COLD_BOARD_LIMIT = 64 * 1024 * 1024


def _cold_board_signature(db: Path) -> tuple:
    # Never ignore a live WAL or a hot rollback journal, even an empty sidecar.
    for suffix in ('-wal', '-shm', '-journal'):
        if os.path.lexists(str(db) + suffix):
            raise RuntimeError('Cannot snapshot a board with SQLite sidecars; safely stop writers and retry')
    metadata = db.lstat()
    if not stat.S_ISREG(metadata.st_mode):
        raise ValueError('Kanban database must remain a regular file')
    if metadata.st_size > _COLD_BOARD_LIMIT:
        raise RuntimeError('Cold read-only board exceeds the 64 MiB snapshot limit')
    return (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns)


def _cold_board_counts(db: Path) -> list:
    """Read a stable, checkpointed WAL database without creating WAL/SHM files.

    This narrow fallback is for READONLY/CANTOPEN from a cold WAL DB on a read-only
    mount. Live boards always use SQLite's normal reader/locking. The updater
    still rechecks after stopping the old container; a plan is not an apply lease.
    """
    before = _cold_board_signature(db)
    with db.open('rb') as stream:
        image = stream.read(_COLD_BOARD_LIMIT + 1)
    if len(image) > _COLD_BOARD_LIMIT or before != _cold_board_signature(db):
        raise RuntimeError('Kanban database changed during read-only snapshot; retry after stopping writers')
    if len(image) < 100 or image[:16] != b'SQLite format 3\x00' or image[18:20] != b'\x02\x02':
        raise ValueError('Read-only snapshot requires a checkpointed WAL database')
    # SQLite documents this change for deserialize: only the private memory copy
    # changes journal format. The source DB and any WAL are NEVER modified.
    # https://www.sqlite.org/c3ref/deserialize.html
    image = image[:18] + b'\x01\x01' + image[20:]
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.deserialize(image)
        conn.execute('PRAGMA query_only=ON')
        conn.execute('PRAGMA temp_store=MEMORY')
        if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise RuntimeError('Kanban snapshot integrity check failed')
        rows = conn.execute(_ACTIVE_TASK_SQL).fetchall()
    if before != _cold_board_signature(db):
        raise RuntimeError('Kanban database changed during read-only snapshot; retry after stopping writers')
    return rows


def read_active_task_counts(db: Path) -> list:
    try:
        with closing(sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=3)) as conn:
            return conn.execute(_ACTIVE_TASK_SQL).fetchall()
    except sqlite3.OperationalError as exc:
        # A read-only cold WAL DB cannot create its SHM file. Other failures
        # (busy/corrupt/schema/permissions) must not be turned into an empty board.
        code = getattr(exc, 'sqlite_errorcode', 0) & 0xff
        if code not in (sqlite3.SQLITE_READONLY, sqlite3.SQLITE_CANTOPEN):
            raise
    return _cold_board_counts(db)


def active_tasks(root: Path) -> None:
    """Read known root/role board locations, never change a historical task state."""
    homes = [root]
    profiles = safe_path(root, 'profiles')
    if profiles.exists():
        if not profiles.is_dir():
            raise ValueError('profiles must be a directory')
        for role in ROLES:
            home = safe_path(root, 'profiles/' + role)
            if home.is_dir(): homes.append(home)
    found = []
    for home in homes:
        paths = [home / 'kanban.db']
        boards = home / 'kanban' / 'boards'
        safe_path(root, str(boards.relative_to(root)))
        if boards.is_dir():
            paths.extend(sorted(boards.glob('*/kanban.db')))
        for db in paths:
            safe_path(root, str(db.relative_to(root)))
            if not db.exists(): continue
            if not db.is_file(): raise ValueError('Kanban database is not a file')
            rows = read_active_task_counts(db)
            found.extend(f'{status}={count}' for status, count in rows if count)
    if found:
        raise RuntimeError('Active Kanban tasks; finish or safely pause before migration: ' + ', '.join(found))


def state_directories(root: Path) -> list[Path]:
    paths = [safe_path(root, name) for name in STATE_DIRS]
    for path in paths:
        if path.exists() and not path.is_dir():
            raise ValueError('Managed state root must be a directory: ' + path.name)
    return paths


def validate_journals(root: Path) -> None:
    """An old prepared/unknown journal must not disappear behind the new name."""
    state_directories(root)
    for name in STATE_DIRS:
        journal = safe_path(root, name + '/migration-state.json')
        if not journal.exists():
            continue
        if not journal.is_file():
            raise ValueError('Invalid migration journal: ' + name)
        state = json.loads(journal.read_text(encoding='utf-8'))
        if not isinstance(state, dict) or state.get('schema') != 1:
            raise ValueError('Unknown migration journal schema: ' + name)
        if state.get('phase') not in ('applied', 'rolled-back'):
            raise ValueError('Interrupted migration; inspect journal and backups before retry: ' + name)


def overlay_check(root: Path, doc: dict) -> Path | None:
    markers = [safe_path(root, name + '/profile-state.json') for name in STATE_DIRS]
    present = [path for path in markers if path.exists()]
    if not present:
        return None
    if len(present) != 1 or not present[0].is_file():
        raise ValueError('Conflicting or invalid legacy overlay markers')
    marker = present[0]
    old = json.loads(marker.read_text(encoding='utf-8'))
    if not isinstance(old, dict) or old.get('schema') not in (1, 2):
        raise ValueError('Unknown legacy overlay schema')
    if old.get('phase') not in ('prepared', 'applied'):
        raise ValueError('Invalid legacy overlay phase')
    keys = ('dirs', 'tools') if old['schema'] == 1 else ('dirs', 'tools', 'autoload')
    now = fields(doc)
    candidates = [old.get('before'), old.get('applied')]
    if not all(isinstance(v, dict) for v in candidates):
        raise ValueError('Invalid legacy overlay fields')
    if not any(all(now[k] == (v.get(k) or []) for k in keys) for v in candidates):
        raise ValueError('Legacy overlay managed fields changed; reconcile explicitly')
    return marker


def archive_job(root: Path, role: str) -> tuple[Path, Path] | None:
    src = safe_path(root, 'profiles/' + role)
    archives = [safe_path(root, name + '/legacy-profiles/' + role) for name in STATE_DIRS]
    present = [path for path in archives if path.exists()]
    if any(not path.is_dir() for path in present):
        raise ValueError('Invalid archive directory: ' + role)
    if len(present) > 1 or (src.exists() and present):
        raise ValueError('Active/archive profile conflict: ' + role)
    if not src.exists():
        return None
    if not src.is_dir():
        raise ValueError('Active/archive profile conflict: ' + role)
    return src, safe_path(root, STATE_DIR + '/legacy-profiles/' + role)


def build_plan(root: Path, skills_root: str = '/opt/custom-skills') -> tuple[dict, dict, list, Path | None]:
    config = safe_path(root, 'config.yaml')
    before = mapping(config)
    after = desired(before, skills_root)
    validate_journals(root)
    marker = overlay_check(root, before)
    jobs = [job for role in ROLES if (job := archive_job(root, role)) is not None]
    # A completed, unchanged boot does not turn optional Kanban into a task gate.
    if before != after or jobs or marker:
        active_tasks(root)
    return before, after, jobs, marker


def atomic(path: Path, contents: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


@contextmanager
def exclusive(root: Path):
    import fcntl
    legacy = safe_path(root, LEGACY_STATE_DIR)
    names = list(STATE_DIRS) if legacy.exists() else [STATE_DIR]
    descriptors = []
    try:
        for name in names:
            lock = safe_path(root, name + '/migration.lock')
            lock.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
            descriptors.append(fd)
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError('Migration lock must be a regular file')
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if LEGACY_STATE_DIR not in names and legacy.exists():
            raise RuntimeError('Legacy state appeared during lock acquisition; retry')
        yield
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


def apply(root: Path, *, dry_run=False, skills_root='/opt/custom-skills') -> dict:
    before, after, jobs, overlay = build_plan(root, skills_root)
    info = {'status': 'planned', 'default_config_changed': before != after,
            'legacy_profile_archives': [p.name for p, _ in jobs], 'overlay_retired': bool(overlay)}
    if dry_run: return info
    if before == after and not jobs and not overlay:
        return dict(info, status='unchanged')
    with exclusive(root):
        before, after, jobs, overlay = build_plan(root, skills_root)
        config = safe_path(root, 'config.yaml')
        original = config.read_bytes() if config.exists() else None
        original_mode = stat.S_IMODE(config.stat().st_mode) if original is not None else 0o600
        encoded = yaml.safe_dump(after, allow_unicode=True, sort_keys=False).encode('utf-8')
        if yaml.safe_load(encoded.decode('utf-8')) != after:
            raise ValueError('YAML round-trip mismatch')
        tx_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = safe_path(root, STATE_DIR + '/backups/' + tx_id)
        backup.mkdir(parents=True, mode=0o700)
        if original is not None: atomic(backup / 'config.yaml', original)
        overlay_dest = backup / 'profile-state.json'
        journal = safe_path(root, STATE_DIR + '/migration-state.json')
        state = {'schema': 1, 'phase': 'prepared', 'backup': str(backup.relative_to(root)),
                 'moved_roles': [], 'config_sha256': hashlib.sha256(encoded).hexdigest()}
        def record(phase):
            state['phase'] = phase
            atomic(journal, (json.dumps(state, indent=2) + '\n').encode())
        record('prepared')
        moved = []
        overlay_moved = False
        wrote = False
        try:
            # Rename only to absent destinations, with all paths validated before any mutation.
            for src, dst in jobs:
                dst.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
                if dst.exists(): raise ValueError('Archive appeared concurrently')
                os.rename(src, dst)
                moved.append((src, dst))
                state['moved_roles'].append(src.name)
                record('prepared')
            if before != after:
                atomic(config, encoded, original_mode)
                wrote = True
                if mapping(config) != after: raise RuntimeError('Config read-back mismatch')
            if overlay:
                os.rename(overlay, overlay_dest)
                overlay_moved = True
            record('applied')
        except Exception:
            # Only restore files this transaction wrote, and only while still unchanged.
            try:
                if overlay_moved and not overlay.exists(): os.rename(overlay_dest, overlay)
                if wrote:
                    if config.read_bytes() != encoded: raise RuntimeError('Config changed during rollback')
                    if original is None: config.unlink()
                    else: atomic(config, original, original_mode)
                for src, dst in reversed(moved):
                    if src.exists(): raise RuntimeError('Profile changed during rollback')
                    os.rename(dst, src)
                record('rolled-back')
            except Exception:
                # Leave the prepared journal and backups; never overwrite divergent data.
                raise RuntimeError('Migration interrupted; manual recovery from journal required') from None
            raise
    return dict(info, status='applied', backup=str(backup.relative_to(root)))


def configuration_plan(root: Path, skills_root: str = '/opt/custom-skills') -> tuple[dict, dict]:
    """Ordinary boot registers skills only. Legacy conversion is an operator action."""
    config = safe_path(root, 'config.yaml')
    before = mapping(config)
    # A previously interrupted transaction cannot be overwritten by normal boot.
    validate_journals(root)
    if any(safe_path(root, 'profiles/' + role).exists() for role in ROLES) or any(
        safe_path(root, name + '/profile-state.json').exists() for name in STATE_DIRS
    ):
        raise ValueError('Legacy DevKit profiles/overlay remain; run the explicit stopped-container migration first')
    return before, desired(before, skills_root)


def configure(root: Path, *, skills_root='/opt/custom-skills', dry_run=False) -> dict:
    before, after = configuration_plan(root, skills_root)
    if dry_run:
        return {'status': 'planned', 'default_config_changed': before != after}
    if before == after:
        return {'status': 'unchanged', 'default_config_changed': False}
    with exclusive(root):
        before, after = configuration_plan(root, skills_root)
        if before == after:
            return {'status': 'unchanged', 'default_config_changed': False}
        config = safe_path(root, 'config.yaml')
        original = config.read_bytes() if config.exists() else None
        mode = stat.S_IMODE(config.stat().st_mode) if original is not None else 0o600
        encoded = yaml.safe_dump(after, allow_unicode=True, sort_keys=False).encode('utf-8')
        if yaml.safe_load(encoded.decode('utf-8')) != after:
            raise ValueError('YAML round-trip mismatch')
        if original is not None:
            backup_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            backup = safe_path(root, STATE_DIR + '/backups/' + backup_id + '/config.yaml')
            atomic(backup, original)
        atomic(config, encoded, mode)
    return {'status': 'configured', 'default_config_changed': True}


def status(root: Path, skills_root='/opt/custom-skills') -> dict:
    before, after, jobs, overlay = build_plan(root, skills_root)
    ready = before == after and not jobs and overlay is None
    return {'ready': ready, 'default_config_valid': before == after,
            'active_legacy_profiles': [p.name for p, _ in jobs], 'legacy_overlay': bool(overlay)}


def assert_boot_quiet() -> None:
    """Do not archive a profile beneath a live s6 gateway when invoked manually."""
    # Plan/status are also sent over stdin into older images without this helper.
    from devkit_s6_runtime import STATIC_SCANDIR, gateway_scandir
    scandirs = dict.fromkeys((gateway_scandir(), STATIC_SCANDIR))
    slots = (slot for scandir in scandirs for slot in scandir.glob('gateway-*'))
    for slot in slots:
        probe = subprocess.run(['/command/s6-svstat', '-o', 'up', str(slot)], capture_output=True, text=True, timeout=5)
        if probe.returncode == 0 and probe.stdout.strip() == 'true':
            raise RuntimeError('Live gateway detected; migration is only allowed before service startup')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'apply', 'status', 'configure', 'configure-plan'))
    parser.add_argument('--data-root', type=Path, default=Path('/opt/data'))
    parser.add_argument('--skills-root', default=os.getenv('HERMES_CONTAINER_CUSTOM_SKILLS_PATH', '/opt/custom-skills'))
    parser.add_argument('--boot', action='store_true', help='Required for apply; run before gateway reconciliation')
    args = parser.parse_args()
    try:
        if not args.skills_root.startswith('/'):
            raise ValueError('Skill root must be absolute')
        if args.action in ('configure', 'configure-plan'):
            if args.action == 'configure' and not args.boot:
                raise ValueError('Configure requires the boot initialization phase (--boot)')
            report = configure(args.data_root, skills_root=args.skills_root, dry_run=args.action == 'configure-plan')
        elif args.action == 'status':
            report = status(args.data_root, args.skills_root)
        else:
            if args.action == 'apply':
                if not args.boot: raise ValueError('Apply requires the quiescent boot phase (--boot)')
                assert_boot_quiet()
            report = apply(args.data_root, dry_run=args.action == 'plan', skills_root=args.skills_root)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0 if report.get('ready', True) else 1
    except (OSError, ValueError, RuntimeError, sqlite3.Error, yaml.YAMLError, subprocess.SubprocessError) as exc:
        # YAML scanner messages can contain secret scalar values; report only category there.
        reason = type(exc).__name__ if isinstance(exc, yaml.YAMLError) else str(exc)
        print('[BLOCKED] ' + reason, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
