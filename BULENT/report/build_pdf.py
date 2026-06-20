"""Build rapor.pdf from rapor.md using reportlab with Arial (Turkish support)."""

import re
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Preformatted, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register Arial with Turkish/Latin-Extended support
FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial",       str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold",  str(FONT_DIR / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic",str(FONT_DIR / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONT_DIR / "arialbi.ttf")))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Arial",
    normal="Arial", bold="Arial-Bold",
    italic="Arial-Italic", boldItalic="Arial-BoldItalic")

W, H = A4
MARGIN = 1.7 * cm

# ── Styles ───────────────────────────────────────────────────────────────────

base = getSampleStyleSheet()

def style(name, parent="Normal", **kw):
    s = ParagraphStyle(name, parent=base[parent], **kw)
    return s

S = {
    "title":   style("title",   "Title",   fontSize=15, leading=18, spaceAfter=3,
                     fontName="Arial-Bold", alignment=TA_CENTER),
    "meta":    style("meta",    "Normal",  fontSize=8.5, leading=11, spaceAfter=2,
                     fontName="Arial",
                     textColor=colors.HexColor("#555555"), alignment=TA_CENTER),
    "h1":      style("h1",      "Heading1", fontSize=12, leading=15, spaceBefore=10,
                     spaceAfter=3, fontName="Arial-Bold",
                     textColor=colors.HexColor("#1a1a2e")),
    "h2":      style("h2",      "Heading2", fontSize=10.5, leading=13, spaceBefore=7,
                     spaceAfter=2, fontName="Arial-Bold",
                     textColor=colors.HexColor("#16213e")),
    "h3":      style("h3",      "Heading3", fontSize=9.5, leading=12, spaceBefore=5,
                     spaceAfter=2, fontName="Arial-BoldItalic",
                     textColor=colors.HexColor("#0f3460")),
    "body":    style("body",    "Normal",  fontSize=8.5, leading=12, spaceAfter=3,
                     fontName="Arial", alignment=TA_JUSTIFY),
    "bullet":  style("bullet",  "Normal",  fontSize=8.5, leading=11.5, spaceAfter=2,
                     fontName="Arial", leftIndent=12, firstLineIndent=-8),
    "note":    style("note",    "Normal",  fontSize=8, leading=11, spaceAfter=3,
                     fontName="Arial-Italic",
                     textColor=colors.HexColor("#444444"), leftIndent=8,
                     rightIndent=8),
    "code":    style("code",    "Code",    fontSize=7.5, leading=10, spaceAfter=4,
                     fontName="Courier", leftIndent=10, rightIndent=10,
                     backColor=colors.HexColor("#f4f4f4")),
    "tfoot":   style("tfoot",   "Normal",  fontSize=7, leading=9, spaceAfter=2,
                     fontName="Arial-Italic",
                     textColor=colors.HexColor("#555555")),
}

