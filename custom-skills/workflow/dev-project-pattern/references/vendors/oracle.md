# Oracle 참고 자료

Target Oracle Database 버전과 프로젝트의 schema/tablespace/sequence 관례를 먼저 확인한다.

## 스키마
- 식별자 생성은 기존 identity/sequence 전략을 따른다.
- text는 `VARCHAR2`/`NVARCHAR2`, large text/binary는 기존 LOB 관례를 확인한다.
- `DATE`와 `TIMESTAMP` 계열의 시간 의미/precision 차이를 명시한다.
- function-based 인덱스, virtual 컬럼 등은 실제 query 근거와 대상 버전을 확인한다.

## 쿼리
- 표준 JOIN/window/CTE를 우선한다.
- Oracle-specific analytic/query syntax는 기존 패턴 또는 명확한 필요가 있을 때만 사용한다.

## 성능
```text
DBMS_XPLAN / execution plan
접근 경로
예상 카디널리티
인덱스 range/full scan
조인 방식
조건식 위치
statistics
바인드 변수에 따른 동작 차이
lock/transaction 범위
```

Hint는 원인 분석보다 먼저 넣지 않는다.

## 마이그레이션
Oracle DDL의 implicit commit 특성을 고려해 애플리케이션 트랜잭션과 동일하게 rollback할 수 있다고 가정하지 않는다.

대형 table/index 변경의 online 옵션과 edition/version 제약을 확인한다.
