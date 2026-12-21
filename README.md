# Hermes Agent DevKit

Windows 11 + Docker Desktop에서 Hermes **default 프로필의 직접 개발**을 사용하는 환경이다. 사용자가 현재 세션에서 분석·구현·테스트·수정을 요청한다. DevKit의 Orchestrator/Coder/Reviewer 역할, Direct/Standard 분류·승인·자동 위임은 제거했다. Hermes 자체의 일반 프로필 기능을 제거하거나 사용자 정의 프로필을 일괄 삭제하지는 않는다.

```text
사용자 ↔ default Hermes 세션
           ├─ 기존 프로젝트 규칙 + 필요한 개발 스킬
           ├─ 구현 → 위험 기반 테스트 → 자체 검토 → 반복 수정
           ├─ Worktree / Git 게시 (요청 시)
           └─ Kanban 기록 (요청 시, 실행 Gate 아님)
```

## 유지되는 기능

Java/Kotlin/Spring/JPA, TypeScript/React/Next.js, API·DBML·DB 마이그레이션·SQL·성능·인프라·화면 검증을 필요한 때에만 로드한다. 기존 프로젝트 패턴·버전·의존성·테스트 프레임워크를 우선한다. 모든 작업에 UI 검증이나 package 빌드를 강제하지 않는다.

JDK 8/17/21, Git 상대 Worktree, Maven·Gradle·Node/pnpm의 Linux 내부 캐시/산출물 격리, 실행 제한 시간·자식 프로세스 종료·유효한 PASS 증거 재사용, 영어 코드 로그·비밀 정보 보호 규칙을 유지한다. 자체 검토는 독립 Reviewer 승인과 다르다.

전체 DevKit 스킬은 [작업 분야별 목록](custom-skills/README.md)에서 볼 수 있다. Hermes 대화창에서 `/dev`를 입력하면 다음 DevKit 스킬이 자동완성 후보에 표시된다. 같은 작업을 자연어로 요청해도 된다.

| 요청 | 슬래시 명령 |
|---|---|
| 기존 비Git 폴더의 로컬 Git 초기화·최초 커밋 | `/dev-git-init` (Java·Node·Python·IDE `.gitignore` 템플릿 포함) |
| 분리된 작업 공간 생성 / 제거 | `/dev-worktree-create` / `/dev-worktree-remove` |
| Git 커밋·푸시·PR 게시 | `/dev-git-publish` |
| 병합 후 Worktree·브랜치 정리 | `/dev-git-cleanup` |
| 기능 논의·문서화·진행 상태 확인 | `/dev-docs-feature` |
| 한국어 문서·기술 블로그 작성, 코칭 및 티스토리 HTML 출력 | `/dev-docs-author` |
| Markdown API 명세 작성·검토 | `/dev-api-spec` |
| OpenAPI·Postman 문서 생성·갱신 | `/dev-api-docs` |
| Jira 요구사항 읽기 | `/dev-work-intake` |
| 변경사항 자체 리뷰 | `/dev-change-review` |

`dev-git-init`은 기존 프로젝트 파일과 `.gitignore`를 보존하고 승인된 파일만 최초 커밋한다. JAR·XLSX·ZIP은 최종 산출물일 수 있어 기본적으로 일괄 제외하지 않는다. 기본 브랜치는 `dev`, 최초 커밋 메시지는 `chore(init): initialize workspace`이며 원격 연결과 푸시는 하지 않는다.

`dev-session-policy`만 기본 자동 로드한다. 프로젝트 구조 조사(`dev-project-pattern`)와 언어별 구현·테스트 지침은 요청 내용과 프로젝트에 맞춰 세션이 선택한다. 스킬 전체 본문을 매번 로드하지 않는다. 별도 Managed Project 등록, Board 생성, 모델 등급 선택, Worker 소유권 검사는 없다.

`dev-docs-author`는 자연스러운 한국어와 내용 보존을 우선한다. 실제 DOCX/PPTX/XLSX/CSV/PDF 작업은 설치된 Hermes 공식 스킬에 맡기며, 문서 요청에서만 필요한 정책을 읽는다. [사용 방법과 검증 범위](docs/document-author.md)를 참고한다.

DevKit의 커스텀 스킬 32개는 모두 `dev-구분-스킬명` 형식을 쓴다. 예를 들어 `dev-git-init`은 Git 초기화, `dev-git-publish`는 Git 게시를 담당한다. 옛 스킬명과 경로는 업데이트 시 관리 항목만 새 이름으로 전환한다. 기존 백업과 복구 기록은 보존한다. [명칭 변경과 기존 설정 전환](docs/naming-migration.md)을 참고한다.

## 변경 작업 전 계획과 스킬 확인

