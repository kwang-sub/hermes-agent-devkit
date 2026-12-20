---
name: dev-frontend-feature
description: 시안이나 기존 화면을 기준으로 화면 기능을 구현하고 필요한 기술·검증 스킬을 선택한다. React 컴포넌트와 렌더링 규칙을 확인한다.
version: 0.5.2
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, frontend, feature, design-reference, image, figma, ui, ux, typescript, react, nextjs]
    related_skills: [dev-docs-reference, dev-typescript-guidelines, dev-nextjs-feature, dev-frontend-test, dev-node-dependencies, dev-api-spec, dev-ui-ux]
    requires_tools: [terminal, skill_view]
---

# dev-frontend-feature

React 구현과 렌더링을 검토할 때 [해당 지침](references/frontend-guidelines.md)을 먼저 확인한다.

프론트엔드 구현/검토의 기본 진입점이다. 실제 작업에 필요한 하위 기능만 불러오며 디자인 원본 자체와 구현 기술을 분리한다.

## 프론트엔드 작업 방식

```text
REFERENCE_DRIVEN
- IMAGE 또는 FIGMA Reference가 있음
- 제공된 이미지나 접근 가능한 Figma 프레임에서 이 화면에 필요한 정보를 직접 확인
- APPROVED는 구현 기준, REFERENCE는 방향 참고, DRAFT는 planning only

CODE_DRIVEN
- authoritative external 디자인 참조 자료가 없음
- 현재 프로젝트 component/token/style/화면이 판단 기준
```

기존 `FIGMA_DRIVEN`은 호환 개념상 `REFERENCE_DRIVEN + Design Source=FIGMA`로 해석한다. 신규 작업에서는 `REFERENCE_DRIVEN`을 표준 표현으로 사용한다.

## 디자인 원본

```text
IMAGE
FIGMA
EXISTING_CODE
```

첨부 이미지나 스크린샷은 그대로 읽고, Figma 링크는 프로젝트에서 사용할 수 있는 도구로 지정된 프레임이나 컴포넌트만 읽는다. 원본을 열 수 없으면 제공된 캡처나 기존 화면으로 확인한 범위를 명시한다. 정확한 시안 대조가 필요한 부분만 접근 가능한 원본이나 캡처를 요청한다.

## 화면 구성과 구현 구조

Desktop/Web과 Mobile이 함께 범위에 들어오면 구현 전에 화면 단위 `View Strategy`를 확정한다.

```text
SHARED
- 동일한 정보 구조와 interaction
- viewport 차이가 작고 공통 컴포넌트 tree를 그대로 사용

RESPONSIVE
- 동일한 사용 사례 / 정보 구조 / 상태 흐름
- layout, order, visibility, size가 breakpoint에 따라 달라짐
- CSS media/container query와 기존 responsive utility를 우선

HYBRID
- 화면 shell/data/state는 공유
- 일부 section만 desktop/mobile 전용 presentation 필요

SPLIT_VIEW
- 정보 우선순위, 화면 전환, interaction, content density 또는 user journey가 의미 있게 다름
- desktop/mobile presentation tree를 분리하되 data/business 계층은 기본적으로 공유
```

화면 전체 전략을 기본값으로 하고 특정 section만 다른 전략이 필요하면 `Section Override`와 이유를 남긴다. 단순히 참조 이미지가 다르다는 이유만으로 `SPLIT_VIEW`를 선택하지 않고 정보 구조, interaction, 상태 생명주기, accessibility, 데이터 요구사항 차이를 근거로 판단한다.

### 기본 Package / Folder 구조

프로젝트에 기존 feature/package 관례가 있으면 그것을 우선한다. 기존 관례가 없을 때만 다음을 기본 구현 구조로 사용한다.

```text
src/features/<feature>/
├─ api/          # API client/query definition
├─ model/        # domain-facing 프론트엔드 types / view 모델
├─ state/        # 클라이언트 공유 상태 (필요한 경우만)
├─ hooks/        # shared orchestration/data hooks
└─ ui/
   ├─ common/    # desktop/mobile 공통 presentation
   ├─ desktop/   # desktop 전용 presentation
   └─ mobile/    # mobile 전용 presentation
```

빈 directory를 기계적으로 만들지 않는다. 프로젝트가 `components/`, `modules/`, `app/`, `pages/` 등 다른 관례를 사용하면 위 책임을 해당 구조에 매핑하고 관련 없는 package 마이그레이션을 하지 않는다.

