---
name: dev-db-performance
description: 실행계획·실제 처리 행 수·잠금·통계를 분석해 쿼리 병목을 진단한다.
version: 0.1.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, database, performance, execution-plan, index, locking]
    related_skills: [dev-project-pattern, dev-db-query, dev-db-schema]
    requires_tools: [terminal]
---

# dev-db-performance

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 기존 인덱스의 컬럼 순서와 조건식을 비교한다. 메타데이터만으로 실행계획이나 성능 개선을 단정하지 않는다.

성능 튜닝은 index/hint 추가부터 시작하지 않고 측정과 실행계획 근거부터 시작한다.

## 분석 순서

```text
1. Slow 사용 사례 / 대상 query
2. 실제 parameter/data distribution
3. execution plan 또는 가능한 근거
4. estimated vs actual cardinality
5. 조건식의 인덱스 활용 가능성 / implicit conversion
6. join/order/group/paging cost
7. existing 인덱스 coverage/selectivity
8. lock/transaction/wait 영향
9. 최소 변경 후보
10. before/after 검증
```

## Index 판단

- read benefit뿐 아니라 insert/update/delete 비용과 storage를 함께 본다.
- composite key order는 predicate/equality/range/order 패턴을 근거로 한다.
- covering/include/partial/function 인덱스는 공급자 기능과 실제 plan 근거가 있을 때만 사용한다.
- 비슷한 중복 인덱스를 추가하기 전에 기존 인덱스를 확인한다.

## Query 판단

- function/cast로 indexable predicate가 깨지는지 확인한다.
- N+1 또는 loop I/O는 set/batch 전략을 검토한다.
- 큰 OFFSET, 불필요한 wide projection, 중복 sort/hash를 확인한다.
- optimizer hint는 원인 이해보다 먼저 적용하지 않는다.

## 확인 근거

DBMS별 실행 계획 도구와 용어는 `../../workflow/dev-project-pattern/references/vendors/<vendor>.md`를 필요할 때만 읽는다.

```text
Performance Baseline:
Plan Evidence:
Root Cause Candidate:
Change:
Before/After:
Write/Lock Trade-off:
남은 위험:
```
