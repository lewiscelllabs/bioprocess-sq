import json
import unittest
from graphlib import CycleError
from math import isfinite

from scripts.check_corpus_mechanisms import (
    Inventory,
    diagnostic,
    parameters,
    public_summary,
    read_design,
    same_step_order,
)


class MechanismDesignTests(unittest.TestCase):
    def test_graph_explicitly_lags_feedback(self):
        graph = read_design("dependencies.yaml")
        self.assertEqual(set(same_step_order(graph)), set(graph["nodes"]))
        graph["edges"].append(["metabolism", "cells", 0])
        with self.assertRaises(CycleError):
            same_step_order(graph)

    def test_graph_tracks_inventory_and_molecular_update_inputs(self):
        graph = read_design("dependencies.yaml")
        current = {(source, sink) for source, sink, lag in graph["edges"] if lag == 0}
        next_step = {(source, sink) for source, sink, lag in graph["edges"] if lag == 1}
        self.assertTrue({
            ("event", "balance"), ("event", "cells"), ("event", "quality"),
            ("balance", "metabolism"), ("cells", "metabolism"),
        } <= current)
        self.assertTrue({
            ("balance", "balance"), ("cells", "cells"), ("rna", "rna"),
            ("protein", "protein"), ("quality", "quality"),
            ("cells", "balance"), ("metabolism", "cells"), ("metabolism", "balance"),
            ("genetics", "rna"), ("metabolism", "rna"), ("rna", "protein"),
            ("cells", "quality"), ("protein", "quality"), ("metabolism", "quality"),
        } <= next_step)
        self.assertTrue(current.isdisjoint(next_step))

    def test_graph_rejects_restricted_feedback(self):
        graph = read_design("dependencies.yaml")
        graph["edges"].append(["reference", "observation", 1])
        with self.assertRaisesRegex(ValueError, "Restricted references"):
            same_step_order(graph)

    def test_parameter_evidence_and_units(self):
        design = read_design("parameters.yaml")
        for key, parameter in design["diagnostic_parameters"].items():
            with self.subTest(key=key):
                low, high = parameter["range"]
                self.assertTrue(low <= parameter["value"] <= high)
                self.assertTrue(isfinite(parameter["value"]))
                self.assertEqual(parameter["basis"], "illustrative")
        for anchor in design["observational_anchors"].values():
            self.assertIn(anchor["source"], design["sources"])
            self.assertEqual(anchor["basis"], "literature_supported")
        pars = design["diagnostic_parameters"]
        self.assertEqual(pars["qp_ceiling"]["unit"], "pg/cell/h")
        self.assertEqual(pars["glucose_use"]["unit"], "mmol/billion_cell/h")
        self.assertEqual(pars["lactate_yield"]["unit"], "mmol/mmol")
        self.assertEqual(pars["step_hours"]["unit"], "h")
        self.assertEqual(design["calibration_status"]["fitted_parameters"], [])

    def test_public_summary_omits_reference_and_cohort_truth(self):
        payload = json.dumps(public_summary())
        for restricted in ("restricted_reference", "snapshots", "harvest_mass_g", "confounded", "stress_floor"):
            self.assertNotIn(restricted, payload)
        self.assertIn("literature_supported", payload)

    def test_withdrawal_carries_mass_and_not_just_volume(self):
        state = Inventory(2, 4, 1, 8, 6, 0.4, 0.04)
        removed = state.withdraw(0.5)
        self.assertAlmostEqual(removed.product_g, 0.1)
        self.assertAlmostEqual(removed.glucose_mmol, 2)
        self.assertAlmostEqual(removed.viable_billion, 1)
        self.assertAlmostEqual(removed.product_g / removed.volume_l, state.product_g / state.volume_l)

    def test_balances_and_trajectory_bounds(self):
        p = parameters()
        for feed_hour, stress in [(24, 0), (48, 0), (24, 0.65)]:
            with self.subTest(feed_hour=feed_hour, stress=stress):
                result = diagnostic(p, feed_hour=feed_hour, stress_floor=stress)
                self.assertAlmostEqual(result["harvest_volume_l"], 1.13)
                for key in ("volume_residual_l", "carbon_residual_mmol", "product_residual_g"):
                    self.assertLess(abs(result[key]), 1e-10)
                self.assertTrue(0 < result["aggregate_fraction"] < 1)
                self.assertTrue(0 < result["mean_qp_pg_cell_h"] <= p["qp_ceiling"])
                for snapshot in result["snapshots"]:
                    self.assertTrue(0 < snapshot["viability"] <= 1)
                    for key in ("glucose_mmol_l", "lactate_mmol_l", "vcd_billion_l", "titer_g_l"):
                        self.assertGreaterEqual(snapshot[key], 0)

    def test_reconstructions_and_proxy_limits(self):
        p = parameters()
        result = diagnostic(p)
        reconstructed = result["harvest_mass_g"] / result["harvest_volume_l"]
        final = result["snapshots"][-1]
        self.assertAlmostEqual(reconstructed, final["titer_g_l"])
        self.assertAlmostEqual(final["vcd_billion_l"] * 1e6 * 1000, final["vcd_billion_l"] * 1e9)
        self.assertNotAlmostEqual(final["rna"], final["protein"], places=3)
        # Hold RNA fixed while placing the cell in a different downstream context.
        stressed = diagnostic(p, stress_floor=0.65)
        self.assertEqual(result["snapshots"][0]["rna"], stressed["snapshots"][0]["rna"])
        self.assertNotAlmostEqual(result["harvest_titer_g_l"], stressed["harvest_titer_g_l"], places=3)

    def test_shared_preparation_error_survives_independent_residuals(self):
        # Orthogonal channel errors crossed with the same sample error.
        errors = [(b + u, b + v) for b in (-2, 2) for u in (-1, 1) for v in (-1, 1)]
        covariance = sum(a * b for a, b in errors) / len(errors)
        self.assertEqual(covariance, 4)

    def test_signed_flux_and_effect_controls(self):
        p = parameters()
        early = diagnostic(p)
        late = diagnostic(p, feed_hour=48)
        stressed = diagnostic(p, stress_floor=0.65)
        self.assertLess(early["min_lactate_flux"], 0)
        self.assertGreater(early["max_lactate_flux"], 0)
        self.assertGreater(early["harvest_titer_g_l"], late["harvest_titer_g_l"])
        self.assertEqual(early, diagnostic(p))
        self.assertLess(stressed["harvest_titer_g_l"], early["harvest_titer_g_l"])
        self.assertGreater(stressed["aggregate_fraction"], early["aggregate_fraction"])

    def test_step_refinement(self):
        p = parameters()
        base = diagnostic(p)
        finer = diagnostic({**p, "step_hours": p["step_hours"] / 2})
        self.assertLess(abs(base["harvest_titer_g_l"] - finer["harvest_titer_g_l"]), 0.001)


if __name__ == "__main__":
    unittest.main()
