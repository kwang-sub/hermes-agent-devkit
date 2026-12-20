# MSSQL 참고 자료

Target SQL Server major version/compatibility level을 먼저 확인한다. version/edition에 따라 가능한 기능을 추측하지 않는다.

## 스키마
- Unicode text는 프로젝트의 `nvarchar` 사용 관례를 우선한다.
- 시간 타입은 기존 `datetime2`/`datetimeoffset` 등 의미와 precision을 확인한다.
- 자동 번호는 기존 `IDENTITY`/sequence 전략을 따른다.
- `INCLUDE`, filtered 인덱스 등 SQL Server 전용 인덱스 기능은 실제 access 패턴과 버전 근거가 있을 때만 사용한다.

## 쿼리
- ANSI JOIN/window/CTE로 충분하면 우선 사용한다.
- `TOP`, `OFFSET/FETCH`, APPLY 등 T-SQL 기능은 요구사항과 기존 패턴이 필요할 때만 사용한다.
- implicit conversion이 인덱스 seek를 방해할 수 있으므로 parameter/column 타입 일치를 확인한다.

## 성능
```text
실제 실행 계획
Index Seek / Scan
키 조회
예상 행 수와 실제 행 수
statistics
조건식의 인덱스 활용 가능성
매개변수에 따른 동작 차이
lock/blocking
```

Index 추가 전 기존 clustered/nonclustered key와 write 비용을 확인한다.

## 마이그레이션
- 큰 테이블 ALTER/INDEX 작업의 lock과 log 영향, online 지원 여부는 version/edition을 확인한다.
- `IDENTITY_INSERT`, 스키마 transfer, linked-server 같은 운영성 기능을 일반 마이그레이션 기본값으로 사용하지 않는다.
- rollback이 데이터 손실을 유발하면 roll-forward 전략을 우선 검토한다.
