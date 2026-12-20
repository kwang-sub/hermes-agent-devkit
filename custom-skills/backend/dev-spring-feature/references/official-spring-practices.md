# Spring 공식 지침

이 문서는 Spring 프레임워크 / Spring Boot 공식 Reference를 바탕으로 `dev-spring-feature`가 판단할 때 사용하는 상세 근거다.

감사 기준일: 2026-09-11. 당시 공식 문서의 최신 Stable 계열은 Spring 프레임워크 7.0.x, Spring Boot 4.1.x이지만, **실제 작업에서는 대상 프로젝트의 Spring Boot / Spring 프레임워크 major/minor 버전이 항상 우선**한다. Boot 2.x/3.x/4.x 또는 프레임워크 5.x/6.x/7.x 사이의 API·애너테이션·Jakarta 전환 차이를 무시하고 최신 방식으로 자동 마이그레이션하지 않는다.

## 1. 의존성 주입

Spring 프레임워크는 required 의존성에 생성자 injection을 일반적으로 권장한다. 생성자 injection은 필수 의존성을 완전 초기화 상태로 만들고 불변 컴포넌트 구성을 돕는다.

기본 판단:

```text
required 의존성
→ 생성자 injection 우선

optional / 실행 환경 reconfiguration 의존성
→ 기존 프로젝트가 사용하면 setter injection 검토

필드 주입
→ 기존 legacy 패턴 유지가 필요한 경우 외에 신규 기본값으로 선택하지 않음
```

생성자 parameter가 지나치게 많다면 애너테이션을 바꾸는 문제가 아니라 class responsibility가 과도한지 검토한다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html

## 2. 외부 설정

Spring Boot는 structured 애플리케이션 설정에 `@ConfigurationProperties`를 제공하고, 단일/간단 속성에는 `@Value`도 지원한다.

새 application-owned 설정 묶음은 다음을 우선 검토한다.

```text
여러 관련 key / type-safe 설정 / metadata 필요
→ @ConfigurationProperties

한두 개 단순 값 / 기존 프로젝트가 @Value 사용
→ @Value 유지 가능
```

`@ConfigurationProperties` 타입은 환경 설정 표현에 집중하고 다른 애플리케이션 bean 의존성을 섞지 않는 것을 기본으로 한다. Relaxed binding, 검증, scanning/`@EnableConfigurationProperties` 방식은 대상 Boot 버전과 기존 관례를 따른다.

`@Value` 속성 key를 새로 추가할 때는 Boot 공식 권장처럼 표준 kebab-case를 우선 검토한다.

공식 근거:
- https://docs.spring.io/spring-boot/reference/features/external-config.html

## 3. 선언적 트랜잭션

Spring declarative 트랜잭션은 기본적으로 AOP proxy 기반이다.

핵심 제약:

```text
proxy를 통과한 external call
→ @Transactional advice 적용 가능

같은 bean 내부 self-invocation
→ 기본 proxy mode에서는 새 @Transactional metadata가 적용되지 않음

@PostConstruct / initialization 시점 의존
→ 트랜잭션 proxy 동작을 전제로 하지 않음
```

Spring 팀은 트랜잭션 애너테이션을 구체 클래스의 메서드에 두는 방식을 권장한다.

기본 rollback semantics:

```text
RuntimeException / Error
→ rollback

checked Exception
→ 기본값은 rollback 아님
```

따라서 checked 예외 rollback이 요구사항이면 기존 프로젝트의 `rollbackFor` 관례 또는 명시적 트랜잭션 policy를 확인한다.

`readOnly = true`는 데이터 불변성을 강제하는 보안 장치가 아니라 transaction/provider 최적화 hint 성격으로 취급한다. 실제 write 차단 여부를 가정하지 않는다.

외부 API/File/Network 호출을 DB 트랜잭션 내부에 새로 넣으면 lock duration, retry, 제한 시간, partial failure를 검토한다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-decl-explained.html
- https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html
- https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html

## 4. MVC 유효성 검사

Spring MVC는 Bean Validation과 메서드 검증을 모두 지원한다.

일반 객체 binding 검증:

```text
@RequestBody / @ModelAttribute / @RequestPart 객체
+ @Valid 또는 프로젝트의 @Validated
→ 객체 검증
```

Spring 프레임워크 6.1+ MVC에는 built-in 메서드 검증이 있으며 메서드 parameter/return 값에 constraint가 직접 선언되면 `HandlerMethodValidationException` 경로가 사용될 수 있다. Object 검증은 `MethodArgumentNotValidException`을 사용할 수 있다.

프레임워크 6.1+에서 controller class-level `@Validated`는 AOP 메서드 검증을 유발할 수 있으므로 built-in MVC 메서드 검증을 의도하면 기존 controller 관례와 버전을 확인해야 한다.

따라서 신규 전역 예외 handling을 만들 때 버전이 지원한다면 두 검증 예외 경로를 확인한다. 기존 공통 오류 handler가 이미 처리하고 있으면 중복 handler를 추가하지 않는다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html
- https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-config/validation.html
- https://docs.spring.io/spring-framework/reference/core/validation.html

## 5. 오류 응답과 ProblemDetail

Spring 프레임워크 6+는 RFC 9457 기반 `ProblemDetail`, `ErrorResponse`, `ErrorResponseException`, `ResponseEntityExceptionHandler`를 지원한다.

