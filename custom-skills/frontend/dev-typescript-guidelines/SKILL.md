---
name: dev-typescript-guidelines
description: 프로젝트의 TypeScript 버전과 tsconfig에 맞춰 타입 설계, 모듈 해석과 컴파일 설정을 검토한다.
version: 0.3.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, typescript, frontend, guidelines, convention, strict, narrowing, discriminated-union, performance, ts7, project-references]
    related_skills: [dev-project-pattern, dev-frontend-feature, dev-nextjs-feature, dev-frontend-test, dev-api-spec]
    requires_tools: [terminal]
---

# dev-typescript-guidelines

TypeScript 작업에 추가 적용하는 공통 규칙이다. `coding-rules.md`, `implementation-decision-rules.md`, 대상 프로젝트 관례를 반복하거나 대체하지 않는다.

상세 공식 근거와 버전별 판단은 필요할 때만 `references/official-typescript-practices.md`를 읽는다.

## 우선순위

```text
사용자/Task 명시 정책
→ 실제 TypeScript 버전 / 프레임워크 / 빌드 도구 / tsconfig
→ 기존 프로젝트 관례 / generated types / lint/typecheck 계약
→ 이 스킬의 TypeScript 전용 correctness/performance 규칙
→ 공식 TypeScript 권장사항
```

최신 TypeScript 기능이나 컴파일러 옵션을 쓰기 위해 package/tsconfig를 자동 업그레이드하지 않는다.

## 작업 전 확인

- `package.json`, 잠금 파일, 실제 TypeScript 버전
- framework/runtime(Next.js/Vite/Node/Bun 등)과 빌드 도구
- 컴파일러 API/plugin을 직접 사용하는 tooling 여부
- `tsconfig*.json`의 `strict`, `strictNullChecks`, `useUnknownInCatchVariables`, `exactOptionalPropertyTypes`, `noUncheckedIndexedAccess`, `noUncheckedSideEffectImports`
- `module`, `moduleResolution`, `target`, `rootDir`, `types`, `paths`, legacy 옵션 여부
- `incremental`, `composite`, 프로젝트 references, declaration emit 여부
- `skipLibCheck` 사용 여부
- type/interface/type alias/enum/discriminated union/conditional 타입 사용 패턴
- import alias와 barrel export 사용 여부
- nullable/optional 데이터 표현
- API 타입 생성/수동 선언 방식 및 실행 환경 검증 경계
- lint/format/test/typecheck/build 스크립트

## 버전 확인

먼저 버전 lane을 확정한다.

```text
TS5
→ 기존 semantics 유지

TS6_TRANSITION
→ 7.0 마이그레이션 영향과 deprecated 옵션 점검

TS7_NATIVE
→ native 컴파일러 / changed defaults / removed options / parallel controls 확인
```

TypeScript 7 마이그레이션은 framework/plugin/build 도구 호환성을 먼저 닫는다. 컴파일러 API를 직접 사용하는 tooling이 있으면 CLI 성공만으로 업그레이드 가능하다고 판단하지 않는다.

## TypeScript 7 적용 조건

TypeScript 7 프로젝트에서는 다음을 명시적으로 확인한다.

```text
strict default
모듈 / 대상 default
noUncheckedSideEffectImports
types default 범위
rootDir default
stableTypeOrdering
removed/deprecated legacy options
```

특히 다음 legacy 설정은 마이그레이션 hotspot이다.

```text
target: es5
moduleResolution: node/node10/classic
AMD/UMD/SystemJS/none
baseUrl
downlevelIteration
outFile
esModuleInterop: false
allowSyntheticDefaultImports: false
```

현재 runtime/bundler에 맞춰 `nodenext` 또는 `bundler` 등 실제 프로젝트 계약을 따른다.

## 엄격 모드 검토

```text
신규 프로젝트
→ strict 기준 후보
→ strictNullChecks 적극 권장

기존 TS5/6 프로젝트에서 strict OFF
→ 관련 없는 작업에서 자동 활성화 금지
→ 별도 마이그레이션 영향 분석

exactOptionalPropertyTypes / noUncheckedIndexedAccess
→ 정확성 이점 큼
→ 기존 프로젝트에는 opt-in 마이그레이션으로 취급
```

추가 safety 옵션은 프로젝트 성격에 맞게 검토한다.

```text
useUnknownInCatchVariables
noUncheckedSideEffectImports
noImplicitReturns
noFallthroughCasesInSwitch
noImplicitOverride
noPropertyAccessFromIndexSignature
```

전체 codebase surface를 넓게 바꾸는 옵션은 로컬 feature/fix와 섞지 않는다.

