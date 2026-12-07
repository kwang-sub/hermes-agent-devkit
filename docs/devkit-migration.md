# 이전 역할 프로필의 수동 이관

일반 DevKit 업데이트는 default의 스킬 등록만 수행한다. 과거 orchestrator/coder/reviewer 프로필을 자동으로 이동하거나 기존 카드·OAuth·세션을 변경하지 않는다. 이전 역할 프로필 또는 overlay가 남아 있다면 기존 컨테이너를 교체하기 전에 중단한다.

## 이전 환경에 한 번만 적용

진행 중인 작업을 종료하고 기존 사용자 데이터와 마운트를 백업한다. 먼저 새 브랜치의 updater를 실행해 이미지를 빌드한다. legacy 상태 때문에 중단되는 경우 기존 컨테이너는 아직 교체되지 않았고 새 이미지가 준비되어 있다. 이미지 이름과 컨테이너는 실제 .env 값으로 맞춘다.

```powershell
.\scripts\init-devkit.ps1 -Mode plan -Container hermes-dev -ImageReference 'hermes-dev:0.1.0'
```

계획을 확인하고 이관에 동의한 경우에만 기존 컨테이너를 종료한 후 명시적으로 이관한다.

```powershell
docker stop --time 30 hermes-dev
.\scripts\init-devkit.ps1 -Mode migrate -Container hermes-dev -ImageReference 'hermes-dev:0.1.0'
.\update-devkit.ps1
```

`plan`은 읽기 전용이다. `migrate`는 서비스가 정지된 경우만 실행되며 기존 transaction lock, 충돌·활성 카드 확인, private backup, journal 및 실패 원복을 유지한다. 단순히 이전 역할을 사용하지 않는다는 이유로 카드 상태를 바꾸거나 OAuth·메모리·세션을 병합하지 않는다. 과거 역할 홈은 `/opt/data/devkit-state/legacy-profiles/`에 보관하며 이전 archive/backup은 기존 위치에 남긴다.

중단된 journal, 알 수 없는 schema, 기존 archive 충돌, symlink 또는 실제 작업이 있는 경우 자동 복구하지 않는다. 기존 파일과 기록을 검토한다. 볼륨 삭제 또는 `docker compose down -v`로 우회하지 않는다.

일상 업데이트 또는 신규 설치에는 이관 명령을 실행하지 않는다.
