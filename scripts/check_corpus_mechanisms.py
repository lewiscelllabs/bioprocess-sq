#!/usr/bin/env python3
"""Exercise the proposed #202 balance and lag equations on toy trajectories.

This is a deterministic diagnostic for design review, with no corpus writer.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from graphlib import TopologicalSorter
from math import exp, isclose
from pathlib import Path

import yaml

DESIGN = Path(__file__).resolve().parents[1] / "benchmarks/synthetic/mechanism-design-v1"


def read_design(filename):
    return yaml.safe_load((DESIGN / filename).read_text())


def same_step_order(graph):
    order = TopologicalSorter()
    nodes = graph["nodes"]
    for node in nodes:
        order.add(node)
    for source, sink, lag in graph["edges"]:
        if source not in nodes or sink not in nodes or lag not in (0, 1):
            raise ValueError(f"Invalid graph edge: {source}, {sink}, {lag}")
        if nodes[source]["role"] == "restricted_reference" and nodes[sink]["role"] != "restricted_reference":
            raise ValueError("Restricted references cannot feed the analyst-side design")
        if lag == 0:
            order.add(sink, source)
    return tuple(order.static_order())


@dataclass
class Inventory:
    volume_l: float
    viable_billion: float
    dead_billion: float
    glucose_mmol: float
    lactate_mmol: float
    product_g: float = 0
    aggregates_g: float = 0

    def withdraw(self, volume):
        if not 0 < volume < self.volume_l:
            raise ValueError("Withdrawal must leave positive volume")
        fraction = volume / self.volume_l
        removed = Inventory(
            volume, *(fraction * value for name, value in vars(self).items() if name != "volume_l")
        )
        for name, value in vars(removed).items():
            setattr(self, name, getattr(self, name) - value)
        return removed

    def tracked_carbon(self):
        return 6 * self.glucose_mmol + 3 * self.lactate_mmol


def parameters():
    return {key: record["value"] for key, record in read_design("parameters.yaml")["diagnostic_parameters"].items()}


def diagnostic(p, *, feed_hour=None, stress_floor=0):
    """Coupled amount balance in L, billion cells, mmol and g."""
    if not 0 <= stress_floor <= 1:
        raise ValueError("Stress floor must be a fraction")
    step = p["step_hours"]
    feed_hour = p["feed_hour"] if feed_hour is None else feed_hour
    if any(not isclose(time / step, round(time / step)) for time in (feed_hour, p["sample_hour"], p["final_hour"])):
        raise ValueError("Diagnostic event times must fall on the calculation grid")
    v = p["initial_volume"]
    state = Inventory(
        v, v * p["initial_vcd"], v * p["initial_dead_density"],
        v * p["initial_glucose"], v * p["initial_lactate"],
    )
    gene_capacity = p["copy_mean"] / (p["copy_mean"] + p["copy_half_saturation"])
    rna, protein = p["initial_rna"], p["initial_protein"]
    carbon_initial = state.tracked_carbon()
    carbon_added = carbon_removed = carbon_sink = 0.0
    product_secreted = product_removed = integrated_viable = 0.0
    feed_executed = sample_removed = 0.0
    minimum_lactate_flux = maximum_lactate_flux = 0.0
    snapshots = []

    for k in range(round(p["final_hour"] / step) + 1):
        time = k * step
        if k == round(feed_hour / step):
            feed_executed = p["feed_volume"]
            glucose_added = feed_executed * p["glucose_feed_level"]
            state.volume_l += feed_executed
            state.glucose_mmol += glucose_added
            carbon_added += 6 * glucose_added
        if k == round(p["sample_hour"] / step):
            removed = state.withdraw(p["sample_volume"])
            sample_removed += removed.volume_l
            carbon_removed += removed.tracked_carbon()
            product_removed += removed.product_g

        if time in (0, feed_hour, p["sample_hour"], p["final_hour"]):
            # Snapshot after executed events with pre-reaction state.
            snapshots.append(dict(
                hour=time, volume_l=state.volume_l, glucose_mmol_l=state.glucose_mmol / state.volume_l,
                lactate_mmol_l=state.lactate_mmol / state.volume_l,
                viability=state.viable_billion / (state.viable_billion + state.dead_billion),
                vcd_billion_l=state.viable_billion / state.volume_l, rna=rna, protein=protein,
                titer_g_l=state.product_g / state.volume_l,
            ))
        if k == round(p["final_hour"] / step):
            break

        glucose = state.glucose_mmol / state.volume_l
        availability = glucose / (p["glucose_half_saturation"] + glucose)
        stress = max(stress_floor, 1 - availability)
        viable_time = state.viable_billion * step
        integrated_viable += viable_time
        glucose_used = min(state.glucose_mmol, p["glucose_use"] * availability * viable_time)
        if glucose >= p["flux_switch"]:
            lactate_change = p["lactate_yield"] * glucose_used
        else:
            lactate_change = -min(state.lactate_mmol, p["lactate_use"] * viable_time)
        state.glucose_mmol -= glucose_used
        state.lactate_mmol += lactate_change
        carbon_sink += 6 * glucose_used - 3 * lactate_change
        minimum_lactate_flux = min(minimum_lactate_flux, lactate_change / viable_time)
        maximum_lactate_flux = max(maximum_lactate_flux, lactate_change / viable_time)

        births = p["growth_max"] * availability * (1 - stress) * viable_time
        deaths = min(state.viable_billion, (p["death_base"] + p["death_stress"] * stress) * viable_time)
        state.viable_billion += births - deaths
        state.dead_billion += deaths
        qp = p["qp_ceiling"] * protein * (1 - 0.5 * stress)
        product_g = 0.001 * qp * viable_time  # pg times billion cells to g.
        aggregate_share = p["aggregate_baseline"] + p["aggregate_stress"] * stress
        state.product_g += product_g
        state.aggregates_g += product_g * aggregate_share
        product_secreted += product_g

        # Update translation from prior RNA before advancing the transcript state.
        protein += (rna - protein) * (1 - exp(-step / p["protein_tau"]))
        rna_target = gene_capacity * (1 - 0.5 * stress)
        rna += (rna_target - rna) * (1 - exp(-step / p["rna_tau"]))

    return {
        "snapshots": snapshots,
        "volume_residual_l": state.volume_l - (v + feed_executed - sample_removed),
        "carbon_residual_mmol": carbon_initial + carbon_added - (
            state.tracked_carbon() + carbon_removed + carbon_sink
        ),
        "product_residual_g": product_secreted - state.product_g - product_removed,
        "aggregate_fraction": state.aggregates_g / state.product_g,
        "mean_qp_pg_cell_h": 1000 * product_secreted / integrated_viable,
        "min_lactate_flux": minimum_lactate_flux,
        "max_lactate_flux": maximum_lactate_flux,
        "harvest_mass_g": state.product_g,
        "harvest_volume_l": state.volume_l,
        "harvest_titer_g_l": state.product_g / state.volume_l,
    }


def public_summary():
    design = read_design("parameters.yaml")
    graph = read_design("dependencies.yaml")
    nodes = {key: node for key, node in graph["nodes"].items()
             if node["role"] != "restricted_reference"}
    return {
        "projection_version": "0.1.0",
        "status": design["status"],
        "scope": design["scope"],
        "nodes": nodes,
        "edges": [edge for edge in graph["edges"] if edge[0] in nodes and edge[1] in nodes],
        "anchors": {
            key: {**anchor, "source": design["sources"][anchor["source"]]}
            for key, anchor in design["observational_anchors"].items()
        },
        "diagnostic_parameters_basis": "illustrative",
        "experimentally_fitted_count": len(design["calibration_status"]["fitted_parameters"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-summary", action="store_true")
    if parser.parse_args().public_summary:
        print(json.dumps(public_summary(), indent=2))
        raise SystemExit(0)
    order = same_step_order(read_design("dependencies.yaml"))
    print("Within-step order:", ", ".join(order))
    print(json.dumps(diagnostic(parameters()), indent=2))
