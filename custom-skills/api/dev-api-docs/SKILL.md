---
name: dev-api-docs
description: 합의된 규격과 실제 코드를 기준으로 OpenAPI/Swagger 문서와 Postman 컬렉션을 갱신한다.
version: 0.3.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: true
    tags: [dev, coder, api, docs, openapi, swagger, postman, springdoc, spec]
    related_skills: [dev-api-spec, dev-spring-feature]
    requires_tools: [terminal, skill_view]
---

# dev-api-docs

API 문서화 전용 스킬이다. Spring 전용이 아니며 OpenAPI, Postman, 또는 둘 다를 지원한다.

## 작업 방식

작업이 명확히 지정하면 그대로 사용한다.

```text
OPENAPI
POSTMAN
BOTH
```

지정이 없고 기존 프로젝트에 한 방식만 존재하면 기존 방식을 우선한다. 새 문서 체계나 의존성 도입이 필요한 경우 합의된 직접 개발 결정사항으로 올린다.

## API 명세 연동

먼저 작업의 `API Spec Mode`, `API Spec Status`, `API Spec Path`를 확인한다.

### DESIGN_FIRST

`API Spec Status: APPROVED`이면 다음 순서를 사용한다.

```text
APPROVED Markdown API 명세
↕ 계약 check
애플리케이션 소스
→ OpenAPI / Postman
```

승인 Markdown과 소스가 다르면 현재 소스 기준으로 문서를 조용히 생성하지 않는다.

```text
API_SPEC_MISMATCH
```

를 보고하고 Requirement Delta + API 명세 재승인 대상으로 올린다.

### SOURCE_SYNC

기존 API 역문서화에서는 애플리케이션 소스가 현재 구현을 설명하는 문서의 기준이다.

```text
애플리케이션 소스
→ Markdown DRAFT
  Documentation 소스: APPLICATION_SOURCE
→ OpenAPI / Postman
```

SOURCE_SYNC Markdown DRAFT를 자동 APPROVED로 승격하지 않는다.

### AUDIT

AUDIT 작업에서는 기본적으로 산출물을 수정하지 않고 소스 ↔ Markdown ↔ OpenAPI/Postman 차이를 보고한다.

## 참고 자료 확인

문서 구현 전에 필요한 참조만 선택적으로 읽는다.

```text
Spring + OpenAPI/SpringDoc
→ skill_view("dev-api-docs", "references/spring-openapi-reference.md")

Postman
→ skill_view("dev-api-docs", "references/postman-reference.md")

BOTH
→ 두 참조 모두 로드
```

Reference는 외부 GitHub 저장소를 매번 조회하기 위한 것이 아니라, 합의된 패턴을 로컬에 고정해 반복 사용량과 네트워크 의존성을 줄이기 위한 것이다.

ErrorCode 기반 응답 예시가 실제 범위라면 `/opt/data/shared/references/samples/spring/README.md`, `ADAPTATION.md`, `openapi.md` 및 필요한 코드만 읽는다. 기존 프로젝트 구성·응답 래퍼·OpenAPI 확장이 샘플보다 우선한다. Kotlin은 한 구현 예시이며 Java/Python 등에서는 해당 언어·문서화 프레임워크의 기존 확장 지점에 맞게 책임을 옮긴다. SpringDoc이나 샘플 의존성을 다른 환경에 강제하지 않는다.

실제 읽은 샘플 경로, 재사용할 기존 설정, 언어별 차이와 이유, 생성 문서 검증을 기존 계획에 기록한다. 전체 샘플을 자동 복사하거나 기존 API 응답을 샘플에 맞춰 바꾸지 않는다.

## 공통 실행 순서

1. API 명세 Mode/Status/Path를 확인한다.
2. APPROVED Markdown API 명세가 있으면 먼저 읽는다.
3. 실제 Controller/route/request/response/error/auth 계약을 소스에서 확인한다.
4. Markdown과 소스가 normative 계약 기준으로 일치하는지 확인한다.
5. 기존 API 문서 산출물과 grouping/naming/environment 구조를 확인한다.
6. 필요한 로컬 참조를 로드한다.
7. OpenAPI/Postman이 승인 명세와 실제 소스 계약 모두에 맞도록 생성/수정한다.
8. 프로젝트의 공통 응답 규격과 공통 Error 계약을 문서 Schema/Example에 반영한다.
9. 문서 때문에 운영 환경 API 계약을 임의 변경하지 않는다.
10. 가능한 schema/collection 검증과 compile/test를 수행한다.

