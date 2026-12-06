#!/usr/bin/env python3
"""Build six tagged Practical Support downloads with WeasyPrint and Pango."""

import argparse
from datetime import date
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup
from weasyprint import HTML

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "tools/content/fonts"

PRINT_STYLES = """
    @font-face {
        font-family: Care Sans;
        src: url("LiberationSans-Regular.ttf");
    }
    @font-face {
        font-family: Care Sans;
        src: url("LiberationSans-Bold.ttf");
        font-weight: 700;
    }
    @page { size: A4; margin: 35pt 42pt 23pt; }
    body { margin: 0; font: 11.5pt/15pt Care Sans, sans-serif; }
    .sheet {
        position: relative;
        box-sizing: border-box;
        height: 778pt;
        padding-bottom: 20pt;
        break-after: page;
    }
    .sheet:last-child { break-after: auto; }
    .kicker {
        margin: 0 0 6pt;
        color: #245d59;
        font: 400 10pt/13pt Care Sans, sans-serif;
    }
    h2 { margin: 0 0 12pt; font-size: 17pt; line-height: 21pt; }
    h3 { margin: 8pt 0 4pt; font-size: 11.5pt; line-height: 14pt; }
    h2, h3 { break-after: avoid; }
    p { margin: 0 0 7pt; orphans: 2; widows: 2; }
    footer {
        position: absolute;
        right: 0;
        bottom: 0;
        left: 0;
        display: flex;
        justify-content: space-between;
        border-top: 1px solid #cdc9bf;
        padding-top: 3pt;
        font-size: 8pt;
        line-height: 12pt;
        color: #4f554f;
    }
    footer a { color: inherit; }
"""


def render_section(section, title, date_text, url, page_number):
    title_tag = "h1" if page_number == 1 else "p"
    section_title = escape(section.summary.get_text(" ", strip=True))
    blocks = (
        block for part in section.select(".care-part")
        for block in part.find_all(["h3", "p"], recursive=False)
    )
    content = "\n".join(f"<{block.name}>{block.decode_contents()}</{block.name}>" for block in blocks)
    return f"""
        <section class="sheet">
            <div>
                <{title_tag} class="kicker">{escape(title)}</{title_tag}>
                <h2>{section_title}</h2>
                {content}
            </div>
            <footer>
                <span>{escape(date_text)} | <a href="{escape(url)}">{escape(url.removeprefix("https://"))}</a></span>
                <span>{page_number}</span>
            </footer>
        </section>
    """


def build_pdf(path, sections, title, language, date_text, url):
    content = "\n".join(
        render_section(section, title, date_text, url, number)
        for number, section in enumerate(sections, 1)
    )
    document = f"""<!doctype html>
        <html lang="{language}">
        <head>
            <meta charset="utf-8">
            <title>{escape(title)}</title>
            <meta name="author" content="coping.tools">
            <style>{PRINT_STYLES}</style>
        </head>
        <body>{content}</body>
        </html>
    """
    pdf = HTML(string=document, base_url=FONT_DIR.as_uri() + "/").render()
    if len(pdf.pages) != len(sections):
        raise ValueError(f"{path.name} must have one page per section, got {len(pdf.pages)} pages")
    pdf.write_pdf(path, pdf_tags=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, type=date.fromisoformat, help="Output version date, YYYY-MM-DD")
    parser.add_argument("--language", choices=["en", "es"], default="en")
    args = parser.parse_args()

    spanish = args.language == "es"
    site_root = ROOT / "es" if spanish else ROOT
    url = "https://coping.tools/" + ("es/" if spanish else "") + "practical-support/"
    date_text = f"{'Actualizado' if spanish else 'Updated'} {args.date.isoformat()}"
    prefix = "es-" if spanish else ""

    source = (site_root / "practical-support/index.html").read_text(encoding="utf-8")
    page = BeautifulSoup(source, "html.parser")
    title = page.h1.get_text(" ", strip=True)
    sections = page.select("details.care-disclosure:not(.evidence)")
    if len(sections) != 5:
        raise ValueError(f"Expected five {args.language} Practical Support sections, got {len(sections)}")

    for number, section in enumerate(sections, 1):
        path = site_root / "pdf" / f"{prefix}practical-support-section-{number}.pdf"
        build_pdf(path, [section], title, args.language, date_text, url)
    combined = site_root / "pdf" / f"{prefix}practical-support-all-five.pdf"
    build_pdf(combined, sections, title, args.language, date_text, url)


if __name__ == "__main__":
    main()
