# Supabase 실행 환경

Supabase는 DB Runtime이 아니라 데이터베이스 플랫폼이다.

## 클라우드

```text
Database Runtime  = NETWORK_HOST
Database Platform = SUPABASE
Database Vendor   = postgresql
```

Remote Supabase 엔드포인트를 사용한다. DB container를 새로 생성하지 않는다.

## 로컬 환경

```text
Database Runtime  = CONTAINER
Database Platform = SUPABASE
Database Vendor   = postgresql
```

`supabase/config.toml`과 기존 Supabase CLI/local stack을 authoritative 설정으로 본다.
단순 `postgres` 이미지 하나로 Supabase 로컬 stack을 대체하지 않는다.

## 전환 예시

```text
NATIVE PostgreSQL container -> Supabase Cloud
RUNTIME_CHANGE + PLATFORM_CHANGE
Vendor unchanged(postgresql)

MySQL network host -> Supabase Cloud
RUNTIME_CHANGE(if changed) + PLATFORM_CHANGE + VENDOR_CHANGE
데이터 이전 승인 필요
```

Supabase auth/storage/realtime 등 부가 서비스 구성은 현재 Infrastructure v0.1의 자동 구성 범위가 아니다. 기존 구성이 있으면 보존한다.
