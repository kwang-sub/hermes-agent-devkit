# TypeScript 공식 지침

TypeScript 공식 Handbook, TSConfig Reference, release notes와 Microsoft TypeScript 공식 Performance Wiki를 기준으로 Hermes에서 사용할 판단 근거를 정리한다. 최신 문법/설정을 기계적으로 강제하는 문서가 아니다. 항상 대상 프로젝트의 TypeScript 버전, framework/runtime, tsconfig, 빌드 pipeline, lint/typecheck toolchain과 기존 관례를 먼저 따른다.

## 프로젝트 관례 우선

```text
사용자/Task 정책
→ 현재 TypeScript 버전 + framework/build 도구 + tsconfig
→ 기존 프로젝트 관례 / generated types / lint/typecheck 계약
→ 이 문서의 version-specific safety/performance 지침
→ 공식 TypeScript 일반 권장사항
```

TypeScript 업그레이드, 컴파일러 옵션 마이그레이션, project-reference 분할, 새로운 빌드 mode 도입은 feature/fix와 분리 가능한 변경이면 자동 수행하지 않는다.

## 버전별 적용 조건(5.x·6.x·7.x)

TypeScript는 버전에 따라 컴파일러 defaults와 지원 옵션이 크게 다르므로 먼저 실제 package 버전을 확정한다.

```text
5.x
→ 기존 컴파일러 semantics 유지
→ 6/7 전용 default나 제거 옵션을 강제하지 않음

6.x
→ 7.0 전환 release
→ deprecated 옵션과 7.0 hard-error 후보 점검

7.x
→ native 컴파일러 + parallel type-check/build
→ 6.0 deprecated 옵션은 제거/hard 오류로 간주
→ 7.0 컴파일러 defaults와 programmatic API 제약 확인
```

최신 버전을 이유만으로 자동 업그레이드하지 않는다. 현재 framework/plugin/linter/build 도구가 컴파일러 API를 사용하는지 확인한다.

## TypeScript 7.0 네이티브 컴파일러

TypeScript 7.0은 Go 기반 native 컴파일러로 전환되었으며 공식 발표 기준 대규모 프로젝트 full 빌드에서 일반적으로 TypeScript 6 대비 약 8~12배 수준의 향상을 보였다. 이는 프로젝트 코드를 무조건 변경해야 얻는 최적화가 아니라 컴파일러 자체 교체에서 오는 이점이다.

Hermes 정책:

```text
현재 TS 7.x
→ native 컴파일러 성능을 기준으로 사용

현재 TS 6.x 이하
→ 업그레이드가 작업 범위인지 먼저 판단
→ framework/tooling 호환성 확인
→ 호환성이 닫히지 않으면 별도 마이그레이션 candidate
```

TypeScript 7.0은 7.1 이전까지 안정적인 programmatic 컴파일러 API가 없다. TypeScript 컴파일러 API를 직접 소비하는 tooling, language-server 플러그인, embedded 언어 연동이 있으면 `tsc` CLI만 보고 업그레이드 가능하다고 판단하지 않는다.

필요 시 TypeScript 6 호환성 package와 TypeScript 7 CLI를 side-by-side로 검증할 수 있지만, 이를 자동 package 변경으로 적용하지 않는다.

## TypeScript 7.0 기본값과 전환 조건

7.0에서는 6.0의 여러 default 변경이 실제 기본값으로 적용되고, 6.0에서 deprecated였던 다수 옵션이 제거 또는 hard 오류가 된다.

### 주요 default 확인

```text
strict = true
module = esnext
target = 현재 stable ECMAScript 이전 세대
noUncheckedSideEffectImports = true
rootDir = ./
types = []
stableTypeOrdering = true (off 불가)
```

특히 `types = []` default는 작업 공간의 모든 `@types` package를 전역 범위에 자동 주입하지 않는다. 필요한 전역 타입만 명시적으로 선택하는 것은 예측 가능성과 빌드 성능에 도움이 된다.

```json
{
  "compilerOptions": {
    "types": ["node", "jest"]
  }
}
```

실제 프로젝트가 Jest를 쓰지 않는데 편의를 위해 전역 타입을 추가하지 않는다.

### 7.0에서 제거/비지원으로 보는 대표 설정

```text
target: es5
moduleResolution: node / node10
moduleResolution: classic
module: amd / umd / systemjs / none
baseUrl
downlevelIteration
outFile
esModuleInterop: false
allowSyntheticDefaultImports: false
alwaysStrict: false
legacy namespace/module syntax 일부
import assertion의 asserts 문법
```

