"""Aggregate the complete #205 analyst fixture for an opt-in offline review build."""

from collections import defaultdict
from hashlib import sha256
import json
from math import isfinite
from statistics import median, quantiles

from core_culture_reference import observations
from validate_multimodal_entities import EXAMPLE, validate_entities
from validate_corpus_interfaces import load_yaml

ARMS = ("early", "late", "sham")
TRAJECTORIES = {"vcd": "10^6 cells/mL", "viability": "%", "volume": "L",
                "glucose": "mmol/L", "lactate": "mmol/L"}
EXPECTED_SOURCE_UNITS = {
    "vcd": "cell/L", "viability": "fraction", "volume": "L",
    "glucose": "mmol/L", "lactate": "mmol/L", "titer": "g/L",
}


def build_core_culture_review(path):
    source = path.read_bytes()
    doc = json.loads(source)
    if doc["corpus_id"] != "core-culture-smoke":
        raise ValueError("Core review accepts the complete core-culture-smoke analyst fixture")
    tables = doc["tables"]
    errors = validate_entities(doc, load_yaml(EXAMPLE / "dictionary.yaml"))
    if errors:
        raise ValueError(f"Invalid core analyst fixture: {errors[0]}")
    if (set(tables["arms"]) != set(ARMS)
            or {key: feature["unit"] for key, feature in tables["features"].items()} != EXPECTED_SOURCE_UNITS):
        raise ValueError("Unexpected arms or feature units in core analyst fixture")
    units = defaultdict(set)
    for run in tables["runs"].values():
        units[run["arm"]].add(run["unit"])
    counts = {arm: len(units[arm]) for arm in ARMS}
    if (min(counts.values()) < 4 or len(set.union(*units.values())) != len(tables["runs"])
            or sum(counts.values()) != len(tables["runs"])):
        raise ValueError("Core review requires at least four distinct vessels in each arm")
    cells = defaultdict(dict)
    for run, feature, time, _, value, harvest in observations(doc):
        if value is None or not isfinite(value) or value < 0:
            raise ValueError("Core review requires complete finite measurements")
        if feature == "titer" and (not harvest or time != 120):
            raise ValueError("Core review accepts only the characterized harvest titer")
        if feature == "vcd":
            value /= 1e9
        if feature == "viability":
            value *= 100
        group = cells[feature, tables["runs"][run]["arm"], time]
        if run in group:
            raise ValueError("Core review found repeated measurements for one vessel and clock")
        group[run] = value
    series = {}
    distribution = {}
    for arm in ARMS:
        series[arm] = {}
        for feature in TRAJECTORIES:
            trajectory = []
            for hour in range(0, 121, 24):
                group = cells.pop((feature, arm, hour), {})
                if len(group) != counts[arm]:
                    raise ValueError("Core review requires a complete daily observation grid")
                values = group.values()
                trajectory.append([hour, round(median(values), 6), round(min(values), 6), round(max(values), 6)])
            series[arm][feature] = trajectory
        titer = cells.pop(("titer", arm, 120), {})
        if len(titer) != counts[arm]:
            raise ValueError("Core review requires a titer for each vessel")
        distribution[arm] = [round(x, 6) for x in (
            min(titer.values()), *quantiles(titer.values(), n=4, method="inclusive"), max(titer.values())
        )]
    if cells:
        raise ValueError("Core review found observations outside the declared grid")
    view = {"version": "0.1.0", "sha256": sha256(source).hexdigest(), "counts": counts,
            "series": series, "units": TRAJECTORIES, "distribution": distribution}
    if len(json.dumps(view).encode()) > 32 * 1024:
        raise ValueError("Core review exceeds the Explorer projection budget")
    return view