Next.js route/page 컴포넌트는 가능한 한 route binding과 화면 composition에 집중하고, feature-specific state/data/presentation 책임을 route 파일에 누적하지 않는다.

### Shared / Split 책임

기본 공유 대상:

```text
API 클라이언트 / query key / 캐시 계약
요청 / 응답 타입
도메인 모델
업무 규칙 / formatter / selector
data-fetching hook
클라이언트 공유 상태
검증 rule
분석 이벤트의 의미
```

기본 분리 후보:

```text
화면 배치 구성
desktop/mobile 화면 전환
조작 가능성을 알려 주는 단서
content density
platform-specific gesture / control
viewport별 presentation-only 컴포넌트
```

규칙:

- layout 차이만으로 API/hook/state를 복제하지 않는다.
- `desktopApi`, `mobileApi`, `desktopStore`, `mobileStore`를 UI 차이만으로 만들지 않는다.
- shared 데이터 hook 안에 presentation breakpoint 분기를 넣지 않는다.
- platform-specific hook은 gesture, keyboard, pointer/touch 등 실제 interaction 차이가 있을 때만 둔다.
- Desktop/Mobile variant가 같은 서버 상태를 사용하면 fetch/query/cache owner를 공유하고 각 View에서 다시 요청하지 않는다.
- 두 View가 동시에 마운트될 수 있는 구조에서 effect/subscription/analytics가 중복 실행되지 않도록 owner를 한 곳에 둔다.

### Strategy별 구현 규칙

```text
SHARED
→ 하나의 컴포넌트 tree
→ 공통 style/token 사용

RESPONSIVE
→ 하나의 semantic/component tree 우선
→ CSS media/container query 또는 프로젝트 responsive utility로 layout 조정
→ 전체 화면을 JS viewport 분기로 교체하지 않음

HYBRID
→ shared screen/container + common UI
→ 필요한 section만 ui/desktop | ui/mobile로 분리
→ data/state owner는 shared 계층 유지

SPLIT_VIEW
→ thin screen coordinator
→ DesktopView / MobileView를 명시적으로 분리
→ API/model/state/business logic은 기본 공유
→ 각 View 내부에서 동일 fetch/effect를 독립 소유하지 않음
```

SSR/SSG 프레임워크에서는 클라이언트 viewport 값 때문에 서버 initial markup과 hydration 결과가 달라지는 구조를 만들지 않는다. viewport 기반 실행 환경 분기가 필요한 경우 기존 framework/project 패턴을 확인하고 클라이언트 경계 또는 CSS 기반 전략을 선택한 근거를 남긴다.

### API 경계

Desktop과 Mobile 화면 구성이 다르다는 사실만으로 백엔드 Response를 두 화면의 모든 필드를 합친 DTO로 만들지 않는다.

```text
동일 사용 사례 / 동일 resource
→ 기존 또는 하나의 shared API 계약 우선
→ 프론트엔드 selector / view 모델로 화면별 shape 생성

다른 사용 사례 / 다른 authorization / 큰 data-volume 또는 latency 차이
→ 별도 API 계약 후보
→ dev-api-spec로 독립 판단
```

UI 구성 차이를 API 엔드포인트 분리 근거로 사용하지 않는다. 반대로 실제 사용 사례나 성능 요구가 다른데 하나의 비대한 응답으로 억지 통합하지 않는다.

### Planning / Handoff 필수 필드

Desktop/Mobile이 범위에 포함된 프론트엔드 작업은 다음을 Plan과 구현 단계 handoff에 남긴다.

```text
View Strategy: SHARED | RESPONSIVE | HYBRID | SPLIT_VIEW
View Strategy Rationale:
Platform 범위: DESKTOP | MOBILE | BOTH
Section Overrides: <section=strategy | NONE>
Package / View Plan:
Shared Implementation:
Split Implementation:
API Impact: NONE | SHARED_CONTRACT | CONTRACT_CHANGE
Responsive / Breakpoint 소스:
Desktop/Mobile Verification Matrix:
```

## 화면 동작 확인

사용자 요구사항과 기존 프로젝트 명세를 기준으로 어떤 요소가 언제 보이고 활성화되는지, 조작 시 정상·오류 결과가 무엇인지 확인한다. 기존 명세에 기능·UI·검수 조건 ID가 있으면 사용하고 동작 변경에 맞춰 관련 항목을 갱신한다. 별도 명세가 없으면 요청과 기존 화면에서 확인한 내용으로 구현한다. 시안에 보이지 않는 동작은 프로젝트의 기존 규칙을 확인하고 결정이 필요한 부분만 사용자와 정한다.