대체 방향:

```text
Node 직접 실행
→ moduleResolution: nodenext 후보

bundler/Next.js/Vite/Bun
→ moduleResolution: bundler 후보

paths + baseUrl
→ TS7에서는 baseUrl 제거 후 프로젝트 root 기준 paths 마이그레이션 검토
```

기존 프레임워크가 tsconfig를 생성/관리한다면 프레임워크 공식 config가 우선이다.

## strict / strictNullChecks

- `strict`는 strict family 옵션을 활성화하는 상위 플래그다.
- `strictNullChecks`가 켜지면 `null`/`undefined`는 별도 타입으로 다뤄져 사용 전에 narrowing이 필요하다.
- TypeScript 7에서는 `strict`가 기본 `true`다.
- TypeScript 5/6 기존 프로젝트에서 `strict` 또는 `strictNullChecks`가 꺼져 있으면 관련 없는 작업에서 자동 활성화하지 않는다.
- strict 마이그레이션은 codebase 전체 compile surface와 외부 declaration 영향을 함께 평가한다.

## 추가 안전 옵션

다음 옵션은 프로젝트 성격에 따라 유용하지만 기존 프로젝트에 무조건 활성화하지 않는다.

### `useUnknownInCatchVariables`

`strict` 아래에서는 catch variable을 `unknown`으로 다루어 오류 shape 확인을 강제한다.

```text
외부/throw 값
→ unknown
→ instanceof / guard / decoder로 narrowing
```

catch convenience를 이유로 `any`로 되돌리는 패턴을 확산하지 않는다.

### `noUncheckedSideEffectImports`

side-effect-only import가 실제로 resolve되는지 확인한다.

```ts
import "./styles.css";
```

CSS/asset loader처럼 bundler가 처리하는 import는 모듈 declaration 또는 프레임워크 toolchain과 함께 검증한다. TypeScript 7에서는 기본 `true`이므로 업그레이드 시 asset import 오류가 새로 드러날 수 있다.

### `noImplicitReturns`

모든 코드 path가 명시적으로 값을 반환해야 하는 함수에서 누락을 잡는다. 기존 프로젝트에 활성화하면 광범위한 오류가 생길 수 있으므로 신규 프로젝트 기준 또는 별도 strictness 마이그레이션 후보로 본다.

### `noFallthroughCasesInSwitch`

의도하지 않은 `switch` fallthrough를 잡는다. finite state/reducer/domain 코드에서 유용하지만 기존 style과 intentional empty case를 확인한다.

### `noImplicitOverride`

class inheritance가 많은 codebase에서 base member와 override의 drift를 줄인다. React/functional 프론트엔드처럼 class 사용이 거의 없으면 우선순위가 낮다.

### `noPropertyAccessFromIndexSignature`

인덱스 signature에서 실제 선언된 속성과 dynamic key 접근 의도를 구분한다. dynamic dictionary 사용이 많은 프로젝트에서는 마이그레이션 비용이 있을 수 있다.

### `exactOptionalPropertyTypes` / `noUncheckedIndexedAccess`

- 둘 다 강한 정확성 옵션이지만 legacy codebase에서 오류 surface가 크다.
- 기존 프로젝트에 자동 활성화하지 않는다.
- 신규 프로젝트/별도 strictness 마이그레이션에서는 API/nullability semantics와 함께 검토한다.

## `unknown` 비교 `any`

공식 Handbook 기준:

- `any`는 타입 검사를 사실상 opt-out하며 downstream으로 전파된다.
- `unknown`은 어떤 값도 받을 수 있지만 사용 전 narrowing을 요구한다.

따라서 JSON parse 결과, postMessage, storage, untyped library, catch/boundary 데이터 등 shape가 확인되지 않은 외부 값에는 `unknown`을 우선 검토한다.

`any` 허용 후보:
- legacy JS/third-party declaration interoperability
- 타입 시스템으로 현실적으로 표현하기 어려운 bounded adapter
- 외부 타입 defect를 격리하는 좁은 경계

`any`를 domain/component/service 내부로 전파하지 않는다.

## 타입 좁히기

TypeScript의 control-flow analysis와 다음 narrowing을 우선 사용한다.

```text
typeof
instanceof
in operator
리터럴 동등성
null/undefined check
truthiness (의미가 정확할 때만)
사용자 정의 타입 판별식
단언 함수
```

