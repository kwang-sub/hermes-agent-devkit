"""Local slash commands backed by the active Hermes profile's session pins."""

EMPTY = '고정한 세션이 없습니다. 자주 쓰는 대화에서 /pin 명령을 입력하세요.'
UNSAVED = '아직 저장된 세션이 없습니다. 첫 대화를 마친 뒤 다시 시도하세요.'


def _list_pins(scope, current_id):
    from persistence.conversation.sessions import SessionQuery, SessionWindow
    from persistence_assembly import open_persistence_reader

    # Like "hermes sessions pinned", request one recent row plus every missed pin.
    query = SessionQuery(include_pinned=True, exclude_sources=('tool',))
    with open_persistence_reader(scope.profile_dir) as store:
        rows = store.sessions.list_sessions(query, SessionWindow(limit=1), include_preview=False)
    lines = []
    for row in rows:
        session = row.session
        if not session.pinned:
            continue
        current = ' (현재)' if session.session_id == current_id else ''
        lines.append(f"{session.title or '제목 없음'}{current}  /resume {session.session_id}")
    return '\n'.join(lines) or EMPTY


def _run(command, session_id):
    from persistence_assembly import open_persistence, profile_scope, store_exists

    scope = profile_scope()
    if not store_exists(scope):
        return EMPTY if command == 'pins' else UNSAVED
    if command == 'pins':
        return _list_pins(scope, session_id)
    with open_persistence(scope) as store:
        if not store.sessions.set_pinned(session_id, command == 'pin'):
            return UNSAVED
    return '현재 세션을 고정했습니다.' if command == 'pin' else '현재 세션의 고정을 해제했습니다.'


def _handler(command):
    def handle(raw_args, *, session_id='', platform=''):
        # The gateway dispatches locally owned CLI sessions as "local".
        if platform not in ('cli', 'local', 'tui', 'desktop'):
            return '세션 고정 명령은 로컬 Hermes에서만 사용할 수 있습니다.'
        if raw_args.strip():
            return f'/{command} 명령은 인자 없이 입력하세요.'
        if command != 'pins' and not session_id:
            return UNSAVED
        try:
            return _run(command, session_id)
        except ImportError:
            return '세션 고정 API를 불러올 수 없습니다. Hermes 버전을 확인하세요.'
        except Exception:
            return '세션 저장소에 접근하지 못했습니다. /status 명령으로 현재 세션을 확인한 뒤 다시 시도하세요.'

    return handle


def register(ctx):
    ctx.register_command('pin', _handler('pin'), description='현재 세션 고정')
    ctx.register_command('pins', _handler('pins'), description='고정한 세션 목록과 재개 명령 보기')
    ctx.register_command('unpin', _handler('unpin'), description='현재 세션 고정 해제')
