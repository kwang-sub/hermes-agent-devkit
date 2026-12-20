# 데이터 작업 선택 기준

데이터 영향 범위의 표준 실행 환경 entry다. 논리 설계와 물리화의 책임·승인 범위를 구분하되 같은 DevKit 세션에서 이어서 진행할 수 있다. 별도 작업·프로필을 요구하지 않는다.

공통 Foundation:

```text
/opt/data/shared/references/coding-rules.md
/opt/data/shared/references/implementation-decision-rules.md
/opt/data/shared/references/project-pattern-rules.md
/opt/data/shared/references/data-design-rules.md
/opt/data/shared/references/development-contract.md
```

## 책임 분리

### 데이터베이스 논리 설계 단계

```text
주제 영역 정의
Logical Entity / Table 구성
책임 / 관리 책임 / 생명주기
relationship / cardinality
Current / History / Snapshot / Derived
업무 불변식
표준 논리 DBML
```

DBA 논리 phase에서는 다음을 생성하지 않는다.

```text
tbl_* 물리 테이블 name
vendor-specific DDL/type/index
Flyway/Liquibase 마이그레이션
JPA 물리 매핑
실제 DB 스키마 변경
```

### 구현 단계 물리 phase

승인된 논리 모델의 물리화가 사용자 요청 범위에 포함되면 `dev-db-migration`을 사용한다. 설계만 요청한 경우 파일/DB 변경으로 자동 확대하지 않는다.

```text
Target DBMS/version 확인
기존 마이그레이션 tool/convention 탐지
Physical table/type/constraint/index 결정
Flyway 또는 Liquibase 마이그레이션 작성
project-controlled local/test/CI 마이그레이션 검증
JPA 물리 매핑 영향 반영
```

`dev-db-schema`와 `dev-db-migration`은 같은 세션이 필요한 시점에 선택하는 데이터 스킬이다. 스킬을 읽었다는 사실이 실제 DB 변경 권한을 뜻하지 않는다.

## 설계와 물리화 경계
논리 모델링 요청에서는 주제 영역, 책임, cardinality, 관리 책임, DBML과 검증 근거를 정리한다. 물리 테이블명·공급자 DDL·ORM 매핑·마이그레이션 파일을 자동으로 생성하지 않는다.

사용자가 구현까지 명시적으로 요청했다면 승인된 논리 모델을 기준으로 물리화와 마이그레이션 파일 작성·프로젝트 통제 테스트를 같은 세션에서 진행할 수 있다. 새로운 Kanban 카드나 별도 승인 상태 머신은 필요하지 않다. 실제 운영 DB 적용은 별도 배포/마이그레이션 권한을 따른다.

논리 의미 변경이 드러나면 차이와 영향을 설명하고 합의 범위를 다시 확인한다. 현재 단계와 다음 행동은 간단히 기록하며 DONE 상태나 Worker 인계로 판단하지 않는다.

## 작업 분류

```text
MODEL_CHANGE  - Subject Area/table relation/ownership/lifecycle/cardinality 논리 설계
SCHEMA_CHANGE - 스키마 변경 영향과 논리 의미 변경 여부 확인
QUERY_ONLY    - SQL/relational query 작성·수정·검토
MIGRATION     - 합의된 logical/schema intent를 마이그레이션 파일과 통제된 테스트로 검증
PERFORMANCE   - execution plan/index/query shape/locking/cardinality 분석
```

승인된 기존 스키마에서 단순 JPA Repository/QueryDSL 구현만 바꾸는 작업은 기존 `dev-spring-data`만으로 충분할 수 있다.

## 모델 작성 기준

```text
DBMS 종류: generic | mssql | mysql | mariadb | postgresql | oracle | unknown
Data Model 방식: LOGICAL_RELATIONAL
DBML 방식: CANONICAL | PROJECT_EXISTING | NOT_REQUIRED
Data Naming 소스: PROJECT_EXISTING | PROJECT_INFERRED | DEVKIT_DEFAULT | NOT_REQUIRED
Subject Areas: <approved list | NOT_REQUIRED>
Physicalization Required: YES | NO
```

Canonical DBA output은 `LOGICAL_RELATIONAL`이다. 기존 프로젝트가 Physical DBML을 판단 기준으로 이미 사용하더라도 DBA가 신규 물리 관례를 발명하지 않고 `PROJECT_EXISTING` 근거로 취급한다.

Vendor가 `unknown`인데 vendor-specific DDL/type/index가 필요한 경우 DBA가 추측하지 않는다. 별도 구현 단계 physicalization 작업이 대상 DBMS/version 근거를 확보한다.

## 작업별 스킬 선택

```text
주제영역/책임/관계/lifecycle/cardinality/DBML → dev-data-modeling
SQL/query semantics/dialect → dev-db-query
execution plan/query tuning/locking/statistics → dev-db-performance
승인 논리 모델의 물리 스키마 판단 → MIGRATION 작업의 구현 단계가 dev-db-schema 필요할 때 불러오기
DDL/backfill/Flyway/Liquibase/deployment → 별도 MIGRATION 작업의 구현 단계에서 dev-db-migration 실행
JPA/Repository/QueryDSL/Converter/Paging → dev-spring-data
```

모든 기능을 시작부터 읽지 않는다. 실제 작업 영향 범위에 필요한 것만 `skill_view`한다.

## DBMS별 참고 자료

DBA 논리 modeling은 vendor-neutral을 유지한다. Query/performance 분석 또는 구현 단계 physicalization에서 DBMS 차이가 실제로 필요할 때만 다음 참조를 읽는다.

