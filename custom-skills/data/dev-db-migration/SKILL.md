---
name: dev-db-migration
description: 스키마 변경을 기존 Flyway·Liquibase 관례에 맞는 마이그레이션 파일로 작성하고 검증한다.
version: 0.3.2
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, database, physicalization, migration, flyway, liquibase, ddl, compatibility, work-unit]
    related_skills: [dev-project-pattern, dev-data-modeling, dev-db-schema, dev-spring-data]
    requires_tools: [terminal, skill_view]
---

# dev-db-migration

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 대상 객체와 변경 전 구조를 확인하고 마이그레이션 파일과의 차이를 기록한다. IDE 연결을 통한 DDL 적용은 하지 않는다.

DB physicalization / 마이그레이션 기능이다. `/opt/data/shared/references/development-contract.md`를 따른다. 현재 세션이 구현과 자체 검토를 수행하며 독립 Reviewer·Worker를 요구하지 않는다.

## 시작 조건과 권한
새 테이블 또는 의미 있는 스키마 변경은 합의된 논리 model/DBML, 업무 제약, 대상 DBMS/버전, 기존 마이그레이션 도구와 배포 순서가 필요하다. 기존 스키마의 작은 보정은 해당 근거를 재사용하고 불필요하게 새 DBML을 요구하지 않는다.

설계만 요청했거나 논리 모델이 미확정이면 마이그레이션 파일을 자동 작성하지 않는다. 구현까지 명시 요청한 경우 같은 세션에서 합의된 물리화로 진행할 수 있다. `Work Unit Class`, Kanban 작업, profile, 별도 Dispatch는 입력 조건이 아니다.

논리 의미를 변경해야 하면 영향과 변경안을 확인한 뒤 진행한다. 파일 작성·local/test 검증과 운영 DB 실제 적용은 별도 권한이다. Production은 프로젝트의 승인된 deployment/migration pipeline을 따른다.

## 검토
논리 ↔ 물리 매핑, naming/version/order, 하위 호환성, rollback/backfill, 검증 근거를 확인한다. 리뷰만 요청했으면 파일을 수정하지 않으며 수정 요청이 있으면 같은 세션에서 반영한다.

## 구현 단계 책임

```text
기존 마이그레이션 framework/convention 탐지
Target DBMS/version 확인
Logical → Physical 테이블 매핑
DBMS-specific 타입 / 식별자 generation
PK/FK/UNIQUE/NOT NULL/CHECK/default
Index
Backward 호환성 / backfill / 배포 order
Flyway 또는 Liquibase 마이그레이션 작성
project-controlled local/test/CI 마이그레이션 실행·검증
JPA @Table/@Column 등 영속성 매핑 영향 반영
```

## 마이그레이션 도구 선택

항상 기존 프로젝트 근거를 먼저 본다.

```text
Existing Flyway only    → Flyway 유지
Existing Liquibase only → Liquibase 유지
Flyway + Liquibase      → CONFLICT / BLOCK
기존 명시적 마이그레이션 관례 → 기존 관례 우선
아무 마이그레이션 프레임워크도 없는 신규/승인 프로젝트 → Flyway 기본
사용자가 Liquibase를 명시 → Liquibase
```

기존 마이그레이션 도구를 편의상 교체하지 않는다. 신규 프로젝트 기본값은 **Flyway**다.

먼저 bounded 보조 도구를 실행할 수 있다.

```bash
python3 /opt/custom-skills/data/dev-db-migration/scripts/migration_guard.py \
  --root "<module-or-project-root>" \
  --json
```

`MIGRATION_TOOL=conflict`이면 자동 진행하지 않는다.

## 물리명 규칙

프로젝트에 명시적 기존 물리 명명 관례가 있으면 그것을 우선한다. 신규 `DEVKIT_DEFAULT`는 다음이다.

```text
Physical Table = tbl_<subject_area>_<entity>
```

규칙:

1. `tbl_` prefix 필수.
2. `<subject_area>`는 DBA가 승인한 주제 영역만 사용한다.
3. 구현 단계가 주제 영역을 임의 생성·변경·축약하지 않는다.
4. lowercase snake_case를 사용한다.
5. 논리 테이블이 이미 `<subject_area>_` prefix를 갖는 legacy 형태라면 정확히 한 번만 제거한다.
6. `tbl_investment_investment_account` 같은 중복 prefix를 만들지 않는다.
7. `master`, `info`, `data`, `temp` 같은 모호한 suffix/prefix를 의미 없이 추가하지 않는다.

예:

```text
주제 영역: investment
Logical Table: account
→ tbl_investment_account

주제 영역: investment
Legacy Logical Table: investment_account
→ tbl_investment_account
```

보조 도구로 deterministic 매핑을 확인할 수 있다.

```bash
python3 /opt/custom-skills/data/dev-db-migration/scripts/migration_guard.py \
  --root "<root>" \
  --subject-area investment \
  --logical-table investment_account
```

## 물리 스키마 결정

구현 단계가 실제 물리 판단이 필요할 때 `skill_view("dev-db-schema")`를 로드한다.

```text
Approved 논리 intent
→ 주제 영역 / 물리 name
→ 프로젝트 관례
→ DBMS/version
→ 물리 타입 / key generation
→ constraints
→ access 패턴 / indexes
→ 호환성 / 마이그레이션 order
```

논리 DBML 자체를 물리 테이블 이름으로 재작성하는 것을 기본으로 하지 않는다. Logical DBML은 DBA 판단 기준으로 유지하고 마이그레이션이 물리 구현 소스다.

