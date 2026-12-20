---
name: dev-nextjs-feature
description: Next.js 버전과 라우터에 맞춰 서버·클라이언트 경계, 탐색, 캐시와 빌드를 다룬다.
version: 0.3.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, frontend, nextjs, performance, bundle, navigation, cache, image, font, script, turbopack, server-component]
    related_skills: [dev-typescript-guidelines, dev-frontend-feature, dev-frontend-test, dev-api-spec, dev-ui-ux]
    requires_tools: [terminal]
---

# dev-nextjs-feature

Next.js 전용 구현/성능 기능이다. React 렌더링 최적화는 `dev-frontend-feature`, TypeScript 컴파일러 최적화는 `dev-typescript-guidelines`가 담당한다. 최신 Next.js 기능을 기계적으로 도입하지 않고 실제 version/router/config/배포 환경과 측정 근거를 우선한다.

상세 공식 근거는 필요할 때 `references/official-nextjs-practices.md`를 읽는다.

## 우선순위

```text
사용자/Task 정책
→ 실제 Next.js/React version + Router/config + 배포 환경
→ 기존 프로젝트 rendering/data/cache/component 관례
→ 운영 환경 성능 근거
→ 이 Skill의 version-aware Next.js 규칙
→ 공식 Next.js 권장사항
```

Next.js/React/Turbopack/Compiler/Cache Components 마이그레이션을 관련 없는 작업에 자동 포함하지 않는다.

## 버전별 적용 범위

작업 전 실제 `next` 버전을 확인한다.

```text
Next.js <= 15
→ 해당 버전의 router/cache/bundler 계약 유지
→ 16.x API/기본값 자동 이식 금지

Next.js 16.0 ~ 16.2
→ Turbopack/Cache Components/Proxy 등 해당 minor의 공식 계약 확인

Next.js 16.3+
→ 16.3 navigation/build/cache/memory 개선을 사용할 수 있는지 확인
→ 실험적 옵션은 별도 근거가 있을 때만
```

운영 환경은 프로젝트 정책과 공식 support 상태에 맞는 stable/LTS patch를 우선하고 canary를 성능 이유만으로 사용하지 않는다.

## 작업 전 확인

- `next`, `react`, `react-dom` 실제 버전
- App Router / Pages Router / 혼합
- `next.config.*`
- dev/build bundler: Turbopack / webpack
- React Compiler 설정
- Cache Components / `use cache`
- route/layout/loading/Suspense/prefetch 관례
- Client Component 경계
- image/font/script usage
- dynamic import / heavy 클라이언트 의존성
- CI `.next/cache` 영속성
- build/test/e2e/Web Vitals 또는 기존 observability

## 측정 우선

Next.js 성능 변경은 가능한 한 측정 후 적용한다.

사용자 체감 성능:

```text
운영 환경 빌드
→ production-like server/runtime
→ Lighthouse / Web Vitals / route interaction
```

개발/빌드 성능:

```text
next dev startup / Fast Refresh
next build duration
peak 메모리 / OOM 여부
번들 분석기
```

- 개발 모드 Lighthouse를 운영 환경 성능 근거로 사용하지 않는다.
- 최적화 전/후 같은 route/interaction/build 조건을 비교한다.
- 단일 synthetic 숫자만으로 architecture를 변경하지 않는다.

## 서버와 클라이언트 경계 및 자바스크립트 용량 제한

App Router에서는 Server Component 경계를 기본 후보로 본다.

- browser API/event/client state/Effect가 필요한 최소 영역에만 `"use client"`를 둔다.
- 상위 layout/page에 편의상 `"use client"`를 올려 클라이언트 모듈 graph를 넓히지 않는다.
- server-only secret/resource 코드를 클라이언트 graph로 넘기지 않는다.
- markdown/syntax transform/data shaping 등 상호작용이 필요 없는 무거운 작업은 서버에서 처리 가능한지 먼저 본다.
- 동일 데이터를 서버와 클라이언트에서 이유 없이 이중 fetch하지 않는다.

Client JS가 성능 병목이면 의존성을 임의 교체하기 전에 번들 근거를 확보한다.

## 번들 분석과 패키지 최적화

Next.js가 제공하는 현재 버전의 번들 분석기를 우선 사용한다.

```text
번들 size 문제
→ route/client 번들 분석
→ 큰 dependency/import path 확인
→ 클라이언트 경계 축소
→ lazy loading / package import 최적화 검토
→ 필요할 때만 의존성 교체
```

### `optimizePackageImports`

export 수가 매우 많은 package가 실제 import/build 병목일 때 검토한다.

- 프로젝트/Next 버전 지원 확인
- 임의 package 전체를 목록에 추가하지 않는다.
- 기존 direct import/tree shaking이 충분하면 변경하지 않는다.

### `serverExternalPackages`

서버 의존성을 Next 서버 bundling에서 제외해야 하는 compatibility/native/cold-start 근거가 있을 때만 사용한다.

성능 옵션처럼 무조건 추가하지 않는다.

## 지연 로딩과 동적 가져오기

