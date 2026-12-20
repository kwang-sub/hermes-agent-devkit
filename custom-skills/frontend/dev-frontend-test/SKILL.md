---
name: dev-frontend-test
description: 변경한 화면에 필요한 컴포넌트·E2E·시각 회귀 검증을 기존 테스트 도구로 수행한다.
version: 0.5.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, frontend, test, storybook, visual, playwright, vitest, jest, cypress, testing-library]
    related_skills: [dev-frontend-feature, dev-typescript-guidelines, dev-nextjs-feature, dev-ui-ux, dev-node-dependencies]
    requires_tools: [terminal]
---

# dev-frontend-test

프론트엔드 test/verification 전용 기능이다. 기존 프로젝트 stack을 우선하며 test/catalog 도구를 검증 편의로 자동 도입하지 않는다.

## 탐지 우선순위

`package.json` scripts/dependencies와 기존 test/story 파일을 확인한다.

```text
Vitest / Jest
Testing Library
Storybook
Playwright
Cypress
기타 프로젝트 고유 runner
```

## 검증 방식

```text
FUNCTIONAL
COMPONENT
E2E
VISUAL_CONFORMANCE
VISUAL_REGRESSION
```

한 작업에서 필요한 mode만 사용한다.

## 변경별 기본 선택

```text
순수 함수/hook/state logic
→ FUNCTIONAL

컴포넌트 interaction/rendering
→ COMPONENT

form/validation/accessibility 동작
→ COMPONENT + accessible query 중심

routing/server-client 연동
→ 기존 integration/page test

critical user journey
→ 기존 e2e가 있을 때 E2E

Approved IMAGE/Figma 참조 기반 첫 구현
→ VISUAL_CONFORMANCE 후보

승인된 구현의 시각 회귀 보호
→ VISUAL_REGRESSION 후보
```

스냅샷만으로 동작 정확성을 대체하지 않는다.

## 화면 동작별 검증

변경한 기능의 노출·활성화 조건, 트리거, 정상 결과와 관련 예외 상태를 기존 테스트 도구로 확인한다. 웹과 모바일의 조작 방식이 다르면 각각 검증한다. 프로젝트 명세에 기능·UI·검수 조건 ID가 있으면 결과와 연결하고, 없으면 사용자가 수행할 동작과 기대 결과로 검증한다. 실제 확인한 결과와 실행하지 못한 항목을 구분한다.

## 화면 구성과 플랫폼 검증

`dev-frontend-feature`의 View Strategy가 `BOTH` platform 범위를 가지면 Desktop/Mobile 검증 범위를 명시한다.

```text
SHARED
→ 대표 viewport + 경계 viewport
→ 동일 behavior/state가 유지되는지 확인

RESPONSIVE
→ Desktop + Mobile viewport 최소 확인
→ layout/order/visibility 변화와 동일 interaction/state 확인

HYBRID
→ common 영역 + desktop 전용 section + mobile 전용 section 각각 확인
→ shared state/API owner가 variant마다 중복 실행되지 않는지 확인

SPLIT_VIEW
→ DesktopView / MobileView를 각각 독립 화면처럼 검증
→ 같은 사용 사례면 동일 business/API 계약을 만족하는지 확인
→ navigation/interaction/accessibility가 각 View에서 완결되는지 확인
```

Project에 기존 viewport matrix가 있으면 그대로 사용한다. 없으면 Design Reference/Screen 명세의 승인 viewport를 우선하고, 임의의 device catalog 전체를 테스트하지 않는다.

검증 계획은 다음 형태로 남긴다.

```text
Desktop/Mobile Verification Matrix:
- Desktop <viewport>: <states / interaction / visual mode>
- Mobile <viewport>: <states / interaction / visual mode>
- Shared owner check: <fetch/cache/effect/subscription>
```

## Storybook 목록

Storybook이 이미 설치돼 있고 프로젝트가 story를 사용하는 경우 다음을 우선 catalog한다.

```text
재사용 가능한 공용 컴포넌트
독립적으로 이해 가능한 화면 컴포넌트
여러 상태를 가진 컴포넌트
chart/form 등 시각·상태 검증 가치가 큰 컴포넌트
```

모든 작은 래퍼에 story를 만들지 않는다.

Design/Screen 명세에 실제로 필요한 상태가 있으면 프로젝트 관례에 맞춰 예를 들어:

```text
Default
Loading
Empty
Error
Selected
Disabled
Positive / Negative
```

등을 표현한다.

Storybook이 없으면 `NOT_AVAILABLE`로 남기고 자동 설치하지 않는다.

## VISUAL_CONFORMANCE

목적은 **Approved 디자인 참조 자료와 최초 구현의 의도 일치 확인**이다.

```text
디자인 참조 자료
- ChatGPT/디자이너 PNG
- Screenshot
- Figma approved frame/preview

렌더링 대상
- Storybook story
- 실제 page/component
```

확인 대상:

```text
정보 구조
영역/요소 배치
상대적 크기/spacing
주요 typography/color
시각적 위계
viewport별 승인된 responsive 구조
```

Reference가 이미지면 font rasterization, antialiasing, browser/OS 차이로 완전 pixel equality를 기본 요구하지 않는다.

