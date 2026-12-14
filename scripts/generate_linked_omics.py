#!/usr/bin/env python3
"""Generate a linked omics development cohort and bounded review summary."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import resource
import time
from types import SimpleNamespace

import numpy as np
import yaml

try:
    from .linked_omics import (
        BELOW_LIMIT, METHODS, MODALITIES, NOT_MEASURED, OBSERVED, UNITS,
        LineageInput, ObservationModel, SampleInput, core_samples, feature_axes, rng_for,
    )
    from .validate_multimodal_entities import assay_sample, validate_entities, validate_register
except ImportError:  # Direct script invocation
    from linked_omics import (
        BELOW_LIMIT, METHODS, MODALITIES, NOT_MEASURED, OBSERVED, UNITS,
        LineageInput, ObservationModel, SampleInput, core_samples, feature_axes, rng_for,
    )
    from validate_multimodal_entities import assay_sample, validate_entities, validate_register


ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "benchmarks/synthetic/entity-design"
CONFIG = ROOT / "benchmarks/synthetic/linked-omics/config.yaml"
STATE_NAMES = ("observed", "below_limit", "not_measured")


@dataclass(frozen=True)
class ExecutedEvent:
    id: str
    hour: float
    kind: str
    volume_l: float | None = None


@dataclass(frozen=True)
class RunInput:
    id: str
    campaign: str
    arm: str
    lineage: LineageInput
    samples: tuple[SampleInput, ...]
    harvest_hour: float
    volume_l: float
    product_g: float
    passage: int = 3
    harvest_event: str | None = None
    events: tuple[ExecutedEvent, ...] = ()
    initial_volume_l: float | None = None
    terminal_viability: float | None = None

    @classmethod
    def from_core(cls, run_id, campaign, arm, lineage, trajectory, *, passage, sample_hours=None):
        harvest = trajectory.harvest
        events = tuple(ExecutedEvent(row.event.event_id, row.event.hour, row.event.kind,
                                     row.event.volume_l or None)
                       for row in trajectory.events if row.event.kind != "harvest")
        samples = core_samples(trajectory)
        if sample_hours is not None:
            samples = tuple(row for row in samples if row.hour in sample_hours)
            if tuple(row.hour for row in samples) != tuple(sample_hours):
                raise ValueError(f"#205 run missing the configured omics sample hours: {run_id}")
        terminal = harvest.transfer
        total = terminal.viable_billion + terminal.dead_billion
        return cls(run_id, campaign, arm, lineage, samples,
                   harvest.event.hour, harvest.transfer.volume_l, harvest.transfer.product_g,
                   passage, harvest.event.event_id, events, trajectory.points[0].inventory.volume_l,
                   terminal.viable_billion / total if total else None)


def fixture(config, profile):
    """Exercise the join and observation contract with illustrative driver histories."""
    for campaign in range(profile["campaigns"]):
        campaign_id = f"C{campaign:03}"
        for founder in range(profile["founders_per_campaign"]):
            key = f"{campaign_id}-{founder:03}"
            rng = rng_for(config["seed"], "lineage fixture", key)
            lineage = LineageInput(f"F-{key}", f"CL-{key}", f"L-{key}",
                                   float(rng.uniform(0.5, 6)), float(rng.lognormal(0, 0.35)))
            for arm in ("A", "B"):
                # Same lineage in both arms. The process perturbation begins after the first draw.
                run_id = f"R-{key}-{arm}"
                driver = rng_for(config["seed"], "process fixture", run_id)
                offset = driver.normal(0, 0.04)
                samples = []
                for index, hour in enumerate(config["sample_hours"]):
                    contrast = (index > 0 and arm == "B") * 0.55
                    stress = float(np.clip(0.13 + index * 0.11 + contrast + offset, 0, 1))
                    samples.append(SampleInput(f"E-{run_id}-{index}", hour,
                                               4 - stress * 3.7, 0.3 + stress * 5, stress))
                volume = float(driver.uniform(0.92, 1.12))
                titer = (0.1 + 0.6 * lineage.copy_number / (2 + lineage.copy_number)
                         * lineage.expression_efficiency) * math.exp(-samples[-1].stress + driver.normal(0, 0.12))
                yield RunInput(run_id, campaign_id, arm, lineage, tuple(samples),
                               config["harvest_hour"], volume, titer * volume,
                               events=(ExecutedEvent(f"EX-{run_id}", 36, "context-shift" if arm == "B" else "sham"),))



def read_core_bundle(directory, config):
    """Adapt controlled #205 trajectory artifacts without exposing the source bundle."""
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if (manifest["kind"] != "core-tranche-review" or manifest["version"] != "0.1.0"
            or manifest["design_revision"] != config["design_revision"]):
        raise ValueError("Incompatible #205 fixture manifest")
    artifacts = {}
    digests = {}
    for name in ("analyst/entities.json", "oracle/trajectories.json"):
        body = (directory / name).read_bytes()
        digests[name] = sha256(body).hexdigest()
        if digests[name] != manifest["artifacts"][name]["sha256"]:
            raise ValueError(f"#205 artifact digest mismatch: {name}")
        artifacts[name] = json.loads(body)
    upstream = artifacts["analyst/entities.json"]["tables"]
    generated = artifacts["oracle/trajectories.json"]
    if set(upstream["runs"]) != set(generated):
        raise ValueError("#205 controlled and analyst run axes disagree")

    def records(value):
        if isinstance(value, dict):
            return SimpleNamespace(**{key: records(child) for key, child in value.items()})
        if isinstance(value, list):
            return [records(child) for child in value]
        return value

    runs = []
    for run_id, source in upstream["runs"].items():
        trajectory = records({key: generated[run_id][key] for key in ("events", "points")})
        trajectory.harvest = trajectory.events[-1]
        # Core review vessels share a placeholder clone. Use campaign-local mock
        # lineages here until #207 supplies the simulated state at inoculation.
        campaign = source["campaign"]
        key = sha256(campaign.encode()).hexdigest()[:12]
        rand = rng_for(config["seed"], "core bridge lineage fixture", campaign)
        lineage = LineageInput(f"F-{key}", f"CL-{key}", f"L-{key}",
                               float(rand.uniform(0.5, 6)), float(rand.lognormal(0, 0.35)))
        runs.append(RunInput.from_core(run_id, campaign, source["arm"], lineage, trajectory, passage=3,
                                       sample_hours=config["sample_hours"]))
    return runs, {
        "process": "#205", "source_revision": manifest["source_revision"],
        "source_sha256": digests, "process_regime": manifest["regime"], "lineage": "fixture",
    }


