"""Check the companion paper's DOI import file offline."""
from pathlib import Path
import re
import unittest


LITERATURE = Path(__file__).resolve().parents[1] / "docs" / "literature"


class CompanionBibliographyTest(unittest.TestCase):
    def setUp(self):
        bibliography = (LITERATURE / "MIAYBE_companion_annotated_bibliography.md").read_text(
            encoding="utf-8"
        )
        self.entries = re.findall(r"^(\d+)\. \*\*(.+)$", bibliography, re.MULTILINE)

    def test_verification_rows_match_citations(self):
        audit = (LITERATURE / "MIAYBE_companion_verification.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d+) \| ([^|]+) \| \[.+?\]\(https://", audit, re.MULTILINE)
        self.assertEqual([n for n, _ in rows], [n for n, _ in self.entries])
        for (number, author), (_, citation) in zip(rows, self.entries):
            with self.subTest(entry=number):
                self.assertTrue(citation.startswith(author + " "))

    def test_doi_import_matches_annotated_entries(self):
        imports = (LITERATURE / "MIAYBE_companion_DOIs.txt").read_text(
            encoding="utf-8"
        ).splitlines()
        self.assertEqual([int(n) for n, _ in self.entries], list(range(1, len(self.entries) + 1)))
        identifiers = []
        publisher_only = []
        for number, citation in self.entries:
            with self.subTest(entry=number):
                matches = re.findall(r"https://doi\.org/([^)\s]+)", citation)
                if not matches:
                    self.assertIn("](https://", citation)
                    publisher_only.append(int(number))
                    continue
                self.assertEqual(len(matches), 1)
                self.assertRegex(matches[0], r"^10\.\d{4,9}/\S+$")
                identifiers.append(matches[0])
        self.assertEqual(publisher_only, [8, 20, 21, 26])
        self.assertEqual(len(identifiers), len({doi.lower() for doi in identifiers}))
        self.assertEqual(imports, identifiers)
        self.assertIn("10.1038/s42003-018-0220-6", imports)
        self.assertIn("10.1016/j.patter.2026.101644", imports)
