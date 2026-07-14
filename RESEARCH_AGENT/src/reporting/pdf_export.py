"""
Converts a report's markdown into a downloadable PDF file.

Uses `markdown` (MD -> HTML) + `xhtml2pdf` (HTML -> PDF). Both are pure
Python — no GTK/Cairo/wkhtmltopdf system binaries required, which matters
on a CPU-only Windows machine where installing native rendering
dependencies is often the actual blocker, not compute.
"""
from datetime import datetime

import markdown as md
from xhtml2pdf import pisa

from src.utils.logger import get_logger

log = get_logger("pdf_export")

_PDF_CSS = """
<style>
  body { font-family: Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.5; color: #1a1a1a; }
  h1 { font-size: 20pt; color: #12213c; border-bottom: 2px solid #12213c; padding-bottom: 6px; }
  h2 { font-size: 14pt; color: #12213c; margin-top: 22px; }
  ul { margin-left: 0; padding-left: 18px; }
  li { margin-bottom: 4px; }
  a { color: #1a56db; }
  p { margin: 6px 0; }
  .meta { color: #666; font-size: 9pt; margin-bottom: 18px; }
</style>
"""


def markdown_to_pdf(report_markdown: str, output_path: str, generated_for: str = "") -> str:
    """Render a markdown report string to a PDF file on disk. Returns the output path."""
    html_body = md.markdown(report_markdown, extensions=["extra", "sane_lists"])
    meta = f"<p class='meta'>{generated_for} &mdash; generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</p>"
    full_html = f"<html><head><meta charset='utf-8'>{_PDF_CSS}</head><body>{meta}{html_body}</body></html>"

    with open(output_path, "wb") as f:
        result = pisa.CreatePDF(src=full_html, dest=f, encoding="utf-8")

    if result.err:
        log.error(f"PDF generation reported {result.err} error(s) for '{output_path}'")
    else:
        log.info(f"PDF written to {output_path}")
    return output_path