## 구현 단계 실행 순서

```text
1. 프론트엔드 package root와 기존 stack/package manager/version 확인
2. 필요한 실제 실행 환경이 있는지 확인 (코드 분석/수정에는 설치 Gate 없음)
3. 외부 SDK/API·version-sensitive config/type 오류가 범위면 dev-docs-reference Gate
4. 의존성 변경이 실제 범위면 dev-node-dependencies 변경 preflight
5. REFERENCE_DRIVEN | CODE_DRIVEN 결정
6. 시안이 있으면 범위와 승인 상태를 확인하고 필요한 배치·상태·동작을 읽음
7. 확인한 요구사항을 기존 component/token/style/API/test/package 패턴과 대조
8. Desktop/Mobile 범위면 View Strategy와 Package / View Plan 확정
9. Shared / Split 책임과 API Impact 확정
10. 필요한 하위 기능만 필요할 때 불러오기
11. IMPLEMENTATION_SCOPE_READY 확정
12. 최소 변경 구현
13. 의미 있는 stateful/shared UI면 기존 Storybook catalog 갱신 검토
14. UI 변경이면 dev-ui-ux의 관련 품질 지침 참고
15. `VERIFICATION_LEVEL_POLICY_V1`로 `STATIC_COMPILE → TARGETED_TEST → PACKAGE_BUILD` 중 필요한 최소 수준을 선택하고 Desktop/Mobile 검증 matrix 수행. 일반 소스 변경에서 빌드를 기본 final gate로 사용하지 않음
16. 실제 결과와 미검증 사항 간단히 기록
```

## 프론트엔드 실행 환경

대상 프로젝트가 사용하는 패키지 관리자와 실행 환경을 우선한다. npm, pnpm, Yarn, Bun을 기존 프로젝트 설정에 맞게 사용하며 DevKit을 위해 devEngines 또는 pnpm-lock.yaml을 추가하지 않는다. Node 실행이 필요할 때만 도구 가용성과 설정 충돌을 확인한다.

필요한 경우 dev-node-dependencies의 진단/격리 도구를 사용한다. Windows bind 마운트의 host 생성물·node_modules를 변경하지 않도록 Linux 격리를 기본으로 권장한다. 이미 안전한 Linux 작업 공간에서는 프로젝트의 기존 스크립트를 직접 실행할 수 있다. 실제 의존성 변경은 승인된 범위에서 terminal guard를 통과하도록 한다.

검증 수준은 /opt/data/shared/references/verification-level-policy.md를 따라 변경 영향에 맞추고 기존 test/lint/typecheck/build 스크립트를 사용한다. 사용 불가능한 실행은 NOT_RUN으로 보고하되 관련 없는 작업을 막지 않는다.

## 스킬 선택

- TypeScript / React / Next.js → 실제 대상 stack에 해당하는 guideline
- API 연동 → dev-api-spec
- 프론트엔드 테스트 → dev-frontend-test
- 의존성/환경 진단이 실제 필요할 때 → dev-node-dependencies
- UI 설계/사용성 변경 → dev-ui-ux

React/Next.js가 존재한다는 이유로 모든 스킬을 로드하지 않는다.

## 외부 기술 문서 확인

다음 중 하나면 운영 환경 소스 수정 전에 `skill_view("dev-docs-reference")`를 적용한다.

```text
외부 SDK/library/API 신규 사용
인증/OAuth/Supabase/Firebase 등 외부 연동
Next.js/React/TypeScript 등 version-sensitive API 또는 config 변경
외부 dependency의 .d.ts / compiler compatibility 오류
현재 설치 버전의 API signature에 불확실성이 있음
```

순서는 고정한다.

```text
actual resolved 버전
→ Context7 version-matched official docs
→ official upstream/local package type-source 근거
→ 구현
→ typecheck/test/build
```

Context7 provider 장애만으로 구현을 중단하지 않는다. 공식 upstream 또는 설치된 로컬 type/source로 충분한 근거가 있으면 대체 처리한다. 반대로 최신 docs만 보고 현재 프로젝트에 없는 API를 도입하지 않는다.

