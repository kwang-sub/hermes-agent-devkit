---
name: dev-spring-feature
description: Spring 기능을 구현할 때 컨트롤러·서비스·DTO와 입력 검증·예외 처리를 함께 다룬다. Spring 버전별 설정과 의존성 주입 및 트랜잭션 규칙을 확인한다.
version: 0.2.3
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, coder, spring, feature, controller, service, dto, validation, exception, problem-detail]
    related_skills: [dev-docs-reference, dev-spring-data, dev-spring-test, dev-api-docs]
    requires_tools: [terminal, skill_view]
---

# dev-spring-feature

Spring 구현이나 테스트를 변경할 때 [해당 지침](references/spring-guidelines.md)을 먼저 확인한다.

Spring/Spring Boot에서 하나의 API 또는 사용 사례 기능을 구현하거나 수정할 때 사용하는 스킬이다.

먼저 `references/spring-guidelines.md`와 `/opt/data/shared/references/project-pattern-rules.md`를 적용한다. Spring 버전별 상세 근거가 필요하면 `references/official-spring-practices.md`를 읽는다.

## 적용 대상

```text
Controller/API 엔드포인트
Service/Application 사용 사례
Request/Response DTO
Bean Validation / 메서드 검증
Exception / ErrorCode 연계
공통 Response 래퍼 적용
ProblemDetail / ErrorResponse (기존 계약 또는 명시적 요구가 있을 때)
```

JPA/Repository/QueryDSL이 포함되면 `dev-spring-data`도 적용한다. 테스트가 포함되면 `dev-spring-test`, API 문서가 포함되면 `dev-api-docs`를 적용한다.

외부 SDK/API/client library, 인증 provider, cloud/payment/AI service 등 **외부 연동 기술의 API surface를 새로 사용하거나 version-sensitive signature/config를 변경**하면 구현 전에 `skill_view("dev-docs-reference")`를 적용한다.

## 실행 순서

1. 요청과 가장 유사한 기존 기능을 찾는다.
2. Controller → Service → Data/Domain → Response의 실제 호출 흐름을 확인한다. 소스만으로 호출 대상의 선언을 구분하기 어렵고 IntelliJ를 사용할 수 있으면 `/opt/data/shared/references/jetbrains-code-analysis.md`를 참고한다.
3. Spring Boot/Framework 버전과 MVC/WebFlux 여부를 확인한다.
4. 외부 SDK/API가 범위면 실제 의존성 resolved 버전 → 공식 문서 → 로컬 API signature 근거를 확보한다.
5. 기존 DTO naming/type, 검증, 예외, 응답 래퍼를 확인한다.
6. 요구사항을 만족하는 최소 변경을 구현한다.
7. 기존 공통 응답/error 규격을 유지한다.
8. 검증 실패와 domain/business 오류가 기존 오류 계약으로 표현되는지 확인한다.
9. 공개 API 계약이 변경되면 Task/AC에 명시된 범위인지 확인한다.
10. targeted test 및 compile을 실행한다.

## 외부 SDK와 API 문서 확인

외부 기술은 기억이나 최신 sample을 기준으로 구현하지 않는다.

```text
actual Gradle/Maven resolved 의존성 버전
→ Context7 version-matched official docs
→ 공급자 official docs/repository/Javadoc
→ 실제 의존성 class/method signature
→ compile/test
```

Context7가 exact 버전을 제공하지 않으면 `LATEST_ONLY`를 기록하고 신규 signature를 현재 의존성에 그대로 적용하지 않는다. 로컬 JAR/source/Javadoc signature와 컴파일러가 현재 설치 버전의 최종 호환성 근거다.

외부 의존성 API 호환 문제를 해결하려고 관련 없는 dependency/JDK/Spring 버전을 임의 변경하지 않는다. 버전 변경이 필요하면 기존 dependency/Requirement Delta 정책을 따른다.

## 컨트롤러

- URL/versioning/HTTP method/status 코드 관례는 기존 API를 따른다.
- Controller에서 새 업무 로직을 만들지 않는다. 단 기존 architecture가 의도적으로 다른 구조면 유지한다.
- Request binding과 검증 애너테이션은 대상 Spring 버전과 기존 방식(`@Valid`, `@Validated` 등)을 따른다.
- 응답은 기존 공통 Response 규격을 사용한다.
- Spring 프레임워크 6+ `ProblemDetail` 지원만을 이유로 기존 오류 body를 바꾸지 않는다.

## 유효성 검사

표준 Bean Validation 애너테이션으로 해결 가능하면 기존 애너테이션을 우선한다.

```text
@RequestBody / @ModelAttribute / @RequestPart 객체 + @Valid
→ 객체 검증 후보

메서드 parameter / return 값 직접 constraint
→ 해당 Spring 버전의 메서드 검증 semantics 확인
```

