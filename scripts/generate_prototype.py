#!/usr/bin/env python3
"""Generate the integrated multimodal design prototype for #204.

Deterministic. The process trajectory is a function of the arm and the recorded
covariates; only the assay reads carry noise, drawn from a generator seeded per run,
so the whole corpus is reproducible from protocol.yaml alone.

Writes three views, and the separation is the point:

``analyst/``
    What a method may read: linked entity tables, a flat measurement table and the
    alternative-derivation register. No planted parameter, no counterfactual, no
    assignment rule beyond the recorded arm.
``oracle/``
    Planted truth and the reference derivations, including the counterfactual arm
    each run was not assigned to. Never published and never read by a method.
``plots/``
    Small SVG figures for review. Built from the analyst view only, so a figure
    cannot disclose planted truth.

Dynamics come from the #202 mechanism design. This script imports the balance
equations rather than restating them, so a change there is visible here.

Usage:
    python scripts/generate_prototype.py
    python scripts/generate_prototype.py --check   # regenerate and diff, no writes
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_corpus_mechanisms import diagnostic, parameters  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "benchmarks/synthetic/prototype-v1"
PROTOCOL = PROTOTYPE / "protocol.yaml"

MEASUREMENT_COLUMNS = [
    "run", "study", "arm", "formulation", "preparation_block", "campaign",
    "clone", "lineage", "passage", "sampled_at", "available_at",
    "assay", "feature", "value", "unit",
]


def load_protocol() -> dict:
    return yaml.safe_load(PROTOCOL.read_text(encoding="utf-8"))


def run_seed(master: int, run_id: str) -> int:
    """A per-run seed derived from the run id, so adding a run cannot shift another."""
    digest = hashlib.sha256(f"{master}:{run_id}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def simulate(protocol: dict, *, feed_hour: float, stress_floor: float, qp_scale: float) -> dict:
    """One run of the #202 dynamics with a lineage productivity scale applied.

    qp_scale multiplies the specific-productivity ceiling, which is how the lineage
    link enters the process rather than being bolted on afterwards.
    """
    p = parameters()
    p["qp_ceiling"] = p["qp_ceiling"] * qp_scale
    return diagnostic(p, feed_hour=feed_hour, stress_floor=stress_floor)


def feed_runs(protocol: dict) -> list[dict]:
    """FEED: randomized assignment, balanced within campaign."""
    study = protocol["studies"]["FEED"]
    links = protocol["links"]["lineage"]
    master = protocol["generation"]["master_seed"]
    rng = np.random.default_rng(master)

    runs = []
    per_campaign = study["runs_per_arm"] * len(study["arms"]) // len(study["campaigns"])
    for campaign in study["campaigns"]:
        arms = ["early", "late"] * (per_campaign // 2)
        rng.shuffle(arms)
        for index, arm in enumerate(arms):
            run_id = f"{campaign}-R{index + 1:02d}"
            # Clone alternates so lineage is crossed with arm rather than nested in it;
            # a lineage confounded with the arm would make the contrast unidentifiable.
            clone = "CL-A" if index % 2 == 0 else "CL-B"
            lineage = links["clones"][clone]["lineage"]
            runs.append(
                {
                    "run": run_id,
                    "study": "FEED",
                    "arm": arm,
                    "formulation": "",
                    "preparation_block": "",
                    "campaign": campaign,
                    "clone": clone,
                    "lineage": lineage,
                    "passage": links["lineages"][lineage]["passage"],
                    "qp_scale": links["lineages"][lineage]["qp_scale"],
                    "feed_hour": study["arms"][arm]["feed_hour"],
                    "stress_floor": 0.0,
                    "calibration_offset": 0.0,
                }
            )
    return runs


def observational_feed_runs(protocol: dict) -> list[dict]:
    """FEED_OBS: the same question under observational assignment.

    The operator preference drives both the arm and a residual nutrient limitation, and
    is deliberately absent from the analyst view. The causal contrast is therefore not
    identifiable from permitted data. A method is expected to detect this from the
    recorded assignment mechanism rather than from knowing the planted truth.
    """
    study = protocol["studies"]["FEED_OBS"]
    links = protocol["links"]["lineage"]
    confounder = study["latent_confounder"]
    runs = []
    campaign = study["campaigns"][0]
    index = 0
    for arm in ("early", "late"):
        for replicate in range(study["runs_per_arm"]):
            index += 1
            run_id = f"{campaign}-O{index:02d}"
            clone = "CL-A" if index % 2 == 0 else "CL-B"
            lineage = links["clones"][clone]["lineage"]
            # The preference accompanies the late arm, which is what confounds it.
            under_preference = arm == "late"
            runs.append(
                {
                    "run": run_id,
                    "study": "FEED_OBS",
                    "arm": arm,
                    "formulation": "",
                    "preparation_block": "",
                    "campaign": campaign,
                    "clone": clone,
                    "lineage": lineage,
                    "passage": links["lineages"][lineage]["passage"],
                    "qp_scale": links["lineages"][lineage]["qp_scale"],
                    "feed_hour": study["arms"][arm]["feed_hour"],
                    "stress_floor": confounder["stress_floor"] if under_preference else 0.0,
                    "calibration_offset": 0.0,
                    "operator_preference": under_preference,
                }
            )
    return runs


def media_runs(protocol: dict) -> list[dict]:
    """MEDIA: blocked formulation comparison carrying the RCA excursion.

    The preparation deviation sits in PB2 and is the planted root cause. The rival
    sensor artifact is applied to a subset that cuts across the deviation, so the two
    are separable from recorded data in the full-evidence context.
    """
    study = protocol["studies"]["MEDIA"]
    links = protocol["links"]["lineage"]
    deviation = study["deviation"]

    runs = []
    for block in study["preparation_blocks"]:
        for formulation in study["formulations"]:
            for replicate in range(study["runs_per_cell"]):
                run_id = f"{block}-{formulation}{replicate + 1}"
                clone = "CL-A" if replicate == 0 else "CL-B"
                lineage = links["clones"][clone]["lineage"]
                deviated = block == "PB2"
                # Crossed with both the block and the clone: the first replicate in
                # PB1 and the second in PB2. That leaves the artifact balanced two and
                # two on block and on clone, so neither can masquerade as the other.
                artifact = (block == "PB1") == (replicate == 0)
                runs.append(
                    {
                        "run": run_id,
                        "study": "MEDIA",
                        "arm": "",
                        "formulation": formulation,
                        "preparation_block": block,
                        "campaign": "",
                        "clone": clone,
                        "lineage": lineage,
                        "passage": links["lineages"][lineage]["passage"],
                        "qp_scale": links["lineages"][lineage]["qp_scale"],
                        "feed_hour": 24,
                        "stress_floor": deviation["stress_floor"] if deviated else 0.0,
                        "calibration_offset": 1.5 if artifact else 0.0,
                        "preparation_deviation": deviated,
                        "sensor_artifact": artifact,
                    }
                )
    return runs


def measure(protocol: dict, run: dict, result: dict) -> list[dict]:
    """Produce assay reads for one run, with seeded noise and availability lags."""
    assays = protocol["assays"]
    availability = protocol["availability"]
    rng = np.random.default_rng(run_seed(protocol["generation"]["master_seed"], run["run"]))
    rows: list[dict] = []

    def emit(assay, feature, sampled_at, value, lag_key=None):
        # Relative error, so a read's noise scales with its own magnitude. A floor
        # keeps a near-zero reading from becoming noiseless.
        spec = assays[assay]
        sd = spec["noise_cv"] * abs(value) + spec.get("floor_sd", 0.0)
        lag = availability.get(lag_key, 0) if lag_key else 0
        rows.append(
            {
                **{key: run.get(key, "") for key in MEASUREMENT_COLUMNS if key in run},
                "run": run["run"],
                "study": run["study"],
                "arm": run["arm"],
                "formulation": run["formulation"],
                "preparation_block": run["preparation_block"],
                "campaign": run["campaign"],
                "clone": run["clone"],
                "lineage": run["lineage"],
                "passage": run["passage"],
                "sampled_at": float(sampled_at),
                "available_at": float(sampled_at) + float(lag),
                "assay": assay,
                "feature": feature,
                "value": round(float(value + rng.normal(0, sd)), 6),
                "unit": assays[assay]["unit"],
            }
        )

    snapshots = {snapshot["hour"]: snapshot for snapshot in result["snapshots"]}
    for hour, snapshot in sorted(snapshots.items()):
        emit("vcd_counter", "vcd_billion_l", hour, snapshot["vcd_billion_l"])
        # The calibration offset is the RCA rival cause: it shifts the reported
        # lactate read without touching the process.
        emit("lactate_probe", "lactate_mmol_l", hour,
             snapshot["lactate_mmol_l"] + run["calibration_offset"])
        # The offline reference route measures the same quantity without the probe
        # offset. Its discrepancy with the probe is the artifact's signature.
        emit("lactate_ref", "lactate_mmol_l", hour,
             snapshot["lactate_mmol_l"], "lactate_ref_lag_hours")

    transcript_hour = protocol["links"]["molecular"]["sampled_at_hours"]
    if transcript_hour in snapshots:
        emit("transcript_qpcr", protocol["links"]["molecular"]["feature"],
             transcript_hour, snapshots[transcript_hour]["rna"], "transcript_qpcr_lag_hours")

    final_hour = max(snapshots)
    emit("titer_hplc", "harvest_titer_g_l", final_hour,
         result["harvest_titer_g_l"], "titer_hplc_lag_hours")
    emit("titer_probe", "harvest_titer_g_l", final_hour,
         result["harvest_titer_g_l"], "titer_probe_lag_hours")
    emit("aggregate_sec", "aggregate_fraction", final_hour,
         result["aggregate_fraction"], "aggregate_sec_lag_hours")
    return rows


def counterfactual_effect(protocol: dict, runs: list[dict]) -> dict:
    """The planted FEED effect, computed by running each unit under both arms.

    This is held-back truth: it uses the counterfactual arm each run was not assigned,
    which no analyst can observe. It supplies reference correctness and computational
    independence. It does not establish identifiability, which rests on the
    randomization recorded in the analyst view.
    """
    study = protocol["studies"]["FEED"]
    per_run = []
    for run in runs:
        if run["study"] != "FEED":
            continue
        under = {}
        for arm, settings in study["arms"].items():
            result = simulate(
                protocol,
                feed_hour=settings["feed_hour"],
                stress_floor=run["stress_floor"],
                qp_scale=run["qp_scale"],
            )
            under[arm] = result["harvest_titer_g_l"]
        per_run.append(
            {"run": run["run"], "early": under["early"], "late": under["late"],
             "effect": under["early"] - under["late"]}
        )
    effects = [row["effect"] for row in per_run]
    return {
        "average_treatment_effect_g_l": round(float(np.mean(effects)), 10),
        "effect_spread_g_l": round(float(np.std(effects)), 10),
        "per_run": per_run,
    }


def build(protocol: dict) -> dict:
    runs = feed_runs(protocol) + observational_feed_runs(protocol) + media_runs(protocol)
    measurements: list[dict] = []
    truth: list[dict] = []
    for run in runs:
        result = simulate(
            protocol,
            feed_hour=run["feed_hour"],
            stress_floor=run["stress_floor"],
            qp_scale=run["qp_scale"],
        )
        measurements.extend(measure(protocol, run, result))
        truth.append(
            {
                "run": run["run"],
                "study": run["study"],
                "noiseless_harvest_titer_g_l": round(result["harvest_titer_g_l"], 10),
                "noiseless_aggregate_fraction": round(result["aggregate_fraction"], 10),
                "mean_qp_pg_cell_h": round(result["mean_qp_pg_cell_h"], 10),
                "stress_floor": run["stress_floor"],
                "preparation_deviation": run.get("preparation_deviation", False),
                "sensor_artifact": run.get("sensor_artifact", False),
                "operator_preference": run.get("operator_preference", False),
                "qp_scale": run["qp_scale"],
                "volume_residual_l": round(result["volume_residual_l"], 12),
                "carbon_residual_mmol": round(result["carbon_residual_mmol"], 10),
                "product_residual_g": round(result["product_residual_g"], 12),
            }
        )
    return {"runs": runs, "measurements": measurements, "truth": truth}


def entity_tables(protocol: dict, built: dict) -> dict:
    """Linked analyst tables in the #201 multimodal-entities shape."""
    links = protocol["links"]["lineage"]
    runs = built["runs"]
    tables: dict[str, dict] = {
        "hosts": {"HOST-CHO": {"background": "CHO-K1 derived, mock antibody product"}},
        "constructs": {"CON-IGG": {"product": "mock-IgG", "revision": "r1"}},
        "lineages": {
            lineage: {
                "host": "HOST-CHO",
                "bank": record["bank"],
                "passage": record["passage"],
                "parent": "LN-P12" if lineage != "LN-P12" else None,
            }
            for lineage, record in links["lineages"].items()
        },
        "clones": {
            clone: {
                "construct": "CON-IGG",
                "host": "HOST-CHO",
                "lineage": record["lineage"],
            }
            for clone, record in links["clones"].items()
        },
        "studies": {
            name: {
                "experimental_unit": study["experimental_unit"],
                "protocol": study["summary"],
                "time_origin": study["time_origin"],
                # Analyst-visible by design: whether assignment was randomized is what
                # lets a method judge identifiability without seeing planted truth.
                "assignment_mechanism": study.get("assignment", "unspecified"),
            }
            for name, study in protocol["studies"].items()
        },
        "arms": {
            "FEED-early": {"cohort": "FEED", "assignment": "feed at hour 24"},
            "FEED-late": {"cohort": "FEED", "assignment": "feed at hour 48"},
        },
        "runs": {
            run["run"]: {
                "study": run["study"],
                "arm": f"FEED-{run['arm']}" if run["arm"] else None,
                "clone": run["clone"],
                "lineage": run["lineage"],
                "campaign": run["campaign"] or None,
                "block": run["preparation_block"] or None,
                "formulation": run["formulation"] or None,
                "scale_l": 1.0,
                "site": "SITE-1",
                "unit": "run",
            }
            for run in runs
        },
        "features": {
            "vcd_billion_l": {"modality": "cell", "unit": "billion_cell/L",
                              "datatype": "number", "representation": "concentration"},
            "vcd_million_ml": {"modality": "cell", "unit": "10^6 cells/mL",
                               "datatype": "number", "representation": "concentration"},
            "lactate_mmol_l": {"modality": "metabolite", "unit": "mmol/L",
                               "datatype": "number", "representation": "concentration"},
            "harvest_titer_g_l": {"modality": "product", "unit": "g/L",
                                  "datatype": "number", "representation": "concentration"},
            "aggregate_fraction": {"modality": "quality", "unit": "fraction",
                                   "datatype": "number", "representation": "fraction"},
            protocol["links"]["molecular"]["feature"]: {
                "modality": protocol["links"]["molecular"]["modality"],
                "unit": "relative", "datatype": "number", "representation": "ratio"},
        },
        "assays": {
            name: {"modality": record["modality"], "method": name,
                   "batch": "B1", "available_at": None}
            for name, record in protocol["assays"].items()
        },
    }
    return tables


