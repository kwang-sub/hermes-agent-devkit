---
name: dev-spring-test
description: Spring·JPA 변경 위험에 맞춰 프로젝트의 기존 도구와 작성 방식으로 테스트한다.
version: 0.4.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, coder, spring, test, junit, kotest, mockito, mockk, data-jpa]
    related_skills: [dev-spring-feature, dev-spring-data]
    requires_tools: [terminal]
---

# dev-spring-test

Spring/Spring Data JPA 작업의 테스트 생성·수정·검증에 적용한다.

프로젝트의 기존 테스트 도구와 작성 방식을 확인하고 `/opt/data/shared/references/project-pattern-rules.md`를 따른다.

사용자가 테스트 주도 개발을 요청했거나 프로젝트가 TDD를 채택했다면 `test-driven-development`의 절차를 적용한다. 의도한 이유로 테스트가 실패하는지 확인하고 최소 구현으로 통과시킨 뒤 구조를 정리해 다시 검사한다. 환경 오류는 기능 실패의 증거로 쓰지 않는다. 기존 테스트 실행만 요청받았다면 이 절차를 추가하지 않는다.

## 작업 전 확인

```text
JUnit / Kotest
Mockito / MockK
AssertJ / Kotlin assertions
@SpringBootTest / @WebMvcTest / @DataJpaTest 사용 방식
fixture/factory/builder 관례
test 명명 / display name
test package 위치
Testcontainers 사용 여부
DB test profile/config
```

새 테스트 라이브러리를 편의상 추가하지 않는다.

## 테스트 선택

변경 위험에 가장 가까운 테스트부터 작성한다.

```text
순수 domain/service logic → unit test
Controller contract/validation → 기존 MVC/API test 방식
Repository/QueryDSL/mapping → repository/integration test
여러 Spring bean wiring 필요 → 기존 연동 test 방식
```

모든 변경을 무조건 `@SpringBootTest`로 검증하지 않는다. 반대로 실제 persistence/query 동작을 mock unit test만으로 증명하지 않는다.

## 테스트 작성 원칙

- 백엔드 테스트 작성·수정에는 `/opt/data/shared/references/backend-test-style-policy.md`를 읽고 적용한다. 신규 클래스는 검증 대상과 기존 도구에 맞는 스타일을 선택하고, 기존 테스트 파일은 스타일을 유지한다. 기존 구현 계획에는 선택한 테스트 스타일만 한 줄로 안내한다. 샘플·템플릿이나 별도 승인 절차는 추가하지 않는다.
- 구현 세부사항보다 외부 동작과 계약을 검증한다.
- bug fix에는 가능하면 기존 실패를 재현하는 회귀 test를 추가한다.
- validation/error 응답 변경은 성공 케이스와 실패 계약을 함께 확인한다.
- QueryDSL/Repository 변경은 조건 조합, paging/order, null/empty edge case, duplicate/join 영향을 확인한다.
- mocking은 필요한 경계에만 사용하고 실제 프레임워크 동작 검증이 필요한 곳을 과도하게 mock하지 않는다.

## JPA / Query 검증

`dev-spring-data`와 함께 사용하면 다음을 추가 확인한다.

```text
Method Query 결과 정확성
QueryDSL 동적 조건 조합
Entity ↔ DB round-trip
AttributeConverter null/legacy 값
fetch/join으로 인한 duplicate
N+1 가능성에 대한 실행 근거
```

## 공통 샘플을 참고한 변경의 검증

Converter·암호화·예외·OpenAPI 샘플이 실제 사용된 경우에만 `/opt/data/shared/references/samples/spring/README.md`, `ADAPTATION.md`, `compatibility.md` 및 해당 테스트를 읽는다. 기존 프로젝트 구성·테스트 프레임워크가 샘플보다 우선한다. Java/Python 등에 포팅했다면 그 환경에서 실제 테스트하고 Kotlin 샘플 검증 결과를 대신 사용하지 않는다.

- 암호화: null/빈 값, 기존 저장값, tamper/wrong key, 등록된 Converter 주입, flush/clear 후 재조회, 다른 필드 수정 뒤 재저장.
- 해싱: 명시적 원문 해싱·일치 검증, 재해시 경계, 성공/예외 시 민감 배열 정리.
- 예외: code/HTTP/body 일치, 검증과 JSON 오류, 프레임워크 상태/headers, 민감정보 비노출, 필요 시 필터 401/403.
- 문서: 실제 OpenAPI 생성과 parser 검증, 기존 response/ref/schema/examples 보존, idempotence. 소스 애너테이션만 보고 문서 PASS 선언 금지.

샘플은 전체 복사나 새 테스트 의존성 자동 추가의 근거가 아니다. 실행 명령·대상 버전·실패/미실행 사유를 구분하고 실제 운영 DB/인증/키 관리까지 검증됐다고 확대하지 않는다.

## JUnit 한글 표시명 — 필수

Java/Kotlin의 신규·변경 JUnit 테스트는 `/opt/data/shared/references/jvm-test-display-name-policy.md`를 적용한다. JUnit Jupiter 테스트 메서드와 신규 클래스/그룹에는 `@DisplayName("한글 설명")`을 반드시 작성한다. 기존 메서드·패키지·테스트 엔진은 유지하며 영어 표시명 관례만으로 생략하지 않는다. Parameterized/Repeated/Dynamic 테스트의 표시명과 JUnit 4 미지원 처리도 이 단일 정책을 따른다. Kotlin backtick 이름만으로 대체하지 않고, 무관한 테스트 일괄 변경이나 의존성 업그레이드는 하지 않는다.

## 검증 및 근거

변경한 파일의 오류 원인이 불분명하고 IntelliJ를 사용할 수 있으면 `/opt/data/shared/references/jetbrains-code-analysis.md`를 참고한다. IDE 진단과 실제 테스트 결과를 구분한다.

```text
스킬: dev-spring-test
확인한 테스트 도구
관례를 확인한 자료
Tests Added / Updated
실행한 명령
Passed / Failed / Not Run
실행하지 않은 이유
남은 위험
```

## 불변식

- 테스트를 통과시키기 위해 운영 환경 동작을 요구사항 밖으로 변경하지 않는다.
- flaky test를 삭제/skip/disable해서 성공으로 만들지 않는다.
- 기존 테스트 실패가 작업 변경과 무관하면 사실과 영향 범위를 구분해 보고한다.
