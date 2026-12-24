"""Render the validated Markdown manuscript. Run after publication.py."""

import re
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor as color
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Table,
    TableStyle,
    PageBreak,
    Spacer,
    KeepTogether,
)
from pypdf import PdfReader

W, H = A4
navy = "#132646"
blue = "#204caa"
base = Path("/System/Library/Fonts/Supplemental")
for name, file in [
    ("Body", "Georgia"),
    ("Strong", "Georgia Bold"),
    ("Sans", "Arial"),
    ("Head", "Arial Bold"),
]:
    font = base / (file + ".ttf")
    if not font.exists():
        font = Path(
            "/usr/share/fonts/truetype/dejavu/DejaVu"
            + ("Serif" if name in ("Body", "Strong") else "Sans")
            + ("-Bold" if name in ("Strong", "Head") else "")
            + ".ttf"
        )
    pdfmetrics.registerFont(TTFont(name, str(font)))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Strong")


def style(name, size, line, face="Body", ink=navy, above=0, below=8):
    return ParagraphStyle(
        name,
        fontName=face,
        fontSize=size,
        leading=line,
        textColor=color(ink),
        spaceBefore=above,
        spaceAfter=below,
        allowOrphans=0,
        allowWidows=0,
    )


body = style("BodyText", 10.4, 15)
title = style("Title", 24, 29, "Head", navy, 5, 14)
heading = style("Section", 15, 19, "Head", blue, 8, 9)
small = style("Caption", 9.3, 13, "Body", navy, 6, 7)
ref = style("Reference", 9.2, 12.2, "Body", navy, 0, 6)


def inline(t):
    t = escape(t).replace("→", "→")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{m[2]}" color="{blue}">{m[1]}</a>',
        t,
    )


def stamp(c, doc):
    c.saveState()
    c.setFillColor(color(blue))
    c.setFont("Head", 9)
    c.drawString(48, H - 36, "PROTOSEEK   /   INFORMATION RETRIEVAL")
    c.setFillColor(color(navy))
    c.setFont("Sans", 9)
    c.drawRightString(W - 48, H - 36, "Network protocol standards")
    c.setStrokeColor(color("#bcc9dc"))
    c.line(48, H - 45, W - 48, H - 45)
    c.line(48, 43, W - 48, 43)
    c.setFont("Sans", 8.8)
    c.drawString(48, 28, "RFC retrieval study")
    c.drawRightString(W - 48, 28, str(doc.page))
    c.restoreState()


def draw_table(t):
    cells = [[c.strip() for c in line.strip("|").split("|")] for line in t.splitlines()]
    cells.pop(1)
    size = len(cells[0])
    widths = {
        6: [117, 60, 80, 83, 78, 81],
        3: [219, 140, 140],
        5: [128, 133, 88, 75, 75],
    }[size]
    for i, v in enumerate(cells[0]):
        cells[0][i] = v.replace(" / ", "\n")
    table = Table(cells, colWidths=widths, repeatRows=1, hAlign="CENTER")
    rules = [
        ("FONTNAME", (0, 0), (-1, -1), "Sans"),
        ("FONTNAME", (0, 0), (-1, 0), "Head"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.7 if size == 6 else 9),
        ("LEADING", (0, 0), (-1, -1), 10.5),
        ("BACKGROUND", (0, 0), (-1, 0), color(navy)),
        ("TEXTCOLOR", (0, 0), (-1, 0), color("#ffffff")),
        ("TEXTCOLOR", (0, 1), (-1, -1), color(navy)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [color("#eff4fb"), color("#ffffff")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2 if size == 5 else 1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, color("#bac7de")),
    ]
    if size in [3, 6]:
        for col in range(1, size):
            best = max(range(1, len(cells)), key=lambda i: float(cells[i][col]))
            rules.extend(
                [
                    ("FONTNAME", (col, best), (col, best), "Head"),
                    ("TEXTCOLOR", (col, best), (col, best), color(blue)),
                ]
            )
    table.setStyle(TableStyle(rules))
    return table


def build():
    text = Path("MANUSCRIPT.md").read_text()
    assert "{{" not in text
    dest = Path("output/pdf/ProtoSeek.pdf")
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=54,
        bottomMargin=50,
        title=text.splitlines()[0][2:],
        author="Anonymous",
    )
    story = []
    caption = None
    for block in text.strip().split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith(("## 2.", "## 3.", "## 4.", "**Table 2.", "## 5.")):
            story.append(PageBreak())
        if block.startswith("# "):
            story.append(Paragraph(inline(block[2:]), title))
        elif block.startswith("## "):
            story.append(Paragraph(inline(block[3:]), heading))
        elif block.startswith("**Table"):
            caption = Paragraph(inline(block), small)
        elif block.startswith("|"):
            story.append(KeepTogether([caption, draw_table(block), Spacer(1, 8)]))
        elif re.match(r"^\d+\. ", block):
            for line in block.splitlines():
                story.append(Paragraph(inline(line), ref))
        else:
            story.append(Paragraph(inline(block), body))
    doc.build(story, onFirstPage=stamp, onLaterPages=stamp)
    reader = PdfReader(dest)
    for i, page in enumerate(reader.pages):
        lines = page.extract_text().splitlines()
        print(i + 1, len(lines), lines[4][:64], lines[-1][:55])
    assert all(
        tag in " ".join(p.extract_text() for p in reader.pages)
        for tag in ["Table 1.", "Table 4.", "Conclusion", "References"]
    )


if __name__ == "__main__":
    build()
