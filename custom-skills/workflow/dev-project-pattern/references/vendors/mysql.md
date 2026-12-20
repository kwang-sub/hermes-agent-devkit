# MySQL 참고 자료

Target MySQL major 버전과 storage engine을 먼저 확인한다.

## 스키마
- text charset/collation은 프로젝트의 `utf8mb4` 등 기존 정책을 따른다.
- 자동 번호는 기존 `AUTO_INCREMENT` 전략을 확인한다.
- `DATETIME`/`TIMESTAMP` 선택은 timezone/range/default 의미와 기존 관례를 확인한다.
- JSON, generated 컬럼, functional/index 기능은 대상 버전 근거 없이 가정하지 않는다.

## 쿼리
- 표준 JOIN/CTE/window 기능을 우선하되 대상 major 버전이 지원하는지 확인한다.
- pagination에서 큰 OFFSET이 문제면 keyset pagination을 access 패턴과 함께 검토한다.

## 성능
```text
EXPLAIN / EXPLAIN ANALYZE (버전 확인)
접근 유형
예상 행 수
possible/used key
covering 인덱스
filesort / temporary
selectivity
lock/transaction 범위
```

Composite 인덱스는 leftmost prefix와 실제 predicate/order를 함께 검토한다.

## 마이그레이션
- ALTER TABLE algorithm/lock 특성은 버전과 변경 종류별로 확인한다.
- charset/collation 변경은 데이터 크기와 인덱스 length/호환성 영향을 함께 검토한다.
- online DDL 가능 여부를 일반화하지 않는다.
