import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_literature_study_ledger import (
    LEDGER, build_ledger, build_studies, check_publication_identifiers, read_json, sample_cell, selected_slots,
)
from literature_priorities import summarize
from retry_literature_inventory import retry_cell


class StudyLedgerTest(unittest.TestCase):
    def test_committed_ledger_rebuilds_and_reconciles_the_full_primary_sample(self):
        ledger = build_ledger()
        self.assertEqual(ledger, read_json(LEDGER / "study-ledger.json"))
        self.assertEqual(ledger["complete_cells"], 20)
        self.assertEqual(ledger["selected_slots"], 500)
        self.assertEqual(sum(ledger["publication_dispositions"].values()), len(ledger["publications"]))
        self.assertEqual(ledger["publication_dispositions"]["included"], ledger["demand"]["included_studies"])
        self.assertEqual(
            ledger["demand"]["reconciliation_by_sq"]["SQ-0085"]["removed_v0.2_publications"],
            ["PMID:25384465"],
        )
        for sq, row in ledger["demand"]["reconciliation_by_sq"].items():
            self.assertEqual(ledger["demand"]["study_counts"]["sq"][sq], len(row["eligible_matched_study_ids"]))
        self.assertEqual(ledger["publications"]["PMID:42744013"]["publication_date"], "2026-09-16")
        self.assertEqual(ledger["publications"]["PMID:41377521"]["eligibility"], "excluded")

    def test_rechecked_eligibility_updates_denominator_and_primary_support(self):
        ledger = read_json(LEDGER / "study-ledger.json")
        self.assertEqual(
            ledger["publication_dispositions"], {"excluded": 135, "included": 308, "unresolved": 1},
        )
        papers = ledger["publications"]
        expected = {
            "included": ("32825605", "35378209", "37247529", "38916347", "42016794", "42373904"),
            "excluded": ("29917317", "38029932", "40445993", "41681347"),
            "unresolved": ("32797268",),
        }
        for eligibility, pmids in expected.items():
            for pmid in pmids:
                row = papers[f"PMID:{pmid}"]
                self.assertEqual(row["eligibility"], eligibility)
                self.assertIn("https://", row["locator"])
                self.assertEqual("study_id" in row, eligibility == "included")
        demand = ledger["demand"]["reconciliation_by_sq"]
        self.assertIn("study:PMID:35378209", demand["SQ-0168"]["eligible_matched_study_ids"])

    def test_intent_review_and_overlap_sensitivity_have_separate_tallies(self):
        ledger = read_json(LEDGER / "study-ledger.json")
        self.assertEqual(
            ledger["eligible_intent_dispositions"], {"ambiguous": 108, "matched": 194, "unmatched": 6},
        )
        reviews = [
            mapping for publication in ledger["publications"].values() for mapping in publication["mappings"]
            if mapping["review_source"] == "v0.2.1_intent_adjudication"
        ]
        self.assertEqual(len(reviews), 209)
        possible = [group["publications"] for group in ledger["campaign_evidence"]
                    if group["status"] == "possible_shared"]
        self.assertEqual(possible, [["PMID:37102403", "PMID:38180295"]])
        demand = ledger["demand"]
        self.assertEqual(demand["included_studies"], 308)
        sensitivity = demand["possible_overlap_sensitivity"]
        self.assertEqual(sensitivity["included_studies"], 307)
        self.assertEqual(sensitivity["study_counts"]["objective"]["state-estimation"],
                         demand["study_counts"]["objective"]["state-estimation"])
        flagged = demand["ineligible_archived_demand_sources"]
        self.assertEqual(len({pmid for entries in flagged.values() for pmid in entries}), 19)
        self.assertEqual(flagged["SQ-0085"]["25384465"], "excluded")

    def test_each_selected_slot_must_have_exactly_one_owner(self):
        sampling = {
            "seed": "fixed", "records_per_database_topic_window": 1, "max_screening_slots": 1,
        }
        cell = "pubmed|topic|recent"
        pool = ["100", "101"]
        selected = sample_cell(sampling, cell, pool)
        protocol = {"catalog_commit": "pin", "sampling": sampling}
        manifest = {
            "catalog_commit": "pin", "cells": [{
                "cell": cell, "status": "retrieved", "candidate_id_count": 2, "selected": selected,
            }],
        }
        row = {
            "source_cells": cell, "native_ids": "MED:" + selected[0], "publication_id": "first",
        }
        self.assertEqual(
            selected_slots(protocol, manifest, {cell: pool}, {"first": row}),
            {(cell, row["native_ids"]): ["first"]},
        )
        with self.assertRaisesRegex(ValueError, "exactly once"):
            selected_slots(protocol, manifest, {cell: pool}, {"first": row, "second": dict(row, publication_id="second")})

    def test_normalized_doi_collision_requires_reconciliation(self):
        rows = {
            "a": {"pmid": "11", "pmcid": "", "doi": "https://doi.org/10.1000/ABC"},
            "b": {"pmid": "22", "pmcid": "", "doi": "doi:10.1000/abc"},
        }
        with self.assertRaisesRegex(ValueError, "repeated doi"):
            check_publication_identifiers(rows)

    def test_confirmed_shared_campaign_counts_once_and_possible_overlap_does_not_merge(self):
        row = {
            "eligibility": "included", "publication_date": "2025", "selected_slots": [{"cell": "cell"}],
            "mappings": [{"status": "matched", "sq": "SQ-0001"}],
        }
        publications = {key: copy.deepcopy(row) for key in ("a", "b", "c")}
        publications["c"]["mappings"].clear()
        overlaps = [
            {"publications": ["a", "b"], "status": "confirmed_shared", "locator": "Methods", "reason": "Shared run"},
            {"publications": ["a", "c"], "status": "possible_shared", "locator": "Abstract", "reason": "Shared group"},
        ]
        studies = build_studies(publications, overlaps)
        self.assertEqual(len(studies), 2)
        demand = summarize(
            {key: study["intents"] for key, study in studies.items()},
            {"SQ-0001": {"objective_id": "objective", "domain_ids": []}}, {}, {"objective": {}}, {},
        )
        self.assertEqual(demand["included_studies"], 2)
        self.assertEqual(demand["study_counts"]["sq"]["SQ-0001"], 1)

    def test_retry_preserves_registered_parameters_and_checks_pagination(self):
        sample_cell_record = {"cell": "europe_pmc|topic|recent", "configured_query": "exact query"}
        config = {"endpoint": "endpoint", "parameters": {"pageSize": 1000}}
        pages = {
            "*": {"hitCount": 2, "nextCursorMark": "second", "resultList": {"result": [{"source": "MED", "id": "1"}]}},
            "second": {"hitCount": 2, "resultList": {"result": [{"source": "MED", "id": "2"}]}},
        }

        def fetch(endpoint, parameters, timeout):
            self.assertEqual(endpoint, "endpoint")
            self.assertEqual(parameters["pageSize"], 1000)
            self.assertEqual(parameters["query"], "exact query")
            return pages[parameters["cursorMark"]]

        self.assertEqual(retry_cell(sample_cell_record, config, 1, fetch)["status"], "retrieved")
        pages["second"]["resultList"]["result"][0]["id"] = "1"
        failure = retry_cell(sample_cell_record, config, 1, fetch)
        self.assertEqual(failure["status"], "incomplete")
        self.assertIn("repeated IDs", failure["error"])


if __name__ == "__main__":
    unittest.main()
