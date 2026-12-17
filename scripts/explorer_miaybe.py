"""Build an allowlisted offline capture projection; never include example or oracle records."""
from hashlib import sha256
import json

from jsonschema import Draft202012Validator


def build_capture(root):
    proposal = root / "review/miaybe-proposal"
    paths = [proposal / name for name in ("provisional-specification.json",
             "provisional-specification.schema.json", "reporting-interface.json",
             "reporting-interface.schema.json")]
    spec, spec_schema, interface, interface_schema = (
        json.loads(path.read_text(encoding="utf-8")) for path in paths)
    Draft202012Validator(spec_schema).validate(spec)
    Draft202012Validator(interface_schema).validate(interface)
    # Only the current definition and acceptance rules; historical examples and
    # reference truth are deliberately not projected into this analyst UI.
    keys = ("id", "role", "label", "entity", "definition", "required_when",
            "value_schema", "units_or_vocabulary", "acceptance_checks", "acquisition_paths")
    binding = json.loads((root / "review/terroir/corpus-binding.json").read_text(encoding="utf-8"))
    return {
        "version": spec["version"],
        "interface_version": interface["version"],
        "pins": {str(path.relative_to(root)): sha256(path.read_bytes()).hexdigest() for path in paths},
        "elements": [{key: row[key] for key in keys} for row in spec["elements"]],
        "checks": interface["common_checks"],
        "pathways": interface["pathways"],
        "claim_schema": {"$defs": interface_schema["$defs"], "$ref": "#/$defs/claim"},
        "route": spec["reference_server_handoff"]["supported_biological_route"],
        "context": {key: binding["context"][key] for key in (
            "quantity", "source_unit", "measurement_basis", "grid_hours", "clock_origin", "unit_grain")},
        "targets": binding["source_to_cdm"],
        "cdm_version": spec["reference_server_handoff"]["canonical_contract"]["version"],
    }