def partitions(runs, founder_splits=None):
    """Split whole campaigns and reject any cross-partition founder or clone."""
    campaigns = sorted({run.campaign for run in runs})
    if len(campaigns) < 3:
        raise ValueError("Three or more campaigns are required")
    campaign_split = {key: ("train", "validation", "test")[index % 3]
                      for index, key in enumerate(campaigns)}
    if founder_splits is not None:
        if (set(founder_splits) != {run.lineage.founder for run in runs}
                or set(founder_splits.values()) != {"train", "validation", "test"}):
            raise ValueError("Incomplete upstream founder splits")
    membership = {}
    result = {}
    for run in runs:
        split = (founder_splits[run.lineage.founder] if founder_splits is not None
                 else campaign_split[run.campaign])
        result[run.id] = split
        for group in (("campaign", run.campaign), ("founder", run.lineage.founder),
                      ("clone", run.lineage.clone), ("lineage", run.lineage.lineage)):
            if membership.setdefault(group, split) != split:
                raise ValueError(f"Related lineage crosses split: {group}")
    return result


def output_json(path, doc):
    path.write_text(json.dumps(doc, sort_keys=True, allow_nan=False, indent=2) + "\n")


def linkage(runs, axes, config, dictionary, register, lineage_tables):
    tables = {name: {} for name in dictionary["tables"]}
    doc = {key: register[key] for key in ("schema_version", "catalog_pin")}
    doc.update(status="provisional-design", corpus_id="linked-omics", configuration="linked-omics",
               tables=tables)
    tables["studies"]["OMICS"] = dict(protocol="linked-omics", time_origin="inoculation",
                                     experimental_unit="vessel")
    tables["cohorts"]["CO-OMICS"] = dict(study="OMICS", label="Linked bulk omics time course")
    if lineage_tables is None:
        tables["hosts"]["HOST"] = dict(background="abstract-mammalian")
        tables["constructs"]["CONSTRUCT"] = dict(product="mock-product", revision="abstract")
    else:
        for name in ("hosts", "constructs", "clones", "lineages"):
            tables[name] = lineage_tables[name]
    for arm in sorted({run.arm for run in runs}):
        tables["arms"][arm] = dict(cohort="CO-OMICS", assignment=f"schedule-{arm}")
    for name, axis in axes.items():
        for key in axis:
            unit = "mmol/L" if key in ("lactate", "glucose") else UNITS[name]
            tables["features"][key] = dict(modality=name, unit=unit,
                                           datatype="integer" if name == "rna" else "number",
                                           representation="native")
    for key, (unit, representation, modality) in {
        "titer": ("g/L", "concentration", "product"),
        "product-mass": ("g", "fraction_mass", "product"),
    }.items():
        tables["features"][key] = dict(modality=modality, unit=unit, datatype="number",
                                       representation=representation)
    for run in runs:
        state = run.lineage
        if lineage_tables is None:
            tables["lineages"][state.founder] = dict(host="HOST", parent=None, passage=0, bank="founder")
            tables["lineages"][state.lineage] = dict(host="HOST", parent=state.founder,
                                                     passage=run.passage, bank="working")
            tables["clones"][state.clone] = dict(host="HOST", construct="CONSTRUCT", lineage=state.founder)
        tables["runs"][run.id] = dict(arm=run.arm, clone=state.clone, lineage=state.lineage,
                                     site="site-one", campaign=run.campaign, block=state.founder,
                                     unit=run.id, scale_l=run.initial_volume_l or run.volume_l)
        for sample in run.samples:
            tables["events"][sample.event_id] = dict(run=run.id, kind="sample", phase="executed",
                                                     at=sample.hour, available_at=sample.hour, volume_l=None)
        for event in run.events:
            tables["events"][event.id] = dict(run=run.id, kind=event.kind, phase="executed",
                                              at=event.hour, available_at=event.hour, volume_l=event.volume_l)
        harvest_records(tables, run, config)
    return doc