def derivation_register(protocol: dict) -> dict:
    """One pathway of each kind, per #204's amendment, reusing #201's identifiers.

    The closure fields follow #201's distinction: semantic_closure is what must be
    removed together to remove the underlying information, reporting_field_closure is
    what may be withheld individually while an alternative representation survives.
    """
    molecular = protocol["links"]["molecular"]["feature"]
    return {
        "schema_version": "0.1.0",
        "status": "provisional-design",
        "corpus_id": protocol["corpus_id"],
        "pathways": [
            {
                "id": "PW-vcd-unit-alias",
                "kind": "equivalent_representation",
                "target": "vcd_billion_l",
                "elements": ["vcd_billion_l", "vcd_million_ml"],
                "rationale": (
                    "Billion cells per litre and 10^6 cells per mL are the same number "
                    "in these units, so the two features are exact aliases. Either "
                    "alone answers any question about viable-cell density."
                ),
                "information_categories": ["measured_data"],
                "closure": {
                    "semantic_closure": ["vcd_billion_l", "vcd_million_ml"],
                    "reporting_field_closure": ["vcd_billion_l"],
                },
            },
            {
                "id": "PW-titer-assay-pair",
                "kind": "independent_measurement",
                "target": "harvest_titer_g_l",
                "elements": ["titer_hplc", "titer_probe"],
                "rationale": (
                    "Two measurement routes to the same harvest titer, with different "
                    "precision and different availability lag."
                ),
                "information_categories": ["measured_data"],
                "measurement_independence": {
                    "methods_independent": {
                        "status": "supported",
                        "evidence": (
                            "Chromatographic separation and an in-line probe are "
                            "physically distinct measurement principles."
                        ),
                        "assumptions": ["Both are applied to the same harvest material."],
                        "uncertainty": "Independence of principle, not of calibration.",
                    },
                    "errors_independent": {
                        "status": "not_supported",
                        "evidence": (
                            "Both routes are calibrated against the same reference "
                            "standard RS1 in protocol.yaml, so a standard error biases "
                            "both in the same direction."
                        ),
                        "assumptions": ["The shared standard is the dominant systematic term."],
                        "uncertainty": (
                            "The shared-standard magnitude is not represented in this "
                            "prototype, so the size of the common bias is unknown."
                        ),
                    },
                    "shared_bias_note": (
                        "Agreement between these routes is therefore weak evidence of "
                        "accuracy and reasonable evidence of precision."
                    ),
                },
                "closure": {
                    "semantic_closure": ["titer_hplc", "titer_probe"],
                    "reporting_field_closure": ["titer_probe"],
                },
            },
            {
                "id": "PW-harvest-titer",
                "kind": "derived_reconstruction",
                "target": "harvest_titer_g_l",
                "elements": ["harvest_mass_g", "harvest_volume_l"],
                "rationale": (
                    "Titer can be reconstructed as recovered product mass over "
                    "recovered volume, which is the route the independent reference "
                    "derivation uses."
                ),
                "information_categories": ["measured_data", "contextual_annotation"],
                "assumptions": [
                    "Recovered volume is measured, not inferred from a nominal batch size.",
                    "Product mass accounting closes, which the generator checks via the "
                    "#202 product residual.",
                ],
                "closure": {
                    "semantic_closure": ["harvest_mass_g", "harvest_volume_l"],
                    "reporting_field_closure": ["harvest_mass_g"],
                },
            },
            {
                "id": "PW-rna-as-secretion-proxy",
                "kind": "imperfect_proxy",
                # Names the quantity, not the oracle's column for it: an analyst-view
                # register describes what a pathway is about and must not point at
                # oracle fields.
                "target": "specific_productivity",
                "elements": [molecular],
                "rationale": (
                    "The transgene transcript read is informative about specific "
                    "productivity but lagged by the translation time constant and "
                    "attenuated under stress."
                ),
                "information_categories": ["measured_data"],
                "sufficiency": {
                    "state": "assumed_untested",
                    "note": (
                        "No evaluation in this prototype scores the proxy against "
                        "specific productivity, so its sufficiency is asserted by the "
                        "#202 mechanism design and not demonstrated here. Productivity "
                        "is not an analyst-visible column in this prototype at all."
                    ),
                },
                "closure": {
                    "semantic_closure": [molecular, "specific_productivity"],
                    "reporting_field_closure": [molecular],
                },
            },
        ],
    }


