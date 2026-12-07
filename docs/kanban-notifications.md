# Hermes 공식 알림 사용

DevKit의 별도 Kanban notifier와 자동 발송 bridge는 운영 이미지에서 제거되었다. 기존 데이터와 cursor, Discord 인증 정보는 삭제하지 않는다. 필요한 메시지 기능은 설치된 Hermes의 공식 Gateway/메시징 설정으로 구성한다. 기존 `HERMES_KANBAN_NOTIFY_*` 설정은 DevKit 발송을 시작하지 않는다. `DISCORD_HOME_CHANNEL`을 필요한 경우 명시한다. 기존 target 값은 Compose에서 채널 기본값의 호환용으로만 읽는다.

과거 native notifier/auto-subscribe를 꺼 둔 사용자 설정은 자동으로 변경하거나 다시 활성화하지 않는다.
