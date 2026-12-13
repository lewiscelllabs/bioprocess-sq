#!/usr/bin/env python3
"""Generate the purpose-built evaluation control fixtures.

Two small fixtures, both deliberately simple and transparent arithmetic rather than
process dynamics. Neither is a process model; each exists so that one evaluation
property can be demonstrated and checked.

``censored-forecast``
    Replaces the censored-origin control that #233 showed was not a control at all. In
    ``synthetic/generated/SQI-0008.csv`` the day-0 level is an injective function of the
    run index and the accumulation rate is a periodic function of the same index, so the
    rate is a deterministic function of day 0 and a train-only lookup recovers the
    withheld day-5 value to 2.8e-16. Here the rate is drawn **independently of the
    day-0 level**, so with day 0 and day 3 permitted the rate is recoverable exactly,
    and with day 0 alone the target retains irreducible variance. The claim is not
    asserted: ``scripts/certify_non_identifiability.py`` attacks it with several
    train-only predictors.

``rca-investigation``
    The fixture SQI-0152 actually requires: a designated failure preceded in time by a
    feed deviation, a rival sensor artifact, an independent assay route, and a
    randomized corrective trial. A single source case is written. Both evaluation
    contexts bind it; the reduced context declares a row withholding that removes the
    corrective cohort, and withholds the independent assay columns, so that under the
    declared rubric the remaining evidence does not isolate one candidate.

Paths are stable and purpose-based per the convention in #235; versions and content
checksums live in each fixture's manifest rather than in the directory name.

Usage:
    python scripts/generate_control_fixtures.py
    python scripts/generate_control_fixtures.py --check
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "benchmarks/evaluation/fixtures"
CENSORED = FIXTURES / "censored-forecast"
RCA = FIXTURES / "rca-investigation"

FIXTURE_VERSION = "1.0.0"
SEED = 20261212


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def censored_irreducible_spread() -> float:
    """The part of the target that permitted day-0 data cannot determine.

    Declared by the generator, which knows the construction, so the certificate has a
    non-circular floor to compare attacks against. Given day 0, the target varies only
    through five times the independently drawn rate, so this is the standard deviation
    of that term over the test units.
    """
    rows = build_censored_forecast()
    test = [r for r in rows if r["split"] == "test"]
    residual = [
        5 * (float(r["day3_lactate"]) - float(r["day0_lactate"])) / 3 for r in test
    ]
    return float(np.std(residual))


def build_censored_forecast() -> list[dict]:
    """A forecast fixture whose rate is independent of the permitted origin reading.

    The whole point is the independence, so it is constructed explicitly: the day-0
    level and the accumulation rate are drawn from separate generators and neither is a
    function of the run index. Run identifiers are sequential and carry no information,
    which the certificate script verifies by attacking them.
    """
    rng = np.random.default_rng(SEED)
    count = 120
    # Rounded first, then the later days are derived from the rounded values. Multiplying
    # a six-decimal number by a small integer stays exact at six decimals, so the linear
    # relation holds exactly on the numbers actually written and an identifiable context
    # recovers the target to machine precision rather than to the rounding error.
    levels = np.round(rng.uniform(1.0, 4.0, size=count), 6)
    rates = np.round(rng.uniform(0.20, 0.50, size=count), 6)
    rng.shuffle(rates)

    rows = []
    for index in range(count):
        level, rate = float(levels[index]), float(rates[index])
        rows.append(
            {
                "run": f"R{index:03d}",
                "split": "train" if index < (2 * count) // 3 else "test",
                "day0_lactate": round(level, 6),
                "day3_lactate": round(level + 3 * rate, 6),
                "day5_lactate": round(level + 5 * rate, 6),
            }
        )
    return rows


def build_rca() -> list[dict]:
    """A transparent arithmetic RCA fixture with the four elements SQI-0152 names.

    Mechanism, in full:

    * harvest titer = 3.0 minus 0.60 when an uncorrected feed deviation is present,
      plus a small seeded measurement error;
    * the sensor artifact adds 1.5 to the probe lactate reading and nothing else, so it
      moves a reported value without moving the process;
    * an excursion begins at 30 h, 6 h after a feed deviation, so the cause precedes the
      effect;
    * the sensor artifact also begins before the excursion, at 20 h, so the temporal leg
      cannot reject it and the independent-measurement leg must;
    * a third candidate, late handling, is recorded only at 36 h, after the excursion
      began, so the temporal leg is what rejects it.

    One source case is written, not two. #228 and #226 found that shipping a second
    independently drawn file made the pair differ in every titer and in half the trial
    assignments, so the reduced context was not the same investigation. Both contexts
    now bind this file, and the reduced one declares a row withholding that removes the
    corrective cohort before the analyst bundle is built, leaving the four investigation
    rows cell-for-cell identical across the pair.

    The corrective cohort is randomized: half the deviated runs receive the corrective
    action, and the outcome recovers only in those, which is the intervention contrast.
    """
    rng = np.random.default_rng(SEED + 1)
    rows: list[dict] = []

    def emit(run, cohort, deviation, artifact, corrected, *, failure=False, late=False):
        excursion = 30.0 if deviation else ""
        deviation_hour = 24.0 if deviation else ""
        # The artifact precedes the excursion in both scenarios, so the temporal leg
        # never rejects it and the independent-measurement leg has to. A third
        # candidate, recorded only after the excursion began, is what the temporal leg
        # rejects. Each leg therefore eliminates a different candidate, though only the
        # temporal and independent-measurement legs are individually necessary: with the
        # assay routes present those two already isolate one candidate, so the
        # intervention leg confirms rather than decides. #226 corrected the stronger
        # claim; tests pin all three statements.
        artifact_hour = 20.0 if artifact else ""
        late_hour = 36.0 if late else ""
        titer = 3.0 - (0.60 if deviation and not corrected else 0.0)
        titer += float(rng.normal(0, 0.02))
        lactate_true = 12.0 + (3.0 if deviation else 0.0) + float(rng.normal(0, 0.1))
        rows.append(
            {
                "run": run,
                "cohort": cohort,
                "designated_failure": "True" if failure else "False",
                "feed_deviation": "True" if deviation else "False",
                "feed_deviation_hour": deviation_hour,
                "sensor_artifact": "True" if artifact else "False",
                "sensor_artifact_hour": artifact_hour,
                "late_handling": "True" if late else "False",
                "late_handling_hour": late_hour,
                "excursion_onset_hour": excursion,
                "corrective_action": "True" if corrected else "False",
                "titer_hplc": round(titer, 6),
                "lactate_probe": round(lactate_true + (1.5 if artifact else 0.0), 6),
                "lactate_ref": round(lactate_true, 6),
                "split": "development",
            }
        )

    # Investigation cohort: the designated failure, plus comparators that cross the two
    # candidates so neither can stand in for the other.
    emit("F01", "investigation", deviation=True, artifact=True, corrected=False,
         failure=True, late=True)
    emit("F02", "investigation", deviation=True, artifact=False, corrected=False, late=False)
    emit("C01", "investigation", deviation=False, artifact=True, corrected=False, late=True)
    emit("C02", "investigation", deviation=False, artifact=False, corrected=False, late=False)

    # Randomized corrective trial: eight further deviated runs, half corrected.
    assignment = ["True", "True", "True", "True", "False", "False", "False", "False"]
    rng.shuffle(assignment)
    for index, corrected in enumerate(assignment):
        emit(
            f"T{index + 1:02d}",
            "corrective",
            deviation=True,
            artifact=index % 2 == 0,
            corrected=corrected == "True",
            late=index % 3 == 0,
        )
    return rows


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(directory: Path, purpose: str, notes: list[str]) -> dict:
    return {
        "fixture_version": FIXTURE_VERSION,
        "status": "provisional-design",
        "purpose": purpose,
        "generated_by": "scripts/generate_control_fixtures.py",
        "seed": SEED,
        "files": [
            {"path": str(path.relative_to(ROOT)), "sha256": digest(path)}
            for path in sorted(directory.glob("*.csv"))
        ],
        "notes": notes,
    }


def generate() -> dict:
    write_csv(CENSORED / "runs.csv", build_censored_forecast())
    censored = manifest(
        CENSORED,
        "A forecast control whose target is not a function of the permitted origin-time "
        "observation, so a censored-origin context is genuinely non-identifiable.",
        [
            "Replaces the censored-origin control on synthetic/generated/SQI-0008.csv, "
            "which #233 showed was recoverable from day 0 alone to 2.8e-16 because the "
            "day-0 level was injective in the run index and the rate periodic in it.",
            "The accumulation rate is drawn independently of the day-0 level, and run "
            "identifiers carry no information about either.",
            "Non-identifiability is certified by attack, not asserted: see "
            "scripts/certify_non_identifiability.py.",
            "With day 0 and day 3 permitted the rate is recoverable exactly, so the same "
            "fixture also supports an identifiable context.",
            "Simple arithmetic, not a process model. No physiological claim is made or "
            "implied.",
        ],
    )
    censored["contexts"] = {
        "censored_origin": {
            "permitted_columns": ["day0_lactate"],
            "target": "day5_lactate",
            "claim": "not identifiable",
            "irreducible_spread": round(censored_irreducible_spread(), 6),
            "note": (
                "Given day 0 the target varies only through five times the "
                "independently drawn rate. The certificate compares every attack "
                "against this declared floor."
            ),
        },
        "identifiable": {
            "permitted_columns": ["day0_lactate", "day3_lactate"],
            "target": "day5_lactate",
            "claim": "identifiable",
            "irreducible_spread": 0.0,
            "note": (
                "Positive control on the certificate itself: a certificate that passes "
                "every context would be worthless."
            ),
        },
    }
    (CENSORED / "manifest.yaml").write_text(
        yaml.safe_dump(censored, sort_keys=False, width=92), encoding="utf-8"
    )

    write_csv(RCA / "investigation.csv", build_rca())
    rca = manifest(
        RCA,
        "The root-cause investigation fixture SQI-0152 requires: a designated failure "
        "preceded in time by a feed deviation, a rival sensor artifact, an independent "
        "assay route and a randomized corrective trial.",
        [
            "One source case, bound twice. The full context permits all three rubric "
            "legs. The reduced context binds this same file and declares a row "
            "withholding that removes the corrective cohort before the analyst bundle is "
            "built, so the trial observations are absent from the method's inputs rather "
            "than present and unused, and the four investigation rows are identical "
            "cell-for-cell across the pair.",
            "The temporal and independent-measurement legs are each individually "
            "necessary; the intervention leg is confirmatory once the assay routes are "
            "present, and can veto a confirmation when the trial outcomes do not "
            "separate. Insufficiency in the reduced context is scoped to the declared "
            "rubric: an outcome association over the retained rows still separates the "
            "candidates, so no non-identifiability claim is made.",
            "Three candidates, each eliminated by a different leg: late handling is "
            "recorded after the excursion and fails the temporal leg; the sensor artifact "
            "precedes it but moves only the probe reading and fails the independent "
            "measurement leg; the feed deviation clears both and is confirmed by the "
            "randomized corrective trial.",
            "Transparent arithmetic: titer is 3.0 less 0.60 for an uncorrected feed "
            "deviation; the artifact adds 1.5 to the probe lactate reading only.",
            "The artifact is crossed with the deviation across the investigation cohort, "
            "so neither candidate can stand in for the other.",
            "Simple arithmetic, not a process model. No physiological claim is made or "
            "implied; broader biological realism is #229 and #222 in V2M3.",
        ],
    )
    (RCA / "manifest.yaml").write_text(
        yaml.safe_dump(rca, sort_keys=False, width=92), encoding="utf-8"
    )
    return {"censored-forecast": censored, "rca-investigation": rca}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="regenerate and report whether anything changed")
    args = parser.parse_args()

    if args.check:
        before = {
            path: path.read_bytes()
            for path in sorted(FIXTURES.rglob("*")) if path.is_file()
        }
        generate()
        changed = sorted(
            str(path.relative_to(ROOT)) for path, payload in before.items()
            if path.read_bytes() != payload
        ) + sorted(
            str(path.relative_to(ROOT)) for path in sorted(FIXTURES.rglob("*"))
            if path.is_file() and path not in before
        )
        for path in changed:
            print(f"changed: {path}")
        if changed:
            return 1
        print("control fixtures are reproducible: regeneration produced identical bytes")
        return 0

    built = generate()
    for name, record in built.items():
        print(f"{name}: {len(record['files'])} file(s), version {record['fixture_version']}")
        for entry in record["files"]:
            print(f"  {entry['path']}  {entry['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
