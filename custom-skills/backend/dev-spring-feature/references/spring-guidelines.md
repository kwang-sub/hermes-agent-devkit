# Spring 개발 규칙

Spring/Spring Boot 작업에 항상 추가 적용하는 공통 규칙이다. 프로젝트 자체 관례를 대체하지 않고 확장한다.

상세 공식 근거와 버전별 판단은 필요할 때만 `references/official-spring-practices.md`를 읽는다.

## 우선순위

```text
사용자/Task 명시 정책
→ 대상 프로젝트의 Spring Boot / Spring 프레임워크 버전과 기존 관례
→ 이 스킬의 합의 규칙
→ 현재 공식 Spring Stable 관례
```

최신 Spring 공식 문서에 있는 기능을 쓰기 위해 Boot/Framework/Java/Kotlin/dependency를 자동 업그레이드하지 않는다.

## 작업 전 확인

- Spring Boot / Spring 프레임워크 버전과 major 마이그레이션 경계
- Java/Kotlin 및 빌드 도구
- MVC / WebFlux / mixed 클라이언트 stack
- JDBC/JPA / R2DBC / reactive 영속성 stack
- 현재 package/layer 구조
- 유사 Controller/Service/DTO/Exception 구현
- 공통 Response/Error 계약
- DI / 검증 / 트랜잭션 관례
- externalized 설정 방식 (`@ConfigurationProperties`, `@Value`, custom loader)
- HTTP 클라이언트 방식 (`RestClient`, `WebClient`, `RestTemplate`, Feign, HTTP Service Client, 프로젝트 래퍼)
- 이미 사용 중인 mapper/library/helper

## 버전 호환성 확인

대상 프로젝트의 버전을 기준으로 판단한다.

```text
프로젝트 버전에서 지원 + 기존 관례와 호환
→ 적용 가능

새 major/minor에서 추가된 API
→ 현재 프로젝트 버전이 지원하지 않으면 사용 금지

javax ↔ jakarta / proxy / 검증 / web 오류 semantics 차이
→ 현재 프로젝트 major에 맞춰 유지
```

Boot 2.x/3.x/4.x, 프레임워크 5.x/6.x/7.x 차이를 일반 기능 task에서 마이그레이션하지 않는다.

## 의존성 주입

required 의존성의 신규 기본값은 생성자 injection이다.

```text
required 의존성
→ 생성자 injection

optional / reconfigurable 의존성
→ 프로젝트 패턴에 따라 setter injection 검토
```

- 신규 필드 주입은 기존 legacy 패턴을 유지해야 하는 명확한 근거가 없으면 만들지 않는다.
- 의존성이 많아 생성자가 비대해지면 injection style보다 책임 분리가 필요한지 먼저 검토한다.
- Kotlin은 `private val`, Java는 final 필드 등 해당 언어 관례를 따른다.

## 외부 설정

application-owned 설정 key가 여러 개로 묶이면 `@ConfigurationProperties`를 우선 검토한다.

```text
관련 설정 묶음 / type-safe binding / metadata 필요
→ @ConfigurationProperties

단일 값 / 기존 @Value 관례
→ @Value 유지 가능
```

- `@ConfigurationProperties` 타입은 환경 설정 표현에 집중하고 애플리케이션 service 의존성을 섞지 않는다.
- `@Value` 신규 key는 가능하면 표준 kebab-case를 사용한다.
- 기존 설정 class를 요구 범위 밖에서 일괄 마이그레이션하지 않는다.

## 공통 응답 / Error Contract

API 응답은 프로젝트에 이미 존재하는 공통 응답 규격을 사용한다.

```text
ApiResponse<T>
CommonResponse<T>
BaseResponse<T>
기타 프로젝트 고유 래퍼
```

- 동일 module/API에서 실제 사용 중인 response/error 래퍼를 찾아 재사용한다.
- 프로젝트에 공통 규격이 없으면 임의 래퍼를 새로 강제하지 않는다.
- Spring 프레임워크 6+의 `ProblemDetail` / `ErrorResponse`는 공식 지원 기능이지만 기존 오류 계약을 자동 대체하지 않는다.
- ProblemDetail 도입은 public API/error body/content-type 변경 가능성이 있으므로 명시적 요구가 있을 때만 합의된 직접 개발에서 결정한다.

## 계층 책임

```text
Controller: HTTP binding / 검증 / Service 호출 / 응답 계약
Service/Application: 사용 사례 흐름 제어 + 트랜잭션 경계
Domain/Entity: 해당 객체에 자연스럽게 귀속되는 도메인 동작
Repository/Data: persistence/query
```

기존 프로젝트가 다른 architecture를 명확히 사용하면 그 구조를 유지한다.

## 트랜잭션

