#!/usr/bin/env python3
"""Check the public site without sending its contents to any service."""

import argparse
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from content_rules import (
    ANCHORS, CAUTIONS, EMERGENCY, HOME_EMERGENCY, ORIGIN, PREFIX, SITUATIONS, SOURCE_ALIASES, SUPPORT,
    SUPPORT_EMERGENCIES,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGES = ["next-minute", "few-minutes", "later-today"]
AUXILIARY = {"404.html", "offline.html"}
EVIDENCE = set(SITUATIONS) | {SUPPORT, "not-sure"}


def words(node):
    return " ".join(node.get_text().split()) if node else ""


def blocks(node, selector):
    return [words(t) for t in node.select(selector) if words(t)]


def path_for(lang, key):
    suffix = key if key in AUXILIARY else (key + "/" if key else "") + "index.html"
    return PREFIX[lang].lstrip("/") + suffix


def parse(html):
    return BeautifulSoup(html, "html.parser")


def first_count(soup):
    return sum(len(line.split()) for line in blocks(soup, ".practical-first-step p, .practical-first-step li"))


def sources(page, key):
    selector = {SUPPORT: ".evidence", "not-sure": ".tool-section"}.get(key, ".sources")
    return {a["href"] for a in page.select(f'main {selector} a[href^="http"]')}


def prose(page):
    # Give Vale clean paragraphs, including metadata, with original HTML line numbers.
    for node in page.select('title, meta[name="description"], meta[property="og:description"], '
                            'main h1, main h2, main h3, main h4, main p, main li, main summary, main small'):
        if node.find_parent(["p", "li", "summary", "code", "pre", "template"]) or node.find_parent(class_="history-month"):
            continue
        text = node.get("content") if node.name == "meta" else " ".join(node.stripped_strings)
        if text:
            yield node.sourceline, " ".join(text.split())


def run_vale(pages):
    with tempfile.TemporaryDirectory() as tmp:
        files = {}
        for i, (path, soup) in enumerate(pages.items()):
            lines = list(prose(soup))
            file = Path(tmp) / f"page-{i}.txt"
            file.write_text("\n".join(t for _, t in lines) + "\n", encoding="utf-8")
            files[file.name] = (path, lines)
        result = subprocess.run(
            ["vale", "--no-global", f"--config={HERE / '.vale.ini'}", "--output=JSON", "--no-exit", tmp],
            check=True, stdout=subprocess.PIPE, encoding="utf-8",
        )
        for name, alerts in json.loads(result.stdout).items():
            path, lines = files[Path(name).name]
            for alert in alerts:
                location, _ = lines[alert["Line"] - 1]
                yield path, alert["Check"], alert["Message"], location


class Audit:
    def __init__(self, root):
        self.root = root
        self.pages = {}
        self.findings = []
        self.counts = {}

    def report(self, path, rule, message, line=None, *, error=False):
        self.findings.append(("error" if error else "warning", path, rule, message, line))

    def load(self):
        listed = [t.text for t in ET.parse(self.root / "sitemap.xml").findall(".//{*}loc")]
        keys = {"", "not-sure", SUPPORT, "for-organisations", "share", *SITUATIONS}
        for url in listed:
            if not re.fullmatch(r"https://coping\.tools/(?:[a-z0-9-]+/)*", url or ""):
                self.report("sitemap.xml", "Route", f"Invalid public URL {url}", error=True)
                continue
            keys.add(url[len(ORIGIN) + 1:].removeprefix("es/").rstrip("/"))
        # Catch a new page left out of both the sitemap and the other edition.
        for f in self.root.rglob("index.html"):
            rel = f.relative_to(self.root)
            if rel.parts[0] not in {"tools", "private-stats", "node_modules"} and not any(
                    p.startswith(".") for p in rel.parts):
                keys.add(rel.as_posix().removeprefix("es/").removesuffix("index.html").rstrip("/"))
        for key in sorted(keys | AUXILIARY):
            routes = {lang: ORIGIN + prefix + (key + "/" if key else "") for lang, prefix in PREFIX.items()}
            for lang in PREFIX:
                path = path_for(lang, key)
                if not (self.root / path).is_file():
                    self.report(path, "Pair", "Missing public page or translation", error=True)
                    continue
                page = parse((self.root / path).read_text(encoding="utf-8"))
                if not page.html or page.html.get("lang") != lang or not page.main or not words(page.main.h1):
                    self.report(path, "Page", f"Expected lang={lang}, main and a nonempty heading", error=True)
                    continue
                self.pages[path] = page
                if key not in AUXILIARY:
                    if listed.count(routes[lang]) != 1:
                        self.report("sitemap.xml", "Pair", f"Expected one entry for {routes[lang]}", error=True)
                    expected = {"en": routes["en"], "es": routes["es"], "x-default": routes["en"]}
                    for locale, url in expected.items():
                        links = page.select(f'link[rel~="alternate"][hreflang="{locale}"]')
                        if [t.get("href") for t in links] != [url]:
                            self.report(path, "Alternate", f"Expected {locale} link to {url}", error=True)
                    if [a.get("href") for a in page.select('link[rel~="canonical"]')] != [routes[lang]]:
                        self.report(path, "Canonical", f"Expected {routes[lang]}", error=True)
                self.check_page(page, path, lang, key)
            self.compare(key)

    def check_page(self, page, path, lang, key):
        main = page.main
        prefix = PREFIX[lang]
        titles = {prefix + slug + "/": row[0] for slug, row in ANCHORS[lang].items()}
        linked = []
        for a in main.select("a[href]"):
            target = urlsplit(a["href"].removeprefix(ORIGIN)).path
            if target in titles and key != "update-history":
                linked.append(target)
                label = words(a.select_one("strong") or a)
                if label != titles[target]:
                    self.report(path, "GuideName", f"Check link label against ‘{titles[target]}’", a.sourceline)
        if key in {"", "not-sure", SUPPORT, "share", "for-organisations"} and set(linked) != set(titles):
            self.report(path, "GuideLinks", "Expected links to all five guides in this language", error=True)
        if key in {"", "offline.html"}:
            expected = HOME_EMERGENCY[lang] if key == "" else EMERGENCY[lang]
            if not any(line.endswith(expected) for line in blocks(main, ".urgent")):
                self.report(path, "Emergency", "Check the local emergency message against content_rules.py", error=True)
        if key in SITUATIONS:
            self.guide(page, path, lang, key)
        if key == SUPPORT:
            self.support(main, path, lang)
        if key in EVIDENCE:
            self.evidence(page, path, key)
        if key != "update-history":
            lines = [words(t) for t in main.select("p, li") if not t.find_parent(class_="embed-widget-preview")]
            for line, count in Counter(lines).items():
                if count > 1 and len(line.split()) >= 12:
                    self.report(path, "Repetition", f"Repeated {count} times — {line[:85]}")

    def guide(self, page, path, lang, key):
        main = page.main
        title, safety, limit, _ = ANCHORS[lang][key]
        if words(main.h1) != title:
            self.report(path, "GuideName", f"Expected ‘{title}’", error=True)
        sections = main.select(".tool-section")
        if ([t.get("id") for t in main.select(".tool-section .stage-heading h2")] != STAGES
                or len(sections) != 3 or not main.select_one(".practical-first-step #next-minute")
                or any(not words(t.select_one(".tool-title")) or not blocks(t, "p, li") for t in sections)):
            self.report(path, "Stages", "Expected three populated steps, starting with the next minute", error=True)
        if (blocks(main, ".guide-support .guide-emergency") != [EMERGENCY[lang]]
                or main.select_one(".guide-support[hidden], .guide-emergency[hidden], [hidden] .guide-emergency")
                or not blocks(main, ".guide-support .urgent-note:not(.guide-emergency)")):
            self.report(path, "Emergency", "Missing support or changed emergency wording. Check content_rules.py", error=True)
        if key in CAUTIONS:
            index, caution = CAUTIONS[key]
            note = sections[index].select_one("p, li") if len(sections) > index else None
            if words(note) != caution[lang] or note.has_attr("hidden"):
                self.report(path, "Caution", "Check the reviewed caution before the activity in content_rules.py", error=True)
        if safety not in " ".join(blocks(main, ".tool-section p, .tool-section li")):
            self.report(path, "Safety", f"Review changed guidance and its supporter version — {safety}")
        if limit not in words(main.select_one(".evidence-lead")):
            self.report(path, "EvidenceLimit", f"Check the public claims against the evidence — {limit}")
        target = PREFIX[lang] + SUPPORT + "/#" + SITUATIONS[key]
        if not main.find("a", href=target):
            self.report(path, "Situation", f"Expected the matching supporter link {target}", error=True)
        self.counts[path] = first_count(page)

    def support(self, main, path, lang):
        sections = main.select("details.care-disclosure:not(.evidence)")
        if [s.get("id") for s in sections] != list(SITUATIONS.values()):
            self.report(path, "Situation", "Expected five supporter situations in handout order", error=True)
        prefix = PREFIX[lang]
        pdf = prefix + "pdf/" + ("es-" if lang == "es" else "") + "practical-support-"
        if not main.find("a", href=pdf + "all-five.pdf"):
            self.report(path, "Handout", "Missing combined PDF link", error=True)
        for number, (key, anchor) in enumerate(SITUATIONS.items(), 1):
            section = main.find("details", id=anchor)
            if not section:
                continue
            if not section.find("a", href=prefix + key + "/") or not section.find("a", href=f"{pdf}section-{number}.pdf"):
                self.report(path, "Situation", f"Check guide and PDF links for #{anchor}", error=True)
            parts = section.select(".care-part")
            # One invitation followed by five sections, ending with choice and safety.
            if len(parts) != 6 or any(not blocks(t, "p, li") for t in parts):
                self.report(path, "Situation", f"Missing content in #{anchor}", error=True)
            if anchor in SUPPORT_EMERGENCIES:
                required = SUPPORT_EMERGENCIES[anchor][lang]
                if not any(required in words(p) and not p.has_attr("hidden") and not p.find_parent(hidden=True)
                           for p in section.select(".care-part > p")):
                    self.report(path, "Emergency", f"Review emergency wording in #{anchor} and its handout", error=True)
            cue = ANCHORS[lang][key][3]
            if not parts or cue not in words(parts[-1]) or len(parts[-1].select("p")) < 2:
                self.report(path, "Choice", f"Review choice, safety and evidence note for #{anchor} — {cue}")

    def evidence(self, page, path, key):
        refs = sources(page, key)
        if not refs or not page.select_one("main time[datetime]"):
            self.report(path, "Evidence", "Missing sources or review date", error=True)
        if key == "not-sure":
            return
        try:
            records = [json.loads(t.string or "") for t in page.select('script[type="application/ld+json"]')]
        except ValueError:
            self.report(path, "Evidence", "Invalid structured data", error=True)
            return
        if key in SITUATIONS:
            for d in records:
                if isinstance(d, dict) and d.get("@type") in ("WebPage", "Article"):
                    field = "name" if d["@type"] == "WebPage" else "headline"
                    if d.get(field) != words(page.main.h1):
                        self.report(path, "GuideName", f"Structured {field} differs from the guide heading")
        citations = {url for d in records if isinstance(d, dict) for url in d.get("citation", [])}
        for diff, problem in [(refs - citations, "absent from metadata"), (citations - refs, "absent from page")]:
            if diff:
                self.report(path, "Citations", f"Sources {problem} — " + ", ".join(sorted(diff)))
        dates = [t["datetime"] for t in page.select("main .evidence time[datetime]" if key == SUPPORT
                                                     else "main .trust time[datetime]")]
        reviewed = [d["lastReviewed"] for d in records if isinstance(d, dict) and "lastReviewed" in d]
        if not dates or reviewed != dates[:1]:
            self.report(path, "ReviewDate", "Evidence review date and lastReviewed should agree")

    def compare(self, key):
        en, es = [self.pages.get(path_for(lang, key)) for lang in PREFIX]
        if not en or not es or key not in EVIDENCE:
            return
        path = path_for("es", key)
        def shape(page):
            return [(t.get("id"), len(t.select("p, li"))) for t in page.select(
                "main .tool-section, main .care-part, main .evidence-extra, main .preview-chooser-step")]
        if shape(en) != shape(es):
            self.report(path, "Translation", "Check differences in steps, paragraph counts or evidence sections")
        if key in SITUATIONS:
            def anchors(page):
                return [n.get("id") for n in page.select(".tool-section [id]")]
            if anchors(en) != anchors(es):
                self.report(path, "Translation", "Exercise anchors differ between editions")
        def translated_refs(page):
            return {SOURCE_ALIASES.get(url, url) for url in sources(page, key)}
        diff = translated_refs(en) ^ translated_refs(es)
        if diff:
            self.report(path, "Sources", "Review language differences — " + ", ".join(sorted(diff)))
        def dates(page):
            return [t.get("datetime") for t in page.select("main time")]
        if dates(en) != dates(es):
            self.report(path, "Dates", "Review or update dates differ between editions")

    def changes(self, base):
        """Compare rendered content, ignoring reformatting and script version changes."""
        if not re.fullmatch(r"[0-9a-f]{40}", base):
            raise ValueError("Expected a full base commit SHA")
        if not base.strip("0"):
            return
        changed = set(subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", base, "--"], cwd=self.root, text=True,
        ).splitlines())
        edited = {}
        for path in sorted(changed & self.pages.keys()):
            old = subprocess.run(["git", "show", f"{base}:{path}"], cwd=self.root,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
            previous = parse(old.stdout)
            current = self.pages[path]
            if words(previous.main) == words(current.main):
                continue
            key = path.removeprefix("es/")
            if key.startswith("update-history/"):
                continue  # Language-only edits can have their own history.
            edited.setdefault(key, []).append(path)
            if path in self.counts:
                before, after = first_count(previous), self.counts[path]
                if before and after >= before + 15 and after >= before * 1.20:
                    self.report(path, "ReadingLoad", f"First step grew from {before} to {after} words. Review what can wait.")
                guide_blocks = ".tool-section, .guide-support, .trust .evidence-expand"
                if blocks(previous, guide_blocks) != blocks(current, guide_blocks):
                    anchor = SITUATIONS[key.split("/")[0]]
                    self.report(path, "Review", f"Compare advice, evidence and Practical Support #{anchor}")
            if key == path_for("en", SUPPORT):
                if words(previous.select_one(".evidence")) != words(current.select_one(".evidence")):
                    self.report(path, "Review", "Compare updated research with the five supporter situations")
                for slug, anchor in SITUATIONS.items():
                    if words(previous.find(id=anchor)) != words(current.find(id=anchor)):
                        self.report(path, "Review", f"Check #{anchor} against its evidence and the {slug} guide")
        for paths in edited.values():
            if len(paths) == 1:
                self.report(paths[0], "Translation", "Only one edition changed. Check whether the other needs the same edit.")

    def finish(self):
        for path, rule, message, line in run_vale(self.pages):
            self.report(path, rule, message, line)
        ci = os.environ.get("GITHUB_ACTIONS") == "true"
        for level, path, rule, message, line in self.findings:
            if ci:
                location = f"file={path}" + (f",line={line}" if line else "")
                safe = message.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
                print(f"::{level} {location},title={rule}::{safe}")
            else:
                print(f"{level} {path}:{line or 1} [{rule}] {message}")
        errors = sum(item[0] == "error" for item in self.findings)
        summary = (f"Checked {len(self.pages)} pages with Vale and site rules. "
                   f"{errors} errors, {len(self.findings) - errors} review notes.")
        print(summary)
        if ci and os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                print("### Content consistency\n\n" + summary, file=f)
                print("\nFirst-step words (instructions and cautions, excluding headings)\n", file=f)
                print("| Guide | EN | ES |\n|---|---:|---:|", file=f)
                for slug in SITUATIONS:
                    en, es = [self.counts.get(path_for(lang, slug), "—") for lang in PREFIX]
                    print(f"| {ANCHORS['en'][slug][0]} | {en} | {es} |", file=f)
                print("\nSee annotations for review notes. Translation and clinical meaning need human review.", file=f)
        return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--base", help="Previous commit for checking editorial changes")
    args = parser.parse_args()
    audit = Audit(args.root)
    audit.load()
    if args.base:
        audit.changes(args.base)
    raise SystemExit(audit.finish())
