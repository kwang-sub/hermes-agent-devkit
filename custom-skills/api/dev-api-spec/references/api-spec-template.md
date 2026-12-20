# <도메인> API

> 프로젝트 기존 API 문서 구조가 있으면 이 템플릿보다 기존 구조를 우선한다.

## 공통 메타데이터

| 항목 | 값 |
|---|---|
| Status | `DRAFT | APPROVED | DEPRECATED` |
| Documentation 소스 | `DESIGN | APPLICATION_SOURCE | MIGRATED_SPEC` |
| Domain | `<domain>` |
| Last Updated | `<YYYY-MM-DD>` |

---

## <사용 사례 또는 엔드포인트 이름>

### 기본 정보

| 항목 | 값 |
|---|---|
| Status | `DRAFT | APPROVED | DEPRECATED` |
| Documentation 소스 | `DESIGN | APPLICATION_SOURCE | MIGRATED_SPEC` |
| 사용 사례 | `<what this API does>` |
| Method | `<GET | POST | PUT | PATCH | DELETE>` |
| Path | `</api/...>` |
| 인증 | `<project policy | NONE>` |
| Authorization | `<rule | project common rule>` |

### 요청

#### 경로 매개변수

| Field | Type | Required | Nullable | Description |
|---|---|---:|---:|---|
| `<name>` | `<type>` | `Y/N` | `Y/N` | `<description>` |

#### 쿼리 매개변수

| Field | Type | Required | Nullable | Description |
|---|---|---:|---:|---|
| `<name>` | `<type>` | `Y/N` | `Y/N` | `<description>` |

#### 헤더

| Header | Required | Description |
|---|---:|---|
| `<name>` | `Y/N` | `<description>` |

#### 본문

| Field | Type | Required | Nullable | Description |
|---|---|---:|---:|---|
| `<name>` | `<type>` | `Y/N` | `Y/N` | `<description>` |

### 성공 응답

**HTTP `<status>`**

| Field | Type | Nullable | Description |
|---|---|---:|---|
| `<name>` | `<type>` | `Y/N` | `<description>` |

### 오류

| HTTP | Code | Condition |
|---:|---|---|
| `<status>` | `<ERROR_CODE>` | `<when it occurs>` |

### 계약 유의사항

- 공통 응답 형식: `<docs/api/README.md 또는 project-specific contract>`
- Money / Decimal: `<representation>`
- Date / Time / Timezone: `<representation>`
- Enum / Code: `<values or reference>`
- Paging / Sorting: `<rule or N/A>`
- 멱등성: `<rule or N/A>`
- Compatibility / Migration: `<note or N/A>`

### 소스 근거

`SOURCE_SYNC`에서만 필요한 범위로 기록한다.

```text
Controller / Route: <file#symbol>
Request DTO: <file#symbol | none>
Response DTO: <file#symbol | none>
Validation: <file#symbol | none>
Error / Handler: <file#symbol | none>
Auth / Security: <file#symbol | project common rule>
OpenAPI: <present | missing | mismatch>
```

소스에서 확정할 수 없는 내용은 추측하지 않고 `Unknown / Review Required`로 남긴다.
