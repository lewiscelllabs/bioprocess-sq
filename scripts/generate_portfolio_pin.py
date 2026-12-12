#!/usr/bin/env python3
"""Generate the V1 scientific question portfolio pin.

#212 pinned the portfolio by record counts and by agreement among the pin declarations
in each contract. That detects a dropped or added record but not an edit that preserves
the counts, so it does not actually protect the scientific content.

This digests, per record, only the fields that carry scientific meaning: a question's
text, objective, domains and signature; an instance's parent question, text and typed
bindings; a pattern's template and slots. Review status, design status, execution
status and evaluation linkage are deliberately excluded, because evaluation bindings
and evidence are expected to evolve while the portfolio stays frozen.

Regenerating the pin is an authorized portfolio change, not routine maintenance. The
validator names which records changed so the maintainer can judge whether the change
was intended.

Usage:
    python scripts/generate_portfolio_pin.py
    python scripts/generate_portfolio_pin.py --check
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from evaluation_contract import (
    PIN_EXCLUDED_FIELDS,
    PIN_INSTANCE_FIELDS,
    PIN_PATTERN_FIELDS,
    PIN_PATH,
    PIN_QUESTION_FIELDS,
    ROOT,
    compare_to_pin,
    v1_denominator,
    portfolio_digests,
)

PINNED_COMMIT = "95b6d11cb7ebdc3f0b9634b53038e535495b6dfe"
PINNED_TREE = "06cfb254579f33296e9c1f3e2191796784b680cd"


def catalog_tree() -> str | None:
    """The git tree hash of catalog/ as it stands in the working tree's HEAD."""
    try:
        output = subprocess.run(
            ["git", "rev-parse", "HEAD:catalog"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return output.stdout.strip()


def build() -> dict:
    digests = portfolio_digests()
    return {
        "schema_version": "0.1.0",
        "commit": PINNED_COMMIT,
        "catalog_tree": PINNED_TREE,
        "generated_from": "scripts/generate_portfolio_pin.py",
        "digested_fields": {
            "questions": list(PIN_QUESTION_FIELDS),
            "instances": list(PIN_INSTANCE_FIELDS),
            "patterns": list(PIN_PATTERN_FIELDS),
            "excluded": list(PIN_EXCLUDED_FIELDS),
        },
        "counts": digests["counts"],
        "aggregate": digests["aggregate"],
        "records": digests["records"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare the catalog against the stored pin without rewriting it",
    )
    args = parser.parse_args()

    tree = catalog_tree()
    if tree is not None and tree != PINNED_TREE:
        print(
            f"note: catalog/ tree at HEAD is {tree[:12]}, not the pinned "
            f"{PINNED_TREE[:12]}. The content digests below decide whether the "
            "scientific portfolio actually changed.",
            file=sys.stderr,
        )

    current = portfolio_digests()

    if args.check:
        if not PIN_PATH.exists():
            print(f"{PIN_PATH.relative_to(ROOT)}: missing; generate it first")
            return 1
        pin = json.loads(PIN_PATH.read_text(encoding="utf-8"))
        problems, admissions = compare_to_pin(pin, current)
        for problem in problems:
            print(problem)
        if problems:
            return 1
        frozen = v1_denominator(pin)
        print(
            f"V1 portfolio pin verified by content: {frozen['questions']} SQs, "
            f"{frozen['instances']} SQIs, {frozen['patterns']} SQPs in the frozen "
            f"denominator; aggregate {pin['aggregate'][:12]}"
        )
        if admissions:
            print(
                f"{len(admissions)} record(s) admitted after the pin, outside V1 scope "
                "and not counted in the denominator:"
            )
            for admission in admissions:
                print(f"  {admission}")
        return 0

    document = build()
    PIN_PATH.parent.mkdir(parents=True, exist_ok=True)
    PIN_PATH.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"wrote {PIN_PATH.relative_to(ROOT)}: {document['counts']['questions']} SQs, "
        f"{document['counts']['instances']} SQIs, {document['counts']['patterns']} SQPs; "
        f"aggregate {document['aggregate'][:12]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
