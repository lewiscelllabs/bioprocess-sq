"""Adapters for the accepted synthetic inputs currently on main."""
from hashlib import sha256
import json
from pathlib import Path

import generate_core_culture as core
import generate_media_feeding as media
from validate_corpus_interfaces import build_registry, validator_for
from validate_evaluation_contract import check_authoritative_properties

# Repository merge revisions. Source bytes of the actual generators are also
# pinned by their emitted manifests, including any #210 reference correction.
ACCEPTED = {205: "6299c7774c1c3e9e72347ea16ae7940bcf26b9a8", 206: "45e12c043f9dc0413e01ab74fd3722c8c6107d65"}


def validate_core_references(refs):
    validator_for("reference-manifest.schema.json", build_registry()).validate(refs)
    errors = []
    check_authoritative_properties({"references.yaml": refs}, errors)
    for ref in refs["references"]:
        if any(" ".join(p["basis"].split()) == " ".join(p["evidence"].split())
               for p in ref["properties"].values()):
            errors.append(f'{ref["id"]}: basis repeats controlled evidence')
        if any(row["kind"] == "independent_corroboration" for row in ref["corroboration"]):
            errors.append(f'{ref["id"]}: #205 uses a single primary readback route')
    if errors:
        raise ValueError("\n".join(errors))


def namespace(document, prefix, dictionary):
    """Keep source identity and transform dictionary-declared foreign keys together."""
    tables = document["tables"]
    # Preserve short readable keys; truncate long IDs with a stable digest.
    def qualify(key):
        qualified = f"{prefix}-{key}"
        return qualified if len(qualified) <= 64 else f"{prefix}-{sha256(key.encode()).hexdigest()}"[:64]

    ids = {table: {key: qualify(key) for key in rows} for table, rows in tables.items()}
    if any(len(set(mapping.values())) != len(mapping) for mapping in ids.values()):
        raise ValueError("namespaced corpus ID collision")
    remapped = {}
    for table, rows in tables.items():
        columns = dictionary["tables"][table]["columns"]
        remapped[table] = {}
        for identity, row in rows.items():
            mapped = {}
            for column, value in row.items():
                kind = columns[column].rstrip("?")
                foreign_table = kind.removesuffix("[]")
                if foreign_table in ids and value is not None:
                    lookup = ids[foreign_table]
                    value = [lookup[key] for key in value] if kind.endswith("[]") else lookup[value]
                elif (table == "runs" and column in {"site", "block", "campaign", "unit"}
                      or table == "assays" and column == "batch"):
                    value = qualify(value)
                mapped[column] = value
            remapped[table][ids[table][identity]] = mapped
    return dict(document, tables=remapped), ids


def read(root, name):
    return json.loads((root / name).read_bytes())


def generate(root, dictionary, seed):
    core_path, media_path = root / "core", root / "media"
    core.write_fixture(core_path, core.CONFIG, "ci")
    media_manifest = media.generate(media_path, seed, 8)
    core_manifest = read(core_path, "manifest.json")
    validate_core_references(read(core_path, "oracle/references.json"))
    core_doc, core_ids = namespace(read(core_path, "analyst/entities.json"), "core", dictionary)
    media_doc, media_ids = namespace(read(media_path, "analyst/entities.json"), "media", dictionary)
    sealed = read(media_path, "oracle/confirmation-observations.json")
    for table, restricted in sealed.items():
        if restricted.keys() & media_ids[table].keys():
            raise ValueError(f"sealed #206 {table} found in analyst input")
    sources = (("core", core_path, core_manifest, core_ids), ("media", media_path, media_manifest, media_ids))
    return [core_doc, media_doc], sources
