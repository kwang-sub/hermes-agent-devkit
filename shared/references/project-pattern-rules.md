# 프로젝트 관례 확인

이 문서는 개발 작업에서 **대상 프로젝트의 기존 구조와 코드 패턴을 최대한 동일하게 유지**하기 위한 표준 규칙이다.

## 1. 핵심 원칙

새 코드는 먼저 현재 프로젝트를 읽고, 이미 존재하는 동일/유사 구현을 참조로 사용한다.

```text
명시된 사용자/Task 정책
        ↓
대상 프로젝트의 기존 구조·명명·구현 패턴
        ↓
Common Coding / Implementation Decision Rules
        ↓
DevKit의 stack/capability 참조
        ↓
일반적인 프레임워크 best practice
```

- 사용자가 명시한 정책은 기존 코드보다 우선한다. 단, 기존 코드와 충돌하면 주변 코드를 대규모로 바꾸지 말고 충돌 사실과 최소 적용 방법을 기록한다.
- package/module 구조, class/file 명명, 의존성 사용 방식, DTO/Entity/Service/Repository 배치, exception/validation/test 관례는 대상 프로젝트를 우선한다.
- 기존 패턴이 단순히 오래됐다는 이유로 architecture, library, 명명, 응답 계약을 임의 현대화하지 않는다.
- 기존 방식에 실제 정확성, security, 성능, maintainability 문제가 있더라도 요구 범위를 넘어 조용히 고치지 않는다. 필요한 경우 근거와 대안을 제시하고 사용자 결정 후 반영한다.
- 새 abstraction/dependency가 필요하면 `/opt/data/shared/references/implementation-decision-rules.md`의 구현 필요성 사다리로 기존 대안을 먼저 검토한다.

## 2. 작업 전 탐색

변경 범위와 관련된 항목만 다음에서 선택해 확인한다. 작은 변경에 전체 계층 탐색을 강제하지 않는다.

```text
build/dependency file
소스 root와 package/module 구조
동일 또는 유사 기능 1~3개
Controller/API 경계
Service/Application 계층
Repository/Data access
Entity/Model/Domain 객체
Request/Response DTO
공통 Response/Error 규격
Validation/Exception 처리
테스트 위치와 프레임워크
프로젝트별 instruction/AGENTS 파일
```

파일 이름만 보고 추정하지 않고 실제 호출 흐름과 사용 위치를 확인한다.

구현 방향을 바꿀 수 있는 가정은 source/config/기존 구현으로 확인 가능한 것부터 근거로 닫고, product/architecture 의도가 필요한 선택만 Open Question으로 남긴다.

### 같은 세션에서 재확인할 범위

조사한 경로와 그 경로에서 확인한 사실을 대화 안에서 연결해 둔다. 예를 들어 `backend/build.gradle.kts`에서 알아낸 테스트 명령과 `OrderServiceTest.kt`에서 본 테스트 작성 관례는 서로 다른 근거를 갖는다. 둘 중 하나가 바뀌어도 다른 근거가 유효하면 함께 조사할 필요가 없다. 별도 분석 파일이나 캐시를 만들지 않는다.

| 상황 | 확인할 범위 |
|---|---|
| 같은 세션·루트·작업 트리·브랜치·모듈에서 후속 요청 | 기존 근거가 유효하면 새 대상과 아직 보지 않은 참조만 읽는다. |
| 커밋 이동 또는 작업 중 편집 | 이전 기준점부터 달라진 파일과 스테이징·미스테이징·미추적 변경 중 근거에 영향을 주는 부분을 확인한다. 이전부터 바뀌어 있던 파일은 상태 표시만으로 내용이 같다고 판단하지 않는다. |
| 적용되는 `AGENTS.md` 추가·수정·삭제 | 변경된 지시의 적용 경로와 충돌 여부를 확인하고 그 지시가 영향을 주는 판단만 갱신한다. |
| 빌드·의존성·잠금 파일 변경 | 상위 공통 설정과 해당 모듈에 미치는 영향을 확인한다. 버전·빌드·테스트 명령 등 바뀐 부분을 갱신한다. |
| 일반 소스·테스트 수정 | 해당 구현과 호출부·테스트를 확인한다. 기존 관례를 보여 주던 코드가 바뀌었으면 그 관례도 다시 확인한다. |
| 세션·대상 전환, 근거 누락·실패, 사용자의 재분석 요청 | 요청 범위에서 다시 조사한다. Git이 없으면 실제 경로와 관련 파일의 현재 내용으로 판단한다. |

