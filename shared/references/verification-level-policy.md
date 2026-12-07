# Risk-based Verification Level Policy

`VERIFICATION_LEVEL_POLICY_V1`은 단일 개발 세션의 위험 기반 검증 기준이다. 사용자 요구 → 프로젝트의 실제 script/CI/AGENTS → 아래 최소 검증 순서로 선택한다. 역할별 Handoff·Kanban ID·Worker 승인은 필요하지 않다.

## 검증 수준

| 수준 | 목적 | 승격 근거 |
|---|---|---|
| STATIC_COMPILE | 현재 toolchain에서 source/test 정합성 확인 | 코드 변경의 최소 기준 |
| TARGETED_TEST | 동작·API·보안·회귀·DB 의미 검증 | 버그 수정, 기존 관련 테스트, 명시된 완료 기준 |
| PACKAGE_BUILD | 배포 산출물·프레임워크 build-time 동작 검증 | build/dependency/resource/bundler/SSR/SSG/배포 변경 또는 사용자 요구 |

compile 성공을 behavior test 성공으로 보고하지 않는다. 적합한 테스트가 없으면 확인 못한 동작과 잔여 위험을 설명한다. 단순히 더 확실해 보인다는 이유로 전체 패키징을 반복하지 않는다. 명시적으로 요구된 package/build 실패는 실제 실패이며, 임의 실행한 불필요한 상위 단계의 실패로 필수 검증 결과를 덮지 않는다.

## 역할 독립 JVM 실행 경로

배포 위치: `/opt/devkit/scripts/verification/`. 저장소 내 대응 위치: `scripts/verification/`. 프로젝트의 JDK와 기존 Wrapper/빌드 명령을 우선한다. Windows bind mount에서는 이미지의 `hermes-java`/`hermes-maven` launcher 및 `/opt/data` 격리로 원본과 캐시를 보호한다. 이미 안전한 Linux-native workspace라면 기존 빌드 명령을 직접 실행할 수 있다. 격리가 필요한 환경에서 원본을 오염시키거나 실제 권한 보호를 우회하지 않는다.

```bash
python3 /opt/devkit/scripts/verification/maven_verification_cached.py \
  --workspace "<build-root>" --wrapper ./mvnw --mode COMPILE \
  --scope-path "<covered-source-or-test>" -- -B -DskipTests test-compile

python3 /opt/devkit/scripts/verification/gradle_verification_cached.py \
  --workspace "<build-root>" --mode TARGETED_TEST --test "<test-selector>" \
  --scope-path "<covered-source-or-test>"
```

세부 timeout/캐시/실패 분류는 실행 helper가 소유한다. `READY`는 toolchain 준비 상태이며 실제 테스트 PASS가 아니다. 동일 명령의 실패를 무제한 재시도하지 않는다. Maven PACKAGE/VERIFY 또는 Gradle artifact task는 PACKAGE_BUILD 근거가 있을 때만 수행한다.

## Node / TypeScript

프로젝트의 기존 package manager, runtime, `package.json`의 typecheck/check/test/build 및 기존 테스트 도구를 우선한다. Windows bind mount에서 Linux 격리를 권장하며 필요 시 `dev-node-dependencies`의 실행/캐시 도구를 선택한다. dependency 변경은 검증 캐시 경로에서 수행하지 않는다. PACKAGE_BUILD는 항상 fresh 검증한다.

## 증거의 유효 범위

변경 범위, toolchain/build 설정 및 검증 명령의 fingerprint가 동일한 PASS만 재사용한다. 코드가 실행 도중 변경되었으면 결과를 무효화한다. FAIL/BLOCKED는 재사용하지 않는다. 외부 서비스·시간·환경 의존 테스트에는 `--no-reuse`를 사용한다. 더 높은 수준의 성공이 실제로 실행하지 않은 동작 테스트를 대신하지 않는다.

보고에는 실제 실행 명령(비밀값 제거), 결과와 미실행 사유를 간단히 기록한다. 검증 수준·승격 이유·`EXECUTED | REUSED`는 판단에 도움이 될 때만 덧붙인다. 자체 검토 결과를 독립 검증이라고 표현하지 않는다.
