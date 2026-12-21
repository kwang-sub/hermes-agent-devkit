# DevKit 스킬 효율 측정

Windows PowerShell 5.1에서 DevKit 프로젝트 루트를 열고 실행한다. Docker Desktop과 기존 `hermes-dev` 컨테이너가 실행 중이어야 한다.

```powershell
.\tools\metrics\measure-devkit.ps1
```

기본 기간은 7일이다. 기존 14일 통계와 비교하려면 `-Days 14`, 컨테이너 이름이 다르면 `-ContainerName 이름`을 지정한다. 기간은 1~365일이다.

PowerShell이 `docker exec -i --user hermes`로 컨테이너에 수집 코드를 전달하고 호스트에 보고서를 쓴다. 컨테이너 내부에서 `docker cp`를 실행하거나 Docker 소켓을 마운트할 필요가 없다. 측정 자체는 컨테이너를 시작·재생성하지 않는다. 새 환경 변수나 플러그인도 필요 없다.

## 결과 확인

콘솔에 출력된 디렉터리에서 `summary.md`와 `comparison.md`를 먼저 확인한다. `metrics/`는 명령 실행 위치와 관계없이 **이 스크립트가 속한 DevKit 프로젝트 루트**에 생긴다. 작업 중인 다른 프로젝트에는 쓰지 않는다. 루트의 `/metrics/`는 Git과 Docker 빌드에서 제외한다. `tools/metrics/`는 버전 관리한다.

| 파일 | 내용 |
|---|---|
| `metrics/YYYY-MM-DD/HHmmss-식별자/summary.md` | 항목별 측정값과 스킬별 조회·반복 요청 수 |
| 같은 폴더의 `metrics.json` | 수집 시각(UTC), 기간, Hermes 버전, 스킬별 크기와 사용량, 누락 항목 |
| `comparison.md` | 직전 정상 측정과의 차이. 처음 실행했거나 직전 결과를 읽지 못하면 비교를 생략한다. 기간이 다르면 크기만 비교한다. |
| `benchmark.json` | 선택한 모델 실험이 유효할 때만 기록하는 각 쌍의 시간·토큰 수와 중앙값 |
| `metrics/history.csv` | 실행별 한 행. `status`가 `ok`인 행으로 추세를 비교한다. |
| `metrics/latest.json` | 직전 정상 측정의 `metrics.json` 사본. 전체 기간 합계는 아니다. |

보고서에는 DevKit 스킬 이름과 집계값만 남긴다. 질문·응답 원문, 세션 ID, 절대 경로, 명령문, 도구 출력, 인증 정보는 저장하지 않는다. 파일은 자동 삭제하지 않는다. 디렉터리 이름은 호스트 현지 시각을 사용한다. `.collect.lock`은 실행 중에만 잠기는 중복 실행 방지용 파일이다.

```powershell
Import-Csv .\metrics\history.csv | Where-Object { $_.status -eq 'ok' } |
    Select-Object -Last 8 utc, days, sessions, policy_bytes, body_reads, body_repeats, reference_repeats, detector_commands
```

## 측정값 해석

