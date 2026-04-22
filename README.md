# pptx-builder

Claude Code 플러그인으로, 프레젠테이션(.pptx) 파일을 생성하는 **5인 에이전트 팀 하네스**를 제공합니다.

기획 → 콘텐츠 → 디자인 → 빌드 → 검증의 파이프라인을 자동으로 실행하여 발표용 `.pptx` 를 만듭니다. python-pptx 기반으로 로컬에서 결정적으로 빌드됩니다.

## 특징

- **전문 에이전트 5명**: `ppt-planner`, `ppt-writer`, `ppt-designer`, `ppt-builder`, `ppt-reviewer`
- **자동 트리거**: "PPT 만들어줘", "발표자료 작성", "슬라이드 제작" 같은 자연어 요청으로 워크플로우 시작
- **부분 재실행 지원**: "3번 슬라이드만 수정", "색상 바꿔줘" 같은 후속 요청은 해당 단계만 재호출
- **품질 검증**: reviewer가 기획서 ↔ 콘텐츠 JSON ↔ 실제 `.pptx` 를 교차 비교하여 불일치를 감지
- **10종 슬라이드 타입**: title, toc, section, content, two_column, quote, image, chart, table, closing
- **테마 프리셋**: Corporate Navy / Startup Vivid / Academic Mono / Warm Neutral

## 사전 요구사항

```bash
pip install python-pptx
```

테스트 완료 버전: `python-pptx >= 1.0.2`

## 설치 (팀원용)

Claude Code CLI에서 아래 명령을 실행하면 끝입니다.

```
/plugin marketplace add hwangwonsang-88/pptx_builder
/plugin install pptx-builder@pptx-builder-marketplace
/reload-plugins
```

Private repository인 경우 먼저 GitHub 접근 권한(SSH key 또는 `gh auth login`)이 필요합니다.

## 사용법

설치 후 아무 디렉토리에서나 Claude Code를 실행하고 자연어로 요청:

```
팀 내부 공유용으로 '2026 AI 개발 로드맵' PPT 10장 정도 만들어줘
```

워크플로우가 자동으로 진행됩니다:

1. **기획** — 청중·목적·분량을 확인하고 스토리 아크·슬라이드 목차 설계
2. **콘텐츠 작성** — 각 슬라이드의 제목·bullets·speaker notes 작성
3. **디자인 설계** — 테마·폰트·레이아웃·색상 스펙 확정
4. **빌드** — python-pptx 로 `output/{제목}.pptx` 생성
5. **검증** — 기획서 ↔ 콘텐츠 ↔ .pptx 교차 비교 후 리포트

### 후속 수정 예시

```
3번 슬라이드 수치가 틀렸어. 50억이 아니라 75억이야
```

→ writer만 재호출 → builder 재빌드 → reviewer 재검증

## 산출물

| 경로 | 내용 |
|------|------|
| `output/{제목}.pptx` | 최종 프레젠테이션 파일 |
| `output/_history/` | 재빌드 시 이전 버전 자동 백업 |
| `_workspace/01_planner_outline.md` | 기획서 |
| `_workspace/02_writer_slides.json` | 슬라이드별 콘텐츠 |
| `_workspace/03_designer_spec.json` | 디자인 스펙 |
| `_workspace/_build_log.md` | 빌드 로그 (사용 폰트·경고·스킵) |
| `_workspace/04_review_report.md` | 품질 검증 리포트 |

## 구조

```
pptx_builder/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── agents/
│   ├── ppt-planner.md       # 기획·스토리라인
│   ├── ppt-writer.md        # 슬라이드 콘텐츠 작성
│   ├── ppt-designer.md      # 레이아웃·스타일
│   ├── ppt-builder.md       # python-pptx 빌드
│   └── ppt-reviewer.md      # 품질 검증
├── skills/
│   ├── ppt-workflow/        # 오케스트레이터
│   ├── ppt-planning/        # 기획 방법론
│   ├── ppt-writing/         # 6×6 규칙·notes 작성법
│   ├── ppt-design/          # 테마·레이아웃
│   ├── ppt-build/           # python-pptx 빌드 스크립트 번들
│   │   └── scripts/build_pptx.py
│   └── ppt-review/          # 검증 가이드
└── README.md
```

## 한글 폰트 주의

python-pptx 는 폰트 파일을 `.pptx` 에 임베드하지 않습니다. 기본 스펙은 `Pretendard` / `Noto Sans KR` / `맑은 고딕` fallback 을 사용하며, 발표 PC 에 해당 폰트가 설치되어 있어야 디자인이 온전히 재현됩니다.

## 라이선스

MIT

## 기여

이슈·PR 환영합니다. 에이전트 역할 수정·새 슬라이드 타입 추가·테마 프리셋 확장 등 자유롭게 제안해 주세요.
