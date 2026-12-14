#!/usr/bin/env python3
"""Compare the English and Spanish Practical Support PDFs with their HTML source."""

import argparse
import re
import unicodedata
from itertools import zip_longest
from pathlib import Path

from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PdfReadError

ROOT = Path(__file__).resolve().parents[2]


def text_words(text):
    return unicodedata.normalize("NFKC", text).replace("\u00ad", "").split()


def pdf_text(reader):
    pages = []
    for number, page in enumerate(reader.pages, 1):
        body = page.extract_text().rstrip()
        # Verify both running footers before comparing just the handout text.
        footer = rf"\s*© 2026 Tollakur Hansen · coping\.tools\s*{number}$"
        body, found = re.subn(footer, "", body)
        if not found:
            raise PdfReadError(f"Missing copyright or page number on page {number}")
        pages.append(body)
    # A hyphen already in the source can fall at a PDF line or page break.
    return re.sub(r"(?<=\w)-[^\S\n]*\n\s*(?=\w)", "-", "\n".join(pages))


def check_edition(root, language):
    site = root / "es" if language == "es" else root
    prefix = "es-" if language == "es" else ""
    source = site / "practical-support/index.html"
    page = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")
    main = page.select_one("main")
    sections = main.select("details.care-disclosure:not(.evidence)")
    if len(sections) != 5:
        raise ValueError(f"{source}: expected five situations, found {len(sections)}")

    heading = main.select_one("h1").get_text(strip=True)
    introduction = main.select("h1, .route-intro, .preview-care-scope, .intro-note h2, .intro-note p")
    safety = main.select_one(".org-section").select("h2, p")
    safety.append(main.select_one(".preview-byline"))
    version_label = "Actualizado" if language == "es" else "Updated"
    page_path = "es/practical-support/" if language == "es" else "practical-support/"
    version_pattern = rf"{version_label} \d{{4}}-\d{{2}}-\d{{2}}\s*\|\s*coping\.tools/{page_path}"

    files = [(f"section-{number}", [section]) for number, section in enumerate(sections, 1)]
    files.append(("all-five", sections))
    errors = []
    for suffix, included in files:
        path = site / "pdf" / f"{prefix}practical-support-{suffix}.pdf"
        blocks = introduction.copy()
        for section in included:
            blocks.extend(section.select("summary, .care-part h3, .care-part p, .care-part li"))
        blocks.extend(safety)
        expected = text_words("\n".join(block.get_text() for block in blocks))

        try:
            reader = PdfReader(path)
            body, _, version = pdf_text(reader).rpartition("\n")
        except (OSError, PdfReadError) as error:
            errors.append(f"{path.relative_to(root)}: {error}")
            continue

        name = path.relative_to(root)
        if reader.root_object.get("/Lang") != language or not reader.root_object.get("/StructTreeRoot"):
            errors.append(f"{name}: expected a tagged PDF with language {language}")
        if not reader.metadata or reader.metadata.title != heading:
            errors.append(f"{name}: PDF title differs from the page heading")
        if not re.fullmatch(version_pattern, version.strip()):
            errors.append(f"{name}: expected a version date and a link to the source page")
        actual = text_words(body)
        for index, (wanted, found) in enumerate(zip_longest(expected, actual)):
            if wanted != found:
                expected_excerpt = " ".join(expected[index : index + 8]) or "[end of text]"
                actual_excerpt = " ".join(actual[index : index + 8]) or "[end of text]"
                errors.append(f"{name}: text differs near '{expected_excerpt}' (PDF: '{actual_excerpt}')")
                break
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Site root or a local copy of the deployed files")
    args = parser.parse_args()

    errors = check_edition(args.root, "en") + check_edition(args.root, "es")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print("Verified all 12 Practical Support PDFs against the English and Spanish pages.")


if __name__ == "__main__":
    main()
