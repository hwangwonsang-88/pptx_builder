#!/usr/bin/env python3
"""
build_pptx.py — writer/designer JSON을 받아 .pptx를 생성하는 결정적 빌더.

사용:
    python3 build_pptx.py \\
        --slides _workspace/02_writer_slides.json \\
        --spec _workspace/03_designer_spec.json \\
        --output "output/title.pptx" \\
        --log _workspace/_build_log.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


# ---------- Theme ----------

class Theme:
    def __init__(self, spec: dict[str, Any]):
        theme = spec.get("theme", {})
        palette = theme.get("palette", {})
        self.primary = self._hex(palette.get("primary", "#1F3A5F"))
        self.secondary = self._hex(palette.get("secondary", "#4A7FBF"))
        self.accent = self._hex(palette.get("accent", "#E8A33D"))
        self.bg = self._hex(palette.get("bg", "#FFFFFF"))
        self.text = self._hex(palette.get("text", "#1A1A1A"))
        self.muted = self._hex(palette.get("muted", "#6B7280"))

        fonts = theme.get("fonts", {})
        self.font_title = fonts.get("title", "Pretendard")
        self.font_body = fonts.get("body", "Pretendard")
        self.font_fallback = fonts.get("fallback", "맑은 고딕")

        sizes = theme.get("sizes", {})
        self.sz_title = sizes.get("title_pt", 32)
        self.sz_subtitle = sizes.get("subtitle_pt", 20)
        self.sz_body = sizes.get("body_pt", 20)
        self.sz_caption = sizes.get("caption_pt", 12)

        size = theme.get("slide_size", {})
        self.slide_w = size.get("width_in", 13.333)
        self.slide_h = size.get("height_in", 7.5)

    @staticmethod
    def _hex(h: str) -> RGBColor:
        h = h.lstrip("#")
        return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ---------- Slide builders ----------

def _add_textbox(
    slide, left_in, top_in, width_in, height_in, text, *,
    size_pt, color, font_name, bold=False, align=PP_ALIGN.LEFT,
):
    box = slide.shapes.add_textbox(
        Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.text = text or ""
    for para in tf.paragraphs:
        para.alignment = align
        for run in para.runs:
            run.font.name = font_name
            run.font.size = Pt(size_pt)
            run.font.color.rgb = color
            run.font.bold = bold
    return box


def _add_rect(slide, left_in, top_in, width_in, height_in, fill_color):
    from pptx.enum.shapes import MSO_SHAPE
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    return shape


def _set_notes(slide, text: str):
    if not text:
        return
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def build_title_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    title = s.get("title", "(제목 없음)")
    subtitle = s.get("subtitle", "")
    _add_textbox(
        slide, 0.8, 2.8, theme.slide_w - 1.6, 1.5, title,
        size_pt=44, color=theme.primary, font_name=theme.font_title,
        bold=True, align=PP_ALIGN.LEFT,
    )
    if subtitle:
        _add_textbox(
            slide, 0.8, 4.4, theme.slide_w - 1.6, 0.8, subtitle,
            size_pt=theme.sz_subtitle, color=theme.muted, font_name=theme.font_body,
        )
    _add_rect(slide, 0, theme.slide_h - 0.4, theme.slide_w, 0.4, theme.primary)
    _set_notes(slide, s.get("speaker_notes", ""))


def _add_title_bar(slide, theme: Theme, title: str):
    _add_textbox(
        slide, 0.8, 0.5, 11.7, 0.9, title,
        size_pt=theme.sz_title, color=theme.primary, font_name=theme.font_title,
        bold=True,
    )
    _add_rect(slide, 0.8, 1.5, 4.0, 0.05, theme.accent)


def build_content_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title = s.get("title", "(제목 없음)")
    _add_title_bar(slide, theme, title)

    bullets = s.get("bullets", []) or []
    body = s.get("body", "")
    if not bullets and body:
        bullets = [body]

    if bullets:
        box = slide.shapes.add_textbox(
            Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.2)
        )
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"• {b}"
            p.space_before = Pt(0 if i == 0 else 12)
            for run in p.runs:
                run.font.name = theme.font_body
                run.font.size = Pt(theme.sz_body)
                run.font.color.rgb = theme.text

    _set_notes(slide, s.get("speaker_notes", ""))


def build_toc_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    s = dict(s)
    if not s.get("bullets") and s.get("sections"):
        s["bullets"] = s["sections"]
    build_content_slide(prs, theme, s, warnings)


def build_section_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    num = str(s.get("section_number", s.get("index", "")))
    _add_textbox(
        slide, 0.8, 2.0, 3.0, 3.5, num,
        size_pt=160, color=theme.primary, font_name=theme.font_title, bold=True,
    )
    _add_textbox(
        slide, 4.2, 3.0, 8.3, 1.5, s.get("title", ""),
        size_pt=44, color=theme.text, font_name=theme.font_title, bold=True,
    )
    _set_notes(slide, s.get("speaker_notes", ""))


def build_two_column_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_title_bar(slide, theme, s.get("title", ""))

    left = s.get("left", {}) or {}
    right = s.get("right", {}) or {}
    bullets = s.get("bullets", []) or []
    if not left and not right and bullets:
        mid = (len(bullets) + 1) // 2
        left = {"title": "", "bullets": bullets[:mid]}
        right = {"title": "", "bullets": bullets[mid:]}

    for col, (lx, w) in [(left, (0.8, 5.7)), (right, (6.833, 5.7))]:
        if col.get("title"):
            _add_textbox(
                slide, lx, 1.8, w, 0.6, col["title"],
                size_pt=theme.sz_subtitle, color=theme.secondary,
                font_name=theme.font_title, bold=True,
            )
        box = slide.shapes.add_textbox(Inches(lx), Inches(2.5), Inches(w), Inches(4.5))
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(col.get("bullets", []) or []):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"• {b}"
            p.space_before = Pt(0 if i == 0 else 10)
            for run in p.runs:
                run.font.name = theme.font_body
                run.font.size = Pt(theme.sz_body)
                run.font.color.rgb = theme.text
    _set_notes(slide, s.get("speaker_notes", ""))


def build_quote_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    quote = s.get("quote") or s.get("body") or (s.get("bullets", []) or [""])[0]
    source = s.get("source", "")
    _add_textbox(
        slide, 1.5, 2.5, theme.slide_w - 3.0, 2.5, f"“{quote}”",
        size_pt=32, color=theme.text, font_name=theme.font_title,
        bold=False, align=PP_ALIGN.CENTER,
    )
    if source:
        _add_textbox(
            slide, 1.5, 5.2, theme.slide_w - 3.0, 0.6, f"— {source}",
            size_pt=theme.sz_subtitle, color=theme.muted, font_name=theme.font_body,
            align=PP_ALIGN.CENTER,
        )
    _set_notes(slide, s.get("speaker_notes", ""))


def build_image_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_title_bar(slide, theme, s.get("title", ""))
    img = s.get("image_path")
    if img and Path(img).exists():
        slide.shapes.add_picture(img, Inches(0.8), Inches(1.8), height=Inches(5.0))
    else:
        warnings.append(f"슬라이드 {s.get('index')}: image_path 누락/파일 없음 → placeholder 대체")
        _add_rect(slide, 0.8, 1.8, 11.7, 5.0, theme.muted)
        _add_textbox(
            slide, 0.8, 4.0, 11.7, 0.6, "[이미지 준비 중]",
            size_pt=20, color=theme.bg, font_name=theme.font_body,
            align=PP_ALIGN.CENTER,
        )
    caption = s.get("caption") or (s.get("bullets", []) or [""])[0]
    if caption:
        _add_textbox(
            slide, 0.8, 7.0, 11.7, 0.4, caption,
            size_pt=theme.sz_caption, color=theme.muted, font_name=theme.font_body,
        )
    _set_notes(slide, s.get("speaker_notes", ""))


def build_chart_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_title_bar(slide, theme, s.get("title", ""))

    data_table = s.get("data_table") or []
    chart_type_name = (s.get("chart_type") or "bar").lower()
    type_map = {
        "bar": XL_CHART_TYPE.BAR_CLUSTERED,
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE,
        "pie": XL_CHART_TYPE.PIE,
        "doughnut": XL_CHART_TYPE.DOUGHNUT,
        "area": XL_CHART_TYPE.AREA,
    }
    chart_type = type_map.get(chart_type_name, XL_CHART_TYPE.COLUMN_CLUSTERED)

    try:
        if not data_table or len(data_table) < 2:
            raise ValueError("data_table이 비어 있거나 행이 부족")
        header = data_table[0]
        rows = data_table[1:]
        categories = [str(r[0]) for r in rows]
        chart_data = CategoryChartData()
        chart_data.categories = categories
        for col_idx in range(1, len(header)):
            series_name = str(header[col_idx])
            series_values = [float(r[col_idx]) for r in rows]
            chart_data.add_series(series_name, series_values)
        slide.shapes.add_chart(
            chart_type, Inches(0.8), Inches(1.8), Inches(8.5), Inches(5.2), chart_data,
        )
    except Exception as e:
        warnings.append(f"슬라이드 {s.get('index')}: 차트 파싱 실패 ({e}) → 표로 대체")
        build_table_slide(prs, theme, {**s, "table_data": data_table}, warnings)
        return

    bullets = s.get("bullets", []) or []
    if bullets:
        box = slide.shapes.add_textbox(
            Inches(9.5), Inches(1.8), Inches(3.3), Inches(5.2)
        )
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"• {b}"
            p.space_before = Pt(0 if i == 0 else 10)
            for run in p.runs:
                run.font.name = theme.font_body
                run.font.size = Pt(16)
                run.font.color.rgb = theme.text
    _set_notes(slide, s.get("speaker_notes", ""))


def build_table_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_title_bar(slide, theme, s.get("title", ""))

    data = s.get("table_data") or []
    if not data:
        warnings.append(f"슬라이드 {s.get('index')}: table_data 비어 있음")
        data = [["(데이터 없음)"]]

    rows = len(data)
    cols = max(len(r) for r in data) if data else 1
    tbl_shape = slide.shapes.add_table(
        rows, cols, Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.2)
    )
    tbl = tbl_shape.table
    for r, row in enumerate(data):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.text = str(row[c]) if c < len(row) else ""
            for para in cell.text_frame.paragraphs:
                for run in para.runs:
                    run.font.name = theme.font_body
                    run.font.size = Pt(14 if r > 0 else 15)
                    run.font.bold = r == 0
                    run.font.color.rgb = theme.bg if r == 0 else theme.text
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = theme.primary
    _set_notes(slide, s.get("speaker_notes", ""))


def build_closing_slide(prs, theme: Theme, s: dict[str, Any], warnings: list[str]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_title_bar(slide, theme, s.get("title", "감사합니다"))

    bullets = s.get("bullets", []) or []
    if bullets:
        box = slide.shapes.add_textbox(
            Inches(2.0), Inches(2.3), Inches(9.3), Inches(3.0)
        )
        tf = box.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets[:3]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"{i+1}. {b}"
            p.space_before = Pt(0 if i == 0 else 18)
            for run in p.runs:
                run.font.name = theme.font_title
                run.font.size = Pt(24)
                run.font.color.rgb = theme.text
                run.font.bold = True

    closing_msg = s.get("closing_message") or "감사합니다"
    _add_textbox(
        slide, 0.8, 6.2, theme.slide_w - 1.6, 0.8, closing_msg,
        size_pt=28, color=theme.accent, font_name=theme.font_title,
        bold=True, align=PP_ALIGN.CENTER,
    )
    _set_notes(slide, s.get("speaker_notes", ""))


TYPE_DISPATCH = {
    "title": build_title_slide,
    "toc": build_toc_slide,
    "section": build_section_slide,
    "content": build_content_slide,
    "two_column": build_two_column_slide,
    "quote": build_quote_slide,
    "image": build_image_slide,
    "chart": build_chart_slide,
    "table": build_table_slide,
    "closing": build_closing_slide,
}


# ---------- Main ----------

def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slides", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()

    slides_path = Path(args.slides)
    spec_path = Path(args.spec)
    output_path = Path(args.output)
    log_path = Path(args.log)

    slides_data = json.loads(slides_path.read_text(encoding="utf-8"))
    spec_data = json.loads(spec_path.read_text(encoding="utf-8"))

    theme = Theme(spec_data)

    prs = Presentation()
    prs.slide_width = Inches(theme.slide_w)
    prs.slide_height = Inches(theme.slide_h)

    warnings: list[str] = []
    skipped: list[str] = []

    for s in slides_data.get("slides", []):
        stype = s.get("type", "content")
        fn = TYPE_DISPATCH.get(stype, build_content_slide)
        try:
            fn(prs, theme, s, warnings)
        except Exception as e:
            skipped.append(f"슬라이드 {s.get('index')} ({stype}): {e}")
            build_content_slide(
                prs, theme,
                {
                    "title": s.get("title", f"(슬라이드 {s.get('index')})"),
                    "bullets": [f"[빌드 오류: {e}]"],
                    "speaker_notes": s.get("speaker_notes", ""),
                    "index": s.get("index"),
                },
                warnings,
            )

    output_path = output_path.with_name(sanitize_filename(output_path.name))
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_path.exists():
        history = output_path.parent / "_history"
        history.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(str(output_path), history / f"{ts}_{output_path.name}")

    prs.save(str(output_path))

    slides_hash = hashlib.sha256(slides_path.read_bytes()).hexdigest()[:12]
    spec_hash = hashlib.sha256(spec_path.read_bytes()).hexdigest()[:12]

    log_lines = [
        "# Build Log",
        "",
        "## 실행 정보",
        f"- 시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- slides.json 해시: {slides_hash}",
        f"- spec.json 해시: {spec_hash}",
        f"- 출력 파일: {output_path} (크기: {output_path.stat().st_size} bytes)",
        f"- 슬라이드 수: {len(slides_data.get('slides', []))}",
        "",
        "## 사용 폰트 (임베드되지 않음, 발표 PC에 설치 필요)",
        f"- 제목: {theme.font_title}",
        f"- 본문: {theme.font_body}",
        f"- Fallback: {theme.font_fallback}",
        "",
        "## 경고",
    ]
    if warnings:
        log_lines += [f"- {w}" for w in warnings]
    else:
        log_lines.append("- (없음)")
    log_lines += ["", "## 스킵된 슬라이드"]
    if skipped:
        log_lines += [f"- {s}" for s in skipped]
    else:
        log_lines.append("- (없음)")

    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(log_lines), encoding="utf-8")

    print(f"Build OK: {output_path}")
    print(f"Log: {log_path}")


if __name__ == "__main__":
    main()
