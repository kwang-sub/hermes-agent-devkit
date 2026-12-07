# DevKit 명칭과 기존 설정 전환

DevKit은 `default` 세션에서 직접 개발한다. 업데이트 후 새 대화에서 스킬을 호출할 때는 아래의 현재 이름을 사용한다.

## 변경한 이름

| 이전 | 현재 |
|---|---|
| `dev-session`, `dev-lite-session` | `dev-session-policy` |
| `dev-review`, `dev-lite-review` | `dev-change-review` |
| `git-pr-publish` | `dev-git-publish` |
| `git-workspace-cleanup` | `dev-git-cleanup` |
| `dev-infrastructure` | `dev-infra-topology` |
| `dev-official-docs-context` | `dev-docs-reference` |
| `dev-document-author` | `dev-docs-author` |
| `dev-feature-docs` | `dev-docs-feature` |
| `custom-skills/core/`, `shared/`, `lite/` 스킬 경로 | `custom-skills/<작업 분야>/<스킬명>/` |
| `scripts/init-lite.ps1` | `scripts/init-devkit.ps1` |
| `scripts/lite_default_profile.py` | `scripts/devkit_default_profile.py` |
| `018-devkit-lite-init` | `018-devkit-init` |
| `/run/devkit-lite-ready` | `/run/devkit-ready` |

`custom-skills/` 바로 아래의 폴더 이름이 Hermes에 표시되는 스킬 카테고리다. 예를 들어 세션 정책은 `workflow/dev-session-policy/`, Spring 기능 구현은 `backend/dev-spring-feature/`에 둔다. 새 카테고리를 추가하면 Hermes가 같은 방식으로 찾는다. 기본 자동 로드 스킬은 `dev-session-policy` 하나이며, 나머지는 해당 작업에 필요할 때 읽는다.

이번 정리에서 `dev-favorite-session`, `dev-project-setup`, `dev-analysis-report`, `dev-figma-design`, `dev-design-reference`는 배포 목록에서 제거했다. 프론트엔드 작업에는 사용자가 제공한 화면 캡처나 프레임 자료를 직접 참고할 수 있다.

## 업데이트 동작

기존 `update-devkit.ps1`을 그대로 사용한다. 일상 업데이트에는 별도 전환 명령, 설정 초기화, 새로운 서비스나 마운트가 필요하지 않다. 이전 역할 프로필이나 overlay가 남아 있을 때만 docs/devkit-migration.md의 명시적 이관을 수행한다. 업데이트 전에 진행 중 작업을 마무리한다. 실제 설정 변경은 기존과 같이 컨테이너 서비스가 시작되기 전에만 수행한다.

업데이트는 자동 로드 목록과 전체·플랫폼별 비활성 목록에서 이전 스킬명을 바꾸고 제거된 스킬을 정리한다(`skills.auto_load`, `skills.disabled`, `skills.platform_disabled`). 예전 분야를 붙인 `core/dev-review` 같은 항목도 새 경로인 `workflow/dev-change-review`로 전환한다.

`skills.external_dirs`에는 설정된 스킬 루트 한 곳을 등록한다. 기본 경로는 `/opt/custom-skills`다. 이전 관리 폴더 `core`, `shared`, `lite`가 따로 등록돼 있으면 루트로 모으고 중복을 없앤다. 예전에 배포한 개별 스킬의 경로는 새 카테고리로 옮겨 적는다. `/personal/lite` 같은 개인 경로와 목록의 다른 항목은 보존한다. 이 과정은 프로필에 저장된 스킬 파일을 수정하지 않는다.

새 설정을 다시 읽어 확인하며, 두 번째 업데이트에서는 같은 내용을 반복 기록하지 않는다. 새 이름이 반영된 뒤에는 새 Hermes 세션을 시작한다. 이미 열려 있는 세션이 기억한 스킬 이름과 본문은 자동 갱신된 것으로 간주하지 않는다. 옛 이름의 중복 스킬이나 별도 실행 모드는 등록하지 않는다.

읽기 전용 상태 확인:

```powershell
.\scripts\init-devkit.ps1 -Mode status
```

`plan`과 `status`는 새 상태 폴더나 잠금 파일을 만들지 않는다. 호스트의 `plan`은 명시적 수동 이관에 사용하고 `configure-plan`은 새 이미지에서 평소 설정을 읽기 전용으로 확인한다.

## 기존 기록을 보존하는 방법

새 백업·전환 기록·역할 보관은 `/opt/data/devkit-state/`에 만든다. 기존 `/opt/data/devkit-lite/`의 백업, 완료 기록과 보관된 역할은 원래 위치에 남긴다. 파일 내용이나 기록에 적힌 과거 백업 경로를 새 이름으로 치환하지 않는다.

두 위치의 전환 기록을 모두 확인한다. 어느 쪽이든 `prepared`, 알 수 없는 상태·스키마, 잘못된 파일 구조나 심볼릭 링크가 있으면 쓰기 전에 중단한다. 새 기록이 정상이라는 이유로 과거에 중단된 작업을 무시하지 않는다. 같은 역할의 보관본이 두 위치에 있거나 활성 역할과 보관본이 충돌하면 자동 병합하지 않는다.

옛 overlay 기록(schema 1/2)은 현재 설정이 기록의 관리 항목과 일치할 때만 새 private backup으로 옮긴다. 사용자 설정이 달라졌으면 자동으로 덮어쓰지 않는다. 기존 상태 폴더가 있으면 이전 잠금과 새 잠금을 함께 사용하고, 새 설치에는 옛 폴더를 만들지 않는다. 실패 시 이번 작업의 변경만 원복하고, 중간 종료 기록은 수동 복구를 위해 남긴다.

## 옛 명칭을 남긴 곳

이전 이름은 설정 이관 코드·테스트 자료·전환 안내에 남긴다. Git 작업 공간 정리의 승인 지문에 사용하는 버전 식별자도 기존 값으로 유지한다. 폐기한 `updatekit_lite.ps1`·`updatekit_lite.sh`·루트 `init-lite.ps1`은 다시 제공하지 않는다.

승인 UI의 내부 wire ID `lite_change_approval_v1`은 기존 CLI/Gateway 통신 호환을 위해 유지한다. 사용자에게 표시되는 명칭이나 실행 모드가 아니다. 승인 판단 방식과 프로토콜을 이번 이름 변경에서 바꾸지 않는다. 밝은 화면 테마를 뜻하는 ‘라이트 모드’와 SQLite 등의 다른 용어도 변경하지 않는다.

## 검증 범위

이관·백업 관련 실제 파일시스템 테스트는 수동 이관 도구를 변경할 때 선택적으로 실행한다. 일반 업데이트나 모든 CI에서 과거 전환 검증을 반복하지 않는다.