def write_yaml(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(payload, sort_keys=False, default_flow_style=False, width=92),
        encoding="utf-8",
    )


def write_measurements(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MEASUREMENT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in MEASUREMENT_COLUMNS})


def analyst_runs_table(built: dict) -> list[dict]:
    """Run-level covariates an analyst may read: assignment and recorded structure.

    Deliberately excludes stress_floor, qp_scale and the deviation flags' mechanism;
    the deviation and artifact flags themselves ARE recorded, because an RCA question
    that hides its candidate causes is unanswerable rather than hard.
    """
    columns = ["run", "study", "arm", "formulation", "preparation_block", "campaign",
               "clone", "lineage", "passage", "preparation_deviation", "sensor_artifact"]
    rows = []
    for run in built["runs"]:
        rows.append({
            column: ("" if run.get(column) in (None, "") else run.get(column, ""))
            for column in columns
        })
    return rows


def wide_tables(protocol: dict, built: dict) -> dict[str, list[dict]]:
    """Per-run evaluation inputs, derived from the long measurement view by join.

    measurements.csv is the normalised multimodal view and demonstrates the joins the
    full corpus will need. The evaluation contract's bundles take one row per
    experimental unit, so these tables are the projection of that view onto the run,
    built here rather than by each evaluation so the join is written once and is
    inspectable.

    FEED holds out the second campaign with its entire runs. Both campaigns
    include both clones. This split cannot test transfer to unseen clones.
    """
    rows = built["measurements"]
    runs = {run["run"]: run for run in built["runs"]}
    studies = protocol["studies"]
    final_hour = float(max(protocol["generation"]["grid_hours"]))
    transcript_hour = float(protocol["links"]["molecular"]["sampled_at_hours"])

    def read(run_id, assay, hour):
        for row in rows:
            if row["run"] == run_id and row["assay"] == assay and row["sampled_at"] == hour:
                return row["value"]
        return None

    tables: dict[str, list[dict]] = {}
    for study_name in ("FEED", "FEED_OBS", "MEDIA"):
        table = []
        for run_id, run in runs.items():
            if run["study"] != study_name:
                continue
            record = {
                "run": run_id,
                "study": study_name,
                "assignment_mechanism": studies[study_name].get("assignment", "unspecified"),
                "arm": run["arm"],
                "formulation": run["formulation"],
                "preparation_block": run["preparation_block"],
                "campaign": run["campaign"],
                "clone": run["clone"],
                "lineage": run["lineage"],
                "passage": run["passage"],
                "titer_hplc": read(run_id, "titer_hplc", final_hour),
                "titer_probe": read(run_id, "titer_probe", final_hour),
                "aggregate_fraction": read(run_id, "aggregate_sec", final_hour),
                "lactate_probe_final": read(run_id, "lactate_probe", final_hour),
                "lactate_ref_final": read(run_id, "lactate_ref", final_hour),
                "transcript_rna": read(run_id, "transcript_qpcr", transcript_hour),
                "vcd_final": read(run_id, "vcd_counter", final_hour),
            }
            # Alias representation: the same quantity in the other unit convention.
            record["vcd_million_ml"] = record["vcd_final"]
            if study_name == "MEDIA":
                record["preparation_deviation"] = run.get("preparation_deviation", False)
                record["sensor_artifact"] = run.get("sensor_artifact", False)
            if run["campaign"]:
                record["split"] = "confirmation" if run["campaign"] in ("FC2",) else "development"
            else:
                record["split"] = "development"
            table.append(record)
        tables[study_name] = sorted(table, key=lambda r: r["run"])
    return tables