하지만 공식 지원 기능이라는 이유만으로 프로젝트 기존 응답 규격을 교체하지 않는다.

```text
기존 CommonResponse / ErrorCode / BusinessException / GlobalExceptionHandler 존재
→ 기존 계약 우선

신규 프로젝트 또는 명시적 RFC 9457 마이그레이션 요구
→ ProblemDetail 검토
```

ProblemDetail 도입은 status/body/content-type/error 필드 계약이 바뀔 수 있으므로 공개 API 변경으로 취급한다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html
- https://docs.spring.io/spring-framework/reference/web/webflux/ann-rest-exceptions.html

## 6. MVC와 WebFlux

Spring MVC는 Servlet/blocking stack, Spring WebFlux는 Reactive Streams 기반 non-blocking stack이다. 두 모듈은 공존할 수 있으며 MVC 애플리케이션에서 reactive `WebClient`를 사용할 수도 있다.

따라서:

```text
MVC + JDBC/JPA
→ blocking 모델 유지가 기본

WebFlux + R2DBC/reactive downstream
→ end-to-end reactive 흐름 검토

MVC인데 WebClient가 필요함
→ WebFlux 서버 architecture로 마이그레이션할 이유는 아님
```

blocking JPA/JDBC 호출을 `Mono`, `Flux`, `suspend`로 감싼다고 non-blocking 영속성이 되는 것은 아니다. WebFlux handler/event-loop에서 blocking I/O를 새로 수행하면 scheduler/threading 영향과 기존 프로젝트 전략을 확인한다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/web/webflux.html
- https://docs.spring.io/spring-framework/reference/web/webflux/new-framework.html
- https://docs.spring.io/spring-framework/reference/web/webflux/reactive-spring.html

## 7. REST Client 선택

현재 Spring 프레임워크는 다음 클라이언트 옵션을 제공한다.

```text
RestClient
→ synchronous fluent 클라이언트

WebClient
→ reactive/non-blocking 클라이언트

RestTemplate
→ 기존 synchronous 클라이언트

HTTP Service Client
→ annotated Java interface 기반 클라이언트 proxy
```

선택 규칙:

- 대상 Spring 프레임워크 버전에서 지원하는 API만 사용한다.
- 기존 `RestTemplate`, `WebClient`, Feign 또는 project-specific 클라이언트 abstraction이 있으면 관련 없는 task에서 마이그레이션하지 않는다.
- synchronous 사용 사례에 reactive `WebClient`를 도입해 `.block()`을 곳곳에 확산시키지 않는다.
- reactive pipeline에서는 blocking 클라이언트 호출을 직접 섞지 않는다.
- HTTP Service Client는 interface-based 원격 계약이 프로젝트 구조와 맞고 버전이 지원할 때 검토한다.
- 제한 시간, retry, 오류 매핑, authentication, observability는 기존 공통 클라이언트 abstraction이 있으면 재사용한다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/web/webmvc-client.html
- https://docs.spring.io/spring-framework/reference/integration/rest-clients.html
- https://docs.spring.io/spring-framework/reference/web/webflux-http-service-client.html

## 8. 널 안전성과 JSpecify

Spring 프레임워크 7은 프레임워크 API null 허용 여부를 JSpecify 애너테이션으로 표현한다. Kotlin 2.1+는 JSpecify null 허용 여부를 strict하게 처리한다.

규칙:

- Java 프로젝트에 JSpecify/NullAway/JetBrains 애너테이션 등을 공식 문서만 보고 새 의존성으로 자동 도입하지 않는다.
- 기존 Java null 애너테이션 관례를 유지한다.
- Kotlin + Spring 프레임워크 7 조합에서는 `dev-kotlin-guidelines`와 함께 platform/nullability 경계를 확인한다.
- Spring major 버전 업그레이드와 null 허용 여부 애너테이션 마이그레이션을 일반 기능 task에 섞지 않는다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/languages/kotlin/null-safety.html

## 9. 리액티브 트랜잭션

Reactive 트랜잭션은 imperative 트랜잭션과 execution 문맥이 다르다. Reactive 트랜잭션 manager를 사용하는 경우 Reactor 문맥 기반 semantics를 고려해야 하며 ThreadLocal 기반 imperative 트랜잭션 assumption을 그대로 적용하지 않는다.

```text
JPA/JDBC + PlatformTransactionManager
→ imperative 트랜잭션

R2DBC/reactive resource + ReactiveTransactionManager
→ reactive 트랜잭션 semantics
```

한 사용 사례에서 두 모델을 혼합하면 commit/rollback 경계를 명확히 검증한다. 단순히 반환 타입을 `Mono`/`Flux`로 바꾸는 것은 트랜잭션 모델 마이그레이션이 아니다.

공식 근거:
- https://docs.spring.io/spring-framework/reference/data-access/transaction.html

## 10. 프로젝트 관례 우선

공식 문서가 더 새로운 API를 제시하더라도 다음은 자동 마이그레이션 근거가 아니다.

```text
RestTemplate → RestClient
custom 오류 래퍼 → ProblemDetail
필드 주입 → project-wide 생성자 마이그레이션
@Value → project-wide @ConfigurationProperties 마이그레이션
MVC → WebFlux
JPA/JDBC → R2DBC
legacy 트랜잭션 structure → 새 architecture
```

해당 마이그레이션이 요구사항에 직접 필요하면 합의된 직접 개발에서 API/dependency/runtime/operational impact를 별도 결정한다.