## `unknown` 비교 `any`

- shape가 확인되지 않은 외부 값은 `unknown`을 우선 검토한다.
- `unknown`은 narrowing/validation 근거를 둔다.
- `any`는 편의상 추가하지 않는다.
- legacy JS/third-party declaration 결함 등 불가피하면 좁은 adapter/boundary에 격리한다.
- domain/component/service 내부로 `any`를 퍼뜨리지 않는다.

## 타입 좁히기

TypeScript control-flow narrowing을 우선한다.

```text
typeof
instanceof
in
리터럴 동등성
null/undefined check
사용자 정의 타입 판별식
단언 함수
```

- `as` assertion이나 non-null assertion(`!`)로 narrowing을 건너뛰지 않는다.
- truthiness narrowing은 `""`, `0`, `false`가 실제 유효값인지 확인한다.
- 외부 데이터는 compile-time 애너테이션만으로 신뢰하지 않는다.

## 판별 유니온과 모든 경우 처리

고정된 상태 집합은 literal discriminant union을 우선 검토한다.

```text
loading/success/error UI 상태
비동기 결과
리듀서 액션
domain/API result variant
유한한 작업 상태
```

- variant별 required 필드가 다르면 discriminated union으로 불가능한 상태를 줄인다.
- exhaustive check가 중요하면 `never` 기반 검사를 검토한다.
- 기존 공개 API enum/schema를 style 이유로 바꾸지 않는다.
- member가 매우 많은 union이 checker hotspot이면 공통 base type/subtype 구조를 검토할 수 있다.

## 타입 단언과 null 제외 단언

`as T`와 `!`는 실행 환경 검증이 아니다.

금지에 가까운 사용:

```text
API 응답 mismatch 숨김
nullable 상태 확인 없이 !
as unknown as T
compile 오류 제거용 광범위 assertion
```

bounded DOM/library invariant처럼 실제 실행 환경 근거가 명확할 때만 최소 범위로 사용한다.

## `satisfies`

프로젝트 버전이 지원하면 설정 객체, route/meta registry, literal 매핑, finite 상태 매핑 등에 검토한다.

단순 `as` replacement로 기계 적용하지 않는다.

## 선택 속성과 null·undefined

- `prop?: T`, `prop: T | undefined`, `prop: T | null`을 동일 의미로 취급하지 않는다.
- backend/API 계약의 필드 omission과 explicit `null`을 구분한다.
- generated client/schema 타입이 있으면 hand-written duplicate 타입을 만들지 않는다.
- `exactOptionalPropertyTypes`가 켜진 프로젝트에서는 속성 부재와 explicit `undefined` 차이를 보존한다.

## 타입 설계와 성능

성능 문제 증거가 있을 때만 compiler-friendly 타입 리팩토링을 적용한다.

### 인터페이스와 교차 타입

복합 객체 composition에서 큰 intersection보다 `interface extends`가 relationship caching에 유리할 수 있다.

```text
trace/diagnostic에서 intersection hotspot 확인
→ interface hierarchy 후보
```

style 이유로 전체 codebase를 interface로 바꾸지 않는다.

### 복잡한 타입에 이름 붙이기

반복되는 거대한 conditional/mapped 타입 expression은 이름 있는 alias로 추출해 컴파일러가 관계 결과를 재사용하게 할 수 있다.

### 대규모 유니온

수십~수백 member의 union이 실제 checker hotspot이면 공통 base 타입 구조를 검토한다. 작은 discriminated union은 유지한다.

### 반환 타입 명시 기준

exported API/declaration emit에서 거대한 anonymous inferred 타입 계산이 hotspot이면 명시적 반환 타입을 검토한다.

모든 함수에 애너테이션을 추가하는 blanket optimization은 금지한다.

## 모듈과 가져오기

- 현재 runtime/bundler에 맞는 `module` / `moduleResolution`을 사용한다.
- 프레임워크가 공식/recommended tsconfig를 관리하면 그것을 우선한다.
- TypeScript 7에서는 `baseUrl` 마이그레이션을 점검한다.
- 기존 path alias와 import ordering을 따른다.
- barrel export를 사용하지 않는 프로젝트에 새 `index.ts` 체계를 도입하지 않는다.

### `verbatimModuleSyntax`

모듈 semantics가 framework/bundler와 정합할 때 type/runtime import를 명확히 하는 후보가 될 수 있다.

```text
package.json type + bundler + tsconfig module semantics 확인
→ 정합하면 검토
→ 불명확하면 자동 활성화 금지
```

## 빌드 성능

### 증분 빌드

반복 typecheck/build가 큰 프로젝트에서는 `incremental`과 `.tsbuildinfo` 재사용을 검토한다.

