import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from core_culture import Coupling, Inventory, Kinetics, StreamEvent, seeded_rng, simulate
from core_culture_reference import observations
from corpus_tranches import validate_core_references
from explorer_core_culture import build_core_culture_review
from generate_core_culture import CONFIG, generate, read_yaml, write_fixture
from validate_multimodal_entities import available_assays


class CoreSolverTests(unittest.TestCase):
    def setUp(self):
        self.initial = Inventory(1, 2, 0, 9, 0)
        self.kinetics = Kinetics(0, 0, 0, 1, 0, 0, 0, 3, 2)
        self.harvest = StreamEvent("harvest", 10, "harvest")

    def simulate(self, events=(), **options):
        return simulate(self.initial, self.kinetics, (*events, self.harvest),
                        harvest_hour=10, seed=1, run_id="test", **options)

    def test_same_hour_events_and_off_grid_timing(self):
        feed = StreamEvent("z-feed", 4.15, "feed", 0.5, 5, 6)
        sample = StreamEvent("a-sample", 4.15, "sample", 0.75)
        trajectory = self.simulate((sample, feed), step_hours=0.5)
        self.assertEqual(trajectory, self.simulate((feed, sample), step_hours=0.5))
        self.assertEqual([e.event.event_id for e in trajectory.events], ["z-feed", "a-sample", "harvest"])
        point = next(point for point in trajectory.points if point.hour == 4.15)
        self.assertEqual(point.inventory.volume_l, 0.75)
        self.assertEqual(trajectory.events[1].transfer.viable_billion, 1)
        self.assertEqual(trajectory.events[1].transfer.glucose_mmol, 5.75)
        self.assertEqual(trajectory.events[1].transfer.lactate_mmol, 1.5)
        self.assertEqual(trajectory.harvest.after, Inventory(0, 0, 0, 0, 0))
        self.assertEqual(trajectory.points[-1].inventory, trajectory.harvest.before)
        self.assertTrue(all(s.end_h > s.start_h for s in trajectory.steps))

    def test_analytic_secretion_and_callback(self):
        trajectory = self.simulate(coupling=lambda hour, _: Coupling(qp_scale=2 if hour >= 5 else 1))
        self.assertAlmostEqual(trajectory.harvest.transfer.product_g, 0.057, places=12)
        self.assertAlmostEqual(sum(step.viable_billion_h for step in trajectory.steps), 20)

    def test_invalid_events_and_rates(self):
        for event in (StreamEvent("harvest", 1, "sample"),
                      StreamEvent("feed", float("nan"), "feed", 1),
                      StreamEvent("drain", 2, "sample", 1),
                      StreamEvent("second-harvest", 9, "harvest"),
                      StreamEvent("sample", 2, "sample", 0.1, 1)):
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.simulate((event,))
        with self.assertRaises(ValueError):
            self.simulate(coupling=lambda *_: Coupling(stress_floor=1.1))
        with self.assertRaises(ValueError):
            self.simulate(step_hours=-1)

    def test_random_streams_are_reproducible_and_namespaced(self):
        draw = lambda seed, run, purpose: seeded_rng(seed, run, purpose).random()
        reference = draw(1, "run-a", "process")
        self.assertEqual(reference, draw(1, "run-a", "process"))
        self.assertNotEqual(reference, draw(1, "run-a", "assay"))
        self.assertNotEqual(reference, draw(1, "run-b", "process"))
        self.assertNotEqual(reference, draw(2, "run-a", "process"))


class CoreFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = read_yaml(CONFIG)
        cls.data = generate(cls.config, "ci")
        cls.doc = cls.data["analyst/entities.json"]
        cls.tables = cls.doc["tables"]
        cls.checks = cls.data["oracle/checks.json"]

    def test_balanced_independent_units_and_time_eligible_assays(self):
        runs = self.tables["runs"]
        self.assertEqual(len(runs), 12)
        self.assertEqual(len({run["unit"] for run in runs.values()}), len(runs))
        for block in {run["block"] for run in runs.values()}:
            for arm in ("early", "late", "sham"):
                self.assertEqual(sum(run["block"] == block and run["arm"] == arm for run in runs.values()), 2)
        run = next(iter(runs))
        for origin, metabolite_count, titer_count in ((24, 1, 0), (26, 2, 0), (120, 5, 0), (126, 6, 1)):
            assays = [self.tables["assays"][key]["modality"] for key in available_assays(self.doc, run, origin)]
            self.assertEqual(assays.count("metabolite"), metabolite_count)
            self.assertEqual(assays.count("product"), titer_count)

    def test_ledgers_dynamics_and_controls(self):
        for row in self.checks["runs"].values():
            for residual in row["residuals"].values():
                self.assertAlmostEqual(residual, 0, places=11)
            self.assertLess(row["step_halving_abs_harvest_titer_g_l"], 0.0001)
            self.assertGreaterEqual(row["glucose_supplied_mmol"], row["glucose_consumed_mmol"])
            self.assertGreaterEqual(row["untracked_carbon_sink_mmol_c"], 0)
        for arm in self.checks["paired_controls_by_block"].values():
            for row in arm:
                self.assertGreater(row["early_minus_late"], 0.001)
                self.assertEqual(row["early_minus_sham"], 0)
        self.assertLess(self.checks["analytic_control"]["abs_error_g"], 1e-13)
        witness = self.checks["withholding_witness"]
        self.assertEqual(witness["expected_result"], "insufficient_evidence")
        self.assertGreater(witness["point_error_lower_bound_g_l"], 0.001)
        runs = self.data["oracle/trajectories.json"].values()
        for run in runs:
            self.assertTrue(all(x >= 0 for point in run["points"] for x in point["inventory"].values()))
            self.assertTrue(any(step["lactate_change_mmol"] < 0 for step in run["steps"]))
            self.assertTrue(any(step["lactate_change_mmol"] > 0 for step in run["steps"]))

    def test_reference_claims_are_bounded_and_basis_is_separate(self):
        refs = self.data["oracle/references.json"]
        validate_core_references(refs)
        reference = refs["references"][0]
        self.assertEqual(reference["properties"]["reference_correctness"]["status"], "partially_supported")
        self.assertEqual(reference["properties"]["computational_independence"]["status"], "supported")
        altered = json.loads(json.dumps(refs))
        prop = altered["references"][0]["properties"]["reference_correctness"]
        prop["basis"] = prop["evidence"]
        with self.assertRaisesRegex(ValueError, "basis repeats"):
            validate_core_references(altered)
        altered = json.loads(json.dumps(refs))
        altered["references"][0]["corroboration"][0]["kind"] = "independent_corroboration"
        with self.assertRaisesRegex(ValueError, "single primary readback"):
            validate_core_references(altered)

    def test_observed_estimands_use_recorded_values(self):
        estimands = self.data["oracle/observed-estimands.json"]
        run = next(iter(estimands))
        vcd = [None] * 6
        for vessel, feature, hour, _, value, harvest in observations(self.doc):
            if vessel != run:
                continue
            if feature == "vcd":
                vcd[int(hour / 24)] = value / 1e9
            if harvest and feature == "viability":
                self.assertAlmostEqual(estimands[run]["observed_harvest_viability"], value * 100)
        self.assertAlmostEqual(estimands[run]["peak_observed_vcd"], max(vcd))
        self.assertGreater(estimands[run]["peak_observed_vcd"], 0.5)
        self.assertLess(estimands[run]["peak_observed_vcd"], 2.0)
        self.assertAlmostEqual(estimands[run]["observed_integrated_vcd"],
                               sum((a + b) / 2 for a, b in zip(vcd, vcd[1:])))

    def test_reproducibility_changed_seeds_and_review_disclosure(self):
        with TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "first", Path(tmp) / "second"
            write_fixture(first, CONFIG, "ci")
            write_fixture(second, CONFIG, "ci")
            for path in first.rglob("*.json"):
                self.assertEqual(path.read_bytes(), (second / path.relative_to(first)).read_bytes())
            manifest = json.loads((first / "manifest.json").read_bytes())
            self.assertEqual(manifest["counts"]["runs"], 12)
            data_path = first / "analyst/entities.json"
            body = data_path.read_text()
            for term in ("oracle/", "seed", "latent", "withholding_witness", "rate_multiplier"):
                self.assertNotIn(term, body)
            view = build_core_culture_review(data_path)
            projected = json.dumps(view)
            for run in self.tables["runs"]:
                self.assertNotIn(run, projected)
            self.assertNotIn("oracle", projected)
            self.assertEqual(view["counts"], {"early": 4, "late": 4, "sham": 4})
            self.assertEqual(view["units"]["glucose"], "mmol/L")
            self.assertEqual(len(view["series"]["early"]["vcd"]), 6)
            self.assertAlmostEqual(view["series"]["early"]["vcd"][0][1], 0.790384, places=5)
            self.assertLess(view["distribution"]["early"][0], view["distribution"]["early"][-1])
        changed = read_yaml(CONFIG)
        changed["profiles"]["ci"]["seeds"][0] += 1
        other = generate(changed, "ci")["analyst/entities.json"]["tables"]
        self.assertEqual(self.tables["runs"].keys(), other["runs"].keys())
        self.assertNotEqual(self.tables["measurements"], other["measurements"])
