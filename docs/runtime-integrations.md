# Hermes 실행 환경 연동

## Context7

기본 프로필을 구성할 때 Hermes의 `mcp_servers.context7`에 공식 주소 `https://mcp.context7.com/mcp`를 등록한다. 별도의 Python 호출 스크립트와 패키지 설치는 필요 없다.

- 기본값은 익명 연결이다. 인증이 필요하면 호스트의 기존 `.env`에 `CONTEXT7_API_KEY`를 설정하고 컨테이너를 다시 생성한다. 기본 설정에는 키 대신 환경변수 참조만 저장한다.
- 도구는 `resolve-library-id`와 `query-docs`만 허용한다. 연결은 10초, 호출은 30초로 제한한다. 초기 도구 목록 확인에는 서버 연결이 필요할 수 있다. 이후에는 Hermes의 지연 연결과 응답 크기 정책을 사용한다. 기존 자체 스크립트의 12,000자 절단은 적용하지 않는다.
- 기존 사용자 설정은 우선한다. 같은 서버 이름, 공식 주소를 쓰는 다른 이름, 기존 공식 npm 실행 설정이 있으면 중복 등록하지 않는다. 직접 변경한 설정에는 인증 헤더와 필터도 직접 관리한다.
- 외부 연결을 사용하지 않으려면 해당 서버 설정에서 `enabled: false`를 지정한다. 기본 항목을 삭제하기만 하면 다음 초기화 때 다시 등록된다.
- 컨테이너에서 `hermes mcp list`로 등록 상태를 확인한다. 새 세션에서 공개 라이브러리 하나를 식별하고 반환된 ID로 문서를 조회해 실제 연결을 확인한다. 등록 상태만으로 조회 성공을 판단하지 않는다.

## Windows 경로 자동 변환

Docker 이미지에 포함된 `devkit-paths` 플러그인이 도구 실행 직전에 경로 인자를 변환한다. 작업 폴더와 Windows 임시 폴더의 원본·대상은 Compose 마운트와 같은 값을 사용한다. 사용자가 추가로 입력할 환경변수는 없다.

| 입력 예시 | 기본 설정에서 도구에 전달되는 값 |
|---|---|
| `D:\workspace\한글 프로젝트\src` | `/workspace/한글 프로젝트/src` |
| `/mnt/d/workspace/demo` | `/workspace/demo` |
| `/run/desktop/mnt/host/d/workspace/demo` | `/workspace/demo` |
| `C:\Users\me\AppData\Local\Temp\image.png` | 해당 임시 폴더가 마운트된 경우 `/mnt/c/Users/me/AppData/Local/Temp/image.png` |
| `./src`, `/workspace/demo`, HTTPS 주소 | 그대로 사용 |

대상은 `read_file`, `write_file`, `patch`, `search_files`의 `path`, `terminal`의 `workdir`, `vision_analyze`의 `image_url`, `video_analyze`의 `video_url`이다. 마운트 밖의 Windows 경로, UNC 공유 경로, 드라이브 상대 경로와 상위 이동이 있는 Windows 경로는 거절한다. 임시 폴더는 Docker에서도 읽기 전용이다.

명령 문자열과 패치 본문, 파일 내용, 외부 MCP 인자는 바꾸지 않는다. 예를 들어 터미널에서는 작업 디렉터리에 Windows 경로를 지정하고 명령에는 `git status`처럼 상대 경로를 사용한다. 변환은 접근 권한을 부여하지 않는다. 실제 파일 접근은 기존 승인과 마운트 권한을 따른다.

사용을 중단하려면 기본 프로필의 `plugins.disabled`에 `devkit-paths`를 추가하고 `plugins.enabled`에서 해당 이름을 뺀 뒤 새 세션을 연다. 다른 플러그인 목록은 보존한다.

## 업데이트 후 확인

1. 새 세션에서 `hermes plugins list`와 `hermes mcp list`로 두 항목을 확인한다.
2. 기존 프로젝트 README를 Windows 경로로 읽고 Linux 경로의 내용과 비교한다. 터미널에서는 같은 작업 폴더를 지정한 뒤 `pwd`로 확인한다.
3. 기존 임시 이미지의 경로를 사용해 이미지 분석을 확인한다. CLI에 이미지를 붙여 넣는 단계 자체는 Hermes 기본 동작을 사용한다.
4. 네트워크가 허용된 환경에서 공개 문서 조회를 확인한다. 이미지 안의 자동 검사는 외부 연결이나 실제 사용자 파일 없이 실행된다.
