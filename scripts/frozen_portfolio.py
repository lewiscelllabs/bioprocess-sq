"""Resolve the scientific denominator from Git, independent of the checkout."""
from pathlib import Path
import subprocess

if __package__:
    from .catalog_yaml import safe_load
else:
    from catalog_yaml import safe_load

ROOT = Path(__file__).resolve().parents[1]
V1 = "95b6d11cb7ebdc3f0b9634b53038e535495b6dfe"


def git_text(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root,
                                   encoding="utf-8", stderr=subprocess.PIPE)


def frozen_records(pin, root=ROOT):
    if pin["commit"] != V1 or git_text(root, "rev-parse", V1 + ":catalog").strip() != pin["catalog_tree"]:
        raise ValueError("Unexpected V1 catalog commit or tree")
    records = {}
    for key in ("questions", "instances", "evaluations", "patterns"):
        doc = safe_load(git_text(root, "show", f"{V1}:catalog/{key}.yaml"))
        rows = {row["id"]: row for row in doc[key]}
        if doc["catalog_version"] != pin["catalog_version"]:
            raise ValueError("Unexpected V1 catalog version")
        if len(rows) != pin[key] or len(rows) != len(doc[key]):
            raise ValueError(f"catalog pin {key}={pin[key]} but frozen catalog holds {len(rows)} distinct IDs")
        records[key] = rows
    return records
