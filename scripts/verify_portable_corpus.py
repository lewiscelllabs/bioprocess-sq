#!/usr/bin/env python3
"""Verify the public content inventory of the V1 freeze with the standard library."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zlib

ASSEMBLY = Path(__file__).resolve().parents[1] / "benchmarks/synthetic/assembly"
RECEIPT = ASSEMBLY / "freeze-receipt.json"
MANIFEST = ASSEMBLY / "portable-content-manifest.json"
# The public Explorer aggregate has a repository path and a staging alias.
# No other file under runner/ is read, and the staging alias is not indexed.
AGGREGATE = "benchmarks/synthetic/assembly/freeze-explorer-summary.json"
STAGED_AGGREGATE = "runner/explorer-summary.json"
ANALYST_PATH = re.compile(
    r"analyst/(?:tables/[A-Za-z0-9._-]+/part-[0-9]+\.jsonl\.gz"
    r"|modalities/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/(?:axes\.json|part-[0-9]+\.jsonl\.gz)"
    r"|metadata/rna-offsets\.json)"
)
SHA256 = re.compile(r"[a-f0-9]{64}")


def regular_file(root, relative):
    path = root
    for part in PurePosixPath(relative).parts:
        path /= part
        if path.is_symlink():
            raise ValueError("symlink in payload path")
    if not path.is_file():
        raise ValueError("missing regular file")
    return path


def payload_role(relative):
    if relative == AGGREGATE:
        return "published-aggregate"
    if ANALYST_PATH.fullmatch(relative) and not {".", ".."}.intersection(relative.split("/")):
        return "analyst"
    raise ValueError(f"Path outside the portable allowlist: {relative}")


def content_identity(path, relative, limit):
    """Hash exact canonical bytes and count records without reserializing."""
    digest = sha256()
    if relative.endswith(".gz"):
        size = rows = 0
        tail = b""
        with gzip.open(path, "rb") as stream:
            for block in iter(lambda: stream.read(65536), b""):
                size += len(block)
                if size > limit:
                    raise ValueError("uncompressed payload exceeds expected size")
                digest.update(block)
                rows += block.count(b"\n")
                tail = block[-1:]
        if tail != b"\n":
            raise ValueError("JSONL payload lacks its final newline")
        return digest.hexdigest(), size, rows

    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("JSON payload exceeds expected size")
    document = json.loads(raw)
    if relative.endswith("/axes.json"):
        rows = len(document["assay_ids"])
    elif relative.endswith("/rna-offsets.json"):
        rows = len(document)
    else:
        rows = 1
    return sha256(raw).hexdigest(), len(raw), rows


def check_manifest(manifest, receipt):
    if (set(manifest) != {"schema_version", "freeze_id", "freeze_manifest_sha256", "payloads"}
            or manifest["schema_version"] != "1.0.0"
            or manifest["freeze_id"] != receipt["id"]
            or manifest["freeze_manifest_sha256"] != receipt["manifest"]["sha256"]):
        raise ValueError("Portable manifest does not identify the pinned freeze")
    entries = {}
    for item in manifest["payloads"]:
        if (set(item) != {"path", "role", "content_sha256", "inflated_bytes", "rows"}
                or item["role"] != payload_role(item["path"])
                or not SHA256.fullmatch(item["content_sha256"])
                or any(type(item[key]) is not int or item[key] <= 0 for key in ("inflated_bytes", "rows"))):
            raise ValueError("Invalid portable payload record")
        if item["path"] in entries:
            raise ValueError("Duplicate portable payload path")
        entries[item["path"]] = item
    if (AGGREGATE not in entries
            or entries[AGGREGATE]["content_sha256"] != receipt["offline_explorer_summary_sha256"]
            or sum(path.endswith(".gz") for path in entries) != receipt["gzip_shards"]
            or sum(item["inflated_bytes"] for item in entries.values() if item["role"] == "analyst")
            != receipt["measurements"]["actuals"]["max_inflated_analyst_bytes"]):
        raise ValueError("Portable inventory disagrees with the freeze receipt")
    return entries


def verify(bundle, entries):
    """Return per-payload outcomes without reading the private freeze manifest."""
    for relative, item in sorted(entries.items()):
        staged = STAGED_AGGREGATE if relative == AGGREGATE else relative
        try:
            path = regular_file(bundle, staged)
            expected = (item["content_sha256"], item["inflated_bytes"], item["rows"])
            if content_identity(path, relative, item["inflated_bytes"]) != expected:
                raise ValueError("content digest, byte count or row count differs")
        except (OSError, EOFError, ValueError, KeyError, TypeError, zlib.error) as error:
            yield relative, str(error)
        else:
            yield relative, None

    analyst = bundle / "analyst"
    if analyst.is_symlink():
        return
    for path in sorted(analyst.rglob("*")):
        relative = path.relative_to(bundle).as_posix()
        if relative not in entries and (path.is_symlink() or not path.is_dir()):
            yield relative, "unexpected analyst payload"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    try:
        entries = check_manifest(json.loads(MANIFEST.read_bytes()), json.loads(RECEIPT.read_bytes()))
        results = list(verify(args.bundle, entries))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"FAIL portable manifest: {error}\n")
    for path, error in results:
        print(f"FAIL {path}: {error}" if error else f"PASS {path}")
    failures = sum(error is not None for _, error in results)
    print(f"{len(results) - failures}/{len(results)} portable payload checks passed")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
