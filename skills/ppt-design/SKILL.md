---
name: ppt-design
description: PPT 레이아웃·색상·폰트·시각 스타일 설계 가이드. ppt-designer 에이전트가 디자인 스펙 JSON을 생성할 때 사용한다. python-pptx 제약 범위 내에서 구현 가능한 테마·레이아웃 패턴 제공.
---

# PPT Design — 시각 스타일·레이아웃 설계

writer의 콘텐츠를 시각으로 변환하는 **결정 레이어**. 여기서 내리는 결정이 builder의 작업 난이도와 최종 품질을 결정한다.

## 설계 원칙

1. **일관성 > 화려함.** 색 5개·폰트 2개·레이아웃 4~5개로 전체 슬라이드를 커버한다.
2. **콘트라스트가 가독성이다.** 배경-글자 명도 대비 최소 4.5:1 (WCAG AA).
3. **python-pptx 제약 준수.** SmartArt·복잡한 애니메이션·마스킹 불가. 도형+텍스트박스+이미지+기본 차트로 표현 가능한 디자인만 설계.
4. **한글 폰트 우선.** 한국어 사용이면 Pretendard / Noto Sans KR / 맑은 고딕 / 나눔스퀘어 중 선택. fallback 지정 필수.

## 기본 테마 프리셋

청중·톤에 따라 아래 중 선택하거나 유사하게 변형:

### Corporate Navy (경영진 보고·제안서)
```json
{
  "name": "Corporate Navy",
  "palette": {
    "primary": "#1F3A5F",
    "secondary": "#4A7FBF",
    "accent": "#E8A33D",
    "bg": "#FFFFFF",
    "text": "#1A1A1A",
    "muted": "#6B7280"
  },
  "fonts": {"title": "Pretendard", "body": "Pretendard", "fallback": "맑은 고딕"}
}
```

### Startup Vivid (피치덱·스타트업)
```json
{
  "palette": {
    "primary": "#6B46E5",
    "secondary": "#10B981",
    "accent": "#F59E0B",
    "bg": "#FAFAFA",
    "text": "#111827",
    "muted": "#9CA3AF"
  }
}
```

### Academic Mono (학술·교육)
```json
{
  "palette": {
    "primary": "#0F172A",
    "secondary": "#475569",
    "accent": "#DC2626",
    "bg": "#FFFFFF",
    "text": "#0F172A",
    "muted": "#64748B"
  },
  "fonts": {"title": "Noto Serif KR", "body": "Noto Sans KR", "fallback": "바탕"}
}
```

### Warm Neutral (내부 워크숍·친근한 톤)
```json
{
  "palette": {
    "primary": "#8B4513",
    "secondary": "#D2691E",
    "accent": "#228B22",
    "bg": "#FDF6E3",
    "text": "#2F1B14",
    "muted": "#8B7355"
  }
}
```

## 슬라이드 크기 선택

| 비율 | width_in × height_in | 용도 |
|------|---------------------|------|
| 16:9 (기본) | 13.333 × 7.5 | 최신 빔프로젝터·모니터·Zoom |
| 4:3 | 10 × 7.5 | 구형 장비, 인쇄 배포용 |
| A4 세로 | 8.27 × 11.69 | 보고서형 슬라이드 |

별도 요청이 없으면 16:9 사용.

## 타이포그래피

### 크기 (pt)
| 요소 | 최소 | 권장 |
|------|------|------|
| 표지 제목 | 40 | 44~52 |
| 섹션 제목 | 36 | 40~44 |
| 슬라이드 제목 | 28 | 30~36 |
| 부제 | 20 | 22~24 |
| 본문 bullet | 18 | 20~22 |
| 표/차트 라벨 | 12 | 14~16 |
| 캡션/출처 | 10 | 11~12 |

### 굵기
- 제목: Bold (700)
- 강조 bullet: Semibold (600)
- 본문: Regular (400)
- 캡션: Regular (400), 색상을 muted로

### 행간
- 제목: 1.1~1.2
- 본문: 1.35~1.5
- bullet 사이 간격 (space_before_pt): 8~12

## 레이아웃 템플릿

각 슬라이드 타입별 위치·크기 기본값 (13.333 × 7.5 inch 기준):

