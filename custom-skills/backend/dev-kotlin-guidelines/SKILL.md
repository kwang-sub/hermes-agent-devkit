---
name: dev-kotlin-guidelines
description: Kotlin/JVM의 null 안전성, 불변 모델, 코루틴과 Spring/JPA 연동 규칙을 적용한다.
version: 0.2.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, kotlin, jvm, guidelines, convention, null-safety, coroutine, spring, jpa, ksp]
    related_skills: [dev-project-pattern, dev-spring-feature, dev-spring-data, dev-spring-test]
    requires_tools: [terminal]
---

# dev-kotlin-guidelines

Kotlin/JVM 작업에 추가 적용하는 언어 전용 규칙이다. `/opt/data/shared/references/coding-rules.md`의 언어 독립 규칙과 대상 프로젝트 관례를 대체하지 않는다.

## 우선순위

```text
사용자/Task 명시 정책
→ 대상 프로젝트의 Kotlin/Spring/JPA 관례
→ 대상 프로젝트 Kotlin compiler/language 버전에서 지원되는 Stable 기능
→ 이 스킬의 Kotlin 기본 규칙
→ 일반 Kotlin 관례
```

기존 프로젝트의 Kotlin 버전, languageVersion, apiVersion, Spring Boot/Framework, Gradle/Maven, 컴파일러 플러그인을 임의로 올리지 않는다. 신규 프로젝트의 버전 선택은 planning 시점의 최신 Stable과 선택한 Spring Boot/toolchain 호환성을 확인해 결정한다.

현재 규칙은 Kotlin 2.4 계열에서 Stable이 된 문맥 매개변수, 명시적 배킹 필드, 애너테이션 대상 개선을 이해하지만, **프로젝트가 해당 언어 수준을 사용하지 않으면 이전 문법으로 작성한다.**

## 작업 전 확인

- Kotlin plugin/compiler 버전과 `languageVersion` / `apiVersion`
- JVM 대상 / Java toolchain / Gradle 또는 Maven
- `kotlin("jvm")`, `kotlin-spring`, `kotlin-jpa` 등 컴파일러 플러그인
- `kotlin-reflect`, Jackson Kotlin 모듈 등 실행 환경 연동
- KSP/kapt 및 실제 애너테이션 processor 지원 방식
- Java/Kotlin 혼합 소스 여부와 Java 상호 운용 경계
- Spring MVC/WebFlux, JDBC/JPA/R2DBC 등 blocking/reactive stack
- 동일 역할의 기존 DTO/entity/domain/service/test 관례

Task-time에 Kotlin/JDK/Gradle/Maven을 임의 설치하거나 버전을 변경하지 않는다.

## 언어 기능의 안정성

기본 정책:

```text
Stable       → 프로젝트 버전이 지원하고 기존 코드와 맞으면 사용 가능
Beta         → 기존 프로젝트가 이미 사용하거나 작업에 명시적 근거가 있을 때만
Experimental → 사용자/Task 승인 없는 신규 도입 금지
```

새 문법이 더 짧다는 이유만으로 관련 없는 코드를 일괄 변환하지 않는다.

### 문맥 매개변수

Kotlin 2.4에서 Stable이지만 일반 Spring 의존성 injection을 대체하지 않는다.

- Spring 컴포넌트 의존성은 생성자 injection을 기본으로 한다.
- 문맥 매개변수는 DSL, 범위가 정해진 도메인 연산처럼 문맥에 따른 의존성 자체가 모델의 일부일 때만 검토한다.
- Service/Repository 의존성을 숨기기 위한 일반적인 DI 수단으로 사용하지 않는다.

### 명시적 배킹 필드

프로젝트 Kotlin 버전이 지원하면 내부 변경 가능한 / 외부 읽기 전용 계약을 명확히 표현하는 경우 검토한다.

```text
Aggregate 내부 MutableList + 외부 List view
observable/internal 상태 + public 읽기 전용 API
```

