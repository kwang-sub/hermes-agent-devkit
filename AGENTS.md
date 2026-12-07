<!-- HERMES-COMMON:START -->

# Hermes DevKit — 공통 개발 정책

이 DevKit의 신규 개발 실행 경로는 `default` 프로필의 **직접 개발**이다. 기존 Orchestrator/Coder/Reviewer 역할, Direct/Standard 승인, 필수 Kanban Dispatch/Review는 사용하지 않는다.

## 요청 처리
- 변경 직전 승인의 단일 기준은 `dev-session-policy`다. 논의·읽기 전용 조사에서는 승인 포맷을 생략하고, 실제 변경 직전에만 `# 구현 계획`과 `# 사용 스킬`을 제시해 명시적 승인을 기다린다. 이미 승인된 동일 범위에서는 반복하지 않으며 범위·위험 확대에만 재승인한다.
- 현재 세션에서 요구사항 분석 → 기존 프로젝트 패턴 확인 → 최소 수정 → 위험별 테스트 → 검토·재수정을 직접 수행한다.
- 읽기·분석·계획만 요청하면 소스·설정·브랜치를 수정하지 않는다. 큰 DB migration·인증/인가·대량 삭제·아키텍처 변경은 영향/복구 방법을 설명하고 명시적 사용자 승인을 받는다.
- 대상 프로젝트의 `AGENTS.md`, JDK/라이브러리/Node 버전과 기존 코드·테스트·API·DB 계약을 우선한다. 불필요한 dependency upgrade/refactor를 하지 않는다.

## 스킬 및 검증
- DevKit은 기존 프로젝트를 지원한다. 사용자 명시 요구와 기존 프로젝트의 도구·버전·설정이 우선이다. DevKit의 편의 스킬·캐시·도구·보고 양식은 필요한 경우에만 선택하며 프로젝트 설정 추가나 migration을 전제하지 않는다.
- 데이터 보존, 사용자 승인, 기존 보안·권한, 위험 작업, 실제 실행에 필수인 조건은 유지한다. 선택 기능 또는 도구의 부재는 그 기능만 제한하며 관련 없는 작업을 차단하지 않는다. 검증 미실행과 실패는 사실대로 보고한다.
- `dev-session-policy`를 자동 로드하고 `/opt/custom-skills` 아래 작업 분야별 카테고리에서 필요한 스킬을 선택한다.
- 프로젝트 분석 `dev-project-pattern`, 기능 문서 `dev-docs-feature`, 자체 리뷰 `dev-change-review`, Worktree 생성/제거 `dev-worktree-create`/`dev-worktree-remove`, Git 게시 `dev-git-publish`, 병합 후 정리 `dev-git-cleanup`은 해당 요청이 있을 때만 사용한다.
- Java/Kotlin/Spring/JPA, DB, API, TypeScript/Frontend, Infrastructure 공통 capability 및 실제 프로젝트 코드 관례를 적용한다.
- Windows bind mount에서 Maven/Gradle/Node 빌드·캐시의 원본 보호를 위해 기존 `/opt/data` Linux 격리를 우선한다. 안전한 Linux-native workspace에서는 프로젝트의 기존 명령을 사용할 수 있다. 타당한 위험·변경 범위에 따라 compile/targeted test/package를 선택하며 실패를 PASS로 보고하지 않는다. 자체 검토를 독립 Reviewer 승인이라고 표현하지 않는다.

## 데이터 / Git / Kanban
- `/opt/data`·OAuth·메모리·세션·기존 Kanban 기록·Docker named volume 및 mount는 보존한다. Standard 역할 프로필 데이터는 삭제하지 않고 보존한다.
- Kanban은 사용자가 요청한 경우에만 진행상황/결정/검증을 기록하는 선택적 수단이며 개발 Gate가 아니다.
- Git commit/push/PR/merge, Worktree 또는 branch 삭제는 사용자 명시 요청과 대상·범위 확인 후 수행한다. 기존 사용자 파일을 reset/restore/clean/stash/강제 덮어쓰기로 없애지 않는다.
- Windows 호스트 Workspace와 Linux 컨테이너의 유효 경로는 Docker bind mapping을 따른다. Windows Temp는 별도 read-only bind다.
- 사용자 가시 계획·결과는 한국어, 실제 코드의 운영 로그는 영어로 작성한다. Secrets/비밀번호/token/PII를 소스·로그·문서·Kanban에 기록하지 않는다.

## 공통 코드 품질과 실행 기준
- 기존 Utility/Service/Policy/Validator/Mapper와 가까운 구현 패턴을 먼저 찾아 재사용한다. 함수 흐름은 기본 2-depth를 지향하되 기존 프로젝트 관례와 명확성을 우선한다.
- target Java 및 Kotlin 버전을 따른다. Preview/Incubator, Entity record/data class, Optional, mutable collection, N+1, parallelStream, virtual thread, coroutine/GlobalScope는 해당 언어 지침으로 확인한다.
- `shared/references/coding-rules.md`, `implementation-decision-rules.md`가 Stack/Capability Skill의 공통 기준이다. 기존 변경을 덮어쓰거나 무관한 style 정리로 범위를 넓히지 않는다.
- 코드 로그 메시지는 영어로 작성한다. secret/token/password는 logging call과 검증 결과에도 노출하지 않는다.
- Maven은 `shared/references/maven-runtime.md`, Gradle/Node는 `shared/references/verification-level-policy.md`를 참고한다. `hermes-java`/`hermes-maven` 및 검증 helper는 안전한 격리·캐시가 필요할 때 사용한다. 실제 안전·권한 검사를 우회하지 않는다.

<!-- HERMES-COMMON:END -->

<!-- HERMES-PROJECT:START -->

## Hermes DevKit 프로젝트
- Repository: `/workspace/hermes-agent-devkit`
- Default base branch: `dev`
- Worktree root: `/workspace/.worktrees/hermes-agent-devkit`
- Active Hermes profile: `default`
- Kanban: 선택적 기록

DevKit 설치·업데이트·승인 UI를 변경할 때 관련 최소 검증만 수행한다. 스킬 문서의 단순 변경은 전체 CI나 컨테이너 재생성을 강제하지 않는다.

### 새 DevKit 스킬 추가

스킬은 용도에 맞는 `custom-skills/<카테고리>/<스킬명>/SKILL.md`에 추가한다. 기존 분야는 [스킬 목록](custom-skills/README.md)에서 확인한다. 새 스킬을 사용자가 직접 호출할지 결정하고 `SKILL.md`의 `metadata.hermes.slash_suggest`에 YAML 불리언을 지정한다.

- `true`는 사용자가 직접 요청할 작업이나 산출물이 뚜렷할 때 쓴다. PR 게시(`dev-git-publish`)와 API 명세 작성(`dev-api-spec`)이 해당한다.
- `false`는 세션이 기술 스택이나 변경 내용에 맞춰 참고하는 스킬에 쓴다. Spring 테스트 지침(`dev-spring-test`)과 기본 세션 정책(`dev-session-policy`)이 해당한다.

이 값은 슬래시 자동완성에 적용된다. 새 세션의 기본 로딩은 `skills.auto_load`에서 별도로 관리한다. 추가 후 저장소 루트에서 `python3 scripts/test_devkit_naming_migration.py NamingMigrationTests.test_migrated_names_resolve_to_packaged_skills`를 실행한다.

<!-- HERMES-PROJECT:END -->
