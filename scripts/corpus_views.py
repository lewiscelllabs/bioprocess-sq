"""Controlled observation projections over immutable #201 analyst tables."""

import hashlib
import json
import math
import random

try:
    from .validate_multimodal_entities import assay_sample, number
except ImportError:  # Direct CLI through assemble_corpus.py
    from validate_multimodal_entities import assay_sample, number

TARGETS = {"study": "studies", "modality": None, "method": None, "feature": "features"}
ASSAY_OPERATIONS = {"omit_assay", "thin_sampling", "release_delay"}
VALUE_OPERATIONS = {"omit_feature", "relative_noise", "site_bias", "batch_bias", "drift_per_hour", "below_limit"}


def random_stream(seed, operation, *keys):
    # Scope streams to physical identities, so order and unrelated rules do not
    # change a draw. The same rule can be shared across paired views.
    token = json.dumps([seed, operation, *keys], separators=(",", ":")).encode()
    return random.Random(int.from_bytes(hashlib.sha256(token).digest(), "big"))


def validate_views(views, tables, register):
    assay_values = {key: {assay[key] for assay in tables["assays"].values()}
                    for key in ("modality", "method")}
    pathways = {entry["id"]: entry for entry in register["pathways"]}
    effective = {}
    for view_id, view in views.items():
        cuts = set()
        if set(view) != {"version", "rules", "pathway_cuts"} or type(view["version"]) is not str or not view["version"]:
            raise ValueError(f"{view_id}: invalid view descriptor")
        for pathway, feature in view["pathway_cuts"].items():
            if pathway not in pathways or f"feature.{feature}" not in pathways[pathway]["route"]:
                raise ValueError(f"{view_id}: pathway cut does not remove an input to {pathway}")
            if feature not in tables["features"]:
                raise ValueError(f"{view_id}: unknown pathway cut feature {feature}")
            cuts.add(feature)

        ids = set()
        for rule in view["rules"]:
            kind = rule.get("operation")
            expected = {"id", "select", "operation"}
            if kind not in {"omit_assay", "omit_feature"}:
                expected.add("amount")
            if set(rule) != expected or kind not in ASSAY_OPERATIONS | VALUE_OPERATIONS or rule["id"] in ids:
                raise ValueError(f"{view_id}: invalid or duplicate observation rule")
            ids.add(rule["id"])
            selector = rule["select"]
            if not selector or selector.keys() - TARGETS.keys() or (kind in ASSAY_OPERATIONS and "feature" in selector):
                raise ValueError(f"{view_id}: invalid observation selector")
            for key, value in selector.items():
                if value not in (tables[TARGETS[key]] if TARGETS[key] else assay_values[key]):
                    raise ValueError(f"{view_id}: unknown {key} {value}")
            if "amount" in rule:
                amount = rule["amount"]
                if not number(amount) or amount < 0 or (kind == "thin_sampling" and amount > 1):
                    raise ValueError(f"{view_id}: invalid amount for {kind}")
        effective[view_id] = cuts
    return effective


def observations(tables, view, seed, *, cuts=(), runs=None, origin=None):
    """Yield eligible assay/feature records from both storage grains.

    For a task, pass its authorized run population and forecast origin.
    Filtering removes records from the iterator before values are processed.
    Clocks and continuous measurement changes live here, outside the baseline.
    """
    if origin is not None and (not number(origin) or origin < 0):
        raise ValueError("invalid forecast origin")
    cut_features = set(cuts)
    assay_rules = [rule for rule in view["rules"] if rule["operation"] in ASSAY_OPERATIONS]
    value_rules = [rule for rule in view["rules"] if rule["operation"] in VALUE_OPERATIONS]
    eligible = {}
    for aid, assay in tables["assays"].items():
        sample = tables["samples"][assay_sample(tables, aid)]
        run_id = sample["run"]
        if runs is not None and run_id not in runs:
            continue
        run = tables["runs"][run_id]
        cohort = tables["arms"][run["arm"]]["cohort"]
        study = tables["cohorts"][cohort]["study"]
        metadata = {"study": study, "modality": assay["modality"], "method": assay["method"]}
        sampled = sample["sampled_at"]
        released = assay["available_at"]
        for rule in assay_rules:
            if not matches(rule["select"], metadata):
                continue
            operation = rule["operation"]
            if operation == "omit_assay" or (
                operation == "thin_sampling" and random_stream(seed, rule["id"], study, aid).random() < rule["amount"]
            ):
                break
            if operation == "release_delay":
                released += rule["amount"]
        else:
            if not math.isfinite(released):
                raise ValueError("release clock overflow")
            if origin is None or max(sampled, released) <= origin:
                eligible[aid] = (metadata, run_id, sampled, released, run["site"], assay["batch"])

    for aid, fid, cell in cells(tables):
        if fid in cut_features or aid not in eligible:
            continue
        metadata, run, sampled, released, site, batch = eligible[aid]
        feature = tables["features"][fid]
        info = dict(metadata, feature=fid)
        active = [rule for rule in value_rules if matches(rule["select"], info)]
        if any(rule["operation"] == "omit_feature" for rule in active):
            continue
        result = degrade(cell, active, feature, seed, aid, fid, sampled, metadata["study"], site, batch)
        yield dict(info, assay=aid, run=run, sampled_at=sampled, available_at=released,
                   unit=feature["unit"], **result)


def matches(selector, metadata):
    return all(metadata.get(key) == value for key, value in selector.items())


def cells(tables):
    for row in tables["measurements"].values():
        yield row["assay"], row["feature"], {key: row[key] for key in ("value", "state", "limit")}
    for block in tables["matrices"].values():
        for aid, row in zip(block["assay_ids"], block["cells"], strict=True):
            for fid, cell in zip(block["feature_ids"], row, strict=True):
                yield aid, fid, cell


def degrade(cell, rules, feature, seed, aid, fid, sampled, study, site, batch):
    if cell["state"] != "observed" or not rules:
        return cell
    value = cell["value"]
    if not number(value) or feature["datatype"] != "number" or feature["representation"] == "scaled":
        raise ValueError(f"{fid}: use a continuous native feature for measurement perturbations")
    rates = []
    limits = []
    for rule in rules:
        operation, amount = rule["operation"], rule["amount"]
        if operation == "below_limit":
            limits.append(amount)
        elif operation == "drift_per_hour":
            rates.append(amount * sampled)
        else:
            group = {"relative_noise": aid, "site_bias": site, "batch_bias": batch}[operation]
            rates.append(random_stream(seed, rule["id"], study, fid, group).gauss(0, amount))
    result = value * (1 + math.fsum(rates)) if rates else value
    if not number(result) or (feature["unit"] == "fraction" and not 0 <= result <= 1):
        raise ValueError(f"{fid}: observation perturbation outside supported range")
    if limits and result < max(limits):
        return {"value": None, "state": "below_limit", "limit": max(limits)}
    return {"value": result, "state": "observed", "limit": None}
