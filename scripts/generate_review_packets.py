"""Generate scoped, read-only scientific review evidence from a Git commit."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote

from jsonschema import Draft202012Validator
import yaml

from catalog_yaml import safe_load
from explorer_disclosure import public_plan
from generate_benchmark_index import RUNNERS, load_datasets, read_results
from benchmark_qualification import QUALIFICATION_FILES, load_qualification
from frozen_qualification import FROZEN_SUMMARY, load_frozen_qualification
import review_preflight
from sqi_comparison import instance_groups


MAX_BROWSER_BYTES = 5 * 1024 * 1024
MAX_BROWSER_NODES = 150000
ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/lewiscelllabs/bioprocess-sq"
COLLECTIONS = ("objectives", "domains", "patterns", "questions", "instances", "evaluations", "supporting")
REVIEW_STATUSES = ("pending", "reviewed", "deferred", "approved", "rejected")
PAIRS = "review/pair_assessments.yaml"
DATASETS = "benchmarks/datasets.yaml"
BENCHMARK_FILES = {"scripts/benchmark_evidence.py", "scripts/frozen_qualification.py", FROZEN_SUMMARY, DATASETS} | QUALIFICATION_FILES
for script, results in RUNNERS.values():
    BENCHMARK_FILES.update((script, results, str(Path(results).with_suffix(".evidence.json"))))


def git(repo, *args):
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, check=False)
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed. Check that the requested revision is available locally.")
    return result.stdout


def load_yaml(path):
    return safe_load(path.read_text(encoding="utf-8"))


def unique_index(rows, label):
    result = {}
    for row in rows:
        if row["id"] in result:
            raise ValueError(f"Duplicate ID in {label}: {row['id']}")
        result[row["id"]] = row
    return result


def snapshot(repo, target, sha):
    if git(repo, "cat-file", "-t", sha).strip() != b"commit":
        raise ValueError("source_sha must identify a commit")
    tracked = set()
    for entry in git(repo, "ls-tree", "-rz", sha).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            if metadata.startswith((b"100644 blob ", b"100755 blob ")):
                tracked.add(path.decode("utf-8"))

    def copy(paths):
        for path in sorted(tracked.intersection(paths)):
            destination = target / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(git(repo, "show", f"{sha}:{path}"))

    copy({f"catalog/{name}.yaml" for name in COLLECTIONS} | BENCHMARK_FILES | {PAIRS})
    # Only materialize fixtures explicitly marked for public distribution. Git
    # symlinks and worktree files are outside the snapshot.
    fixture_paths = set()
    for dataset in load_yaml(target / DATASETS)["datasets"]:
        path = dataset.get("path")
        if dataset.get("distribution") == "public" and isinstance(path, str):
            relative = PurePosixPath(path)
            if not relative.is_absolute() and ".." not in relative.parts and relative.suffix == ".csv":
                fixture_paths.add(path)
    copy(fixture_paths)
    return fixture_paths


def validate_manifest(manifest, records):
    included = unique_index(manifest["scope"]["include"], "scope.include")
    excluded = unique_index(manifest["scope"]["exclude"], "scope.exclude")
    overlap = included.keys() & excluded.keys()
    if overlap:
        raise ValueError(f"IDs cannot be both included and excluded: {', '.join(sorted(overlap))}")
    unknown = (included.keys() | excluded.keys()) - records.keys()
    if unknown:
        raise ValueError(f"Unknown scope IDs: {', '.join(sorted(unknown))}")
    reviewers = [reviewer.strip().casefold() for reviewer in manifest["reviewers"]]
    if len(reviewers) != len(set(reviewers)):
        raise ValueError("Duplicate reviewer names")
    for row in unique_index(manifest["prior_decisions"], "prior_decisions").values():
        if row["id"] not in included:
            raise ValueError(f"Prior decision outside included scope: {row['id']}")
    return included, excluded


def build_review(repo, manifest, compare_to="HEAD", *, preflight=False, assessments=None):
    schema = json.loads((ROOT / "schemas/review-manifest.schema.json").read_text(encoding="utf-8"))
    error = next(Draft202012Validator(schema).iter_errors(manifest), None)
    if error:
        location = ".".join(map(str, error.absolute_path)) or "manifest"
        raise ValueError(f"{location}: invalid manifest ({error.validator})")

    sha = manifest["source_sha"]
    comparison = git(repo, "rev-parse", "--verify", "--end-of-options", f"{compare_to}^{{commit}}").decode().strip()
    with TemporaryDirectory(prefix="bioprocess-review-") as directory:
        root = Path(directory)
        fixtures = snapshot(repo, root, sha)
        documents = {name: load_yaml(root / f"catalog/{name}.yaml") for name in COLLECTIONS}
        if {doc["catalog_version"] for doc in documents.values()} != {manifest["catalog_version"]}:
            raise ValueError("Manifest catalog_version does not match the pinned catalog collections")
        catalog = {name: unique_index(doc[name], name) for name, doc in documents.items()}
        datasets, refs = load_datasets(root)
        # Check only the selected, distributable inputs. The result verifier
        # still checks the digests for the complete recorded result batch.
        review = assemble(root, manifest, catalog, datasets, refs)
        if preflight or assessments is not None:
            schema_dir = ROOT / "schemas"
            findings = review_preflight.collect(review, catalog, schema_dir)
            if assessments is not None:
                findings.extend(review_preflight.import_assessments(review, assessments, schema_dir))
            review["preflight"] = {"version": 1, "source_sha": sha, "findings": findings}

    paths = ["catalog", PAIRS, "review/decisions", *sorted(BENCHMARK_FILES | fixtures)]
    drift = bool(git(repo, "diff", "--name-only", sha, comparison, "--", *paths))
    revision_status = ("current" if sha == comparison else
                       "evidence-drift" if drift else "different-commit-same-evidence")
    review["revision"] = {"comparison_sha": comparison, "status": revision_status}
    if "preflight" in review:
        review["preflight"]["revision_status"] = revision_status
    if drift:
        review["advisory_findings"].append({"code": "evidence-drift"})
    return review


def assemble(root, manifest, catalog, datasets, refs):
    questions, instances, evaluations = (catalog[key] for key in ("questions", "instances", "evaluations"))
    records = questions | instances
    included, excluded = validate_manifest(manifest, records)
    prior = {row["id"]: row for row in manifest["prior_decisions"]}
    by_question = instance_groups(instances.values())
    by_instance = {}
    withheld = set()
    for instance_id, instance in sorted(instances.items()):
        question_id = instance["question_id"]
        evaluation = evaluations.get(instance["evaluation_id"])
        if question_id not in questions or evaluation is None or evaluation["instance_id"] != instance_id:
            raise ValueError(f"Invalid parent or reciprocal evaluation reference for {instance_id}")
        by_instance[instance_id] = evaluation
        ref = evaluation.get("dataset_ref")
        if ref and datasets.get(refs.get(ref), {}).get("distribution") != "public":
            withheld.add(instance_id)

    pairs = defaultdict(list)
    pair_document = load_yaml(root / PAIRS)
    for pair in pair_document["assessments"]:
        left, right = pair["left_id"], pair["right_id"]
        if left == right or left not in questions or right not in questions:
            raise ValueError("Invalid pair assessment question reference")
        pairs[left].append((right, pair))
        pairs[right].append((left, pair))

    selected = set(included) & instances.keys()
    for question_id in included.keys() & questions.keys():
        selected.update(item["id"] for item in by_question[question_id])
    selected.difference_update(excluded)

    qualification_questions = [
        {**question, "instances": [
            {**item, "evaluation": by_instance[item["id"]]}
            for item in by_question[question_id]
        ]}
        for question_id, question in questions.items()
    ]
    qualification = load_qualification(root, datasets, qualification_questions)
    qualifications = qualification["by_instance"] if qualification else {}
    frozen = load_frozen_qualification(root, qualification_questions)
    frozen_by_instance = {row["sqi"]: row for row in frozen["contexts"]} if frozen else {}

    runner_inputs = defaultdict(list)
    for instance_id in sorted(selected - withheld):
        evaluation = by_instance[instance_id]
        ref = evaluation.get("dataset_ref")
        dataset = datasets.get(refs.get(ref), {})
        runner = evaluation.get("runner")
        if (evaluation["execution_status"] == "executed-synthetic" and runner in RUNNERS
                and dataset.get("source_type") == "synthetic" and dataset["available"]
                and ref == dataset["path"]):
            runner_inputs[runner].append(evaluation)
    results = {runner: read_results(root, runner, rows) for runner, rows in runner_inputs.items()}

    def link(path):
        return f"{REPOSITORY}/blob/{manifest['source_sha']}/{quote(path)}"

    instance_packets = {}
    for instance_id in sorted(selected):
        instance, evaluation = instances[instance_id], by_instance[instance_id]
        if instance_id in withheld:
            instance_packets[instance_id] = {
                "instance": {key: instance[key] for key in ("id", "question_id", "review_status")},
                "evaluation": {"id": evaluation["id"], "execution_status": evaluation["execution_status"]},
                "execution": {"status": "withheld"},
                "sources": {},
            }
            continue

        evaluation_view = public_plan(evaluation)
        evaluation_view.pop("dataset_ref", None)
        result = results.get(evaluation.get("runner"), {}).get(instance_id)
        if evaluation["execution_status"] == "planned":
            execution = {"status": "planned"}
        elif result and result["status"] != "unverified":
            execution = {**result, "runner_source": link(result["provenance"]["runner"])}
        else:
            execution = {"status": "unverified" if result else "missing"}
        # Shared source files could expose other restricted rows. Raw CSV,
        # batch results, and sidecar links are omitted from export entirely.
        sources = {} if withheld else {
            "instance": link("catalog/instances.yaml"),
            "evaluation": link("catalog/evaluations.yaml"),
        }
        instance_packets[instance_id] = {
            "instance": instance, "evaluation": evaluation_view,
            "execution": execution, "sources": sources,
            "dataset_id": refs.get(evaluation.get("dataset_ref")),
        }
        if instance_id in frozen_by_instance:
            instance_packets[instance_id]["frozen_qualification"] = frozen_by_instance[instance_id]
        if instance_id in qualifications:
            instance_packets[instance_id]["qualification"] = qualifications[instance_id]

    queue, packets, findings = [], {}, []
    for record_id in sorted(included):
        is_question = record_id in questions
        question_id = record_id if is_question else instances[record_id]["question_id"]
        question = questions[question_id]
        objective_id, domain_ids = question["objective_id"], question["domain_ids"]
        pattern_ids = question["pattern_ids"] if is_question or record_id in withheld else instances[record_id]["pattern_ids"]
        row = {
            "id": record_id, "kind": "SQ" if is_question else "SQI", "question_id": question_id,
            "objective_id": objective_id, "domain_ids": domain_ids, "pattern_ids": pattern_ids,
            "review_status": records[record_id]["review_status"],
        }
        if record_id not in withheld:
            row["question_preview"] = " ".join(records[record_id]["question"].split())[:160]
        queue.append(row)
        related = [
            {"assessment": pair, "assessment_status": pair_document["status"], "question": questions[other]}
            for other, pair in sorted(pairs[question_id], key=lambda match: match[0])
            if other not in excluded
        ]
        packet_instances = [item["id"] for item in by_question[question_id]] if is_question else [record_id]
        linked = [instance_packets[key] for key in packet_instances if key in instance_packets]
        packet_sources = {
            "classification": {key: link(f"catalog/{key}.yaml") for key in ("objectives", "domains", "patterns")},
        }
        if question_id not in excluded:
            packet_sources["question"] = link("catalog/questions.yaml")
        if related and not any(other in excluded for other, _ in pairs[question_id]):
            packet_sources["assessments"] = link(PAIRS)
        packets[record_id] = {
            "catalog_records": {
                "question": question if question_id not in excluded else None,
                "objective": catalog["objectives"][objective_id],
                "domains": [catalog["domains"][key] for key in domain_ids],
                "patterns": [catalog["patterns"][key] for key in pattern_ids],
                "related_questions": related,
                "instances": linked,
            },
            "prior_decision": prior.get(record_id) if record_id not in withheld else None,
            "sources": packet_sources,
        }
        for item in linked:
            status = item["execution"]["status"]
            if status in {"missing", "unverified", "withheld", "verified-fail"}:
                findings.append({"id": record_id, "instance_id": item["instance"]["id"], "code": status})

    session = {
        **manifest,
        "scope": {key: [
            {"id": row["id"], "rationale": None} if row["id"] in withheld else row
            for row in sorted(manifest["scope"][key], key=lambda row: row["id"])
        ] for key in ("include", "exclude")},
        "prior_decisions": [prior[key] for key in sorted(prior.keys() - withheld)],
    }
    return {"version": 1, "session": session, "queue": queue, "packets": packets, "advisory_findings": findings}


def filter_queue(review, args):
    queue = [
        row for row in review["queue"]
        if (args.kind is None or row["kind"] == args.kind)
        and (args.objective is None or row["objective_id"] == args.objective)
        and (args.domain is None or args.domain in row["domain_ids"])
        and (args.review_status is None or row["review_status"] == args.review_status)
    ]
    return select_queue(review, queue)


def select_queue(review, queue):
    ids = {row["id"] for row in queue}
    result = {
        **review, "queue": queue, "packets": {key: review["packets"][key] for key in sorted(ids)},
        "advisory_findings": [row for row in review["advisory_findings"] if "id" not in row or row["id"] in ids],
    }

    if "preflight" in review:
        result["preflight"] = {
            **review["preflight"],
            "findings": [item for item in review["preflight"]["findings"] if item["id"] in ids],
        }
    return result


def json_text(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def browser_payload(data):
    """Encode JSON and enforce the same structural limits as the explorer."""
    nodes = 0

    def visit(value, depth=0):
        nonlocal nodes
        nodes += 1
        if depth > 24 or nodes > MAX_BROWSER_NODES:
            raise ValueError("Browser JSON exceeds its structural limit")
        if isinstance(value, str) and len(value.encode("utf-16-le")) > 40000:
            raise ValueError("Browser JSON contains a string longer than 20,000 code units")
        if isinstance(value, (dict, list)):
            for child in (value.values() if isinstance(value, dict) else value):
                visit(child, depth + 1)

    payload = (json_text(data) + "\n").encode("utf-8")
    if len(payload) > MAX_BROWSER_BYTES:
        raise ValueError("Browser JSON exceeds 5 MiB")
    visit(data)
    return payload


def hosted_bundle(review):
    """Keep the v1 session and queue in the index, with one complete packet per chunk."""
    if review["revision"]["status"] != "current":
        raise ValueError("Hosted review requires the pinned SHA to match the comparison commit")
    if len(review["queue"]) > 1000:
        raise ValueError("Browser review queue exceeds 1,000 records")
    index = {key: value for key, value in review.items() if key != "packets"}
    index["version"] = 2
    index["chunks"] = {}
    files = {}
    for record_id, packet in review["packets"].items():
        payload = browser_payload({"id": record_id, "source_sha": review["session"]["source_sha"],
                                   "packet": packet})
        digest = sha256(payload).hexdigest()
        index["chunks"][record_id] = digest
        files[f"{digest}.json"] = payload
    files["index.json"] = browser_payload(index)
    return files


def offline_batches(review, manifest):
    """Yield independent v1 manifests and packets with identical per-record evidence."""
    def subset(queue, number):
        ids = {row["id"] for row in queue}
        batch = select_queue(review, queue)
        def session(source):
            return {
                **source, "name": f"{source['name']} (batch {number})",
                "scope": {**source["scope"],
                          "include": [row for row in source["scope"]["include"] if row["id"] in ids]},
                "prior_decisions": [row for row in source["prior_decisions"] if row["id"] in ids],
            }

        batch["session"] = session(review["session"])
        return session(manifest), browser_payload(batch)

    queue = review["queue"]
    start = 0
    number = 1
    while start < len(queue):
        # The size and node count grow monotonically as records are added.
        low, high = start + 1, min(len(queue), start + 1000)
        best = None
        while low <= high:
            end = (low + high) // 2
            try:
                best = subset(queue[start:end], number)
            except ValueError:
                high = end - 1
            else:
                low = end + 1
        if best is None:
            raise ValueError(f"Complete evidence for {queue[start]['id']} exceeds browser limits")
        batch_manifest, payload = best
        yield f"batch-{number:03d}-manifest.json", (json_text(batch_manifest) + "\n").encode("utf-8")
        yield f"batch-{number:03d}-packet.json", payload
        start += len(batch_manifest["scope"]["include"])
        number += 1


def markdown(review):
    lines = [
        "# Scientific review preview", "", f"Revision **{review['revision']['status']}**", "",
        "## Queue", "", "| ID | Objective | Domains | Review status | Execution |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in review["queue"]:
        packet = review["packets"][row["id"]]
        execution = ", ".join(item["execution"]["status"] for item in packet["catalog_records"]["instances"])
        cells = (row["id"], row["objective_id"], ", ".join(row["domain_ids"]), row["review_status"], execution or "—")
        lines.append("| " + " | ".join(cells) + " |")
    if not review["queue"]:
        lines.extend(("", "No records match the selected filters."))
    if "preflight" in review:
        preflight = review["preflight"]
        lines.extend(("", "## Preflight findings", "", f"Evidence revision `{preflight['source_sha']}`",
                      f"Revision status **{preflight['revision_status']}**", ""))
        if not preflight["findings"]:
            lines.append("No preflight findings for this selection.")
        for item in preflight["findings"]:
            lines.append(f"- **{item['record_id']} · {item['rule']}** "
                         f"({item['category']}, {item['uncertainty']}). {item['suggested_action']}"
                         if item["rule"] != "imported-advisory" else
                         f"- **{item['record_id']} · imported advisory**. See structured input below.")
        lines.extend(("", *("    " + line for line in json_text(preflight).splitlines())))
    sections = [("Session", review["session"]), ("Revision", review["revision"]),
                ("Advisory findings", review["advisory_findings"]), *review["packets"].items()]
    for title, section in sections:
        lines.extend(("", f"## {title}", ""))
        if title in review["packets"]:
            sources = section["sources"]
            lines.extend(f"- [{name.title()}]({url})" for name, url in sources.items() if isinstance(url, str))
            for item in section["catalog_records"]["instances"]:
                instance_id = item["instance"]["id"]
                links = dict(item["sources"])
                runner_source = item["execution"].get("runner_source")
                if runner_source:
                    links["runner"] = runner_source
                lines.extend(f"- [{instance_id} {name}]({url})" for name, url in links.items())
            lines.append("")
        lines.extend("    " + line for line in json_text(section).splitlines())
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="YAML or JSON review manifest")
    parser.add_argument("--compare-to", default="HEAD", help="Git revision to check for drift (default: HEAD)")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--preflight", action="store_true", help="Run offline checks for the pinned scope")
    parser.add_argument("--assessments", type=Path, help="Explicitly import a local advisory JSON file")
    parser.add_argument("--kind", choices=("SQ", "SQI"))
    parser.add_argument("--objective")
    parser.add_argument("--domain")
    parser.add_argument("--review-status", choices=REVIEW_STATUSES)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--hosted-bundle", type=Path, metavar="DIR",
                        help="Write a hosted review index and on-demand evidence chunks to a new directory")
    output.add_argument("--offline-batches", type=Path, metavar="DIR",
                        help="Write scoped manifest and packet pairs to a new directory")
    args = parser.parse_args()
    destination = args.hosted_bundle or args.offline_batches
    if destination and (args.format != "json" or any(
            value is not None for value in (args.kind, args.objective, args.domain, args.review_status))):
        parser.error("Bundles and batches require an unfiltered JSON review. Set the scope in the manifest.")
    try:
        options = {"preflight": args.preflight}
        if args.assessments:
            options["assessments"] = json.loads(args.assessments.read_text(encoding="utf-8"))
            if options["assessments"] is None:
                raise ValueError("Expected an advisory JSON object")
        manifest = load_yaml(args.manifest)
        review = filter_queue(build_review(ROOT, manifest, args.compare_to, **options), args)
        if destination:
            files = hosted_bundle(review) if args.hosted_bundle else dict(offline_batches(review, manifest))
            destination.mkdir(parents=True)
            for name, payload in files.items():
                (destination / name).write_bytes(payload)
        else:
            print(markdown(review) if args.format == "markdown" else json_text(review))
    except (KeyError, OSError, ValueError, yaml.YAMLError) as error:
        parser.exit(2, f"Review preview failed: {error}\n")


if __name__ == "__main__":
    main()
