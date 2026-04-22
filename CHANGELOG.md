# Changelog

## 0.1.0 — 2026-04-22

### 초기 릴리스
- 5인 에이전트 팀: `ppt-planner`, `ppt-writer`, `ppt-designer`, `ppt-builder`, `ppt-reviewer`
- 6개 스킬: `ppt-workflow` (오케스트레이터) + `ppt-planning`, `ppt-writing`, `ppt-design`, `ppt-build`, `ppt-review`
- python-pptx 기반 빌드 스크립트 (`scripts/build_pptx.py`) 번들
- 10종 슬라이드 타입 지원: title / toc / section / content / two_column / quote / image / chart / table / closing
- 4개 테마 프리셋: Corporate Navy / Startup Vivid / Academic Mono / Warm Neutral
- 부분 재실행·재호출 체인 지원
- 교차 비교 기반 품질 검증 (기획서 ↔ 콘텐츠 JSON ↔ 실제 .pptx)