Server Components는 프레임워크가 코드 splitting하므로 Client Component/브라우저 전용 무거운 의존성을 중심으로 lazy loading을 검토한다.

```text
사용자 interaction 후 필요한 Client Component
→ next/dynamic 또는 React.lazy 후보

초기 route에 필요 없는 heavy browser library
→ dynamic import 후보
```

- `ssr: false`는 Client Component 경계에서만 사용한다.
- Server Component를 dynamic import했다고 서버 execution 자체가 일반 클라이언트 lazy chunk처럼 늦춰진다고 가정하지 않는다.
- critical above-the-fold UI를 단순 번들 크기 때문에 과도하게 필요할 때 불러오기하지 않는다.
- lazy 경계 추가 후 loading UX와 layout shift를 확인한다.

## 화면 전환·미리 가져오기·스트리밍

화면 전환 최적화는 실제 Router/version과 route 특성을 기준으로 한다.

기본 확인:

- `loading.tsx` / Suspense 경계
- shared layout/static shell
- `<Link>` prefetch 동작
- dynamic segment/data latency
- back/forward 상태 기대

### Next.js 16.3 이상 즉시 화면 전환

현재 프로젝트가 Cache Components 기반이고 해당 버전을 사용할 때 partial/instant 화면 전환 최적화를 검토할 수 있다.

- existing 캐시 모델을 먼저 확인한다.
- static/cached shell과 dynamic content의 경계를 명확히 한다.
- per-link `prefetch` 정책을 network/data 특성에 맞게 조정한다.
- 모든 route에 aggressive prefetch를 자동 활성화하지 않는다.
- 화면 전환 성능은 실제 warm/cold 캐시 조건을 구분해 검증한다.

실험적 prefetch/chunk 옵션은 공식 stable default보다 우선하지 않는다.

## 데이터 조회와 순차 요청 지연

```text
독립 요청
→ 병렬 실행 가능성 검토

선행 결과가 필요한 요청
→ 의존성 waterfall 허용

서버 전용 데이터
→ 서버 경계 우선

상호작용용 클라이언트 캐시
→ 기존 클라이언트 데이터 계층 사용
```

- 순차 `await`가 실제 의존성이 아닌데 waterfall을 만드는지 확인한다.
- 같은 resource를 여러 계층에서 중복 호출하지 않는다.
- Suspense/streaming은 데이터 의존성과 UX에 맞게 배치한다.

## 캐시·재검증·캐시 컴포넌트

캐시는 성능 옵션이면서 freshness 계약다.

- 현재 `fetch` 캐시, `use cache`, `cacheLife`, `cacheTag`, route 렌더링 mode를 확인한다.
- Cache Components는 프로젝트가 이미 사용하거나 명시 마이그레이션 작업일 때 적용한다.
- 변경 후 stale 범위에 맞춰 가장 좁은 invalidation을 사용한다.
- `revalidatePath`, `revalidateTag`, `updateTag`는 version/current 계약을 확인한다.
- 전체 route/cache 무효화를 편의상 반복하지 않는다.
- dynamic/user-specific 데이터를 장기 캐시하는 오류를 만들지 않는다.

## 데이터 변경·서버 액션·라우트 핸들러

Server Action은 기본 API 대체재로 강제하지 않는다.

사용 시:
- input 검증
- authentication/authorization
- narrow revalidation/redirect/error handling
- secret/internal 오류 비노출

Route Handler/API 계약이 생기면 `dev-api-spec` 적용 여부를 확인한다.

기존 백엔드가 소유한 업무 로직을 Next 서버 계층에 중복 구현하지 않는다.

## 이미지 최적화

이미지 성능은 Core Web Vitals와 클라이언트 bandwidth에 직접 영향을 줄 수 있으므로 기존 asset 패턴을 먼저 본다.

`next/image` 사용 시:
- 실제 layout에 맞는 width/height 또는 `fill` 계약 유지
- responsive/fill 이미지에는 실제 viewport layout을 반영한 `sizes` 검토
- `sizes` 누락으로 과도하게 큰 image candidate가 내려가지 않는지 확인
- LCP 이미지만 preload/eager/fetch priority를 검토
- 모든 이미지 preload 금지
- Next 16에서는 legacy `priority` 사용 여부와 현재 권장 API를 버전 기준으로 확인
- 원격 image config/security 경계 유지

이미지 품질/format config를 관련 없는 기능에서 일괄 변경하지 않는다.

## 글꼴 최적화

`next/font` 또는 프로젝트 font 전략을 우선한다.

- 실제 사용하는 font family/weight/style만 로드한다.
- 필요한 subset만 preload한다.
- 여러 weight/font를 편의상 모두 preload하지 않는다.
- layout shift와 대체 처리 동작을 확인한다.

기존 design system font를 성능 이유만으로 임의 교체하지 않는다.

## 외부 스크립트 최적화

`next/script` 또는 기존 스크립트 loader 계약을 확인한다.

```text
critical interaction 전 필요
→ 기존 before/afterInteractive 근거 확인

초기 화면과 무관한 analytics/widget
→ lazyOnload 후보
```