def harvest_records(tables, run, config):
    event, sample, aliquot, assay, harvest = (f"{prefix}-{run.id}" for prefix in ("EH", "SH", "QH", "AH", "H"))
    event = run.harvest_event or event
    tables["events"][event] = dict(run=run.id, kind="harvest", phase="executed", at=run.harvest_hour,
                                   available_at=run.harvest_hour, volume_l=run.volume_l)
    tables["samples"][sample] = dict(run=run.id, event=event, compartment="harvest",
                                     sampled_at=run.harvest_hour)
    tables["aliquots"][aliquot] = dict(sample=sample, preparation="clarified")
    tables["harvests"][harvest] = dict(sample=sample, fraction="one", recovered_l=run.volume_l)
    tables["reporting"][f"P-{run.id}"] = dict(run=run.id, interval="harvest",
                                              stream_model="homogeneous-fraction",
                                              loss_model="matched-recovery")
    for feature, truth in (("titer", run.product_g / run.volume_l), ("product-mass", run.product_g)):
        # Both channels share the declared calibration factor for the same fraction.
        # Resolve each through its own method and outcome row.
        gain = rng_for(config["seed"], "harvest calibration", run.id).lognormal(0, 0.03)
        channel = f"{assay}-{feature}"
        tables["assays"][channel] = dict(aliquot=aliquot, modality="product", method=feature, batch="H-batch",
                                         available_at=run.harvest_hour + 12)
        tables["measurements"][channel] = dict(assay=channel, feature=feature, value=float(gain * truth),
                                               limit=None, state="observed")
        tables["outcomes"][channel] = dict(harvest=harvest, measurement=channel)


def registered_titer(tables, cutoff):
    """Check the matched-fraction identity using released mass, clock and volume."""
    estimates = {}
    for row in tables["outcomes"].values():
        measurement = tables["measurements"][row["measurement"]]
        if measurement["feature"] != "product-mass" or measurement["state"] != "observed":
            continue
        reporting_hour = tables["assays"][measurement["assay"]]["available_at"]
        if reporting_hour <= cutoff:
            fraction = tables["harvests"][row["harvest"]]
            sample = tables["samples"][fraction["sample"]]
            if assay_sample(tables, measurement["assay"]) != fraction["sample"]:
                raise ValueError("Mass assay and recovery volume describe different samples")
            conventions = [row for row in tables["reporting"].values()
                           if row["run"] == sample["run"] and row["interval"] == "harvest"]
            if len(conventions) != 1 or (conventions[0]["stream_model"], conventions[0]["loss_model"]) != (
                    "homogeneous-fraction", "matched-recovery"):
                continue
            event = tables["events"][sample["event"]]
            if max(event["available_at"], event["at"], sample["sampled_at"]) > cutoff:
                continue
            if sample["run"] in estimates or not fraction["recovered_l"] > 0:
                raise ValueError("Expected a unique positive-volume harvest per run")
            estimates[sample["run"]] = measurement["value"] / fraction["recovered_l"]
    return estimates


