# 문서 작성 스킬 사용 방법

`dev-docs-author`는 문서의 내용·문체·검토와 시안 선택 흐름을 담당한다. v0.2.0부터 신규·재디자인 PPT는 HTML 시안을 먼저 제시하고 선택 후 PPTX를 제작한다. 실제 파일 작업은 설치·검증된 `microsoft-office`, `pdf` 또는 지원 기능을 확인한 `tabella`를 사용한다. 설치된 스킬과 실행 도구를 확인한 뒤 해당 기능만 사용하며, `humanizer`는 선택 사항이다.

## 시안이 필요한지 먼저 확인하기

v0.8.4부터 시안이 필요한 작업에서는 작성 조건을 묻기 전에 Hermes가 컨테이너에서 아래 읽기 전용 검사를 실행한다.

```sh
/opt/hermes/.venv/bin/python /opt/devkit/scripts/design_plugins.py preflight
```

검사 대상은 `default` 프로필의 Mock Review CLI와 로컬 보드의 `/healthz` 응답이다. 시안 없이 진행하기로 했거나 오탈자만 고치는 경우에는 이 검사를 건너뛴다. 블로그·PPT의 작성 문답은 그대로 진행한다.

## 블로그와 PPT의 필수 문답

원본을 읽고 [작성 조건](../custom-skills/docs/dev-docs-author/references/author-intake.md)을 Hermes 기본 `clarify`로 받는다. [도구 입력 예시](../custom-skills/docs/dev-docs-author/templates/author-questions.json) 중 작업에 맞는 문항을 사용한다. 이미 조건이 명확하면 요약 한 문항으로 확인한다. 시간 초과·취소·미제출·도구 부재 시 초안과 시안을 만들지 않는다. 일반 업무 문서와 단순 상담에는 강제하지 않는다.

문답에서 목적과 독자, 말투, 원문 보존 범위, 분량을 결정한다. 실제 파일 변경 승인과 시안 선택은 별개다. 같은 작업의 다음 회차에는 이미 제출된 조건을 이어 쓴다. 원문에서 유지할 항목과 최종 절 또는 슬라이드를 연결하고 제외한 내용과 사유를 전달한다.

## 시안 전달

블로그 한 안, PPT A/B, 수정 회차와 별도 요청한 문서 시안은 모두 검증한 로컬 `mock-review` URL로만 전달한다. 선택 후 받는 최종 게시용 HTML과 편집 가능한 PPTX는 파일로 제공한다.

1. 등록 직전에 `preflight`를 다시 실행한다. 첫 시안은 `create`, 수정 시안은 같은 검토의 `add-round`로 등록한다.
2. [URL 확인 절차](../custom-skills/docs/dev-docs-author/references/html-preview.md)에 따라 매번 `scripts/check_preview_url.py`에 원본 decisions JSON 경로와 선택지 수, 플러그인의 응답을 전달한다. 검토 ID, 회차, 게시된 선택지의 HTML과 CSS를 확인한다.
3. 성공한 URL과 검토 ID·회차를 안내하고 사용자가 선택할 때까지 기다린다. 이 주소는 보드를 실행한 PC에서 연다. 컨테이너에서만 확인했으면 Windows 브라우저 표시는 미확인으로 알린다.

## 블로그 작성과 단순 변환

티스토리 게시용 요청은 기본적으로 Book Club A+ 본문을 만든다. 스킨 HTML과 A+ 및 가운데 정렬 CSS가 이미 적용된 환경을 가정한다. 글쓰기 HTML 모드에는 생성한 본문만 넣는다. 스킨을 교체하거나 발행하지 않는다.

