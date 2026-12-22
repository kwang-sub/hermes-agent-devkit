# Hermes 실행 환경 연동

## Context7

기본 프로필을 구성할 때 Hermes의 `mcp_servers.context7`에 공식 주소 `https://mcp.context7.com/mcp`를 등록한다. 별도의 Python 호출 스크립트와 패키지 설치는 필요 없다.

- 기본값은 익명 연결이다. 인증이 필요하면 호스트의 기존 `.env`에 `CONTEXT7_API_KEY`를 설정하고 컨테이너를 다시 생성한다. 기본 설정에는 키 대신 환경변수 참조만 저장한다.
- 도구는 `resolve-library-id`와 `query-docs`만 허용한다. 연결은 10초, 호출은 30초로 제한한다. 초기 도구 목록 확인에는 서버 연결이 필요할 수 있다. 이후에는 Hermes의 지연 연결과 응답 크기 정책을 사용한다. 기존 자체 스크립트의 12,000자 절단은 적용하지 않는다.
- 기존 사용자 설정은 우선한다. 같은 서버 이름, 공식 주소를 쓰는 다른 이름, 기존 공식 npm 실행 설정이 있으면 중복 등록하지 않는다. 직접 변경한 설정에는 인증 헤더와 필터도 직접 관리한다.
- 외부 연결을 사용하지 않으려면 해당 서버 설정에서 `enabled: false`를 지정한다. 기본 항목을 삭제하기만 하면 다음 초기화 때 다시 등록된다.
- 컨테이너에서 `hermes mcp list`로 등록 상태를 확인한다. 새 세션에서 공개 라이브러리 하나를 식별하고 반환된 ID로 문서를 조회해 실제 연결을 확인한다. 등록 상태만으로 조회 성공을 판단하지 않는다.

## JetBrains MCP

Windows의 IntelliJ IDEA와 DataGrip을 Docker Desktop의 Hermes에 각각 연결할 수 있다. 기본값은 꺼짐이다. 별도 프록시나 Hermes 소스 패치를 설치하지 않는다.

### IntelliJ 연결

1. IntelliJ IDEA 2025.2 이상에서 대상 프로젝트를 열고 설정에서 `MCP Server`를 검색한다. 내장 MCP Server 플러그인을 켜고 `Enable MCP Server`를 선택한다. 명령 실행 자동 승인 옵션은 끈 상태로 둔다.
2. 수동 설정에서 **Streamable HTTP** 구성을 복사해 `http://127.0.0.1:64342/stream`처럼 끝나는 주소의 포트를 확인한다. 아래 숫자는 예시다. SSE 전용 주소는 지원하지 않는다.
3. 기존 DevKit `.env`에 한 줄을 추가한다.

   ```dotenv
   JETBRAINS_MCP_PORT=64342
   ```

4. 병합 후 `dev`에서 진행 중인 작업을 마무리하고 PowerShell로 `.\update-devkit.ps1`을 실행한다. 재생성된 컨테이너에서 `hermes mcp list`로 `jetbrains` 등록을 확인한다. `hermes mcp test jetbrains`에서 연결과 도구 검색이 성공하면 새 세션을 연다.
5. 다음 예시의 프로젝트 경로와 파일을 실제 값으로 바꿔 요청한다. IntelliJ 프로젝트 창의 모듈 목록과 결과가 일치하는지 확인한다.

   > JetBrains MCP의 get_project_modules로 D:/workspace/demo의 모듈을 조회해 줘. 이어서 get_file_problems로 src/main/java/example/App.java의 오류만 확인해 줘. 도구를 사용할 수 없으면 그 이유를 알려 줘.

`projectPath`에는 IDE가 연 Windows 절대 경로(`D:/workspace/demo`), `filePath`에는 프로젝트 상대 경로를 쓴다. 컨테이너에서 `projectPath`로 `/workspace/demo`를 전달하면 호출 전에 `D:/workspace/demo`로 변환된다. 이미 Windows 경로이면 유지한다.

### 허용 도구와 문제 해결

