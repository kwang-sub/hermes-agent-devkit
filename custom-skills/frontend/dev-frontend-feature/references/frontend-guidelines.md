# 프론트엔드 개발 규칙

React 계열 UI 애플리케이션의 공통 구현/성능 규칙이다. 프레임워크별 routing/rendering/data 캐시는 `dev-nextjs-feature`, TypeScript 규칙은 `dev-typescript-guidelines`, 시각/UX 판단은 `dev-ui-ux`가 담당한다.

상세 버전별 근거는 필요할 때만 `references/official-react-practices.md`를 읽는다.

## 우선순위

```text
사용자/Task 명시 정책
→ 실제 React/framework/build/lint 버전
→ 기존 프로젝트 component/state/data-fetching 관례
→ 실제 Profiler/Performance 근거
→ 이 스킬의 React 규칙
→ 공식 React 권장사항
```

React/framework/Compiler/plugin 업그레이드를 관련 없는 작업에 자동 포함하지 않는다.

## 작업 전 확인

- React/framework 실제 버전
- React 17/18 | 19.x | 19.2+ lane
- React Compiler 설치/version/compilationMode/gating 여부
- `eslint-plugin-react-hooks` version/preset
- Strict 방식
- component/state/Context/store 구조
- data-fetching/cache/form 관례
- existing manual `memo/useMemo/useCallback`
- test/build 스크립트
- 성능 작업면 느린 interaction과 측정 근거

## 순수성과 값 변경

Component와 Hook의 렌더링은 순수하게 유지한다.

- 렌더링 중 external/global/shared 상태 변경 금지
- props/state 직접 변경 금지
- Component 함수를 일반 함수처럼 직접 호출하지 않는다.
- 렌더링 결과를 ref/global variable로 우회 저장하지 않는다.
- 로컬 calculation용 새 object/array와 shared 변경을 구분한다.

Purity는 정확성뿐 아니라 React Compiler 자동 최적화의 전제다.

## Rules of Hooks / `use` 예외

일반 Hook은 Component/custom Hook의 top level에서 동일 순서로 호출한다.

- 조건문/반복문/nested callback/event handler에서 일반 Hook 호출 금지
- early return 이후 Hook 호출 금지
- 일반 utility/module 범위에서 Hook 호출 금지
- lint suppression으로 Rules of Hooks를 우회하지 않는다.

단, React의 `use()`는 공식 예외다.

```text
use(resource)
→ 조건문/반복문 호출 가능
→ Component/Hook 내부라는 경계는 유지
→ try/catch 안에서 Promise read 용도로 사용하지 않음
→ 실제 React/framework 버전 지원 확인
```

`use()`를 일반 Hook 규칙으로 기계적으로 top-level 이동하지 않는다.

## 상태 관리 주체

- props/state로 계산 가능한 값은 derived 값으로 둔다.
- contradictory boolean 상태를 줄이고 실제 finite 상태를 표현한다.
- 같은 entity/value를 여러 상태에 복제하지 않는다.
- transient form/hover/input 상태를 필요 이상 상위/global로 올리지 않는다.
- 공유 상태는 가장 가까운 실제 owner를 우선한다.
- nested 컴포넌트 definition으로 상태 identity를 매 렌더링 깨뜨리지 않는다.
- `key`는 warning 제거가 아니라 상태 identity 계약으로 본다.

## 이벤트와 이펙트

Effect는 external system synchronization용 escape hatch다.

기본적으로 Effect가 아닌 것:

```text
렌더링용 계산 → render/derived 값
사용자 click/submit → event handler
props/state 복제 → 상태 structure 재검토
```

Effect 사용 시:

- setup/cleanup 대칭
- 의존성 suppression 금지
- object/function 의존성이 반복 실행을 만들면 구조/생성 위치 먼저 수정
- synchronous setState → rerender → Effect chain 경계
- async/network stale result/race/cleanup은 기존 프로젝트 패턴 유지

## `useEffectEvent` (React 19.2+)

Effect 내부의 비반응적 event logic이 최신 props/state를 읽되 Effect를 재연결할 필요가 없을 때만 검토한다.

