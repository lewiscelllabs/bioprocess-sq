"""Retry flagged literature scores using abstracts cached by a completed run."""

import argparse
from getpass import getpass
import json
import os
from pathlib import Path
import sys

from run_literature_priority_assessment import (
    PROTOCOL_DIR,
    assess_batch,
    load_catalog,
    rank,
    read_yaml,
    table,
    write_json,
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def plan_repairs(rows, questions, evidence, extra_pmids):
    flagged = [
        (row, [name for name, score in row["scores"].items()
               if score.get("status") == "invalid_model_output"])
        for row in rows
    ]
    flagged = [(row, dimensions) for row, dimensions in flagged if dimensions]
    ranks = dict(rank({row["sq_id"]: questions[row["sq_id"]] for row, _ in flagged},
                      evidence, limit=len(evidence)))
    for row, dimensions in flagged:
        sq = row["sq_id"]
        original = row["candidate_pmids"]
        if missing := set(original) - evidence.keys():
            raise ValueError(f"{sq}: original candidate abstracts missing from the selected cache: {sorted(missing)}")
        explicit = extra_pmids.get(sq, [])
        additional = [pmid for pmid in ranks[sq] if pmid not in original and pmid not in explicit][:4]
        pmids = list(dict.fromkeys([*original, *explicit, *additional]))
        question = questions[sq]
        yield row, dimensions, {
            "sq_id": sq,
            "question": question["question"],
            "signature": question["signature"],
            "articles": [evidence[pmid] for pmid in pmids],
        }


def repair_scores(key, plans, rubric, cache):
    for row, dimensions, packet in plans:
        focused_rubric = {
            **rubric,
            "dimensions": dimensions,
            "anchors": {name: rubric["anchors"][name] for name in dimensions},
        }
        (review,) = assess_batch(
            key, row["proposer_model"], row["critic_model"], [packet], focused_rubric, cache,
        )
        accepted = {name: score for name, score in review["scores"].items()
                    if score.get("status") != "invalid_model_output"}
        row["followup_review"] = {
            "candidate_pmids": review["candidate_pmids"],
            "proposer_model": review["proposer_model"],
            "critic_model": review["critic_model"],
            "original_scores": {name: row["scores"][name] for name in dimensions},
            "proposed_scores": review["proposed_scores"],
            "scores": review["scores"],
        }
        row["scores"].update(accepted)
        print(f"{row['sq_id']}: {len(accepted)}/{len(dimensions)} entries passed validation.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path("priority-assessment-run"),
                        help="Directory containing the finished run and PubMed cache")
    parser.add_argument("--apply", action="store_true", help="Make paid model calls. Default: preview only.")
    parser.add_argument("--sq", action="append", help="Only consider this flagged SQ. Repeat for multiple SQs.")
    parser.add_argument("--output", type=Path, help="Write the follow-up report to this path.")
    parser.add_argument("--pmid", action="append", default=[], metavar="SQ-ID=PMID",
                        help="Include a known PMID from the selected cache. Repeat for additional articles.")
    args = parser.parse_args()
    try:
        result = read_json(args.out_dir / "priority-reviews.json")
        records = read_json(args.out_dir / "pubmed-cache.json")
        protocol = read_yaml(PROTOCOL_DIR / "protocol.yaml")
        run_dir = PROTOCOL_DIR / "run"
        manifest = read_json(run_dir / "manifest.json")
        selected = {row["pmid"] for row in table(run_dir / "screening.tsv")
                    if row["disposition"] != "excluded_preliminary"}
        evidence = {pmid: article for pmid, article in records.items()
                    if pmid in selected and article.get("abstract")}
        rows = result["rows"]
        if any(row["catalog_commit"] != protocol["catalog_commit"] for row in rows):
            raise ValueError("Use the repository checkout with the original run's catalog pin.")
        rows = [row for row in rows if not args.sq or row["sq_id"] in args.sq]
        target_ids = {row["sq_id"] for row in rows
                      if any(score.get("status") == "invalid_model_output" for score in row["scores"].values())}
        extra_pmids = {}
        for argument in args.pmid:
            sq, _, pmid = argument.partition("=")
            if sq not in target_ids or pmid not in evidence:
                raise ValueError(f"{argument}: expected a flagged SQ and a PMID with an abstract in the selected cache.")
            extra_pmids.setdefault(sq, []).append(pmid)
        questions = load_catalog(protocol["catalog_commit"], "questions") if target_ids else {}
        plans = list(plan_repairs(rows, questions, evidence, extra_pmids))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))

    for row, dimensions, packet in plans:
        added = [article["pmid"] for article in packet["articles"]
                 if article["pmid"] not in row["candidate_pmids"]]
        print(f"{row['sq_id']}: {', '.join(dimensions)}. Added candidate PMIDs: {', '.join(added) or 'none'}.")
    print(f"{len(plans)} flagged SQs selected. Up to {4 * len(plans)} model calls including validation retries, "
          "before any HTTP retries. Saved follow-up checkpoints reduce this count.", flush=True)
    if not plans or not args.apply:
        return

    output = args.output or args.out_dir / "priority-reviews-repaired.json"
    if args.sq and not args.output:
        output = args.out_dir / ("priority-reviews-repaired-" + "-".join(sorted(target_ids)) + ".json")
    protected = {args.out_dir / name for name in ("priority-reviews.json", "pubmed-cache.json")}
    if output.resolve() in {path.resolve() for path in protected}:
        parser.error("Choose an output path separate from the original run and abstract cache.")
    if not output.parent.is_dir():
        parser.error(f"Output directory does not exist: {output.parent}")
    key = os.environ.get("OPENAI_API_KEY")
    if not key and sys.stdin.isatty():
        key = getpass("OpenAI API key: ")
    if not key:
        parser.error("Set OPENAI_API_KEY or enter the key in an interactive terminal.")
    rubric = {name: protocol[name] for name in ("catalog_commit", "anchors", "time_windows")}
    rubric["recent_cutoff"] = manifest["recent_end"]
    cache = args.out_dir / "repair-checkpoints"
    cache.mkdir(exist_ok=True)
    repair_scores(key, plans, rubric, cache)
    result["dimensions_scored"] = sum(
        entry["value"] is not None for row in result["rows"] for entry in row["scores"].values()
    )
    write_json(output, result)
    print(f"Wrote {output}", flush=True)


if __name__ == "__main__":
    main()
