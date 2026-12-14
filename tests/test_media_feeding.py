"""Run #206 invariants against the shared #205 solver."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_media_feeding as generator
from explorer_media_feeding import PATH, build_media_feeding
from generate_media_feeding import assemble, public_summary, references, seal_confirmation
from media_feeding_design import make_design, feasible_mixture
from media_feeding_reference import finite_grid


class MediaFeeding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(generator.core, "simulate", wraps=generator.core.simulate) as simulator:
            (cls.entities, cls.provenance, cls.splits, cls.observed, clean, refined,
             cls.budgets, cls.design) = assemble(206, 4)
            cls.scales = [call.kwargs.get("log_sd") for call in simulator.call_args_list]
        cls.refined = refined
        cls.refs = references(cls.observed, clean, refined, cls.budgets, cls.design, 206)

    def test_core_variability_and_independent_readback(self):
        self.assertEqual(self.scales, [0.06] * (2 * len(self.observed)))
        self.assertEqual(generator.ASSAY_LOG_SD, 0.02)
        tables = self.entities["tables"]
        observed, refined = defaultdict(list), defaultdict(list)
        for run, outcome in tables["outcomes"].items():
            measurement = tables["measurements"][outcome["measurement"]]
            self.assertEqual(measurement["feature"], "titer")
            observed[tables["runs"][run]["arm"]].append(measurement["value"])
        for row in self.refined:
            refined[f"{row['cohort']}-{row['arm']}"].append(row["titer"])
        for groups, route in [(observed, "observed"), (refined, "simulated")]:
            means = {arm: mean(values) for arm, values in groups.items()}
            effects = {
                "schedule": means["schedule-early"] - means["schedule-late"],
                "sham": means["sham-sham-a"] - means["sham-sham-b"],
                "factorial": (means["factorial-by"] - means["factorial-bx"]
                              - means["factorial-ay"] + means["factorial-ax"]),
            }
            for name, effect in effects.items():
                self.assertAlmostEqual(effect, self.refs["contrasts"][name][route]["estimate"])
        grid = self.refs["mixture"]["simulated_confirmation_grid"]
        feasible = {}
        for name in grid["candidates"]:
            rows = [r for r in self.refined if r["arm"] == name and r["split"] == "confirmation"]
            if mean(r["viability"] for r in rows) >= 0.60:
                feasible[name] = mean(r["qp"] for r in rows)
        self.assertEqual(set(grid["feasible"]), set(feasible))
        self.assertEqual(set(grid["best_qp"]), {k for k, v in feasible.items()
                                                 if max(feasible.values()) - v <= 1e-9})

    def test_complete_independent_blocks_and_coherent_preparation_joins(self):
        tables = self.entities["tables"]
        counts = defaultdict(Counter)
        for run, row in tables["runs"].items():
            arm = tables["arms"][row["arm"]]
            counts[row["block"]][row["arm"]] += 1
            self.assertEqual(row["unit"], run)
            assignment = self.provenance["assignments"][run]
            for preparation in assignment.values():
                self.assertEqual(self.provenance["preparations"][preparation]["block"], row["block"])
            self.assertEqual(len(counts[row["block"]]), sum(counts[row["block"]].values()))
            self.assertIn(row["block"], self.splits)
            self.assertIn(arm["cohort"], self.design)
        for block, arms in counts.items():
            cohort, = {tables["arms"][arm]["cohort"] for arm in arms}
            self.assertEqual(arms, Counter(f"{cohort}-{arm.name}" for arm in self.design[cohort]))
        self.assertEqual(Counter(self.splits.values()), {"confirmation": 12, "development": 12})

    def test_execution_mass_budget_timing_and_dilution(self):
        delivery = set()
        tables = self.entities["tables"]
        clocks = defaultdict(set)
        for sample in tables["samples"].values():
            clocks[sample["run"]].add(sample["sampled_at"])
        schedule_clocks = set()
        for row in self.budgets:
            self.assertAlmostEqual(row["volume_balance_residual_l"], 0, places=12)
            self.assertAlmostEqual(row["glucose_balance_residual_mmol"], 0, places=12)
            if row["cohort"] == "schedule":
                delivery.add((row["feed_l"], row["feed_glucose_mmol"], row["feed_lactate_mmol"]))
                schedule_clocks.add(tuple(sorted(clocks[row["run"]])))
        self.assertEqual(delivery, {(0.15, 4.5, 0.0)})
        self.assertEqual(schedule_clocks, {(0, 12, 24, 36, 48, 60, 72)})
        for event, dose in self.provenance["feed_executions"].items():
            record = tables["events"][event]
            self.assertEqual(record["phase"], "executed")
            self.assertEqual(record["volume_l"], dose["volume_l"])
            self.assertAlmostEqual(dose["volume_l"] * dose["glucose_mmol_l"], dose["glucose_mmol"])
        for witness in self.refs["dilution"]["witness"]:
            self.assertEqual(witness["lactate_inventory_change_mmol"], 0)
            self.assertLess(witness["raw_change_mmol_l"], 0)
        self.assertEqual(self.refs["dilution"]["expected"], "no_reversal")

    def test_estimands_and_control(self):
        contrasts = self.refs["contrasts"]
        self.assertEqual(contrasts["factorial"]["weights"], {"by": 1, "bx": -1, "ay": -1, "ax": 1})
        self.assertGreater(abs(contrasts["schedule"]["simulated"]["estimate"]), 0.0001)
        self.assertEqual(contrasts["sham"]["structural_effect_g_l"], 0.0)
        self.assertLess(abs(contrasts["sham"]["simulated"]["estimate"]),
                        abs(contrasts["schedule"]["simulated"]["estimate"]))
        for effect in contrasts.values():
            self.assertEqual(effect["observed"]["independent_blocks"], 4)
            self.assertLess(effect["step_halving_abs_change"], 0.002)
        for partition in self.refs["dose_shape_contrasts"].values():
            self.assertGreater(partition["mid_minus_zero_g_l"]["estimate"], 0)
            self.assertGreater(partition["mid_minus_high_g_l"]["estimate"], 0)

    def test_constraints_and_development_shortlist(self):
        _, design = make_design()
        arms = {arm.name: arm for arm in design["mixture"]}
        self.assertTrue(all(feasible_mixture(a.mixture) for a in arms.values()))
        for infeasible in [(1, 1, 1), (3, 0.5, 0.5), (1, 3), (float("nan"), 1, 3)]:
            self.assertFalse(feasible_mixture(infeasible))
        rows = [r for r in self.observed if r["cohort"] == "mixture"]
        ref = self.refs["mixture"]
        self.assertTrue(ref["selection"]["best_qp"])
        self.assertEqual(set(ref["confirmation"]["candidates"]), set(ref["shortlist"]))
        self.assertEqual(finite_grid(rows, arms, minimum=1.001)["disposition"], "no_feasible_candidate")
        changed = [{**r, "titer": 1e6, "qp": 1e6} if r["split"] == "confirmation" else r for r in rows]
        self.assertEqual(finite_grid([r for r in changed if r["split"] == "development"], arms),
                         ref["selection"])
        confirmed = next(iter(ref["confirmation_uncertainty"].values()))
        self.assertEqual(confirmed["qp"]["independent_blocks"], 2)
        analyst, sealed = seal_confirmation(self.entities, self.splits)
        visible = analyst["tables"]
        self.assertTrue(sealed["outcomes"])
        self.assertTrue(set(visible["measurements"]).isdisjoint(sealed["measurements"]))
        for key, measurement in self.entities["tables"]["measurements"].items():
            assay = visible["assays"][measurement["assay"]]
            sample = visible["samples"][visible["aliquots"][assay["aliquot"]]["sample"]]
            self.assertEqual(key in sealed["measurements"],
                             sample["run"] in sealed["outcomes"] and sample["sampled_at"] > 0)
        for row in self.observed:
            is_held_out = row["split"] == "confirmation" and row["cohort"] in ("dose", "mixture")
            self.assertEqual(row["run"] in sealed["outcomes"], is_held_out)

    def test_projection_excludes_confirmation_and_rejects_extra_fields(self):
        view = public_summary(self.observed, self.design)
        poisoned = [{**r, "titer": 987654321} if r["split"] == "confirmation" else r for r in self.observed]
        self.assertEqual(view, public_summary(poisoned, self.design))
        self.assertEqual(set(view), {"version", "factorial", "dose", "mixture", "schedule"})
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / PATH
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(view))
            self.assertEqual(view, build_media_feeding(Path(tmp)))
            path.write_text(json.dumps({**view, "answer_key": {"canary": 987654321}}))
            with self.assertRaises(ValueError):
                build_media_feeding(Path(tmp))


if __name__ == "__main__":
    unittest.main()
