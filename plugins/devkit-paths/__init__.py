"""Route structured path fields by execution environment."""
from devkit_mount_paths import to_container, to_host

CONTAINER_FIELDS = {
    'read_file': 'path', 'write_file': 'path', 'patch': 'path', 'search_files': 'path',
    'terminal': 'workdir', 'vision_analyze': 'image_url', 'video_analyze': 'video_url',
}

# Remote servers must explicitly opt in. Never infer a host from a field name alone.
HOST_FIELDS = {'jetbrains': 'projectPath', 'datagrip': 'projectPath'}


def before_tool(tool_name='', args=None, **kwargs):
    field = CONTAINER_FIELDS.get(tool_name)
    convert = to_container
    if not field and tool_name.startswith('mcp__'):
        server, _, name = tool_name.removeprefix('mcp__').partition('__')
        field = HOST_FIELDS.get(server) if name else None
        convert = to_host
    if not field or not isinstance(args, dict) or not isinstance(args.get(field), str):
        return None
    original = args[field]
    try:
        mapped = convert(original, writing=tool_name in ('patch', 'write_file'))
    except ValueError as exc:
        return {'action': 'block', 'message': str(exc)}
    if mapped and mapped != original:
        return {'action': 'modify', 'args': {field: mapped}}
    return None


def register(ctx):
    ctx.register_hook('pre_tool_call', before_tool)
