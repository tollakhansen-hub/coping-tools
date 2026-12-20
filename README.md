# coping.tools

Practical coping tools for difficult moments.

## English and Spanish editions

English is the source edition. Ship the corresponding Spanish change in the same release whenever a public English page, guide, evidence note, feature, downloadable resource, or site behavior changes. Check the matching routes and outputs in both languages before publishing.

Keep English-facing copy in English. The English homepage offers a small «En español» link when Spanish is the browser’s first preferred language. Keep the compact ES · EN control on Spanish pages, with EN opening the corresponding English page. The optional footer language switch is enabled per browser with `/?language-switch=1` and disabled with `/?language-switch=0`.

Record language-only wording edits in the update history for the edition they affect. Record substantive changes that affect both editions in both update histories.

## Content checks before publication

Open **Actions → Deploy coping.tools → Check bilingual content and PDFs** for a pull request or a push to main. The run summary shows first-step word counts. Annotations identify the page and the reason for each finding. The check uses local files, without a paid service or AI API.

- **Errors stop deployment.** Check missing translations, canonical or language links, guide titles, missing steps, emergency text, mismatched guide and supporter links, missing evidence, and PDF differences. The check covers sitemap pages, both offline and 404 pairs, ten browser-generated guide PDFs and twelve Practical Support handouts.
- **Warnings prompt review.** Vale flags wording that may promise results, put pressure on someone or misdescribe the guides. Other checks compare references and dates, look for repeated passages and flag changes to evidence limitations, safety and choice. A warning about an edit to just one language may be intentional. Significant first-step growth means at least 15 extra words and 20% growth against the previous revision. This is an editorial prompt, not a clinical threshold.
- **Review meaning manually.** Compare a changed exercise with its evidence note and the matching situation in Practical Support. Check whether the Spanish text preserves choice, cautions and uncertainty. Matching headings, source URLs or word counts cannot establish equivalence. No text is rewritten automatically.

For a local run use Python 3.12, Vale 3.32.0 on PATH and Chrome or Playwright Chromium. Run from the repository root.

```sh
python3 -m pip install -r tools/content/requirements.txt playwright==1.62.0
# If google-chrome is unavailable:
python3 -m playwright install --only-shell chromium
python3 -m unittest discover -s tools/content -p 'test_*.py'
python3 tools/content/check_content.py
python3 tools/content/check_guide_pdfs.py
python3 tools/content/check-companion-pdfs.py
```

To compare with a previous revision, add `--base "$(git rev-parse HEAD^)"` to the content check. Without a base, change-only warnings are skipped. The browser test runs the local Save PDF script and compares the downloaded words with the guide. Page breaks and layout still need visual checks.

Maintain reviewed phrases, safety text and equivalent translated source URLs in [content_rules.py](tools/content/content_rules.py). Vale rules live in [styles/Coping](tools/content/styles/Coping). Review both editions before changing these expectations. Archived history entries are excluded from current wording checks and separate embed previews can repeat safety text.

## Practical Support downloads

When text included in the Practical Support handouts changes, rebuild the English and Spanish PDFs. Use the page update date for each language.

```sh
python3 -m pip install -r tools/content/requirements.txt
python3 tools/content/build-companion-pdfs.py --language en --date YYYY-MM-DD
python3 tools/content/build-companion-pdfs.py --language es --date YYYY-MM-DD
python3 tools/content/check-companion-pdfs.py
```

The check compares the handout text with the corresponding page and checks that each PDF has a version line. It runs on pull requests and before deployment.

## Sitemap modification dates

Keep all canonical English and Spanish public pages in `sitemap.xml`. Set `lastmod` only to the date of a verified significant change to that individual page (main content, meaningful links or structured data). Do not reset all dates on deployment or for formatting-only changes. Omit `lastmod` where the date is not known; add it when the page has a documented significant change. Check both editions when updating the sitemap.

<!-- deployment-trigger: 2026-09-29T22:57+01:00 -->
