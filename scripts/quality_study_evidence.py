"""Controlled reference summaries and review plots for the #209 fixture."""
from __future__ import annotations

from collections import Counter, defaultdict
from math import sqrt
from statistics import mean, stdev

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "quality-rca-transfer"
import matplotlib.pyplot as plt

from scripts.quality_study_inputs import project


def save_plot(fig, path):
    fig.savefig(path, metadata={"Date": None})
    clean = "\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())
    path.write_text(clean + "\n", encoding="utf-8")
    plt.close(fig)


def estimate(values):
    """Descriptive independent-unit mean and standard error."""
    return dict(n=len(values), mean=mean(values) if values else None,
                standard_error=stdev(values) / sqrt(len(values)) if len(values) > 1 else None)


def control_replay():
    # Reuse the accepted evidence projection and attack checks unchanged.
    from scripts.audit_walkthrough_controls import forecast, load_contracts, rca

    doc = load_contracts()["templates.yaml"]
    bindings = {b["id"]: b for b in doc["bindings"]}
    templates = {t["id"]: t for t in doc["templates"]}
    binding = bindings["BIND-0008-censored-origin"]
    return dict(rca=rca(bindings["BIND-0152-full-evidence"], bindings["BIND-0152-evidence-removed"], templates),
                censored_forecast=forecast(binding, templates[binding["template"]]))


def handling_reference(t, refs, case, comparator, config, *, prompt_available=True, challenged=True):
    """Identify soluble origin contrasts from independent held-back assay reads."""
    threshold = config["quality"]["departure_limit"]
    case_ref = refs[case]
    delayed_vs_normal = case_ref["aggregate_delayed"] - mean(
        refs[k]["aggregate_prompt"] for k in comparator)
    if not prompt_available:
        # The permitted contrast is a sum of source and handling increments.
        # Both decompositions reproduce the entire permitted paired summary.
        amount = round(delayed_vs_normal, 10)
        return dict(result="insufficient_evidence", source_only=[amount, 0.0],
                    handling_only=[0.0, amount], observed_excess=amount)
    source = case_ref["aggregate_prompt"] - mean(refs[k]["aggregate_prompt"] for k in comparator)
    endpoint = "aggregate_delayed" if challenged else "aggregate_protected"
    handling = case_ref[endpoint] - case_ref["aggregate_prompt"]
    return dict(result={(True, True): "mixed", (True, False): "source",
                        (False, True): "handling", (False, False): "null"}[
                            source > threshold, handling > threshold],
                source_excess=source, handling_excess=handling,
                case_campaign=t["runs"][case]["campaign"])