논의·설계 비교·원인 분석에서는 기존처럼 자유롭게 대화한다. 실제 코드·문서·설정 등을 변경할 시점에만 `dev-session-policy`가 **`# 구현 계획` → `# 사용 스킬`**을 한 번 보여주고 사용자 승인을 기다린다. 스킬은 본문을 실제 읽은 근거가 있을 때만 확인 완료로 표시한다.

승인은 기본 Hermes CLI의 선택 화면으로 받는다: **작업 진행 / 작업 보류 / 추가 요구사항**. 3번을 선택하면 즉시 입력 모드로 바뀌며, 추가 입력은 승인이 아니라 계획 수정 요청이다. 취소·빈 입력·미지원 UI는 자동 승인하지 않는다.

이미 공개한 동일 계획을 승인했다면 다시 묻지 않고 구현·테스트·동일 범위의 수정을 이어간다. 범위나 위험이 실질적으로 커질 때만 변경분을 재승인받는다. 별도 Kanban/Worker/Reviewer나 승인 저장소는 추가하지 않는다. 이 규칙은 에이전트 동작 정책이며 파일 쓰기 도구를 차단하는 런타임 잠금은 아니다.

최신 코드 적용 후에는 새 Hermes 세션에서 자동 로드된 정책을 확인한다. 열려 있던 세션이 이미 읽은 스킬 내용은 자동 갱신됐다고 가정하지 않는다. 대화 예시와 수동 검증 기준은 `docs/session-approval.md`를 참고한다.

## 설치

Docker Desktop, Git, Windows PowerShell 5.1 이상이 필요하다. 저장소의 운영 브랜치는 `dev`다. 아직 병합되지 않은 변경은 일반 `dev` 업데이트에 적용되지 않는다.

```powershell
git clone https://github.com/kwang-sub/hermes-agent-devkit.git
cd hermes-agent-devkit
git switch dev
if (Test-Path .env) { throw '.env exists; preserve it and edit explicitly.' }
Copy-Item sample.env .env
notepad .env
```

Dashboard 인증 값과 호스트 Workspace 등을 `.env`에 지정한다. Git 작성자 및 연동 값은 필요한 경우 설정한다. API 키·OAuth·실제 `.env`는 저장소에 커밋하지 않는다. 기존 `.env`를 sample로 덮어쓰지 않는다.

```powershell
.\update-devkit.ps1
```

신규 데이터 볼륨도 이미지의 서비스 시작 전 초기화가 default 설정과 스킬을 구성한다. `init-profiles.ps1`는 필요하지 않으며 제공하지 않는다. 모델·OAuth는 default에서 사용자 본인이 설정한다.

```powershell
docker exec -it --user hermes --workdir /workspace/hermes-agent-devkit hermes-dev /opt/hermes/.venv/bin/hermes -p default model
docker exec -it --user hermes --workdir /workspace/hermes-agent-devkit hermes-dev /opt/hermes/.venv/bin/hermes -p default
```

다른 프로젝트 작업은 실제 bind 경로에 대응하는 `--workdir`를 사용한다. `/workspace`와 `hermes-dev`는 기본값이며 환경설정이 다르면 맞게 지정한다. 작업할 프로젝트 경로에서 시작하면 된다.

## 업데이트

먼저 `-CheckOnly`로 교체 가능성을 확인한다. 기존 이미지에 빌드 기록이 없으면 최초 업데이트에서 한 번 빌드하고 컨테이너가 교체될 수 있다. 교체 가능성이 있을 때는 실행 중인 CLI와 빌드 작업을 먼저 마무리한다.

```powershell
.\update-devkit.ps1 -CheckOnly
.\update-devkit.ps1
# 로컬 브랜치만 확인하거나 적용할 때
.\update-devkit.ps1 -Branch <현재-브랜치> -NoPull -CheckOnly
# 최신 공식 기본 이미지 확인 및 캐시 없이 재빌드, 강제 교체
.\update-devkit.ps1 -ForceRebuild
```

| 변경 내용 | 기본 실행 결과 |
|---|---|
| 변경 없음, 일반 문서, 마운트한 스킬 문서 또는 공통 정책만 변경 | 빌드 생략, 기존 컨테이너와 실행 중인 CLI 유지 |
| 동일한 설정으로 중지된 컨테이너 | 기존 컨테이너 시작 |
| 실제 적용되는 환경변수나 서비스 설정 변경 | 이미지가 같으면 빌드 생략, Compose가 변경을 반영할 때 교체 |
| 이미지 입력 변경, 태그 누락 또는 이미지 불일치 | `build --pull` 후 이미지나 설정이 바뀌면 교체 |

