#!/usr/bin/env python3
"""Unit tests for Slovenian NPB parsing and Lean 4 shard generation."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from parse_slovenian import html_to_text, normalize_article_label, parse_slovenian_act
from generate import generate_corpus


class TestSlovenianParser(unittest.TestCase):
    def test_normalize_article_label(self) -> None:
        self.assertEqual(normalize_article_label("12."), "12")
        self.assertEqual(normalize_article_label("15.a"), "15.a")
        self.assertEqual(normalize_article_label("15. a"), "15.a")
        self.assertEqual(normalize_article_label("15.Č"), "15.č")

    def test_html_to_text_preserves_article_lines(self) -> None:
        raw = "<p>1.&nbsp;člen</p><p>(1) Prvi odstavek.</p>"
        self.assertEqual(html_to_text(raw), "1. člen\n(1) Prvi odstavek.")

    def test_skloni_and_relative_refs(self) -> None:
        sample = """
        1. člen
        (1) Temeljno pravilo.

        2.a člen
        (1) Glej prejšnji člen, 1. člen, po 1. členu in v skladu s 1. in 3. členom.
        (2) Za zunanji predpis glej 42. člena ZGD-1.

        3. člen (črtan)
        (črtan)
        """
        act = parse_slovenian_act(sample, sop="TEST-1", acronym="ZTEST-1", title="Testni zakon")
        self.assertEqual([a.label for a in act.articles], ["1", "2.a", "3"])
        self.assertEqual([a.repealed for a in act.articles], [False, False, True])

        internal_targets = [t for _, t in act.internal_refs]
        # 42. člena ZGD-1 must NOT be captured as an internal ref!
        self.assertNotIn("42", internal_targets)
        self.assertIn("1", internal_targets)
        self.assertIn("3", internal_targets)

        external_targets = [t for _, t in act.external_refs]
        self.assertIn("ZGD-1", external_targets)

    def test_quoted_definitions(self) -> None:
        sample = """
        5. člen
        (1) »delavec« je fizična oseba.
        (2) "delodajalec" pomeni pravna ali fizična oseba.
        """
        act = parse_slovenian_act(sample, sop="TEST-2", acronym="ZTEST-2", title="Def test")
        self.assertEqual(act.defs, ["delavec", "delodajalec"])

    def test_generate_pilot_corpus(self) -> None:
        totals = generate_corpus(ROOT / "data" / "samples" / "pilot_corpus.json")
        self.assertEqual(totals["acts"], 3)
        self.assertEqual(totals["repealed_articles"], 1)
        # Pilot ZDR-1 intentionally cites 99. člen (missing) and 12. člen (repealed) and ZUP/ZNEOBS-9 (unindexed)
        self.assertEqual(totals["faults_internal"], 1)
        self.assertEqual(totals["faults_repealed_ref"], 1)
        self.assertEqual(totals["faults_external"], 2)

        shard = (ROOT / "Gen" / "si-acts-01.lean").read_text(encoding="utf-8")
        self.assertIn('theorem act_2_internal : internalFaults act_2 = [("body:15.a", "99")] := by decide', shard)
        self.assertIn('theorem act_2_repealed : repealedRefFaults act_2 = [("body:15.a", "12")] := by decide', shard)

        counts = json.loads((ROOT / "results" / "counts.json").read_text(encoding="utf-8"))
        self.assertEqual(counts["acts"], 3)


if __name__ == "__main__":
    unittest.main()