`as` assertion이나 non-null assertion(`!`)으로 narrowing을 건너뛰지 않는다.

## 판별 유니온과 모든 경우 처리

고정된 UI/request 상태, 비동기 결과, 리듀서 액션 등에는 공통 literal discriminant를 가진 union을 적극 검토한다.

```ts
type LoadState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: Data }
  | { status: "error"; error: Error };
```

이 방식은 boolean flag 조합으로 불가능한 상태를 줄이고 narrowing을 돕는다.

단, 컴파일러 성능 관점에서 수십~수백 개 member를 가진 거대한 union 또는 union 간 교차를 만드는 type-level design은 비용이 커질 수 있다. 대형 union이 실제 hotspot이면 공통 base type/subtype 모델을 검토한다.

## 타입 단언과 null 제외 단언

`as SomeType`과 postfix `!`는 실행 환경 검증이 아니다.

금지에 가까운 패턴:
- API 응답 mismatch 숨김
- nullable 상태 확인 없이 `!`
- `as unknown as T`로 임의 변환
- compile 오류를 없애기 위한 광범위 assertion

DOM/library 계약처럼 컴파일러가 충분히 표현하지 못하는 bounded case에서는 실행 환경 invariant가 명확할 때만 최소 범위로 사용한다.

## `satisfies`

`satisfies`는 값이 특정 계약을 만족하는지 검사하면서 더 구체적인 inferred 타입을 유지할 때 유용하다.

후보:
- 설정 객체
- route/meta map
- literal registry
- finite 상태 매핑

프로젝트 버전 지원 여부를 먼저 확인하며 단순 `as` replacement로 기계 적용하지 않는다.

## 선택 속성과 null·undefined

- `prop?: T`, `prop: T | undefined`, `prop: T | null`을 동일 의미로 취급하지 않는다.
- backend/API 계약이 필드 omission과 explicit `null` 중 무엇을 사용하는지 구분한다.
- generated OpenAPI/client 타입이 있으면 hand-written duplicate 타입으로 재정의하지 않는다.
- `exactOptionalPropertyTypes`가 켜진 프로젝트에서는 속성 부재와 explicit `undefined` 차이를 보존한다.

## 인터페이스와 타입 별칭

언어 설계 관점에서는 `interface`와 `type` 모두 정상적인 도구이며 기존 프로젝트 관례를 우선한다.

단, 공식 Performance Wiki 기준 컴파일러 hotspot이 확인된 복합 객체 composition에서는 다음을 검토할 수 있다.

```text
interface Foo extends Bar, Baz
```

이 방식은 큰 intersection 타입보다 타입 relationship caching에 유리할 수 있다.

정책:
- 단순 객체 타입을 style 이유로 모두 interface로 바꾸지 않는다.
- union/intersection/conditional/mapped 타입이 필요한 곳은 `type`이 자연스럽다.
- 성능 개선 목적 리팩토링은 trace/evidence가 있을 때 적용한다.

## 컴파일 부담이 적은 타입 설계

공식 TypeScript Performance 지침에서 대규모 codebase의 checker 비용을 줄이는 후보로 제시하는 패턴을 필요할 때 적용한다.

### 복잡한 타입에 이름 붙이기

반복되는 복잡한 conditional/mapped 타입 expression은 이름 있는 타입 alias로 추출하면 컴파일러가 관계 결과를 캐시하기 쉬워질 수 있다.

```text
거대한 inline conditional 타입이 반복됨
→ named alias 후보
```

### 대규모 유니온 대신 기본 타입 사용

member가 매우 많은 union을 매 호출마다 비교해야 하는 구조는 비용이 커질 수 있다.

```text
거대한 exhaustive union
→ 공통 base interface + subtype 구조가 의미상 맞는지 검토
```

작은 discriminated union까지 성능 이유로 해체하지 않는다.

### 필요한 위치에 타입 명시

Type inference는 기본적으로 유지한다. 다만 declaration emit 또는 컴파일러 trace에서 특정 exported function의 anonymous inferred 타입 계산이 hotspot이면 명시적 반환 타입이 컴파일러 work를 줄일 수 있다.

모든 로컬 변수/함수에 애너테이션을 추가하는 식의 blanket optimization은 하지 않는다.

## 모듈과 가져오기의 의미