지원하지 않는 버전에서는 기존 `_items` + 읽기 전용 속성 패턴을 유지한다.

## 널 안전성과 Java 상호 운용

- 부재 가능성은 `T?`로 표현하고 public Kotlin API에서 `Optional<T>`를 기본값으로 사용하지 않는다.
- `!!`는 기본 금지에 가깝게 취급한다.
- Java platform 타입은 application/domain 안으로 퍼뜨리지 말고 경계에서 nullable/non-null 계약을 정규화한다.
- smart cast, safe-call, Elvis, `requireNotNull`/`checkNotNull` 중 의미에 맞는 방식을 사용한다.
- `requireNotNull`은 caller input/precondition, `checkNotNull`은 internal 상태 invariant 성격을 우선 고려한다.
- null을 빈 문자열/0/empty 컬렉션과 임의로 동일시하지 않는다.

`!!` 허용은 외부 framework/library 계약이 실제로 non-null인데 Kotlin 타입으로 표현되지 않고 대체 수단이 과도하게 복잡한 경계에 한정한다. 사용 이유가 diff/context에서 설명 가능해야 한다.

Spring 7+ JSpecify 또는 Java null 허용 여부 애너테이션을 Kotlin이 해석하는 경계에서는 애너테이션 계약을 존중하며 cast/`!!`로 무시하지 않는다.

## 불변성

- local/field는 기본 `val`; 상태 변경이 실제 domain/lifecycle에 필요할 때만 `var`.
- 컬렉션도 외부 계약은 읽기 전용 `List/Set/Map`을 우선한다.
- 변경 가능한 collection/reference를 그대로 외부에 노출하지 않는다.
- `copy()`가 자연스러운 불변 value/DTO에는 `data class`를 적극 검토한다.

## DTO·값 객체·도메인 모델링

### 데이터 클래스

Request/Response/command/query/result/value 성격의 불변 carrier에는 기존 프로젝트 관례와 맞으면 `data class`를 우선 검토한다.

단순히 boilerplate를 줄이기 위해 lifecycle/identity entity를 `data class`로 바꾸지 않는다.

### 값 클래스

타입 안전성이 실제 의미를 가지는 단일 값 도메인 타입에 `@JvmInline value class`를 검토한다.

예:

```text
AccountId / AssetId / OrderId
Money 단위가 이미 별도 amount/currency 모델로 합의된 경우의 좁은 scalar 래퍼
```

다음 경계에서는 먼저 호환성을 확인한다.

```text
JPA 엔티티 식별자 매핑
Jackson serialization/deserialization
Spring 설정 binding
reflection/generic 프레임워크
Java 호출 API
```

프레임워크 호환성 때문에 반복 adapter/converter가 과도해지면 primitive/string 래퍼를 강제하지 않는다.

### 봉인 클래스와 인터페이스

닫힌 상태 집합, 도메인 result, 도메인 오류 category에는 sealed hierarchy를 우선 검토한다. `when`은 가능한 경우 exhaustive하게 작성하고 의미 없는 `else`로 새 subtype 누락을 숨기지 않는다.

`enum class`로 충분한 단순 상수 집합을 sealed hierarchy로 과설계하지 않는다.

## JPA Entity 규칙

JPA Entity는 기본적으로 일반 `class`를 사용한다.

- Entity를 기본적으로 `data class`로 만들지 않는다.
- `equals/hashCode/toString/copy/componentN`이 영속성 identity/lazy association/lifecycle에 미치는 영향을 확인한다.
- proxy/open/no-arg 요구는 수동 `open`/dummy 생성자 도배보다 프로젝트가 사용하는 `kotlin-spring` / `kotlin-jpa` 컴파일러 플러그인을 우선한다.
- 플러그인이 없는 기존 프로젝트에 작업 범위 밖으로 dependency/plugin을 자동 추가하지 않는다.
- Entity 속성 변경 가능성과 생성자 접근 범위는 동일 프로젝트의 JPA 관례를 우선한다.

## Spring 의존성 주입과 클래스 상속 허용

