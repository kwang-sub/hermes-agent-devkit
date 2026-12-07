# DevKit 스킬

8개 주제의 스킬 36개를 용도와 호출 방식으로 정리했다. 스킬 이름을 누르면 해당 지시문을 열 수 있다.

- **직접 호출 · 11개**는 `/` 자동완성에 표시된다. 예를 들어 `/dev-git-publish`를 선택하거나 “변경분으로 PR을 만들어줘”라고 요청한다.
- **세션 선택 · 24개**는 요청 내용과 프로젝트의 기술 스택에 맞춰 세션이 필요한 때 읽는다.
- **세션 기본 · 1개**는 새 세션에서 자동으로 읽는 `dev-session-policy`다.

## 세션과 작업 진행 · `workflow`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-session-policy](workflow/dev-session-policy/SKILL.md) | 세션 기본 | 현재 요청을 논의·조사·구현으로 구분하고, 변경 전에 계획과 사용할 스킬을 제시한다. |
| [dev-work-intake](workflow/dev-work-intake/SKILL.md) | 직접 호출 | Jira Cloud 이슈를 읽고 요구사항과 인수 조건을 JSON·Markdown 작업 항목으로 정리한다. |
| [dev-project-pattern](workflow/dev-project-pattern/SKILL.md) | 세션 선택 | 관련 소스·빌드·테스트를 살펴 프로젝트가 이미 쓰는 구조와 구현 관례를 찾는다. |
| [dev-change-review](workflow/dev-change-review/SKILL.md) | 직접 호출 | 현재 변경분을 자체 리뷰하고, 회귀 위험과 테스트 결과를 정리한다. |

## Git과 작업 공간 · `git`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-git-init](git/dev-git-init/SKILL.md) | 직접 호출 | Git이 없는 폴더를 로컬 저장소로 초기화하고 요청에 따라 최초 커밋을 만든다. |
| [dev-worktree-create](git/dev-worktree-create/SKILL.md) | 직접 호출 | 지정한 브랜치의 작업을 분리할 Git 워크트리를 만든다. |
| [dev-worktree-remove](git/dev-worktree-remove/SKILL.md) | 직접 호출 | 미커밋·미추적 파일을 점검하고 선택한 워크트리를 제거한다. 브랜치는 보존한다. |
| [dev-git-publish](git/dev-git-publish/SKILL.md) | 직접 호출 | 검증한 변경을 커밋·푸시하고 PR 제목과 본문을 확인한 뒤 게시한다. |
| [dev-git-cleanup](git/dev-git-cleanup/SKILL.md) | 직접 호출 | 병합 여부를 확인하고 선택한 워크트리와 로컬·원격 브랜치를 정리한다. |

## 문서 작성과 참고 자료 · `docs`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-docs-feature](docs/dev-docs-feature/SKILL.md) | 직접 호출 | 기능 요구사항을 Markdown에 기록하고 실제 구현·검증 근거로 진행 상태를 갱신한다. |
| [dev-docs-author](docs/dev-docs-author/SKILL.md) | 직접 호출 | 업무 문서를 한국어로 작성·편집한다. 새 PPT는 HTML 시안을 선택한 뒤 편집 가능한 PPTX로 만든다. |
| [dev-docs-reference](docs/dev-docs-reference/SKILL.md) | 세션 선택 | 실제 설치 버전과 공식 문서·소스·타입 정의를 대조해 외부 API 사용법을 확인한다. |

## API 설계와 계약 · `api`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-api-spec](api/dev-api-spec/SKILL.md) | 직접 호출 | 새 API의 Markdown 규격을 작성하거나 기존 구현에서 누락된 규격을 복원한다. |
| [dev-api-contract](api/dev-api-contract/SKILL.md) | 세션 선택 | 서버 DTO와 클라이언트 호출 코드의 메서드·경로·필드·오류·null 허용 여부를 대조한다. |
| [dev-api-docs](api/dev-api-docs/SKILL.md) | 직접 호출 | 합의된 규격과 실제 코드를 기준으로 OpenAPI/Swagger 문서와 Postman 컬렉션을 갱신한다. |

## Java·Kotlin·Spring · `backend`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-java-guidelines](backend/dev-java-guidelines/SKILL.md) | 세션 선택 | 프로젝트의 Java 버전에 맞춰 언어 기능, 컬렉션, Optional과 동시성 사용을 검토한다. |
| [dev-kotlin-guidelines](backend/dev-kotlin-guidelines/SKILL.md) | 세션 선택 | Kotlin/JVM의 null 안전성, 불변 모델, 코루틴과 Spring/JPA 연동 규칙을 적용한다. |
| [dev-spring-feature](backend/dev-spring-feature/SKILL.md) | 세션 선택 | Spring 기능을 구현할 때 컨트롤러·서비스·DTO와 입력 검증·예외 처리를 함께 다룬다. |
| [dev-spring-guidelines](backend/dev-spring-guidelines/SKILL.md) | 세션 선택 | Spring 버전과 기존 코드에 맞춰 의존성 주입, 설정, 트랜잭션 등 공통 규칙을 적용한다. |
| [dev-spring-data](backend/dev-spring-data/SKILL.md) | 세션 선택 | Spring Data JPA의 단순 조회는 메서드 쿼리, 복잡한 동적 조회는 QueryDSL로 구현한다. |
| [dev-spring-refactor](backend/dev-spring-refactor/SKILL.md) | 세션 선택 | 변경한 Spring 코드의 기존 동작을 유지하면서 뒤섞인 책임을 분리한다. |
| [dev-spring-test](backend/dev-spring-test/SKILL.md) | 세션 선택 | Spring·JPA 변경 위험에 맞춰 프로젝트의 기존 도구와 작성 방식으로 테스트한다. |