def populate(doc, runs, model, config):
    tables = doc["tables"]
    matrices = {name: [] for name in MODALITIES}
    depths = {}
    for run in runs:
        batch = "B-" + run.campaign
        for sample, observations in model.observe(run.id, run.lineage, run.samples, batch):
            sample_id = f"S-{sample.event_id}"
            tables["samples"][sample_id] = dict(run=run.id, event=sample.event_id,
                                               compartment="broth", sampled_at=sample.hour)
            for name, (values, state, limits, depth) in observations.items():
                assay_id = f"{name}-{sample_id}"
                aliquot = f"Q-{assay_id}"
                tables["aliquots"][aliquot] = dict(sample=sample_id, preparation=(
                    "supernatant" if name == "metabolite" else "cell-pellet"))
                tables["assays"][assay_id] = dict(aliquot=aliquot, modality=name, method=METHODS[name],
                                                 batch=batch, available_at=(
                                                     sample.hour + config["release_delay_hours"][name]))
                if name == "protein" and rng_for(config["seed"], "assay availability", assay_id).random() < 0.08:
                    values.fill(0)
                    limits.fill(0)
                    state.fill(NOT_MEASURED)
                matrices[name].append((assay_id, values, state, limits))
                if depth is not None:
                    depths[assay_id] = depth
    return matrices, depths


def summary(doc, matrices, depths, split):
    """Only descriptive aggregates from the training partition enter the Explorer."""
    tables = doc["tables"]
    samples = tables["samples"]
    panels, sentinels, paired, histories = {}, defaultdict(dict), Counter(), defaultdict(list)
    training_runs = {run for run in split if split[run] == "train"}
    for name, rows in matrices.items():
        selected = [row for row in rows if samples[assay_sample(tables, row[0])]["run"] in training_runs]
        _, values, states, _ = zip(*selected)
        values, states = np.stack(values), np.stack(states)
        counts = np.bincount(states.ravel(), minlength=len(STATE_NAMES))
        groups = {"mmol/L": slice(0, 2), UNITS[name]: slice(2, None)} if name == "metabolite" else {
            UNITS[name]: slice(None)}
        quantiles = {}
        for unit, columns in groups.items():
            finite = values[:, columns][states[:, columns] == OBSERVED]
            quantiles[unit] = np.round(np.quantile(finite, [0.05, 0.5, 0.95]), 4).tolist() if finite.size else None
        panels[name] = dict(shape=list(values.shape), states=dict(zip(STATE_NAMES, map(int, counts))),
                            quantiles=quantiles)
        idx = 0 if name == "metabolite" else 1
        for assay_id, values, state, _ in selected:
            sample_id = assay_sample(tables, assay_id)
            sample = samples[sample_id]
            if np.any(state == OBSERVED):
                paired[sample_id] += 1
            if state[idx] == OBSERVED:
                value = float(values[idx]) / depths.get(assay_id, 1)
                sentinels[sample_id][name] = value
                arm = tables["runs"][sample["run"]]["arm"]
                histories[name, arm, sample["sampled_at"]].append(value)
            if state[2] == OBSERVED:
                sentinels[sample_id][f"{name}-null"] = float(values[2]) / depths.get(assay_id, 1)
    correlations = {}
    for left, right in (("rna", "protein"), ("rna", "metabolite"), ("protein", "metabolite"),
                        ("rna-null", "metabolite")):
        complete = [(row[left], row[right]) for row in sentinels.values() if left in row and right in row]
        r = None
        if len(complete) >= 3 and np.all(np.std(complete, axis=0) > 0):
            r = round(float(np.corrcoef(np.array(complete).T)[0, 1]), 4)
        correlations[f"{left}/{right}"] = dict(n=len(complete), pearson_r=r)
    series = defaultdict(list)
    for (name, arm, hour), values in sorted(histories.items()):
        series[name, arm].append([hour, round(float(np.median(values)), 4), len(values)])
    return dict(version="0.1.0", scope="development-fixture", runs=len(training_runs),
                complete_triplets=sum(n == 3 for n in paired.values()), matrices=panels,
                correlations=correlations,
                trajectories=[dict(modality=name, arm=arm, points=points)
                              for (name, arm), points in series.items()])