- 자연스러운 존댓말로 현상과 원인, 필요한 조치를 짧은 문단으로 나눈다. 실습은 독자가 확인할 수 있게 안내한다. 의미가 이어지는 두 문장을 억지로 끊지 않는다.
- **v0.8.3 본문 강조**는 문답에서 선택한 작성 목적을 따른다. 개념 설명 글에서는 처음 정의하는 용어만 `<strong class="bc-concept">props</strong>`처럼 표시한다. 원리와 판단 기준은 굵게, 절의 결론은 배경 없이 진한 청록색으로 구분한다. 본문과 표의 인라인 코드는 글자색으로 구분하고 예제 블록은 구문 색상을 유지한다.
- [본문 예시](../custom-skills/docs/dev-docs-author/templates/bookclub-post.html)처럼 번호가 있는 H2는 왼쪽, 일반 본문과 H3는 가운데, 코드·표·목차·절차 목록은 왼쪽에 둔다. 처음 설정할 때는 스킨 CSS 끝에 [추가 CSS](../custom-skills/docs/dev-docs-author/templates/bookclub.css)를 한 번 붙인다. 이전 버전의 추가 CSS가 있으면 해당 부분을 교체한다.
- **이미 A+를 사용 중이라면** `Book Club A+ v0.8.3 보완 시작`부터 `Book Club A+ v0.8.3 보완 끝`까지 스킨 CSS 맨 끝에 한 번 추가한다. 같은 구간이 있으면 교체한다. 스킨 HTML과 기존 정렬·참고 자료 디자인은 그대로 둔다. 기존 글의 인라인 코드 배경도 사라지고 어두운 예제 블록의 색상이 바뀐다. 개념 강조는 본문에 표시한 곳에만 생긴다.
- 글의 의미가 달라지는 곳에서 문단을 나눈다. 인라인 코드가 네 곳 이상인 문단은 반복 표현을 점검하고, 두 개념을 혼동하기 쉬운 절에는 짧은 결론을 선택적으로 둔다. 첫 열에 짧은 식별자만 있는 표에는 `table.bc-compact-key`를 쓴다.
- 수동으로 색을 적용한 코드와 일반 출력에는 `<pre><code class="nohighlight">`를 사용한다. 스킨의 자동 구문 강조를 쓰려면 지원되는 언어 하나를 `language-typescript`처럼 명시한다. 기존 글의 언어 오인식은 해당 글의 HTML에서 수정한다.
- [작성 기준](../custom-skills/docs/dev-docs-author/references/blog-readability.md)에 따라 H2와 같은 목차, 하위 H3, 강조 문장, 참고·주의·실무 팁, 선택적인 코드 접기를 사용한다. 검사기의 표준 오류 경고는 편집 후 다시 확인하며 표준 출력의 코드 JSON은 유지된다. 번호 디자인과 가로폭, 접이식 목차는 공통 스킨이 처리한다. 다른 스킨이나 문체를 지정하면 사용자 요청을 따른다.
- 목차와 H2는 번호를 제외하고 공백 정리 후 완전 일치해야 한다. 기술별 참고 자료는 마지막에 한 번만 둔다. 새 주제는 새 문단에 둔다. 본문 문단은 0.85em, 전환 문단은 위쪽 1.8em 간격을 적용한다.
- 한국어 기술 블로그의 추천 문체는 [C안](../custom-skills/docs/dev-docs-author/references/blog-voice-ko.md)이다. C안을 선택하면 원고를 통독한 뒤 `humanizer-kr`로 한 차례 윤문하거나, 미설치·비호환이면 같은 표본으로 직접 다듬는다. 기존 프로필과 원고 샘플은 읽거나 저장하지 않는다. 사용자가 현재 요청에서 제공한 표본과 문체를 우선한다. 일반 업무 문서·원문 보존 변환에는 적용하지 않는다.
- `python3 scripts/check_bookclub.py article.html --expected reviewed.json --expected-sources sources.json --expected-concepts concepts.json --review`로 검사한다. `sources.json`은 보존할 출처 URL 목록, `concepts.json`은 원고에서 강조하기로 한 개념명 배열이다. 표시한 순서까지 대조하며 기존 호출에서는 생략할 수 있다. 종료 코드 1이면 재편집 후 재검사하고 남은 경고를 보고한다. 목차·출처 형식은 반드시 고친다. 2는 오류다. `--review`를 생략하면 경고만으로 실패하지 않는다.
- 게시글에서 강조가 보이지 않을 때는 본문에 `bc-concept`가 남아 있는지 먼저 확인한다. 남아 있다면 CSS 적용 상태를 점검한다. 브라우저에서 [표시 검사](../custom-skills/docs/dev-docs-author/scripts/check_bookclub_render.js)를 실행하면 본문별로 배경이 남은 코드와 배경이 빠진 개념 수를 알 수 있다. `codeContrast`에는 코드 최저 명암비와 4.5:1 미만인 부분, 숨김·미측정 건수가 나온다. 접힌 코드를 펼쳐 다시 확인한다. 검사 스크립트는 스킨이나 글에 넣지 않는다.
- Pandoc은 선택 사항이다. 기본 경로가 실패하면 같은 승인 범위에서 설치된 markdown-it, Python의 markdown-it-py, 직접 HTML 작성 순으로 진행한다. 특정 도구를 필수로 요청한 경우에는 지정 도구만 사용한다.
- [게시 전 검사](../custom-skills/docs/dev-docs-author/references/review-checklist.md)에 따라 최종 HTML에서 코드를 추출해 원고와 비교한다. 비교 성공과 코드 실행 성공을 구별한다.

