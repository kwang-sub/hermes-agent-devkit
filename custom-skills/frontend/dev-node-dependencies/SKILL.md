---
name: dev-node-dependencies
description: 기존 Node 프로젝트의 package manager·runtime·lockfile을 존중하고 필요한 경우 Linux 격리 및 의존성 관리를 돕는 capability skill.
version: 0.3.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, node, pnpm, dependency, package-manager, lockfile, runtime, tirith, security, headless]
    related_skills: [dev-frontend-feature, dev-typescript-guidelines, dev-nextjs-feature, dev-frontend-test]
    requires_tools: [terminal]
---


# dev-node-dependencies

기존 프로젝트의 개발 환경을 그대로 사용한다. pnpm은 제공되는 선택지이며 npm, Yarn, Bun을 사용 중인 프로젝트를 pnpm으로 변경하지 않는다. `devEngines`, `packageManager`, lockfile 등의 신규 선언을 DevKit 사용 조건으로 강제하지 않는다.

## 프로젝트 환경 확인

- package.json의 기존 scripts, packageManager/devEngines/engines, lockfile, .nvmrc/.node-version, 기존 CI와 README를 확인한다.
- 명확한 기존 도구가 있으면 그대로 사용한다. 설정이 없으면 기존 관례와 사용 가능한 runtime을 확인한다. 여러 관리자가 실제로 충돌하는 경우에만 확인이 필요하다.
- Node 명령을 실행할 필요가 없는 코드 분석/문서/소스 변경은 package manager나 runtime 설치 여부로 차단하지 않는다.
- 필요한 실제 runtime이 없으면 해당 실행만 NOT_RUN으로 남기거나 승인된 범위 안에서 해당 프로젝트의 기존 설치 절차를 사용한다. 프로젝트 toolchain을 임의로 migration하지 않는다.

선택적 환경 진단:

```bash
python3 /opt/custom-skills/frontend/dev-node-dependencies/scripts/node_environment_gate.py \
  --workspace "<workspace>" --cwd "<package root>"
```

## 의존성과 검증

기존 프로젝트 명령을 우선한다. 예시는 다음과 같으며 실제 script 이름과 버전을 먼저 확인한다.

| 프로젝트 | lockfile 복원 | 검증 예시 |
|---|---|---|
| npm | npm ci | npm run test |
| pnpm | pnpm install --frozen-lockfile | pnpm run typecheck |
| Yarn | yarn install (프로젝트 버전에 맞는 frozen/immutable 옵션) | yarn test |
| Bun | bun install --frozen-lockfile | bun run test |

- lockfile이 없는 프로젝트는 원래 프로젝트의 설치 정책을 따른다. 기존 파일을 삭제하거나 새로운 lockfile을 강제로 커밋하지 않는다.
- 실제 의존성 추가/삭제 및 설치는 승인된 범위의 정확한 native 명령을 Hermes terminal guard로 실행한다. install lifecycle script, 신뢰되지 않은 registry 및 보안 설정은 무조건 허용하지 않는다. Tirith가 없는 새 Hermes에서도 실제 core approval guard를 우회하지 않는다.
- 이미 Linux-native이며 안전한 프로젝트는 기존 명령을 직접 사용할 수 있다. Windows bind-mounted 프로젝트에서는 host node_modules와 생성물에 영향이 없도록 Linux 격리 경로를 우선한다.
- 단순한 변경을 검증하기 위해 full build, 의존성 변경, 새 framework 또는 test tool 도입을 강제하지 않는다.

## 선택적 Linux 격리 도구

```bash
python3 /opt/custom-skills/frontend/dev-node-dependencies/scripts/node_workspace.py \
  --workspace "<workspace>" --cwd "<package root>"
```

출력된 NODE_ISOLATED_PACKAGE_ROOT에서 프로젝트의 정확한 restore/test 명령을 실제 terminal guard로 실행한다. Linux source를 동기화하고 Windows node_modules와 생성물을 복사하지 않는다. 단일 package 이외의 workspace/monorepo는 공통 root의 기존 install/run 방법을 따르고 필요한 전체 소스를 안전한 Linux 경로로 준비한다. 원본 manifest나 lockfile을 자동 수정하지 않는다.

반복 검증을 위한 격리 실행 helper는 restore가 필요한 프로젝트에서 성공한 복원 후 `node_workspace.py --mark-restored`로 기존 fingerprint를 기록하여 사용할 수 있다.

```bash
python3 /opt/custom-skills/frontend/dev-node-dependencies/scripts/node_runtime.py \
  --workspace "<workspace>" --cwd "<package root>" -- npm run test
```

캐시가 실제로 유용하고 scope가 명확하면 `node_verification_cached.py`를 선택한다. 설치하지 않은 상태나 실패를 PASS로 보고하지 않는다. 빌드 산출물이 필요한 경우 fresh build를 사용한다.

## 기존 managed pnpm 프로젝트

기존 프로젝트가 이미 pnpm의 devEngines.runtime / devEngines.packageManager onFail=download와 pnpm-lock.yaml을 사용한다면 기존 관리형 runtime, store 및 build policy 기능을 그대로 쓸 수 있다. 다른 프로젝트에 이를 강제하지 않는다.

- `node_dependency_preflight.py`는 관리형 pnpm 프로젝트의 의존성 변경/복원 계획에만 사용하는 선택적 helper다.
- `pnpm_build_policy.py`는 해당 버전이 지원하는 pnpm 표준 allowBuilds 정책을 사용하는 기존 프로젝트에서만 적용한다. 새로운 lifecycle script 승인 필요 시 미승인 항목을 한 번에 검토한다. 모든 script 허용이나 보안 검사 우회를 자동 설정하지 않는다.
- 관리형 pnpm 계약이 없는 일반 프로젝트는 기존 package-manager policy를 사용한다.
- 정확한 의존성 변경 명령에 대한 보안 검토가 필요하면 `tirith_package_preflight.py`를 참고하되 실제 Hermes terminal guard가 최종 실행을 통제한다.

검증 결과는 실제 명령, 성공/실패/미실행과 필요한 후속 조치만 간결하게 기록한다.
