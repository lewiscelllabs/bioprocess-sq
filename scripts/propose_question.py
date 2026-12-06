"""Local admission candidate retrieval and review prompt."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re

import yaml


STOP_WORDS = set(
    "what which how is are does do a an the specified defined in of for to with from "
    "under within and or on across among between at as by given relative based".split()
)


def tokens(text):
    text = re.sub(r"\bvcd\b", "viable cell density", text.lower())
    text = re.sub(r"\b(?:peak|maximal)\b", "maximum", text)
    return set(re.findall(r"[a-z0-9]+", text)) - STOP_WORDS


class CandidateIndex:
    def __init__(self, questions):
        self.questions = [(row, tokens(row["question"])) for row in questions]
        frequencies = Counter(token for _, terms in self.questions for token in terms)
        self.weights = {
            term: (math.log((len(self.questions) + 1) / (count + 1)) + 1) ** 2
            for term, count in frequencies.items()
        }
        self.unknown_weight = (math.log(len(self.questions) + 1) + 1) ** 2

    def weight(self, terms):
        return math.fsum(self.weights.get(term, self.unknown_weight) for term in terms)

    def rank(self, text, limit=10, exclude=()):
        query = tokens(text)
        query_weight = max(1, self.weight(query))
        matches = [
            (row, self.weight(query & terms) / math.sqrt(query_weight * max(1, self.weight(terms))))
            for row, terms in self.questions if row["id"] not in exclude
        ]
        return sorted(matches, key=lambda match: -match[1])[:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    questions = yaml.safe_load((root / "catalog/questions.yaml").read_text())["questions"]
    matches = CandidateIndex(questions).rank(args.question, max(1, args.top))
    print(json.dumps({
        "candidate": args.question,
        "retrieval": "lexical only; review additional candidates by objective/domain",
        "candidates": [
            {"id": row["id"], "question": row["question"], "signature": row["signature"],
             "retrieval_score": round(score, 4)}
            for row, score in matches
        ],
        "review_instruction": (
            "Compare candidate (left) to catalog question (right). Return relation equivalent, narrower, "
            "broader, partial_overlap, or distinct; rationale by signature dimensions, assumptions, "
            "uncertainties, and recommended disposition. Narrower means the candidate is a strict "
            "specialization of the catalog question; broader is the reverse. Treat a different "
            "estimand/evidence standard as distinct even when data overlap. Require human adjudication "
            "before admission. No automatic merge."
        ),
    }, indent=2))


if __name__ == "__main__":
    main()
