#!/usr/bin/env python3
"""Apply a visual-only image patch transactionally; never wrap security or approval guards."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

TARGETS = {
    'skill-suggestions': ('agent/devkit_skill_suggestions.py', 'agent/skill_commands.py',
                         'hermes_cli/commands_completion.py', 'tui_gateway/command_discovery.py',
                         'hermes_cli/gateway_plugin_commands.py', 'hermes_cli/cli_modal_mixin.py'),
    'approval-render': ('hermes_cli/cli_agent_setup_mixin.py',
                        'hermes_cli/devkit_approval_render.py'),
}


def apply_patch(root, name, command, strict=False):
    root = root.resolve()
    targets = [root / rel for rel in TARGETS[name]]
    for path in targets:
        if path.resolve() != path or (path.exists() and not path.is_file()):
            raise RuntimeError(f'Unsafe optional patch target: {path}')
    with tempfile.TemporaryDirectory(prefix='devkit-optional-') as tmp:
        backups = {}
        for i, path in enumerate(targets):
            if path.exists():
                backup = Path(tmp) / str(i)
                shutil.copy2(path, backup)
                st = path.stat()
                backups[path] = (backup, st.st_uid, st.st_gid)
        try:
            result = subprocess.run(command, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
            success = result.returncode == 0
        except OSError:
            success = False
        if not success:
            # Do not suppress rollback failures: a partial patch must never ship.
            for path in targets:
                if path in backups:
                    backup, uid, gid = backups[path]
                    if path.is_symlink():
                        path.unlink()
                    shutil.copy2(backup, path)
                    if os.geteuid() == 0:
                        os.chown(path, uid, gid)
                elif path.exists() or path.is_symlink():
                    path.unlink()
            print(f'[WARN] Optional patch {name} unavailable; original Hermes files restored.', flush=True)
    return 0 if success or not strict else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--name', choices=TARGETS, required=True)
    parser.add_argument('--strict', choices=('0', '1'), default='0')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        parser.error('patch command required after --')
    return apply_patch(args.root, args.name, command, strict=args.strict == '1')


if __name__ == '__main__':
    raise SystemExit(main())