def generate(config, profile, runs, destination, *, provenance, lineage_tables=None,
             founder_splits=None, started=None):
    if started is None:
        started = time.perf_counter()
    budget = yaml.safe_load((DESIGN / "budget.yaml").read_bytes())
    limits, caps = budget["workload"], budget["caps"]
    sizes = profile["features"]
    if set(sizes) != set(MODALITIES) or any(
            type(n) is not int or not 3 <= n <= limits["max_features_per_assay"] for n in sizes.values()):
        raise ValueError("Invalid molecular feature budget")
    runs = sorted(runs, key=lambda run: run.id)
    if not 0 < len(runs) == len({run.id for run in runs}) <= limits["max_runs"]:
        raise ValueError("Invalid run count or duplicate run ID")
    if any(not 0 < len(run.samples) * len(sizes) <= limits["max_molecular_assays_per_run"]
           or run.samples[-1].hour >= run.harvest_hour for run in runs):
        raise ValueError("Invalid sampling schedule or assay budget")
    if any(delay < 0 for delay in config["release_delay_hours"].values()):
        raise ValueError("Assay release delay is negative")
    event_ids = []
    for run in runs:
        run_events = {event.id for event in run.events}
        sampling = {sample.event_id for sample in run.samples}
        if len(run_events) != len(run.events) or len(sampling) != len(run.samples):
            raise ValueError("Duplicate event identifier in run")
        event_ids.extend(run_events | sampling)
        event_ids.append(run.harvest_event or f"EH-{run.id}")
    if len(event_ids) != len(set(event_ids)):
        raise ValueError("Event identifiers must be globally unique")
    if lineage_tables is not None and founder_splits is None:
        raise ValueError("Linked lineage tables require their founder splits")
    split = partitions(runs, founder_splits)
    dictionary = yaml.safe_load((DESIGN / "dictionary.yaml").read_bytes())
    register = yaml.safe_load((DESIGN / "derivation-register.yaml").read_bytes())
    register["corpus_id"] = "linked-omics"
    register["pathways"] = [row for row in register["pathways"] if row["id"] in {
        "PW-harvest-titer", "PW-rna-as-secretion-proxy"}]
    axes = feature_axes(sizes)
    doc = linkage(runs, axes, config, dictionary, register, lineage_tables)
    matrices, depths = populate(doc, runs, ObservationModel(config["seed"], axes), config)
    for errors in (validate_entities(doc, dictionary), validate_register(register, doc, dictionary)):
        if errors:
            raise ValueError("; ".join(errors))
    destination.mkdir(parents=True, exist_ok=False)
    analyst = destination / "analyst"
    controlled = destination / "controlled"
    analyst.mkdir()
    controlled.mkdir()
    output_json(analyst / "entities.json", doc)
    output_json(analyst / "rna-offsets.json", depths)
    output_json(analyst / "derivation-register.json", register)
    output_json(controlled / "partitions.json", split)
    reported_titer = {run.id: doc["tables"]["measurements"][f"AH-{run.id}-titer"]["value"] for run in runs}
    readback = registered_titer(doc["tables"], math.inf)
    if readback.keys() != reported_titer.keys() or any(
            not math.isclose(readback[run], value, rel_tol=1e-12, abs_tol=1e-14)
            for run, value in reported_titer.items()):
        raise ValueError("Titer reconstruction differs from the matched report")
    output_json(controlled / "pathway-audit.json", {
        "PW-harvest-titer": {
            "kind": "mathematical_consistency_check",
            "shares_generating_equations": True,
            "matched_fractions": len(readback),
            "max_absolute_error_g_l": max(abs(readback[key] - value) for key, value in reported_titer.items()),
            "reconstruction_basis": "matched reported fraction with common calibration",
        },
        "PW-rna-as-secretion-proxy": {"sufficiency": "assumed_untested"},
    })
    output_json(controlled / "harvest-reference.json", {
        run.id: dict(titer_g_l=run.product_g / run.volume_l, founder=run.lineage.founder,
                     clone=run.lineage.clone, campaign=run.campaign) for run in runs})
    index = {}
    inflated = 0
    largest_shard = 0
    for name, rows in matrices.items():
        index[name] = dict(feature_ids=axes[name], shape=[len(rows), len(axes[name])], shards=[])
        for start in range(0, len(rows), 128):
            assays, values, states, detection = zip(*rows[start:start + 128])
            arrays = dict(values=np.stack(values), states=np.stack(states), limits=np.stack(detection))
            filename = f"{name}-{start // 128:04}.npz"
            np.savez_compressed(analyst / filename, **arrays)
            largest_shard = max(largest_shard, (analyst / filename).stat().st_size)
            inflated += sum(array.nbytes for array in arrays.values())
            index[name]["shards"].append(dict(file=filename, assay_ids=assays))
    output_json(analyst / "matrix-index.json", dict(schema_version="0.1.0", states=STATE_NAMES,
                                                   blocks=index))
    summary_path = destination / "explorer-summary.json"
    projection = summary(doc, matrices, depths, split)
    if provenance.get("process") == "#205":
        projection.update(scope="core-linked-fixture", process_revision=provenance["source_revision"])
    if provenance.get("lineage") == "#207":
        projection.update(scope="core-lineage-linked-fixture", lineage_revision=provenance["lineage_revision"])
    output_json(summary_path, projection)
    fingerprints = {str(path.relative_to(destination)): sha256(path.read_bytes()).hexdigest()
                    for path in sorted(destination.glob("*/*"))}
    manifest = dict(schema_version="0.1.0", design_revision=config["design_revision"],
                    seed=config["seed"], provenance=provenance, numpy=np.__version__,
                    runs=len(runs), splits=dict(Counter(split.values())), sha256=fingerprints,
                    shapes={name: panel["shape"] for name, panel in index.items()})
    if provenance.get("process") == "#205":
        viability = [run.terminal_viability for run in runs if run.terminal_viability is not None]
        manifest["applicability"] = {
            "regime": provenance["process_regime"],
            "terminal_viability_fraction_range": [min(viability), max(viability)] if viability else None,
            "terminal_viability_count": len(viability),
            "scope": "Recorded molecular associations and assay availability under substrate limitation",
            "excluded": ["healthy fed-batch extrapolation", "schedule efficacy", "causal mediation"],
        }
    output_json(destination / "manifest.json", manifest)
    sizes = {name: sum(p.stat().st_size for p in folder.iterdir()) for name, folder in (
        ("analyst", analyst), ("controlled", controlled))}
    linkage_bytes = sum(p.stat().st_size for p in analyst.glob("*.json"))
    measured = dict(max_analyst_compressed_bytes=sizes["analyst"],
                    max_oracle_compressed_bytes=sizes["controlled"],
                    max_inflated_analyst_bytes=inflated + linkage_bytes,
                    max_local_disk_bytes=sum(p.stat().st_size for p in destination.rglob("*") if p.is_file()),
                    max_shard_bytes=largest_shard,
                    max_wall_seconds=round(time.perf_counter() - started, 4),
                    max_cpu_threads=1, max_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                    max_public_projection_bytes=summary_path.stat().st_size)
    report = dict(measured=measured, caps={key: caps[key] for key in measured},
                  linkage_bytes=linkage_bytes, shapes=manifest["shapes"])
    output_json(destination / "resource-report.json", report)
    if (any(value > caps[key] for key, value in measured.items())
            or linkage_bytes > limits["max_linkage_index_and_manifest_bytes"]):
        raise ValueError("#201 budget exceeded")
    return report


def main():
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--profile", choices=["fixture", "scale"], default="fixture")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--core-bundle", type=Path, help="Generated #205 expanded fixture directory")
    args = parser.parse_args()
    source = args.config.read_bytes()
    config = yaml.safe_load(source)
    profile = config["profiles"][args.profile]
    runs, upstream = (read_core_bundle(args.core_bundle, config) if args.core_bundle else
                      (fixture(config, profile), dict(process="fixture", lineage="fixture")))
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        report = generate(config, profile, runs, args.output,
                          provenance=dict(**upstream, profile=args.profile,
                                          config_sha256=sha256(source).hexdigest(),
                                          generator_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                                          model_sha256=sha256(Path(__file__).with_name("linked_omics.py").read_bytes()).hexdigest()),
                          started=started)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
