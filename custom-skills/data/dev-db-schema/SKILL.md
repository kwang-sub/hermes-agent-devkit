---
name: dev-db-schema
description: 합의된 논리 모델을 테이블·컬럼·타입·키·제약·인덱스로 구체화한다.
version: 0.3.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, database, physical-schema, constraint, index, datatype, naming]
    related_skills: [dev-project-pattern, dev-data-modeling, dev-db-migration]
    requires_tools: [terminal]
---

# dev-db-schema

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 기존 테이블의 컬럼, 타입, 제약, 인덱스를 확인한 뒤 현행 구조와 설계안을 구분한다. 기존 구조 조회만 요청한 경우에는 신규 설계 승인이 필요하지 않다.

`dev-data-modeling`에서 **APPROVED**된 논리 의미를 구현 단계 마이그레이션 단계가 관계형/물리 스키마로 구체화할 때 사용하는 support 기능이다. DBA 논리 modeling 기능이 아니다.

## 역할 범위

입력:

```text
승인된 주제 영역 매핑
Approved 논리 tables / relationships
업무 제약
Target DBMS/version 근거
Existing 프로젝트 naming/schema 관례
```

출력:

```text
Physical table/column 명명
물리 식별자 생성
PK/FK/UNIQUE/NOT NULL/CHECK/default
DBMS별 데이터 타입
인덱스 설계
Migration 구현 decision 근거
```

주제 영역을 임의로 추가·변경하지 않는다. 실제 migration/changelog 생성과 실행 순서는 구현 단계 `dev-db-migration`이 담당한다.

## 판단 순서

```text
Approved 논리 intent + 주제 영역
→ existing 프로젝트 스키마 관례
→ 명명 / 식별자 / audit 관례 소스
→ integrity constraints
→ 논리 type/precision/nullability
→ access pattern/index intent
→ detected DBMS/version
→ vendor-specific 물리 매핑
```

## 검토 대상

```text
PK / candidate key
FK + cascade 동작
UNIQUE
NOT NULL
CHECK / default
numeric precision/scale
text length/unicode/collation
Date/Time/Timezone
식별자 role / generation
internal / public / external 식별자 경계
audit columns / actor semantics
논리 삭제 방식
인덱스 key/order/include/partial/function 등 공급자 옵션
```

## 프로젝트 관례의 근거

식별자·명명·audit·soft delete는 `/opt/data/shared/references/data-design-rules.md`의 근거 우선순위를 따른다.

```text
Data Naming 소스: PROJECT_EXISTING | PROJECT_INFERRED | DEVKIT_DEFAULT
```

기존 schema/migration/DDL/JPA 매핑에 일관된 물리 규칙이 있으면 기존 규칙이 우선이다. `DEVKIT_DEFAULT`는 신규 물리 스키마에만 적용한다.

### DEVKIT_DEFAULT 물리명

```text
Logical Table → lowercase snake_case entity/local name
Physical Table → tbl_<subject_area>_<entity>
Column → snake_case
Internal PK → id
Internal FK → <referenced_entity>_id
Public ID → public_id      # 필요할 때만
External ID → external_id # 실제 외부 시스템 요구가 있을 때만
```

예:

```text
주제 영역: investment
Logical Table: account
Physical Table: tbl_investment_account
```

기존 논리 테이블이 `investment_account`처럼 주제 영역 prefix를 이미 포함하면 정확히 한 번만 제거해서 `tbl_investment_account`로 만들고 `tbl_investment_investment_account`를 만들지 않는다.

물리 테이블명은 lowercase snake_case이며 `tbl_` prefix와 승인 주제 영역을 반드시 포함한다. 임의 약어(`inv`, `mkt`)를 생성하지 않는다.

Java/JPA 명명은 다음을 기본으로 한다.

```text
Entity → PascalCase
Field → camelCase
@Table → resolved 물리 테이블 name
```

## 식별자 전략

- Internal PK는 application/database-owned identity다.
- 단일 primary DB와 높은 FK/JOIN 밀도에서는 BIGINT + 대상 DBMS의 identity/sequence 계열을 우선 검토할 수 있다.
- 분산/DB INSERT 전 ID 생성/global uniqueness 요구가 실제로 있으면 UUID를 검토한다.
- 신규 UUID에서 시간 정렬성과 인덱스 locality가 중요하면 UUIDv7을 우선 검토하되 runtime/DBMS/project 지원 근거를 확인한다.
- `public_id`는 외부 API/URL/Event 식별자가 실제로 필요한 Entity에만 추가한다.
- Dual ID는 `id`를 내부 PK, `public_id`를 UNIQUE 외부 식별자로 분리한다.
- 내부 FK/JOIN은 특별한 근거가 없으면 internal PK를 참조한다.

## 감사 정보 규칙

기존 관례가 없는 신규 변경 가능한 business 테이블의 대체 처리는 다음이다.

```text
created_at
created_by
updated_at
updated_by
```

시간은 논리적으로 UTC Instant를 표현하고 실제 temporal 타입은 대상 DBMS/version과 프로젝트 관례로 매핑한다. Append-only History/Ledger처럼 update audit가 의미 없는 테이블에는 기계적으로 추가하지 않는다.

## 논리 삭제

Soft Delete는 lifecycle/use case가 요구할 때만 적용한다.

기존 관례가 없는 신규 모델의 대체 처리:

```text
deleted_at
deleted_by
```

`is_deleted`는 기존 프로젝트 관례이나 명확한 요구가 있을 때만 허용한다. 업무상 종료/해지/만기/유효기간 종료는 Soft Delete와 분리한다.

## 원칙

- nullable은 편의가 아니라 데이터 의미다.
- default가 과거 row와 신규 row에 같은 의미인지 확인한다.
- FK cascade는 생명주기 관리 책임이 분명할 때만 사용한다.
- 인덱스는 모든 FK/검색 컬럼에 기계적으로 추가하지 않고 query/selectivity/write 패턴을 본다.
- monetary/quantity 값은 precision/scale과 rounding 책임을 명시한다.
- vendor-specific type/index 선택은 대상 DBMS/version 근거를 요구한다.
- 신규 대체 처리 관례는 기존 스키마를 자동 rename하기 위한 기준이 아니다.

## 작업 인계

```text
Schema Decisions:
- 주제 영역 / Physical Table Mapping:
- Data Naming 소스:
- Keys / Identifier Strategy:
- Audit / Soft Delete:
- Constraints:
- Types/Precision:
- Indexes:
- Vendor-specific Mapping:
- Integrity Risks:
```
