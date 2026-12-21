# 고급 환경 설정

처음 설치할 때는 저장소 루트의 `sample.env`를 `.env`로 복사하고 작업 폴더와 인증 정보만 확인하세요. 아래 값은 변경할 때만 `.env`에 추가합니다. 기존 사용자는 설정을 다시 복사할 필요가 없습니다.

## 설정 변경 전 확인

- 프로젝트 이름, 컨테이너 이름, 데이터 볼륨 이름을 바꾸면 기존 데이터가 보이지 않을 수 있습니다. 기존 설치에서는 사용하던 값을 유지하세요.
- 컨테이너 작업 경로를 바꿀 때는 쓰기 허용 범위와 실행 경로도 확인하세요. 호스트 폴더와 컨테이너 내부 경로는 구분합니다.
- 호스트 포트는 기본적으로 로컬에서만 접근합니다. 컨테이너 내부 수신 주소를 호스트 공개 주소로 복사하지 마세요.
- Jira 인수 조건은 영문과 한국어 필드를 함께 찾습니다. 이전에 변수를 비워 두거나 생략한 환경에서 영문만 찾으려면 `JIRA_ACCEPTANCE_CRITERIA_FIELDS=Acceptance Criteria`를 명시하세요.
- 시간 제한의 단위는 초입니다. Git 설정과 빌드 캐시는 영속 볼륨 아래에 둡니다.

[IntelliJ와 DataGrip 연결](runtime-integrations.md#jetbrains-mcp)은 선택 사항이다. 각각 `JETBRAINS_MCP_PORT`와 `DATAGRIP_MCP_PORT`에 서로 다른 Streamable HTTP 포트를 입력한다. 비워 둔 IDE는 자동 등록하지 않는다.

## Compose 기본값

| 변수 | 생략 시 적용값 |
|---|---|
| `HERMES_GIT_CONFIG_GLOBAL` | `/opt/data/gitconfig` |
| `HERMES_GH_CONFIG_DIR` | `/opt/data/gh` |
| `JIRA_API_VERSION` | `3` |
| `JIRA_ACCEPTANCE_CRITERIA_FIELDS` | `Acceptance Criteria,완료 조건,인수 조건` |
| `JIRA_INCLUDE_FIELD_NAMES` | `` |
| `JIRA_VERIFY_SSL` | `true` |
| `HERMES_COMPOSE_PROJECT_NAME` | `hermes-dev` |
| `HERMES_CONTAINER_NAME` | `hermes-dev` |
| `HERMES_IMAGE_NAME` | `hermes-dev` |
| `HERMES_IMAGE_TAG` | `0.1.0` |
| `HERMES_DATA_VOLUME_NAME` | `hermes-dev-data` |
| `HERMES_CONTAINER_WORKSPACE_PATH` | `/workspace` |
| `HERMES_HOST_CUSTOM_SKILLS_PATH` | `./custom-skills` |
| `HERMES_CONTAINER_CUSTOM_SKILLS_PATH` | `/opt/custom-skills` |
| `HERMES_MAVEN_BUILD_ROOT` | `/opt/data/maven/builds` |
| `HERMES_GRADLE_PROJECT_CACHE_ROOT` | `/opt/data/gradle/project-cache` |
| `HERMES_GRADLE_COMPILE_PREFLIGHT_TIMEOUT_SECONDS` | `300` |
| `HERMES_NODE_COMMAND_TIMEOUT_SECONDS` | `600` |
| `HERMES_HOST_SHARED_PATH` | `./shared` |
| `HERMES_CONTAINER_SHARED_PATH` | `/opt/data/shared` |
| `HERMES_WRITE_SAFE_ROOT` | `/workspace:/opt/data` |
| `HERMES_PORT_BIND_ADDRESS` | `127.0.0.1` |
| `HERMES_TIMEZONE` | `Asia/Seoul` |
| `HERMES_DASHBOARD_HOST` | `0.0.0.0` |
| `HERMES_DASHBOARD_HOST_PORT` | `9119` |
| `HERMES_DASHBOARD_CONTAINER_PORT` | `9119` |
| `HERMES_API_SERVER_HOST` | `0.0.0.0` |
| `HERMES_API_SERVER_HOST_PORT` | `8642` |
| `HERMES_API_SERVER_CONTAINER_PORT` | `8642` |
| `HERMES_WORK_ITEM_DIR` | `/opt/data/work-items` |
