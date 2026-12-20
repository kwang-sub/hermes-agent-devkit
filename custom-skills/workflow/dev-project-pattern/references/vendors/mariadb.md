# MariaDB 참고 자료

MariaDB를 MySQL과 동일 제품으로 취급하지 않는다. 대상 MariaDB major 버전의 문법/optimizer/JSON/index 차이를 확인한다.

## 스키마
- charset/collation, `AUTO_INCREMENT`, temporal 타입은 기존 프로젝트 관례를 우선한다.
- JSON 표현과 generated/virtual 컬럼 기능은 MySQL 문서를 그대로 적용하지 않고 MariaDB 버전을 확인한다.

## 쿼리와 성능
```text
EXPLAIN / ANALYZE 지원 형태 확인
선택된 인덱스
rows/filter 추정
filesort/temporary
조인 순서
composite 인덱스 선택도
transaction/lock 범위
```

MySQL optimizer hint나 기능을 MariaDB에 자동 이식하지 않는다.

## 마이그레이션
ALTER/online DDL 동작은 MariaDB 대상 버전에 맞춰 확인한다. MySQL 마이그레이션 가정을 그대로 복제하지 않는다.
