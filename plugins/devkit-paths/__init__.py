"""Translate only structured local path arguments, never commands or file contents."""
import os
import re
from pathlib import PurePosixPath, PureWindowsPath
from urllib.parse import unquote

FIELDS = {
    'read_file': 'path', 'write_file': 'path', 'patch': 'path', 'search_files': 'path',
    'terminal': 'workdir', 'vision_analyze': 'image_url', 'video_analyze': 'video_url',
}


def windows_path(raw):
    path = raw.replace('\\', '/')
    mount = re.fullmatch(r'/(?:mnt|run/desktop/mnt/host)/([a-zA-Z])(/.*)?', path)
    if mount:
        path = mount[1] + ':' + (mount[2] or '/')
    if re.match(r'^[a-zA-Z]:/', path):
        return PureWindowsPath(path)
    return None


def translate(value, writing=False):
    if value.startswith('file:///'):
        value = unquote(value[7:])
        if re.match(r'^/[a-zA-Z]:/', value):
            value = value[1:]
    source = windows_path(value)
    if source is None:
        if value.startswith(('\\\\', '//')) or re.match(r'^[A-Za-z]:', value):
            raise ValueError('UNC 또는 드라이브 상대 경로는 지원하지 않습니다.')
        return None
    if '..' in source.parts or '\x00' in value:
        raise ValueError('상위 폴더 이동이 없는 절대 경로를 지정하세요.')

    matches = []
    for host, target, readonly in (
        ('HERMES_HOST_WORKSPACE_PATH', 'HERMES_CONTAINER_WORKSPACE_PATH', False),
        ('HERMES_HOST_TEMP_PATH', 'HERMES_WINDOWS_TEMP_CONTAINER_PATH', True),
    ):
        root = windows_path(os.getenv(host, ''))
        dest = PurePosixPath(os.getenv(target, ''))
        if root and source.is_relative_to(root) and dest.is_absolute() and '..' not in dest.parts:
            matches.append((len(root.parts), readonly, dest.joinpath(*source.relative_to(root).parts)))
    if not matches:
        raise ValueError('마운트된 작업 폴더 또는 임시 폴더의 경로를 지정하세요.')
    _, readonly, mapped = max(matches)
    if writing and readonly:
        raise ValueError('Windows 임시 폴더는 읽기 전용입니다.')
    return str(mapped)


def before_tool(tool_name='', args=None, **kwargs):
    field = FIELDS.get(tool_name)
    if not field or not isinstance(args, dict) or not isinstance(args.get(field), str):
        return None
    original = args[field]
    try:
        mapped = translate(original, writing=tool_name in ('patch', 'write_file'))
    except ValueError as exc:
        return {'action': 'block', 'message': str(exc)}
    if mapped and mapped != original:
        return {'action': 'modify', 'args': {field: mapped}}
    return None


def register(ctx):
    ctx.register_hook('pre_tool_call', before_tool)