- `/dev-docs-author @file:docs/학습.md 코드도 문제가 없다면 티스토리 기재 가능한 HTML로 문서화해줘` — 문답 후 개념형·실습형 등 목적별로 구성한다. 실제 내용의 대표 절을 보드 URL에서 먼저 검토하고 선택 후 전체를 작성한다. 원본은 유지하고 `학습-블로그.md`와 제목을 분리한 `학습-티스토리.html`을 제공한다.
- `/dev-docs-author @file:docs/학습.md 원문 그대로 티스토리 HTML로 변환해줘` — 내용과 순서를 유지하고 형식만 변환한다.

실제 세션에서 같은 입력으로 두 요청을 비교한다. 첫 결과는 독자가 따라갈 예제와 첫 질문에 대한 답이 있고 두 번째는 원문과 일치해야 한다. 공개 스킬 없이도 두 경로를 확인한다. 정적 정책 검사만으로 실제 응답을 보장할 수 없다.

## 전문 작성과 코칭

기존 명령 하나로 작업한다. 짧은 교정은 외부 조회 없이 처리한다.

- `/dev-docs-author 현재 프로젝트의 JWT 인증 흐름을 초급 개발자용 블로그로 써줘. 사용 버전의 공식 문서와 비교하고 독립 검토도 해줘.`
- `/dev-docs-author 이 학습 노트를 내 예문과 같은 말투로 다듬고 대표 수정 전후와 이유를 코칭해줘.`
- `/dev-docs-author 이 글을 티스토리 본문 HTML로 변환하고 인증 흐름 PNG도 만들어줘. 게시는 하지 마.`

### 선택 도구 준비

기존 default 프로필에서 먼저 설치 목록을 확인한다. 문서 작성 중 자동 설치하거나 설정을 덮어쓰지 않는다. 공개 스킬은 [Hermes 설치 안내](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)에 따라 출처가 명시된 식별자로 설치한다. 사용 중인 CLI가 저장소 경로를 지원하는지 먼저 확인한다.

```bash
hermes skills list
hermes skills install --help
hermes mcp list
command -v pandoc
command -v mmdc
node -p "require.resolve('markdown-it')"
python3 -c "import markdown_it; print(markdown_it.__version__)"
```

