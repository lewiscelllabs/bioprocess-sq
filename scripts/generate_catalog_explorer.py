"""Build a standalone read-only HTML view of the authoritative catalog."""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys

import csv
import yaml

from jsonschema import Draft202012Validator

from catalog_semantic_index import build_semantic_index
from explorer_corpus import build_corpus
from explorer_prototype import build_prototype
from explorer_disclosure import public_plan
from explorer_messages import REFERENCE, load_messages, validate_references
from generate_benchmark_index import AGGREGATE_KEYS, REDACTED_QUESTION_KEY, build_benchmark_index
from shared_study_coverage import public_projection
from generate_catalog_summary import CATALOG, group_instances, load_catalog

ROOT = CATALOG.parent
SOURCES = ROOT / "explorer"


def build_index(catalog=CATALOG, schemas=ROOT / "schemas"):
    collections, metadata = load_catalog(catalog)
    for name, rows in collections.items():
        if name == "supporting":
            continue
        schema = json.loads((schemas / f"{name}.schema.json").read_text(encoding="utf-8"))
        error = next(Draft202012Validator(schema).iter_errors({**metadata, name: list(rows.values())}), None)
        if error:
            raise ValueError(f"{name}.yaml {error.json_path}: {error.message}")

    def reference(collection, key, origin):
        try:
            return collections[collection][key]
        except KeyError:
            raise ValueError(f"{origin}: unknown {collection} reference {key!r}") from None

    children = group_instances(collections)
    coverage = {objective: dict.fromkeys(collections["domains"], 0)
                for objective in collections["objectives"]}
    attached = set()
    questions = []
    for sq in collections["questions"].values():
        sq_id = sq["id"]
        objective = sq["objective_id"]
        reference("objectives", objective, sq_id)
        for domain in set(sq["domain_ids"]):
            reference("domains", domain, sq_id)
            coverage[objective][domain] += 1
        for pattern in sq["pattern_ids"]:
            if reference("patterns", pattern, sq_id)["objective_id"] != objective:
                raise ValueError(f"{sq_id}: incompatible pattern {pattern}")
        instances = []
        for instance in children[sq_id]:
            sqi_id = instance["id"]
            if set(instance["pattern_ids"]) - set(sq["pattern_ids"]):
                raise ValueError(f"{sqi_id}: instance pattern outside parent")
            evaluation = None
            if instance["evaluation_id"]:
                evaluation = reference("evaluations", instance["evaluation_id"], sqi_id)
                if evaluation["instance_id"] != sqi_id:
                    raise ValueError(f"{sqi_id}: evaluation {evaluation['id']} belongs to another instance")
                attached.add(evaluation["id"])
            instances.append({**instance, "evaluation": evaluation})
        questions.append({**sq, "instances": instances})

    orphaned = collections["evaluations"].keys() - attached
    if orphaned:
        raise ValueError(f"Unlinked evaluations: {', '.join(sorted(orphaned))}")
    return {
        "index_version": 1,
        **metadata,
        "counts": {name: len(rows) for name, rows in collections.items()},
        "evaluation_statuses": Counter(row["execution_status"] for row in collections["evaluations"].values()),
        "covered": sum(bool(sq["instances"]) for sq in questions),
        "coverage": coverage,
        "objectives": collections["objectives"],
        "domains": collections["domains"],
        "patterns": collections["patterns"],
        "questions": questions,
        "supporting": list(collections["supporting"].values()),
    }


def build_provenance(root=ROOT):
    if not (root / ".git").exists():
        return None
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    description = subprocess.run(
        ["git", "describe", "--tags", "--long", "--match", "v[0-9]*", "--match", "[0-9]*", sha],
        cwd=root, text=True, capture_output=True, check=False,
    )
    if description.returncode != 0:
        return {"sha": sha, "release_tag": None, "at_release": False}
    tag, distance, _ = description.stdout.strip().rsplit("-", 2)
    return {"sha": sha, "release_tag": tag, "at_release": distance == "0"}


