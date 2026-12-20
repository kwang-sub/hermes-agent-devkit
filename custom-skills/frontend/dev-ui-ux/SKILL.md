---
name: dev-ui-ux
description: 프로젝트 디자인 시스템에 맞춰 화면의 접근성, 반응형 배치, 입력 피드백과 차트 표현을 점검한다.
version: 0.3.0
author: local
platforms: [linux]
metadata:
  hermes:
    slash_suggest: false
    tags: [dev, frontend, ui, ux, accessibility, responsive, design-reference, design-system, chart]
    related_skills: [dev-frontend-feature, dev-nextjs-feature, dev-frontend-test, dev-api-spec]
    requires_tools: [terminal]
---

# dev-ui-ux

보이는 UI/interaction을 설계·구현·리뷰할 때만 사용하는 quality 기능이다. UI/UX Pro Max 전체 실행 환경을 복제하지 않고 upstream의 안정적인 원칙을 프로젝트 우선 adapter로 사용한다.

제공된 이미지나 Figma 시안이 있으면 확인 가능한 요소를 기준으로 구현을 검토한다. 시안이 없는 화면은 기존 디자인 시스템과 같은 기능의 UI 패턴을 따른다.

## 우선순위

REFERENCE_DRIVEN + APPROVED:

```text
사용자/Task 명시 요구
→ Approved Reference의 OBSERVED 근거
→ 프로젝트 기존 Design System/component/token/convention
→ 같은 화면/도메인의 기존 UI 패턴
→ INFERRED 근거
→ dev-ui-ux 기준
→ 일반 UI best practice
```

REFERENCE 상태:

```text
사용자/Task 명시 요구
→ 프로젝트 기존 Design System/component/token/convention
→ Reference의 방향성
→ dev-ui-ux 기준
```

CODE_DRIVEN:

```text
사용자/Task 명시 요구
→ 프로젝트 기존 Design System/component/token
→ 같은 화면/도메인의 기존 UI 패턴
→ dev-ui-ux 기준
→ 일반 UI best practice
```

Public 스킬 추천 때문에 기존 UI를 자동 redesign하지 않는다. 접근성/correctness 문제로 승인 디자인과 충돌하면 조용히 바꾸지 않고 `Design Conflict`로 보고한다.

## 적용 대상

```text
layout/page/component visual
interaction/navigation/form UX
responsive
accessibility
typography/color/spacing
chart/data visualization
loading/empty/error 상태
```

pure backend/API/DB/DevOps에는 적용하지 않는다.

## UI/UX 기본 기준

1. Accessibility
2. Touch & Interaction
3. Performance / layout stability
4. Approved/project style consistency
5. Layout & Responsive
6. Typography & Color
7. Animation / reduced motion
8. Forms & Feedback
9. Navigation
10. Charts & Data

상세 checklist는 `references/baseline.md`를 필요할 때만 읽는다.

## Reference의 UNKNOWN 처리

이미지/Figma에 없는 상태를 UI/UX가 임의의 product 동작으로 채우지 않는다.

```text
Reference UNKNOWN
+ 프로젝트 패턴 있음
→ 프로젝트 패턴 사용

Reference UNKNOWN
+ 프로젝트 패턴 없음
+ 접근성/사용성상 최소 상태 필요
→ 최소 제안 + 근거 기록

product 의미 결정 필요
→ Open Question
```

## Financial/Data UI 추가 확인

금액·수익률·차트처럼 데이터 밀도가 높은 화면에서는 다음을 확인한다.

```text
색상만으로 positive/negative 의미 전달 금지
숫자/단위/소수점/기준일 일관성
긴 금액과 작은 viewport overflow
chart legend/tooltip/accessible color
loading/empty/error와 stale 데이터 구분
```

## Dependency 통제

```text
기존 component/library
→ framework/platform 기본
→ 이미 설치된 의존성
→ 그래도 부족할 때만 새 의존성 제안
```

## 확인 근거

```text
스킬: dev-ui-ux
프론트엔드 방식
디자인 원본 / Status / Fidelity
Observed / Inferred / Unknown
Existing Component/Token references
접근성 영향
반응형 화면 상태
Interaction/loading/error states
차트의 의미
디자인 충돌
Verification
```
