"""
Convert a report's markdown text + source list into a downloadable PDF.

Why fpdf2 over reportlab: reportlab's API is built around an explicit
drawing canvas (you place text at x/y coordinates and manage page breaks
yourself). fpdf2 has a simpler "write a line, it wraps and paginates for
you" model (multi_cell), which is all a text-heavy report needs.

We never write the PDF to disk. It's assembled entirely in memory and
returned as raw `bytes`, because `st.download_button(data=...)` accepts
bytes directly -- no temp file, no cleanup.
"""
from datetime import datetime
from io import BytesIO

from fpdf import FPDF


def _render_markdown_line(pdf: FPDF, line: str) -> None:
    """Translate one line of the report's markdown into a PDF paragraph."""
    stripped = line.strip()

    if not stripped:
        pdf.ln(3)
        return

    if stripped.startswith("### "):
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 7, stripped[4:])
        pdf.set_font("Helvetica", "", 11)
    elif stripped.startswith("## "):
        pdf.set_font("Helvetica", "B", 14)
        pdf.multi_cell(0, 8, stripped[3:])
        pdf.set_font("Helvetica", "", 11)
    elif stripped.startswith("# "):
        pdf.set_font("Helvetica", "B", 16)
        pdf.multi_cell(0, 9, stripped[2:])
        pdf.set_font("Helvetica", "", 11)
    elif stripped.startswith(("- ", "* ")):
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, f"  \u2022 {stripped[2:]}")
    else:
        # fpdf2's multi_cell renders one font per call, so it can't mix
        # bold/regular within a single line the way a browser would for
        # "**bold**" markdown. We just strip the asterisks rather than
        # showing them literally -- good enough for a report PDF.
        clean = stripped.replace("**", "")
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, clean)


def generate_pdf(report_markdown: str, company: str, sources: list[dict]) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 18)
    pdf.multi_cell(0, 10, f"{company} \u2014 Financial Research Report")

    # Date
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, datetime.now().strftime("%d %B %Y"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    # Horizontal rule
    rule_y = pdf.get_y() + 2
    pdf.set_draw_color(180, 180, 180)
    pdf.line(pdf.l_margin, rule_y, pdf.w - pdf.r_margin, rule_y)
    pdf.ln(8)

    # Body
    for line in report_markdown.splitlines():
        _render_markdown_line(pdf, line)

    # Sources, numbered, at the end
    if sources:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 14)
        pdf.multi_cell(0, 8, "Sources")
        pdf.set_font("Helvetica", "", 10)
        for i, src in enumerate(sources, start=1):
            name = src.get("name") or src.get("source_name") or "Unknown source"
            date = src.get("date") or src.get("source_date") or ""
            url = src.get("url") or ""
            line = f"[{i}] {name}"
            if date:
                line += f" \u2014 {date}"
            if url:
                line += f" \u2014 {url}"
            pdf.multi_cell(0, 6, line)

    # pdf.output() returns a bytearray in fpdf2; BytesIO gives us back
    # the plain `bytes` object that st.download_button expects.
    buffer = BytesIO(pdf.output())
    return buffer.getvalue()