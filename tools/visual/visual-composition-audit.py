#!/usr/bin/env python3
"""Capture viewport evidence and flag composition risks; never score visual quality."""
import argparse
import json
import re
import sys
import threading
import xml.etree.ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PROFILES = {
    "small-phone": (320, 640),
    "phone": (390, 844),
    "landscape-phone": (800, 360),
    "tall-desktop-layout": (980, 1850),
    "desktop": (1440, 900),
}
MEASURE = """() => {
  const rect = e => {
    if (!e || !e.getClientRects().length) return null;
    const r = e.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y + scrollY),
      width: Math.round(r.width), height: Math.round(r.height),
      bottom: Math.round(r.bottom + scrollY)};
  };
  const footer = document.querySelector('footer');
  const f = rect(footer);
  const h = document.documentElement.scrollHeight;
  const a = document.querySelector('.preview-guides');
  const b = document.querySelector('.preview-support');
  const first = document.querySelector('.preview-guide-link');
  const urgent = document.querySelector('.preview-urgent-inline');
  const visible = e => {
    const r = rect(e);
    return !!r && r.y >= 0 && r.bottom <= innerHeight;
  };
  return {
    language: document.documentElement.lang,
    canonical: document.querySelector('link[rel=canonical]')?.href || null,
    viewport: {width: innerWidth, height: innerHeight},
    pageHeight: h,
    overflow: Math.max(0, document.documentElement.scrollWidth - innerWidth),
    footer: f,
    belowFooter: f ? Math.max(0, h - f.bottom) : null,
    footerBackground: footer ? getComputedStyle(footer).backgroundColor : null,
    bodyBackground: getComputedStyle(document.body).backgroundColor,
    main: rect(document.querySelector('main')),
    heading: rect(document.querySelector('h1')),
    guideColumn: rect(a), supportColumn: rect(b),
    firstGuideVisible: first ? visible(first) : null,
    urgentLinkVisible: urgent ? visible(urgent) : null,
    guideCount: document.querySelectorAll('.preview-guide-link').length,
    smallestGuideHeight: first ? Math.min(...Array.from(
      document.querySelectorAll('.preview-guide-link'),
      e => e.getBoundingClientRect().height)) : null
  };
}"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def routes():
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    result = []
    for loc in ET.parse(ROOT / "sitemap.xml").findall(".//s:loc", ns):
        url = urlsplit(loc.text.strip())
        if url.hostname == "coping.tools":
            result.append(url.path)
    return list(dict.fromkeys(result))


def flags(m, route):
    out = []
    vh = m["viewport"]["height"]
    gap = m["belowFooter"]
    if gap is not None and gap >= max(64, vh * .12):
        out.append(f"FOOTER-GAP: {gap}px ({gap / vh:.0%} of viewport); inspect background transition and page ending.")
    if not m["footer"]:
        out.append("FOOTER-MISSING: verify expected page structure.")
    if m["overflow"] > 2:
        out.append(f"OVERFLOW: {m['overflow']}px beyond viewport.")
    if not m["heading"]:
        out.append("HEADING-MISSING: verify page loaded and content is present.")
    if route in ("/", "/es/"):
        if m["guideCount"] != 5:
            out.append("GUIDE-COUNT: expected five homepage guide links.")
        if m["firstGuideVisible"] is not True:
            out.append("FIRST-GUIDE: first guide is not fully visible initially; review access.")
        if m["urgentLinkVisible"] is not True:
            out.append("URGENT-ACCESS: urgent help link is not fully visible initially; review access.")
        if m["smallestGuideHeight"] is not None and m["smallestGuideHeight"] < 44:
            out.append("GUIDE-TARGET: a guide link is under the 44px project target; inspect.")
    return out


def run(args):
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    selected = routes()
    if args.home_only:
        selected = [r for r in selected if r in ("/", "/es/")]
    if not selected:
        raise RuntimeError("No canonical routes selected")
    server = None
    base = args.base_url.rstrip("/") if args.base_url else None
    if not base:
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
    rows = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for route in selected:
                lang = "es" if route.startswith("/es/") else "en"
                locale = "es-ES" if lang == "es" else "en-GB"
                slug = re.sub(r"[^a-zA-Z0-9-]+", "-", route.strip("/")) or "home"
                for name, (width, height) in PROFILES.items():
                    for scheme in ("light", "dark"):
                        stem = f"{slug}-{name}-{scheme}"
                        row = {"route": route, "profile": name, "scheme": scheme,
                               "screenshots": [], "flags": [], "error": None}
                        context = None
                        try:
                            context = browser.new_context(viewport={"width": width, "height": height},
                                device_scale_factor=1, color_scheme=scheme, locale=locale,
                                reduced_motion="reduce", service_workers="block")
                            page = context.new_page()
                            # Do not interact with external services or submit analytics.
                            page.route("**/*", lambda request_route: request_route.continue_()
                                       if urlsplit(request_route.request.url).netloc == urlsplit(base).netloc
                                       or request_route.request.url.startswith(("data:", "blob:"))
                                       else request_route.abort())
                            response = page.goto(base + route, wait_until="load", timeout=20000)
                            if not response or response.status >= 400:
                                raise RuntimeError(f"HTTP {response.status if response else 'missing response'}")
                            page.evaluate("() => document.fonts.ready")
                            page.evaluate("() => window.scrollTo({top: 0, behavior: 'instant'})")
                            m = page.evaluate(MEASURE)
                            row["metrics"] = m
                            row["flags"] = flags(m, route)
                            if urlsplit(page.url).path != route or m["language"].split("-")[0] != lang:
                                raise RuntimeError(f"Unexpected route/language: {page.url} / {m['language']}")
                            if m["canonical"] and urlsplit(m["canonical"]).path != route:
                                row["flags"].append("CANONICAL: canonical path differs from requested route.")
                            top = stem + "-top.png"
                            page.screenshot(path=str(output / top), full_page=False, animations="disabled")
                            row["screenshots"].append(top)
                            if m["pageHeight"] > height + 2:
                                page.evaluate("() => window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
                                bottom = stem + "-bottom.png"
                                page.screenshot(path=str(output / bottom), full_page=False, animations="disabled")
                                row["screenshots"].append(bottom)
                            if args.full_page:
                                whole = stem + "-full.png"
                                page.screenshot(path=str(output / whole), full_page=True, animations="disabled")
                                row["screenshots"].append(whole)
                        except Exception as exc:
                            row["error"] = str(exc)
                        finally:
                            if context:
                                context.close()
                        rows.append(row)
                        print(stem, "ERROR" if row["error"] else f"{len(row['flags'])} review flags", flush=True)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
    errors = sum(bool(r["error"]) for r in rows)
    flagged = sum(bool(r["flags"]) for r in rows)
    (output / "metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    report = ["# Visual composition evidence", "",
              f"Captured configurations: {len(rows) - errors}/{len(rows)}; review flags: {flagged}; capture errors: {errors}.",
              "", "**Visual review pending.** No automatic visual-quality pass or WCAG claim.",
              "", "Review every top/bottom viewport. On long pages, inspect full-page evidence or scroll manually.",
              "See the visual composition protocol for qualitative checks and release decisions.", "",
              "| Route | Profile | Theme | Evidence | Flags / errors |",
              "|---|---|---|---|---|"]
    for row in rows:
        links = " ".join(f"[{n.rsplit('-', 1)[-1][:-4]}]({n})" for n in row["screenshots"])
        notes = "; ".join(row["flags"] + ([row["error"]] if row["error"] else [])) or "No automated flag"
        notes = notes.replace("|", r"\|").replace("\n", " ")
        report.append(f"| {row['route']} | {row['profile']} | {row['scheme']} | {links} | {notes} |")
    (output / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="visual-audit-output")
    parser.add_argument("--base-url", help="Optional explicit site/preview URL; default serves checkout locally.")
    parser.add_argument("--home-only", action="store_true")
    parser.add_argument("--full-page", action="store_true")
    sys.exit(run(parser.parse_args()))