- third-party 스크립트를 일반 `<script>`로 되돌려 최적화를 잃지 않는다.
- `worker` 전략은 현재 Router/version의 stable 지원 여부를 확인한다.
- App Router에서 지원되지 않는/experimental 스크립트 전략을 운영 환경 기본으로 쓰지 않는다.

## React Compiler 연동

React Compiler 성능 정책은 `dev-frontend-feature`를 따른다.

Next.js 측에서는:
- `reactCompiler` 설정 및 Next/framework 지원 확인
- Compiler가 빌드 time에 미치는 영향도 측정
- existing manual 메모이제이션을 무조건 제거하지 않음
- Compiler 도입을 관련 없는 Next 기능과 묶지 않음

Next/Turbopack의 실험적 Rust React Compiler는 stable 운영 환경 default로 취급하지 않는다.

## Turbopack 개발 및 빌드 성능

Next 16+에서 Turbopack이 현재 프로젝트 default인지 확인한다.

- 기존 webpack-specific plugin/loader 호환성을 무시하고 강제 전환하지 않는다.
- dev startup/Fast Refresh/build 성능은 실제 command로 비교한다.
- filesystem 캐시가 활성화된 버전에서는 캐시 directory 영속성이 실제 환경에서 유지되는지 확인한다.

### CI `.next/cache`

CI가 ephemeral이면 `.next/cache`를 적절히 persist/restore할 수 있는지 확인한다.

- 캐시 key는 lockfile/config/source 변화 정책과 맞춘다.
- stale 산출물 정확성보다 캐시 hit를 우선하지 않는다.
- 이미 CI/platform이 Next 캐시를 관리하면 중복 계층을 만들지 않는다.

### 실험적 Turbopack 옵션

다음은 measured diagnostic/migration 작업에서만 검토한다.

```text
Turbopack 메모리 해제
실험적 chunking
Rust React Compiler
prefetch-related 실험적 switches
```

공식 stable default보다 먼저 운영 환경에 적용하지 않는다.

## 메모리 분석

build/dev OOM 또는 높은 메모리가 실제 문제일 때만 진단한다.

순서:

```text
큰 의존성 / 클라이언트 번들 확인
→ 번들 분석기
→ Next 메모리 diagnostics
→ Node 힙 분석 결과 필요 여부
→ 실험적 메모리 옵션 검토
```

Next가 제공하는 `--experimental-debug-memory-usage` 또는 현재 버전의 메모리 diagnostic을 사용할 수 있다.

메모리 문제 없이 실험적 eviction을 미리 활성화하지 않는다.

## 프록시와 미들웨어

- 현재 버전의 `proxy` / `middleware` 계약을 확인한다.
- broad matcher로 모든 요청에 불필요한 서버 work를 추가하지 않는다.
- auth/authz는 Proxy 하나에만 의존하지 않는다.
- redirect/rewrite/header 변경이 cache/navigation에 주는 영향도 검토한다.

## 환경변수와 비밀 정보

- public/server env 경계를 유지한다.
- secret을 Client Component props/client 번들에 전달하지 않는다.
- build-time/runtime env 차이를 실제 배포 기준으로 확인한다.

## 중점 검토 사항

```text
version/router 추측
운영 환경 성능을 dev mode로 측정
불필요한 use 클라이언트 확장
큰 의존성이 클라이언트 번들에 유입
번들 근거 없는 의존성 rewrite
lazy loading이 critical UI를 지연
ssr:false를 Server Component에서 오용
server/client 중복 fetch 또는 불필요한 waterfall
과도한 prefetch / 캐시 invalidation
현재 버전과 다른 cache/navigation API
responsive image의 sizes 누락
모든 image/font preload
외부 스크립트 즉시 로딩
CI .next/cache 미보존 또는 stale 캐시 오용
실험적 Turbopack 옵션의 운영 환경 기본화
React Compiler/Rust 컴파일러 상태 혼동
메모리 근거 없는 eviction tuning
```

## 검증 및 성능 근거

기존 프로젝트 스크립트를 우선한다.

```text
typecheck/lint
affected unit/component test
route/page/integration test
필요 시 e2e
next build / project build
```

성능 변경이면 가능한 범위에서 다음을 남긴다.

```text
Next.js / React version
라우터 방식
Bundler: Turbopack | webpack
React Compiler 동작 방식
Production route/interaction measured
Web Vitals / Lighthouse 근거
클라이언트 번들 분석 결과 / before-after
Build duration / dev startup (해당 시)
.next/cache 영속성
Navigation/prefetch/cache 모델
Image/font/script decision
Memory 근거 (해당 시)
Experimental options: none | list + reason
남은 위험
```

routing/cache/navigation/bundle/client-boundary 변경은 정적 검사만으로 완료 판단하지 않는다.

## 작업 인계

```text
스킬: dev-nextjs-feature
Detected Next.js / React version lane
Router / Bundler / Compiler mode
Server/Client 경계
Bundle/Lazy-loading decision
Data fetching / waterfall decision
Cache/Revalidation 모델
Navigation/Prefetch 전략
Image/Font/Script decision
Build/CI 캐시 decision
Memory/Turbopack tuning
Security/Auth 경계
Verification / 성능 근거
```
