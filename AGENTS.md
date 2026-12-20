# DevKit 공통 정책

작업 전에 [공통 개발 정책](shared/AGENTS.common.md)을 읽고 적용한다. 변경 전 승인 기준은 `dev-session-policy`를 따른다.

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
