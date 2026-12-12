"""Offline consistency checks for the companion literature review, not source appraisal."""

import re
import unittest
from pathlib import Path
from urllib.parse import unquote

REVIEW = Path(__file__).resolve().parents[1] / "docs/literature/companion-review"


class CompanionReviewTests(unittest.TestCase):
    def test_evidence_and_search_keys(self):
        evidence = (REVIEW / "evidence.md").read_text(encoding="utf-8")
        rows = {}
        for line in evidence.splitlines():
            if not line.startswith("| ") or line.startswith(("| Key |", "| ---")):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            self.assertEqual(len(cells), 5, line)
            self.assertTrue(all(cells), line)
            key, source = cells[:2]
            self.assertNotIn(key, rows)
            self.assertRegex(source, r"<br>[TEVAS] · .+")
            url = re.search(r"\]\((https://[^ ]+)\) · ", source)
            self.assertIsNotNone(url, source)
            rows[key] = unquote(url.group(1))
        self.assertEqual(len(set(rows.values())), len(rows))
        self.assertTrue({f"B{i:02}" for i in range(1, 27)} <= rows.keys())
        self.assertEqual(rows["H"], "https://doi.org/10.1038/s42003-018-0220-6")
        self.assertEqual(rows["D"], "https://doi.org/10.1016/j.patter.2026.101644")

        # Compare only the original seed DOIs. Later imports can have a different scope.
        imports = (REVIEW.parent / "MIAYBE_companion_DOIs.txt").read_text().splitlines()
        seeds = {url.removeprefix("https://doi.org/") for key, url in rows.items()
                 if key.startswith("B") and url.startswith("https://doi.org/")}
        self.assertEqual(len(seeds), 22)
        self.assertFalse(seeds - set(imports))

        log = (REVIEW / "search.md").read_text(encoding="utf-8")
        queries = re.findall(r"^\| (Q\d+) \| [^|]+ \| ([^|]+) \|$", log, re.M)
        self.assertEqual(len(queries), len(dict(queries)))
        targets = {key for _, group in queries for key in group.split(", ")} - {"-"}
        self.assertFalse(targets - rows.keys())
        self.assertFalse({key for key in rows if key.startswith("X")} - targets)
        for document in ("README.md", "search.md"):
            references = re.findall(r"\b[BX]\d{2}\b", (REVIEW / document).read_text(encoding="utf-8"))
            self.assertFalse(set(references) - rows.keys(), document)

    def test_local_links(self):
        for document in REVIEW.glob("*.md"):
            for url in re.findall(r"\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
                if not url.startswith("https://"):
                    self.assertTrue((document.parent / url.split("#")[0]).is_file(), url)