## 프런트엔드 · `frontend`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-frontend-feature](frontend/dev-frontend-feature/SKILL.md) | 세션 선택 | 시안이나 기존 화면을 기준으로 화면 기능을 구현하고 필요한 기술·검증 스킬을 선택한다. |
| [dev-frontend-guidelines](frontend/dev-frontend-guidelines/SKILL.md) | 세션 선택 | React 컴포넌트의 상태 관리, Hooks, Effect와 렌더링 성능을 점검한다. |
| [dev-nextjs-feature](frontend/dev-nextjs-feature/SKILL.md) | 세션 선택 | Next.js 버전과 라우터에 맞춰 서버·클라이언트 경계, 탐색, 캐시와 빌드를 다룬다. |
| [dev-typescript-guidelines](frontend/dev-typescript-guidelines/SKILL.md) | 세션 선택 | 프로젝트의 TypeScript 버전과 tsconfig에 맞춰 타입 설계, 모듈 해석과 컴파일 설정을 검토한다. |
| [dev-node-dependencies](frontend/dev-node-dependencies/SKILL.md) | 세션 선택 | 기존 Node 런타임·패키지 관리자·잠금 파일을 기준으로 의존성을 복원하거나 변경한다. |
| [dev-ui-ux](frontend/dev-ui-ux/SKILL.md) | 세션 선택 | 프로젝트 디자인 시스템에 맞춰 화면의 접근성, 반응형 배치, 입력 피드백과 차트 표현을 점검한다. |
| [dev-frontend-test](frontend/dev-frontend-test/SKILL.md) | 세션 선택 | 변경한 화면에 필요한 컴포넌트·E2E·시각 회귀 검증을 기존 테스트 도구로 수행한다. |

## 데이터베이스 · `data`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-data-feature](data/dev-data-feature/SKILL.md) | 세션 선택 | 데이터 요청의 범위를 파악하고 모델링·스키마·SQL·성능 분석 중 필요한 스킬을 조합한다. |
| [dev-data-modeling](data/dev-data-modeling/SKILL.md) | 세션 선택 | 업무 개념 사이의 관계, 소유권과 이력을 논리 모델로 설계하고 DBML로 표현한다. |
| [dev-db-schema](data/dev-db-schema/SKILL.md) | 세션 선택 | 합의된 논리 모델을 테이블·컬럼·타입·키·제약·인덱스로 구체화한다. |
| [dev-db-migration](data/dev-db-migration/SKILL.md) | 세션 선택 | 스키마 변경을 기존 Flyway·Liquibase 관례에 맞는 마이그레이션 파일로 작성하고 검증한다. |
| [dev-db-query](data/dev-db-query/SKILL.md) | 세션 선택 | 결과 한 행의 의미와 중복·NULL·정렬 조건을 정하고 업무에 맞는 SQL을 작성한다. |
| [dev-db-performance](data/dev-db-performance/SKILL.md) | 세션 선택 | 실행계획·실제 처리 행 수·잠금·통계를 분석해 쿼리 병목을 진단한다. |

## 인프라 · `infra`

| 스킬 | 호출 방식 | 용도 |
|---|---|---|
| [dev-infra-topology](infra/dev-infra-topology/SKILL.md) | 세션 선택 | 앱과 DB가 실행되는 위치와 접속 경로를 확인하고 환경·DB 플랫폼 전환을 계획한다. |

## 새 스킬 추가

새 스킬은 해당 주제 폴더에 `dev-구분-스킬명/SKILL.md`로 추가한다. 사용자가 직접 요청할 작업이나 산출물을 제공하면 `metadata.hermes.slash_suggest`를 `true`로, 세션이 필요에 따라 사용하는 지침이나 기본 정책이면 `false`로 지정한다. 예를 들어 `dev-api-spec`은 API 명세 작성 명령으로 표시하고, `dev-api-contract`는 구현 중 계약 검증에 사용한다.

[capability-lifecycle.json](capability-lifecycle.json)은 작업별 시작 스킬과 고위험 변경의 승인 요건을 담는다. 공통 Python 도우미는 `_lib/`, 스킬이 참고하는 공통 자료는 `references/`에 둔다.