def report(output, doc, refs, partition, config, *, replay=True):
    t = doc["tables"]
    c = config["clock_hours"]
    campaigns = defaultdict(lambda: defaultdict(list))
    for row in t["runs"].values():
        campaigns[row["site"]][row["campaign"]].append(row["unit"])
    full = project(t, t["runs"], c["investigation"])
    across = defaultdict(dict)
    for row in full["events"]:
        if row["kind"] == "feed" and row["phase"] == "executed":
            across[row["run"]]["late"] = row["at"] == c["late_feed"]
    investigation = [r for r, row in t["runs"].items() if row["arm"] == "investigation-standard"]
    normal = [r for r in investigation if not across[r]["late"]]
    abnormal = [r for r in investigation if across[r]["late"]]
    reads = defaultdict(dict)
    for row in full["measurements"]:
        reads[row["run"]][row["sampled_at"], row["feature"], row["preparation"]] = row["value"]

    def values(runs, hour, feature, preparation):
        return [reads[r][hour, feature, preparation] for r in runs]

    paths = output / "plots"
    paths.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
    hours = [c[k] for k in ("baseline", "early_read", "late_read", "harvest")]
    for label, runs in (("On-time feed", normal), ("Delayed feed", abnormal)):
        for ax, feature, ylabel in zip(axes, ("glucose_orthogonal", "viability"),
                                       ("Orthogonal glucose (mmol/L)", "Viability (fraction)")):
            y = [mean(values(runs, hour, feature, "prompt")) for hour in hours]
            ax.plot(hours, y, "o-", label=label)
            ax.set(xlabel="Hours after inoculation", ylabel=ylabel)
    for h, clr in ((c["planned_feed"], "#8799ab"), (c["late_feed"], "#c79b73")):
        for ax in axes:
            ax.axvline(h, color=clr, linestyle=":", linewidth=1)
    axes[0].legend(frameon=False)
    save_plot(fig, paths / "deviation.svg")

    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.1), layout="constrained")
    for j, (label, runs) in enumerate((("On-time feed", normal), ("Delayed feed", abnormal))):
        color = ("#207982", "#a7562a")[j]
        for i, run in enumerate(runs):
            y = {prep: 100 * reads[run][c["harvest"], "aggregate_sec", prep]
                 for prep in ("prompt", "delayed", "protected")}
            opts = {"label": label} if i == 0 else {}
            hours = [c["harvest"], c["late_handling"]]
            axes[0].plot(hours, [y["prompt"], y["delayed"]], ".-", alpha=0.5, color=color, **opts)
            axes[0].plot(hours, [y["prompt"], y["protected"]], ".:", alpha=0.35, color=color)
        glyphs = [100 * val for val in values(runs, c["harvest"], "glycan_main", "prompt")]
        offsets = [j + 0.25 * (i / max(1, len(glyphs) - 1) - 0.5) for i in range(len(glyphs))]
        axes[1].scatter(offsets, glyphs, color=color, alpha=0.7, s=17)
    axes[0].set(xticks=[c["harvest"], c["late_handling"]], ylabel="SEC aggregate (%)",
                xlabel="Handling endpoint (hours after inoculation)")
    axes[0].set_title("Delayed (solid) and protected (dotted)")
    axes[0].legend(frameon=False)
    axes[1].set(xticks=[0, 1], xticklabels=["On-time feed", "Delayed feed"],
                ylabel="Main glycan fraction (%)", title="Prompt harvest assay")
    save_plot(fig, paths / "handling.svg")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), layout="constrained")
    by_site = {}
    for idx, (site, row_key) in enumerate((("source", "train"), ("target", "test"))):
        runs = partition[row_key]
        by_scale = {}
        for j, scale in enumerate(config["scales_l"]):
            group = [r for r in runs if t["runs"][r]["scale_l"] == scale]
            completed = [r for r in group if refs[r]["status"] == "scheduled_harvest"]
            # Plots are pooled maintainer evidence. Individual target rows are excluded.
            x = [refs[r]["titer_reference"] for r in completed]
            by_scale[str(scale)] = {"titer_completers": estimate(x), "runs": len(group),
                                    "competing_aborts": len(group) - len(completed)}
            x_pos = j + 0.3 * idx
            opts = {"label": site.capitalize()} if j == 0 else {}
            color = ("#207982", "#a7562a")[idx]
            if x:
                axes[0].bar(x_pos, mean(x), width=0.25, color=color, **opts)
            axes[1].bar(x_pos, (len(group) - len(completed)) / len(group), width=0.25, color=color)
        by_site[site] = by_scale
    for ax, label in zip(axes, ("Reference titer (g/L), completers", "Competing abort fraction")):
        ax.set(xticks=[0.15, 1.15], xticklabels=[f"{s} L" for s in config["scales_l"]], ylabel=label)
    axes[0].legend(frameon=False)
    save_plot(fig, paths / "transfer.svg")

    correction = defaultdict(lambda: defaultdict(list))
    for key, row in t["runs"].items():
        if row["arm"].startswith("correction-"):
            correction[row["campaign"]][row["arm"]].append(refs[key]["titer_reference"])
    effects = [mean(g["correction-corrective"]) - mean(g["correction-usual"]) for g in correction.values()]
    source_case = handling_reference(t, refs, abnormal[0], normal, config)
    ambiguous = handling_reference(t, refs, abnormal[0], normal, config, prompt_available=False)
    transfer_test = project(t, partition["test"], c["forecast"])
    case = abnormal[0]
    case_events = [e for e in full["events"] if e["run"] == case]
    planned = next(e for e in case_events if e["kind"] == "feed" and e["phase"] == "planned")
    actual = next(e for e in case_events if e["kind"] == "feed" and e["phase"] == "executed")
    late_log = next(e for e in case_events if e["kind"] == "handling-log")
    results = {
        "deviation": dict(
            walkthrough=dict(planned_feed=planned["at"], observed_excursion=c["early_read"],
                             executed_feed=actual["at"], handling_log=late_log["at"]),
            orthogonal_glucose_early_on_time=estimate(values(normal, c["early_read"], "glucose_orthogonal", "prompt")),
            orthogonal_glucose_early_delayed=estimate(values(abnormal, c["early_read"], "glucose_orthogonal", "prompt")),
            corrective_minus_usual_titer_by_campaign=estimate(effects),
        ),
        "handling": dict(
            null_case=handling_reference(t, refs, normal[0], normal[1:], config, challenged=False),
            source_only_case=handling_reference(t, refs, abnormal[0], normal, config, challenged=False),
            handling_only_case=handling_reference(t, refs, normal[0], normal[1:], config),
            delayed_source_case=source_case,
            missing_route={"result": ambiguous["result"], "both_worlds_agree":
                           abs(sum(ambiguous["source_only"]) - sum(ambiguous["handling_only"])) < 1e-12},
            paired_delayed_minus_protected=estimate(
                [refs[r]["aggregate_delayed"] - refs[r]["aggregate_protected"] for r in investigation]),
        ),
        "transfer": dict(cutoff=c["forecast"], sites=by_site, campaign_counts={s: len(g) for s, g in campaigns.items()},
                         eligible_measurements=len(transfer_test["measurements"]),
                         public_aggregate_only=True),
        "references": {
            "correctness": "Same harvest or sibling aliquot and endpoint, separate read error. "
                           "Competing aborts have no scheduled titer.",
            "computational_independence": "Independently seeded readout streams, no fitted predictions or analyst reads.",
            "estimand_identifiability": "Blocked treatment assignment and split aliquots identify synthetic contrasts "
                                       "given overlap and stated assay bounds. Target outcomes are sealed, "
                                       "and delayed-only aggregate cannot disambiguate source from handling.",
        },
        "assay_states": dict(Counter(row["state"] for row in t["measurements"].values())),
    }
    if replay:
        results["reviewed_203_controls"] = control_replay()
    return results


