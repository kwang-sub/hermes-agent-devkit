---
name: dev-api-spec
description: 새 API의 Markdown 규격을 작성하거나 기존 구현에서 누락된 규격을 복원한다. 서버와 클라이언트의 API 계약도 대조한다.
version: 0.1.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: true
    tags: [dev, api, spec, markdown, design-first, source-sync, audit, legacy, contract]
    related_skills: [dev-api-docs, dev-project-pattern, dev-spring-feature, dev-frontend-feature]
    requires_tools: [terminal, skill_view]
---

# dev-api-spec

서버와 클라이언트의 계약을 대조할 때 [해당 지침](references/api-contract.md)을 먼저 확인한다.

API 구현 전후의 **사람이 읽고 Git diff로 검토할 수 있는 Markdown 계약**을 관리한다. 프레임워크에 종속되지 않으며 OpenAPI를 자동으로 판단 기준으로 승격하지 않는다.

기본 규격 위치는 프로젝트 기존 문서 구조를 우선하고, 기존 규칙이 없을 때만 `docs/api/README.md` + `docs/api/<domain>.md`를 사용한다.

## 작업 방식

작업 목적에 따라 정확히 하나를 선택한다.

```text
DESIGN_FIRST
SOURCE_SYNC
AUDIT
```

### DESIGN_FIRST

신규 API 또는 기존 API의 의미 있는 계약 변경에 사용한다.

```text
Requirement / 사용 사례
→ Markdown API 명세 DRAFT
→ [API 규격 승인]
→ APPROVED 스냅샷
→ 구현 단계가 저장소 Markdown으로 materialize/update
→ 백엔드 / 프론트엔드 구현
→ dev-api-spec 검증
→ dev-api-docs OpenAPI/Postman 정렬
```

`DESIGN_FIRST`에서 승인 전 명세는 구현 기준이 아니다. 승인된 Markdown 명세만 normative 계약다.

### SOURCE_SYNC

기존 프로젝트의 실제 API는 존재하지만 Markdown/OpenAPI가 없거나 불완전할 때 사용한다. **현재 애플리케이션 소스를 설명하는 역문서화 모드**다.

```text
Controller / Route
+ Request / Response DTO
+ Validation
+ Error / Exception Handler
+ Auth / Security
→ 현재 계약 추출
→ 기존 Markdown/OpenAPI와 비교
→ 누락 Markdown DRAFT 생성 또는 안전한 범위에서 갱신
```

순수 `SOURCE_SYNC`는 API 의미를 바꾸지 않으므로 별도 `[API 규격 승인]` Gate가 필요하지 않다. 승인된 Implementation Plan 안에서 바로 문서화할 수 있다.

자동 생성 결과는 반드시 다음처럼 descriptive 상태로 남긴다.

```text
Status: DRAFT
Documentation 소스: APPLICATION_SOURCE
```

동작 중인 소스라는 이유만으로 `APPROVED`로 자동 승격하지 않는다. 이후 Markdown을 normative 계약으로 채택하려면 별도의 API 규격 승인을 받는다.

### AUDIT

소스와 문서 상태를 변경하지 않고 차이만 조사한다.

```text
애플리케이션 소스 ↔ Markdown 명세 ↔ OpenAPI/Postman
```

기본 결과 분류:

```text
IN_SYNC
SOURCE_ONLY
SPEC_ONLY
CONTRACT_MISMATCH
```

- `SOURCE_ONLY`: 실제 API 존재, Markdown 명세 없음.
- `SPEC_ONLY`: Markdown에는 있으나 실제 API를 확인할 수 없음.
- `CONTRACT_MISMATCH`: 양쪽 모두 있으나 method/path/payload/error 등 계약이 다름.
- `IN_SYNC`: 확인 범위에서 의미 계약이 일치함.

## 방식 선택 규칙

```text
신규 엔드포인트                         → DESIGN_FIRST
method/path/request/response/error 의미 변경 → DESIGN_FIRST
기존 엔드포인트 문서 누락 보완              → SOURCE_SYNC
기존 프로젝트 API 현황/차이 조사           → AUDIT
```

API를 건드리는 기존 프로젝트 작업에서 대상 엔드포인트가 `SOURCE_ONLY`로 확인되면, 요구사항 범위를 넘지 않는 한 같은 작업에 bounded `SOURCE_SYNC` 문서화를 포함할 수 있다.

단순 annotation/description 정리처럼 실행 환경 계약을 바꾸지 않는 문서 보완을 `DESIGN_FIRST`로 과도하게 승격하지 않는다.

## Markdown 기준 문서

프로젝트 기존 관례가 없으면 다음 구조를 권장한다.

```text
docs/api/
├─ README.md
├─ account.md
├─ asset.md
├─ transaction.md
└─ <domain>.md
```

`README.md`에는 반복되는 공통 계약을 둔다.

```text
기본 경로
인증 / Authorization
공통 응답 형식
공통 오류
Pagination / Sorting
Date / Time / Timezone
Money / Decimal
명명 규칙
```

도메인 파일에는 엔드포인트별 계약을 둔다. 기본 template은 `references/api-spec-template.md`를 사용한다.

## Endpoint 필수 계약

Markdown 명세에는 해당되는 항목을 명시한다.

```text
Status: DRAFT | APPROVED | DEPRECATED
Documentation 소스: DESIGN | APPLICATION_SOURCE | MIGRATED_SPEC
사용 사례
HTTP 메서드 / Path
인증 / Authorization
Path / Query / Header
요청 본문
Success Status / Response
Error Status / Error Code / Condition
Required / Optional / Nullable
Enum / Code
Money / Decimal
Date / Time / Timezone
Paging / Sorting
멱등성
Compatibility / Migration note
```

