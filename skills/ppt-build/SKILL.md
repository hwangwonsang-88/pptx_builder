---
name: ppt-build
description: python-pptx 기반 .pptx 파일 생성 스킬. ppt-builder 에이전트가 writer/designer JSON을 받아 실제 파일을 렌더할 때 사용한다. scripts/build_pptx.py 헬퍼가 번들되어 있어 슬라이드 타입별 생성 함수를 바로 호출 가능.
---

# PPT Build — python-pptx 빌드 실행

writer의 콘텐츠 JSON과 designer의 스펙 JSON을 받아 `.pptx` 파일을 결정적으로 생성한다.

## 기본 사용법

빌드는 번들된 헬퍼 스크립트 `scripts/build_pptx.py`를 사용한다. 직접 python-pptx를 수동 조립하지 말고 헬퍼를 호출한다.

```bash
python3 .claude/skills/ppt-build/scripts/build_pptx.py \
  --slides _workspace/02_writer_slides.json \
  --spec _workspace/03_designer_spec.json \
  --output "output/제목.pptx" \
  --log _workspace/_build_log.md
```

헬퍼는 두 JSON을 읽어 슬라이드 타입별 생성 함수를 순차 호출하고, 결과 `.pptx`와 로그를 출력한다.

## 헬퍼의 슬라이드 타입별 함수

| writer `type` | 호출되는 함수 | 주요 로직 |
|---------------|--------------|----------|
| `title` | `build_title_slide` | 제목+부제+하단 액센트 바 |
| `toc` | `build_toc_slide` | 섹션 번호+이름 리스트 |
| `section` | `build_section_slide` | 큰 숫자+섹션명 |
| `content` | `build_content_slide` | 제목+bullets |
| `two_column` | `build_two_column_slide` | 좌우 2개 bullet 영역 |
| `quote` | `build_quote_slide` | 인용문+출처 |
| `image` | `build_image_slide` | 이미지+캡션 (파일 없으면 placeholder) |
| `chart` | `build_chart_slide` | 차트+인사이트 bullet |
| `table` | `build_table_slide` | 표+설명 |
| `closing` | `build_closing_slide` | 요약 3줄+감사 |

알 수 없는 타입은 `build_content_slide`로 fallback.

## 헬퍼 확장 시 주의

스펙이 헬퍼 기본값으로 커버되지 않을 때만 헬퍼를 수정한다. 규칙:
1. 기존 함수는 시그니처를 바꾸지 않는다 (재현성)
2. 새 슬라이드 타입 추가 시 새 함수를 만들고 `TYPE_DISPATCH` 딕셔너리에 등록
3. 색·폰트 로직은 `Theme` 클래스에 집중 (산발적 if 금지)

## 한글 폰트 처리

python-pptx는 폰트 파일을 `.pptx`에 임베드하지 않는다. 따라서:
- 스펙의 `fonts.title`/`body`를 그대로 적용
- 시스템에 해당 폰트가 없으면 발표 PC에서 fallback으로 대체 렌더링
- 빌드 로그에 "사용 폰트: Pretendard (임베드 안 됨, 발표 PC에 설치 필요)" 기록

## 에러 대응

### 필수 필드 누락
writer JSON에 `slides[i].title`이 없으면: 해당 슬라이드에 `"(제목 없음)"` 플레이스홀더, 로그에 WARN 기록.

### 이미지 파일 없음
`image` 타입 슬라이드의 `image_path`가 없거나 파일이 없으면: 회색 직사각형+"이미지 준비 중" 텍스트 플레이스홀더, 로그에 WARN.

### 차트 데이터 파싱 실패
`data_table`이 잘못된 형식이면: 해당 슬라이드를 표(table)로 fallback 렌더.

### 출력 경로 문제
`output/` 디렉토리가 없으면 자동 생성. 파일명에 OS 금지 문자(`/`, `\`, `:`, `*`, `?`, `"`, `<`, `>`, `|`)가 있으면 `_`로 치환.

## 빌드 로그 스키마

`_workspace/_build_log.md`:

```markdown
# Build Log

## 실행 정보
- 시각: 2026-04-21 14:30:00
- slides.json 해시: abc123
- spec.json 해시: def456
- 출력 파일: output/제목.pptx (크기: 240KB)

## 사용 폰트
- 제목: Pretendard → 시스템 존재 확인됨
- 본문: Pretendard → 시스템 존재 확인됨

## 경고
- 슬라이드 5: image_path 지정됐으나 파일 없음 → placeholder로 대체
- 슬라이드 9: data_table 비어 있음 → 빈 표로 렌더

## 스킵된 슬라이드
(없음)
```

## 재빌드 방침

- 이전 `.pptx`를 `output/_history/{YYYYMMDD_HHMMSS}.pptx`로 이동 후 새 파일 생성
- 재현성 원칙: 동일 JSON → 동일 `.pptx` (난수·타임스탬프 삽입 금지)

## 검증 후 단계

빌드 완료 → reviewer에게 파일 경로 및 로그 전달.
