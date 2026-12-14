"""Check portable replay of the frozen M3 pilot without rewriting its evidence."""
import json

from benchmark_evidence import checksum
from execution_evidence import (
    REPORT_SHA, SCIENCE_SHA, current_inputs, environment_changed, inputs_match,
    results_match, science_checksum, science_content,
)
from execution_plan import REPORT, ROOT
from run_evaluations import run


def compare(saved, fresh):
    expected = science_content(saved)
    actual = science_content(fresh)
    expected["files"] = current_inputs(expected["files"])
    expected_records = expected.pop("records")
    actual_records = actual.pop("records")
    if expected != actual or len(expected_records) != len(actual_records):
        raise ValueError("Replay inputs or record set differ from the reviewed evidence")
    for old, new in zip(expected_records, actual_records):
        old_result = old.pop("result")
        new_result = new.pop("result")
        if old != new:
            raise ValueError("Replay manifest differs for " + old["manifest"]["binding"])
        if not results_match(old_result, new_result):
            raise ValueError("Replay result differs for " + old["manifest"]["binding"])


def main():
    if not REPORT.is_file() or checksum(REPORT) != REPORT_SHA:
        raise SystemExit("Reviewed execution report is missing or its exact checksum differs")
    saved = json.loads(REPORT.read_bytes())
    if science_checksum(saved) != SCIENCE_SHA:
        raise SystemExit("Reviewed execution report has an unexpected scientific checksum")
    if not inputs_match(ROOT, saved["files"]):
        raise SystemExit("Execution inputs changed since the reviewed report")
    fresh = run()
    try:
        compare(saved, json.loads(json.dumps(fresh, allow_nan=False)))
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if environment_changed(saved["environment"], fresh["environment"]):
        print("Replay environment differs from the reviewed environment.")
    print(f"Portable replay matched all {len(saved['records'])} reviewed contexts.")


if __name__ == "__main__":
    main()
