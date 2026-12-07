# 스택별 선택적 개발 스킬

실제 target 버전·프로젝트 관례가 우선이다. 필요한 스킬만 읽고 모든 하위 스킬을 자동 로드하지 않는다.

- `backend`: `dev-spring-feature`
- `backend-data`: `dev-spring-data`
- `frontend`: `dev-frontend-feature`
- `data`: `dev-data-feature`
- `data-migration`: `dev-db-migration`
- `infrastructure`: `dev-infra-topology`
- `api-specification`: `dev-api-spec`
- `api-contract`: `dev-api-contract`

Java/Kotlin/TypeScript는 각 language guideline, 기술 버전 확인은 `dev-docs-reference`, 선택적 전체 자체 검토는 `dev-change-review`를 사용한다.

에러 로그나 코드 동작을 분석할 때는 확인한 사실과 추정을 구분한다. 공식 문서에 근거한 판단에는 해당 버전의 문서 URL을 함께 적는다.