- 의존성 array 숨김 용도로 사용하지 않는다.
- 일반 UI event handler 대체 금지
- child callback prop 전달 금지
- 렌더링 중 호출 금지
- Effect Event 자체를 의존성에 넣지 않는다.
- 프로젝트 Hooks lint가 API를 이해하는 버전인지 확인한다.

## 참조 객체

- DOM/imperative handle/timer/subscription handle 등 narrow 경계에 사용한다.
- 화면에 보이는 값은 상태를 우선한다.
- 렌더링 중 `ref.current` read/write로 UI 상태를 우회하지 않는다.
- ref를 global/application 상태 대체재로 사용하지 않는다.

## 측정 우선

성능 최적화 전에 가능한 한 실제 bottleneck을 측정한다.

```text
React DevTools Profiler
→ 느린 commit/component 확인
→ React 19.2+이면 React Performance Tracks 확인
→ 필요 시 <Profiler> actualDuration/baseDuration 기록
```

- Strict 방식 개발용 추가 렌더링과 운영 환경 latency를 구분한다.
- 최적화 전/후 같은 interaction을 비교한다.
- micro benchmark 하나만으로 architecture를 변경하지 않는다.

## 수동 메모이제이션

`memo`, `useMemo`, `useCallback`은 정확성이 아니라 measured 성능 optimization이다.

기본 순서:

```text
불필요한 상태 lifting / broad Context / Effect chain 제거
→ 컴포넌트 관리 책임 정리
→ Profiler hotspot 확인
→ 필요한 곳만 메모이제이션
```

- blanket 메모이제이션 금지
- 메모이제이션이 없어도 정확성 유지
- `useCallback`은 memoized child prop/Hook 의존성처럼 identity가 실제 경계일 때 사용
- `useMemo`는 비싼 계산 또는 참조 identity가 실제 hotspot일 때 사용
- 매 렌더링 새 의존성 하나가 메모이제이션 전체를 깨는지 확인

## React Compiler 1.0+

React Compiler 1.0은 stable production-ready 자동 메모이제이션 컴파일러다.

Compiler가 있는 프로젝트:
- `infer | all | annotation` mode와 `gating` 확인
- 기존 manual 메모이제이션을 무조건 삭제하지 않는다.
- `preserve-manual-memoization` 및 Compiler diagnostics 확인
- Compiler가 skip한 컴포넌트를 전체 failure로 해석하지 않는다.
- 새 manual 메모이제이션은 컴파일러 coverage/Profiler 근거를 확인한 뒤 추가한다.

기존 프로젝트에서 Compiler 신규 도입:
- framework/build 도구 지원 확인
- Rules of React lint health 확인
- unit/integration/e2e coverage 확인
- directory/annotation/gating 기반 점진 도입 우선
- `"use memo"`는 annotation/명시 opt-in이 실제 필요한 경우만
- `"use no memo"`는 임시 escape hatch로만
- 회귀 coverage가 약하면 Compiler exact 버전 pinning 검토

관련 없는 feature/fix에서 Compiler를 자동 설치하지 않는다.

## 컴파일러를 고려한 ESLint 설정

`eslint-plugin-react-hooks`는 Compiler 미설치 프로젝트에서도 Rules/Compiler 관련 diagnostics를 제공할 수 있다.

React optimization 작업에서는 기존 config를 기준으로 다음 hotspot을 확인한다.

```text
exhaustive-deps
rules-of-hooks
component-hook-factories
globals
immutability
incompatible-library
preserve-manual-memoization
purity
refs
set-state-in-effect
set-state-in-render
static-components
unsupported-syntax
use-memo
```

플러그인 major/preset 변경은 영향 범위를 확인하고 별도 마이그레이션으로 분리할 수 있다.

## 전환과 지연 렌더링

### `useTransition` / `startTransition`

큰 subtree update처럼 urgent하지 않은 렌더링을 non-blocking으로 처리할 때 검토한다.

- controlled text input 상태 자체는 Transition으로 감싸지 않는다.
- pending UI가 필요하면 `useTransition`을 우선한다.
- Transition은 계산 자체를 빠르게 만드는 기능이 아니다.
- 모든 update를 Transition으로 감싸지 않는다.

