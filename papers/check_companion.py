"""Check pinned manuscript evidence, identifiers and citations without a corpus bundle."""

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


def verify():
    text = (PAPERS / "companion-manuscript.md").read_text()
    supplement = (PAPERS / "companion-supplement.md").read_text()
    files = {}
    with (PAPERS / "companion-evidence.tsv").open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            rev, path = row["commit"], row["path"]
            require(row["status"] == "accepted", path)
            require(re.fullmatch("[a-f0-9]{40}", rev) and f"/{rev}/{path})" in supplement, path)
            blob = subprocess.check_output(["git", "show", f"{rev}:{path}"], cwd=PAPERS.parent)
            require(hashlib.sha256(blob).hexdigest() == row["sha256"], path)
            require(path not in files, path)
            files[path] = blob
    print(f"Verified {len(files)} file digests.")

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
    reuse = json.loads(files["review/terroir/reuse-assessment.json"])
    summary = reuse["summary"]
    require(summary["attempted"] == len(records) and summary["matched"] == len(matched)
            and summary["abstained"] == len(records) - len(matched), "Figure 3C")
    roles = {e["id"]: e["role"] for e in
             json.loads(files["review/miaybe-proposal/provisional-specification.json"])["elements"]}
    satisfied = {r["sqi"]: {roles[key] for key, counts in r["reporting"]["per_role"].items()
                            if counts.get("candidate-satisfied")}
                 for r in records if r["sqi"] in matched}
    any_sq = {parents[i] for i in matched}
    all_sq = any_sq - {parents[i] for i in set(parents) - matched}
    require(len(any_sq) == summary["matched_any_sq"] == 14, "Any-instance count")
    require(len(all_sq) == summary["matched_all_sq"] == 9, "All-instance count")
    require(summary["untested"] == len(parents) - len(records) == 261, "Untested")
    expected = {"automatic": 897, "existing": 740, "derived": 6, "external": 0, "manual": 0}
    require(reuse["pathway_occurrences"] == expected, "Acquisition counts")
    manual = [c["pathways"]["manual"] for c in reuse["controls"]
              if c["control"] == "explicit-known-declarations" and c["outcome"] == "ready"]
    require(len(manual) == 4 and sum(manual) == 217, "Manual fallback controls")
    projected = json.loads(files["review/miaybe-proposal/assessment.json"])["portfolios"]
    for prior, current in zip(projected, reuse["portfolios"], strict=True):
        q = prior["candidate_projection"]
        require(q == current["projection"], "Historical projection changed")
        count = len(matched - set(prior["uncovered_sqi"]))
        require(count == current["projected_and_matched"], "Intersection with recovery")
        contained = sum(used <= set(prior["roles"]) for used in satisfied.values())
        require(contained == current["matched_with_observed_used_roles_contained"], "Role containment")
        columns = (current["role_count"], current["burden"], q["any_sq"], q["all_catalog_sq"],
                   q["sqis"], count, contained)
        require("| " + " | ".join(map(str, columns)) + " |" in supplement, "Table S5")
        if current["role_count"] == 7:
            require((current["burden"], count, contained) == (9, 13, 14), "Figure 3D")
            require(matched & set(prior["uncovered_sqi"]) == {"SQI-0011"}, "Elbow discrepancy")
    for stem in ("sq-requirement-counts", "annotation-field-support", "coverage-versus-burden"):
        for ext, source in (("png", text), ("pdf", supplement)):
            rel = f"figures/publication/{stem}.{ext}"
            require((PAPERS / rel).is_file() and f"]({rel})" in source, rel)
    print("Citations, probe, outcomes, compositions, figure links and Table S5 agree.")


if __name__ == "__main__":
    verify()
