# DBMS 식별

DBMS 공급자는 소스 전체 검색보다 build/dependency/config 근거를 우선한다.

```text
MSSQL      → mssql-jdbc / com.microsoft.sqlserver / r2dbc-mssql / npm mssql|tedious
MySQL      → mysql-connector-j / com.mysql / npm mysql|mysql2 / Prisma provider=mysql
MariaDB    → mariadb-java-client / org.mariadb.jdbc / r2dbc-mariadb / npm mariadb
PostgreSQL → org.postgresql / PostgreSQL JDBC·R2DBC / npm pg|postgres / Prisma provider=postgresql
Oracle     → ojdbc* / com.oracle.database.jdbc / oracle.jdbc / r2dbc-oracle / npm oracledb
```

## 판정 규칙

- 의존성 marker가 있으면 project-level 공급자 candidate로 기록한다.
- connection URL/config가 작업 근거로 주어지면 실제 대상 공급자 판단에 사용할 수 있다.
- monorepo에서 공급자가 둘 이상 감지되면 작업 affected 모듈의 공급자를 다시 특정한다.
- driver 의존성만 있고 대상 버전이 없으면 version-specific 기능은 추측하지 않는다.
- 공급자 근거가 없으면 `generic` 또는 `unknown`을 유지한다.
- proprietary SQL이 이미 존재하면 프로젝트 패턴 근거로 사용할 수 있지만 저장소 전체 SQL scan을 기본 detector가 수행하지 않는다.
