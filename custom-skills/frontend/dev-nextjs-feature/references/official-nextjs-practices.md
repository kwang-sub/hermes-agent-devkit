# Next.js 공식 지침

Next.js 공식 문서와 출시 지침을 기준으로 Hermes에서 사용할 버전별 구현/성능 판단 근거를 정리한다. 최신 기능을 모든 프로젝트에 강제하지 않는다. 항상 실제 `next`/React 버전, App/Pages Router, bundler, caching/rendering 설정, 배포·CI 환경, 기존 관례와 측정 근거를 먼저 따른다.

## 프로젝트 관례 우선

```text
사용자/Task 정책
→ 실제 Next.js / React version + Router / bundler / deployment
→ 기존 프로젝트 rendering/data/cache/component 관례
→ 운영 환경 성능 근거
→ 이 문서의 해당 버전 공식 최적화 기준
```

Next.js/React/Turbopack/React Compiler/Cache Components 마이그레이션은 관련 없는 feature/fix에 자동 포함하지 않는다.

## 현재 버전과 지원 여부

2026년 9월 기준 공식 문서의 current 16.x line을 사용할 수 있지만 Hermes는 최신 문법을 버전 확인 없이 적용하지 않는다.

```text
Next.js <= 15
→ 해당 major의 router/cache/build 계약 유지
→ 16.x default/API 자동 이식 금지

Next.js 16.0 ~ 16.2
→ 해당 minor의 Turbopack/Cache Components/Proxy 계약 확인

Next.js 16.3+
→ 최신 navigation/build/cache/memory 개선 사용 가능 여부 확인
→ 실험적 API는 별도 opt-in으로 취급
```

운영 환경에서는 프로젝트 정책과 공식 support 상태에 맞는 stable/LTS patch를 우선한다. canary를 성능 개선 기대만으로 운영 환경 기준에 사용하지 않는다.

## 운영 모드에서 측정

Next.js 성능은 개발 모드가 아니라 운영 환경 조건에서 확인하는 것을 기본으로 한다.

```text
next build
→ next start 또는 production-equivalent 실행 환경
→ Lighthouse / Core Web Vitals / 실제 route interaction
```

개발 생산성 문제는 별도로 측정한다.

```text
next dev startup
Fast Refresh 지연 시간
next build duration
메모리 / OOM
```

- Lighthouse 한 번의 점수만으로 구조를 바꾸지 않는다.
- 같은 route/device/network 조건에서 before/after를 비교한다.
- 실제 Web Vitals/observability가 있으면 synthetic 측정보다 우선한다.

## 서버·클라이언트 컴포넌트

App Router에서는 Server Component 경계를 기본 후보로 본다.

- browser API/event/client state/Effect가 필요한 경우에만 Client Component를 둔다.
- `"use client"`는 해당 파일뿐 아니라 그 import graph를 클라이언트 경계로 만들 수 있으므로 상위 layout/page까지 편의상 확장하지 않는다.
- server-only secret/data 코드를 클라이언트 graph로 넘기지 않는다.
- 상호작용이 필요 없는 markdown parsing, syntax transformation, 데이터 shaping, formatting 등 무거운 작업은 서버에서 수행 가능한지 먼저 확인한다.
- Client Component props는 현재 React/Next serialization 계약을 따른다.

Client JS가 줄어들면 hydration/download/parse cost와 browser main-thread work를 줄일 수 있으므로 번들 문제에서는 경계부터 확인한다.

## 번들 분석

Next.js가 제공하는 현재 bundler의 analyzer를 우선 사용한다.

Turbopack 기반 current Next에서는 Next Bundle Analyzer를 사용할 수 있다.

```text
next experimental-analyze
```

분석 결과는 `.next/diagnostics/analyze` 등 현재 버전의 output 계약을 확인한다.

기본 순서:

```text
route/client 번들 확인
→ 큰 package/module 확인
→ Server Component로 이동 가능한 work 확인
→ import path / lazy loading 확인
→ package optimization 확인
→ 그래도 필요할 때 의존성 교체
```

번들 크기만 보고 기능적으로 안정된 의존성을 자동 교체하지 않는다.

## 패키지 가져오기 최적화

### `optimizePackageImports`

많은 named export를 가진 package에서 import 분석 비용 또는 번들 문제가 실제로 확인될 때 검토한다.

- current Next 버전에서 지원하는지 확인한다.
- 모든 의존성을 등록하지 않는다.
- direct import/tree shaking이 이미 충분하면 추가 설정하지 않는다.
- before/after build/bundle 근거를 남긴다.