외부 declaration 충돌은 앱 소스 오류와 분리해 `DEPENDENCY_DECLARATION_COMPATIBILITY` 여부를 판단한다. 오류 origin이 `node_modules/**/*.d.ts` 또는 외부/generated declaration이고 애플리케이션 소스 오류가 아니라면 해당 분류 근거를 먼저 남긴다. 이를 숨기기 위해 `skipLibCheck=true`, `strict=false`, `patch-package`, node_modules patch, 임의 dependency/compiler downgrade·업그레이드를 자동 적용하지 않는다. 호환성 변경이 필요하면 별도 승인된 해결 범위로 분리한다.

## 의존성 변경

새 package 추가·삭제·버전 변경 또는 잠금 파일 갱신이 필요하면 운영 환경 소스 수정 전에 `skill_view("dev-node-dependencies")`를 적용한다.

```text
정확한 패키지 루트
→ packageManager/lockfile 근거
→ Node/package-manager 버전
→ manifest/node_modules 상태
→ Tirith package security preflight
→ 의존성 변경 1회
→ manifest + 표준 잠금 파일 검증
```

`node_modules`에만 존재하는 package는 정상 의존성 근거가 아니다. `package.json`/canonical 잠금 파일에 없으면 `EXTRANEOUS_PRESENT`로 취급하고 정상 manifest 변경이 필요하다.

Tirith가 `analysis_incomplete`를 반환하면 security finding으로 오인해 패키지 관리자를 바꾸거나 install flag를 추가하지 않는다. `dev-node-dependencies`의 daemon 재검사 1회 경로만 사용하고, 이후에도 verdict가 불완전하면 현재 세션에서 반복하지 않고 BLOCK한다.

## REFERENCE_DRIVEN 우선순위

`Design Status=APPROVED`일 때:

```text
사용자/Task 명시 요구
→ Approved Reference의 OBSERVED 근거
→ 프로젝트 Design System/component/token/convention
→ INFERRED 근거
→ dev-ui-ux quality guardrail
→ 일반 best practice
```

`REFERENCE` 상태는 판단 기준이 아니므로 프로젝트 패턴보다 위에 놓지 않는다.

Reference와 전역 token/component가 충돌하면 현재 작업 범위를 넘어 전역 마이그레이션하지 않는다. `Design Conflict`와 `Improvement Deferred`로 남긴다.

시안에서 확인 가능한 배치·문구·요소를 우선한다. 정확한 CSS 값이나 보이지 않는 상호작용은 기존 컴포넌트와 프로젝트 명세를 확인한다. 문서 위치와 형식은 프로젝트 관례를 따른다.

## Storybook 목록

Storybook이 이미 프로젝트에 있거나 프로젝트 관례가 Storybook을 사용하면 다음 UI를 catalog 후보로 본다.

```text
공용 UI Component
독립적으로 의미 있는 화면 Component
여러 상태를 가진 Component
복잡한 Chart / Form
```

작은 내부 wrapper/layout 보조 도구까지 story를 강제하지 않는다.

상태가 의미 있으면 가능한 범위에서 다음을 story로 분리한다.

```text
Default
Loading
Empty
Error
Selected / Disabled / Positive / Negative 등 실제 도메인 상태
```

Storybook이 없는 프로젝트에 이번 화면 구현만을 이유로 의존성을 자동 추가하지 않는다. 도입이 필요하면 dependency/architecture 결정으로 합의된 직접 개발에서 별도 승인한다.

## 화면 검증

시각 검증은 두 목적을 구분한다.

```text
DESIGN_CONFORMANCE
Approved 디자인 참조 자료 ↔ 최초 구현 결과
목표: 구조/배치/시각 hierarchy/주요 visual intent 일치

VISUAL_REGRESSION
승인된 실제 browser screenshot ↔ 이후 구현 결과
목표: 이미 승인된 구현의 의도치 않은 visual 변경 탐지
```

ChatGPT/디자인 PNG를 곧바로 장기 회귀 golden으로 사용하지 않는다. 최초 구현 승인 후 실제 browser screenshot을 회귀 기준으로 사용한다.

실제 실행 규칙은 `dev-frontend-test`를 따른다.

## CODE_DRIVEN

```text
사용자/Task 명시 요구
→ 프로젝트 Design System/component/token/convention
→ current screen 패턴
→ dev-ui-ux quality guardrail
→ 일반 best practice
```

## 자체 검토 단계 적용

자체 검토 단계는 기존 `dev-change-review`의 diff-first/verification reuse 계약을 유지하면서 다음을 추가한다.

