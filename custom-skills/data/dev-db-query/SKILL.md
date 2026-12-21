---
name: dev-db-query
description: 결과 한 행의 의미와 중복·NULL·정렬 조건을 정하고 업무에 맞는 SQL을 작성한다.
version: 0.1.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, database, sql, query, join, cte, window]
    related_skills: [dev-project-pattern, dev-db-performance, dev-spring-data]
    requires_tools: [terminal]
---

# dev-db-query

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 테이블 목록은 스키마와 객체 종류를 한정해 조회한다. 쿼리는 컬럼명·타입·조인 키를 대조해 정적으로 검토하고 실제 행이나 결과 건수를 추정하지 않는다.

SQL syntax보다 쿼리 목적과 결과 semantics를 먼저 확정한다.

예:

```text
각 account별 최신 스냅샷 1건
→ partition/order/rank semantics 결정
→ ANSI window 전략 검토
→ 필요할 때만 vendor-specific 대안
```

## 실행 순서

1. 기대 row grain을 한 문장으로 정의한다.
2. duplicate/null/outer join semantics를 확인한다.
3. filter/order/group/paging 요구사항을 명시한다.
4. 기존 query/repository 패턴을 확인한다.
5. ANSI JOIN/CTE/window/aggregate로 표현 가능한지 먼저 본다.
6. 공급자 dialect가 필요하면 해당 공급자 참조를 적용한다.
7. test 데이터로 edge case와 deterministic order를 검증한다.

## 주의

- `DISTINCT`로 잘못된 join cardinality를 숨기지 않는다.
- `NOT IN` + NULL, outer join predicate 위치 등 3-valued logic 영향을 확인한다.
- pagination은 stable ordering key를 갖는지 확인한다.
- 애플리케이션 loop 안 반복 query보다 set/batch query를 우선 검토한다.
- Native SQL이 Spring/JPA query 선택과 연결되면 `dev-spring-data` 정책도 함께 따른다.

## 작업 인계

```text
쿼리 목적 / Row Grain:
Join/Cardinality:
Null/Duplicate Semantics:
Dialect Used: ANSI | <vendor>
Deterministic Ordering/Paging:
Verification:
```
