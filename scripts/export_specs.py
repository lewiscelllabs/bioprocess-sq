#!/usr/bin/env python3
"""Build/verify a local, exact-revision scientific contract bundle (#298)."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from catalog_yaml import safe_load
from evaluation_contract import load_contracts, public_projection, schema_errors
from explorer_disclosure import public_plan

ROOT = Path(__file__).resolve().parents[1]
# The accepted M4 handoff is the distribution review boundary for these bytes.
# A later scientific revision must explicitly review/update this allowlist/pin.
ACCEPTED = "3623186714e459ae81c46e3ea2068ff9c6080ab9"
CATALOG = ("objectives", "domains", "patterns", "questions", "instances")
RAW = (
    *(f"catalog/{name}.yaml" for name in CATALOG),
    *(f"schemas/{name}.schema.json" for name in CATALOG),
    "catalog/supporting.yaml",
    "review/requirements/registry.json",
    "review/requirements/registry.schema.json",
    *("review/miaybe-proposal/" + name for name in (
        "provisional-specification.json", "provisional-specification.schema.json",
        "provisional-examples.json", "reporting-interface.json",
        "reporting-interface.schema.json", "specification.json",
        "specification.schema.json", "semantic-profile.json",
        "harmonization-examples.json", "harmonization-examples.schema.json")),
    "review/terroir/core-contract.json",
    "schemas/terroir/core.sql", "schemas/terroir/views.sql",
    "review/terroir/semantic-mapping.json",
    "review/terroir/analytical-bindings.yaml",
    "review/terroir/corpus-binding.json",
    "review/terroir/miaybe-portfolio-bindings.json",
    "review/compositions/use-cases.json",
    "synthetic/miaybe-demo/source-mappings.json",
    "synthetic/miaybe-demo/long.json", "synthetic/miaybe-demo/wide.json",
    "docs/miaybe-demonstrator.md",
)
PROJECTED = (
    "catalog/evaluations.yaml",
    "benchmarks/evaluation/templates.yaml",
    "benchmarks/execution/templates.yaml",
)
README = "docs/specification-export.md"


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def identity(root, tag):
    """Only an exact local tag at HEAD or an explicitly named SHA preview."""
    head = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    if tag:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", tag) or tag.startswith("dev-"):
            raise ValueError("SPEC_TAG must be a single release-tag path component (not dev-*)")
        try:
            pinned = git(root, "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}").decode().strip()
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"No exact local Git tag: {tag}") from exc
        if pinned != head:
            raise ValueError(f"Tag {tag} resolves to {pinned}, not checkout HEAD {head}")
    if git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Source checkout must be clean (including untracked files)")
    return {
        "kind": "tag-pinned" if tag else "development-preview",
        "release_tag": tag or None,
        "source_sha": head,
        "namespace": tag or f"dev-{head}",
    }


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True,
                       allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return sha256(value).hexdigest()


def source(root, path, *, accepted=True):
    file = root / path
    if not file.is_file() or file.is_symlink():
        raise ValueError(f"Missing or nonregular source: {path}")
    value = file.read_bytes()
    if value != git(root, "show", f"HEAD:{path}"):
        raise ValueError(f"Checkout source drift: {path}")
    if accepted and value != git(root, "show", f"{ACCEPTED}:{path}"):
        raise ValueError(f"Unreviewed distribution input revision: {path}")
    return value


def payloads(root, revision):
    """Fixed paths; no directory copying or dereferencing of scientific pins."""
    files, inventory = {}, []

    def add(path, origin, raw, content=None):
        files[path] = raw if content is None else content
        inventory.append({
            "path": path, "sha256": digest(files[path]), "source_path": origin,
            "source_sha256": digest(raw),
            "representation": "original" if content is None else "allowlisted-projection",
        })

    for path in RAW:
        add(path, path, source(root, path))
    # The EVAL source contains fixture oracles and answer-bearing acceptance
    # criteria. Preserve IDs/protocols, not those payloads (even legacy public ones).
    raw = source(root, PROJECTED[0])
    catalog = safe_load(raw)
    evaluations = []
    for row in catalog["evaluations"]:
        item = public_plan(row)
        for key in ("oracle", "oracle_status", "tolerance", "dataset_ref"):
            item.pop(key, None)
        if row["execution_status"] != "planned":
            item.pop("acceptance_criterion", None)
        evaluations.append(item)
    add("catalog/evaluations.public.json", PROJECTED[0], raw,
        json_bytes({**{key: catalog[key] for key in ("schema_version", "catalog_version", "status")},
                    "evaluations": evaluations}))
    for path in PROJECTED[1:]:
        raw = source(root, path)
        # Reuse the existing reviewed template/binding projection; deliberately
        # give it no reference document. Do not ship runner configs or scorer.
        templates = safe_load(raw)
        projection = public_projection(templates, {})
        # Typed analyst input declarations are part of the neutral interface;
        # no runner-zone data, parameter values or free-form input notes.
        for public, original in zip(projection["templates"], templates["templates"], strict=True):
            public["analyst_input_specs"] = [
                {key: item[key] for key in ("name", "type", "required", "withheld_in_test") if key in item}
                for item in original["inputs"] if item["zone"] == "analyst"
            ]
        add(path.replace("templates.yaml", "interface.public.json"), path, raw,
            json_bytes({key: projection[key] for key in (
                "schema_version", "status", "catalog_pin", "templates", "bindings", "coverage")}))
    add("README.md", README, source(root, README, accepted=False))

    version_paths = {
        "scientific_catalog": ("catalog/questions.yaml", "catalog_version"),
        "catalog_schema": ("catalog/questions.yaml", "schema_version"),
        "requirements_registry": ("review/requirements/registry.json", "version"),
        "miaybe_provisional": ("review/miaybe-proposal/provisional-specification.json", "version"),
        "miaybe_reporting_interface": ("review/miaybe-proposal/reporting-interface.json", "version"),
        "miaybe_logical_profile": ("review/miaybe-proposal/semantic-profile.json", "version"),
        "terroir_core": ("review/terroir/core-contract.json", "version"),
        "terroir_semantic": ("review/terroir/semantic-mapping.json", "version"),
        "terroir_analytical_bindings": ("review/terroir/analytical-bindings.yaml", "version"),
        "terroir_corpus_binding": ("review/terroir/corpus-binding.json", "version"),
        "terroir_portfolio_bindings": ("review/terroir/miaybe-portfolio-bindings.json", "version"),
        "miaybe_demo_mapping": ("synthetic/miaybe-demo/source-mappings.json", "version"),
        "miaybe_demo_envelope": ("synthetic/miaybe-demo/long.json", "contract_version"),
        "compositions": ("review/compositions/use-cases.json", "version"),
        "registered_evaluation": ("benchmarks/evaluation/interface.public.json", "schema_version"),
        "registered_execution": ("benchmarks/execution/interface.public.json", "schema_version"),
    }
    versions = {name: safe_load(files[path])[key] for name, (path, key) in version_paths.items()}
    files["manifest.json"] = json_bytes({
        "manifest_version": "1.0.0", **revision,
        "distribution_status": "local-pre-clearance", "distribution_review_sha": ACCEPTED,
        "contracts": versions, "files": sorted(inventory, key=lambda item: item["path"]),
    })
    files["SHA256SUMS"] = "".join(
        f"{digest(files[path])}  {path}\n" for path in sorted(files)
    ).encode("utf-8")
    return files


def verify(directory, files):
    """Check actual bytes and inventory against the pinned source, not self-reported hashes."""
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError(f"Missing or invalid bundle: {directory}")
    entries = list(directory.rglob("*"))
    if any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in entries):
        raise ValueError("Unexpected nonregular bundle entry")
    actual = {p.relative_to(directory).as_posix() for p in entries if p.is_file()}
    if actual != set(files):
        raise ValueError(f"Bundle inventory mismatch: missing={sorted(set(files)-actual)}, "
                         f"unexpected={sorted(actual-set(files))}")
    expected_dirs = {parent.as_posix() for path in files for parent in Path(path).parents
                     if parent != Path(".")}
    actual_dirs = {p.relative_to(directory).as_posix() for p in entries if p.is_dir()}
    if actual_dirs != expected_dirs:
        raise ValueError("Bundle directory inventory mismatch")
    for path, value in files.items():
        if (directory / path).read_bytes() != value:
            raise ValueError(f"Bundle checksum/content mismatch: {path}")


def validate_sources():
    # The controlled source checkout is the only place these validators run.
    # Nothing from their evidence/reference inputs is copied by the exporter.
    for script in ("validate_catalog.py", "check_reporting_specification.py",
                   "validate_evaluation_contract.py"):
        subprocess.run([sys.executable, str(ROOT / "scripts" / script)], cwd=ROOT, check=True)
    # The legacy execution template set predates the authoritative joint
    # contract's qualification checks; validate its schema, not a new claim
    # of joint scientific qualification.
    errors = schema_errors(load_contracts(ROOT / "benchmarks/execution"))
    if errors:
        raise ValueError(f"Legacy execution interface schema errors: {errors}")
    from explorer_reuse import verified_portfolio
    from terroir_cdm import load_contract, new_database
    from terroir_semantic import project
    load_contract(verify_evidence=True)
    with closing(new_database()) as db:
        project(db)
    verified_portfolio(ROOT)


def build(directory, files):
    if directory.exists() or directory.is_symlink():
        # Never replace a prior immutable export, including one from a moved tag.
        verify(directory, files)
        return
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".spec-export-", dir=directory.parent) as tmp:
        stage = Path(tmp) / "bundle"
        for path, value in files.items():
            target = stage / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(value)
        verify(stage, files)
        stage.rename(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("--tag", default=os.environ.get("SPEC_TAG", ""))
    parser.add_argument("--build-dir", type=Path,
                        default=Path(os.environ.get("SPEC_BUILD_DIR", str(ROOT / "build/specs"))))
    args = parser.parse_args()
    try:
        revision = identity(ROOT, args.tag)
        files = payloads(ROOT, revision)
        directory = args.build_dir.resolve() / revision["namespace"]
        if args.action == "build":
            validate_sources()
            if identity(ROOT, args.tag) != revision:
                raise ValueError("Source revision changed during validation")
            build(directory, files)
        else:
            verify(directory, files)
        print(f"{args.action}: {revision['kind']} {directory} ({revision['source_sha']})")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Specification export rejected: {exc}\n")


if __name__ == "__main__":
    main()
