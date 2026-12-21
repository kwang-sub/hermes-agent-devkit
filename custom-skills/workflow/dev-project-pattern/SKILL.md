---
name: dev-project-pattern
description: 관련 소스·빌드·테스트를 살펴 프로젝트가 이미 쓰는 구조와 구현 관례를 찾는다. 데이터 작업의 범위에 따라 모델링·스키마·쿼리·성능 검토를 구분한다.
version: 0.2.2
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

IntelliJ 또는 DataGrip에서 DB 구조 확인이 필요하면 `/opt/data/shared/references/jetbrains-db-metadata.md`를 먼저 읽는다. 기존 DDL과 IDE에서 확인한 스키마를 구분하고 명명·키·인덱스 관례를 비교한다.

모델링·스키마·SQL·성능 작업을 구분할 때 [해당 지침](references/data-feature.md)을 먼저 확인한다.

새 프로젝트 진입 또는 구조·계약을 바꾸는 복잡한 요청일 때 사용한다. 작은 기존 패턴 기반 수정에서는 관련 파일만 확인하고 스킬 전체를 매번 실행하지 않는다. Orchestrator, Managed Project 등록, Kanban, 승인 스냅샷, worker 작업 분배를 전제로 하지 않는다.

## 읽기 전용 조사
1. 사용자가 지정한 현재 프로젝트 경로와 `AGENTS.md`, package/build manifest, 실제 대상 framework/JDK/DBMS 버전을 확인한다. 데이터나 프로젝트 메타데이터를 쓰지 않는다.
2. 변경할 코드와 가까운 구현·테스트·설정부터 확인한다. 이름 검색으로 구분하기 어려운 호출 구조를 찾을 때만 `ast-grep` 스킬의 구조 검색을 사용한다. 조사 단계에서는 자동 치환하지 않는다. 도구가 없으면 텍스트 검색 결과를 실제 선언과 대조한다.
3. 기존 명명, package, 검증, error/response, 데이터 access, 트랜잭션, test, 빌드 관례를 근거 파일과 함께 정리한다.
4. 프론트엔드는 현재 화면 구조와 디자인 시스템, 승인 이미지/Figma, component/state/style/breakpoint, Storybook/Playwright 도입 현황을 확인한다.
5. DB는 기존 DBML/ERD/migration, PK/FK/index 명명 및 실제 DB vendor/version 근거를 구분한다.
6. 기술 스택 자동 감지가 필요한 경우 기존 읽기 전용 `scripts/detect_capabilities.py`를 사용하되 결과를 truth가 아닌 후보로 해석한다. 프로젝트의 기존 도구·버전 우선, 추가 의존성 자동 설치 금지.
7. 조사 결과에 따라 `/opt/custom-skills/`의 해당 주제 폴더에서 필요한 스킬을 읽는다.

공통 판정 기준: `/opt/data/shared/references/project-pattern-rules.md`, `coding-rules.md`, `implementation-decision-rules.md`, `data-design-rules.md`.

## 산출물
- 변경과 직접 관계된 프로젝트 패턴, 실제 근거 파일, 기술/버전 정보
- 유지할 관례와 충돌·미확정 사항
- 필요한 분야별 스킬 후보 및 최소 수정·테스트 방향
- 추론을 확정된 요구사항으로 전환하지 않으며 프로젝트 전체를 자동 마이그레이션하지 않는다.

복잡한 작업의 계획 요청은 `references/planning.md`를 필요할 때만 읽는다. 프로젝트 등록이나 별도 승인 단계는 만들지 않는다.