프로젝트 공통 규칙으로 충분한 항목은 `docs/api/README.md`를 참조하고 엔드포인트마다 중복 복사하지 않는다.

## DESIGN_FIRST 승인 계약
새 API 계약을 설계할 때는 Markdown DRAFT로 method/path/request/response/error와 하위 호환성 영향을 먼저 설명한다. 사용자의 명시적 승인 없이 미확정 계약을 운영 환경 API 변경으로 확대하지 않는다. 요청 자체에 계약과 구현 범위가 이미 명확하면 그 요청을 승인 근거로 재사용하며 동일한 결정을 반복 확인하지 않는다.

승인된 내용은 프로젝트의 Markdown API 문서로 작성하거나 갱신한다. `API_SPEC_APPROVED=true`처럼 문서화한 확인 상태는 선택적 근거이며 Kanban body, 작업 metadata, 별도 `[API 규격 승인]` UI Gate를 요구하지 않는다. 이후 계약이 바뀌면 영향을 설명하고 새 범위를 확인한다.

## SOURCE_SYNC 역문서화 계약

먼저 실제 실행 환경 계약을 bounded 근거로 확정한다.

우선 확인 대상:

```text
Controller / route declaration
Request DTO / binding
Response DTO / serialization
Validation
Exception / ErrorCode / Handler
인증 / Authorization
closest tests
existing OpenAPI/Swagger 애너테이션 or 스키마
프론트엔드 client/type (작업 영향 범위일 때만)
```

저장소 전체를 자동으로 훑지 않는다.

```text
단일 API 작업        → 해당 엔드포인트와 직접 DTO/error/auth만
도메인 문서화 작업     → 해당 도메인 Controller/route 범위
전체 API 감사 요청     → 명시적 AUDIT full 범위
```

`SOURCE_ONLY` 엔드포인트는 기본적으로 해당 도메인 Markdown에 DRAFT를 생성한다. 기존 Markdown이 있으면 새 파일을 난립시키지 않고 기존 도메인 grouping을 따른다.

소스에서 확정할 수 없는 설명, business intent, 오류 condition은 추측하지 않고 `Unknown / Review Required`로 남긴다.

## Conflict 처리

### 승인된 명세와 애플리케이션 소스 비교

`DESIGN_FIRST`에서 승인된 Markdown과 소스가 다르면 소스에 맞춰 Markdown을 조용히 덮어쓰지 않는다.

```text
API_SPEC_MISMATCH
명세: <approved contract>
Implementation: <observed contract>
```

구현 중 새로운 계약 변경이 필요하면 Requirement Delta + API 명세 재승인 대상으로 올린다.

### SOURCE_SYNC 초안과 애플리케이션 소스 비교

`Documentation Source: APPLICATION_SOURCE`인 DRAFT는 현재 구현을 설명하는 문서이므로 애플리케이션 소스가 우선한다. 문서는 소스와 동일하게 갱신할 수 있지만 `APPROVED`로 자동 변경하지 않는다.

### OpenAPI와 불일치

OpenAPI가 존재해도 자동으로 어느 쪽이 정답이라고 가정하지 않는다.

```text
APPROVED Markdown 존재 → Markdown과 소스를 먼저 대조
SOURCE_SYNC DRAFT       → 애플리케이션 소스 우선
승인 상태 불명확         → CONTRACT_MISMATCH로 보고
```

## 서버와 클라이언트의 계약 검증

서버와 클라이언트가 함께 바뀌면 `references/api-contract.md`에 따라 계약을 검증한다.

DESIGN_FIRST 우선순위:

```text
APPROVED Markdown API 명세
→ 백엔드 DTO / Controller
→ 프론트엔드 타입 / API 클라이언트
→ OpenAPI / Postman
```

SOURCE_SYNC에서는 애플리케이션 소스가 descriptive Markdown의 기준이다.

## dev-api-docs 연결

OpenAPI/Swagger/Postman 산출물은 `dev-api-docs`가 담당한다.

`APPROVED` Markdown이 존재하면 `dev-api-docs`는 먼저 소스와 일치하는지 확인한다. mismatch를 발견하면 현재 소스 기준으로 문서를 조용히 생성하지 않고 `API_SPEC_MISMATCH`를 보고한다.

## 금지

- SOURCE_SYNC 결과 자동 `APPROVED`
- Markdown 부재를 이유로 실행 환경 API 의미 변경
- OpenAPI YAML을 프로젝트 합의 없이 표준 소스로 강제
- Controller/DTO 이름만 보고 business 의미 추측
- 전체 저장소 Controller를 매 작업마다 자동 scan
- money/decimal/date/nullability를 근거 없이 추정
- APPROVED 명세 mismatch를 ad-hoc mapper나 TypeScript cast로 숨기기

## 검증과 인계

```text
스킬: dev-api-spec
API 명세 방식: DESIGN_FIRST | SOURCE_SYNC | AUDIT
API 명세 Gate: REQUIRED | NOT_REQUIRED
API 명세 Status: APPROVED | DRAFT | NOT_REQUIRED
API 명세 경로
API 명세 출처
검사한 엔드포인트
Audit Result: IN_SYNC | SOURCE_ONLY | SPEC_ONLY | CONTRACT_MISMATCH
Markdown Added / Updated
계약 불일치 항목
OpenAPI/Postman State
남은 미확인 사항
```