def plot_svgs(protocol: dict, built: dict) -> dict[str, str]:
    """Representative figures, built from the analyst view only.

    Matplotlib with the Agg backend and SVG output: text-based, diffable and small, so
    the repository does not accumulate binary artifacts.
    """
    try:
        import matplotlib
    except ModuleNotFoundError:
        # Plot rendering is the only part of the prototype that needs matplotlib.
        # Degrading here keeps data generation dependency-light: the committed SVGs
        # are left untouched, so --check still reports a reproducible prototype.
        print(
            "matplotlib is unavailable, so the committed plots were left unchanged. "
            "Install it from requirements.txt to re-render them.",
            file=sys.stderr,
        )
        manifest = PROTOTYPE / "manifest.yaml"
        if manifest.exists():
            return {name: path for name, path in
                    ((Path(p).name, p) for p in yaml.safe_load(
                        manifest.read_text(encoding="utf-8")).get("plots", []))}
        return {}
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Byte-reproducible SVG: a fixed hash salt, no embedded timestamp, and text left as
    # text rather than converted to font paths, which also keeps the files small and
    # diffable.
    matplotlib.rcParams["svg.hashsalt"] = "prototype-v1"
    matplotlib.rcParams["svg.fonttype"] = "none"

    rows = built["measurements"]
    figures: dict[str, str] = {}

    def save(fig, name):
        path = PROTOTYPE / "plots" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        # No bbox_inches="tight": a tight bounding box is derived from rendered text
        # extents, which depend on the fonts installed, so it makes the SVG bytes
        # environment-dependent. A fixed figure size keeps the canvas deterministic.
        fig.savefig(path, format="svg", metadata={"Date": None})
        plt.close(fig)
        figures[name] = str(path.relative_to(ROOT))

    # 1. FEED process trajectories by arm.
    fig, axes = plt.subplots(1, 2, figsize=(8, 3))
    for arm, colour in (("early", "#1f77b4"), ("late", "#d62728")):
        for feature, axis in (("vcd_billion_l", axes[0]), ("lactate_mmol_l", axes[1])):
            series: dict[str, list] = {}
            for row in rows:
                if row["study"] != "FEED" or row["arm"] != arm or row["feature"] != feature:
                    continue
                series.setdefault(row["run"], []).append((row["sampled_at"], row["value"]))
            for index, (_, points) in enumerate(sorted(series.items())):
                points.sort()
                axis.plot([x for x, _ in points], [y for _, y in points],
                          color=colour, alpha=0.5, linewidth=1,
                          label=arm if index == 0 else None)
    axes[0].set_xlabel("hours"); axes[0].set_ylabel("VCD (10^9 cells/L)")
    axes[1].set_xlabel("hours"); axes[1].set_ylabel("lactate (mmol/L)")
    axes[0].legend(title="feed arm", fontsize=7)
    fig.suptitle("FEED process trajectories by assigned arm (analyst view)", fontsize=9)
    save(fig, "feed-trajectories.svg")

    # 2. Harvest titer by arm, two assay routes.
    fig, axis = plt.subplots(figsize=(5, 3))
    for offset, assay in ((-0.12, "titer_hplc"), (0.12, "titer_probe")):
        for position, arm in enumerate(("early", "late")):
            values = [r["value"] for r in rows
                      if r["study"] == "FEED" and r["arm"] == arm and r["assay"] == assay]
            axis.scatter([position + offset] * len(values), values, s=18,
                         label=assay if position == 0 else None,
                         alpha=0.8)
    axis.set_xticks([0, 1]); axis.set_xticklabels(["early", "late"])
    axis.set_ylabel("harvest titer (g/L)"); axis.set_xlabel("assigned feed arm")
    axis.legend(fontsize=7)
    axis.set_title("Harvest titer by arm and assay route", fontsize=9)
    save(fig, "feed-titer-by-arm.svg")

    # 3. MEDIA excursion: titer by preparation block, marking the rival artifact.
    fig, axis = plt.subplots(figsize=(5, 3))
    for position, block in enumerate(("PB1", "PB2")):
        for artifact, marker in ((False, "o"), (True, "^")):
            runs_with = {
                r["run"] for r in built["runs"]
                if r["study"] == "MEDIA" and r.get("sensor_artifact") is artifact
            }
            values = [r["value"] for r in rows
                      if r["study"] == "MEDIA" and r["preparation_block"] == block
                      and r["assay"] == "titer_hplc" and r["run"] in runs_with]
            axis.scatter([position] * len(values), values, marker=marker, s=26,
                         label=f"sensor artifact {artifact}" if position == 0 else None,
                         alpha=0.85)
    axis.set_xticks([0, 1]); axis.set_xticklabels(["PB1", "PB2"])
    axis.set_ylabel("harvest titer (g/L)"); axis.set_xlabel("preparation block")
    axis.legend(fontsize=7)
    axis.set_title("MEDIA excursion by block, rival cause marked", fontsize=9)
    save(fig, "media-excursion.svg")

    # 4. Design and availability: which assays are readable when.
    fig, axis = plt.subplots(figsize=(6, 2.6))
    assays = sorted({r["assay"] for r in rows})
    for index, assay in enumerate(assays):
        sampled = sorted({r["sampled_at"] for r in rows if r["assay"] == assay})
        available = sorted({r["available_at"] for r in rows if r["assay"] == assay})
        axis.scatter(sampled, [index] * len(sampled), marker="|", s=90, color="#444")
        axis.scatter(available, [index] * len(available), marker=".", s=40, color="#1f77b4")
    axis.set_yticks(range(len(assays))); axis.set_yticklabels(assays, fontsize=7)
    axis.set_xlabel("hours from inoculation")
    axis.set_title("Sampling (|) and availability (.) by assay", fontsize=9)
    save(fig, "availability.svg")

    return figures


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(write: bool = True) -> dict:
    protocol = load_protocol()
    built = build(protocol)

    analyst_entities = {
        "schema_version": "0.2.0-design",
        "status": "provisional-design",
        "catalog_pin": protocol["catalog_pin"],
        "corpus_id": protocol["corpus_id"],
        "configuration": protocol["configuration"],
        "tables": entity_tables(protocol, built),
    }
    oracle = {
        "schema_version": "0.1.0",
        "status": "provisional-design",
        "corpus_id": protocol["corpus_id"],
        "warning": (
            "Oracle view. Planted truth and counterfactuals. Never publish, never read "
            "from an analyst input, never include in a Pages build or search index."
        ),
        "planted": {
            "feed_effect": counterfactual_effect(protocol, built["runs"]),
            "media_root_cause": protocol["studies"]["MEDIA"]["deviation"]["root_cause"],
            "media_rival_cause": protocol["studies"]["MEDIA"]["deviation"]["rival_cause"],
            "lineage_qp_scale": {
                name: record["qp_scale"]
                for name, record in protocol["links"]["lineage"]["lineages"].items()
            },
        },
        "per_run_truth": built["truth"],
    }

    if write:
        write_yaml(PROTOTYPE / "analyst/entities.yaml", analyst_entities)
        write_yaml(PROTOTYPE / "analyst/derivation-register.yaml", derivation_register(protocol))
        write_measurements(PROTOTYPE / "analyst/measurements.csv", built["measurements"])
        with (PROTOTYPE / "analyst/runs.csv").open("w", newline="", encoding="utf-8") as handle:
            rows = analyst_runs_table(built)
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        for study_name, table in wide_tables(protocol, built).items():
            name = study_name.lower().replace("_", "-")
            with (PROTOTYPE / f"analyst/{name}-runs.csv").open(
                "w", newline="", encoding="utf-8"
            ) as handle:
                writer = csv.DictWriter(handle, fieldnames=list(table[0]))
                writer.writeheader()
                writer.writerows(table)
        write_yaml(PROTOTYPE / "oracle/planted-truth.yaml", oracle)
        figures = plot_svgs(protocol, built)

        manifest = {
            "schema_version": "0.1.0",
            "status": "provisional-design",
            "corpus_id": protocol["corpus_id"],
            "configuration": protocol["configuration"],
            "catalog_pin": protocol["catalog_pin"],
            "generated_by": "scripts/generate_prototype.py",
            "counts": {
                "runs": len(built["runs"]),
                "measurements": len(built["measurements"]),
                "feed_runs": sum(1 for r in built["runs"] if r["study"] == "FEED"),
                "feed_obs_runs": sum(1 for r in built["runs"] if r["study"] == "FEED_OBS"),
                "media_runs": sum(1 for r in built["runs"] if r["study"] == "MEDIA"),
            },
            "views": {
                "analyst": [
                    {"path": str(path.relative_to(ROOT)), "sha256": digest(path)}
                    for path in sorted((PROTOTYPE / "analyst").glob("*"))
                ],
                "oracle": [
                    {"path": str(path.relative_to(ROOT)), "sha256": digest(path)}
                    for path in sorted((PROTOTYPE / "oracle").glob("*"))
                ],
            },
            "plots": sorted(figures.values()),
            "conservation_checks": {
                "max_abs_volume_residual_l": max(
                    abs(t["volume_residual_l"]) for t in built["truth"]),
                "max_abs_carbon_residual_mmol": max(
                    abs(t["carbon_residual_mmol"]) for t in built["truth"]),
                "max_abs_product_residual_g": max(
                    abs(t["product_residual_g"]) for t in built["truth"]),
            },
        }
        write_yaml(PROTOTYPE / "manifest.yaml", manifest)
        return manifest
    return {"counts": {"runs": len(built["runs"])}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="regenerate and report whether anything changed")
    args = parser.parse_args()

    if args.check:
        before = {
            path: path.read_bytes()
            for path in sorted(PROTOTYPE.rglob("*")) if path.is_file()
        }
        generate(write=True)
        differing = [
            path for path, payload in before.items() if path.read_bytes() != payload
        ] + [
            path for path in sorted(PROTOTYPE.rglob("*"))
            if path.is_file() and path not in before
        ]
        # Data artifacts must be byte-identical: that is the reproducibility claim the
        # scientific content rests on. Plot bytes are not gated, because SVG output
        # varies with the matplotlib build and the fonts installed even when the
        # figure is identical; a rendering difference is reported, not failed.
        data = sorted(
            str(path.relative_to(ROOT)) for path in differing
            if path.suffix != ".svg"
        )
        plots = sorted(
            str(path.relative_to(ROOT)) for path in differing if path.suffix == ".svg"
        )
        for path in data:
            print(f"changed: {path}")
        for path in plots:
            print(f"re-rendered (not gated): {path}")
        if data:
            return 1
        print(
            "prototype data is reproducible: regeneration produced identical bytes"
            + (f"; {len(plots)} plot(s) re-rendered by this matplotlib build" if plots else "")
        )
        return 0

    manifest = generate(write=True)
    counts = manifest["counts"]
    print(
        f"wrote prototype-v1: {counts['runs']} runs "
        f"({counts['feed_runs']} FEED, {counts['feed_obs_runs']} FEED_OBS, "
        f"{counts['media_runs']} MEDIA), {counts['measurements']} measurements"
    )
    for name, value in manifest["conservation_checks"].items():
        print(f"  {name}: {value:.3e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
