# Visual composition and psychological usability protocol

Version 1 — 2026-12-15. Applies to both English and Spanish. This is independent of SEO, Lighthouse and accessibility testing. A technically valid page is not automatically a well-composed page.

## Capture evidence

Run from the repository root (Linux/desktop, not required on Android):

```sh
python -m pip install playwright
python -m playwright install chromium
python tools/visual/visual-composition-audit.py --home-only
python tools/visual/visual-composition-audit.py --full-page
```

Use --base-url https://coping.tools to verify production separately. The default serves the checkout locally; it cannot test edge headers, redirects, offline behavior or server-side policies. On GitHub Actions use the manual visual composition workflow, and download its screenshot artifact. Browser captures deliberately block third-party network requests and service workers. Test those features separately. No paid tools are required. Check GitHub usage limits before running if necessary.

Capture all sitemap routes in both themes with 320×640, 390×844, 800×360, 980×1850 and 1440×900 CSS-pixel viewports. The tall desktop-layout profile approximates the reported phone screenshot, not an exact physical-device reproduction. Also check actual Android browser in normal and desktop modes, browser zoom/text scaling, keyboard navigation and Safari/iOS as available. A viewport screenshot must include the area after the footer; full-page screenshots alone are insufficient. Review top and bottom captures; use full-page captures or manually scroll the entire page for middle sections. Verify actual Spanish and English route/language.

## Four independent review domains

| Domain | What to inspect |
| --- | --- |
| Technical integrity | Layout/rendering, clipping, overflow, links, loading, no broken states. Keep the existing technical audit. |
| Accessibility | Existing automated checks plus manual keyboard, focus, zoom, contrast and assistive technology checks. Screenshot review is not WCAG certification. |
| Visual composition | Footer anchoring, empty regions, alignment, proportions, typography, spacing rhythm, colour transitions and consistent visual hierarchy. |
| Psychological usability | Immediate access to help, low reading demand, familiar structure, no competing promotional prompts, optional steps, clear urgent-help access and respectful wording. |

## Mandatory composition review

For every configuration, explicitly assess:

1. **Page ending:** Does the footer look intentional? Is a contrasting body-coloured strip left after the footer? Flag trailing space at least 64 CSS px and 12% of viewport height for manual review. This is a project heuristic, not an accessibility rule. A gap with matching backgrounds can still warrant review, but is not automatically a defect. Prefer consistent footer/background treatment over added filler or pushing important content below the fold.
2. **Balance:** On the two-column homepage, the five guides are the primary entry points and Practical Support is clearly distinct and accessible. Negative space beneath the shorter column is allowed; do not pad it with unnecessary content.
3. **Rhythm and alignment:** Consistent outer gutters, heading spacing, row dividers, footer columns, wrapping, and legible line length. Look for accidental orphaned elements, dense sections, awkward line breaks, clipped text and excessive padding.
4. **Hierarchy and colours:** Both light and dark themes preserve visible distinctions between guide links, support panel, safety area and footer. No abrupt or unintended background transitions. Links and focus remain recognizable. Do not add decoration merely to fill space.
5. **Psychological usability:** On the homepage locate the first guide and urgent-help link immediately; inspect how quickly each of the five choices, chooser and support panel can be reached. On guide pages locate the first practical action without unnecessary introductory text. On Practical Support locate actionable guidance without losing the professional context. Avoid marketing, excessive disclaimers, forced decisions, new cards or distracting movement. Check that Spanish wrapping does not create additional burden. The support/donation area must stay secondary.
6. **Interaction states:** Open a guide, chooser and Practical Support, expand evidence notes where present, inspect focus, print/share controls, urgent-help anchor, back navigation and language switch in both editions. Check 200% text/zoom and mobile touch targets manually. Test short landscape screens separately; do not assume all homepage links fit without scrolling.

## Decision and evidence

Record route, locale, viewport, theme, screenshot filename, observed problem, user impact, proposed correction, and severity. Distinguish measured evidence from reviewer judgment.

- **Blocker:** inaccessible essential guide or urgent help, unreadable/clipped required content, broken navigation, or safety-affecting presentation.
- **Major:** substantial avoidable reading or scrolling, confusing visual hierarchy, large accidental gaps or inconsistent theme transitions that impede orientation.
- **Minor:** cosmetic imbalance with no meaningful access impact.
- **Intentional:** useful negative space or other justified design choice; record why, do not fix for the sake of a score.
- **Not tested:** evidence absent, screenshot invalid or interaction not checked. Never silently mark as passed.

The automated report is a triage aid. A reviewer must inspect the screenshots, record explicit decisions and resolve blockers before a visual release. Address major issues or document the reason for deferral. No averaging or numeric score may hide a safety or usability finding. Re-run affected routes and compare before/after at the same viewport and theme. Confirm English/Spanish parity. Do not alter clinical content or sitemap dates solely to fix whitespace.

## Regression case: blank strip under the homepage footer

User-supplied Android screenshot (15 December 2026) shows a large dark-green strip below the differently coloured footer, approximately one fifth of the visible page area. The geometry suggests a short document with remaining viewport height; actual browser dimensions and cause require verification. Reproduce using tall desktop-layout plus normal mobile captures, both languages and themes. A footer-gap warning should prompt this check. The intended remedy, if confirmed, is a visually continuous page ending without new content, tested at short and long viewport heights. Preserve the deliberately empty right-hand space under the support panel. Do not treat the example as a verified live-site fix.

## Release routine

Before any visual release: capture the candidate checkout, inspect evidence, fix or record findings, rerun affected screenshots, then verify deployed production. Keep audit screenshots outside the public site and do not commit them. Document substantive user-facing changes in both update histories according to the existing README. A protocol-only change does not require a public history entry.