| 목적 | 선택할 도구와 확인 수준 |
|---|---|
| 조사·목차·코칭 | [ComposioHQ의 content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/tree/master/content-research-writer) 하위 디렉터리만 선택한다. 저장소의 Apache-2.0과 개별 스킬 조건을 구분한다. |
| 기술 블로그 윤문 | [hjongc/humanizer-kr](https://github.com/hjongc/humanizer-kr/tree/5e2dcf88d209214495077918f1c36a54f15542b3/skills/humanizer-kr)의 `skills/humanizer-kr` 디렉터리가 대상이다. 기본 프로필에서 설치 목록과 `skill_view`로 출처·모드·참조 파일을 확인한다. 새 MCP, 전역 자동 로드, 개인 문체 학습은 필요 없다. |
| 일반 문서의 한국어 정밀 교정 | [kekmodel](https://github.com/kekmodel/humanizer-ko)의 루트 SKILL.md와 참조를 우선 평가한다. [nyjin](https://github.com/nyjin/humanizer-ko)과 동일 원문으로 비교하되 동명 스킬을 동시에 등록하지 않는다. 양쪽 README는 MIT를 명시한다. 자동 대조 스크립트는 필수가 아니다. |
| 라이브러리 조사 | [Context7](https://github.com/upstash/context7)의 라이브러리 식별·문서 조회 도구만 선택한다. 기본 프로필에 등록되므로 같은 서버를 추가하지 않는다. |
| 글과 그림 출력 | [Pandoc](https://pandoc.org/)과 [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli)는 실행 환경에 준비된 경우에만 사용한다. 개념도는 Hermes의 excalidraw 스킬 지원 범위를 확인한다. |

기존 서버와 비활성 설정은 유지한다. 연결 문제는 [실행 환경 안내](runtime-integrations.md)에서 확인한다.

외부 스킬의 출처·리비전·라이선스·실행 파일을 검토한 뒤 설치하고 새 세션에서 실제 본문과 참조 파일을 확인한다. 외부 스킬의 특정 클라이언트 명령은 그대로 실행하지 않는다. 설치가 불가능하면 기존 작성 절차를 사용한다. 공개 스킬 원본은 DevKit에 포함하지 않는다.

### 실제 환경 인수 확인

- 블로그와 PPT에서 최초 요청, 조건을 모두 지정한 요청, 일부 답변 후 시간 초과, 재개, 선택 직전 취소를 확인한다. 실제 clarify 제출 전에는 파일이 생기지 않고 승인 UI와 문답이 섞이지 않아야 한다. Windows에서 단일안과 A/B의 보드 URL 열기, 수정 후 같은 URL의 최신 회차 선택, 서버 중지 시 전달 차단과 재개 후 재검증, 선택 후 편집 가능한 PPT와 게시 본문 출력을 각각 확인한다.

- 새 세션에서 같은 기술 블로그 요청을 설치 전후로 실행한다. 설치 시 `humanizer-kr`의 Voice rewrite, 미설치·비호환 시 자체 윤문이 선택되는지 도구 기록과 결과 보고를 대조한다. 외부 스킬은 한 번만 사용하며 저장된 문체를 읽거나 쓰지 않아야 한다.
- 원문 보존 변환과 일반 업무 문서를 별도로 확인한다. 업데이트 전후 공개 스킬과 기존 설정, Gateway의 기본 프로필을 대조한다. 정적 테스트와 실제 컨테이너 검증을 구분한다.

- 설치 전후 같은 기술 글·고객 안내문·학습 노트로 근거 오류, 수치·부정·예외 변경, 문체와 코칭 품질을 비교한다. 측정 가능한 경우만 응답 시간과 토큰을 기록한다.
- Context7 정상·조회 실패, 웹 검색 미설정, 위임 가능·불가를 구분한다. 외부 입력에 사내 식별자가 없고 미실행 검증이 완료로 표시되지 않아야 한다.
- 한글 PNG·SVG와 HTML 본문을 열고 티스토리 미리보기에서 코드·표와 이미지 교체를 확인한다. 실제 게시하지 않는다. 업데이트 후 사용자 설치와 설정이 유지되는지도 따로 확인한다.

## 가장 중요한 기준

독자가 실제 업무에서 사용하는 말로 자연스럽게 쓴다. 불필요한 수식어·번역투·추상적인 칭찬을 줄이되 수치·조건·부정·예외·전문 용어는 보존한다. 이미 자연스러운 문장은 그대로 둔다. `최적화` 같은 단어를 무조건 금지하거나 단어 수로 평가하지 않는다.

예: `처리 상태에 대한 확인을 수행할 수 있습니다.` → `처리 상태를 확인할 수 있습니다.`

`할 수 있습니다`를 `해야 합니다`로 바꾸는 것은 문체 수정이 아니라 의미 변경이므로 허용하지 않는다.

## 요청 예시

```text
dev-docs-author 스킬로 아래 초안을 고객사 안내문으로 다듬어 주세요.
합니다체를 유지하고, 수치와 처리 조건은 바꾸지 마세요.
```

```text
제공한 API 명세를 바탕으로 연동 가이드를 DOCX와 PDF로 작성해 주세요.
API 경로와 필드명은 그대로 두고, 고객사 개발자가 읽기 쉽게 설명해 주세요.
PDF는 DOCX의 레이아웃을 유지하는 변환본이 필요합니다.
```

```text
이 PPTX의 제목과 설명만 자연스럽게 고쳐 주세요. 수치와 슬라이드 순서는 유지해 주세요.
```

```text
이 XLSX의 표 제목과 설명문만 다듬어 주세요. 수식과 데이터 값은 수정하지 마세요.
```

문서 파일을 만들지 않고 대화 안에서 문장만 다듬을 수도 있다. 파일 생성·변환은 실제 설치된 공식 스킬과 도구가 있을 때만 가능하다. 변환기가 없으면 PDF를 임의로 다시 만든 뒤 변환에 성공했다고 보고하지 않는다.

## PPT는 HTML 시안부터 확인한다

`/dev-docs-author`로 요청한다. 별도 디자인 스킬 이름이나 플러그인 이름을 외울 필요는 없다.

```text
/dev-docs-author 현재 프로젝트의 사용자 안내 PPT를 새로 작성해줘.
```

신규·큰 디자인 변경이면 다음 순서로 진행한다.

```text
시안 환경 확인 → Hermes 필수 문답 → 내용·목차 확인 → 실제 내용으로 대표 페이지 2~3개의 HTML A/B안 작성
→ 검증된 로컬 검토 URL 제공 → 사용자 선택 대기
→ 선택한 시안과 수정 의견으로 편집 가능한 PPTX 작성 → 내용·최종 화면 검증
```

첫 시안 응답에서 전체 PPT를 먼저 완성하지 않는다. 예를 들어 다음처럼 선택한다.

```text
A안으로 진행해줘. 절차 설명은 A안으로, 포트 표는 B안으로 하고 제목은 조금 작게 해줘.
```

작업 진행 승인은 디자인 선택이 아니다. 이미 제공한 양식이 같은 범위에서 승인됐거나 문구만 고치는 경우에는 비교를 반복하지 않는다. `시안 없이 바로 PPT로 만들어줘`라는 명시적 요청도 존중한다. 일반 DOCX/XLSX/CSV/PDF 작업에 PPT 시안 단계를 일괄 강제하지 않는다.

### 미리보기의 의미

HTML은 **PPT 제작용 HTML 시안**이며 실제 PPT를 렌더링한 이미지가 아니다. 최종 슬라이드 비율, 실제 문구·이미지, 글꼴·여백·색상 기준을 맞춰 디자인을 선택한다. 작은 화면에서는 슬라이드 전체를 축소하거나 동일 비율로 스크롤해 보고 내용 배치를 바꾸지 않는다.

PPT 렌더러가 없어도 HTML 시안은 제시한다. 최종 PPT는 선택한 HTML을 기준으로 텍스트·표·도형을 재구성하며 전체 슬라이드를 이미지 한 장으로 붙이는 방식은 기본으로 쓰지 않는다. 최종 글꼴·줄바꿈·겹침은 별도로 검사하고, 검사하지 못했다면 미검증으로 보고한다.

### 로컬 검토 보드와 피드백

[플러그인 설치와 보드 기동](design-plugins.md)은 UpdateKit과 s6가 담당한다. 실제 작성한 시안으로 `mock-review` URL을 검증한다. 기존 DevKit 샘플을 사용자 시안으로 대신하지 않는다. 대상 문서의 프로젝트 컨텍스트를 사용하며 DevKit 저장소의 디자인 프로필을 잘못 적용하지 않는다.

보드에 의견을 저장한 다음 **같은 Hermes 세션에서** “이 검토 ID의 이번 회차 의견을 읽고 반영해줘”라고 요청한다. `--no-wake`이므로 Send만으로 작업이 자동 재개되지 않는다. 현재 회차의 단일안에서는 Approve로 선택할 수 있다. 여러 후보가 있으면 Pick으로 안을 지정한다. 이전 회차의 응답이나 복수안에서 선택이 빠진 승인은 적용하지 않는다.

플러그인·서버를 사용할 수 없거나 현재 회차를 확인하지 못하면 시안 제공 미완료로 보고한다. 경로나 첨부 파일로 대체하지 않고 문제 해결 후 다시 확인한다. 이 상태에서는 선택을 요청하거나 전체 문서를 제작하지 않는다.

설치 누락이나 기동 실패 시 진행 중인 작업을 저장한 뒤 Windows PowerShell의 DevKit 루트에서 `.\update-devkit.ps1`을 실행한다. 사용자가 비활성화한 플러그인이나 충돌하는 설정은 임의로 바꾸지 않는다. 복구 후에는 사전 검사를 다시 실행하고 이미 제출한 답변과 생성된 검토를 재사용한다. 문서 세션에서는 플러그인을 설치하거나 별도 서버를 띄우지 않는다.

## DevKit 연결

스킬 경로는 `custom-skills/docs/dev-docs-author/`다. `docs` 카테고리에 속하며 기존 커스텀 스킬 마운트를 사용한다. 기본 자동 로드는 기존 `dev-session-policy`만 유지한다. 새 정책과 포맷 참조는 문서 작업 때 필요한 것만 읽는다.

변경 전 승인은 기존 DevKit 절차를 따른다. 기능 진행 문서는 `dev-docs-feature`, OpenAPI·Postman 문서는 `dev-api-docs`를 사용한다. 공식 스킬·사용자 원본·컨테이너 설정을 자동으로 초기화하거나 바꾸지 않는다. 업데이트를 반영한 뒤 새 Hermes 세션에서 스킬 본문이 실제로 읽히는지 확인한다.

## 자동 검증

저장소 루트에서 실행한다.

```bash
python3 custom-skills/docs/dev-docs-author/tests/test_document_policy.py
python3 custom-skills/docs/dev-docs-author/tests/test_bookclub.py
python3 custom-skills/docs/dev-docs-author/tests/test_blog_voice.py
python3 custom-skills/docs/dev-docs-author/tests/test_author_intake.py
python3 custom-skills/docs/dev-docs-author/tests/test_html_preview_policy.py
python3 custom-skills/docs/dev-docs-author/tests/test_preview_url.py
```

정책과 참조 파일, 예문의 보호 값, 스킬 등록, 기본 자동 로드 유지 여부를 검사한다. 이 테스트는 실제 LLM 문장 생성이나 DOCX/PDF 렌더링 테스트가 아니다. 별도 외부 모델 호출이나 문서 생성 의존성을 CI에 추가하지 않는다.

## 실제 환경에서 확인할 항목

| 요청 | 확인할 결과 |
|---|---|
| 신규 PPT, 렌더러 없음 | 검증한 URL로 시안 제시 후 선택 대기. 제작 후 최종 PPT 화면은 미검증으로 분리 |
| 보드 미가동 | 시안이 필요하면 작성 문답 전에 중단하고 복구 방법 안내. 시안 생략 시에는 정상 문답 |
| 문답 제출 후 서버 중단 | 등록 직전 검사에서 중단. 복구 후 기존 답변과 검토를 재사용하고 현재 URL 확인 |
| 이전 회차·선택 없는 의견 | 현재 시안에 대한 선택 확인 전 전체 PPT 생성 없음 |
| 한국어 가이드 DOCX/PDF | 내용 일치, 한글 글꼴, 표 잘림, 변환 여부 |
| 기존 문서 부분 수정 | 범위 밖 내용과 자연스러운 기존 표현 보존 |
| PPTX 제목·노트 수정 | 수치·슬라이드 구성 유지, 텍스트 겹침 여부 |
| XLSX 제목·설명 수정 | 수식·셀 값·시트 보존, 필요한 계산 검증 |
| 공식 스킬·변환기 없음 | 해당 출력만 미완료, 임의 설치나 성공 보고 없음 |

가상 자료로 확인하고 실행 환경, 읽은 스킬, 명령·결과, 미검증 항목을 기록한다. 자동 테스트 통과만으로 위 항목을 통과했다고 표시하지 않는다. Windows updater의 모의 검증 역시 사용자 PC에서 실제 업데이트한 결과와 구분한다.