- 기본 측정은 새 모델 요청을 보내지 않는다. `hermes prompt-size --json`에서 시스템 프롬프트·색인·도구 스키마와 스킬 파일 크기를 가져온다. 스킬 파일 크기는 자동 주입된 토큰 수와 다르다. 색인은 시스템 프롬프트의 구성 요소이므로 두 크기를 합산하지 않는다.
- 사용량은 Hermes v1.0.8의 Insights가 사용하는 읽기 전용 세션 저장소에서 조회한다. 최근 지정한 일수 안에 **시작한** CLI 세션이 대상이다. 기간 중에 이어 쓴 더 오래된 세션은 빠질 수 있다. 세션별로 각 항목의 모델 합계와 세션 집계 중 큰 값을 택해 중복 합산을 피한다. `total_tokens`에는 입력·출력·캐시 읽기·쓰기가 포함된다. 스킬별 비용이나 캐시 적중률을 뜻하지 않는다.
- `skill_calls`는 전체 `skill_view` 요청 수다. DevKit의 `body_reads`와 `reference_reads`는 각각 본문과 참조 파일 요청 수다. 동일 세션·스킬·파일 조합의 두 번째 요청부터 반복으로 센다. 실패, 정상 재확인, Hermes가 변경 없는 본문에 대해 짧게 응답한 경우도 포함된다. 자동 로드와 `read_file`은 제외한다.
- `detector_commands`는 `terminal` 명령에 `detect_capabilities.py`가 들어간 요청 수다. 실제 탐지 성공 횟수나 분석 재사용률을 직접 보여주지는 않는다.
- [세션 내 재사용](session-approval.md#프로젝트-분석-재사용-확인)을 비교할 때는 같은 프로필·작업 위치·기간을 사용한다. 주마다 메시지 수와 업무량을 함께 보고, 본문 요청이 있을 때만 `body_repeats / body_reads`를 비교한다. 기간이 겹치는 보고서를 합산하지 않는다. 새 정책 적용 직후에는 집계에 이전 정책을 사용한 세션도 포함될 수 있다.

## 주간 측정 예약

필요할 때만 아래 명령으로 Windows 작업 스케줄러에 `HermesDevKit-Metrics`를 등록한다. 매주 월요일 오전 9시(PC 현지 시각)에 기본 측정만 실행한다. 지정 시각을 놓치면 실행 가능할 때 시작하며, 사용자 계정이 Docker Desktop에 접근할 수 있어야 한다.

```powershell
.\tools\metrics\measure-devkit.ps1 -InstallSchedule -Days 7
.\tools\metrics\measure-devkit.ps1 -ScheduleStatus
```

등록한 위치에서 `-InstallSchedule`을 다시 실행하면 기간과 컨테이너 이름을 갱신한다. 다른 위치의 동명 작업은 덮어쓰지 않는다. 프로젝트를 옮기기 전에는 기존 위치에서 다음 명령으로 해제한다. 결과 파일은 유지된다.

```powershell
.\tools\metrics\measure-devkit.ps1 -RemoveSchedule
```

## 선택 사항인 모델 실험

```powershell
.\tools\metrics\measure-devkit.ps1 -Benchmark -Skill dev-project-pattern -Repeat 5
```

**실제 모델을 사용하므로 요금이나 구독 한도가 소모될 수 있다.** `-Repeat`는 1~20쌍이며 기본 5쌍은 최대 10번의 새 대화를 시작한다. 도구 사용에 따라 한 대화에서 모델이 여러 번 호출될 수 있다. 실험은 `--source tool --toolsets skills`로 실행하며 일반 CLI 집계에서 분리한다. 모델 제공자와 Hermes의 기존 기록 정책은 그대로 적용된다.

대조 요청은 도구를 사용하지 않고 실험 요청은 지정한 DevKit 스킬의 본문을 한 번 읽도록 한다. 매 쌍마다 순서를 바꾼다. 예상 밖의 도구 호출, 실패, 누락된 결과가 있으면 실험을 중단하고 통계에 섞지 않는다. `skill_ms`는 도구 조회 시간이고 `elapsed_ms`는 요청 전체 시간이다. 입력 토큰 차이에는 프롬프트, 캐시, 모델의 추가 처리도 포함된다. 개별 스킬의 정확한 토큰 비용으로 해석하지 않는다.

## 수집 문제와 검증

- `partial`이면 해당 실행의 `metrics.json`에서 `missing`을 확인한다. 저장소 호환성, 세션 이력 유무, 스킬 마운트, 모델 실험 중 누락된 항목을 점검한다. 수집하지 못한 값은 0으로 채우지 않는다. 이전 `latest.json`은 유지한다.
- 컨테이너가 중지됐거나 수집 자체가 실패하면 실행 폴더의 `status.json`에 실패 단계만 남긴다. Docker Desktop 및 `docker ps`를 확인한 후 다시 실행한다.
- 수집기와 PowerShell 테스트는 모델 요청·실제 작업 등록 없이 실행할 수 있다. 이 테스트와 실제 Windows의 예약 실행 및 컨테이너 확인은 구분한다.

```powershell
python -B -m unittest discover -s tools/metrics
.\tools\metrics\test_measure_devkit.ps1
```