Spring 컴포넌트는 생성자 injection을 기본으로 한다.

```kotlin
@Service
class AssetService(
    private val assetRepository: AssetRepository,
)
```

- 필드 주입을 새로 도입하지 않는다.
- DI 목적으로 `lateinit var`를 기본 사용하지 않는다.
- Kotlin class/method가 final이라는 이유로 애플리케이션 코드에 `open`을 광범위하게 직접 추가하지 않는다.
- Spring proxy가 필요한 프로젝트는 기존 `kotlin-spring` / all-open 설정을 확인한다.

## 애너테이션 적용 위치

Validation/JPA/Jackson/DI 등 애너테이션 대상이 runtime/reflection 의미를 바꾸는 경우 대상을 의식적으로 선택한다.

```text
@field:
@get:
@param:
@set:
@all:
```

- 모든 애너테이션에 기계적으로 `@field:`를 붙이지 않는다.
- Kotlin 2.4의 애너테이션 default 대상 변화가 프로젝트 프레임워크 동작과 충돌할 수 있으면 명시적 use-site 대상을 사용한다.
- 기존 validation/Jackson 관례가 있으면 동일 방식이 우선이다.

## 범위 함수

의미가 분명할 때만 사용한다.

```text
apply → receiver 설정/초기화
also  → receiver를 유지하는 부수효과
let   → nullable/local transform
run   → receiver 기반 계산 결과
with  → 이미 가진 receiver의 여러 member 접근
```

- 범위 function 중첩을 기본적으로 피한다.
- `it`와 `this`가 여러 겹 겹쳐 receiver/값을 추적하기 어려우면 명시적 로컬 variable/function으로 바꾼다.
- 한 줄을 줄이기 위한 체이닝보다 control/data flow 가독성을 우선한다.

## 확장 함수

- 타입 자체에 자연스럽게 귀속되는 변환/행동이고 의존성이 숨겨지지 않을 때 사용한다.
- repository/network/config 같은 외부 의존성을 확장 뒤에 숨기지 않는다.
- broad package의 공용 확장 난립을 피하고 bounded package/module에 둔다.
- 기존 member/API와 혼동되는 이름을 만들지 않는다.

## 코루틴과 Flow

Kotlin이라는 이유만으로 `suspend`/`Flow`를 자동 도입하지 않는다.

```text
Spring MVC + JDBC/JPA → blocking stack 유지가 기본
WebFlux/R2DBC/coroutine-native 연동 → coroutine/Flow 검토
```

- blocking JPA/JDBC 호출을 `suspend`로 감싼 것만으로 non-blocking이라고 간주하지 않는다.
- structured concurrency를 유지하고 생명주기 밖 `GlobalScope` 신규 사용을 금지한다.
- 작업 분배기 전환은 실제 blocking/CPU 특성 근거가 있을 때만 한다.
- 트랜잭션 경계와 coroutine 문맥 전파를 확인한다.
- cancellation을 일반 Exception으로 삼켜버리지 않는다.

## KSP / kapt

신규 processor 선택 정책:

```text
processor가 KSP 지원 → KSP 우선
KSP 미지원          → kapt/기존 방식 유지
기존 kapt 프로젝트   → 관련 없는 마이그레이션 금지
```

KSP 사용을 위해 framework/library를 임의 교체하거나 버전 업그레이드를 강제하지 않는다. KSP와 kapt가 병행되는 기존 마이그레이션 단계면 현재 모듈 관례를 유지한다.

## 직렬화와 Jackson

- Spring/Jackson 프로젝트에서 Kotlin DTO serialization이 필요하면 기존 Jackson Kotlin 모듈 설정을 확인한다.
- nullable/default parameter 의미를 API 계약과 맞춘다.
- absent와 explicit `null`을 동일 취급하면 안 되는 API에서는 serializer/deserializer/config 동작을 확인한다.
- `lateinit`, platform 타입, unchecked cast로 deserialization 문제를 숨기지 않는다.