- IntelliJ에서 프로젝트 구조는 `get_project_modules`, `get_project_dependencies`로, 코드 분석은 `search_symbol`, `get_symbol_info`, `analyze_calls`, `get_file_problems`로 제한한다. IDE 버전에 따라 일부가 없을 수 있다. 도구가 보이지 않으면 IDE의 Exposed Tools에서 활성 상태와 Router-only 설정을 확인한다.
- 이 제한은 DevKit이 생성한 Hermes 서버 설정에만 적용된다. 다른 클라이언트나 IDE 자체의 권한은 바뀌지 않는다. IDE에서 불필요한 도구 노출도 끄는 것을 권장한다.
- Docker 접속 주소는 `http://host.docker.internal:<포트>/stream`이다. IDE가 로컬 호스트 이름을 검사하므로 두 서버 요청의 HTTP 헤더에는 `Host: 127.0.0.1:<포트>`를 지정한다. 기존 자동 생성 설정은 업데이트 시 이 헤더를 추가한다. 직접 관리하는 서버는 해당 헤더를 직접 지정한다.
- 연결이 안 되면 IDE 실행 여부와 포트를 확인하고 컨테이너에서 `curl -v --max-time 5 -H "Host: 127.0.0.1:64342" http://host.docker.internal:64342/stream`으로 검사한다. 실제 포트를 두 곳에 모두 적용한다. 헤더 없이 요청하면 403이 반환될 수 있다. HTTP 200은 경로 확인용이며 실제 연동은 위의 MCP 테스트와 모듈 조회로 확인한다. 외부에 포트를 공개할 필요는 없다.
- 포트를 바꾸거나 변수를 삭제한 뒤에는 컨테이너를 다시 생성한다. 잘못된 포트는 경고 후 연동을 해제한다. 자동 생성한 원본과 일치하는 항목만 갱신·삭제한다. 직접 수정하거나 비활성화한 항목은 직접 관리한다. 같은 URL이 다른 이름으로 등록돼 있으면 추가하지 않는다.

