---
name: ppt-workflow
description: PPT/프레젠테이션/슬라이드/.pptx 제작 요청을 처리하는 오케스트레이터. 사용자가 "PPT 만들어줘", "발표자료 작성", "프레젠테이션 제작", "슬라이드 만들기", "파워포인트", "pptx" 같은 키워드로 요청하거나, 기존 PPT를 "수정/다시 실행/업데이트/보완/재실행/이전 결과 기반으로 개선" 해달라고 요청할 때 반드시 이 스킬을 사용하라. 기획→콘텐츠→디자인→빌드→검증의 5단계 팀 워크플로우를 실행한다.
---

# PPT Workflow Orchestrator

기획·콘텐츠·디자인·빌드·검증 5단계를 에이전트 팀으로 실행하여 `.pptx` 파일을 생성한다.

**실행 모드:** 에이전트 팀 (파이프라인 + 생성-검증 패턴). 팀원 5명이 `_workspace/` 디렉토리에 순차적으로 산출물을 쌓아 빌드와 검증을 진행한다.

## Phase 0: 컨텍스트 확인

오케스트레이터 시작 시, 아래 상태를 확인하여 실행 모드를 판별한다:

| 상태 | 판정 | 동작 |
|------|------|------|
| `_workspace/`가 없고 사용자가 새 PPT 요청 | **초기 실행** | Phase 1부터 전체 실행 |
| `_workspace/` 존재, 사용자가 부분 수정 요청 ("3번 슬라이드만 수정", "색상 바꿔줘") | **부분 재실행** | 해당 에이전트만 재호출, 이후 단계 재실행 |
| `_workspace/` 존재, 사용자가 전혀 다른 주제로 새 PPT 요청 | **새 실행** | 기존 `_workspace/`를 `_workspace_prev/`로 이동 후 Phase 1부터 실행 |
| `_workspace/` 존재, 검증 리포트에 FAIL/PASS_WITH_FIXES | **재호출 체인** | 리뷰 리포트가 지목한 에이전트 재호출 |

확인 방법: `ls {프로젝트}/_workspace/` 및 필요시 `cat _workspace/04_review_report.md`로 리포트 확인.

## Phase 1: 요구사항 수집 및 팀 구성

1. 사용자 요청을 확인하고, 아래 정보가 부족하면 3개 이내 질문으로 확인:
   - **주제**: 무엇에 대한 PPT인지
   - **청중/목적**: 누구에게 무엇을 전달하고자 하는지
   - **분량**: 대략적 슬라이드 수 또는 발표 시간
   - **톤/무드**: 포멀 / 캐주얼 / 스타트업 피치 / 교육 / 보고서 등
   - **참고자료**: Google Drive 경로, 기존 문서 등 (선택)
   - **출력 경로**: 기본값 `output/{제목}.pptx`

2. `TeamCreate` 로 팀 구성:
   - 리더: 오케스트레이터 (자신)
   - 팀원: `ppt-planner`, `ppt-writer`, `ppt-designer`, `ppt-builder`, `ppt-reviewer` (모두 `general-purpose` 타입, `model: "opus"`)

3. `_workspace/` 디렉토리를 생성.

## Phase 2: 기획 (ppt-planner)

- `TaskCreate` → `ppt-planner` 에게 할당
- 입력: 사용자 요구사항 메시지
- 산출: `_workspace/01_planner_outline.md`
- 확인 포인트: 목차가 합리적인가, 필요시 사용자에게 목차 확인 받기 (중요한 PPT일수록 권장)

## Phase 3: 콘텐츠 작성 (ppt-writer)

- `TaskCreate` → `ppt-writer` 에게 할당 (의존: Phase 2)
- 입력: `_workspace/01_planner_outline.md`
- 산출: `_workspace/02_writer_slides.json`

## Phase 4: 디자인 설계 (ppt-designer)

- `TaskCreate` → `ppt-designer` 에게 할당 (의존: Phase 3)
- 입력: outline.md + slides.json
- 산출: `_workspace/03_designer_spec.json`

## Phase 5: 빌드 (ppt-builder)

- `TaskCreate` → `ppt-builder` 에게 할당 (의존: Phase 4)
- 입력: slides.json + designer_spec.json
- 산출: `output/{제목}.pptx` + `_workspace/_build_log.md`