- 이미 사용하는 빌드 도구 캐시와 충돌하지 않아야 한다.
- CI 캐시 정책과 파일 위치를 명시한다.

### 프로젝트 참조

큰 monorepo 또는 명확한 package/build 경계에서는 프로젝트 references + `composite` + `tsc -b`를 검토한다.

적용 후보:

```text
실제 package graph 존재
client/server/shared 경계 존재
한 TS 프로젝트가 지나치게 많은 파일 로드
컴파일러 diagnostics에서 프로젝트 scale 병목 확인
```

작은 단일 Next.js 애플리케이션을 성능 명분만으로 쪼개지 않는다.

### TypeScript 7 병렬 처리

TS7에서 다음 control을 성능 tuning 후보로 본다.

```text
--checkers N
--builders N
--singleThreaded
```

- default 기준을 먼저 측정한다.
- CPU/core/memory를 모르는 상태에서 worker 수를 자동 증가하지 않는다.
- `checkers × builders` 총 concurrency를 고려한다.
- 메모리 constrained CI에서는 worker 감소가 더 나을 수 있다.

### `isolatedDeclarations`

library/monorepo에서 declaration emit이 실제 병목일 때만 검토한다. 일반 Next.js app에는 자동 적용하지 않는다.

### `skipLibCheck`

성능 이점과 정확성 장단점이 있으므로 기본 최적화로 새로 켜지 않는다.

```text
현재 사용 중
→ 유지 가능, residual risk 기록

새로 도입 제안
→ dependency/type 문제를 먼저 해결 가능한지 확인
→ before/after 성능 근거 요구
```

### `types` 범위

불필요한 전역 `@types` inclusion을 줄인다.

- 실제 필요한 전역 타입만 `compilerOptions.types`에 두는 방식을 검토한다.
- TypeScript 7 default 변화와 framework/test 실행 환경 요구를 함께 확인한다.

## 성능 분석

느린 typecheck를 추측으로 고치지 않는다.

우선 공식 컴파일러 diagnostics를 사용한다.

```text
tsc --showConfig
tsc --extendedDiagnostics
tsc --listFilesOnly
tsc --explainFiles
tsc --traceResolution
tsc --generateTrace <dir>
```

진단 결과로 원인을 분류한다.

```text
잘못된 include/glob
→ tsconfig 범위 수정

과도한 전역 @types
→ types 범위 제한

프로젝트 규모 병목
→ 프로젝트 references 검토

복잡 타입 checker hotspot
→ targeted 타입 리팩토링

컴파일러 자체 병목 + tooling compatible
→ TypeScript 7 마이그레이션 후보
```

## 중점 검토 사항

```text
신규 any / any propagation
실행 환경 검증 없는 외부 데이터 assertion
as unknown as T
근거 없는 !
불가능한 상태 조합
optional/null/undefined 계약 mismatch
strict 옵션을 assertion으로 우회
side-effect import resolution 누락
TS7 제거 옵션
TS7 types/rootDir/default 영향 누락
baseUrl/node10/classic legacy 모듈 resolution
컴파일러 API 호환성 확인 없는 TS7 업그레이드
거대한 intersection/union/conditional 타입 hotspot
불필요한 전역 @types inclusion
근거 없는 skipLibCheck
근거 없는 checkers/builders tuning
```

## 검증 및 근거

기존 스크립트를 우선한다.

```text
typecheck
lint
영향받는 테스트
빌드
```

compiler/tsconfig 변경이면 project-wide typecheck/build를 포함한다.

성능 변경이면 가능하면 같은 환경에서 before/after를 비교한다.

```text
TypeScript 버전
버전별 적용 범위
타입 검사 명령
변경 전후 소요 시간
extendedDiagnostics 또는 메모리 근거 (가능한 경우)
Incremental / Project References
병렬 실행 설정
```

Handoff에는 필요할 때 다음을 남긴다.

```text
스킬: dev-typescript-guidelines
Detected TypeScript 버전
버전별 적용 범위: TS5 | TS6_TRANSITION | TS7_NATIVE
프레임워크 / TypeScript API Consumers
모듈 / moduleResolution / 대상 / rootDir / types
strict / strictNullChecks
useUnknownInCatchVariables
exactOptionalPropertyTypes
noUncheckedIndexedAccess
noUncheckedSideEffectImports
실행 환경 검증 범위
Type complexity/performance hotspots
Incremental / Project References
TS7 checkers/builders policy
skipLibCheck / residual risk
API 타입 설계
의도적으로 달리 구현한 부분
Verification / Performance 근거
```
