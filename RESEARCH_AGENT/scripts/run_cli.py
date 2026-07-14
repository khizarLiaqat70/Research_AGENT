"""
Quick CLI runner — useful for local testing without starting FastAPI.

Usage:
    python scripts/run_cli.py "EV charging network market in Southeast Asia"
"""
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db.database import init_db
from src.pipeline.graph import run_research
from src.reporting.pdf_export import markdown_to_pdf

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or str(uuid.uuid4())[:8]


def main():
    if len(sys.argv) < 2:
        print('Usage: python scripts/run_cli.py "<business question>"')
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    init_db()
    state = run_research(query)
    report_markdown = state.get("report_markdown", "(no report generated)")

    print("\n" + "=" * 80)
    print(report_markdown)
    print("=" * 80)
    print(f"\nConfidence score: {state.get('confidence_score')}%")
    print(f"Sources: {len(state.get('sources', []))}")

    # Save both a .md and a .pdf so there's a file the user can actually keep/share
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = _slugify(query)
    md_path = OUTPUT_DIR / f"{slug}.md"
    pdf_path = OUTPUT_DIR / f"{slug}.pdf"

    md_path.write_text(report_markdown, encoding="utf-8")
    markdown_to_pdf(report_markdown, str(pdf_path), generated_for=f"Query: {query}")

    print(f"\nSaved markdown -> {md_path}")
    print(f"Saved PDF      -> {pdf_path}")


if __name__ == "__main__":
    main()