- 현재 runtime/bundler에 맞는 `module` / `moduleResolution`을 사용한다.
- TypeScript 7에서 Node 직접 실행은 `nodenext`, bundler 기반 app은 `bundler`를 우선 후보로 본다.
- 기존 프레임워크가 generated/recommended tsconfig를 제공하면 그 구성이 우선이다.
- `baseUrl`은 TypeScript 7에서 비지원이므로 7.x 마이그레이션 시 반드시 점검한다.

### `verbatimModuleSyntax`

`verbatimModuleSyntax`는 type-only import/export와 실행 환경 import를 명확히 구분하고 emit semantics를 예측 가능하게 만들 수 있다.

그러나 third-party emitter/bundler가 TypeScript가 가정한 모듈 kind와 다른 output을 만들면 부적합할 수 있다.

```text
framework/bundler config + package.json type + tsconfig module semantics가 정합
→ 검토 가능

정합성 불명확
→ 자동 활성화 금지
```

`import type`은 프로젝트 lint/compiler 관례와 실제 실행 환경 side-effect 요구를 따른다.

## 증분 빌드 성능

`incremental`은 이전 compilation의 프로젝트 graph 정보를 `.tsbuildinfo`에 저장해 후속 빌드 비용을 줄일 수 있다.

```text
이미 incremental 사용
→ 유지

반복 tsc/typecheck가 큰 프로젝트
→ 빌드 도구와 충돌하지 않는지 확인 후 후보
```

캐시 파일 위치와 CI 캐시 정책을 기존 프로젝트 빌드 시스템과 맞춘다.

## 프로젝트 참조와 빌드 성능

Project references + `composite` + `tsc -b`는 큰 codebase/monorepo에서 typecheck/build 메모리와 시간을 줄이고 논리 경계를 강제할 수 있다.

하지만 프로젝트를 나누는 것 자체에도 비용이 있으므로 작은 단일 Next.js app에 자동 적용하지 않는다.

적용 후보:
- 실제 monorepo package graph가 존재
- client/server/shared처럼 독립 빌드 경계가 존재
- editor가 너무 많은 파일을 한 프로젝트로 로드
- 컴파일러 trace에서 프로젝트 scale이 병목임이 확인됨

공식 성능 지침은 일반적인 multi-project 작업 공간에서 과도하게 많은 프로젝트로 쪼개는 것도 비용이 있다고 설명한다. 실제 저장소 구조를 따라 균형 있게 나눈다.

## TypeScript 7 병렬 빌드 설정

TypeScript 7은 parsing/type-checking/emitting을 native multithreading으로 수행하며 추가 control을 제공한다.

```text
--checkers N
→ type-check worker 수
→ 증가 시 CPU 사용/속도 증가 가능, 메모리 증가 가능

--builders N
→ `tsc --build` 프로젝트 참조 builder 병렬 수
→ checkers와 곱해져 concurrency가 커질 수 있음

--singleThreaded
→ debugging / 제한된 resource / 외부 orchestrator가 parallelism을 관리하는 경우
```

Hermes 정책:
- default 값을 먼저 기준으로 측정한다.
- local/CI machine core와 메모리를 모르는 상태에서 worker 수를 자동 증가하지 않는다.
- CI runner가 메모리 constrained면 checker 수 감소가 더 나을 수 있다.
- `checkers × builders`의 총 concurrency를 고려한다.
- tuning은 benchmark 근거와 함께 별도 성능 change로 처리한다.

## `isolatedDeclarations`

`isolatedDeclarations`는 declaration emit을 병렬화 가능한 구조로 만들기 위한 기반이 될 수 있으며 TypeScript 7 project-reference 빌드와 결합 시 잠재적 장점이 있다.

적합 후보:
- library/package가 `.d.ts`를 실제 산출
- 대규모 monorepo
- declaration 빌드가 병목

일반 application/Next.js 프론트엔드에 단순 성능 이유로 자동 적용하지 않는다. 애너테이션 증가 등 developer ergonomics 장단점이 있으므로 case-by-case로 판단한다.

## `skipLibCheck`

`skipLibCheck`는 `.d.ts` 타입 checking을 생략해 compile time을 줄일 수 있지만 type-system accuracy를 희생한다.

정책:
- 이미 프로젝트에서 사용 중이면 유지하되 의미를 인지한다.
- duplicate/incompatible 의존성 types가 원인이면 가능한 경우 의존성 resolution을 먼저 고친다.
- 성능 숫자 없이 `skipLibCheck: true`를 최적화 기본값으로 추가하지 않는다.
- strictness/correctness audit에서 이 옵션의 residual risk를 기록한다.

## `types` 범위