## 동등성·복사·구조 분해

- 도메인 identity와 값 equality를 구분한다.
- `data class.copy()`가 invariant를 우회할 수 있는 도메인 객체에는 `data class` 사용 자체를 재검토한다.
- destructuring이 변수 의미를 흐리면 명시적 속성 접근을 사용한다.
- position 기반 destructuring에 도메인 의미를 과도하게 의존하지 않는다.

## 명명 규칙·KDoc·공개 API

Kotlin 공식 관례와 프로젝트 기존 스타일을 따른다.

- class/interface/object/type alias: PascalCase
- function/property/local: camelCase
- package: 밑줄 없는 소문자를 기본으로 하되 기존 package 관례 우선
- public/protected API는 library/module 관례가 요구하면 명시적 반환 타입과 KDoc을 작성한다.
- private/internal 구현의 자명한 타입까지 기계적으로 explicit type/KDoc을 강제하지 않는다.
- KDoc은 구현 번역보다 계약, 제약, 이유, 예외/호환성 정보를 우선한다.

## Java와 Kotlin 혼용 프로젝트

- Java와 Kotlin을 서로 다른 first-class 언어 기능으로 취급한다.
- Kotlin diff에는 `dev-kotlin-guidelines`, Java diff에는 `dev-java-guidelines`를 적용한다.
- 공유 공개 API에서 SAM, checked 예외, null 허용 여부, default argument, overload/JVM name, 컬렉션 mutability 등 상호 운용을 확인한다.
- Kotlin idiom을 이유로 Java caller 계약을 조용히 깨지 않는다.

## Spring 기능와의 관계

```text
dev-kotlin-guidelines
  → Kotlin 버전 / idiom / null-safety / 상호 운용 / 컴파일러 플러그인 / coroutine

dev-spring-feature
  → Spring 계층 / 응답 / 트랜잭션 / 컴포넌트 관례

dev-spring-data
  → JPA / 저장소 / QueryDSL / Converter / 영속성
```

같은 규칙을 여러 스킬에 복제하지 않는다. Kotlin + Spring/JPA 작업은 필요한 기능을 조합한다.

## Review 위험 신호

다음은 diff에서 반드시 의도를 확인한다.

```text
!! 신규 사용
엔티티 데이터 클래스
변경 가능한 컬렉션의 외부 노출
과도한 범위 함수 중첩
플랫폼 타입 전파
unchecked cast로 null/type 문제 은폐
Spring DI를 문맥 parameter/lateinit으로 대체
JPA/JDBC 위에 근거 없는 suspend/Flow
GlobalScope
Experimental 언어 기능 opt-in 신규 추가
KSP/kapt/framework 버전 동시 변경
애너테이션 use-site 대상 변경
값 class를 persistence/serialization 경계에 신규 투입
```

## JUnit 한글 표시명 — 필수

Java/Kotlin의 신규·변경 JUnit 테스트는 `/opt/data/shared/references/jvm-test-display-name-policy.md`를 적용한다. JUnit Jupiter 테스트 메서드와 신규 클래스/그룹에는 `@DisplayName("한글 설명")`을 반드시 작성한다. 기존 메서드·패키지·테스트 엔진은 유지하며 영어 표시명 관례만으로 생략하지 않는다. Parameterized/Repeated/Dynamic 테스트의 표시명과 JUnit 4 미지원 처리도 이 단일 정책을 따른다. Kotlin backtick 이름만으로 대체하지 않고, 무관한 테스트 일괄 변경이나 의존성 업그레이드는 하지 않는다.

## 검증 및 근거

Kotlin 변경 handoff에는 필요할 경우 다음을 남긴다.

```text
스킬: dev-kotlin-guidelines
Detected Kotlin 버전 / 언어 수준
JVM 대상 / 빌드 도구
Spring/JPA 컴파일러 plugins
Annotation processing: KSP | kapt | none
Blocking/Reactive stack
Java 상호 운용 경계
의도적으로 달리 구현한 부분
Verification
```
