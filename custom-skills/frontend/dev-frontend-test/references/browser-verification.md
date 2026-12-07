# 브라우저 검증 참고

기존 프로젝트의 Playwright/Cypress/Storybook runner 또는 Hermes 공식 브라우저 기능을 우선한다. UI 동작, 반응형, 접근성, 실제 디자인 비교 중 변경과 직접 관련된 검증만 선택한다. 전체 디바이스·Dialog·다운로드·클립보드 사전 검사나 별도 증적 JSON은 필요하지 않다.

- 프로젝트가 사용하는 package manager와 scripts를 사용한다. Windows bind mount는 기존 안전한 Linux 실행 경로를 우선한다.
- 승인한 제품 주소와 이번 검증이 소유한 탭/세션만 사용한다. 기존 사용자 탭을 일괄 조작하거나 닫지 않는다.
- Dialog의 승인/거절은 실제 공식 응답 및 제품 결과로 판정한다. 소유하지 않은 탭이나 인증된 서비스의 데이터를 임의로 변경하지 않는다.
- 환경 문제나 미지원 동작은 사실대로 미실행 또는 실패로 기록하고 가능한 다른 검증을 진행한다. fixture와 제품 검증 결과는 구분한다.
- 비밀번호, cookie, token 및 개인정보를 캡처·로그에 노출하지 않는다.

`ui-runtime.md`, `managed-dialog-policy.md`의 기존 DevKit adapter/Probe는 필요한 경우에만 사용하는 진단 도구다. 공식 Hermes 자체 브라우저 경로나 기존 제품 테스트를 대체하는 필수 경로가 아니다.