### `serverExternalPackages`

서버 의존성을 Next 서버 번들 밖에서 native/runtime 의존성으로 유지해야 할 호환성 또는 cold-start 근거가 있을 때 검토한다.

일반 성능 플래그처럼 사용하지 않는다.

## 지연 로딩과 동적 가져오기

Next는 route/server 구조를 자동 코드 split하므로 lazy loading은 주로 Client Component와 browser-only 의존성에 집중한다.

```text
초기 화면에 필요 없음 + interaction 후 필요
→ next/dynamic / React.lazy 후보

무거운 browser-only library
→ dynamic import 후보
```

- `ssr: false`는 Client Component에서만 사용한다.
- Server Component에서 `ssr: false`를 사용하지 않는다.
- Server Component를 `next/dynamic`으로 감쌌다고 서버 work 자체가 클라이언트 lazy chunk처럼 지연된다고 가정하지 않는다.
- critical above-the-fold UI를 번들 숫자만 보고 필요할 때 불러오기하지 않는다.
- loading 대체 처리와 CLS/layout stability를 확인한다.

## 데이터 조회와 순차 요청 지연

독립 요청은 병렬화를 우선 검토한다.

```text
const [a, b] = await Promise.all([...])
```

실제 데이터 의존성이 있으면 순차 호출이 맞다.

- server/client에서 같은 resource를 중복 fetch하지 않는다.
- 요청 waterfall이 layout/page/component tree 때문에 생기는지 확인한다.
- Suspense/streaming 경계를 사용해 static/cached shell과 느린 dynamic 데이터를 분리할 수 있는지 검토한다.
- 클라이언트 데이터 library는 기존 프로젝트 패턴과 interactive 캐시 필요성에 따라 사용한다.

## 캐시 컴포넌트·캐싱·재검증

Next 16의 Cache Components와 `use cache`는 explicit caching 모델을 제공하지만 기존 app의 caching semantics를 자동 마이그레이션하지 않는다.

확인 항목:

```text
cacheComponents 설정
`use cache`
cacheLife
cacheTag
fetch 캐시 동작
route/static/dynamic 동작
revalidatePath / revalidateTag / updateTag
```

- 캐시 hit ratio만 최적화 목표로 삼지 않는다.
- user-specific/dynamic 데이터 freshness와 authorization 경계를 먼저 보장한다.
- 변경 후 실제 stale 범위에 맞춰 가장 좁게 invalidate한다.
- 모든 변경에서 전체 route/cache invalidation 금지.
- 캐시 전략 변경은 behavior/consistency change로 테스트한다.

## 화면 전환·미리 가져오기·스트리밍

빠른 화면 전환은 단순 route 번들 크기뿐 아니라 prefetch, cached shell, loading 경계와 관련된다.

기본 확인:

- shared layout
- `loading.tsx`
- Suspense 경계
- `<Link>` prefetch
- dynamic segment/data latency
- 캐시 warm/cold 상태

### 즉시 화면 전환(Next.js 16.3 이상)

공식 current 지침에서 Instant Navigation은 static/cached/fallback UI를 즉시 보여주고 나머지를 stream하여 perceived 화면 전환 latency를 줄이는 패턴이다.

현재 version/project가 Cache Components를 사용하고 있다면 partial prefetching/instant 화면 전환을 검토할 수 있다.

- App Shell을 의미 있게 구성한다.
- cached/static shell과 uncached dynamic content를 Suspense로 분리한다.
- link별 `prefetch` 요구를 확인한다.
- 모든 link를 aggressive prefetch하여 network/CPU를 낭비하지 않는다.
- warm-cache 화면 전환과 cold 화면 전환을 구분해 검증한다.
- 공식 E2E helper/Playwright 연동이 프로젝트에 적합하면 화면 전환 즉시성 회귀에 사용할 수 있다.

실험적 prefetch 옵션은 stable 동작보다 우선하지 않는다.

## 이미지 최적화

`next/image`는 image sizing, optimization, lazy loading, responsive 소스 selection을 지원한다.

- intrinsic image면 width/height로 aspect ratio를 고정한다.
- responsive/fill image에는 실제 layout에 맞는 `sizes`를 제공한다.
- `sizes`가 없어서 browser가 100vw로 가정하며 너무 큰 image candidate를 다운로드하지 않는지 확인한다.
- 실제 LCP image만 preload/eager/fetch priority를 검토한다.
- 모든 image preload 금지.
- current Next 16에서는 legacy `priority`와 current preload/fetch-priority 지침 차이를 버전 기준으로 확인한다.
- 원격 image allowlist/security와 캐시 config를 유지한다.

