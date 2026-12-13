"""Loading, zone isolation and public projection for the joint evaluation contract.

Implements the shared machinery for #49 (evaluation templates) and #203 (references,
splits and configuration). Three concerns live here because they are one design:

1. Loading and schema validation of the two contract documents.
2. Zone isolation. Directory placement does not establish isolation. A method under
   evaluation receives an ``AnalystBundle``, which is built only from analyst-zone
   inputs and cannot reach the binding, the reference or the oracle manifest. The
   bundle is the enforcement point; the directory layout is only a convenience.
3. The public projection. A fixed field whitelist decides what may leave the oracle
   zone for review and benchmark inspection, so a new oracle field is withheld by
   default rather than exposed by default.

Also provides the V1 portfolio content digest. #212 pinned the portfolio by record
counts and by agreement among declarations, which cannot detect a count-preserving
edit. Digesting only the scientific fields lets evaluation evidence evolve while a
changed question, signature or binding is detected and named.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas/corpus"
EVALUATION_DIR = ROOT / "benchmarks/evaluation"

TEMPLATES_PATH = EVALUATION_DIR / "templates.yaml"
REFERENCES_PATH = EVALUATION_DIR / "references.yaml"
PIN_PATH = EVALUATION_DIR / "v1-portfolio-pin.json"

CONTRACTS = {
    "templates.yaml": "evaluation-template.schema.json",
    "references.yaml": "reference-manifest.schema.json",
}

# Fields of a reference record that may appear in a public projection. Everything
# else is withheld, including value_source, which would disclose the reference value,
# and the split partitions, which would disclose the test assignment. `candidates` is
# carried: knowing which causes a diagnosis question admits does not say which one is
# correct, and a reviewer needs it to judge whether the question was well posed.
PUBLIC_REFERENCE_FIELDS = (
    "id",
    "family",
    "instances",
    "kind",
    "estimand",
    "design",
    # The scope fields, not the legacy boolean. #226 found the projection exporting
    # `deliberately_non_identifiable` without either scope field, which reports a
    # rubric refusal as a non-identifiability claim — the stronger classification.
    "insufficiency_kind",
    "insufficiency_scope",
    "candidates",
    "limitations",
)
# `basis` is public-safe by contract and `evidence` is restricted: evidence can
# describe how a reference value is derived, which is why it never leaves the oracle
# zone. references.yaml is authoritative for these three properties; a #32
# qualification record cites them and must not restate them.
PUBLIC_PROPERTY_FIELDS = ("status", "basis", "assumptions", "uncertainty")
PUBLIC_SPLIT_FIELDS = ("kind", "group_by", "forecast_origin", "horizon", "leakage_controls")
# Corroboration is what a reviewer most needs in order to judge how much a reference is
# worth, so it is projected -- but `agreement` is withheld, because an agreement note can
# state the reference value itself ("0.4 by construction").
PUBLIC_CORROBORATION_FIELDS = ("kind", "statement", "shares_generating_equations", "limits")
# The magnitude of numerical uncertainty is safe and useful; `method` and the comparison
# note are withheld because they quote the value at several integration steps.
# share_of_estimand is withheld: #233 found that combined with magnitude it recovers the
# withheld effect to within 2 percent, since the share is the magnitude over the effect.
PUBLIC_UNCERTAINTY_FIELDS = ("magnitude", "units")

# Scientific fields of the frozen V1 portfolio. Anything outside these lists may
# change without breaking the pin.
PIN_QUESTION_FIELDS = (
    "id", "question", "objective_id", "domain_ids", "signature", "signature_status",
    "scope", "supersedes", "superseded_by",
)
PIN_INSTANCE_FIELDS = ("id", "question_id", "question", "bindings", "pattern_ids")
PIN_PATTERN_FIELDS = ("id", "template", "objective_ids", "slots")
PIN_EXCLUDED_FIELDS = (
    "review_status", "design_status", "status", "evaluation_id", "binding_notes",
    "execution_status", "oracle_status", "runner",
)


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def build_registry() -> Registry:
    resources = [
        (path.name, Resource.from_contents(json.loads(path.read_text(encoding="utf-8"))))
        for path in sorted(SCHEMA_DIR.glob("*.schema.json"))
    ]
    return Registry().with_resources(resources)


def validator_for(schema_name: str, registry: Registry | None = None) -> Draft202012Validator:
    registry = registry or build_registry()
    schema = json.loads((SCHEMA_DIR / schema_name).read_text(encoding="utf-8"))
    return Draft202012Validator(schema, registry=registry)


def load_contracts(directory: Path | None = None) -> dict[str, Any]:
    """Load both contract documents without validating them."""
    directory = directory or EVALUATION_DIR
    return {rel: load_yaml(directory / rel) for rel in CONTRACTS}


def schema_errors(documents: Mapping[str, Any]) -> list[str]:
    registry = build_registry()
    problems: list[str] = []
    for rel, schema_name in CONTRACTS.items():
        document = documents.get(rel)
        if document is None:
            problems.append(f"{rel}: missing")
            continue
        validator = validator_for(schema_name, registry)
        for error in sorted(validator.iter_errors(document), key=lambda e: list(e.path)):
            location = "/".join(str(part) for part in error.path) or "<root>"
            problems.append(f"{rel}:{location}: {error.message}")
    return problems


def index_by_id(records: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    return {record["id"]: record for record in records}


@dataclass(frozen=True)
class AnalystBundle:
    """What a method under evaluation is permitted to see, and nothing else.

    The bundle holds **allowlisted projections** of the dataset, not the dataset. Each
    row was rebuilt field by field from a permitted column list: training rows carry
    the unit key, the permitted predictors and the target; test rows carry the unit key
    and the permitted predictors only. A column the binding did not permit — the
    withheld target of a test unit, a predictor excluded to create a censored-origin
    context, the partition assignment, any other column of the source file — is absent
    from the object graph rather than filtered on the way out.

    This matters because a filtering accessor protects nothing: an earlier revision of
    this class kept the complete source rows in a ``rows`` field and filtered only in
    ``test_features()``, so any method could read the withheld targets directly. The
    allowlist is applied once, at construction, by
    :func:`~run_template_pilot.build_analyst_bundle`. Raw rows and withheld values stay
    with the runner and never enter this object.

    The isolation this provides is **in-memory interface isolation**: a method handed
    this object cannot reach scoring information through it. That is not filesystem or
    process isolation. A method is ordinary in-process Python and could still open
    ``benchmarks/evaluation/references.yaml`` itself, import the runner, or read the
    source CSV. Enforcing that requires running untrusted methods in a separate
    process with a restricted filesystem view, which this contract does not attempt and
    which #33 should decide on before any externally contributed method is executed.
    """

    instance: str
    context: str
    unit_key: str
    predictor_columns: tuple[str, ...]
    target_column: str | None
    train: tuple[Mapping[str, Any], ...]
    test: tuple[Mapping[str, Any], ...]
    options: Mapping[str, Any] = field(default_factory=dict)
    """Analyst-zone inputs that are not columns, such as a statistic to compute. Built
    from the template's own input declarations, so a runner-zone input cannot appear
    here."""
    columns: Mapping[str, Any] = field(default_factory=dict)
    """Analyst-zone column inputs keyed by the template's input name, so a method names
    the role it wants (``columns["summary_column"]``) instead of indexing a positional
    list. Only columns the binding permitted appear; a column withheld at test time is
    still named here because training rows carry it."""

    @property
    def train_columns(self) -> tuple[str, ...]:
        """Columns a training row may carry."""
        columns = (self.unit_key, *self.predictor_columns)
        return columns if self.target_column is None else (*columns, self.target_column)

    @property
    def test_columns(self) -> tuple[str, ...]:
        """Columns a test row may carry. A column withheld at test time is not among
        them."""
        return (self.unit_key, *self.predictor_columns)

    def training_rows(self) -> tuple[Mapping[str, Any], ...]:
        return self.train

    def test_features(self) -> tuple[Mapping[str, Any], ...]:
        return self.test


def analyst_inputs(template: Mapping[str, Any]) -> set[str]:
    return {i["name"] for i in template["inputs"] if i["zone"] == "analyst"}


def runner_inputs(template: Mapping[str, Any]) -> set[str]:
    return {i["name"] for i in template["inputs"] if i["zone"] == "runner"}


def public_projection(templates_doc: Mapping[str, Any], references_doc: Mapping[str, Any]) -> dict:
    """Build the review-safe projection of the joint contract.

    Carries template and binding information an analyst or reviewer may see, plus the
    public-safe summary of each reference: its kind, estimand, split policy, the three
    property assessments and its limitations. Withholds reference values, value
    sources, partition membership and acceptance thresholds.

    #213 owns rendering. This function owns what is safe to render.
    """
    templates = []
    for template in templates_doc.get("templates", []):
        templates.append(
            {
                "id": template["id"],
                "version": template["version"],
                "objective": template["objective"],
                "summary": template["summary"],
                "output": template["output"],
                "metric": template["metric"],
                "acceptance_kind": template["acceptance"]["kind"],
                "requires_reference_properties": template["requires_reference_properties"],
                "supports_insufficient_evidence": template.get("supports_insufficient_evidence", False),
                "analyst_inputs": sorted(analyst_inputs(template)),
                "executable": "implementation" in template,
            }
        )

    bindings = []
    for binding in templates_doc.get("bindings", []):
        bindings.append(
            {
                "instance": binding["instance"],
                "evaluation": binding["evaluation"],
                "context": binding["context"],
                "context_rationale": binding.get("context_rationale", ""),
                "template": binding["template"],
                "template_version": binding["template_version"],
                "design_status": binding["design_status"],
                "human_review": binding.get("human_review", {}).get("decision", "not-reviewed"),
            }
        )

    references = []
    for reference in references_doc.get("references", []):
        entry = {k: reference[k] for k in PUBLIC_REFERENCE_FIELDS if k in reference}
        entry["properties"] = {
            name: {k: prop[k] for k in PUBLIC_PROPERTY_FIELDS if k in prop}
            for name, prop in reference["properties"].items()
        }
        entry["split_policy"] = {
            k: reference["split"][k] for k in PUBLIC_SPLIT_FIELDS if k in reference["split"]
        }
        if "corroboration" in reference:
            entry["corroboration"] = [
                {k: item[k] for k in PUBLIC_CORROBORATION_FIELDS if k in item}
                for item in reference["corroboration"]
            ]
        if "numerical_uncertainty" in reference:
            entry["numerical_uncertainty"] = {
                k: reference["numerical_uncertainty"][k]
                for k in PUBLIC_UNCERTAINTY_FIELDS
                if k in reference["numerical_uncertainty"]
            }
        references.append(entry)

    return {
        "schema_version": "0.3.0",
        "status": templates_doc["status"],
        "catalog_pin": templates_doc.get("catalog_pin", {}),
        "templates": templates,
        "bindings": bindings,
        "references": references,
        "families": references_doc.get("families", []),
        "unsupported": references_doc.get("unsupported", []),
        "coverage": coverage_summary(templates_doc),
    }


def coverage_summary(templates_doc: Mapping[str, Any]) -> dict:
    """Coverage counts distinct instances, never bindings.

    An SQI with several evaluation contexts must not count more than once. The
    separate context total is reported so the difference stays visible.
    """
    bindings = templates_doc.get("bindings", [])
    instances = {b["instance"] for b in bindings}
    return {
        "distinct_instances": len(instances),
        "evaluation_contexts": len(bindings),
        "instances": sorted(instances),
    }


def digest_record(record: Mapping[str, Any], fields: Iterable[str]) -> str:
    payload = {k: record[k] for k in fields if k in record}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def portfolio_digests(catalog_dir: Path | None = None) -> dict:
    """Per-record scientific digests for the frozen portfolio."""
    catalog_dir = catalog_dir or (ROOT / "catalog")
    questions = load_yaml(catalog_dir / "questions.yaml")["questions"]
    instances = load_yaml(catalog_dir / "instances.yaml")["instances"]
    evaluations = load_yaml(catalog_dir / "evaluations.yaml")["evaluations"]
    patterns = load_yaml(catalog_dir / "patterns.yaml")["patterns"]

    records = {
        "questions": {q["id"]: digest_record(q, PIN_QUESTION_FIELDS) for q in questions},
        "instances": {i["id"]: digest_record(i, PIN_INSTANCE_FIELDS) for i in instances},
        "patterns": {p["id"]: digest_record(p, PIN_PATTERN_FIELDS) for p in patterns},
    }
    return {
        "counts": {
            "questions": len(questions),
            "instances": len(instances),
            "evaluations": len(evaluations),
            "patterns": len(patterns),
        },
        "records": records,
        "aggregate": aggregate_digest(records),
    }


def aggregate_digest(records: Mapping[str, Mapping[str, str]]) -> str:
    digest = hashlib.sha256()
    for kind in sorted(records):
        for record_id in sorted(records[kind]):
            digest.update(f"{kind}:{record_id}:{records[kind][record_id]}\n".encode("utf-8"))
    return digest.hexdigest()


def compare_to_pin(
    pin: Mapping[str, Any], current: Mapping[str, Any]
) -> tuple[list[str], list[str]]:
    """Compare the catalog to the pin, naming what changed.

    Returns ``(problems, admissions)``.

    A record that was pinned must not change its scientific fields or disappear: those
    are problems. A record admitted *after* the pin is not a problem — V2 admission is
    expected to continue while V1 stays frozen — so it is reported separately as an
    admission outside V1 scope. The V1 denominator is the pinned record set, not the
    current file length, so counts are compared over pinned records only and a later
    admission cannot move it.
    """
    problems: list[str] = []
    admissions: list[str] = []
    for kind in ("questions", "instances", "patterns"):
        pinned = pin["records"][kind]
        now = current["records"][kind]
        for record_id in sorted(set(pinned) - set(now)):
            problems.append(
                f"V1 pin: {kind[:-1]} {record_id} is in the frozen V1 portfolio but is "
                "no longer in the catalog"
            )
        for record_id in sorted(set(now) - set(pinned)):
            admissions.append(f"{kind[:-1]} {record_id}")
        for record_id in sorted(set(pinned) & set(now)):
            if pinned[record_id] != now[record_id]:
                problems.append(
                    f"V1 pin: {kind[:-1]} {record_id} changed in a field the pin digests "
                    "(scientific meaning), not merely in review or execution status"
                )
    # The frozen denominator is the pinned record count. Re-deriving it from the pin
    # rather than from the current catalog is what lets V2 admissions proceed.
    for kind in ("questions", "instances", "patterns"):
        pinned_count = len(pin["records"][kind])
        if pin["counts"][kind] != pinned_count:
            problems.append(
                f"V1 pin: declared {kind} count {pin['counts'][kind]} disagrees with the "
                f"{pinned_count} digested records; the pin file is inconsistent"
            )
    return problems, admissions


def v1_denominator(pin: Mapping[str, Any]) -> dict[str, int]:
    """The frozen V1 denominator, taken from the pin and never from the live catalog."""
    return {kind: len(pin["records"][kind]) for kind in ("questions", "instances", "patterns")}