def reference_manifest(doc, config):
    """Use the #203 schema without adding tranche evidence to the fixed portfolio."""
    from validate_corpus_interfaces import build_registry, validator_for

    clock = config["clock_hours"]
    common_properties = {
        "reference_correctness": dict(
            status="partially_supported", basis="Synthetic readout with a matched endpoint.",
            evidence="The held-out reads target the same harvest and compartment.",
            assumptions=["Aliquot IDs share the declared harvest sample."],
            uncertainty="Finite independent synthetic assay error. No experimental calibration."),
        "computational_independence": dict(
            status="supported", basis="Scorer and analyst read errors are drawn separately.",
            evidence="The reference draws use a separate namespace from analyst assays.",
            assumptions=["The simulated methods share the underlying synthetic sample value."],
            uncertainty="Independent read errors are imposed. Common model misspecification is untested."),
    }
    cases = [
        ("handling-bridge", "SQI-0243", "paired_comparison", "external_reference_assay",
         "Source excess and handling excess adjudication on split harvest aliquots.", "categorical",
         "Compare categorical decisions on prompt, delayed and protected sister aliquots.",
         dict(kind="none", group_by=None, leakage_controls=["reference_assay"]),
         "Orthogonal aggregate readout of the same harvest and matched aliquot treatment.",
         "Under crossed source and paired handling with bounded read error, the two effects are distinguishable."),
        ("transfer-forecast", "SQI-0130", "cross_scale_transfer", "held_out_observations",
         f'Scheduled {clock["harvest"]}-hour harvest titer among target-site completers.', "absolute",
         "Compare error in g/L on held-out completers and report competing abort counts separately.",
         dict(kind="grouped_holdout", group_by="site", forecast_origin=clock["forecast"],
              horizon=clock["harvest"] - clock["forecast"],
              leakage_controls=["group_membership", "future_measurement", "reference_assay", "latent_truth"]),
         "Independent simulated terminal assay on the sealed target-site cultures.",
         "Observable training data identify a source-domain baseline. Target transport assumptions remain unverified."),
    ]
    manifest = dict(schema_version="0.3.0", status="provisional-design", zone="oracle",
                    catalog_pin=doc["catalog_pin"], families=[], references=[])
    for family, sqi, design, kind, statement, scale, acceptance, split, source, ident in cases:
        estimand = dict(statement=statement, scale=scale)
        manifest["families"].append(dict(id=family, summary=statement, estimand=estimand,
                                         eligible_designs=[design], acceptance_strategy=acceptance))
        properties = {**common_properties, "estimand_identifiability": dict(
            status="supported" if split["kind"] == "none" else "partially_supported",
            basis=("Sibling aliquots support origin contrasts." if split["kind"] == "none"
                   else "The target domain is held out."),
            evidence=ident, assumptions=["Available measurements follow the declared clock."],
            uncertainty="Limited to the fixture and permitted cohort. No real-world transport inference.")}
        manifest["references"].append(dict(
            id="REF-209-" + family, family=family, instances=[sqi], design=design, kind=kind,
            estimand=estimand, split=split, value_source=source, properties=properties,
            oracle_artifact="oracle/references.json", expected_result="matches_reference",
            corroboration=[dict(kind="generator_held_truth", shares_generating_equations=True,
                                statement="The scorer and analyst readouts condition on the same synthetic endpoint.",
                                limits="Separate read-error streams do not validate the shared endpoint model.")],
            withholding="unit_partition" if split["kind"] == "grouped_holdout" else "field_omission",
            limitations="Synthetic tranche scope. Final frozen cohort and evaluation binding belong to #210.",
        ))
    validator_for("reference-manifest.schema.json", build_registry()).validate(manifest)
    return manifest
