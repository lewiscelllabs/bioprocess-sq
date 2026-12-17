"""Check pinned manuscript evidence, identifiers and citations without a corpus bundle."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

PAPERS = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def verify(include_candidate):
    text = (PAPERS / "companion-manuscript.md").read_text()
    supplement = (PAPERS / "companion-supplement.md").read_text()
    files = {}
    skipped = 0
    with (PAPERS / "companion-evidence.tsv").open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            rev, path = row["commit"], row["path"]
            require(row["status"] in {"accepted", "candidate"}, path)
            require(re.fullmatch("[a-f0-9]{40}", rev) and f"/{rev}/{path})" in supplement, path)
            if row["status"] == "candidate" and not include_candidate:
                skipped += 1
                continue
            blob = subprocess.check_output(["git", "show", f"{rev}:{path}"], cwd=PAPERS.parent)
            require(hashlib.sha256(blob).hexdigest() == row["sha256"], path)
            require(path not in files, path)
            files[path] = blob
    print(f"Verified {len(files)} file digests. Candidate files skipped: {skipped}")

    body, bibliography = text.split("## References\n")
    citations = {int(n) for group in re.findall(r"\[(\d+(?:, \d+)*)\]", body)
                 for n in group.split(", ")}
    numbers = re.findall(r"^(\d+)\. \[", bibliography, re.M)
    require(list(map(int, numbers)) == list(range(1, 30)) == sorted(citations), "Citations")
    matrix = files["docs/literature/companion-review/evidence.md"].decode()
    links = re.findall(r"\]\((https://[^\n]+?)\)\. ", bibliography)
    require(len(set(links)) == 29 and sum(link in matrix for link in links) == 26, "Sources")

    probe = files["papers/VALIDATION.md"].decode()
    reused, proposals = probe.split("### 4.3 ")[1].split("### 4.4 ")
    ids = re.findall(r"SQ-\d{4}", reused)
    proposed = re.findall(r"^\| #(\d+) \|", proposals.split("## 5.")[0], re.M)
    require(len(set(ids)) == len(ids) == 78 and len(set(proposed)) == len(proposed) == 11,
            "Original mapping")
    index = csv.DictReader(files["docs/instance_index.tsv"].decode().splitlines(), delimiter="\t")
    parents = {r["SQI"]: r["SQ"] for r in index}
    require(len(parents) == 286 and len(set(parents.values())) == 221, "Catalog")
    require(set(ids) <= set(parents.values()), "Probe references")

    portfolio = json.loads(files["review/terroir/miaybe-portfolio-evidence.json"])
    records = portfolio["records"]
    matched = set()
    for r in records:
        sqi = r["sqi"]
        require(parents[sqi] == r["question"], sqi)
        if r["status"] == "answered":
            require(r["verification"]["status"] == "matched", sqi)
            matched.add(sqi)
        else:
            require(r["status"] == "abstained" and r["result"] is None, sqi)
        outcome = "Matched" if sqi in matched else "Abstained"
        prefix = rf"^\| {parents[sqi][-4:]} \| {sqi[-4:]}∗? \| [^|]+ \| {outcome} \|"
        require(re.search(prefix, supplement, re.M), sqi)
    require(len(records) == len({r["question"] for r in records}) == 25, "Selection")
    require(len(matched) == 14, "Independent matches")
    pairs = portfolio["biological"]["records"]
    overlap = {r["sqi"] for r in pairs}
    require(len(overlap) == 4 and overlap <= matched, "Biological overlap")
    require(len({(r["sqi"], r["view"]) for r in pairs}) == len(pairs) == 12, "Pairs")
    for r in pairs:
        metrics = r["verification"]["metrics"]
        require(metrics["matched"] == metrics["compared"] == 12, r["sqi"])

    cases = json.loads(files["review/compositions/use-cases.json"])["use_cases"]
    children = [c for case in cases for c in case["constituents"]]
    require((len(cases), len(children), len({c["sq"] for c in children})) == (6, 39, 36),
            "Curated compositions")
    require(all(parents[c["sqi"]] == c["sq"] for c in children), "Composition parents")
    require(len({c["sqi"] for c in children} & {r["sqi"] for r in records}) == 3, "Overlap")
    if "review/terroir/reuse-assessment.json" in files:
        reuse = json.loads(files["review/terroir/reuse-assessment.json"])
        summary = reuse["summary"]
        any_sq = {parents[i] for i in matched}
        all_sq = any_sq - {parents[i] for i in set(parents) - matched}
        require(len(any_sq) == summary["matched_any_sq"] == 14, "Any-instance count")
        require(len(all_sq) == summary["matched_all_sq"] == 9, "All-instance count")
        require(summary["untested"] == len(parents) - len(records) == 261, "Untested")
    print("Citation numbering, probe, selected outcomes, overlap and compositions agree.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-candidate", action="store_true",
                        help="Also check pending files if their Git objects are present.")
    verify(parser.parse_args().include_candidate)
