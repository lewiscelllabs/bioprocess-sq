"""Build and validate the local concept-vector index for the catalog explorer."""
import hashlib
import json
from pathlib import Path
import re

VERSION = 1
MODEL = Path(__file__).resolve().parents[1] / "explorer" / "semantic-model.json"


def digest(value):
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def normalize(text):
    return " " + " ".join(re.findall(r"[a-z0-9]+", text.lower(), re.ASCII)) + " "


def embed(text, axes):
    normalized = normalize(text)
    return [int(any(normalize(term) in normalized for term in terms)) for terms in axes]


def build_semantic_index(questions, cache=None):
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    axes = list(model["axes"].values())
    documents = [
        [sq["id"], sq["question"], [child["question"] for child in sq["instances"]]]
        for sq in questions
    ]
    identity = {
        "version": VERSION,
        "model_revision": digest(model),
        "input_digest": digest(documents),
    }
    if cache is not None:
        if any(cache.get(key) != value for key, value in identity.items()):
            raise ValueError("stale semantic index (catalog, model or index format changed)")
        rows = cache.get("rows")
        if not isinstance(rows, dict) or rows.keys() != {row[0] for row in documents}:
            raise ValueError("invalid semantic index IDs")
        for sq_id, _, children in documents:
            vectors = rows[sq_id]
            if not isinstance(vectors, list) or len(vectors) != len(children) + 1:
                raise ValueError(f"invalid semantic index vector count for {sq_id}")
            for vector in vectors:
                if (not isinstance(vector, list) or len(vector) != len(axes)
                        or any(type(bit) is not int or bit not in (0, 1) for bit in vector)):
                    raise ValueError(f"invalid semantic index vector for {sq_id}")
        if cache.get("rows_digest") != digest(rows):
            raise ValueError("semantic index vectors failed integrity check")
    else:
        rows = {sq_id: [embed(text, axes) for text in [question, *children]]
                for sq_id, question, children in documents}
    return {
        **identity, "name": model["name"], "license": model["license"],
        "axes": axes, "rows": rows, "rows_digest": digest(rows),
    }