프레임워크 6.1+ MVC에서는 built-in 메서드 검증이 `HandlerMethodValidationException`을 만들 수 있고 객체 검증은 `MethodArgumentNotValidException` 경로를 사용할 수 있다.

- GlobalExceptionHandler/ControllerAdvice가 두 경로를 이미 처리하는지 확인한다.
- class-level `@Validated`가 기존 AOP 메서드 검증을 위해 쓰이는지 확인하고, 프레임워크 6.1+ built-in 검증으로 임의 마이그레이션하지 않는다.
- 검증 group은 기존 관례가 있을 때 재사용하고 단순 케이스에 불필요한 group/custom 애너테이션을 추가하지 않는다.
- `@Valid` 자체는 nested 검증 marker이며 모든 메서드 검증 요구를 대신한다고 가정하지 않는다.

## 서비스와 애플리케이션 계층

- 사용 사례 흐름 제어와 트랜잭션 경계는 기존 패턴을 따른다.
- `@Transactional` 메서드 간 self-invocation으로 새로운 트랜잭션 metadata가 적용된다고 가정하지 않는다.
- checked 예외도 자동 rollback된다고 가정하지 않는다.
- 단순 pass-through 계층을 새로 추가하지 않는다.
- Entity/Domain 객체에 이미 있는 동작은 중복 구현하지 않는다.
- 다른 Service를 호출하는 패턴, mapper 사용 방식도 기존 프로젝트를 우선한다.

## DTO

- `Request`, `Response`, `Command`, `Condition`, `Query` 등 명명은 프로젝트 기존 명명을 따른다.
- Java record/Kotlin `data class`/class 선택은 각 언어별 지침과 기존 관례를 따른다.
- Entity를 API 응답으로 직접 노출하지 않는 기존 관례가 있다면 유지한다.
- nullable/required 필드 의미는 Java/Kotlin 타입, 검증 애너테이션, OpenAPI/schema 계약이 서로 모순되지 않는지 확인한다.

## 예외와 오류 응답

- ErrorCode/BusinessException/GlobalExceptionHandler가 있으면 기존 체계를 사용한다.
- Spring `ProblemDetail`, `ErrorResponse`, `ResponseEntityExceptionHandler`는 기존 계약과 호환되거나 명시적 마이그레이션 범위일 때만 사용한다.
- ProblemDetail 도입 시 status/body/content-type/extension 필드가 기존 클라이언트 계약에 미치는 영향을 확인한다.
- 프레임워크 예외를 그대로 노출해 내부 메시지/stack/구현 정보가 API 계약이 되지 않게 한다.

## 오류 처리 샘플의 선택적 적용

오류 코드·예외·응답 구조의 생성/보완이 실제 범위일 때만 `references/exception-handling-reference.md`를 읽는다. 기존 프로젝트 구성·명명·공통 응답이 샘플보다 우선하며 중복 Exception/Handler/DTO를 생성하지 않는다.

공통 샘플은 `/opt/data/shared/references/samples/spring/README.md`에 있다. Kotlin 예제는 Java/Python을 포함한 대상 언어·프레임워크의 관례로 책임과 동작을 옮기는 참고 자료다. 오류 코드·HTTP 상태·실제 응답·OpenAPI 일치, 안전한 공개 메시지, 필터 계층 401/403을 확인한다. 기존 인증 방식을 샘플 때문에 변경하지 않는다.

읽은 경로·재사용할 기존 코드·언어별 차이·대상 환경 검증을 기존 계획에 기록한다. 샘플의 의존성 버전이나 클래스명을 강제하지 않고 전체 샘플을 자동 복사하지 않는다.

## 변경 금지 기본값

요구사항에 없는 다음 변경을 함께 하지 않는다.

```text
공통 응답 래퍼 재설계
기존 오류 계약 → ProblemDetail 마이그레이션
예외 hierarchy 전면 변경
검증 AOP → built-in 메서드 검증 일괄 마이그레이션
새 mapper/library 도입
package/layer 마이그레이션
관련 없는 엔드포인트 리팩토링
```

## 검증 및 근거

```text
스킬: dev-spring-feature
Detected Spring Boot / 프레임워크 버전
관례를 확인한 자료
Affected API / 사용 사례
Documentation Required: yes | no
Documentation 버전 Match: EXACT | COMPATIBLE | LATEST_ONLY | LOCAL_ONLY | UNKNOWN | NOT_REQUIRED
External SDK/API 버전 Evidence: ... | NOT_REQUIRED
Official/Local Signature Evidence: ... | NOT_REQUIRED
적용한 응답 계약
Validation 방식: OBJECT | METHOD | BOTH | NONE
검증 예외 계약
적용한 오류 계약
자동화 테스트
컴파일 근거
남은 위험
```
