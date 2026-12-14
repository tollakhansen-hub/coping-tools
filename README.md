# coping.tools

Practical coping tools for difficult moments.

## English and Spanish editions

English is the source edition. Ship the corresponding Spanish change in the same release whenever a public English page, guide, evidence note, feature, downloadable resource, or site behavior changes. Check the matching routes and outputs in both languages before publishing.

Keep English-facing copy in English. The English homepage offers a small «En español» link when Spanish is the browser’s first preferred language. Keep the compact ES · EN control on Spanish pages, with EN opening the corresponding English page. The optional footer language switch is enabled per browser with `/?language-switch=1` and disabled with `/?language-switch=0`.

Record language-only wording edits in the update history for the edition they affect. Record substantive changes that affect both editions in both update histories.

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