```text
/opt/custom-skills/workflow/dev-project-pattern/references/vendors/mssql.md
/opt/custom-skills/workflow/dev-project-pattern/references/vendors/mysql.md
/opt/custom-skills/workflow/dev-project-pattern/references/vendors/mariadb.md
/opt/custom-skills/workflow/dev-project-pattern/references/vendors/postgresql.md
/opt/custom-skills/workflow/dev-project-pattern/references/vendors/oracle.md
```

Vendor detection 기준은 `references/vendor-detection.md`를 따른다.

## DBML과 문서 작성

프로젝트에 별도 표준이 없으면 `docs/data/schema.dbml`을 표준 논리 relational 모델로 사용한다.

Canonical 모델의 주제 영역은 DBML `TableGroup`으로 표현한다. DBML Canvas는 사람이 시각적으로 검토하기 위한 View일 뿐 Agent 실행 환경 전제조건이 아니다.

상세 문서 계약은 `references/documentation-contract.md`를 따른다.

## 데이터 모델 검토 기준

다음은 기본적으로 `Data Model Gate: REQUIRED`다.

```text
새 테이블
주제 영역 신규/변경
relationship/cardinality 변경
PK/FK/UNIQUE의 업무 의미 변경
nullable 의미 변경
식별자 역할 변경
audit/soft delete 의미 변경
Current/History/Snapshot 책임 변경
데이터 ownership/lifecycle 변경
```

기존 합의된 직접 개발 Plan Approval에서 주제 영역 + proposed 논리 DBML/table/relationship diff가 명시적으로 제시되면 별도 중복 승인 질문 없이 Data Model Gate를 함께 충족할 수 있다.

```text
Data Design 방식: DESIGN_FIRST | SOURCE_SYNC | QUERY_ONLY | PERFORMANCE
Data Model Gate: REQUIRED | NOT_REQUIRED
Data Model Status: DRAFT | APPROVED | NOT_REQUIRED
DBML Path: <path | none>
Subject Areas: <list | none>
```

`DRAFT`를 구현 단계가 임의로 `APPROVED`로 승격하지 않는다.

## DBA 실행

```text
1. Task/Project Pattern/Data Model Status 재사용
2. 사용 사례와 기존 domain/data 모델 근거 확인
3. 주제 영역 정의/재사용
4. dev-data-modeling으로 논리 모델 작성
5. 표준 DBML이면 dbml_guard --require-subject-area 검증
6. 사용 사례 재검증
7. APPROVED 여부와 논리 산출물 handoff 근거 기록
8. DESIGN Work Unit에서 승인 DBML만 materialize하고 종료
```

DBA 논리 phase는 마이그레이션 파일을 만들지 않는다.

## 다음 작업으로 넘어가는 조건

`MODEL_CHANGE`/`SCHEMA_CHANGE`가 실제 DB 스키마 변경을 요구하면 현재 설계 결과에 다음을 남긴다.

```text
Data Model Status: APPROVED
DBML Path: <canonical/project path>
Subject Areas: <approved mapping>
Logical Tables / Relationships:
Business Constraints:
Physicalization Required: YES
Follow-up Required: YES
Follow-up Work Unit: MIGRATION
Follow-up Input: approved/materialized 논리 DBML
```

이 근거는 **다음 합의된 직접 개발 MIGRATION 작업의 입력**이지 현재 작업에서 `dev-db-migration`을 계속 실행하라는 의미가 아니다.

## 자체 검토 단계 실행

자체 검토 단계는 DESIGN 작업에서는 논리 산출물과 Work Unit Boundary를 검토하고, MIGRATION 작업에서는 `dev-db-migration` 계약을 읽기 전용 검토 기준으로 본다.

- 주제 영역과 논리 테이블 책임이 사용 사례 근거를 갖는가.
- 논리 DBML에 `tbl_`/vendor DDL/migration 구현이 섞이지 않았는가.
- DESIGN 작업 diff에 Flyway/Liquibase/JPA 물리 매핑이 섞이지 않았는가.
- MIGRATION 작업의 물리 테이블 매핑이 승인 주제 영역을 임의 변경하지 않았는가.
- DBML, 마이그레이션, Entity/Repository가 의미상 drift하지 않는가.
- 기존 Data Naming 소스와 마이그레이션 프레임워크를 존중했는가.
- 마이그레이션이 기존 데이터/구버전 애플리케이션과 호환되는가.
- query/performance finding이 실제 근거에 기반하는가.

스타일 선호만으로 스키마 redesign을 요구하지 않는다.

## 인계 근거

```text
Data 작업 Class:
Data Design 방식 / Model Status:
DBML 방식 / Path:
Subject Areas:
Logical Tables / Relationships:
Ownership / Lifecycle:
Business Constraints:
Physicalization Required:
Work Unit Class:
Work Unit Boundary:
Follow-up Required:
Follow-up Work Unit:
Follow-up Input:
Excluded Follow-up 범위:
Target DBMS / 버전 Evidence:
구현 단계 Migration 스킬 Required: YES | NO
Query / Performance Changes:
Verification:
DBML Canvas Manual Review: PASS | NOT_RUN | NOT_REQUIRED
의도적으로 달리 구현한 부분:
남은 위험:
```

## 운영 경계

이 스킬의 DBA responsibility는 Design-Time 논리 modeling이다. 운영 DB에 직접 DDL/DML을 실행하거나 backup/restore/session kill/index maintenance를 수행하지 않는다. 구현 단계 마이그레이션 execution도 승인 없는 운영 DB 직접 변경 권한을 부여하지 않는다.