스킬 파일은 마운트를 통해 반영된다. 목록이나 세션 시작 정책을 다시 읽으려면 새 CLI 세션을 연다. 이미지에 복사하는 `custom-skills/_lib/process_execution.py`는 빌드 대상이다. 이미지 입력은 Git 트리와 Compose 빌드 설정을 기준으로 비교한다. 소스 변경이 없어도 공식 Hermes 이미지의 최신 버전을 받으려면 `-ForceRebuild`를 사용한다.

`-CheckOnly`는 원격 추적 정보를 갱신하고 예상 동작만 출력한다. 작업 트리 병합, 빌드, 컨테이너 변경 및 마운트 이력 기록을 생략한다. 원격에서 업데이트 절차나 Compose 정의가 변경되면 적용 시 재판정이 필요하다고 안내한다. `-NoPull`과 함께 쓰면 원격 조회도 생략한다.

빌드나 교체 전 읽기 전용 설정 확인에 실패하면 기존 컨테이너를 교체하지 않는다. 기존 `-SkipVerify` 등 호환 인수로 데이터 보호를 생략할 수 없다. GitHub 인증, JDK/pnpm 버전 검사, 기능별 검증은 업데이트에서 실행하지 않는다.

`/opt/data`의 named volume/host bind, Windows Workspace/Temp, 외부 읽기 전용 마운트 및 사용자 마운트는 기존 식별자와 권한을 보존한다. 알 수 없는 마운트 유형, 중복 대상 또는 실제 Workspace 불일치는 자동 변경하지 않는다.

기존 Orchestrator/Coder/Reviewer 프로필과 미완료 이관 기록은 자동으로 이동하지 않는다. 과거 환경에서 처음 전환하는 경우에만 [수동 이관 안내](docs/devkit-migration.md)를 따른다.

### 마운트 진단 이력

