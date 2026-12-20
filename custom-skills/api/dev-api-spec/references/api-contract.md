# API 계약 검증

서버와 클라이언트의 계약을 함께 변경할 때 사용한다. `dev-api-spec`의 방식과 승인 상태를 먼저 확인하고 계약을 판단할 자료의 우선순위를 정한다.

## 판단 기준

### DESIGN_FIRST

`API Spec Status: APPROVED`인 Markdown이 있으면 이 문서를 최우선 구현 기준으로 삼는다.

```text
APPROVED Markdown API 명세
→ OpenAPI/shared 스키마 (프로젝트가 이미 표준으로 사용하는 경우)
→ 백엔드 DTO / Controller
→ 프론트엔드 API 클라이언트 / types
```

애플리케이션 소스나 프론트엔드가 승인 Markdown과 다르면 문서를 소스에 맞춰 조용히 바꾸지 않는다.

```text
API_SPEC_MISMATCH
```

으로 보고하고, 의미 있는 계약 변경이 필요하면 Requirement Delta + API 명세 재승인 대상으로 올린다.

### SOURCE_SYNC

기존 API의 역문서화에서는 현재 애플리케이션 소스가 현행 동작을 설명하는 Markdown 초안의 기준이다.

```text
애플리케이션 소스
→ Markdown DRAFT (Documentation 소스: APPLICATION_SOURCE)
→ OpenAPI/Postman
```

SOURCE_SYNC 결과를 자동 `APPROVED`로 승격하지 않는다.

### 명세 없음

승인 Markdown이 없고 SOURCE_SYNC도 아닌 기존 프로젝트에서는 실제 계약 소스를 찾는다.

가능한 형태:

```text
OpenAPI generated client/schema
백엔드 DTO + documented 계약
shared schema/package
hand-written API client/types
기타 project-specific 소스
```

스킬이 임의로 OpenAPI나 코드 generation을 도입하지 않는다.

## Audit 분류

`dev-api-spec` AUDIT/SOURCE_SYNC 결과가 있으면 다음 분류를 그대로 사용한다.

```text
IN_SYNC
SOURCE_ONLY
SPEC_ONLY
CONTRACT_MISMATCH
```

- `SOURCE_ONLY`: 실제 API는 있으나 Markdown 명세가 없다. 변경 작업 범위 안이면 `dev-api-spec SOURCE_SYNC`로 DRAFT 문서화를 포함한다.
- `SPEC_ONLY`: 문서에는 있으나 실제 엔드포인트를 확인할 수 없다. 삭제로 단정하지 않고 호환성 위험으로 보고한다.
- `CONTRACT_MISMATCH`: 어느 쪽을 바꿀지 임의 결정하지 않는다.

## 확인 항목

```text
HTTP method/path
path/query/header
요청 본문
success status/body
common 응답 래퍼
오류 status/code/body
필드 명명 규칙
required/optional/nullability
date/time/timezone format
money/decimal representation
enum/code 값
paging/sorting 계약
auth/authz 요구사항
idempotency/compatibility note (해당 시)
```

백엔드와 프론트엔드에 같은 의미의 필드를 서로 다른 이름/nullable semantics로 조용히 만들지 않는다.

## 변경 순서

1. 작업의 `API Spec Mode`, `API Spec Status`, `API Spec Path`를 확인한다.
2. DESIGN_FIRST면 APPROVED Markdown을 먼저 읽고 구현 계약을 고정한다.
3. SOURCE_SYNC면 실제 Controller/route/DTO/error/auth를 bounded read해 현재 계약을 확정한다.
4. 백엔드 구현과 프론트엔드 type/client를 같은 의미 계약으로 맞춘다.
5. serialization/deserialization과 오류 경로를 검증한다.
6. SOURCE_ONLY 문서화가 작업에 포함되면 `dev-api-spec`으로 Markdown DRAFT를 생성한다.
7. OpenAPI/Postman 산출물이 필요하면 `dev-api-docs`를 추가 적용한다.

## 금지

- TypeScript `as`로 백엔드 mismatch 숨기기
- UI 내부 ad-hoc 매핑으로 공통 계약 drift 숨기기
- APPROVED Markdown을 실제 소스에 맞춰 자동 덮어쓰기
- 문서 생성을 이유로 API 의미 변경
- float precision이 위험한 money/decimal 계약을 근거 없이 변경
- API 계약 변경을 LOW risk로 자동 self-complete

## 검증과 인계

```text
API 명세 방식 / Status / Path
계약 기준
백엔드 계약
프론트엔드 Contract
Audit Result: IN_SYNC | SOURCE_ONLY | SPEC_ONLY | CONTRACT_MISMATCH
API 명세 Mismatch: true | false
의도적으로 달리 구현한 부분
Serialization/Error 검증
영향받는 테스트
Residual 호환성 risk
```
