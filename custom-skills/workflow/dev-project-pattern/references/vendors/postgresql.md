# PostgreSQL 참고 자료

Target PostgreSQL major 버전과 확장 사용 여부를 먼저 확인한다.

## 스키마
- 신규 surrogate key는 기존 identity/sequence 관례를 따른다. legacy `serial`을 새 코드의 유일한 기본값으로 가정하지 않는다.
- timezone 의미가 필요한 시간은 기존 `timestamp`/`timestamptz` 정책을 확인한다.
- `jsonb`, array, enum, generated 컬럼은 관계형 모델보다 실제 요구에 적합한지 먼저 판단한다.
- partial/expression 인덱스는 predicate/query 근거가 있을 때 사용한다.

## 쿼리
- 표준 JOIN/window/CTE를 우선한다.
- `DISTINCT ON`, `LATERAL`, PostgreSQL-specific operator는 기존 패턴 또는 명확한 이점이 있을 때만 사용한다.

## 성능
```text
EXPLAIN (ANALYZE, BUFFERS)
Seq Scan / Index Scan / Bitmap Scan
예상 행 수와 실제 행 수
필터링할 행
sort/hash 메모리
인덱스 선택도
MVCC / lock 동작
statistics
```

실제 운영 데이터에서 `ANALYZE`를 무조건 실행하지 않고 안전한 환경/승인을 확인한다.

## 마이그레이션
- 테이블 rewrite/lock 가능성을 변경 종류와 버전별로 확인한다.
- `CREATE INDEX CONCURRENTLY` 같은 기능은 트랜잭션 제약과 실패 복구 방식을 함께 검토한다.
