"""Measured-series projection for the opt-in offline #207 inspection."""
from collections import defaultdict
from statistics import mean

from generate_lineage import build, load_config


def build_lineage_preview():
    config = load_config()
    analyst, _, partitions, _ = build(
        config, "fixture", seed=config["preview_seed"], include_reference=False,
    )
    tables = analyst["tables"]
    # One showcase founder. Only this independently seeded train cluster
    # contributes values, with no held-out labels or plan parameters.
    founder = next(row["founder"] for row in partitions.values() if row["founder_split"] == "train")
    selected = {run: row for run, row in partitions.items() if row["founder"] == founder}
    names = {clone: index for index, clone in enumerate(sorted({r["clone"] for r in selected.values()}), 1)}
    grouped = defaultdict(list)
    continuous = {
        "bulk-copy-number": "dosage", "expression-capacity": "expression",
        "specific-productivity": "productivity",
    }
    counts = defaultdict(dict)
    for measurement in tables["measurements"].values():
        assay_id, feature, value = (measurement[k] for k in ("assay", "feature", "value"))
        assay = tables["assays"][assay_id]
        sample = tables["samples"][tables["aliquots"][assay["aliquot"]]["sample"]]
        run = sample["run"]
        if run not in selected:
            continue
        row = selected[run]
        series = (names[row["clone"]], row["passage"])
        if feature in continuous:
            grouped[continuous[feature], *series].append(value)
        elif feature in ("genotype-low-dosage", "genotype-cells"):
            counts[run][feature] = value
    for run, tally in counts.items():
        row = selected[run]
        grouped["composition", names[row["clone"]], row["passage"]].append(
            tally["genotype-low-dosage"] / tally["genotype-cells"],
        )
    plots = {}
    for variable in ("dosage", "composition", "expression", "productivity"):
        plots[variable] = [
            [[passage, round(mean(grouped[variable, clone, passage]), 5)] for passage in config["passages"]]
            for clone in names.values()
        ]
    return {"nested_runs": config["profiles"]["fixture"]["runs_per_passage"], "plots": plots}
