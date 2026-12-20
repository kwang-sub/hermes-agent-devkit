# Java 공식 지침

이 문서는 `dev-java-guidelines`의 상세 판단 근거다. Oracle Java SE 문서와 OpenJDK JEP에서 확인되는 언어/API 의미를 프로젝트 관례 우선 원칙에 맞게 적용한다.

검토 기준: Java SE / JDK 26 documentation, 2026-09-11.

> 이 기준은 신규 프로젝트의 Java 버전을 26으로 강제하지 않는다. 실제 구현에서는 대상 프로젝트의 대상 Java 버전과 framework/toolchain 호환성을 먼저 확인한다.

## 공식 근거

- Oracle Java Language Changes Summary: https://docs.oracle.com/en/java/javase/26/language/java-language-changes-summary.html
- Oracle Record Classes: https://docs.oracle.com/en/java/javase/26/language/records.html
- Oracle Sealed Classes: https://docs.oracle.com/en/java/javase/26/language/sealed-classes-interfaces.html
- Oracle Pattern Matching: https://docs.oracle.com/en/java/javase/26/language/pattern-matching.html
- Oracle Pattern Matching with switch: https://docs.oracle.com/en/java/javase/26/language/pattern-matching-switch.html
- Oracle Record Patterns: https://docs.oracle.com/en/java/javase/26/language/record-patterns.html
- Oracle Optional API: https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/util/Optional.html
- Oracle Unmodifiable Collections: https://docs.oracle.com/en/java/javase/26/core/creating-immutable-lists-sets-and-maps.html
- Oracle Virtual Threads: https://docs.oracle.com/en/java/javase/26/core/virtual-threads.html
- OpenJDK JEP 444 Virtual Threads: https://openjdk.org/jeps/444

## 언어 기능의 안정성

기본 정책:

```text
Stable + 대상 Java에서 지원
→ 프로젝트 관례와 가독성에 맞으면 사용 가능

Preview / Incubator
→ 기존 프로젝트가 이미 명시적으로 enable한 경우가 아니면 신규 도입 금지
→ `--enable-preview` 또는 incubator 모듈을 작업 범위 밖에서 추가하지 않는다

최신 JDK에서만 지원
→ 대상 Java를 올려서 사용하지 않는다
```

Java 26 공식 문서에도 primitive types in patterns/switch 같은 기능은 Preview로 남아 있다. 최신 문서에 존재한다는 이유만으로 운영 환경 기본 문법으로 취급하지 않는다.

대표 Stable 도입 시점:

```text
Java 10  로컬 variable 타입 inference (`var`)
Java 14  switch expressions
Java 15  text blocks
Java 16  record classes / 패턴 matching for instanceof
Java 17  sealed classes
Java 21  패턴 matching for switch / record patterns / virtual threads
```

## `var`

`var`는 타입을 숨기기 위한 문법이 아니라 로컬 variable 타입 inference다.

권장:
- 우변만으로 타입과 의미가 명확하고 중복 타입 표기를 줄일 때 사용한다.
- generic factory/긴 타입처럼 명시 타입이 오히려 읽기 어려운 로컬 variable에서 검토한다.

피함:
- 메서드 call 결과의 의미/타입이 이름만으로 불명확한 경우.
- primitive/boxed/numeric conversion 차이를 숨기는 경우.
- public 필드, parameter, 반환 타입을 `var`처럼 추론형 계약으로 바꾸려는 시도.

## 레코드

Oracle은 record를 단순 데이터 묶음을 간결하게 모델링하는 특수 class로 설명한다. record 컴포넌트는 final이며 accessor, 표준 생성자, equals/hashCode/toString이 자동 생성된다.

기본 후보:
- 불변 request/response DTO
- command/query/result carrier
- 독립적인 불변 tuple/data aggregate

자동 적용하지 않음:
- JPA Entity / 영속성 identity 객체
- 프레임워크가 no-arg constructor/proxy/subclassing/mutable 속성을 요구하는 타입
- identity 기반 equals/hashCode 의미가 필요한 도메인 entity
- serialization/API 계약을 깨뜨릴 수 있는 기존 public class

기존 class를 record로 바꾸는 것은 style-only 리팩토링이 아니라 constructor/accessor/equality/serialization 호환성 변경 가능성이 있는 작업으로 본다.

## 봉인 클래스와 인터페이스

Oracle/JLS는 sealed hierarchy를 도메인의 가능한 종류를 닫힌 집합으로 모델링하는 용도로 설명한다.

검토 대상:
- 고정된 도메인 result/error/state/type family
- permitted subtype 전체를 compile time에 관리할 의미가 있는 hierarchy
- exhaustive `switch`와 결합해 누락 case를 줄일 수 있는 경우

피함:
- 확장 point/plugin SPI처럼 외부 확장이 필요한 hierarchy
- 단순 코드 reuse 목적으로 hierarchy를 닫는 경우
- 프레임워크 proxy/subclass 요구와 충돌하는 타입

## 패턴 매칭과 switch

지원 Java 버전에서 Stable인 패턴 matching을 사용하면 명시적 cast와 중복 타입 check를 줄일 수 있다.

권장:
- `instanceof Type value`로 바로 narrowing 가능한 경우
- sealed hierarchy의 exhaustive `switch`
- record 패턴으로 구조 분해가 실제 로직을 더 명확하게 만드는 경우

피함:
- 기존 단순 분기가 더 읽기 쉬운데 최신 문법 시연을 위해 변경
- 긴 guarded switch에 업무 로직을 몰아넣어 메서드 책임이 커지는 경우
- Preview 패턴 기능을 운영 환경 기본으로 도입

