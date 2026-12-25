# Hermes Agent DevKit

Windows에서 IntelliJ IDEA 등으로 편집하는 프로젝트를 Docker Desktop의 Hermes와 함께 사용합니다. 기본 설정에서는 Windows의 `D:\workspace`가 컨테이너의 `/workspace`에 연결됩니다. 두 환경에서 같은 파일을 수정하므로 작업할 프로젝트를 정확히 지정하세요.

| 하려는 일 | 시작할 곳 |
|---|---|
| 처음 설치하고 대시보드 열기 | [설치](#처음-설치하기) · [환경 변수](#환경-변수-설정) |
| 기본 모델을 저장하거나 이번 대화에서만 바꾸기 | [글로벌 모델 설정](#글로벌-모델-설정) |
| 프로젝트에서 새 대화를 열거나 이전 작업 이어가기 | [프로젝트에서 작업하기](#프로젝트에서-작업하기) |
| 병합된 변경 반영, 컨테이너 교체 여부 확인 | [UpdateKit](#updatekit-실행) |
| 스킬 반복 조회와 토큰 사용량 비교, 주간 측정 예약 | [스킬 효율 측정](#스킬-효율-측정) |
| 라이브러리 문서, IntelliJ, DataGrip, GitHub 연결 | [MCP](#mcp-연결) · [GitHub](#github-게시-준비) |
| 업데이트나 연결이 실패할 때 | [문제 해결](#문제-해결) |

**명령을 실행할 위치부터 확인하세요.** 이 문서의 `docker` 명령과 `.ps1` 스크립트는 **Windows PowerShell**에서 실행합니다. `hermes@…:/workspace$`가 보이면 컨테이너 안에 있습니다. `exit`로 나가거나 새 PowerShell 창을 여세요. `/model`과 `/status`는 **Hermes 대화창**에 입력합니다.

## 처음 설치하기

Windows 11, Git, Windows PowerShell 5.1 이상, Docker Desktop의 Linux 컨테이너와 Compose v2를 사용합니다. 이미 설치했다면 [UpdateKit 실행](#updatekit-실행)으로 이동하세요.

### 1. 저장소 받기

기본 브랜치는 `dev`입니다. 아래 예시는 `D:\workspace`에 DevKit과 작업 프로젝트를 나란히 둡니다. 다른 위치를 쓴다면 경로와 `HERMES_HOST_WORKSPACE_PATH`를 함께 맞추세요.

```powershell
git --version
docker version
docker compose version
```

Docker의 `Server` 정보가 보이면 다음을 실행하세요. `D:\workspace` 폴더는 미리 만들어 둡니다.

```powershell
Set-Location D:\workspace
git clone --branch dev https://github.com/kwang-sub/hermes-agent-devkit.git
Set-Location .\hermes-agent-devkit
if (-not (Test-Path .\.env)) { Copy-Item .\sample.env .\.env }
notepad .\.env
```

### 2. 필수 값 입력

설정 파일은 DevKit 루트의 `.env`입니다. [sample.env](sample.env)는 최초 설치용 예시입니다. 기존 파일을 덮어쓰지 말고 필요한 항목만 편집하세요. [선택 연동](#선택-연동)은 설치 후에도 추가할 수 있습니다.

| 변수 | 설정 방법 |
|---|---|
| `HERMES_HOST_WORKSPACE_PATH` | 기본값은 `D:/workspace`입니다. `nextapp`과 DevKit을 함께 사용하려면 두 프로젝트를 포함하는 상위 폴더를 지정합니다. |
| `HERMES_DASHBOARD_USERNAME` | 필수. 브라우저에서 대시보드에 로그인할 사용자 이름입니다. |
| `HERMES_DASHBOARD_PASSWORD` | 필수. 대시보드 로그인용 비밀번호를 정합니다. |
| `HERMES_DASHBOARD_SECRET` | 필수. 비밀번호 관리기로 별도의 긴 무작위 값을 만들어 저장합니다. 로그인 비밀번호와 다르게 설정하세요. |

비밀번호에 `$`가 들어가면 [Compose의 변수 치환 규칙](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/)에 따라 값 전체를 작은따옴표로 감싸세요. 파일을 저장한 뒤 다음 명령으로 설정값을 화면에 표시하지 않고 Compose 설정을 검사합니다.

```powershell
docker compose config --quiet
```

### 3. 컨테이너 만들기

설정 검사가 오류 없이 끝나면 DevKit 루트에서 실행하세요.

```powershell
.\update-devkit.ps1
```

UpdateKit이 문서·디자인 플러그인 3종(`tabella`, `mock-review`, `hardlight-ui`)을 설치하고 로컬 시안 서버를 시작합니다. 처음 설치할 때 Hermes가 동의를 요청하면 내용을 확인하세요. 기존 수동 서버가 있다면 해당 창에서 `Ctrl+C`로 종료하고 진행하세요. 외부 호스팅 키와 웹훅 비밀값은 로컬 검토에 필요하지 않습니다.

`[PASS] DevKit update completed`와 `UPDATED_TO=` 뒤의 커밋을 확인하세요. 다음 명령으로 컨테이너 상태와 현재 설치된 Hermes 버전을 확인합니다.

```powershell
docker inspect --format '{{.State.Health.Status}}' hermes-dev
docker exec --user hermes hermes-dev hermes --version
```

`healthy`가 표시되면 [대시보드](http://127.0.0.1:9119)에 로그인할 수 있습니다. 첫 대화 전에 [모델 제공자 인증](#글로벌-모델-설정)을 진행하세요.

## 환경 변수 설정

처음에는 [작업 폴더와 대시보드 인증값](#2-필수-값-입력)만 설정해도 됩니다. 아래 항목은 필요한 연동만 골라 `.env`에서 줄 앞의 `#`을 제거하고 값을 입력하세요. PowerShell에 같은 이름의 환경 변수가 설정돼 있으면 그 값이 우선합니다.

### 선택 연동

| 기능 | 변수와 사용 예시 |
|---|---|
| Git 작성자 | `HERMES_GIT_USER_NAME`, `HERMES_GIT_USER_EMAIL`에 커밋 작성자 정보를 입력합니다. [Git 설정](#github-게시-준비)에서 실제 적용 방법을 확인하세요. |
| Context7 | 기본 익명 연결을 사용합니다. 키가 필요할 때만 `CONTEXT7_API_KEY`를 설정하세요. |
| IntelliJ IDEA | `JETBRAINS_MCP_PORT=64342`처럼 IDE의 Streamable HTTP 포트 번호를 입력합니다. |
| DataGrip | `DATAGRIP_MCP_PORT=64343`처럼 IntelliJ와 다른 포트를 입력합니다. 한 IDE만 설정해도 됩니다. |
| Jira Cloud | `JIRA_BASE_URL`에 `https://회사명.atlassian.net` 형식의 주소를 넣고 `JIRA_EMAIL`, `JIRA_API_TOKEN`을 설정합니다. |
| Discord | `DISCORD_BOT_TOKEN`과 알림을 받을 채널 ID인 `DISCORD_HOME_CHANNEL`을 설정합니다. |
| OpenAI 호환 API 서버 | 기본값은 꺼짐입니다. 접근 키 `HERMES_API_SERVER_KEY`를 준비한 뒤 `HERMES_API_SERVER_ENABLED=true`로 켭니다. 기본 호스트 포트는 `8642`입니다. |

`.env`와 인증값이 포함된 출력은 커밋하거나 공유하지 마세요. 새 모델의 로그인과 기본값은 [Hermes에서 설정](#글로벌-모델-설정)합니다. 포트·볼륨·빌드 캐시·시간 제한은 [고급 환경 설정](docs/environment.md)에서 확인하세요.

### 설치 후 설정만 바꾸기

Windows PowerShell에서 DevKit 루트로 이동하여 `.env`를 수정하고 저장하세요. 아래 절차는 Git 원격 동기화를 건너뜁니다.

```powershell
Set-Location D:\workspace\hermes-agent-devkit
notepad .\.env
docker compose config --quiet
.\update-devkit.ps1 -NoPull -CheckOnly
```

교체가 예상되면 진행 중인 대화와 빌드를 먼저 마무리하세요. 다음 명령으로 적용한 뒤 변경한 연동을 확인합니다.

```powershell
.\update-devkit.ps1 -NoPull
```

컨테이너 이름을 바꿔 사용 중이면 `HERMES_CONTAINER_NAME`과 UpdateKit의 `-Container`, 측정 스크립트의 `-ContainerName`, `docker exec`의 이름을 일치시키세요.

**기존 마운트는 업데이트 시 보존됩니다.** 작업 폴더나 데이터 볼륨 이름을 바꾸는 것만으로 기존 파일이 이전되지는 않습니다. 기본 데이터 볼륨은 `hermes-dev-data`이고 컨테이너 안에서는 `/opt/data`에 연결됩니다.

## 글로벌 모델 설정

여기서 **글로벌 모델**은 `default` 프로필에서 새 대화를 시작할 때 사용할 기본 모델입니다. 다른 프로필이나 이미 열려 있는 다른 대화의 모델은 그대로 유지됩니다.

### 제공자 로그인과 최초 설정

Windows PowerShell에서 다음 명령을 실행하세요. 제공자를 선택하고 화면에 따라 OAuth 로그인 또는 API 키 등록을 마친 뒤, 해당 계정에서 사용할 기본 모델을 선택합니다. 새 제공자를 추가할 때도 이 명령을 사용합니다.

```powershell
docker exec -it --user hermes hermes-dev hermes -p default model
```

저장한 제공자와 모델 ID를 PowerShell에서 확인합니다. 기본 설정 파일은 영속 볼륨의 `/opt/data/config.yaml`입니다.

```powershell
docker exec --user hermes hermes-dev hermes -p default config get model.provider
docker exec --user hermes hermes-dev hermes -p default config get model.default
```

### 대화 중 모델 변경

[프로젝트 대화](#프로젝트에서-작업하기)를 연 뒤 `/model`로 인증된 제공자의 모델을 확인하세요. 아래의 `<모델ID>`를 실제 목록에 나온 ID로 바꿔 입력합니다.

| Hermes 대화창 입력 | 적용 범위 |
|---|---|
| `/status` | 현재 대화에 적용된 모델 확인 |
| `/model <모델ID> --global` | 현재 대화에서 전환하고 이 프로필의 기본값으로 저장 |
| `/model <모델ID> --session` | 현재 대화에서만 전환 |
| `/model <모델ID> --once` | 다음 한 턴에만 사용 |
| `/model reset` | 현재 대화의 모델 지정을 해제하고 저장된 기본값으로 복귀 |

예를 들어 OpenAI Codex 인증을 마쳤다면 `/model <모델ID> --provider openai-codex --global`로 제공자도 지정할 수 있습니다. 옵션을 생략하면 최초 설정 여부와 `model.persist_switch_by_default` 값에 따라 저장 여부가 달라집니다.

변경 후 **이전 대화를 재개하지 않고 새 대화**를 열어 `/status`로 확인하세요. 저장한 기본값 자체를 되돌리려면 이전 모델 ID에 `--global`을 붙여 다시 지정합니다. 모델 변경만으로 컨테이너를 다시 만들 필요는 없습니다.

[Hermes CLI 명령](https://hermesagent.com/docs/reference/cli-commands) · [대화창 명령과 적용 범위](https://hermesagent.com/docs/reference/slash-commands)

## 프로젝트에서 작업하기

예를 들어 Windows의 `D:\workspace\nextapp`에서 작업한다면 아래 명령을 PowerShell에서 실행하세요. `--workdir`에 지정한 폴더가 컨테이너 안에 있어야 합니다. `--cli`는 DevKit의 승인 화면을 사용하는 기본 Python CLI를 엽니다.

```powershell
docker exec -it --user hermes --workdir /workspace/nextapp hermes-dev hermes -p default chat --cli
```

이전 대화를 이어갈 때는 다음 명령을 사용합니다. **`latest`는 현재 프로젝트의 대화를 먼저 찾고, 없으면 다른 프로젝트의 최근 대화를 열 수 있습니다.** 재개한 뒤 작업 경로를 확인하세요. 특정 대화를 열려면 `latest` 대신 종료 화면에 표시된 세션 ID를 넣습니다.

```powershell
docker exec -it --user hermes --workdir /workspace/nextapp hermes-dev hermes -p default chat --cli --resume latest
```

컨테이너 셸이 필요할 때는 `docker exec -it --user hermes --workdir /workspace/nextapp hermes-dev bash`로 들어갑니다. 이 안에서는 `hermes -p default chat --cli`처럼 실행합니다. 셸 명령에는 `/workspace/nextapp` 같은 Linux 경로를 사용하세요. [Windows 경로 자동 변환](docs/runtime-integrations.md#windows-경로-자동-변환)은 지원하는 도구의 경로 인자에 적용됩니다.

### 자주 쓰는 세션 고정하기

Hermes 대화창에서 첫 대화를 마친 뒤 `/title 차곡 백엔드`처럼 제목을 붙이고 `/pin`을 입력하세요. 제목이 없는 대화도 고정할 수 있습니다.

| 명령어 | 동작 |
|---|---|
| `/pin` | 현재 세션을 고정합니다. |
| `/pins` | 현재 프로필의 고정 목록을 보여 줍니다. 원하는 행의 `/resume 세션ID`를 복사해 대화를 이어 가세요. |
| `/unpin` | 현재 세션의 고정을 해제합니다. 대화와 제목은 그대로 남습니다. |

세 명령 모두 인자 없이 사용합니다. [Hermes의 기본 고정 목록](https://hermesagent.com/docs/user-guide/sessions#pin-a-session)을 사용하므로 기존에 고정한 세션도 표시됩니다. 메신저에서는 목록 조회와 변경을 지원하지 않습니다.

UpdateKit으로 이미지를 갱신하면 기본 프로필에 `devkit-session-pins`가 활성화됩니다. 사용하지 않으려면 `plugins.disabled`에 `devkit-session-pins`를 추가하고 `plugins.enabled`에서 해당 이름을 빼세요.

### 스킬을 사용하는 예

Hermes 대화창에서 `/dev`를 입력하면 직접 호출할 수 있는 스킬이 표시됩니다. 자연어로 요청해도 됩니다.

| 요청 예시 | 관련 스킬 |
|---|---|
| “주문 기능의 요구사항과 구현 상태를 정리해 줘.” | `/dev-docs-feature` |
| “이 학습 노트를 기술 블로그 글로 다듬어 줘.” | [`/dev-docs-author`](docs/document-author.md) |
| “변경한 API의 명세와 Postman 컬렉션을 갱신해 줘.” | `/dev-api-docs` |
| “현재 변경분에서 회귀 위험과 누락된 테스트를 찾아줘.” | `/dev-change-review` |
| “검증한 변경으로 dev 대상 PR을 만들어 줘.” | `/dev-git-publish` |

DevKit이 기본으로 로드하는 스킬은 `dev-session-policy` 하나입니다. 같은 세션·프로젝트·작업 트리·브랜치·모듈에서 근거가 유효하면 확인한 스킬과 코드 관례를 재사용합니다. 설정이나 관련 구현이 바뀌면 영향을 받는 부분을 다시 확인합니다. [전체 스킬 목록](custom-skills/README.md)에서 Git 초기화, 워크트리 관리, Jira 등 나머지 사용법을 볼 수 있습니다.

분석만 요청하면 바로 조사합니다. 변경 전에는 **구현 계획**과 **사용 스킬**을 확인하고 선택 화면에서 **작업 진행**, **작업 보류**, **추가 요구사항** 중 하나를 고릅니다. 추가 요구사항을 입력하면 계획을 수정하고 다시 승인을 받습니다. 같은 승인 범위의 구현과 재검증은 이어서 진행합니다.

Git 게시나 브랜치 삭제는 따로 요청해야 합니다. Kanban 기록도 요청할 때만 남깁니다. [승인과 재사용 기준](docs/session-approval.md)은 에이전트의 작업 절차이며 파일 쓰기 권한 자체를 제한하지는 않습니다.

## UpdateKit 실행

실제 파일명은 [update-devkit.ps1](update-devkit.ps1)입니다. PR 병합 후 Windows PowerShell에서 다음 명령으로 예상 동작부터 확인하세요.

```powershell
Set-Location D:\workspace\hermes-agent-devkit
git status --short --branch
.\update-devkit.ps1 -CheckOnly
```

기본 대상은 `origin/dev`입니다. 현재 브랜치가 `dev`이고 미커밋·미추적 변경이 없어야 합니다. `-CheckOnly`는 원격 추적 정보를 갱신하고 예상 동작을 출력합니다. 작업 트리 병합, 이미지 빌드, 컨테이너 변경과 마운트 이력 저장은 생략합니다.

| 마지막 `[CHECK]` 출력 | 적용할 때 일어나는 일 |
|---|---|
| `container=reuse` | 실행 중인 컨테이너와 CLI를 유지합니다. |
| `container=start existing` | 중지된 기존 컨테이너를 시작합니다. |
| `container=create` | 컨테이너를 처음 만듭니다. |
| `container=configuration changed; recreate` | 환경 변수 등 서비스 설정이 바뀌어 컨테이너를 교체합니다. |
| `container=recreate if image changes` | 빌드한 이미지가 달라지면 교체합니다. |
| `container=force-recreate` | 캐시 없이 다시 빌드하고 강제로 교체합니다. |
| `Re-evaluate after pull` | 원격의 업데이트 스크립트나 Compose 정의가 변경되어 적용 중에 다시 판단합니다. |

`Build=True`는 빌드가 필요하다는 뜻입니다. 교체 가능성이 있다면 실행 중인 작업을 끝내고 다음 명령을 실행하세요.

```powershell
.\update-devkit.ps1
```

기본 실행은 `git merge --ff-only`로 원격 변경을 반영합니다. 완료 메시지의 `UPDATED_TO`와 `git rev-parse HEAD`를 비교하세요. 마운트된 스킬과 공통 정책은 보통 이미지 빌드 없이 반영됩니다. 새 정책을 사용하려면 Hermes 대화를 새로 시작하세요.

컨테이너를 재사용할 때도 누락된 플러그인과 설정을 확인합니다. 명시적으로 끈 항목은 그대로 두고 설치한 버전이나 설정이 충돌하면 중단합니다. `-CheckOnly`는 설치하거나 서버를 켜지 않습니다. 시안 서버가 응답하지 않으면 `.\scripts\design-plugins.ps1 -Mode status`로 설치·CLI·HTTP 상태를 확인하세요. [설치 및 복구 방법](docs/design-plugins.md)을 참고하세요.

### 필요한 경우에만 쓰는 옵션

| 목적 | PowerShell 명령 |
|---|---|
| 로컬 설정만 확인 | `.\update-devkit.ps1 -NoPull -CheckOnly` |
| 현재 로컬 브랜치의 커밋만 적용 | `.\update-devkit.ps1 -Branch (git branch --show-current) -NoPull` |
| 강제 교체 전 확인 | `.\update-devkit.ps1 -ForceRebuild -CheckOnly` |
| 최신 기본 이미지를 받아 캐시 없이 빌드하고 강제 교체 | `.\update-devkit.ps1 -ForceRebuild` |

`-NoPull`은 Git 동기화만 생략합니다. 이미지 입력이 달라졌거나 빌드 기록·로컬 이미지가 없으면 빌드할 수 있습니다. 기존 컨테이너를 교체하기 전 읽기 전용 설정 검사가 실패하면 교체를 중단합니다. 이전 역할 프로필을 사용하던 환경은 [수동 이관 안내](docs/devkit-migration.md)를 확인하세요.

## 스킬 효율 측정

실행 중인 컨테이너를 대상으로 **Windows PowerShell의 DevKit 루트**에서 실행하세요. 스크립트가 결과를 Windows에 직접 저장하므로 컨테이너에서 `docker cp`를 실행할 필요가 없습니다.

### 한 번 측정하고 비교하기

기본 명령은 `.\tools\metrics\measure-devkit.ps1`이며 최근 7일을 집계합니다. 14일 단위로 보고 싶다면 아래처럼 기간을 지정하세요. 기본 측정과 예약 측정은 새 모델 요청을 보내지 않습니다.

```powershell
.\tools\metrics\measure-devkit.ps1 -Days 14
```

콘솔에 표시된 실행 폴더에서 `summary.md`와 `comparison.md`를 엽니다. 같은 기간으로 두 번 이상 측정하면 직전 정상 결과와 비교할 수 있습니다. 결과는 DevKit 루트의 `metrics/`에 누적되고 Git과 Docker 빌드에서 제외됩니다.

| 확인하려는 내용 | 파일과 해석 |
|---|---|
| 자동 로딩 정책과 스킬 목록의 크기 | `summary.md`의 **세션 정책 파일(B)**, **스킬 색인(B)**을 확인합니다. 두 값의 단위는 바이트입니다. |
| 토큰 사용량 | `metrics.json`의 `usage.total_tokens`는 입력·출력과 캐시 읽기·쓰기를 합친 값입니다. |
| 반복 조회가 줄었는지 | `metrics.json`의 `usage.body_reads`와 `usage.body_repeats`를 비교합니다. 참조 파일은 `reference_reads`와 `reference_repeats`로 분리합니다. |
| 기간별 추세 | `metrics/history.csv`의 정상 실행을 같은 기간·비슷한 업무량 기준으로 비교하세요. 기간이 겹치는 값을 합산하지 마세요. |
| 마지막 정상 결과 | `metrics/latest.json`에 유지됩니다. `partial`이면 이번 실행 폴더의 `metrics.json`에서 `missing`을 확인하세요. |

예를 들어 아래 명령은 최근 정상 측정 5회의 세션 수, 정책 파일 크기, 본문 조회와 반복 요청 수를 보여 줍니다.

```powershell
Import-Csv .\metrics\history.csv |
    Where-Object { $_.status -eq 'ok' } |
    Select-Object -Last 5 -Property utc, days, sessions, policy_bytes, body_reads, body_repeats
```

사용량은 해당 기간에 **시작한 CLI 세션**을 집계합니다. 반복 횟수는 같은 세션에서 같은 파일을 두 번째부터 요청한 횟수입니다. 자동 로드와 일반 파일 읽기는 집계에서 제외하며, 실패한 요청이나 짧은 응답도 포함될 수 있습니다.

### 매주 자동 측정하기

다음 명령은 Windows 작업 스케줄러에 `HermesDevKit-Metrics`를 등록하고 상태를 확인합니다. 매주 월요일 오전 9시(PC 현지 시각)에 실행되며 Docker Desktop과 컨테이너가 실행 중이어야 합니다.

```powershell
.\tools\metrics\measure-devkit.ps1 -InstallSchedule -Days 7
.\tools\metrics\measure-devkit.ps1 -ScheduleStatus
```

예약을 해제할 때는 `.\tools\metrics\measure-devkit.ps1 -RemoveSchedule`을 실행합니다. 기존 보고서는 남습니다.

### 실제 모델로 조회 시간 측정하기

**이 명령은 요금이나 구독 한도를 소모할 수 있습니다.** 스킬을 읽지 않는 요청과 본문을 한 번 읽는 요청을 한 쌍으로 비교합니다. `-Repeat 5`는 최대 10개의 새 대화를 시작합니다.

```powershell
.\tools\metrics\measure-devkit.ps1 -Benchmark -Skill dev-project-pattern -Repeat 5
```

`benchmark.json`의 `skill_ms`는 스킬 조회 시간, `elapsed_ms`는 전체 요청 시간입니다. 입력 토큰 차이에는 질문과 모델 처리 차이도 포함되므로 스킬 자체의 정확한 토큰 비용으로 해석하지 마세요. [상세 측정 기준](docs/devkit-metrics.md)에서 비교 방법과 누락 원인을 확인할 수 있습니다.

## MCP 연결

Context7은 기본으로 등록합니다. IntelliJ IDEA와 DataGrip은 각 IDE에서 **MCP Server**를 켜고 **Streamable HTTP** 주소에 표시된 포트를 [환경 변수](#선택-연동)에 지정하세요. 두 IDE를 함께 사용하면 포트를 구분합니다. 설정을 적용한 다음 PowerShell에서 사용하는 서버만 검사하세요.

```powershell
docker exec --user hermes hermes-dev hermes -p default mcp list
docker exec --user hermes hermes-dev hermes -p default mcp test context7
```

| 선택 연동 | PowerShell 연결 검사 | DevKit이 허용하는 도구 |
|---|---|---|
| IntelliJ IDEA | `docker exec --user hermes hermes-dev hermes -p default mcp test jetbrains` | 코드 분석 6개와 DB 연결·구조 조회 7개 |
| DataGrip | `docker exec --user hermes hermes-dev hermes -p default mcp test datagrip` | DB 연결·구조 조회 7개 |

`mcp list`에서 선택한 도구 수를, `mcp test`에서 연결과 도구 검색 성공 여부를 확인합니다. 테스트에는 서버가 제공하는 전체 도구가 보일 수 있습니다. 두 IDE의 자동 등록 설정은 **DB 연결 확인과 구조 조회**만 지원하며 행 조회나 SQL·DDL 실행 도구는 제외합니다.

새 대화에서 “DataGrip에 등록된 Oracle 연결에서 TUNING 스키마의 테이블 이름만 확인해 줘”처럼 대상 IDE와 스키마를 지정하세요. [IDE별 설정과 연결 진단](docs/runtime-integrations.md#jetbrains-mcp)을 참고하세요.

## GitHub 게시 준비

커밋이나 PR을 게시할 때만 설정합니다. Windows PowerShell에서 대상 프로젝트의 셸로 들어갑니다.

```powershell
docker exec -it --user hermes --workdir /workspace/nextapp hermes-dev bash
```

**컨테이너 셸**에서 기존 작성자와 GitHub 인증을 먼저 확인합니다.

```bash
git config --get user.name
git config --get user.email
gh auth status
```

프로젝트별 작성자가 이미 있다면 유지하세요. 작성자 정보가 없고 `.env`에 두 값을 설정했다면 필요한 항목만 실행합니다. GitHub 로그인은 인증이 없을 때만 진행하세요.

```bash
[ -n "$HERMES_GIT_USER_NAME" ] && git config --global user.name "$HERMES_GIT_USER_NAME"
[ -n "$HERMES_GIT_USER_EMAIL" ] && git config --global user.email "$HERMES_GIT_USER_EMAIL"
gh auth login --hostname github.com --git-protocol https --web
```

컨테이너의 기본 저장 위치는 Git 설정이 `/opt/data/gitconfig`, GitHub CLI 인증이 `/opt/data/gh`입니다. `exit`로 PowerShell에 돌아옵니다.

## 문제 해결

| 증상 | 먼저 확인할 내용 |
|---|---|
| `Cannot connect to the Docker daemon` | 컨테이너 안이라면 `exit`로 나옵니다. Windows에서 Docker Desktop을 시작하고 `docker version`에 서버 정보가 표시되는지 확인하세요. |
| `DevKit has local changes` 또는 `Expected branch` | DevKit 루트에서 `git status --short --branch`로 변경 파일과 브랜치를 확인합니다. 로컬 작업을 보존한 뒤 다시 실행하세요. |
| `Local commits/divergence detected` | `git log --oneline --left-right HEAD...origin/dev`로 로컬 커밋과 원격 변경을 확인하세요. UpdateKit은 분기된 이력을 자동으로 합치지 않습니다. |
| 컨테이너가 준비되지 않음 | PowerShell에서 `docker ps -a`와 `docker logs --tail 100 hermes-dev`를 확인하세요. 로그를 공유할 때는 인증 정보와 개인 경로를 가리세요. |
| IDE 연결 시 `403` 또는 시간 초과 | IDE 실행 상태, 실제 포트, `/stream` 경로와 [Host 헤더 진단](docs/runtime-integrations.md#허용-도구와-문제-해결)을 확인하세요. |
| 측정 결과가 갱신되지 않음 | 컨테이너와 예약 상태를 확인하고 최신 실행 폴더의 `status.json` 또는 `metrics.json`을 확인하세요. |

### 마운트가 달라졌다는 경고가 뜰 때

컨테이너 사용을 멈추고 UpdateKit이 출력한 이력 폴더의 `before.json`과 `after.json`을 비교하세요. `comparison.before_only`와 `comparison.after_only`에서 원본·대상 경로와 읽기 전용 여부를 확인합니다. 빌드나 교체 전 검사에서 중단됐다면 `before.json`만 남을 수 있습니다.

```powershell
Get-ChildItem "$env:LOCALAPPDATA\HermesAgentDevKit\update-history" -Directory |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 3 -Property FullName
```

이력 저장 위치는 PowerShell 환경 변수 `HERMES_DEVKIT_UPDATE_HISTORY_ROOT`에 지정한 절대 경로로 변경할 수 있습니다. 이력에는 호스트 경로가 포함됩니다. 기록은 자동 복구용 백업이 아닙니다. 모델 인증·메모리·세션·Kanban 기록이 있는 `/opt/data` 볼륨을 삭제하거나 강제 재생성을 반복하지 마세요.

## 개발자 참고 자료

- [스킬 이름과 기존 설정 전환](docs/naming-migration.md) · [승인 화면과 검증 절차](docs/session-approval.md)
- [CI 검증 범위](docs/validation-history.md) · [실제 워크플로](.github/workflows/verify.yml)
- [빌드와 테스트 검증 기준](shared/references/verification-level-policy.md) · [Maven 실행 환경](shared/references/maven-runtime.md)

Java 프로젝트는 기존 JDK와 Maven·Gradle 설정을 따릅니다. Windows 마운트에서 빌드 결과와 캐시를 분리할 때는 `/opt/devkit/scripts/verification/`의 실행기를 사용합니다. Node 프로젝트는 기존 패키지 관리자와 잠금 파일을 유지합니다.