## Spring OpenAPI 참고 자료

Spring/Spring Boot + SpringDoc에서는 `references/spring-openapi-reference.md`를 기본 참조로 사용한다.

사용자가 지정한 `kwang-sub/level-up-backend-gpt`의 코드를 일반화한 로컬 샘플을 사용한다. 원본 고정 커밋·업무명 제거·안전성 보완은 `/opt/data/shared/references/samples/spring/SOURCE.md`에 기록돼 있다. 원문과 샘플을 동일 코드로 취급하지 않는다.

핵심 패턴:

```text
@Tag(name, description)
@Operation(summary, description)
API별 오류 코드 애너테이션
GroupedOpenApi 기반 API 그룹화
OperationCustomizer 기반 오류 응답 예시 생성
실제 인증 방식에 맞는 SecurityScheme
```

예시의 `ResponseEntity<DTO>` 자체를 공통 응답 규격으로 간주하지 않는다. 대상 프로젝트에 공통 응답 래퍼가 있으면 그 래퍼의 스키마를 우선한다.

### Spring OpenAPI 적용 규칙

- 기존 springdoc config/annotation/customizer가 있으면 재사용한다.
- Controller 애너테이션 스타일과 API group 명명은 프로젝트 기존 관례를 따른다.
- API별 예상 ErrorCode를 실제 throw/handler flow와 대조한다.
- APPROVED Markdown이 있으면 method/path/request/response/error/auth/nullability가 일치하는지 먼저 확인한다.
- request/response 필드 description/example 애너테이션은 기존 DTO 문서화 패턴을 따른다.
- 새 `SwaggerConfig`, custom 애너테이션, 의존성을 편의상 중복 생성하지 않는다.
- SpringDoc이 없는 프로젝트에 신규 의존성을 추가해야 하면 자동 추가하지 않는다.
- 기존 description/headers/links/schema/examples와 응답 `$ref`를 보존한다. 다른 응답 계약에 sample 예시를 억지로 붙이지 않는다.
- `example`과 `examples`의 충돌, HTTP 상태·코드 중복, 반복 생성의 idempotence를 확인한다. 실제 생성 문서로 검증한다.

## Postman

Postman 작업은 `references/postman-reference.md`를 사용한다.

Postman Collection은 실제 API 계약과 동일하게 구성하고, APPROVED Markdown 명세가 있으면 그 의미 계약과도 일치해야 한다.

권장 구조는 프로젝트 기존 grouping을 우선하고 없으면 API/domain 단위 folder를 사용한다.

```text
Collection
├─ Auth
├─ <Domain A>
│  ├─ Create
│  ├─ Get
│  └─ Update
└─ Environment variables
```

가능하면 다음 변수를 재사용 가능한 환경 값으로 둔다.

```text
baseUrl
accessToken / auth token
필요한 경우에만 프로젝트별 식별자 사용
```

각 요청에는 필요에 따라 다음을 반영한다.

```text
HTTP 메서드 / path
query/path parameters
headers/auth
요청 본문 예시
성공 응답 예시
알려진 오류 응답 예시
```

secret/token 실제 값을 컬렉션에 기록하지 않는다.

## BOTH 방식

OpenAPI와 Postman을 동시에 만들 때 두 문서가 별도 판단 기준으로 divergence하지 않게 한다.

```text
APPROVED Markdown API 명세 (있을 때)
              ↕
애플리케이션 소스 Contract
    ├─ OpenAPI
    └─ Postman
```

## 검증 및 근거

```text
스킬: dev-api-docs
방식: OPENAPI | POSTMAN | BOTH
API 명세 방식 / Status / Path
프레임워크 / API documentation stack
확인한 참조 자료
관례를 확인한 자료
Response/Error Contract Used
Artifacts Added / Updated
Validation / Compile / Tests
계약 불일치 항목
API 명세 Mismatch: true | false
남은 위험
```
