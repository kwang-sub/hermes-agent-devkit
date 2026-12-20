# Postman 컬렉션 참고 자료

`dev-api-docs`가 Postman Collection을 생성하거나 갱신할 때 사용하는 로컬 기준이다.

실제 API 소스 계약과 기존 프로젝트의 collection/environment 구조를 항상 우선한다.

## 기본 구조

기존 Collection이 없을 때의 기본 grouping 후보:

```text
Collection
├─ Auth
├─ <Domain A>
│  ├─ Create
│  ├─ Get
│  ├─ Search
│  ├─ Update
│  └─ Delete
└─ Variables
```

실제 프로젝트에 이미 folder/group 관례가 있으면 그대로 유지한다.

## Variable 정책

가능하면 reusable environment/collection variable을 사용한다.

```text
baseUrl
accessToken
refreshToken  # 실제 API에서 필요할 때만
resourceId    # 반복 테스트에 유용할 때만
```

규칙:

- 실제 credential/token 값을 저장소에 저장하지 않는다.
- 예시 token이 필요하면 명백한 placeholder를 사용한다.
- localhost/port도 기존 프로젝트 환경이 있으면 재사용한다.

## 요청 계약

각 요청은 실제 소스와 일치해야 한다.

```text
HTTP 메서드
URL / Path
경로 매개변수
쿼리 매개변수
Headers
인증
요청 본문
```

Request body 예시는 실제 DTO field/type/validation과 어긋나지 않게 작성한다.

## 응답 예시

가능하면 다음을 포함한다.

```text
대표 성공 응답
대표 검증 오류
대표 business/not-found 오류
인증 관련 오류 (실제 엔드포인트에 해당할 때)
```

API에 공통 Response 래퍼가 있으면 success/error 예시 모두 해당 래퍼를 반영한다.

## OpenAPI와 BOTH 방식의 일관성

OpenAPI와 Postman을 함께 만들 때 어느 문서도 다른 문서를 판단 기준으로 간주하지 않는다.

```text
애플리케이션 소스 Contract
    ├─ OpenAPI
    └─ Postman
```

두 산출물에서 다음이 동일한지 확인한다.

```text
method/path
parameter name/type
required/optional
요청 본문
success status/response
known 오류 계약
인증 방식
```

## 유효성 검사 목록

```text
[ ] Collection JSON이 유효함
[ ] 모든 URL이 실제 route와 일치
[ ] required header/auth가 반영됨
[ ] secret/raw token 없음
[ ] 요청 본문 예시가 DTO와 일치
[ ] success/error 응답이 실제 계약과 일치
[ ] OpenAPI 동시 생성 시 두 문서 계약 일치
```