## 글꼴 최적화

`next/font`는 self-hosting/preload 최적화를 제공한다.

- 실제 사용하는 font family/weight/style만 로드한다.
- 필요한 subset만 지정한다.
- 여러 subset/weight를 습관적으로 preload하지 않는다.
- fallback/font-display/layout shift를 확인한다.
- design system font를 성능만으로 임의 교체하지 않는다.

## 외부 스크립트

`next/script`의 전략을 스크립트 중요도에 맞춘다.

```text
초기 hydration 이후 필요
→ afterInteractive 후보

초기 화면과 무관한 analytics/chat/widget
→ lazyOnload 후보
```

- critical 의존성이 아닌 third-party 스크립트를 eagerly block하지 않는다.
- `worker` 전략은 current official support와 Router 제약을 확인한다.
- App Router에서 지원되지 않거나 실험적인 전략을 운영 환경 default로 사용하지 않는다.
- 스크립트 수/실행 시간이 Core Web Vitals에 미치는 영향도 확인한다.

## React Compiler

Next.js의 `reactCompiler` 연동은 React skill의 Compiler policy와 함께 적용한다.

- framework-supported config를 우선한다.
- 빌드 time 증가 여부를 측정한다.
- manual 메모이제이션을 즉시 전부 삭제하지 않는다.
- 컴파일러 diagnostics/lint/test coverage를 확인한다.
- 관련 없는 기능에서 컴파일러 마이그레이션을 넣지 않는다.

Next 16.3 계열의 실험적 Rust React Compiler path는 운영 환경 stable default로 간주하지 않는다. 실험적 성능 평가 작업에서만 사용한다.

## Turbopack

Next 16에서는 Turbopack이 주요 dev/build path로 사용된다. 실제 프로젝트 script/config를 확인한다.

- webpack plugin/loader가 필요한 프로젝트는 호환성을 먼저 본다.
- Turbopack 전환을 관련 없는 작업에 강제하지 않는다.
- build/dev 성능은 실제 command로 비교한다.

### 파일 시스템 캐시

16.x current line은 Turbopack filesystem 캐시를 dev/build에서 활용할 수 있다.

중요한 것은 캐시 옵션 존재보다 **실제 `.next/cache` 영속성**다.

```text
로컬 개발
→ 동일 작업 공간에서 캐시 유지 확인

CI
→ ephemeral runner이면 .next/cache restore/save 여부 확인
```

캐시 key는 잠금 파일, Next config, relevant source/build inputs와 정합해야 한다. platform-managed 캐시가 이미 있으면 중복 캐시 계층을 만들지 않는다.

### 메모리

Next 16.3+에는 dev/build 메모리 개선이 포함되어 있지만 특정 프로젝트 OOM은 별도 진단한다.

공식 메모리 diagnostics 후보:

```text
next build --experimental-debug-memory-usage
Node 힙 분석 결과
번들 분석기
```

대형 dependency/bundle부터 확인하고 메모리 tuning을 진행한다.

### 실험적 메모리 해제

`turbopackMemoryEviction` 같은 실험적 control은 실제 dev 메모리 pressure가 있고 filesystem 캐시가 동작할 때만 검토한다.

기준 메모리 문제가 없으면 자동 활성화하지 않는다.

### 실험적 청크 분할과 미리 가져오기 조정

실험적 chunking/prefetch 옵션은 initial load와 화면 전환 장단점을 바꿀 수 있다.

- analyzer/navigation 측정 없이 사용하지 않는다.
- 운영 환경 stable default보다 우선하지 않는다.
- route-specific 회귀를 E2E/measurement로 검증한다.

## 빌드 성능과 CI 캐시

CI에서 `.next/cache`가 보존되지 않으면 이전 빌드 캐시의 이점을 얻지 못할 수 있다.

Hermes는 빌드가 느릴 때 다음 순서로 본다.

```text
현재 bundler/version 확인
→ CI .next/cache 영속성 확인
→ bundle/dependency 확인
→ 빌드 profiling/memory 확인
→ 실험적 tuning은 마지막
```

CI 캐시 최적화는 빌드 정확성과 의존성 freshness를 깨지 않아야 한다.

## 웹 핵심 지표 및 실행 중 모니터링