## Flyway 정책

### 기존 프로젝트

기존 Flyway 프로젝트가 이미 `V1`, `V1_1`, release-version 등 일관된 버전 관례를 사용하면 그 관례를 보존한다. 신규 default를 이유로 과거 마이그레이션을 rename/rewrite하지 않는다.

### 신규 프로젝트 기본값

기존 Flyway 버전 관례가 없는 경우 기본 format:

```text
V<yyyyMMddHHmmss>__<description>.sql
```

- timestamp는 **UTC** 기준이다.
- description은 lowercase snake_case 영어로 실제 DB 변경을 설명한다.
- 날짜만(`yyyyMMdd`) 사용하지 않는다.
- 마이그레이션 버전을 업무 주제영역 번호처럼 사용하지 않는다.

예:

```text
V20260916140615__create_investment_account.sql
V20260917101522__add_account_type.sql
V20260918142351__add_holding_account_fk.sql
```

새 버전 발급:

```bash
python3 /opt/custom-skills/data/dev-db-migration/scripts/migration_guard.py \
  --root "<root>" \
  --allocate-flyway-version
```

같은 worktree에 동일 second 버전이 있으면 보조 도구는 다음 비어 있는 UTC second를 사용한다. 서로 다른 branch/worktree 간 충돌은 merge/CI Gate에서 다시 확인한다.

### 버전별 마이그레이션 변경 금지

한 번 shared 환경 또는 운영 환경에 적용된 versioned 마이그레이션은 수정하지 않는다.

```text
기존 V...sql 수정 ❌
새 V...sql 추가 ✅
```

Flyway checksum mismatch를 파일 재작성으로 숨기지 않는다.

### 순서가 뒤바뀐 마이그레이션

`outOfOrder=true`를 자동 활성화하지 않는다.

장기 브랜치가 merge되면서 신규 마이그레이션 버전이 현재 deployed 버전보다 낮아졌다면:

```text
아직 shared 환경에 적용되지 않은 마이그레이션 → merge 전에 새 유효 버전으로 재발급 검토
이미 적용된 마이그레이션 → history/compatibility 근거를 보존하고 명시적 운영 결정 필요
```

`--deployed-version` 근거가 있으면 보조 도구로 ordering을 검사한다. deployed 버전 근거가 없으면 “검사했다”고 주장하지 않는다.

### 반복 실행 가능한 마이그레이션

`R__`는 프로젝트 관례와 대상 객체 성격에 따라 View/Function/Procedure처럼 정의 전체 재적용이 자연스러운 경우에 검토한다. Table/column/FK 같은 구조 변경을 Repeatable로 우회하지 않는다.

## Liquibase 정책

기존 Liquibase 프로젝트에서는 기존 master changelog와 XML/YAML/JSON/SQL format, include 구조, changeset id/author 관례를 유지한다.

```text
기존 changelog 구조 유지
새 changeset 추가
기존 적용 changeset 임의 수정 금지
rollback은 실제 데이터 복원이 안전할 때만 작성
```

Flyway 기본 정책을 이유로 Liquibase 프로젝트에 Flyway를 병행 추가하지 않는다.

## 호환성 및 배포 계획

위험 변경은 최소 다음을 검토한다.

```text
column/table drop 또는 rename
nullable → NOT NULL
type/precision 축소
UNIQUE/FK/CHECK 신규 적용
대량 데이터 채우기
대형 테이블 인덱스 생성
데이터 rewrite
enum/code 의미 변경
```

필요하면:

```text
Expand
→ old/new 애플리케이션 호환성
→ Backfill
→ Constraint/Index enforcement
→ Contract/Cleanup
```

모든 변경에 expand-contract를 기계적으로 적용하지 않는다.

## Spring과 JPA의 스키마 관리 책임

Flyway/Liquibase가 스키마 판단 기준인 환경에서는 Hibernate 스키마 변경을 함께 사용하지 않는다.

권장:

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: validate
```

기존 프로젝트 설정을 task 범위 밖에서 강제 변경하지 않지만 다음 충돌은 명시한다.

```text
migration-managed production + ddl-auto=create/update
Flyway + Liquibase 무계획 혼용
Flyway/Liquibase + schema.sql 이중 schema ownership
```

## 검증 기준

구현 단계는 가능한 범위에서 다음을 수행하고 자체 검토 단계는 그 근거와 실제 diff를 대조한다.

```text
1. 마이그레이션 tool/convention detection
2. 물리 테이블 매핑 확인
3. duplicate 마이그레이션 버전 확인
4. current deployed 버전 근거가 있으면 ordering 확인
5. Flyway: validate 또는 프로젝트 동등 검증
6. clean install 마이그레이션 test
7. current supported 스키마 → 대상 업그레이드 test
8. backfill row count / invariant
9. constraint violation case
10. post-migration application/JPA 매핑 test
```

`flyway clean`은 production/shared DB에 사용하지 않는다. 격리된 test schema/container에서만 프로젝트 정책에 따라 사용한다.

## 작업 인계

```text
Work Unit Class: MIGRATION
Work Unit Boundary: SINGLE_UNIT
Logical Model Status / DBML:
Migration Tool / Evidence:
Target DBMS / 버전:
주제 영역 → Physical Table Mapping:
Physical Schema Decisions:
Migration Files:
Flyway 버전 Policy:
배포 버전 근거:
호환 기간:
Backfill:
Lock/Rewrite Risk:
배포 순서:
Rollback/Roll-forward:
JPA Mapping Impact:
Verification:
의도적으로 달리 구현한 부분:
남은 위험:
```
