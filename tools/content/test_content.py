"""Regression checks with edits to in-memory copies only."""

import subprocess
import unittest
from unittest.mock import patch

from check_content import Audit, ROOT, parse, path_for, run_vale
from content_rules import EMERGENCY, SITUATIONS, SUPPORT, SUPPORT_EMERGENCIES


def read(lang, key):
    return parse((ROOT / path_for(lang, key)).read_text(encoding="utf-8"))


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.audit = Audit(ROOT)

    def rules(self, level):
        return {item[2] for item in self.audit.findings if item[0] == level}

    def check(self, page, lang, key):
        path = path_for(lang, key)
        self.audit.pages[path] = page
        self.audit.check_page(page, path, lang, key)

    def test_vale_both_languages_and_negation(self):
        examples = {
            "en": "These five tools will help you. You must talk about it.",
            "es": "Las cinco herramientas. Te sentirás mejor. Tienes que hablar de ello.",
            "safe": "You do not have to talk about it. No tienes que hablar de ello.",
        }
        pages = {k: parse(f"<main><p>{text}</p></main>") for k, text in examples.items()}
        findings = list(run_vale(pages))
        for lang in ("en", "es"):
            self.assertEqual({rule for path, rule, *_ in findings if path == lang},
                             {"Coping.Choice", "Coping.Terms", "Coping.Promises"})
        self.assertFalse(any(path == "safe" for path, *_ in findings))

    def test_promises_disclosure_and_staff_only_descriptions(self):
        cases = {
            "Promises": [
                "This will help.", "This will cure your anxiety.", "These steps will prevent PTSD.",
                "Te ayudarán.", "Esto evitará el TEPT.",
            ],
            "Choice": ["The person must tell you what happened.", "La persona debe contar lo ocurrido."],
            "Audience": [
                "Practical Support is only for healthcare professionals.",
                "El apoyo práctico es solo para personal sanitario.",
            ],
        }
        pages = {text: parse(f"<main><p>{text}</p></main>") for lines in cases.values() for text in lines}
        self.assertEqual({(path, rule) for path, rule, *_ in run_vale(pages)},
                         {(text, "Coping." + rule) for rule, lines in cases.items() for text in lines})

    def test_metadata_is_checked_without_scripts(self):
        soup = parse('<meta name="description" content="You will feel better.">'
                     '<main><script>These five tools</script><p>You can stop.</p></main>')
        self.assertEqual([r[1] for r in run_vale({"example": soup})], ["Coping.Promises"])

    def test_altered_spanish_emergency_and_missing_step(self):
        key = "body-wont-settle"
        page = read("es", key)
        page.select_one(".guide-emergency").string = EMERGENCY["en"]
        page.select(".tool-section")[-1].decompose()
        self.check(page, "es", key)
        self.assertTrue({"Emergency", "Stages"} <= self.rules("error"))

    def test_missing_caution_or_misdirected_support(self):
        key = "something-has-happened"
        page = read("en", key)
        page.select_one(".guide-caution").decompose()
        page.find("a", href=f"/{SUPPORT}/#{SITUATIONS[key]}")["href"] = "/practical-support/#overload"
        self.check(page, "en", key)
        self.assertTrue({"Caution", "Situation"} <= self.rules("error"))

    def test_hidden_emergency_and_replaced_caution(self):
        key = "feel-low-or-shut-down"
        page = read("es", key)
        page.select_one(".guide-emergency")["hidden"] = ""
        page.select_one(".practical-first-step p").string = "Texto de prueba."
        self.check(page, "es", key)
        self.assertTrue({"Caution", "Emergency"} <= self.rules("error"))

    def test_support_emergencies_are_present_and_visible(self):
        for lang in ("en", "es"):
            for anchor, message in SUPPORT_EMERGENCIES.items():
                with self.subTest(lang=lang, anchor=anchor):
                    self.audit = Audit(ROOT)
                    page = read(lang, SUPPORT)
                    self.check(page, lang, SUPPORT)
                    self.assertNotIn("Emergency", self.rules("error"))
                    node = next(p for p in page.find(id=anchor).select(".care-part > p")
                                if message[lang] in p.get_text())
                    if lang == "en":
                        node.decompose()
                    else:
                        node["hidden"] = ""
                    self.check(page, lang, SUPPORT)
                    self.assertIn("Emergency", self.rules("error"))

    def test_wrong_handout(self):
        page = read("es", SUPPORT)
        page.select_one(".care-save-pdf")["href"] = "/example.pdf"
        self.check(page, "es", SUPPORT)
        self.assertIn("Situation", self.rules("error"))

    def test_evidence_and_duplicate_are_review_notes(self):
        key = "mind-wont-stop"
        page = read("en", key)
        page.select_one(".evidence-lead").string = "Changed description."
        page.select_one(".sources a")["href"] = "https://example.org/replacement"
        for _ in range(2):
            p = page.new_tag("p")
            p.string = "This is a sample paragraph with more than twelve words to test duplication."
            page.select_one(".tool-section").append(p)
        self.check(page, "en", key)
        self.assertTrue({"EvidenceLimit", "Repetition", "Citations"} <= self.rules("warning"))
        self.assertFalse(self.rules("error"))

    def test_missing_translated_paragraph_and_source(self):
        key = "body-wont-settle"
        for lang in ("en", "es"):
            self.audit.pages[path_for(lang, key)] = read(lang, key)
        self.audit.compare(key)
        self.assertNotIn("Sources", self.rules("warning"))  # WHO editions are equivalent.
        page = self.audit.pages[path_for("es", key)]
        page.select_one(".tool-section p").decompose()
        page.select_one(".sources a").decompose()
        self.audit.compare(key)
        self.assertTrue({"Translation", "Sources"} <= self.rules("warning"))

    def test_one_sided_change_and_reading_load(self):
        key = "feel-low-or-shut-down"
        path = path_for("en", key)
        page = read("en", key)
        old = str(page)
        page.select_one(".practical-first-step p").append(" extra" * 50)
        self.check(page, "en", key)
        with patch("check_content.subprocess.check_output", return_value=path), \
                patch("check_content.subprocess.run", return_value=subprocess.CompletedProcess([], 0, old)):
            self.audit.changes("1" * 40)
        self.assertTrue({"Translation", "ReadingLoad", "Review"} <= self.rules("warning"))
