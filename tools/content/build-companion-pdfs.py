#!/usr/bin/env python3
"""Build tagged Practical Support PDF downloads from the two published pages."""

import argparse
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urljoin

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
    @page {
        size: A4;
        margin: 36pt 42pt;
        @bottom-left {
            content: "© 2026 Tollakur Hansen · coping.tools";
            font: 9pt Care Sans, sans-serif;
            color: #4f554f;
        }
        @bottom-right {
            content: counter(page);
            font: 9pt Care Sans, sans-serif;
            color: #4f554f;
        }
    }
    body { margin: 0; font: 11.5pt/15pt Care Sans, sans-serif; }
    h1 { margin: 0 0 9pt; font-size: 18pt; line-height: 22pt; color: #245d59; }
    h2 { margin: 0 0 10pt; font-size: 16pt; line-height: 20pt; }
    h3 { margin: 8pt 0 4pt; font-size: 11.5pt; line-height: 14pt; }
    h1, h2, h3 { break-after: avoid; }
    p { margin: 0 0 7pt; orphans: 2; widows: 2; }
    a { color: #245d59; }
    .break-before { break-before: page; }
    .intro h2 { font-size: 13pt; line-height: 16pt; }
    .situation { margin-top: 12pt; }
    .single-situation .situation h3 { margin: 5pt 0 3pt; }
    .single-situation .intro p,
    .single-situation .situation p { margin-bottom: 4pt; }
    .single-situation .situation p { break-inside: avoid; }
    .safety { margin-top: 16pt; }
    .version { margin-top: 15pt; font-size: 9.5pt; color: #4f554f; }
"""


def markup(block):
    return f"<{block.name}>{block.decode_contents()}</{block.name}>"


def render_section(section, start_new_page):
    title = escape(section.summary.get_text(" ", strip=True))
    blocks = (
        block for part in section.select(".care-part")
        for block in part.find_all(["h3", "p"], recursive=False)
    )
    content = "\n".join(map(markup, blocks))
    classes = "situation break-before" if start_new_page else "situation"
    return f'<section class="{classes}"><h2>{title}</h2>{content}</section>'


def build_pdf(path, page, sections, language, date_text, url):
    title = escape(page.h1.get_text(" ", strip=True))
    intro = "\n".join(map(markup, page.select(".route-intro, .preview-care-scope, .intro-note")))
    safety = page.select_one("main .org-section")
    byline = page.select_one(".preview-byline")
    combined = len(sections) > 1
    situations = "\n".join(
        render_section(section, start_new_page=index > 0)
        for index, section in enumerate(sections)
    )
    body_class = "" if combined else ' class="single-situation"'
    document = f"""<!doctype html>
        <html lang="{language}">
        <head>
            <meta charset="utf-8">
            <title>{title}</title>
            <meta name="author" content="Tollakur Hansen">
            <style>{PRINT_STYLES}</style>
        </head>
        <body{body_class}>
            <header class="intro"><h1>{title}</h1>{intro}</header>
            {situations}
            <section class="safety break-before">
                {safety.decode_contents()}
                {markup(byline)}
                <p class="version">{escape(date_text)} |
                    <a href="{escape(url)}">{escape(url.removeprefix("https://"))}</a></p>
            </section>
        </body>
        </html>
    """
    base_url = FONT_DIR.as_uri() + "/"
    if not combined and len(HTML(string=document, base_url=base_url).render().pages) > 2:
        # Avoid a nearly empty middle page when a situation runs just past page one.
        document = document.replace('class="safety break-before"', 'class="safety"')
    HTML(string=document, base_url=base_url).write_pdf(path, pdf_tags=True)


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
    for link in page.select("main a[href]"):
        link["href"] = urljoin(url, link["href"])
    sections = page.select("details.care-disclosure:not(.evidence)")
    if len(sections) != 5:
        raise ValueError(f"Expected five {args.language} Practical Support sections, got {len(sections)}")

    for number, section in enumerate(sections, 1):
        path = site_root / "pdf" / f"{prefix}practical-support-section-{number}.pdf"
        build_pdf(path, page, [section], args.language, date_text, url)
    combined = site_root / "pdf" / f"{prefix}practical-support-all-five.pdf"
    build_pdf(combined, page, sections, args.language, date_text, url)


if __name__ == "__main__":
    main()