### title
```
타이틀: left=0.8, top=2.8, width=11.7, height=1.5
서브타이틀: left=0.8, top=4.4, width=11.7, height=0.8
하단 액센트 바: left=0, top=7.1, width=13.333, height=0.4, fill=primary
```

### content (기본 본문)
```
타이틀: left=0.8, top=0.5, width=11.7, height=0.9
타이틀 하단 구분선: left=0.8, top=1.5, width=4.0, height=0.03, fill=accent
본문 bullet 영역: left=0.8, top=1.8, width=11.7, height=5.2
페이지 번호: left=12.5, top=7.1, width=0.5, height=0.3
```

### two_column
```
타이틀: 동일
좌측 영역: left=0.8, top=1.8, width=5.7, height=5.2
우측 영역: left=6.833, top=1.8, width=5.7, height=5.2
각 영역: 상단 소제목 + bullets
```

### section
```
큰 숫자: left=0.8, top=2.0, width=3.0, height=3.5, fontsize=160, color=primary
섹션명: left=4.2, top=3.0, width=8.3, height=1.5, fontsize=44
```

### chart
```
타이틀: 동일
차트 영역: left=0.8, top=1.8, width=8.5, height=5.2
인사이트 bullets: left=9.5, top=1.8, width=3.3, height=5.2
```

### table
```
타이틀: 동일
표 영역: left=0.8, top=1.8, width=11.7, height=5.2
```

### closing
```
요약 3줄: left=2.0, top=2.5, width=9.3, height=3.0 (각 줄 대제목+한줄)
감사 메시지: left=0.8, top=6.2, width=11.7, height=0.8, align=center
```

## 시각 요소 선택 기준

### 차트 유형
| 데이터 성격 | 권장 차트 |
|------------|----------|
| 시간 흐름 | line |
| 카테고리 비교 | bar (수평) 또는 column (수직) |
| 구성비 (5개 이하) | pie |
| 상관관계 | scatter |
| 다차원 비교 | stacked bar |

python-pptx에서 지원되는 차트 타입: `XL_CHART_TYPE.BAR_CLUSTERED`, `COLUMN_CLUSTERED`, `LINE`, `PIE`, `DOUGHNUT`, `AREA`, `SCATTER`.

### 아이콘/이미지
- python-pptx는 이미지 파일(PNG/JPG) 삽입만 지원. SVG는 이미지로 변환 필요.
- 아이콘이 필요하면 이모지 문자 또는 미리 다운로드한 PNG 사용
- 이미지 없으면 도형(직사각형·원)+색으로 시각 은유 대체

### 강조 기법
- 핵심 수치: 큰 폰트(60pt+)로 독립 배치
- 핵심 단어: accent 색상
- 비교: before를 muted, after를 primary로

## 제약 및 워크어라운드

| 하고 싶은 것 | python-pptx 지원 | 워크어라운드 |
|-------------|-----------------|-------------|
| SmartArt 조직도 | ❌ | 직사각형+선 수동 조합 또는 이미지 |
| 그라디언트 배경 | 제한적 | solid color 사용 또는 미리 만든 배경 이미지 |
| 텍스트 그림자 | ✅ | `shadow` 속성 |
| 아이콘 폰트(Font Awesome) | ❌ | 이모지 또는 PNG 아이콘 |
| 애니메이션/전환 | ❌ | 포기 또는 사용자가 수동 추가 |
| 3D 효과 | ❌ | 평면 디자인으로 대체 |
| 배경 투명 이미지 오버레이 | ✅ | `transparency` 속성 |
| 한글 세로쓰기 | ❌ | 가로 유지 권장 |

## 스펙 JSON 검증

designer가 출력한 스펙이 builder에서 문제없이 작동하려면:
- [ ] 모든 색상이 `#RRGGBB` 형식
- [ ] 모든 pt/in 값이 숫자형 (문자열 아님)
- [ ] `slide_designs` 배열 길이 = writer의 `slides` 배열 길이
- [ ] 레이아웃 이름이 `layouts` 객체의 키와 일치
- [ ] 차트 슬라이드는 writer의 `data_table`을 참조할 수 있는지 확인
