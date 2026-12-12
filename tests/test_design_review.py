"""Reproduce #228's historical audit without requiring future fixtures to keep its defects."""
import csv
import hashlib
import json
import re
import subprocess
import unittest
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs/design-review-v1"
REPORT = yaml.safe_load((REVIEW / "manifest.yaml").read_text(encoding="utf-8"))
BASE = REPORT["baseline"]
PILOT = "benchmarks/synthetic/prototype-v1/analyst/"


def git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args], cwd=ROOT, encoding="utf-8"
    ).strip()


def snapshot(path):
    return git("show", BASE["commit"] + ":" + path)


class IntegratedReview(unittest.TestCase):
    def test_review_scope_and_provenance(self):
        gate = REPORT["gate"]
        self.assertEqual(gate["status"], "blocked")
        self.assertEqual(gate["maintainer_decision"], "pending")
        self.assertIsNone(gate["accepted_revision"])
        self.assertIs(gate["production_authorized"], False)
        self.assertIs(gate["m4_evidence_authorized"], False)
        self.assertEqual(gate["corpus_freeze_owner"], 210)
        self.assertTrue({203, 226, 227, 232} <= gate["outstanding"].keys())
        self.assertEqual(git("rev-parse", BASE["commit"] + "^{tree}"), BASE["tree"])
        self.assertEqual({item["pr"] for item in REPORT["components"]},
                         {212, 214, 215, 216, 217, 219, 221, 223, 224, 225})
        for item in REPORT["components"]:
            with self.subTest(pr=item["pr"]):
                git("merge-base", "--is-ancestor", item["merge"], BASE["commit"])
                self.assertIn(f'pull request #{item["pr"]} ', git("show", "-s", "--format=%s", item["merge"]))
                git("cat-file", "-e", BASE["commit"] + ":" + item["path"])
        # Unmerged PR objects need not be available in a main-only checkout.
        self.assertEqual(REPORT["candidate"]["status"], "reviewed-separately")
        self.assertNotEqual(REPORT["candidate"]["commit"], BASE["commit"])

    def test_integrated_review_pins(self):
        integrated = REPORT["integrated"]
        revision = integrated["commit"]
        self.assertEqual(git("rev-parse", revision + "^{tree}"), integrated["tree"])
        for role in ("policy", "explorer"):
            merge = integrated[role + "_merge"]
            git("merge-base", "--is-ancestor", merge, revision)
            self.assertIn(f"pull request #{integrated[role + '_pr']} ", git("show", "-s", "--format=%s", merge))
        self.assertEqual(git("rev-parse", integrated["explorer_merge"] + "^2"), integrated["explorer_head"])
        required = {BASE["portfolio_pin"], "benchmarks/qualifications.yaml",
                    "benchmarks/evaluation/references.yaml", "benchmarks/execution/execution.json",
                    "benchmarks/synthetic/prototype-v1/manifest.yaml", "scripts/explorer_prototype.py"}
        self.assertTrue(required <= integrated["sha256"].keys())
        for path, expected in integrated["sha256"].items():
            with self.subTest(path=path):
                data = subprocess.check_output(
                    ["git", "--no-replace-objects", "show", revision + ":" + path], cwd=ROOT
                )
                self.assertEqual(hashlib.sha256(data).hexdigest(), expected)

    def test_explorer_merge_preserved_the_audited_science(self):
        # Compare historical trees, never constrain a later corrected fixture to match.
        integrated = REPORT["integrated"]
        for path in ("catalog", "benchmarks", "synthetic", "schemas"):
            self.assertEqual(git("rev-parse", BASE["commit"] + ":" + path),
                             git("rev-parse", integrated["explorer_merge"] + ":" + path))
        adapter = git("show", integrated["explorer_merge"] + ":scripts/explorer_prototype.py")
        self.assertIn(integrated["explorer_input_digest"], adapter)
        self.assertNotEqual(integrated["sha256"]["benchmarks/evaluation/references.yaml"],
                            REPORT["candidate"]["reference_sha256"])

    def test_denominators_and_priority(self):
        pin = json.loads(snapshot(BASE["portfolio_pin"]))
        self.assertEqual((pin["commit"], pin["catalog_tree"], pin["counts"]),
                         (BASE["catalog_commit"], BASE["catalog_tree"], BASE["counts"]))
        rows = list(csv.DictReader(snapshot("benchmarks/synthetic/coverage-v1/sqi-study-coverage.csv").splitlines()))
        self.assertCountEqual([r["sqi_id"] for r in rows], list(pin["records"]["instances"]))
        self.assertEqual(len({r["eval_id"] for r in rows}), pin["counts"]["evaluations"])
        self.assertEqual(Counter(r["mapping_status"] for r in rows), BASE["mapping"])
        self.assertCountEqual([r["sqi_id"] for r in rows if r["mapping_status"] == "unsupported"],
                              BASE["unsupported_instances"])
        parents = defaultdict(set)
        for row in rows:
            parents[row["sq_id"]].add(row["mapping_status"])
        self.assertEqual(set(parents), set(pin["records"]["questions"]))
        self.assertEqual(sum("planned" in s for s in parents.values()), BASE["parents_with_any_planned"])
        self.assertEqual(sum(s == {"planned"} for s in parents.values()), BASE["parents_with_all_planned"])
        priority = json.loads(snapshot(BASE["priority_input"]))
        weights = priority["scenarios"]["balanced"]["unknown_score_sensitivity"]["2.5"]["weights"]["sq"]
        totals = Counter()
        for sq, objective in {r["sq_id"]: r["objective"] for r in rows}.items():
            totals[objective] += weights[sq]
        self.assertAlmostEqual(sum(totals.values()), 1)
        self.assertEqual([(o, round(p * 100, 2)) for o, p in totals.most_common(3)],
                         [("association", 19.31), ("optimization", 16.13), ("characterization", 15.57)])

    def test_pilot_overlap_failures_and_qualification_scope(self):
        template = json.loads(snapshot("benchmarks/template_pilot_results.json"))
        runner = json.loads(snapshot("benchmarks/execution/execution.json"))["records"]
        first = {r["binding"]: r["instance"] for r in template}
        second = {r["manifest"]["binding"]: r["manifest"]["sqi"] for r in runner}
        self.assertEqual(first.keys() & second.keys(), {k for k in first if first[k] == second.get(k)})
        self.assertEqual(dict(template=len(first), runner=len(second), shared=len(first.keys() & second.keys()),
                              distinct=len(first | second), distinct_instances=len(set((first | second).values()))),
                         BASE["pilot_bindings"])
        self.assertCountEqual([r["manifest"]["binding"] for r in runner if not r["result"]["computational_pass"]],
                              BASE["runner_failures"])
        qualifications = yaml.safe_load(snapshot("benchmarks/qualifications.yaml"))["records"]
        self.assertEqual(Counter(r["assessment"] for r in qualifications), BASE["qualification_records"])
        self.assertEqual({r["human_review"]["status"] for r in qualifications}, {"pending"})
        manifest = yaml.safe_load(snapshot("benchmarks/synthetic/prototype-v1/manifest.yaml"))
        hashes = {item["sha256"] for item in manifest["views"]["analyst"]}
        self.assertTrue(hashes.isdisjoint(r["dataset"]["sha256"] for r in qualifications))

    def test_architectural_findings_at_reviewed_revision(self):
        tables = yaml.safe_load(snapshot(PILOT + "entities.yaml"))["tables"]
        dictionary = yaml.safe_load(snapshot("benchmarks/synthetic/entity-design-v1/dictionary.yaml"))
        self.assertEqual((len(tables), len(dictionary["tables"])), (9, 18))
        self.assertEqual(set(dictionary["tables"]) - tables.keys(),
                         {"cohorts", "events", "samples", "aliquots", "measurements",
                          "harvests", "outcomes", "matrices", "reporting"})
        feed = list(csv.DictReader(snapshot(PILOT + "feed-runs.csv").splitlines()))
        for key, expected in (("run", set()), ("campaign", set()), ("clone", {"CL-A", "CL-B"})):
            groups = [{r[key] for r in feed if r["split"] == split} for split in ("development", "confirmation")]
            self.assertEqual(groups[0] & groups[1], expected)
        reads = list(csv.DictReader(snapshot(PILOT + "measurements.csv").splitlines()))
        self.assertEqual(len(reads), 476)
        self.assertEqual(sum(float(r["value"]) < 0 for r in reads), 29)
        for arm, count in (("early", 12), ("late", 0)):
            rows = [r for r in reads if r["arm"] == arm and r["assay"] == "vcd_counter"]
            self.assertEqual(len({r["run"] for r in rows}), 12)
            self.assertEqual(len({r["run"] for r in rows if float(r["sampled_at"]) == 24}), count)
        self.assertEqual({(float(r["sampled_at"]), float(r["available_at"])) for r in reads
                          if r["assay"] == "transcript_qpcr"}, {(48, 96)})

    def test_review_links(self):
        for doc in REVIEW.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if not link.startswith(("https://", "#")):
                    self.assertTrue((doc.parent / link.split("#")[0]).exists(), link)