## Optional

Oracle Optional API Note 기준으로 `Optional`은 주로 "결과 없음"을 명확히 표현하는 **메서드 반환 타입** 용도다.

기본 규칙:
- 조회/계산 결과 부재가 정상적인 결과일 때 반환 타입 후보.
- `Optional` 변수 자체는 `null`이면 안 된다.
- `Optional.get()`보다 의도가 드러나는 `orElseThrow`, `map`, `flatMap`, `ifPresent` 등을 우선 검토한다.

자동 사용하지 않음:
- 모든 nullable field/parameter를 `Optional`로 변환
- JPA Entity 필드 / DTO 필드 / serialization 계약을 근거 없이 Optional로 변경
- `Optional<List<T>>`처럼 empty 컬렉션만으로 충분히 부재 의미를 표현할 수 있는데 중복 wrapping
- `isPresent()` + `get()`을 단순 null-check 대체 패턴으로 반복

## 컬렉션 변경 가능성과 방어적 복사

외부에 변경 권한을 주지 않아야 하는 컬렉션은 대상 Java에서 가능한 경우 `List.copyOf`, `Set.copyOf`, `Map.copyOf` 등 unmodifiable 스냅샷을 검토한다.

주의:
- unmodifiable 컬렉션과 불변 객체 graph는 같은 개념이 아니다. element가 변경 가능한하면 컬렉션 내부 상태가 관찰상 바뀔 수 있다.
- `Collections.unmodifiableList` 계열은 backing 컬렉션의 읽기 전용 view이므로 backing 컬렉션 변경이 보인다.
- 변경이 빈번한 내부 working 컬렉션까지 모두 불변 copy로 만들지 않는다.
- defensive copy 비용과 ownership/lifecycle을 고려한다.

기본 판단:

```text
외부에 스냅샷 전달 / 내부 컬렉션 변경 노출 금지
→ copyOf 계열 검토

동일 backing 상태의 live 읽기 전용 view가 의도
→ unmodifiable view 검토

내부에서 계속 변경되는 working set
→ modifiable 컬렉션 유지
```

## 스트림과 반복문

Stream API는 컬렉션 pipeline을 명확하게 표현할 때 사용한다. `for` loop보다 무조건 우월한 것으로 취급하지 않는다.

- map/filter/reduce 성격의 side-effect 없는 변환은 Stream 후보.
- 복잡한 branching, checked 예외, stateful 변경이 많아 pipeline 가독성이 떨어지면 명시적 loop를 유지한다.
- Stream 내부에서 DB/API/File/Network I/O를 숨겨 반복 I/O/N+1을 만들지 않는다.
- `parallelStream()`은 CPU/ordering/thread-safety/workload 근거 없이 사용하지 않는다.

## 예외

- catch 후 무시하거나 로그만 남기고 정상 성공처럼 진행하지 않는다.
- 광범위한 `catch (Exception)`은 boundary/fallback 등 구체적 이유가 있을 때만 사용한다.
- 원인 예외를 변환할 때 cause를 보존한다.
- checked/unchecked 선택은 기존 project/framework 계약을 우선하며 전역 변환하지 않는다.
- 예외를 일반 control flow로 남용하지 않는다.

## 가상 스레드

Virtual threads는 Java 21에서 final된 기능이며 Oracle/OpenJDK는 **높은 동시성의 blocking I/O workload에서 throughput 확장**을 위한 기능으로 설명한다. 더 빠른 thread가 아니며 latency 개선 기능도 아니다.

검토 조건:
- 대상 Java >= 21
- 많은 동시 task가 대부분 blocking I/O 대기
- framework/application 실행 환경이 virtual thread 사용을 명시적으로 지원하거나 적용 범위가 통제됨
- thread-local, pooling, synchronization, monitoring 영향 검토 완료

금지/주의:
- CPU-bound 작업을 빠르게 만들 목적으로 도입
- virtual thread를 다시 작은 fixed pool로 제한해 장점을 상쇄
- 기존 Executor/transaction/security 문맥 의미를 검토하지 않고 executor만 교체
- 프레임워크 실행 환경 설정 변경을 관련 없는 task에서 자동 적용

application-level fan-out에서 직접 `Executors.newVirtualThreadPerTaskExecutor()`를 사용할 필요가 있다면 생명주기를 명시하고 가능하면 try-with-resources로 종료/대기를 관리한다.

## 불변성과 API 경계

- 변경 가능한 상태가 필요하지 않으면 `final` field/local 참조를 우선 검토한다.
- 공개 API에서 변경 가능한 collection/array를 그대로 노출하지 않도록 관리 책임을 확인한다.
- 불변 데이터 carrier와 변경 가능한 도메인 entity를 같은 규칙으로 취급하지 않는다.
- defensive copy는 실제 mutation/ownership 위험이 있을 때 적용하며, 성능 비용 없는 스타일 규칙으로 취급하지 않는다.

## 중점 검토 사항

자체 검토 단계는 Java diff에서 다음을 우선 확인한다.

```text
unsupported/Preview 언어 기능
record ↔ Entity/framework 호환성
sealed hierarchy의 의도치 않은 확장 차단
Optional field/parameter 남용 또는 Optional 자체 null
Optional.get() 반복
변경 가능한 collection/array 노출
Stream에서 반복 I/O/N+1
근거 없는 parallelStream
catch Exception / swallowed 예외
virtual thread의 CPU-bound 오용 또는 실행 환경 문맥 영향
관련 없는 Java/framework/toolchain 업그레이드
```
