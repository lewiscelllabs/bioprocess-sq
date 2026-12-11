"""Retrieve literature candidates for review using a frozen bibliographic inventory."""
import argparse
from collections import Counter
import csv
import json
from math import log
from pathlib import Path
import re

from export_literature_priority_scores import PROTOCOL_DIR, SCORE_DIR, read_yaml
from literature_priorities import load_catalog


STOP_WORDS = set(
    "a an and are as at be been by can cell cells culture cultures for from has have how in is it "
    "of on or our process specified study than that the their these this through to under using was "
    "we were what when where which while who will with would".split()
)


def terms(value):
    return [
        token for token in re.findall(r"[a-z][a-z0-9-]{2,}", value.lower())
        if token not in STOP_WORDS
    ]


def rank(questions, publications, *, limit=5):
    documents = {
        pmid: Counter(terms(row.get("title") or "") * 2 + terms(row.get("abstract") or ""))
        for pmid, row in publications.items()
    }
    frequencies = Counter(word for document in documents.values() for word in document)
    size = len(documents)
    inverse = {word: log((size + 1) / (frequency + 1)) for word, frequency in frequencies.items()}
    for sq, question in sorted(questions.items()):
        signature = question["signature"]
        query = [question["question"], signature.get("target_or_estimand"), signature.get("comparator")]
        query_terms = set(terms(" ".join(value for value in query if isinstance(value, str))))
        scores = []
        for pmid, document in documents.items():
            shared = sorted(query_terms & document.keys())
            score = sum(inverse[word] * (1 + log(document[word])) for word in shared)
            if score:
                scores.append((score, pmid))
        yield sq, [pmid for _, pmid in sorted(scores, key=lambda item: (-item[0], item[1]))[:limit]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path, help="Local JSON record map with pmid, title and abstract")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    protocol = read_yaml(PROTOCOL_DIR / "protocol.yaml")
    questions = load_catalog(protocol["catalog_commit"], "questions")
    assessments = read_yaml(SCORE_DIR / "assessments.yaml")["assessments"]
    with (PROTOCOL_DIR / "run/screening.tsv").open(encoding="utf-8", newline="") as file:
        eligible = {
            row["pmid"] for row in csv.DictReader(file, delimiter="\t")
            if row["pmid"] and row["disposition"] != "excluded_preliminary"
        }
    raw_metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    publications = {
        str(row["pmid"]): row for row in raw_metadata.values()
        if str(row.get("pmid")) in eligible
    }
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["sq_id", "confirmed_pmids", "ambiguous_pmids", "lexical_review_candidates"])
        for sq, pmids in rank(questions, publications):
            reviewed = assessments.get(sq, {}).get("mappings", {})
            confirmed = sorted(str(pmid) for pmid, row in reviewed.items() if row["status"] == "matched")
            ambiguous = sorted(str(pmid) for pmid, row in reviewed.items() if row["status"] == "ambiguous")
            remaining = [pmid for pmid in pmids if pmid not in confirmed and pmid not in ambiguous]
            writer.writerow([sq, ";".join(confirmed), ";".join(ambiguous), ";".join(remaining)])


if __name__ == "__main__":
    main()