업데이터는 `%LOCALAPPDATA%\HermesAgentDevKit\update-history\<UTC 시각>-<GUID>\`에 실행별 `before.json`과 `after.json`을 기록하고 실제 저장 경로를 출력한다. `before.json`은 적용 전에, `after.json`은 Compose 기동 확인 후 컨테이너를 조회했을 때 기록한다. 빌드나 사전 검사에서 중단되면 `before.json`만 남을 수 있다. 성공·실패 후에도 이력을 자동 삭제하거나 다음 실행으로 덮어쓰지 않는다.

기록에는 마운트 필드, 기존 비교 함수의 서명, 컨테이너·이미지 ID와 UTC 시각만 포함한다. `after.json`의 `comparison`에는 대소문자를 구분한 일치 여부와 `before_only` / `after_only` 차이가 들어가며 불일치 행은 콘솔에도 표시한다. 전체 inspect, 환경변수, 인증 값, Compose 설정은 저장하지 않는다. 마운트의 호스트 경로는 포함되므로 이력은 필요한 범위에서 공유한다.

저장 위치를 바꾸려면 실행할 PowerShell 세션에서 `HERMES_DEVKIT_UPDATE_HISTORY_ROOT` 환경변수에 절대 경로를 지정한다. 이력 저장 실패는 경고로 안내하며 기존 마운트 판정과 업데이트 성공·실패 처리는 그대로 유지한다. 이력 수집은 과거 실행의 마운트를 복원하거나 마운트 불일치를 자동 수정하지 않는다.

## 보존과 복구

- 모델·OAuth·메모리·세션·Kanban DB·프로젝트 파일·기존 알림 기록은 삭제하지 않는다.
- 기본 스킬 등록만 기존 설정에 반영한다. 변경 전 설정은 private backup에 보관한다.
- 이전 역할 프로필 archive와 backup, 마이그레이션 journal은 그대로 유지한다.
- 오류가 발생해도 반복 재생성하거나 데이터를 삭제하지 않는다. `docker compose logs`와 마운트 이력을 확인한다.

이전 역할을 명시적으로 이관할 때는 `docs/devkit-migration.md`를 사용한다. 일상 업데이트에 이관 명령은 필요하지 않다.

## GitHub 게시 설정 (필요한 경우만)

기존 Git 작성자와 `/opt/data/gh`의 인증을 유지한다. 신규 환경이라 Git 작성자 또는 GitHub 인증이 필요한 경우에만 컨테이너에서 설정한다.

```powershell
docker exec -it --user hermes hermes-dev sh
```

```bash
git config --global user.name "$HERMES_GIT_USER_NAME"
git config --global user.email "$HERMES_GIT_USER_EMAIL"
gh auth login --hostname github.com --git-protocol https --web
```

위 이름·이메일은 .env에서 비어 있지 않게 설정한 경우의 예시다. 기존 프로젝트별 설정이 있으면 그 설정을 우선한다. 토큰을 소스나 .env에 기록하지 않는다.

## Hermes 공식 기능

[Context7 기본 MCP와 Windows 경로 자동 변환](docs/runtime-integrations.md)은 컨테이너를 업데이트하고 새 세션에서 사용한다. 기본 작업 폴더에서는 `D:\workspace\demo`를 경로 인자로 지정하면 `/workspace/demo`가 적용된다. 반대로 JetBrains MCP의 `projectPath`에 `/workspace/demo`를 지정하면 `D:/workspace/demo`가 전달된다. 셸 명령문 자체는 변환하지 않는다.

[JetBrains MCP](docs/runtime-integrations.md#jetbrains-mcp)는 선택 사항이다. `.env`의 `JETBRAINS_MCP_PORT`에 IntelliJ 내장 MCP 서버의 Streamable HTTP 포트를 지정하면 코드 분석 도구 6개와 [DB 연결 확인 및 구조 조회 도구 7개](docs/runtime-integrations.md#데이터베이스-구조-조회)를 함께 등록한다. [DataGrip](docs/runtime-integrations.md#datagrip-연결)은 `DATAGRIP_MCP_PORT`에 별도 포트를 지정하며 같은 DB 도구 7개만 허용한다. 두 IDE는 각각 또는 동시에 사용할 수 있다. SQL 실행과 데이터 행 조회 도구는 제외한다.

Gateway, Kanban, Browser, Security, Dashboard는 Hermes 공식 구현을 사용한다. DevKit은 직접 개발을 위한 기존 작업 분배기 비활성화만 유지한다. DevKit 자동완성 필터는 마운트된 `custom-skills/<카테고리>/` 아래의 DevKit 스킬만 대상으로 한다. 공식 스킬과 다른 경로에 설치한 스킬은 Hermes의 기존 표시·호출 규칙을 따른다. 새 Hermes 버전에서 자동완성 필터를 적용할 수 없으면 이미지 빌드에 경고를 기록하고 Hermes 기본 목록을 사용한다. 기존 카드, 세션, 프로필, 알림 설정은 보존한다.

질문과 선택지의 색상은 Hermes의 활성 스킨을 따른다. DevKit은 질문을 청록색으로, 추천 항목을 녹색으로 고정하지 않는다. 기본 승인 UI는 DevKit의 유지 기능이다. 승인 본문 렌더링은 호환되지 않으면 원본 파일을 보존하고 경고하며, 실제 승인 결과 판단은 변경하지 않는다.

## 세션 내 분석 재사용과 스킬 측정

같은 세션에서 프로젝트 루트·작업 트리·브랜치·모듈이 같고 근거가 유효하면 확인한 스킬 본문과 프로젝트 관례를 재사용한다. 변경된 설정과 관련 구현은 다시 확인한다. [재사용 기준](docs/session-approval.md#프로젝트-분석-재사용-확인)에 따라 승인·권한·현재 Git 상태와 테스트 결과는 별도로 확인한다.

Windows PowerShell에서 다음 명령으로 실행 중인 DevKit의 프롬프트 크기와 최근 7일의 CLI 사용량을 수집한다. 기본 측정에는 모델 요청이 없다.

```powershell
.\tools\metrics\measure-devkit.ps1
```

결과는 DevKit 루트의 `metrics/`에 누적하며 Git과 Docker 빌드에서 제외한다. [측정값 해석과 주간 예약 방법](docs/devkit-metrics.md)을 참고한다.

## 검증

CI는 `.github/workflows/verify.yml` 하나다. 스킬을 추가하거나 수정한 PR에서는 이름과 자동완성 표시 설정을 검증한다. 런타임 관련 변경이나 수동 실행에서는 Docker 이미지 빌드, 승인 UI, 실제 Hermes 자동완성·에이전트 스킬 조회, PowerShell 마운트·업데이트도 검증한다. 문서 문구·전체 회귀·일일 최신 Hermes 검사와 개별 기능별 CI는 실행하지 않는다. 보존된 테스트는 실제 관련 기능을 변경할 때 직접 실행한다. CI 통과를 사용자 Windows PC의 정상 업데이트나 실제 모델 응답 확인과 동일하게 보고하지 않는다.

Maven/Gradle 표준 실행기는 `/opt/devkit/scripts/verification/`에 있다. Node 프로젝트는 기존 npm/pnpm/Yarn/Bun 환경을 사용하며 `dev-node-dependencies`의 격리·캐시 도구는 필요한 경우 선택한다. 기본 Node/npm을 제공하고 pnpm은 선택적으로 설치한다. Yarn/Bun은 해당 실행 환경이 있을 때 사용한다. DevKit을 위한 잠금 파일 마이그레이션은 필요하지 않다. 시간·외부 서비스에 의존하는 검증은 `--no-reuse`로 캐시를 우회한다. 실행되지 않은 테스트나 미확인 결과를 PASS라고 보고하지 않는다.

상세 전환 경계는 `docs/devkit-migration.md`, 검증 이동 내역은 `docs/validation-history.md`를 참고한다.