- 기존 `@Transactional` 위치와 readOnly 관례를 먼저 확인한다.
- declarative 트랜잭션은 기본적으로 proxy 기반이므로 **self-invocation**에서 별도 메서드의 `@Transactional`이 새로 적용된다고 가정하지 않는다.
- 트랜잭션 애너테이션은 가능하면 concrete service method/class의 기존 관례를 따른다.
- 기본 rollback은 `RuntimeException`/`Error`이며 checked 예외는 기본 rollback 대상이 아님을 고려한다.
- `readOnly = true`를 write 차단 보안 장치로 간주하지 않는다.
- 트랜잭션 경계를 임의로 넓히거나 줄이지 않는다.
- 외부 API/File/Network 호출을 트랜잭션 안에 새로 포함하면 lock/timeout/retry/partial failure 위험을 검토한다.
- `@PostConstruct` 같은 initialization 시점에 proxy 트랜잭션 동작을 전제로 하지 않는다.

## MVC·WebFlux와 리액티브 처리 경계

```text
Spring MVC + JDBC/JPA
→ blocking 모델 유지가 기본

WebFlux + R2DBC/reactive downstream
→ end-to-end reactive 흐름 검토
```

- MVC 프로젝트가 `WebClient`를 사용한다고 WebFlux 서버 architecture로 간주하지 않는다.
- blocking JPA/JDBC를 `Mono`/`Flux`/`suspend`로 감싼다고 non-blocking 영속성이 되는 것으로 간주하지 않는다.
- WebFlux event-loop 경로에 blocking I/O를 새로 넣으면 scheduler/runtime 영향과 기존 대응 방식을 확인한다.
- imperative `PlatformTransactionManager`와 `ReactiveTransactionManager` semantics를 혼동하지 않는다.

## HTTP Client 선택

대상 버전과 기존 프로젝트 클라이언트 abstraction을 우선한다.

```text
RestClient → synchronous fluent 클라이언트 후보
WebClient → reactive/non-blocking 클라이언트 후보
RestTemplate → 기존 synchronous 코드 유지 가능
HTTP Service Client → interface-based 원격 계약 후보
```

- 기존 `RestTemplate`/`WebClient`/Feign/project 래퍼를 관련 없는 task에서 마이그레이션하지 않는다.
- synchronous flow에서 `WebClient.block()` 확산을 새 기본 패턴으로 만들지 않는다.
- reactive pipeline에 blocking 클라이언트를 직접 섞지 않는다.
- timeout/retry/error mapping/auth/observability 공통 abstraction이 있으면 재사용한다.

## 유효성 검사와 null 허용 여부

- Controller 객체 검증은 대상 버전과 기존 `@Valid` / `@Validated` 관례를 따른다.
- 프레임워크 6.1+에서는 MVC built-in 메서드 검증과 class-level `@Validated` AOP 방식 차이를 확인한다.
- 해당 버전에서 메서드 검증이 사용되면 `MethodArgumentNotValidException`과 `HandlerMethodValidationException` 오류 계약을 모두 점검한다.
- Spring 프레임워크 7의 JSpecify null 허용 여부 때문에 Java/Kotlin 경계가 달라질 수 있으므로 프로젝트 major와 언어별 지침을 함께 확인한다.
- JSpecify/null 애너테이션 의존성을 일반 기능 task에서 새로 도입하지 않는다.

## Spring과 Language Capability 관계

```text
dev-java-guidelines
→ Java 언어 / Optional / 컬렉션 / concurrency

dev-kotlin-guidelines
→ Kotlin 언어 / null-safety / coroutine / 상호 운용

dev-spring-feature
→ Spring DI / config / 트랜잭션 / 검증 / web / HTTP 클라이언트

dev-spring-data
→ JPA / 저장소 / QueryDSL / Converter
```

동일 규칙을 여러 스킬에 복제하지 않는다.

## 변경 통제

다음은 요구 범위 밖에서 자동 적용하지 않는다.

```text
Boot / 프레임워크 major-minor 업그레이드
architecture 변경
공통 response/error → ProblemDetail 마이그레이션
필드 주입 project-wide 마이그레이션
@Value project-wide 마이그레이션
RestTemplate → RestClient 마이그레이션
MVC → WebFlux
JPA/JDBC → R2DBC
새 mapper/library/client 의존성 도입
package 재구성
```

## 중점 검토 사항

Spring diff에서는 필요할 때 다음을 우선 점검한다.

```text
프로젝트 Spring 버전에서 지원하지 않는 API
required 의존성 필드 주입 신규 도입
트랜잭션 self-invocation / rollback semantics 오해
external I/O를 포함한 과도한 트랜잭션
기존 오류 계약을 무시한 ProblemDetail 도입
MVC/WebFlux 또는 JPA/R2DBC blocking/reactive 혼합
WebClient.block() 확산 / reactive pipeline blocking client
ConfigurationProperties에 애플리케이션 bean 의존성 혼합
프레임워크 6.1+ 검증 예외 경로 누락
관련 없는 Boot/Framework/dependency 마이그레이션
```

## 검증 및 근거

구현 단계 handoff에 필요할 경우 다음을 남긴다.

```text
스킬: dev-spring-feature
Detected Spring Boot / 프레임워크 버전
Web Stack: MVC | WEBFLUX | MIXED
Data Stack: JPA_JDBC | R2DBC | MIXED | NONE
의존성 주입 관례
설정 관례
Response / 적용한 오류 계약
적용한 트랜잭션 관례
HTTP 클라이언트 관례
검증 관례
의도적으로 달리 구현한 부분
Verification
```