불필요한 `@types` package를 전역 범위에 모두 포함하면 프로젝트 loading/type checking 비용이 늘 수 있다.

```text
실제로 필요한 global types만 compilerOptions.types에 명시
```

TypeScript 7은 이를 기본 `[]`로 변경했다. 기존 5/6 프로젝트에서는 framework/test 실행 환경 요구와 마이그레이션 impact를 먼저 확인한다.

## 리팩토링 전 성능 분석

느리다는 이유만으로 타입 architecture를 먼저 바꾸지 않는다. 공식 TypeScript tooling으로 원인을 확인한다.

우선 후보:

```text
tsc --showConfig
→ 실제 merged tsconfig 확인

tsc --extendedDiagnostics
→ files/types/check time/memory 등 확인

tsc --listFilesOnly
→ 예상 밖 file 포함 여부 확인

tsc --explainFiles
→ file이 왜 프로젝트에 포함됐는지 확인

tsc --traceResolution
→ module/type resolution 병목 진단

tsc --generateTrace <dir>
→ 컴파일러 hotspot trace 생성
```

진단 결과에 따라:

```text
잘못된 include/glob
→ config 수정

과도한 전역 @types
→ types 범위 제한

한 프로젝트가 지나치게 큼
→ 프로젝트 references 검토

복잡 타입 hotspot
→ interface/base type/named conditional 타입 등 targeted 리팩토링

컴파일러 자체 병목 + compatible
→ TypeScript 7 마이그레이션 검토
```

## 중점 검토 사항

TypeScript diff에서는 필요할 때 다음을 우선 확인한다.

```text
신규 any / any propagation
실행 환경 검증 없는 외부 데이터 assertion
as unknown as T
nullable 값에 대한 근거 없는 !
불가능한 상태 조합
exhaustiveness 누락
optional / null / undefined 계약 mismatch
exactOptionalPropertyTypes semantics 무시
noUncheckedIndexedAccess를 assertion으로 우회
side-effect import resolution 누락
TS7에서 제거된 컴파일러 옵션
TS7 types/rootDir default 영향 누락
baseUrl / node10 / classic legacy 모듈 resolution
framework/tooling API 호환성 확인 없는 TS7 업그레이드
거대한 intersection/union/conditional 타입 hotspot
불필요한 전역 @types inclusion
근거 없는 skipLibCheck / parallel worker tuning
```

## 검증 및 근거

프로젝트가 제공하는 스크립트를 우선한다.

```text
typecheck
lint
영향받는 테스트
필요 시 빌드
```

compiler/tsconfig 변경이면 project-wide typecheck/build를 포함한다.

성능 변경이면 가능하면 before/after를 같은 환경에서 비교한다.

```text
TypeScript 버전
타입 검사 명령
Before duration / After duration
Peak 메모리 또는 extendedDiagnostics (가능한 경우)
Project references / incremental / parallel settings
```

## 작업 인계

필요할 때 다음을 남긴다.

```text
스킬: dev-typescript-guidelines
Detected TypeScript 버전
버전별 적용 범위: TS5 | TS6_TRANSITION | TS7_NATIVE
프레임워크 / TypeScript API Consumers
Compiler defaults / 마이그레이션 risks
모듈 / moduleResolution / rootDir / types
strict / strictNullChecks
useUnknownInCatchVariables
exactOptionalPropertyTypes
noUncheckedIndexedAccess
noUncheckedSideEffectImports
추가 안전 옵션 적용 근거
실행 환경 검증 범위
Type / State Modeling Decision
Type complexity/performance hotspots
Incremental / Project References
TS7 checkers/builders policy
skipLibCheck status / residual risk
API 타입 설계
의도적으로 달리 구현한 부분
Verification / Performance 근거
```

## 주요 공식 자료

- TypeScript Handbook: Everyday Types / Narrowing / Unions and Intersections
- TypeScript TSConfig Reference
- TypeScript 6.0 Release Notes / Announcement
- TypeScript 7.0 Announcement
- TypeScript Handbook: Project References
- Microsoft TypeScript Wiki: Performance
- TSConfig references for `strict`, `strictNullChecks`, `useUnknownInCatchVariables`, `exactOptionalPropertyTypes`, `noUncheckedIndexedAccess`, `noUncheckedSideEffectImports`, `noImplicitOverride`, `noImplicitReturns`, `noFallthroughCasesInSwitch`, `noPropertyAccessFromIndexSignature`, `verbatimModuleSyntax`, `incremental`, `skipLibCheck`