## Phase 6: 검증 (ppt-reviewer)

- `TaskCreate` → `ppt-reviewer` 에게 할당 (의존: Phase 5)
- 입력: `.pptx` + 모든 워크스페이스 파일
- 산출: `_workspace/04_review_report.md`

리포트 결과에 따라 분기:
- **PASS** → Phase 7 완료 보고
- **PASS_WITH_FIXES** → 사용자에게 minor 이슈를 알리고, 수용 여부 확인 후 재호출 또는 완료
- **FAIL** → 리포트가 지목한 에이전트를 재호출 (최대 2회 재호출, 이후에도 FAIL 시 사용자에게 에스컬레이션)

## Phase 7: 사용자 보고 및 피드백

1. 최종 `.pptx` 경로와 검증 판정을 사용자에게 보고
2. 주요 디자인 결정(테마, 색상, 폰트)과 슬라이드 수를 간단히 요약
3. **피드백 요청**: "결과에서 개선할 부분이 있나요? 특정 슬라이드만 수정하거나 톤을 바꿀 수 있어요."

피드백 수신 시 Phase 0의 "부분 재실행" 경로로 재진입.

## 데이터 전달 프로토콜

- **파일 기반**: `_workspace/` 디렉토리에 번호 prefix로 저장 (`01_`, `02_`, `03_`, `04_`)
- **메시지 기반**: 팀원 간 `SendMessage`로 다음 단계 활성화 및 경로 전달
- **태스크 기반**: `TaskCreate`로 의존 관계 명시, 진행 상황 추적
- 최종 `.pptx`는 사용자 지정 경로(기본 `output/`)에 출력

## 에러 핸들링

| 상황 | 대응 |
|------|------|
| 에이전트가 중간 산출물을 생성하지 못함 | 1회 재시도 → 실패 시 오케스트레이터가 이전 Phase로 롤백하여 입력 재검토 |
| python-pptx 미설치 | 사용자에게 `pip install python-pptx` 안내 후 중단 |
| 빌드 성공하지만 리뷰에서 반복 FAIL | 3회 이상 실패 시 사용자에게 개입 요청 (수동 조정 권장) |
| 참고자료 접근 실패 (Drive 권한 등) | 해당 자료 없이 진행하고 outline에 "참고자료 없음" 기록 |
| 상충 데이터 (ex. outline 12슬라이드 vs slides.json 14슬라이드) | 자동 삭제 금지. 양쪽을 리뷰 리포트에 병기하여 사용자 결정 |

## 팀 크기 및 재구성

- 기본 팀: 5명 (planner, writer, designer, builder, reviewer)
- 재호출 체인에서는 필요 에이전트만 선택적으로 활성화
- Phase 종료 후 팀은 유지 (재호출 지원), 세션 종료 시 `TeamDelete`

## 테스트 시나리오

### 정상 흐름
사용자: "팀 내부 공유용으로 '2026 AI 개발 로드맵' PPT 10장 정도 만들어줘"
1. Phase 1: 간단 질문 (청중 확인) → 팀 생성
2. Phase 2: planner가 outline 생성 (10슬라이드)
3. Phase 3: writer가 bullets/노트 작성
4. Phase 4: designer가 Navy 테마 스펙 작성
5. Phase 5: builder가 `output/2026_AI_로드맵.pptx` 생성
6. Phase 6: reviewer가 PASS 판정
7. Phase 7: 사용자에게 보고 + 피드백 요청

### 에러 흐름: 재호출 체인
사용자 피드백: "3번 슬라이드 수치가 틀렸어. 50억이 아니라 75억이야"
1. Phase 0: `_workspace/` 존재 감지 → 부분 재실행 판정
2. `ppt-writer` 만 재호출, `slides.json`의 슬라이드 3 수정
3. `ppt-builder` 재호출하여 재빌드
4. `ppt-reviewer` 재검증 → PASS
5. 사용자에게 수정 완료 보고

## 참조

- 에이전트 정의: `.claude/agents/ppt-*.md`
- 역할별 스킬: `.claude/skills/ppt-planning`, `ppt-writing`, `ppt-design`, `ppt-build`, `ppt-review`
