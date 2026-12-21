---
name: dev-spring-data
description: Spring Data JPA의 단순 조회는 메서드 쿼리, 복잡한 동적 조회는 QueryDSL로 구현한다.
version: 0.2.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, coder, spring, jpa, data-jpa, querydsl, repository, entity, converter]
    related_skills: [dev-spring-feature, dev-spring-test]
    requires_tools: [terminal]
---

# dev-spring-data

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 스키마·테이블·컬럼·기본 키와 엔티티 매핑을 대조한다. IDE가 반환하지 않은 속성은 불일치로 판정하지 않는다.

JPA/Spring Data JPA/QueryDSL 관련 영속성 작업에 적용하는 스킬이다.

먼저 `dev-spring-feature`와 `/opt/data/shared/references/project-pattern-rules.md`를 적용한다.

## 적용 대상

```text
Entity / Embeddable / Value Object 매핑
Spring Data 저장소
메서드 이름 기반 쿼리
JPQL/QueryDSL
Projection / Paging / Fetch Join
AttributeConverter
N+1 / 영속성 성능
```

## Query 선택 정책

기본 우선순위는 다음과 같다.

```text
1. Spring Data JPA Method Query
2. QueryDSL
3. Native Query
```

### 1) 메서드 쿼리 우선

단순 조건 조회는 Spring Data JPA derived query를 우선한다.

예:

```text
findById
findByUserId
findByStatusAndUseYn
existsByEmail
countByStatus
```

메서드명이 지나치게 길어져 의미가 떨어지거나 동적 조건/복잡 join이 필요하면 QueryDSL로 전환한다.

### 2) QueryDSL 사용

다음은 QueryDSL을 우선 검토한다.

```text
동적 검색 조건
다수 조건의 선택적 조합
복수 JOIN
Projection
복잡한 Paging/Sorting
Fetch Join
하나의 derived 메서드로 읽기 어려운 조회
```

프로젝트에 기존 QueryDSL support/custom 저장소 패턴이 있으면 그 구조를 그대로 재사용한다.

### 3) 네이티브 쿼리 제한

편의성 때문에 `nativeQuery = true`를 사용하지 않는다.

네이티브 쿼리는 다음과 같이 Data JPA/QueryDSL로 현실적으로 해결하기 어려운 근거가 있을 때만 사용한다.

```text
DB 공급자 전용 기능
QueryDSL/JPQL 표현 불가 또는 비현실적 구현
명확한 성능 근거가 있는 DB-specific query
반드시 보존해야 하는 legacy query 계약
```

사용 전 handoff/plan에 다음을 기록한다.

```text
메서드 쿼리만으로 부족한 이유
QueryDSL만으로 부족한 이유
네이티브 쿼리가 필요한 이유
DB 호환성 / 마이그레이션 impact
Verification
```

## 엔티티와 매핑

- Entity 명명, constructor/setter policy, association 관리 책임, fetch/cascade, enum/value 영속성은 기존 프로젝트를 따른다.
- 새 association은 N+1, cascade/orphanRemoval, 생명주기 영향을 확인한다.
- `EAGER` 또는 광범위한 cascade를 편의상 추가하지 않는다.
- Converter가 이미 있으면 재사용하고 null/legacy persisted 값을 확인한다.

## Converter / 암호화 샘플의 선택적 적용

Converter 신규 작성·변경 또는 저장값 암복호화/해싱이 실제 범위일 때만 `references/jpa-converter-reference.md`를 읽는다. 먼저 기존 Converter/암호 서비스·DB 저장 포맷·키 주입·provider/언어 버전을 확인한다. 기존 프로젝트 구성과 동작 계약이 샘플보다 우선한다.

공통 코드는 `/opt/data/shared/references/samples/spring/README.md`와 `ADAPTATION.md`에 연결돼 있다. Kotlin은 구현 예시일 뿐 Java/Python에 같은 클래스·문법·JPA를 강제하지 않는다. 대상 언어/ORM의 기존 확장 지점으로 책임과 동작을 옮긴다.

명시적 `@Convert`, null/빈 값, 기존 암호문, 저장·조회 round-trip과 재저장을 확인한다. Argon2 해싱은 암복호화와 구분하고 해시를 재저장할 때 재해시하는 Converter 패턴을 자동 채택하지 않는다. 필요한 샘플만 읽고 실제 읽은 경로·재사용 대상·차이·검증을 기존 계획에 기록한다. 전체 샘플 복사·새 의존성 자동 설치·운영 데이터 변경은 하지 않는다.

## 저장소와 QueryDSL

- existing 저장소 split/custom interface/implementation 명명을 따른다.
- query에서 API/DB/File 호출을 하지 않는다.
- paging query는 count query 비용과 ordering 안정성을 확인한다.
- 컬렉션 fetch join + paging 등 JPA 제약을 무시하지 않는다.
- loop/collection pipeline 내 저장소 반복 호출은 N+1 가능성을 확인한다.

## Dependency 정책

프로젝트에 QueryDSL이 없는데 복잡 쿼리가 필요한 경우 자동으로 의존성을 추가하지 않는다. 의존성 추가는 합의된 직접 개발 결정사항으로 올린다.

## 검증 및 근거

```text
스킬: dev-spring-data
Detected JPA / QueryDSL versions
관례를 확인한 자료
Query Strategy: METHOD_QUERY | QUERYDSL | NATIVE
전략 선택 이유
SQL/N+1 considerations
Repository/Integration Tests
남은 위험
```
