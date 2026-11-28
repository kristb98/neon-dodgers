#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export AIAQ bylaws to UTF-8 HTML and DOCX for Google Docs import."""

import html as html_lib
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent

SOURCES = [
    {
        "src": ROOT / "fr" / "AIAQ_Reglement_administratif_No1.md",
        "html": ROOT / "fr" / "AIAQ_Reglement_administratif_No1.html",
        "docx": ROOT / "fr" / "AIAQ_Reglement_administratif_No1.docx",
        "lang": "fr",
        "title": "AIAQ — Règlement administratif n° 1",
    },
    {
        "src": ROOT / "en" / "AIAQ_Bylaws_No1.md",
        "html": ROOT / "en" / "AIAQ_Bylaws_No1.html",
        "docx": ROOT / "en" / "AIAQ_Bylaws_No1.docx",
        "lang": "en",
        "title": "AIAQ — By-law No. 1",
    },
]


def normalize(text: str) -> str:
    # Modifier letter small o used in Nᵒ → degree sign used in n°
    text = text.replace("\u1d52", "\u00b0")
    text = text.replace("N\u1d52", "N\u00b0")
    text = text.replace("n\u1d52", "n\u00b0")
    # Normalize escaped underscores used as blanks
    text = text.replace("\\_", "_")
    return text


INLINE_RE = re.compile(
    r"(\*\*[^*]+\*\*|\*[^*]+\*|_[^_]+_)"
)


def apply_inline_html(text: str) -> str:
    parts = []
    last = 0
    for m in INLINE_RE.finditer(text):
        parts.append(html_lib.escape(text[last:m.start()]))
        token = m.group(0)
        if token.startswith("**"):
            inner = html_lib.escape(token[2:-2])
            parts.append(f"<strong>{inner}</strong>")
        else:
            inner = html_lib.escape(token[1:-1])
            parts.append(f"<em>{inner}</em>")
        last = m.end()
    parts.append(html_lib.escape(text[last:]))
    return "".join(parts)


def parse_blocks(md: str):
    lines = md.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or line.strip() == "---":
            i += 1
            continue
        if line.startswith("# "):
            blocks.append(("h1", line[2:].strip()))
            i += 1
            continue
        if line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
            i += 1
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:].strip())
                i += 1
            blocks.append(("ul", items))
            continue
        para = [line]
        i += 1
        while i < len(lines):
            nxt = lines[i].rstrip()
            if (
                not nxt.strip()
                or nxt.strip() == "---"
                or nxt.startswith("#")
                or nxt.startswith("- ")
            ):
                break
            para.append(nxt)
            i += 1
        blocks.append(("p", " ".join(para)))
    return blocks


def to_html(blocks, title: str, lang: str) -> str:
    body = []
    for kind, data in blocks:
        if kind == "h1":
            body.append(f"<h1>{apply_inline_html(data)}</h1>")
        elif kind == "h2":
            body.append(f"<h2>{apply_inline_html(data)}</h2>")
        elif kind == "p":
            body.append(f"<p>{apply_inline_html(data)}</p>")
        elif kind == "ul":
            body.append("<ul>")
            for item in data:
                body.append(f"<li>{apply_inline_html(item)}</li>")
            body.append("</ul>")
    inner = "\n".join(body)
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{lang}">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">\n'
        f"  <title>{html_lib.escape(title)}</title>\n"
        "  <style>\n"
        "    body { font-family: 'Times New Roman', Times, serif; font-size: 12pt; line-height: 1.4; max-width: 800px; margin: 2em auto; color: #111; }\n"
        "    h1 { font-size: 16pt; text-align: center; margin: 0.4em 0; }\n"
        "    h2 { font-size: 13pt; margin-top: 1.4em; }\n"
        "    p { text-align: justify; margin: 0.6em 0; }\n"
        "    ul { margin: 0.4em 0 0.8em 1.4em; }\n"
        "    li { margin: 0.25em 0; }\n"
        "  </style>\n"
        "</head>\n"
        f'<body>\n{inner}\n</body>\n</html>\n'
    )


def add_runs(paragraph, text: str, italic_default: bool = False):
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            run = paragraph.add_run(text[pos:m.start()])
            run.italic = italic_default
        token = m.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
            run.italic = italic_default
        else:
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        pos = m.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        run.italic = italic_default


def to_docx(blocks, title: str, path: Path):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.font.color.rgb = RGBColor(0x11, 0x11, 0x11)

    core = doc.core_properties
    core.title = title
    core.language = "fr-CA" if "fr" in str(path) else "en-CA"

    for kind, data in blocks:
        if kind == "h1":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, data)
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(16)
        elif kind == "h2":
            p = doc.add_paragraph()
            add_runs(p, data)
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(13)
        elif kind == "p":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_runs(p, data, italic_default=data.startswith("*") and data.endswith("*") and data.count("*") == 2)
            # drafting notes paragraph already handled via inline italics
        elif kind == "ul":
            for item in data:
                p = doc.add_paragraph(style="List Bullet")
                add_runs(p, item)

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))


def main():
    for spec in SOURCES:
        raw = spec["src"].read_text(encoding="utf-8")
        md = normalize(raw)
        if md != raw:
            spec["src"].write_text(md, encoding="utf-8")
        blocks = parse_blocks(md)
        html_out = to_html(blocks, spec["title"], spec["lang"])
        spec["html"].write_text(html_out, encoding="utf-8")
        to_docx(blocks, spec["title"], spec["docx"])
        print(f"wrote {spec['html']}")
        print(f"wrote {spec['docx']}")
        print(f"blocks={len(blocks)} articles={[b[1] for b in blocks if b[0]=='h2']}")


if __name__ == "__main__":
    main()
