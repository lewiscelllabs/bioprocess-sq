"""Controlled reference readback. The simulator and evaluated methods are not imported."""

from collections import defaultdict
from decimal import Decimal
from math import fsum

MAPPINGS = {
    "SQI-0001": ("EVAL-0001", "peak_observed_vcd", "10^6 cells/mL",
                 "Largest recorded VCD over days 0–5."),
    "SQI-0002": ("EVAL-0002", "observed_harvest_titer", "g/L",
                 "Recorded titer in the linked day-5 harvest assay."),
    "SQI-0003": ("EVAL-0003", "observed_harvest_viability", "percent",
                 "Recorded viability in the linked day-5 harvest assay, expressed as percent."),
    "SQI-0017": ("EVAL-0017", "observed_integrated_vcd", "10^6 cell-days/mL",
                 "Area under the piecewise-linear interpolation of daily observed VCD, days 0–5."),
}
UNSUPPORTED = {
    "SQI-0007": "No day-5 ammonia assay or glucose feed-rate series.",
    "SQI-0008": "This fixture has no evaluation-specific forecast split or isolated forecast targets.",
    "SQI-0009": "No high-mannose measurements or forecast binding.",
    "SQI-0015": "This profile ends at day 5; the pinned instance needs days 0–10.",
    "SQI-0016": "No constant-volume batch cohort or independently annotated exponential phase.",
    "SQI-0099": "Illustrates the early/late mechanism; the CI fixture has fewer than eight runs per arm "
                "and neither profile supplies an adjudicated evaluation binding.",
    "SQI-0152": "No matched investigation, independent assay and corrective trial.",
}


def observations(doc):
    tables = doc["tables"]
    harvest_samples = {x["sample"] for x in tables["harvests"].values()}
    for obs in tables["measurements"].values():
        assay = tables["assays"][obs["assay"]]
        sample_id = tables["aliquots"][assay["aliquot"]]["sample"]
        sample = tables["samples"][sample_id]
        yield (sample["run"], obs["feature"], sample["sampled_at"], assay["available_at"],
               obs["value"], sample_id in harvest_samples)


def observed_references(doc):
    """Recover the declared observed-data estimands by joins and decimal arithmetic."""
    profiles, harvested = defaultdict(dict), defaultdict(dict)
    for run, feature, hour, _, value, harvest in observations(doc):
        if feature == "vcd":
            if hour in profiles[run]:
                raise ValueError("Duplicate VCD observation clock")
            profiles[run][hour] = Decimal(str(value))
        if harvest and feature in {"viability", "titer"}:
            if hour != 120 or feature in harvested[run]:
                raise ValueError("Expected one harvest measurement per feature at day 5")
            harvested[run][feature] = Decimal(str(value))
    result = {}
    for run in sorted(doc["tables"]["runs"]):
        values = profiles[run]
        if set(values) != set(range(0, 121, 24)) or set(harvested[run]) != {"viability", "titer"}:
            raise ValueError("The declared complete day-0 through day-5 profile is required")
        daily = [values[h] / 1_000_000_000 for h in range(0, 121, 24)]
        # The daily grid gives unit-width segments with half-weighted endpoints.
        result[run] = {
            "peak_observed_vcd": float(max(daily)),
            "observed_harvest_titer": float(harvested[run]["titer"]),
            "observed_harvest_viability": float(100 * harvested[run]["viability"]),
            "observed_integrated_vcd": float(sum(daily[1:-1]) + (daily[0] + daily[-1]) / 2),
        }
    return result


def balance_readback(initial, trajectory):
    """Audit initial amounts + distinct streams + recorded reactions against final amounts."""
    feeds = [r.transfer for r in trajectory.events if r.event.kind == "feed"]
    withdrawals = [r.transfer for r in trajectory.events if r.event.kind == "sample"]
    steps = trajectory.steps
    harvest = trajectory.harvest.transfer
    births = fsum(s.births_billion for s in steps)
    deaths = fsum(s.deaths_billion for s in steps)
    glucose = fsum(s.glucose_used_mmol for s in steps)
    lactate = fsum(s.lactate_change_mmol for s in steps)
    product = fsum(s.product_secreted_g for s in steps)
    reactions = {
        "volume_l": 0, "viable_billion": births - deaths, "dead_billion": deaths,
        "glucose_mmol": -glucose, "lactate_mmol": lactate, "product_g": product,
    }
    residuals = {}
    for key, change in reactions.items():
        ledger = [getattr(initial, key), change, -getattr(harvest, key)]
        ledger.extend(getattr(stream, key) for stream in feeds)
        ledger.extend(-getattr(stream, key) for stream in withdrawals)
        residuals[key] = fsum(ledger)
    viable_time = fsum(s.viable_billion_h for s in steps)
    return {
        "residuals": residuals,
        "glucose_supplied_mmol": initial.glucose_mmol + fsum(s.glucose_mmol for s in feeds),
        "glucose_consumed_mmol": glucose,
        "untracked_carbon_sink_mmol_c": fsum([6 * glucose, -3 * lactate]),
        "integrated_viable_billion_cell_h": viable_time,
        "mean_qp_pg_cell_h": (1000 * product / viable_time) if viable_time else None,
        "latent_harvest_titer_g_l": harvest.product_g / harvest.volume_l,
    }