Lighthouse는 로컬 investigation에 유용하지만 운영 환경 회귀 guard로는 실제 Core Web Vitals/observability를 함께 보는 것이 좋다.

확인 후보:

```text
LCP
INP
CLS
TTFB (server/rendering 변경 시)
화면 전환 지연 시간
클라이언트 자바스크립트 용량
```

프로젝트가 이미 analytics/APM/Web Vitals collector를 사용하면 그 소스를 재사용한다.

## 서버 액션·라우트 핸들러·보안

성능 최적화 때문에 서버 경계 정확성을 약화하지 않는다.

Server Action:
- 실행 환경 input 검증
- authentication/authorization
- narrow invalidation
- safe 오류 응답

Route Handler/API:
- `dev-api-spec` 적용 여부 확인
- existing 백엔드 업무 로직 중복 금지
- HTTP 캐시와 Next 애플리케이션 캐시를 동일하게 취급하지 않음

## 프록시와 미들웨어

- current 버전의 Proxy/Middleware 계약을 확인한다.
- broad matcher로 모든 요청에 불필요한 latency를 추가하지 않는다.
- auth/authz를 Proxy에만 의존하지 않는다.
- rewrite/redirect/header logic이 CDN/cache/navigation에 미치는 영향을 확인한다.

## 환경변수와 비밀 정보

- server-only env와 browser-exposed env를 구분한다.
- secret을 Client Component/client JS에 포함하지 않는다.
- build-time/runtime 환경 계약을 배포와 맞춘다.

## 성능 분석 순서

성능 이슈에서 무작정 config를 추가하지 않는다.

```text
1. 실제 느린 route/interaction/build를 재현
2. Server/Client 경계와 요청 waterfall 확인
3. Bundle Analyzer로 클라이언트 의존성 확인
4. navigation/cache/Suspense 구조 확인
5. image/font/script와 Core Web Vitals 확인
6. Turbopack/cache/build/memory 진단
7. 실험적 옵션은 마지막
```

## 중점 검토 사항

```text
version/router 추측
운영 환경 성능을 dev mode로 평가
상위 use 클라이언트로 클라이언트 graph 확장
heavy 의존성 클라이언트 유입
번들 analysis 없는 의존성 rewrite
Server Component에 잘못된 ssr:false
over-lazy-loading으로 LCP/UX 악화
불필요한 요청 waterfall
server/client duplicate fetch
캐시 freshness 오류 / broad invalidation
과도한 사전 요청으로 인한 네트워크 낭비
responsive image sizes 누락
모든 image/font preload
third-party 스크립트 eager 실행
CI .next/cache 미보존
stale CI 캐시 정확성 문제
실험적 Turbopack/Rust Compiler를 운영 환경 default로 사용
메모리 근거 없는 eviction/chunk tuning
React Compiler와 Next Compiler config 불일치
```

## 검증 및 근거

기존 프로젝트 스크립트를 우선한다.

```text
typecheck / lint
→ affected unit/component test
→ route/page/integration test
→ 필요 시 e2e
→ next build / 프로젝트 빌드
```

성능 변경이면 가능한 범위에서 다음 근거를 남긴다.

```text
Next.js / React version
Router / Bundler / React Compiler
Production-like 측정 환경
Web Vitals / Lighthouse / 화면 전환 finding
번들 분석 결과
Client JS before / after
Build duration / dev startup before / after
.next/cache 영속성 status
Cache Components / prefetch 전략
Image / Font / Script decision
Memory diagnostics (해당 시)
Experimental options: none | name + reason
남은 위험
```

## 주요 공식 자료

- Next.js Docs: App Router / Pages Router
- Next.js Docs: Server and Client Components
- Next.js Docs: Lazy Loading / `next/dynamic`
- Next.js Docs: Package Bundling / Bundle Analyzer / `optimizePackageImports`
- Next.js Docs: Fetching Data / Caching / Revalidating / Cache Components
- Next.js Docs: Prefetching / Instant Navigation
- Next.js Docs: Image / `next/image`
- Next.js Docs: Font / `next/font`
- Next.js Docs: Script / `next/script`
- Next.js Docs: CI Build Caching
- Next.js Docs: Memory Usage / Turbopack FileSystem Cache
- Next.js Docs: React Compiler / Turbopack 실험적 설정
- Next.js 출시 지침: 16.0 / 16.1 / 16.2 / 16.3
- Next.js Docs: Core Web Vitals / 운영 환경 성능 측정