TABLE_HEADER = TableStyle([
    ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#1a1a2e")),
    ("TEXTCOLOR",   (0, 0), (-1, 0),  colors.white),
    ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
    ("FONTSIZE",    (0, 0), (-1, -1), 8),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
     [colors.white, colors.HexColor("#f0f0f8")]),
    ("GRID",        (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
    ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
    ("TOPPADDING",  (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("ALIGN",       (0, 0), (-1, -1), "LEFT"),
])

# ── Inline markdown → reportlab XML ──────────────────────────────────────────

def inline(text: str) -> str:
    """Convert inline markdown to reportlab paragraph XML."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Bold-italic before bold/italic
    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", text)
    text = re.sub(r"\*\*(.+?)\*\*",     r"<b>\1</b>",        text)
    text = re.sub(r"\*(.+?)\*",         r"<i>\1</i>",        text)
    text = re.sub(r"`(.+?)`",           r"<font name='Courier' size='8'>\1</font>", text)
    # Footnote superscripts: ¹ ² ³ etc  →  <super>
    text = re.sub(r"([¹²³⁴⁵⁶⁷⁸⁹])", r"<super>\1</super>", text)
    return text

# ── Parser ────────────────────────────────────────────────────────────────────

def parse_md(md_text: str):
    """Yield reportlab flowables from markdown text."""
    lines = md_text.splitlines()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        # ── Code block ──────────────────────────────────────────────────────
        if line.startswith("```"):
            i += 1
            code_lines = []
            while i < n and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_text = "\n".join(code_lines)
            yield Preformatted(code_text, S["code"])
            yield Spacer(1, 4)
            continue

        # ── Heading 1 (# ) ──────────────────────────────────────────────────
        if line.startswith("# ") and not line.startswith("## "):
            yield Paragraph(inline(line[2:].strip()), S["title"])
            yield Spacer(1, 2)
            i += 1
            continue

        # ── Heading 2 (## ) ─────────────────────────────────────────────────
        if line.startswith("## "):
            text = line[3:].strip()
            # Strip leading number like "1. " or "2. "
            text = re.sub(r"^\d+\.\s+", "", text)
            yield HRFlowable(width="100%", thickness=0.5,
                             color=colors.HexColor("#1a1a2e"), spaceAfter=2)
            yield Paragraph(inline(text), S["h1"])
            i += 1
            continue

        # ── Heading 3 (### ) ────────────────────────────────────────────────
        if line.startswith("### "):
            text = line[4:].strip()
            text = re.sub(r"^\d+\.\d+\s+", "", text)
            yield Paragraph(inline(text), S["h2"])
            i += 1
            continue

        # ── HR ──────────────────────────────────────────────────────────────
        if line.strip() in ("---", "***", "___"):
            yield HRFlowable(width="100%", thickness=0.3,
                             color=colors.HexColor("#aaaaaa"), spaceAfter=4)
            i += 1
            continue

        # ── Table ────────────────────────────────────────────────────────────
        if line.startswith("|"):
            table_lines = []
            while i < n and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            # Filter out separator rows (|---|---|)
            rows = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.strip("|").split("|")]
                if all(re.match(r"^[-:]+$", c) for c in cells if c):
                    continue
                rows.append(cells)
            if rows:
                # Wrap cells as Paragraphs
                body_style = ParagraphStyle("tc", parent=S["body"],
                                            fontSize=8, leading=11, spaceAfter=0,
                                            fontName="Arial")
                hdr_style  = ParagraphStyle("th", parent=body_style,
                                            fontName="Arial-Bold",
                                            textColor=colors.white)
                tdata = []
                for ri, row in enumerate(rows):
                    st = hdr_style if ri == 0 else body_style
                    tdata.append([Paragraph(inline(c), st) for c in row])
                avail = W - 2 * MARGIN
                ncols = len(tdata[0])
                col_w = [avail / ncols] * ncols
                t = Table(tdata, colWidths=col_w, repeatRows=1)
                t.setStyle(TABLE_HEADER)
                yield KeepTogether([t, Spacer(1, 6)])
            continue

        # ── Footnote / note line (starts with ²/¹/³ or *Note:) ─────────────
        if re.match(r"^[¹²³⁴⁵⁶⁷⁸⁹]", line) or re.match(r"^\*Note:", line):
            yield Paragraph(inline(line.strip().lstrip("*").strip()), S["note"])
            i += 1
            continue

        # ── Bullet (**bold** prefix or - or * bullet) ───────────────────────
        m = re.match(r"^[-*]\s+(.*)", line)
        if m:
            content = m.group(1)
            # Check for numbered sub-list on next lines
            yield Paragraph("• " + inline(content), S["bullet"])
            i += 1
            continue

        # ── Numbered list ────────────────────────────────────────────────────
        m = re.match(r"^\d+\.\s+(.*)", line)
        if m:
            content = m.group(1)
            yield Paragraph("• " + inline(content), S["bullet"])
            i += 1
            continue

        # ── Bold metadata lines (** ... **) at top ───────────────────────────
        if line.startswith("**") and line.count("**") >= 2:
            clean = re.sub(r"\*\*", "", line).strip()
            if len(clean) < 120:
                yield Paragraph(inline(line.strip()), S["meta"])
                i += 1
                continue

        # ── Empty line ───────────────────────────────────────────────────────
        if not line.strip():
            yield Spacer(1, 4)
            i += 1
            continue

        # ── Default: body paragraph ──────────────────────────────────────────
        # Accumulate continuation lines
        para_lines = [line]
        i += 1
        while i < n and lines[i].strip() and not lines[i].startswith(("#", "|", "-", "*", "```", "---")):
            para_lines.append(lines[i])
            i += 1
        full = " ".join(para_lines)
        yield Paragraph(inline(full), S["body"])


# ── Main ─────────────────────────────────────────────────────────────────────

def build():
    here = Path(__file__).parent
    md_path  = here / "rapor.md"
    pdf_path = here / "rapor.pdf"

    md_text = md_path.read_text(encoding="utf-8")

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN,  bottomMargin=MARGIN,
        title="Meclis Hayaletleri — BIG DATA 401 Final Project",
        author="Çağatay, Zeynep, Bülent",
    )

    story = list(parse_md(md_text))
    doc.build(story)
    print(f"PDF oluşturuldu: {pdf_path}")

if __name__ == "__main__":
    build()