기존 감지 결과가 있고 설정 변경 여부만 불확실하면 `dev-project-pattern` 스킬 디렉터리에서 `python3 scripts/detect_capabilities.py --repo "<기존 대상 절대 경로>" --fingerprint-only --json`을 사용할 수 있다. 이 명령도 파일을 탐색하고 읽으므로 매 요청에 실행하지 않는다. 변경을 이미 확인했다면 필요한 설정을 바로 읽는다.

지문은 감지기 버전과 탐색한 파일의 상대 경로·내용을 반영한다. 루트 경로·브랜치·`AGENTS.md`·일반 소스는 포함하지 않는다. 탐색은 지정 경로 아래 3단계까지만 진행하므로 깊은 모듈은 별도로 확인한다. 읽지 못했거나 입력 목록에 없는 파일은 지문이 같아도 유효성이 확인되지 않는다. 테스트 결과와 현재 접속·권한·Git 상태는 별도로 검증한다.

## 3. 참고 자료 선택

새 산출물마다 가능한 한 가장 가까운 기존 참조를 선정한다.

예:

```text
새 User 조회 API
→ 기존 Book 조회 API의 Controller/Service/DTO/Repository 패턴 확인

새 Entity 필드
→ 같은 모듈의 Entity mapping/naming/nullability 패턴 확인

새 검증
→ 기존 Request DTO와 GlobalExceptionHandler의 검증 오류 표현 확인
```

서로 다른 패턴이 공존하면 다음 순서로 선택한다.

1. 같은 module/domain의 최신 사용 패턴
2. 실제 호출이 많은 active 패턴
3. 현재 작업과 구조적으로 가장 유사한 패턴
4. 그래도 결정할 수 없으면 임의 통일하지 말고 conflict를 보고한다.

## 4. 개선 제안 조건

다음 변화는 요구사항에 직접 포함되지 않았다면 자동 적용하지 않는다.

```text
package/layer 재구성
architecture 변경
새 abstraction 도입
공통 response/error 계약 교체
library/dependency 추가 또는 교체
대규모 명명 변경
기존 native/legacy 구현의 광범위한 마이그레이션
관련 없는 refactor/formatting
```

개선이 필요하면 다음 형식으로 남긴다.

```text
기존 구현 방식:
Observed Problem:
Proposed Improvement:
Benefits / Trade-offs:
Required 범위:
결정할 사항:
```

## 5. 구현 근거

변경에 영향이 있는 경우 다음 항목 중 필요한 근거만 간단히 기록한다. 별도 handoff 문서나 고정 형식을 요구하지 않는다.

```text
관례를 확인한 자료: <재사용한 기존 파일/클래스>
Preserved Conventions: <package/naming/response/test 등>
의도적으로 달리 구현한 부분: <없으면 None>
Improvement Deferred: <있으면 이유와 제안>
```

새 abstraction/dependency를 추가했다면 기존 대안이 충분하지 않았던 근거와 검증도 함께 남긴다.

자체 검토 단계는 새 코드가 임의의 새 스타일을 만들지 않았는지 확인하고, 차이가 있다면 요구사항 또는 명시적 정책으로 설명되는지 검증한다.

## 6. 공통 샘플과 언어별 적용

Converter·암호화·예외·OpenAPI 관련 참고 구현이 필요할 때만 `/opt/data/shared/references/samples/README.md`의 카탈로그를 확인한다. 기존 프로젝트 구성이 샘플보다 우선한다. 기존 구현을 재사용하고 부족한 책임만 최소 보완하며 전체 샘플을 자동 복사하지 않는다.

Kotlin 예시라도 Java/Python 등에서는 대상 언어·프레임워크의 기존 관례를 따르고 책임·동작 계약만 최대한 유지한다. JPA/Controller/Service 계층이나 클래스 수를 기계적으로 복제하지 않는다. 공통 샘플의 `ADAPTATION.md`를 먼저 읽고 실제 읽은 경로·기존 구성·차이와 이유·대상 언어에서의 검증을 기록한다. 이 안내는 기존 승인 흐름을 대체하거나 별도 gate를 추가하지 않는다.