- 프론트엔드 방식 / 디자인 원본 / Status / Fidelity를 확인한다.
- Desktop/Mobile 범위면 View Strategy와 실제 package/component 분리가 Plan과 일치하는지 확인한다.
- `SPLIT_VIEW`/`HYBRID`에서 API/model/state/hooks가 presentation 차이만으로 불필요하게 복제되지 않았는지 확인한다.
- `SHARED`/`RESPONSIVE`에서 동일 semantic tree를 불필요하게 desktop/mobile 별도 tree로 복제하지 않았는지 확인한다.
- Desktop/Mobile 차이를 이유로 백엔드 API가 불필요한 superset DTO 또는 중복 엔드포인트로 확장되지 않았는지 확인한다.
- 시안 기반 작업이면 구현에 사용한 시안, 이미 확인한 사항과 기존 화면 명세가 있으면 함께 검토한다.
- fidelity finding에 원본이 필요할 때만 IMAGE/Figma Reference를 다시 확인한다.
- `OBSERVED`, `INFERRED`, `UNKNOWN` 경계를 구현 단계가 무너뜨리지 않았는지 확인한다.
- approved 참조와 프로젝트 디자인 시스템 충돌을 전역 redesign 요구로 확대하지 않는다.
- 외부 기술 변경이면 `Documentation Evidence`의 detected/resolved 버전, 버전 Match, 로컬 type/source, 컴파일러 근거를 확인한다.
- 의존성 변경이 있으면 `dev-node-dependencies`의 package root/manager/lockfile/Tirith 근거를 확인한다.
- Storybook/Playwright가 없는 프로젝트에 review 단계에서 새 의존성 도입을 강제하지 않는다.

## 브라우저 검증 연동

UI 작업에서 브라우저 동작 AC가 있으면 `../dev-frontend-test/references/browser-verification.md`를
필요할 때 참고하고, 프로젝트의 기존 runner 또는 Hermes 공식 브라우저 도구로 관련 동작만 검증한다.
Browser 검증은 Node 검증의 대체 수단이 아니며 신규 프로젝트 의존성을 강제하지 않는다.
Provider 변경은 기존 승인 경계를 따르고, 실패한 필수 AC는 NOT_RUN + 실행 원인으로 분리한다.

## 결과 보고

구현 범위, 기존 패턴/디자인과 달라진 부분, 실제 실행한 검증 명령과 결과, 미실행 이유를 간결하게 기록한다. 복잡한 화면에서만 View Strategy, API 영향, 디자인 충돌 등 필요한 항목을 추가한다. 별도 handoff 포맷·환경 Gate·증적 JSON을 강제하지 않는다.

## 불변식

- Node 명령은 프로젝트의 기존 패키지 관리자와 scripts를 따른다.
- Windows bind 마운트의 권한/산출물 문제가 있는 경우 Linux 격리를 사용하고, 정상 Linux 작업 공간은 직접 검증할 수 있다.
- 기존 의존성 및 보안 정책을 임의로 변경하지 않는다.
- `allowBuilds: true` 기본 승인은 `package@exact-version` 단위이며 동일 결정은 반복 승인받지 않는다.
- DRAFT/REFERENCE를 APPROVED로 임의 승격하지 않는다.
- 이미지 추정치를 exact design fact로 바꾸지 않는다.
- Approved Reference 일치를 이유로 관련 없는 전역 style/token 리팩토링을 하지 않는다.
- Desktop/Mobile 차이만으로 API/model/state/data hook을 중복 구현하지 않는다.
- View Strategy 없이 desktop/mobile 컴포넌트 tree를 임의 분기하지 않는다.
- 프로젝트 package 관례가 있는데 feature-first 구조로 일괄 마이그레이션하지 않는다.
- dependency/state/form/query/UI/test library를 편의상 추가하지 않는다.
- 외부 기술 변경에서 actual resolved 버전 확인 전에 최신 문법을 도입하지 않는다.
- Context7 조회 성공을 typecheck/test/build 성공으로 대체하지 않는다.
- package 변경이 필요한 경우 `node_modules`를 manifest/lockfile 대신 판단 기준으로 사용하지 않는다.
- Tirith `analysis_incomplete`를 scanner 우회나 다른 패키지 관리자 사용의 근거로 삼지 않는다.
- Design Conformance 참조와 Visual Regression golden을 동일 개념으로 취급하지 않는다.
- 자체 검토 단계가 독립성을 이유로 같은 이미지/Figma/test 근거를 불필요하게 반복 조회하지 않는다.