### `useDeferredValue`

빠르게 변하는 값 때문에 느린 subtree가 urgent interaction을 막을 때 검토한다.

후보:
- 검색 input + 큰 result list
- input/filter + 무거운 chart

- debounce/throttle 대체로 오해하지 않는다.
- slow subtree가 이전 값으로 skip 렌더링할 수 있도록 Compiler/memoization 구조와 함께 확인한다.

## `<Activity>` (React 19.2+)

state/DOM을 보존하면서 hidden UI update를 낮은 우선순위로 처리하고 다음 화면을 pre-render할 가치가 있을 때만 검토한다.

후보:
- 다시 돌아올 tab/sidebar/page
- back 화면 전환 상태 보존
- 다음 화면 pre-render로 interaction latency 감소

주의:
- hidden 시 Effects가 unmount됨
- cleanup/remount 정확성 확인
- 메모리 cost와 실제 latency 개선 비교
- 단순 `display:none` 대체로 사용 금지

## 컨텍스트와 컴포넌트 경계

Context 성능 문제가 측정되면 다음 순서로 본다.

```text
상태를 더 로컬하게 둘 수 있는가
→ provider 범위를 줄일 수 있는가
→ 책임별 Context 분리 근거가 있는가
→ 값 identity가 실제 hotspot인가
```

성능 이유만으로 새 전역 store 도입이나 Context 기계 분할을 하지 않는다.

컴포넌트 분리는 line count보다 state/effect/render 관리 책임, 재사용, 테스트, 성능 경계를 기준으로 한다.

## 접근성 기본선

- semantic element 우선
- keyboard 핵심 동작 보장
- focus indicator 제거 금지
- icon-only control accessible name
- form label/error 관계 유지
- color 하나만으로 상태 전달 금지

## API와 오류

- 기존 API client/auth/error 계약 재사용
- 백엔드 응답을 컴포넌트마다 ad-hoc reshape하지 않는다.
- API 계약 변경은 `dev-api-spec` 검토
- loading/empty/error/success 상태를 기존 UX와 일치시킨다.

## 중점 검토 사항

```text
렌더링 side effect/global 변경
props/state 변경
일반 Hook의 conditional/dynamic 호출
use() 공식 예외를 잘못 수정
매 렌더링 nested 컴포넌트 definition
redundant 상태 / 과도한 상태 lifting / broad Context
Effect 데이터 transform/event handling/dependency suppression
이펙트에서 동기적으로 이어지는 setState 호출
useEffectEvent 의존성 숨김 악용
ref로 렌더링 상태 우회
Profiler 근거 없는 메모이제이션
Compiler와 중복되는 manual 메모이제이션
Compiler diagnostics/incompatible library 무시
Transition controlled input 오용
useDeferredValue를 debounce로 오해
Activity hidden Effect 생명주기 누락
```

## 검증 및 성능 근거

프로젝트 스크립트와 기존 test stack을 우선한다.

```text
typecheck/lint
affected component/hook test
필요 시 integration/e2e
빌드
```

React 성능 변경이면 가능하면 다음을 남긴다.

```text
React 버전 / 프레임워크
React Compiler: off | infer | all | 애너테이션 | gated
Hooks lint version/preset
측정한 상호작용
Profiler/Performance Track finding
변경 전후 actualDuration 또는 user-visible latency
수동 메모이제이션 판단
Transition/deferred/Activity decision
남은 위험
```

Compiler 도입/upgrade, Activity, Effect 생명주기 변경은 E2E 또는 실제 interaction 회귀를 포함한다.

## 작업 인계

```text
스킬: dev-frontend-feature
Detected React/UI stack
React 버전 lane
React Compiler / Hooks lint / Strict 방식
State/Data fetching 관례
State 관리 책임 decision
Effect/useEffectEvent 경계
Profiler 근거
수동 메모이제이션 판단
Transition/deferred/Activity decision
Styling/Component 관례
접근성 영향
Verification / 성능 근거
```