[JetBrains 공식 설정](https://www.jetbrains.com/help/idea/mcp-server.html) · [Docker Desktop 호스트 연결](https://docs.docker.com/desktop/features/networking/networking-how-tos/)

### DataGrip 연결

1. [DataGrip의 MCP Server 설정](https://www.jetbrains.com/help/datagrip/mcp-server.html)에서 서버를 활성화하고 Streamable HTTP 주소의 포트를 확인한다. 명령 실행 자동 승인은 끈다. IntelliJ가 없어도 연결할 수 있다.
2. 기존 `.env`에 `DATAGRIP_MCP_PORT`만 추가한다. 다음은 두 IDE를 함께 쓰는 예시다. 각 IDE가 실제로 표시한 포트를 사용한다.

   ```dotenv
   JETBRAINS_MCP_PORT=64342
   DATAGRIP_MCP_PORT=64343
   ```

3. 진행 중인 세션을 저장한 뒤 PowerShell에서 `.\update-devkit.ps1`을 실행한다. 환경변수가 바뀌면 컨테이너가 교체될 수 있다. 컨테이너에서 `hermes mcp list`와 `hermes mcp test datagrip`을 확인하고 새 세션을 연다.
4. 두 변수가 같으면 자동 등록 시 IntelliJ가 우선하며 DataGrip 등록은 경고 후 건너뛴다. 같은 URL을 쓰는 사용자 서버가 있으면 해당 서버를 보존하고 중복 등록하지 않는다. 직접 만든 서버의 권한은 별도로 확인한다. 한 IDE만 해제하려면 해당 포트만 제거하고 업데이트한다.

### 데이터베이스 구조 조회

IntelliJ의 `jetbrains`는 코드 분석 6개와 아래 DB 도구 7개를 허용한다. DataGrip의 `datagrip`은 아래 7개만 허용한다. 두 서버 모두 리소스와 프롬프트는 비활성화한다. 별도 DB 계정이나 비밀번호를 DevKit에 복사하지 않는다. 이 설정은 개별 데이터소스나 스키마를 제한하지 않으므로 각 IDE에서 계정과 공개 범위를 확인한다.

- `hermes mcp list`에서 설정한 서버별로 `13 selected`와 `7 selected`를 확인한다. `hermes mcp test`는 서버가 제공하는 전체 도구를 보여줄 수 있다. 허용한 도구가 검색되지 않으면 IDE 버전과 Exposed Tools 설정을 확인한다.
- 두 IDE의 프로젝트는 다를 수 있다. 대상 IDE에서 프로젝트와 데이터소스를 확인하고 필요한 스키마만 선택한다. 같은 이름의 연결이 있어도 다른 IDE로 재시도하지 않는다.

| DB 도구 | 용도 |
|---|---|
| `list_database_connections` | 프로젝트의 데이터소스 이름, 식별자, DBMS 확인 |
| `list_database_schemas` | 대상 연결에서 선택한 스키마 확인 |
| `list_schema_object_kinds` | 해당 DBMS의 테이블·뷰 등 객체 종류 코드 확인 |
| `list_schema_objects` | 지정한 스키마의 객체 목록 조회 |
| `get_database_object_description` | 특정 객체의 컬럼, 타입, 키, 인덱스 확인 |
| `test_database_connection` | 지정한 연결의 접속 상태와 드라이버 정보 확인 |
| `introspect_schema` | 지정한 스키마의 메타데이터를 IDE에 불러오거나 갱신 |

**실제 호출 확인** — 아래 이름은 예시다. 대상 데이터소스와 스키마를 명시하고, 같은 이름이 여럿이면 식별자가 확인될 때까지 조회를 중단한다.

> DataGrip에서 개발용 local-dev 연결의 dbo 스키마에서 ORDERS 테이블의 컬럼, 기본 키, 인덱스를 확인해 줘. 데이터 행과 SQL 실행 이력은 조회하지 말고 실제 호출한 도구명과 결과만 정리해 줘.

지정한 IDE의 테이블 정의와 결과를 대조한다. 실제 연결 확인이 필요할 때만 `test_database_connection`을 사용한다. 메타데이터가 오래됐거나 아직 로드되지 않았다면 대상 스키마에만 `introspect_schema`를 호출한다. 도구 등록만으로 DB에 접속하거나 전체 스키마를 동기화하지 않는다.

**권한 범위** — DevKit이 등록하는 JetBrains 도구로는 SELECT와 DDL을 포함한 임의 SQL 실행, 행 미리보기, 쿼리 이력 조회, 연결 편집 및 범용 도구 실행을 지원하지 않는다. 연결 확인과 메타데이터 갱신 과정에서 IDE나 드라이버가 자체 조회를 수행할 수 있다. 다른 클라이언트나 터미널의 DB 접근 권한은 별도로 관리한다.

**기존 설정 전환** — IntelliJ의 기존 자동 생성 설정과 일치하는 6개 또는 11개 도구 목록은 13개로 갱신한다. 직접 변경한 설정과 별칭은 유지한다. DB 도구 노출을 원하지 않으면 IntelliJ의 Exposed Tools에서 해당 도구를 끈다. 이전 `JETBRAINS_MCP_DB_METADATA` 설정은 사용하지 않는다.

### 기존 스킬 연계

프로젝트 분석, Spring 기능 구현·테스트, 변경 리뷰에서는 같은 세션에서 확인한 내용과 현재 코드를 먼저 활용한다. 모듈 경계나 호출 관계가 모호할 때, 또는 사용자가 IDE 확인을 요청할 때 [IntelliJ 코드 분석 지침](../shared/references/jetbrains-code-analysis.md)에 따라 필요한 도구만 사용한다. IntelliJ에 다른 작업 트리가 열려 있거나 연결할 수 없으면 현재 작업 트리의 소스와 빌드 설정으로 계속 조사한다.

> 주문 서비스의 메서드 변경이 어떤 호출부에 영향을 주는지 검토해 줘. 소스만으로 구분하기 어려운 부분만 IntelliJ에서 확인하고, 테스트를 실행했는지도 알려 줘.

DB 쿼리·스키마·성능·마이그레이션, Spring Data, 인프라 구성과 프로젝트 패턴 스킬이 [공통 조회 절차](../shared/references/jetbrains-db-metadata.md)를 참조한다. 세션 정책도 동일한 범위를 안내한다. 이 지침은 모델의 도구 선택을 돕는다. 셸 자체의 DB 접근을 기술적으로 차단하지는 않는다.

## Windows 경로 자동 변환

[공통 모듈](../scripts/devkit_mount_paths.py)의 `to_container`와 `to_host`가 마운트 경로를 양방향으로 변환한다. Hermes 플러그인 없이도 Python에서 불러올 수 있다. `devkit-paths`는 도구별로 변환할 인자와 방향을 선택한다. 작업 폴더와 Windows 임시 폴더의 원본·대상은 Compose 마운트와 같은 값을 사용한다. 사용자가 추가로 입력할 환경변수는 없다.

| 입력 예시 | 기본 설정에서 도구에 전달되는 값 |
|---|---|
| `D:\workspace\한글 프로젝트\src` | `/workspace/한글 프로젝트/src` |
| `/mnt/d/workspace/demo` | `/workspace/demo` |
| `/run/desktop/mnt/host/d/workspace/demo` | `/workspace/demo` |
| `C:\Users\me\AppData\Local\Temp\image.png` | 해당 임시 폴더가 마운트된 경우 `/mnt/c/Users/me/AppData/Local/Temp/image.png` |
| `./src`, `/workspace/demo`, HTTPS 주소 | 그대로 사용 |

대상은 `read_file`, `write_file`, `patch`, `search_files`의 `path`, `terminal`의 `workdir`, `vision_analyze`의 `image_url`, `video_analyze`의 `video_url`이다. 마운트 밖의 Windows 경로, UNC 공유 경로, 드라이브 상대 경로와 상위 이동이 있는 Windows 경로는 거절한다. 임시 폴더는 Docker에서도 읽기 전용이다.

호스트 방향은 `jetbrains`와 `datagrip` 서버의 `projectPath`에만 적용한다. `/workspace/nextapp`은 기본 설정에서 `D:/workspace/nextapp`이 된다. Windows 마운트가 구성된 경우 매핑할 수 없는 컨테이너 절대 경로나 상위 이동은 거절한다. 다른 호스트 연동은 `HOST_FIELDS`에 서버와 필드를 명시해야 한다.

명령 문자열과 패치 본문, 파일 내용, SQL, 상대 경로인 `filePath`, 다른 MCP 인자는 바꾸지 않는다. 예를 들어 터미널에서는 작업 디렉터리에 Windows 경로를 지정하고 명령에는 `git status`처럼 상대 경로를 사용한다. 변환은 접근 권한을 부여하지 않는다. 실제 파일 접근은 기존 승인과 마운트 권한을 따른다.

사용을 중단하려면 기본 프로필의 `plugins.disabled`에 `devkit-paths`를 추가하고 `plugins.enabled`에서 해당 이름을 뺀 뒤 새 세션을 연다. 다른 플러그인 목록은 보존한다.

## 업데이트 후 확인

1. 새 세션에서 `hermes plugins list`와 `hermes mcp list`로 활성화한 항목을 확인한다.
2. 기존 프로젝트 README를 Windows 경로로 읽고 Linux 경로의 내용과 비교한다. 터미널에서는 같은 작업 폴더를 지정한 뒤 `pwd`로 확인한다.
3. 기존 임시 이미지의 경로를 사용해 이미지 분석을 확인한다. CLI에 이미지를 붙여 넣는 단계 자체는 Hermes 기본 동작을 사용한다.
4. 네트워크가 허용된 환경에서 공개 문서 조회를 확인한다. 이미지 안의 자동 검사는 외부 연결이나 실제 사용자 파일 없이 실행된다.
5. 연결한 IDE마다 해당 프로젝트에서 `projectPath`를 컨테이너 절대 경로로 지정해 `list_database_connections`를 호출한다. 첫 요청에서 올바른 프로젝트가 선택되는지 확인한다. 연결이 여러 개라면 대상 연결과 스키마를 지정해 테이블 목록을 IDE와 비교한다.