def render(index, *, source_base=None, rights_notice="", messages=None):
    if messages is None:
        messages = load_messages(SOURCES / "messages.yaml")
    script_files = {
        "CORPUS_SCRIPT": "corpus.js",
        "PROTOTYPE_SCRIPT": "prototype.js",
        "REVIEW_SCRIPT": "review.js",
        "MESSAGE_SCRIPT": "messages.js",
        "NAVIGATION_SCRIPT": "navigation.js",
        "BENCHMARK_SCRIPT": "benchmark.js",
        "SCRIPT": "explorer.js",
    }
    scripts = {name: (SOURCES / name).read_text(encoding="utf-8") for name in script_files.values()}
    template = (SOURCES / "template.html").read_text(encoding="utf-8")
    validate_references(messages, template, scripts, build_keys=(REDACTED_QUESTION_KEY, *AGGREGATE_KEYS))
    if source_base:
        index = {**index, "catalog_source_base": source_base.rstrip("/") + "/"}
    def script_json(value):
        return json.dumps(value, ensure_ascii=True, allow_nan=False).replace("<", r"\u003c")

    assets = {
        "DATA": script_json(index),
        "MESSAGES": script_json(messages),
        "RIGHTS": f"<footer><p>{escape(rights_notice)}</p></footer>" if rights_notice else "",
        "STYLE": (SOURCES / "style.css").read_text(encoding="utf-8"),
        **{token: scripts[name] for token, name in script_files.items()},
    }
    # Substitute both kinds of token in one pass. Inserted text is never reinterpreted.
    return re.sub(r"@@([^@]+)@@", lambda match:
                  escape(messages[match[1][4:]]) if REFERENCE.fullmatch(match[0])
                  else assets[match[1]], template)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SOURCES / "index.html")
    parser.add_argument("--catalog-source-base",
                        help="Base URL for links to the hosted catalog YAML files")
    parser.add_argument("--candidate-patch-sha256", help="Identify an offline scoped release preview")
    parser.add_argument("--hosted-review", action="store_true",
                        help="Enable loading a cleared review bundle served in the review/ subdirectory")
    parser.add_argument("--review-intake-repo", metavar="OWNER/REPO",
                        help="Use the private moderator issue form in this GitHub repository")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--semantic-index", type=Path, help="reuse a previously built semantic index")
    modes.add_argument("--lexical-only", action="store_true", help="omit semantic retrieval")
    parser.add_argument("--write-semantic-index", type=Path, help="save the built semantic index as JSON")
    args = parser.parse_args()
    try:
        if args.review_intake_repo and (
                not args.hosted_review or not re.fullmatch(
                    r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", args.review_intake_repo)
                or args.review_intake_repo.split("/")[1] in {".", ".."}):
            raise ValueError("Private review intake requires --hosted-review and a GitHub OWNER/REPO")
        provenance = build_provenance()
        if args.candidate_patch_sha256:
            if (not provenance or args.catalog_source_base
                    or args.hosted_review or not re.fullmatch(r"[0-9a-f]{64}", args.candidate_patch_sha256)):
                raise ValueError("Candidate provenance needs a checkout, patch SHA-256, and an offline build")
            provenance = {"sha": provenance["sha"], "release_tag": None, "at_release": False,
                          "candidate_patch_sha256": args.candidate_patch_sha256}
        index = {**build_index(), "build_provenance": provenance}
        if args.hosted_review:
            if not provenance:
                raise ValueError("Hosted review requires a Git checkout")
            index["hosted_review"] = True
            if args.review_intake_repo:
                index["review_intake_repo"] = args.review_intake_repo
        messages = load_messages(SOURCES / "messages.yaml")
        index["benchmark"] = build_benchmark_index(ROOT, index["questions"], messages=messages)
        index["benchmark"]["shared_study_plan"] = public_projection(ROOT)
        if not args.lexical_only:
            try:
                cache = None
                if args.semantic_index:
                    cache = json.loads(args.semantic_index.read_text(encoding="utf-8"))
                    if not isinstance(cache, dict):
                        raise ValueError("invalid semantic index")
                semantic = build_semantic_index(index["questions"], cache)
            except (OSError, ValueError) as exc:
                if not args.semantic_index:
                    raise
                print(f"Semantic index unavailable: {exc}. Using lexical search.", file=sys.stderr)
            else:
                index["semantic"] = semantic
                if args.write_semantic_index:
                    args.write_semantic_index.write_text(json.dumps(semantic, separators=(",", ":")) + "\n",
                                                        encoding="utf-8")
        index["benchmark"]["corpus"] = build_corpus(ROOT, index)
        index["benchmark"]["prototype"] = build_prototype(ROOT, index)
        # Fingerprints above use the intact records. Apply the same disclosure
        # policy to the companion browser. Semantic search uses only the
        # already-redacted question text, never evaluation fields.
        for sq in index["questions"]:
            for instance in sq["instances"]:
                if instance["evaluation"]:
                    instance["evaluation"] = public_plan(instance["evaluation"])
        notice_path = SOURCES / "rights.txt"
        rights_notice = notice_path.read_text(encoding="utf-8").strip() if notice_path.is_file() else ""
        html = render(index, source_base=args.catalog_source_base, rights_notice=rights_notice, messages=messages)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html, encoding="utf-8", newline="\n")
    except (OSError, ValueError, csv.Error, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Catalog explorer: {exc}\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
