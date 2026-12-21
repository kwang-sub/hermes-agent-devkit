"""Map explicit path arguments between Docker mounts and their Windows host."""
import os
import re
from pathlib import PurePosixPath, PureWindowsPath
from urllib.parse import unquote


def windows_path(raw):
    path = raw.replace('\\', '/')
    mount = re.fullmatch(r'/(?:mnt|run/desktop/mnt/host)/([a-zA-Z])(/.*)?', path)
    if mount:
        path = mount[1] + ':' + (mount[2] or '/')
    if re.match(r'^[a-zA-Z]:/', path):
        return PureWindowsPath(path)
    return None


def _mounts():
    for host, target, readonly in (
        ('HERMES_HOST_WORKSPACE_PATH', 'HERMES_CONTAINER_WORKSPACE_PATH', False),
        ('HERMES_HOST_TEMP_PATH', 'HERMES_WINDOWS_TEMP_CONTAINER_PATH', True),
    ):
        root = windows_path(os.getenv(host, ''))
        dest = PurePosixPath(os.getenv(target, ''))
        if root and dest.is_absolute() and '..' not in root.parts and '..' not in dest.parts:
            yield root, dest, readonly


def _path(value):
    if value.startswith('file:///'):
        value = unquote(value[7:])
        if re.match(r'^/[a-zA-Z]:/', value):
            value = value[1:]
    if value.startswith(('\\\\', '//')) or re.match(r'^[A-Za-z]:(?![\\/])', value):
        raise ValueError('UNC 또는 드라이브 상대 경로는 지원하지 않습니다.')
    return value


def _map(source, mounts, writing):
    if '..' in source.parts or '\x00' in str(source):
        raise ValueError('상위 폴더 이동이 없는 절대 경로를 지정하세요.')
    matches = [(root, dest, readonly) for root, dest, readonly in mounts
               if source.is_relative_to(root)]
    if not matches:
        raise ValueError('마운트된 작업 폴더 또는 임시 폴더의 경로를 지정하세요.')
    root, dest, readonly = max(matches, key=lambda item: (len(item[0].parts), item[2]))
    if writing and readonly:
        raise ValueError('Windows 임시 폴더는 읽기 전용입니다.')
    suffix = source.relative_to(root).parts
    # A literal Linux filename must not turn into a Windows separator or drive reset.
    if isinstance(dest, PureWindowsPath) and any('\\' in part or ':' in part for part in suffix):
        raise ValueError('Windows 경로로 변환할 수 없는 경로입니다.')
    return dest.joinpath(*suffix).as_posix()


def to_container(value, *, writing=False):
    source = windows_path(_path(value))
    return _map(source, _mounts(), writing) if source else None


def to_host(value, *, writing=False):
    path = _path(value)
    source = PurePosixPath(path)
    mounts = list(_mounts())
    if not source.is_absolute() or not mounts:
        return None
    return _map(source, ((dest, root, ro) for root, dest, ro in mounts), writing)
