---
name: ppt-review
description: PPT 품질 검증 스킬. ppt-reviewer 에이전트가 생성된 .pptx를 열어 콘텐츠/구조/디자인/노트를 체크할 때 사용한다. python-pptx로 실제 파일을 읽어 기획서·콘텐츠JSON과 교차 비교하는 방법론 제공.
---

# PPT Review — 품질 검증 실행 가이드

reviewer가 빌드된 `.pptx`를 **실제로 열어** 원본 기획서·콘텐츠 JSON과 교차 비교하여 품질을 판정하는 방법.

## 원칙: 경계면 교차 비교

단일 산출물만 보면 "있는 것"은 확인되지만 "빠진 것"은 안 보인다. 반드시 다음 3개를 같이 본다:

1. `_workspace/01_planner_outline.md` — 계획
2. `_workspace/02_writer_slides.json` — 작성된 콘텐츠
3. `output/{file}.pptx` — 실제 산출물

이 3개 간의 **불일치**가 버그다. 예:
- planner는 12슬라이드, slides.json은 13개, .pptx는 12개 → writer 또는 builder가 슬라이드 하나를 누락
- planner outline의 slide 5 takeaway는 "매출 성장", .pptx slide 5 본문은 "팀 소개" → 목차가 뒤섞임

## 검증 스크립트 (reviewer가 그대로 실행)

```python
import json
from pathlib import Path
from pptx import Presentation

def extract_pptx(path):
    prs = Presentation(path)
    out = []
    for i, slide in enumerate(prs.slides, 1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    texts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    texts.append(" | ".join(c.text for c in row.cells))
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        out.append({"index": i, "texts": texts, "notes": notes})
    return out

outline = Path("_workspace/01_planner_outline.md").read_text(encoding="utf-8")
slides_json = json.loads(Path("_workspace/02_writer_slides.json").read_text(encoding="utf-8"))
pptx_slides = extract_pptx("output/xxx.pptx")

# 검사 1: 개수 일치
assert len(pptx_slides) == slides_json["meta"]["total_slides"], \
    f"슬라이드 개수 불일치: pptx={len(pptx_slides)}, json={slides_json['meta']['total_slides']}"

# 검사 2: 각 슬라이드의 title 포함 여부
for js, ps in zip(slides_json["slides"], pptx_slides):
    title = js.get("title", "")
    if title and not any(title in t for t in ps["texts"]):
        print(f"WARN slide {ps['index']}: json title '{title}' 이 pptx에 없음")

# 검사 3: [확인 필요] 마커 잔존 여부
for ps in pptx_slides:
    all_text = " ".join(ps["texts"]) + " " + ps["notes"]
    if "[확인 필요" in all_text:
        print(f"BLOCKER slide {ps['index']}: [확인 필요] 마커 잔존")

# 검사 4: speaker notes 존재 (표지/마무리 제외)
for ps in pptx_slides[1:-1]:
    if not ps["notes"]:
        print(f"MAJOR slide {ps['index']}: speaker notes 없음")
```

이 스크립트를 reviewer 에이전트가 Bash 또는 임시 파일로 실행하여 결과를 수집한다.

## 검증 카테고리별 체크

### A. 콘텐츠 정확성 (심각도: Blocker/Major)
- [ ] 각 슬라이드가 planner `takeaway`와 일치 (Major)
- [ ] 오탈자 (Minor)
- [ ] 수치 일관성 (slides.json의 값과 .pptx 렌더 값이 동일) (Blocker)
- [ ] `[확인 필요]` 마커 잔존 여부 (Blocker)
- [ ] 한글 자모 분리 깨짐 (ㅎㅏㄴㄱㅡㄹ) (Blocker)

### B. 구조·순서 (심각도: Blocker/Major)
- [ ] 슬라이드 개수 일치 (planner ↔ json ↔ pptx) (Blocker)
- [ ] 목차 슬라이드가 실제 섹션 순서와 일치 (Major)
- [ ] 섹션 구분 슬라이드 배치 (Minor)

### C. 디자인·가독성 (심각도: Major/Minor)
- [ ] 제목 폰트 ≥ 28pt (Major)
- [ ] 본문 폰트 ≥ 18pt (Major)
- [ ] bullet 수 ≤ 7 (Major)
- [ ] 텍스트 박스 겹침 또는 경계 이탈 (Major, python-pptx에서는 직접 측정 어려움 — slides_json 텍스트 길이로 휴리스틱 추정)

### D. Speaker Notes (심각도: Major)
- [ ] 표지·마무리 제외 모든 슬라이드에 notes 존재 (Major)
- [ ] notes가 본문과 모순 없음 (Major)

### E. 빌드 로그 확인 (심각도: Major)
- [ ] `_build_log.md`의 경고 목록 검토 (예: 이미지 누락, 차트 fallback)
- [ ] 스킵된 슬라이드 존재 시 blocker

## 판정 기준

| 판정 | 조건 |
|------|------|
| **PASS** | Blocker 0, Major 0~2, Minor 무관 |
| **PASS_WITH_FIXES** | Blocker 0, Major 3+, 또는 Minor만 다수 |
| **FAIL** | Blocker 1 이상 |

## 리포트 템플릿

`_workspace/04_review_report.md`:

```markdown
# PPT 검증 리포트

## 종합 판정
[PASS | PASS_WITH_FIXES | FAIL]

## 검증 요약
- 검증 슬라이드 수: N
- Blocker: N건 / Major: N건 / Minor: N건

## 이슈 상세

### [BLOCKER] 슬라이드 3: 수치 불일치
- 관찰: pptx 본문 "매출 120억", slides.json "150억", planner outline "150억"
- 원인 추정: builder 또는 writer 단계 오류
- 권장: `ppt-writer` 재호출 → slides.json 확인 후 `ppt-builder` 재빌드

### [MAJOR] 슬라이드 7: bullet 8개
- 관찰: 권장 5개 초과
- 권장: `ppt-writer` 에게 분할 또는 축약 요청

### [MINOR] 슬라이드 4: 오탈자 "프로레스" → "프로세스"
- 권장: writer 수정 후 builder 재빌드

## 권장 후속 작업 순서
1. `ppt-writer` 재호출: 슬라이드 3, 4, 7
2. `ppt-builder` 재빌드
3. 본 스킬 재실행하여 Blocker 해소 확인
```

## 재검증 시 포커스

이전 리포트의 Blocker·Major 이슈가 모두 해소되었는지 우선 확인. 새로 생긴 이슈가 없어야 PASS.

## 한계 인정

python-pptx로 정확히 측정 불가능한 것:
- 텍스트 박스 내에서 실제 줄바꿈이 몇 줄로 렌더되는지 (폰트 의존)
- 색상 대비의 정확한 WCAG 준수 여부 (계산 가능하지만 대략 추정)
- 시각적 여백·균형

이런 항목은 리포트에 "시각 확인 권장"으로 표시하고 사용자에게 파일 열어 확인을 요청.
