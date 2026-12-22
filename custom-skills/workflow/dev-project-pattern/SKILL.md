---
name: dev-project-pattern
description: 관련 소스·빌드·테스트를 살펴 프로젝트가 이미 쓰는 구조와 구현 관례를 찾는다. 데이터 작업의 범위에 따라 모델링·스키마·쿼리·성능 검토를 구분한다.
version: 0.3.1
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, workflow, project-analysis, patterns, architecture, stack, conventions]
    related_skills: [dev-java-guidelines, dev-kotlin-guidelines, dev-spring-feature, dev-frontend-feature]
    requires_tools: [terminal]
---

# DevKit 프로젝트 패턴 탐색

새 프로젝트에 진입하거나 구조·계약 변경에 필요한 관례를 확인할 때 사용한다. 작은 수정은 가까운 파일부터 확인한다. 프로젝트 등록, Kanban, 별도 승인 단계는 필요 없다.

## 같은 세션의 조사 결과 사용

1. 현재 세션의 대화와 도구 결과에서 **프로젝트 루트·작업 트리·브랜치·모듈**이 일치하는 근거를 찾는다. 첫 조사 때 확인한 규칙·빌드·검증 명령·구현 관례를 근거 경로와 함께 짧게 남긴다. 파일, 장기 메모리, 별도 캐시에 저장하지 않는다.
2. 근거가 그대로라면 전체 탐색을 생략하고 같은 스킬과 참조를 다시 읽지 않는다. 새 작업의 대상 파일과 이전에 확인하지 않은 부분만 읽는다. 규칙·빌드 설정·참조 코드가 바뀌면 영향을 받는 판단만 갱신한다. Git 상태에 같은 경로가 보여도 내용은 달라질 수 있다.
3. 세션·대상이 달라지거나 압축·읽기 실패 등으로 근거가 불분명하면 필요한 범위부터 다시 조사한다. 사용자가 재분석을 요청하면 그 범위를 새로 확인한다. 변경 여부를 판단하기 어려우면 `/opt/data/shared/references/project-pattern-rules.md`의 재확인 기준을 따른다.
4. 현재 권한·접속·DB 구조, 테스트 통과, Git 게시·삭제 가능 여부는 필요 시 새로 확인한다. 분석 결과로 변경 승인을 대신하지 않는다.

## 읽기 전용 조사

1. 위에서 확인하지 못한 항목만 조사한다. 대상 경로의 `AGENTS.md`, 패키지·빌드 설정, 실제 프레임워크·JDK·DBMS 버전을 확인한다. 모듈 경계나 의존성이 불분명하고 IntelliJ를 사용할 수 있으면 `/opt/data/shared/references/jetbrains-code-analysis.md`를 참고한다. 데이터나 프로젝트 메타데이터를 쓰지 않는다.
2. 변경할 코드와 가까운 구현·테스트·설정부터 확인한다. 이름 검색으로 구분하기 어려운 호출 구조를 찾을 때만 `ast-grep` 스킬의 구조 검색을 사용한다. 조사 단계에서는 자동 치환하지 않는다. 도구가 없으면 텍스트 검색 결과를 실제 선언과 대조한다.
3. 명명·패키지·검증·오류 응답·데이터 접근·트랜잭션·테스트·빌드 관례를 근거 파일과 함께 정리한다.
4. 프론트엔드는 화면 구조와 디자인 시스템, 승인 이미지·Figma, 컴포넌트·상태·스타일·반응형 기준, Storybook·Playwright 사용 여부를 확인한다.
5. 모델링·스키마·SQL·성능 작업은 [데이터 작업 지침](references/data-feature.md)을 먼저 확인한다. IntelliJ·DataGrip에서 DB 구조를 볼 때는 `/opt/data/shared/references/jetbrains-db-metadata.md`를 따른다. 기존 DBML·ERD·마이그레이션과 IDE에서 본 스키마를 구분해 키·인덱스 명명 관례를 비교한다.
6. 기술 스택이 불분명할 때만 이 스킬 디렉터리 기준으로 `python3 scripts/detect_capabilities.py --repo "<대상 절대 경로>" --json`을 실행해 후보를 찾는다. 이미 결과에 포함된 `detector_version`, `inputs`, `fingerprint`를 얻기 위해 다시 실행하지 않는다. 지문은 감지한 설정 파일만 반영한다. 기존 도구·버전을 우선하고 의존성을 자동 설치하지 않는다.
7. 조사 결과에 따라 `/opt/custom-skills/`의 해당 주제 폴더에서 필요한 스킬을 읽는다.

공통 판정 기준: `/opt/data/shared/references/project-pattern-rules.md`, `coding-rules.md`, `implementation-decision-rules.md`, `data-design-rules.md`.

## 산출물
- 변경과 직접 관계된 프로젝트 패턴, 실제 근거 파일, 기술/버전 정보
- 유지할 관례와 충돌·미확정 사항
- 필요한 분야별 스킬 후보 및 최소 수정·테스트 방향
- 추론을 확정된 요구사항으로 전환하지 않으며 프로젝트 전체를 자동 마이그레이션하지 않는다.

복잡한 작업의 계획 요청은 `references/planning.md`를 필요할 때만 읽는다.
