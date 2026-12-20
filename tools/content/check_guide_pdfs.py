#!/usr/bin/env python3
"""Click the real Save PDF buttons against local HTML, with network requests intercepted."""

import re
import shutil
import tempfile
from itertools import zip_longest
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from check_content import ROOT, parse, path_for, words
from content_rules import ORIGIN, PREFIX, SITUATIONS


def pdf_words(filename, lang, route, title):
    reader = PdfReader(filename)
    if reader.metadata.title != title or reader.root_object.get("/Lang") != lang:
        raise ValueError("Download title or language differs from the guide")
    body = []
    for page in reader.pages:
        text = page.extract_text().strip()
        # Remove the repeated site credit only after checking the route on each page.
        footer = r"\s*© 2026 Tollakur Hansen\s*\|\s*coping\.tools" + re.escape(route) + "$"
        text, count = re.subn(footer, "", text)
        if not count:
            raise ValueError("Missing or incorrect PDF footer")
        body.append(text)
    return " ".join(body).replace("•", " ").split()


def check_download(browser, folder, lang, slug):
    route = PREFIX[lang] + slug + "/"
    path = ROOT / path_for(lang, slug)
    main = parse(path.read_text(encoding="utf-8")).main
    title = words(main.h1)
    source = "Más información sobre esta guía" if lang == "es" else "More about this guide"
    expected = ["coping.tools", title]
    for element in main.select(".route-intro, .tool-section, .guide-support, .route-intro + .guide-caution"):
        # Include all visible text in each block, even if the generator skipped a new element.
        for br in element.select("br"):
            br.replace_with(" ")
        for heading in element.select(".stage-heading h2"):
            heading.string = words(heading).upper()
        for block in element.select("h2, h3, p, li, div, ul, ol, aside"):
            block.insert_after(" ")
        expected.append(words(element))
    expected.append(f"{source}: coping.tools{route}")
    expected = " ".join(expected).split()

    def local(request):
        url = urlsplit(request.request.url)
        if url.path == route:
            request.fulfill(path=path, content_type="text/html; charset=utf-8")
        elif url.path in ("/assets/guide-actions.js", "/es/assets/guide-actions.js"):
            request.fulfill(path=ROOT / url.path.lstrip("/"), content_type="application/javascript")
        else:
            request.abort()

    page = browser.new_page(service_workers="block")
    try:
        page.set_default_timeout(6000)
        page.route("**/*", local)
        page.goto(ORIGIN + route)
        with page.expect_download() as download:
            page.locator("[data-guide-save]").click()
        output = folder / f"{lang}-{slug}.pdf"
        download.value.save_as(output)
        actual = pdf_words(output, lang, route, title)
        for i, (a, b) in enumerate(zip_longest(expected, actual)):
            if a != b:
                raise ValueError(f"word {i+1} differs — HTML {expected[i:i+6]}, PDF {actual[i:i+6]}")
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        chrome = shutil.which("google-chrome")
        browser = pw.chromium.launch(executable_path=chrome)
        for lang in PREFIX:
            for slug in SITUATIONS:
                print(f"Checking {path_for(lang, slug)}")
                check_download(browser, Path(tmp), lang, slug)
        browser.close()
    print("Verified the text of all 10 generated guide PDFs, including cautions and urgent help.")
