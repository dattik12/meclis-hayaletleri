"""Build rapor_en.pdf from rapor_en.md, reusing build_pdf's parser and styles."""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate

import build_pdf  # reuse parse_md, styles, font registration

MARGIN = build_pdf.MARGIN


def build():
    here = Path(__file__).parent
    md_path = here / "rapor_en.md"
    pdf_path = here / "rapor_en.pdf"

    md_text = md_path.read_text(encoding="utf-8")

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=MARGIN,
        title="Ghosts of Parliament - BIG DATA 401 Final Project",
        author="Cagatay, Zeynep, Bulent",
    )

    story = list(build_pdf.parse_md(md_text))
    doc.build(story)
    print(f"PDF created: {pdf_path}")


if __name__ == "__main__":
    build()
