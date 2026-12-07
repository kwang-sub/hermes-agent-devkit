# 네이티브 대화상자 검증

DevKit은 Hermes의 공식 브라우저와 Dialog 정책을 수정하지 않는다. Dialog 검증이 실제 변경 범위에 포함될 때만 프로젝트의 기존 테스트 runner 또는 공식 Hermes 응답 경로를 사용한다. `must_respond` 정책이 실제로 지원되는지 확인하고 승인/거절 결과와 제품 동작을 함께 확인한다. 기존 환경이 자동 응답을 하거나 명시적 정책을 지원하지 않는 경우 해당 검증을 미실행/미지원으로 보고한다. 보안 설정을 해제하거나 다른 사용자 세션에 접근하지 않는다.

기존 `verify_browser_dialog_runtime.py`, `probe_managed_dialog.py`, `managed_dialog_evidence.py`는 원인 진단이 필요한 경우에만 승인된 전용 테스트 환경에서 선택적으로 사용할 수 있다. 과거 agent-browser 보정 패치나 고정된 여섯 가지 조합 검증을 설치/업데이트/일반 개발의 선행 조건으로 삼지 않는다.

beforeunload 검증의 경우 실제 사용자 활성화, 변경된 입력, 승인/거절 후 문서 이동과 데이터 보존을 검증한다. 취소/거절을 자동 승인으로 바꾸거나 raw CDP 응답을 공식 Hermes 응답 성공으로 보고하지 않는다. 제품 AC와 공통 fixture의 결과를 구분한다.