기존 Playwright/visual matcher가 있으면 프로젝트 threshold/mask/stable fixture를 사용한다. 최초 conformance 결과가 애매하면 자동 PASS로 확정하지 않고 Human Visual Review 근거를 요구한다.

```text
Design Conformance: PASS | MANUAL_PASS | FAIL | NOT_RUN | NOT_REQUIRED
```

## VISUAL_REGRESSION

장기 회귀 기준은 **승인된 실제 browser 렌더링 screenshot**이다.

```text
승인한 구현 방식
→ Browser Screenshot Golden
→ 이후 Current Rendering과 비교
```

디자인 참조 자료 PNG를 회귀 golden과 동일시하지 않는다.

Playwright `toHaveScreenshot` 등 기존 visual mechanism이 있으면 다음을 안정화한다.

```text
고정 viewport
결정적인 test 데이터
글꼴 로딩
animation/transition 비활성 또는 안정화
시간/랜덤/네트워크 변동 통제
필요한 dynamic region mask
```

기준 update는 의도된 visual change 근거가 있을 때만 한다. 실패를 없애기 위해 스냅샷을 무조건 갱신하지 않는다.

```text
Visual Regression: PASS | FAIL | NOT_RUN | NOT_REQUIRED
```

## Playwright / Storybook 의존성 정책

```text
이미 존재
→ 기존 config/script/convention 재사용

없음
→ 이번 작업 검증 편의만으로 자동 설치하지 않음
→ manual rendered review 또는 기존 test stack 사용
→ 도입 필요 시 별도 의존성 결정
```

## 검증 수준과 자원 한도

`/opt/data/shared/references/verification-level-policy.md`의 `VERIFICATION_LEVEL_POLICY_V1`을 적용한다.

```text
STATIC_COMPILE
→ 프로젝트 표준 typecheck/check
→ 프로젝트가 표준 check에 포함한 lint/static analysis 보존

TARGETED_TEST
→ behavior/bug/AC와 직접 연결된 영향받는 테스트만 추가

PACKAGE_BUILD
→ dependency/build config/lockfile/bundler/framework build-time behavior/deploy 산출물 또는 명시적 AC가 있을 때만 빌드
```

일반 `.ts/.tsx` 소스 수정에서 프로젝트의 빌드 스크립트를 기본 final gate로 실행하지 않는다.

- affected spec/story/page부터 확인한다.
- 여러 test를 runner가 지원하면 한 invocation으로 묶는다.
- 동일 범위 PASS를 단순 확신 확보용으로 반복하지 않는다.
- 전체 suite/build/e2e는 Task/risk/AC에서 필요할 때 구현 stable 이후 실행한다.
- visual conformance와 visual 회귀가 목적이 다르다면 결과도 별도로 기록한다.

## 프론트엔드 실행 환경

실제 test/lint/typecheck/build를 수행할 때 기존 package.json scripts, 패키지 관리자 및 Node 실행 환경을 확인한다. npm, pnpm, Yarn, Bun을 프로젝트의 기존 기준에 따라 사용한다. DevKit 전용 devEngines/lockfile 선언이 없어도 실행 가능한 검증을 수행한다.

Windows bind 마운트의 node_modules와 생성물을 보호하기 위해 Linux 격리 경로를 권장한다. 이미 안전한 Linux-native 작업 공간에서는 기존 명령을 직접 실행할 수 있다. 필요한 경우 dev-node-dependencies의 환경 진단, node_workspace.py 및 node_runtime.py를 선택한다. 의존성 복원은 프로젝트의 원래 명령과 보안 정책을 유지한다.

기존 스크립트 중 변경에 필요한 최소 검증을 선택한다. 예: npm run typecheck, pnpm run test, yarn test, bun run test. 사용할 수 없는 도구 때문에 수행하지 못한 검증은 NOT_RUN과 원인을 보고한다. 실제 실패를 PASS로 처리하지 않는다.

## 브라우저 검증

화면 동작과 시각 검증이 요청 범위에 포함될 때만 수행한다.

- 정해진 시나리오의 회귀 검증에는 기존 Playwright·Cypress·Storybook 테스트를 우선한다.
- 사용자가 화면을 직접 탐색해 결함을 찾아 달라고 요청하면 `dogfood`의 탐색 절차를 사용한다. 허용된 화면에서 재현 순서·기대 동작·실제 결과를 기록하고 캡처에서 민감한 정보를 가린다. 탐색 결과를 자동 회귀 테스트 통과로 보고하지 않는다.
- 필요하면 Hermes 기본 브라우저와 `references/browser-verification.md`를 활용한다. 별도 브라우저 설치나 전체 대화상자 검사를 일괄 요구하지 않는다.

브라우저 환경 실패는 해당 검증의 NOT_RUN/실패로 보고하며 다른 가능한 작업을 차단하지 않는다. 기존 사용자 탭이나 입력 데이터를 무단 변경하지 않고 실제 승인/거절과 결과를 확인한다.

## 결과 보고

실제 검증한 동작/화면, 명령과 결과, 필요하면 캡처, 미실행 사유를 간단히 남긴다. 결과 확인에 필요하지 않은 별도 handoff 형식이나 반복 검사를 강제하지 않는다.
