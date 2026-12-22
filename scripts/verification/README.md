# 역할 독립 Maven·Gradle 검증

이 폴더가 표준 구현이다. 이미지의 `/opt/devkit/scripts/verification/`에 그대로 설치한다. engine은 `/opt/devkit/custom-skills/_lib/process_execution.py`를 사용한다. 더 이상 Coder/Reviewer 디렉터리에 복사본을 유지하지 않는다.

프로젝트의 기존 toolchain과 승인된 명령, 명시적인 `--scope-path`를 사용한다. `*_verification_cached.py`는 성공한 동일 request/scope의 증거만 재사용한다. 외부 환경·시간에 의존하면 `--no-reuse`를 지정한다. 코드/테스트/build/toolchain 변경과 실행 중 소스 변경은 이전 PASS를 무효화한다. 환경변수의 과거 작업 ID는 캐시 namespace의 선택적 값일 뿐 작업·Worker 소유권이 필요하지 않다.

`verification_common.py`는 검증 범위와 저장된 결과를 확인한다. Maven과 Gradle은 각자 빌드 설정 파일을 지정한다. 공통 모듈이나 해당 도구의 캐시 스크립트가 바뀌면 같은 요청도 처음 한 번은 새로 검증한다.

Maven은 `hermes-maven`, Gradle은 `hermes-java`를 통한 Linux 산출물·캐시 격리와 실행 제한을 유지한다. 기능 테스트가 필요한 변경은 compile PASS만으로 검증 완료 처리하지 않는다.

## 캐시 회귀 테스트

저장소 루트에서 아래 명령을 실행한다. 임시 작업 폴더와 모의 빌드로 캐시 재사용, 강제 재검증, 입력 변경과 실패 처리를 확인한다.

```bash
python3 -m unittest discover -s scripts/verification/tests
python3 scripts/test_maven_verification_cached.py
python3 scripts/test_verification_runtime_contract.py
```
