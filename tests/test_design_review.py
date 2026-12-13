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
        self.assertEqual(set(gate["outstanding"]), {55, 30})
        self.assertEqual(set(gate["reconciled"]), {203, 226, 227, 232, 236})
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
        for role in ("policy", "explorer", "correction", "architecture", "critique", "publication", "audit", "dashboard", "interim", "final_correction"):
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

    def test_publication_and_audit_revisions(self):
        pin = REPORT["integrated"]
        for role in ("publication", "audit", "dashboard"):
            merge, head = pin[role + "_merge"], pin[role + "_head"]
            self.assertEqual(git("rev-parse", merge + "^2"), head)
            self.assertEqual(git("rev-parse", merge + "^{tree}"), git("rev-parse", head + "^{tree}"))
            self.assertEqual(git("rev-parse", merge + ":benchmarks"),
                             git("rev-parse", pin["critique_merge"] + ":benchmarks"))
        deployed = pin["deployed_probes"][-1]
        self.assertEqual((deployed["run"], deployed["revision"]), (pin["pages_run"], pin["pages_and_review_source"]))
        self.assertEqual((deployed["test_rows"], deployed["forecast_statistics"], deployed["adapter_fraction"]),
                         (0, "absent", False))
        self.assertEqual(pin["publication"]["forecast"], "aggregate-only")
        self.assertIn("scripts/audit_walkthrough_controls.py", pin["sha256"])

    def test_execution_denominators_and_citations_after_redaction(self):
        pin = REPORT["integrated"]
        expected = pin["publication"]

        def read(path):
            return git("show", pin["commit"] + ":benchmarks/" + path)

        records = json.loads(read("execution/execution.json"))["records"]
        refs = {r["id"]: r for r in yaml.safe_load(read("evaluation/references.yaml"))["references"]}
        quals = yaml.safe_load(read("qualifications.yaml"))["records"]
        self.assertEqual(len(records), expected["runner_contexts"])
        self.assertEqual(len({r["manifest"]["evaluation"] for r in records}), expected["distinct_evaluations"])
        self.assertEqual(Counter(r["result"]["computational_pass"] for r in records),
                         {True: expected["verified_pass"], False: expected["verified_fail"]})
        linked = []
        for record in records:
            m = record["manifest"]
            citation = refs.get(m["reference"], {}).get("qualification_ref")
            matches = [q for q in quals if q["id"] == citation and q["sqi"]["id"] == m["sqi"]
                       and q["evaluation"]["id"] == m["evaluation"]
                       and q["dataset"]["sha256"] == m["dataset"]["sha256"]]
            self.assertLessEqual(len(matches), 1)
            if matches:
                linked.append(m["binding"])
        self.assertEqual(len(linked), expected["exact_data_links"])
        origin, = [r["manifest"] for r in records if r["manifest"]["binding"] == "BIND-0008-censored-origin"]
        self.assertNotIn(origin["binding"], linked)
        self.assertEqual(origin["qualification"], expected["forecast_qualification"])
        self.assertEqual(origin["dataset"]["sha256"],
                         pin["sha256"]["benchmarks/evaluation/fixtures/censored-forecast/runs.csv"])

    def test_critique_merge_and_replay_scope(self):
        pin = REPORT["integrated"]
        review = REPORT["parallel_evidence"]["walkthroughs_226"]
        merge = pin["critique_merge"]
        self.assertEqual(review["assessment_pr"], pin["critique_pr"])
        self.assertEqual(git("rev-parse", merge + "^2"), pin["critique_head"])
        self.assertEqual(git("rev-parse", merge + "^{tree}"), git("rev-parse", merge + "^2^{tree}"))
        self.assertEqual(review["replay_commit"], merge)
        # The historical merge added a review and two diagnostics only.
        paths = git("diff", "--name-only", pin["architecture_merge"], merge).splitlines()
        self.assertCountEqual(paths, review["sha256"])
        for path, digest in review["sha256"].items():
            with self.subTest(path=path):
                self.assertEqual(git("rev-parse", merge + ":" + path),
                                 git("rev-parse", review["reassessment_commit"] + ":" + path))
                data = subprocess.check_output(["git", "--no-replace-objects", "show", merge + ":" + path], cwd=ROOT)
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
        exposure = review["forecast_exposure"]
        fixture = git("show", merge + ":benchmarks/evaluation/fixtures/censored-forecast/runs.csv")
        rows = list(csv.DictReader(fixture.splitlines()))
        self.assertEqual(Counter(row["split"] for row in rows),
                         {"train": exposure["training"], "test": exposure["held_out"]})
        self.assertEqual(len(rows), exposure["summary_population"])
        self.assertLess(exposure["preview_held_out"], exposure["held_out"])

    def test_trial_timing_probe_inputs(self):
        review = REPORT["parallel_evidence"]["walkthroughs_226"]
        probe = review["trial_timing_probe"]
        section = (REVIEW / "verification.md").read_text(encoding="utf-8").split("### Trial timing challenge", 1)[1]
        code = section.split("```sh\n", 1)[1].split("```", 1)[0]
        self.assertEqual(hashlib.sha256(code.encode()).hexdigest(), probe["script_sha256"])
        source = review["replay_commit"] + ":benchmarks/evaluation/fixtures/rca-investigation/"
        for name in ("clear.csv", "ambiguous.csv"):
            rows = list(csv.DictReader(git("show", source + name).splitlines()))
            trial, = [r for r in rows if r["run"] == probe["run"]]
            self.assertEqual(trial["cohort"], "corrective")
            self.assertLess(float(trial["feed_deviation_hour"]), float(trial["excursion_onset_hour"]))
            self.assertEqual(sum(r["cohort"] == "investigation" for r in rows), 4)

    def test_explorer_merge_preserved_the_audited_science(self):
        # Compare historical trees, never constrain a later corrected fixture to match.
        integrated = REPORT["integrated"]
        for path in ("catalog", "benchmarks", "synthetic", "schemas"):
            self.assertEqual(git("rev-parse", BASE["commit"] + ":" + path),
                             git("rev-parse", integrated["explorer_merge"] + ":" + path))
        adapter = git("show", integrated["explorer_merge"] + ":scripts/explorer_prototype.py")
        self.assertIn(integrated["original_explorer_input_digest"], adapter)
        original = git("rev-parse", integrated["explorer_merge"] + ":benchmarks/evaluation/references.yaml")
        self.assertNotEqual(original, git("rev-parse", integrated["correction_merge"] +
                                         ":benchmarks/evaluation/references.yaml"))

    def test_merged_controls_and_typed_slice(self):
        pin = REPORT["integrated"]
        correction = REPORT["correction"]
        merge = pin["correction_merge"]
        self.assertEqual(git("rev-parse", merge + "^2"), correction["commit"])
        for rev in (merge, correction["commit"]):
            self.assertEqual(git("rev-parse", rev + "^{tree}"), correction["tree"])
        for path, digest in correction["sha256"].items():
            data = subprocess.check_output(["git", "show", merge + ":" + path], cwd=ROOT)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
        typed = REPORT["parallel_evidence"]["architecture_232"]
        revision = typed["merged_revision"]
        self.assertEqual(revision, pin["architecture_merge"])
        self.assertEqual(git("rev-parse", revision + "^2"), pin["architecture_head"])
        self.assertEqual(git("rev-parse", revision + "^{tree}"), git("rev-parse", revision + "^2^{tree}"))
        self.assertEqual(git("rev-parse", revision + ":benchmarks"), git("rev-parse", merge + ":benchmarks"))
        self.assertEqual(pin["sha256"]["scripts/prototype_contract.py"],
                         typed["sha256"]["scripts/prototype_contract.py"])
        self.assertEqual(set(typed["resolved"]), {"PW-vcd-unit-alias", "PW-titer-assay-pair"})
        self.assertEqual(set(typed["unavailable"]), {"PW-harvest-titer", "PW-rna-as-secretion-proxy"})
        fingerprints = "".join(pin["sha256"][path] for path in pin["explorer_inputs"])
        self.assertEqual(hashlib.sha256(fingerprints.encode("ascii")).hexdigest(), pin["explorer_input_digest"])
        self.assertIn(pin["explorer_input_digest"], git("show", pin["commit"] + ":scripts/explorer_prototype.py"))
        for path in ("catalog", "benchmarks/synthetic/coverage-v1", "benchmarks/synthetic/entity-design-v1",
                     PILOT + "measurements.csv", "benchmarks/qualifications.yaml"):
            self.assertEqual(git("rev-parse", pin["commit"] + ":" + path), git("rev-parse", BASE["commit"] + ":" + path))

        # The protocol and MEDIA summary changed. Preserve the original tree comparison.
        self.assertEqual(git("rev-parse", pin["dashboard_merge"] + ":" + PILOT.rstrip("/")),
                         git("rev-parse", BASE["commit"] + ":" + PILOT.rstrip("/")))

    def test_final_review_tracks_the_independently_reviewed_tree(self):
        pin = REPORT["integrated"]
        repair = REPORT["parallel_evidence"]["repair_203"]
        revision = pin["commit"]
        self.assertEqual(revision, pin["final_correction_merge"])
        self.assertEqual(revision, repair["merged_revision"])
        self.assertEqual(revision, pin["pages_and_review_source"])
        self.assertEqual(git("rev-parse", revision + "^1"), pin["interim_merge"])
        self.assertEqual(git("rev-parse", revision + "^2"), repair["final_revision"])
        self.assertEqual(repair["final_revision"], pin["final_correction_head"])
        self.assertEqual(git("rev-parse", repair["final_revision"] + "^{tree}"), pin["tree"])
        prior = subprocess.check_output(["git", "show", pin["interim_merge"] +
                                         ":docs/design-review-v1/manifest.yaml"], cwd=ROOT)
        self.assertEqual(hashlib.sha256(prior).hexdigest(), pin["interim_manifest_sha256"])
        self.assertEqual(repair["assessment"], pin["independent_review"])
        self.assertNotEqual(repair["assessment"], repair["superseded_hold"])
        self.assertEqual(repair["remaining"], [])
        self.assertFalse(repair["day3_inputs_identical"])
        self.assertFalse(repair["upstream_scale_prose"])
        self.assertEqual(REPORT["gate"]["recommendation"], "accept-scoped-synthetic-v1")
        self.assertIn("v" + REPORT["version"], (REVIEW / "README.md").read_text(encoding="utf-8"))

        def read(path):
            return git("show", revision + ":" + path)

        self.check_pilots(read)
        refs = yaml.safe_load(read("benchmarks/evaluation/references.yaml"))["references"]
        scopes = Counter((r["insufficiency_kind"], r["insufficiency_scope"])
                         for r in refs if "insufficiency_kind" in r)
        self.assertEqual(scopes, {("non_identifiable", "permitted_data"): repair["permitted_data_cases"],
                                  ("rubric_insufficient", "declared_rubric"): repair["rubric_refusals"]})
        source = "benchmarks/evaluation/fixtures/rca-investigation/investigation.csv"
        rows = list(csv.DictReader(read(source).splitlines()))
        self.assertEqual(Counter(r["cohort"] for r in rows),
                         {"investigation": repair["retained_rows"], "corrective": 8})
        self.assertIn(source, pin["sha256"])

    def test_final_execution_evidence(self):
        pin = REPORT["integrated"]

        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()

        def blob(path):
            return subprocess.check_output(["git", "--no-replace-objects", "show", pin["commit"] + ":" + path],
                                           cwd=ROOT)

        report = json.loads(blob("benchmarks/execution/execution.json"))
        lock = json.loads(blob("benchmarks/execution/inputs.json"))
        self.assertEqual((len(lock), len(report["files"])), (22, 35))
        for group in (lock, report["files"]):
            for path, expected in group.items():
                self.assertEqual(hashlib.sha256(blob(path)).hexdigest(), expected, path)
        for record in report["records"]:
            fingerprint = digest([report["files"], report["environment"], record["manifest"]])
            self.assertEqual(record["fingerprint"], fingerprint)
            self.assertEqual(record["evidence_sha256"], digest([fingerprint, record["result"]]))

    def test_historical_execution_and_control_populations(self):
        def read(path):
            return git("show", REPORT["integrated"]["dashboard_merge"] + ":" + path)

        fixtures = "benchmarks/evaluation/fixtures/"
        rows = list(csv.DictReader(read(fixtures + "censored-forecast/runs.csv").splitlines()))
        self.assertEqual(sum(row["split"] == "test" for row in rows), 40)
        # Historical defect only. Never require newer controls to retain these differences.
        clear, ambiguous = [
            {row["run"]: row for row in csv.DictReader(read(fixtures + "rca-investigation/" + name).splitlines())}
            for name in ("clear.csv", "ambiguous.csv")
        ]
        self.assertEqual(clear.keys(), ambiguous.keys())
        self.assertEqual(sum(row["cohort"] == "corrective" for row in clear.values()), 8)
        for field, count in (("titer_hplc", 12), ("corrective_action", 4)):
            self.assertEqual(sum(row[field] != ambiguous[k][field] for k, row in clear.items()), count)
        self.check_pilots(read)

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
        self.check_pilots(snapshot)

    def check_pilots(self, snapshot):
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
