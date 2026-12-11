"""Validate the frozen v0.2 sample and build the provisional study ledger for #167."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json

from export_literature_priority_scores import PROTOCOL_DIR, SCORE_DIR, read_yaml
from literature_priorities import load_catalog, summarize


RUN = PROTOCOL_DIR / "run"
LEDGER = PROTOCOL_DIR / "ledger-v0.2.1"
DISPOSITIONS = {"included", "excluded", "unresolved"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def split(value):
    return list(filter(None, value.split(";")))


def index(rows, key):
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows) or "" in indexed:
        raise ValueError(f"Repeated or empty {key}")
    return indexed


def sample_cell(sampling, name, identifiers):
    def order(identifier):
        return sha256(f"{sampling['seed']}|{name}|{identifier}".encode()).hexdigest(), identifier

    return sorted(identifiers, key=order)[:sampling["records_per_database_topic_window"]]


def restore_cells(protocol, manifest, retry, pools, publications, additional_rows):
    cells = index(manifest["cells"], "cell")
    original = {key: publications[key].copy() for key in publications}
    completed = {}
    for attempt in retry["attempts"]:
        name = attempt["cell"]
        cell = cells[name]
        if cell["status"] != "incomplete" or attempt["query"] != cell["configured_query"]:
            raise ValueError(f"Retry does not correspond to an incomplete frozen cell: {name}")
        if attempt["status"] == "retrieved":
            ids = [identifier for page in attempt["pages"] for identifier in page["ids"]]
            if len(ids) != attempt["hit_count"] or len(ids) != len(set(ids)):
                raise ValueError(f"Recovered candidate pool does not match hit count for {name}")
            completed[name] = ids
            pools[name] = ids
            cell.update(status="retrieved", candidate_id_count=len(ids),
                        selected=sample_cell(protocol["sampling"], name, ids))

    for row in additional_rows.values():
        identifier = row["publication_id"]
        tags = set(split(row["source_cells"]))
        if not tags or not tags <= completed.keys():
            raise ValueError(f"Unexpected cell provenance for supplemental publication {identifier}")
        if identifier in original:
            prior = original[identifier]
            if any(row[key] != prior[key] for key in ("pmid", "pmcid", "doi", "native_ids")):
                raise ValueError(f"Conflicting bibliographic identifiers for {identifier}")
            publications[identifier]["source_cells"] = ";".join(sorted(tags | set(split(prior["source_cells"]))))
        else:
            publications[identifier] = row


def selected_slots(protocol, manifest, pools, publications):
    if protocol["catalog_commit"] != manifest["catalog_commit"]:
        raise ValueError("Catalog revision differs from the frozen run")
    sampling = protocol["sampling"]
    cells = index(manifest["cells"], "cell")
    if set(pools) != {key for key, cell in cells.items() if cell["status"] == "retrieved"}:
        raise ValueError("Candidate pools do not match retrieved cells")
    expected = set()
    for name, ids in pools.items():
        cell = cells[name]
        if len(set(ids)) != len(ids) or len(ids) != cell["candidate_id_count"]:
            raise ValueError(f"Candidate pool size differs for {name}")

        sample = sample_cell(sampling, name, ids)
        if sample != cell["selected"]:
            raise ValueError(f"Selection differs from registered hash for {name}")
        expected.update((name, f"MED:{native}" if name.startswith("pubmed|") else native) for native in sample)

    # A joined publication may have several national-library identifiers. Attach a slot
    # only when the native ID was actually selected in that cell.
    owners = defaultdict(list)
    for publication in publications.values():
        for cell in split(publication["source_cells"]):
            slots = {(cell, native) for native in split(publication["native_ids"])} & expected
            if not slots:
                raise ValueError(f"No selected slot for {publication['publication_id']} in {cell}")
            for slot in slots:
                owners[slot].append(publication["publication_id"])
    if set(owners) != expected or any(len(ids) != 1 for ids in owners.values()):
        raise ValueError("Frozen screening inventory must own every selected slot exactly once")
    if len(expected) > sampling["max_screening_slots"]:
        raise ValueError("Selection exceeds slot cap")
    return owners


def check_publication_identifiers(publications):
    for kind in ("pmid", "pmcid", "doi"):
        seen = set()
        for row in publications.values():
            value = row[kind].strip().lower()
            if kind == "doi":
                for prefix in ("https://doi.org/", "http://doi.org/", "http://dx.doi.org/", "doi:"):
                    if value.startswith(prefix):
                        value = value.removeprefix(prefix).strip()
                        break
            if value and value in seen:
                raise ValueError(f"Reconcile repeated {kind} {value} before building the ledger")
            seen.add(value)


def collect_mappings(assessments, questions, publications, extra, adjudication):
    by_publication = defaultdict(list)
    for sq, assessment in sorted(assessments.items()):
        if sq not in questions:
            raise ValueError(f"Mapping references an unpinned SQ {sq}")
        for pmid, mapping in sorted(assessment["mappings"].items()):
            publication = f"PMID:{pmid}"
            if publication not in publications:
                raise ValueError(f"Mapping references a publication outside the frozen sample: {publication}")
            if mapping["status"] not in {"matched", "ambiguous"}:
                raise ValueError(f"Unexpected mapping status for {publication} and {sq}")
            by_publication[publication].append({
                "sq": sq, "status": mapping["status"], "intent": mapping["intent"],
                "locator": mapping["locator"], "critic": mapping["critic"],
                "review_source": "v0.2_catalog_assessments",
            })
    for row in [*extra, *adjudication]:
        publication, sq = row["publication_id"], row["sq"]
        if publication not in publications or sq not in questions or row["status"] not in {"matched", "ambiguous", "unmatched"}:
            raise ValueError(f"Invalid additional mapping for {publication} and {sq}")
        if not all(row[key] for key in ("intent", "locator", "critic")):
            raise ValueError(f"Additional mapping lacks review evidence for {publication} and {sq}")
        if any(mapping["sq"] == sq for mapping in by_publication[publication]):
            raise ValueError(f"Duplicate intent mapping for {publication} and {sq}")
        by_publication[publication].append({
            **{key: row[key] for key in ("sq", "status", "intent", "locator", "critic")},
            "review_source": row.get("review_source", "v0.2.1_abstract_review"),
        })
    return by_publication


def screen(publications, decisions, mappings, slot_owners, first_date, cutoff):
    if decisions.keys() - publications.keys():
        raise ValueError("Screening decisions reference records outside the frozen sample")
    by_publication = defaultdict(list)
    for (cell, native_id), (publication,) in sorted(slot_owners.items()):
        by_publication[publication].append({"cell": cell, "native_id": native_id})
    rows = {}
    for publication, source in sorted(publications.items()):
        decision = decisions.get(publication, {})
        indexed_year = source["year"]
        date = decision.get("publication_date") or indexed_year
        date_basis = decision.get("date_basis") or "frozen_inventory_indexed_year"
        status = decision.get("eligibility")
        if status not in DISPOSITIONS or not decision.get("reason") or not decision.get("locator"):
            raise ValueError(f"Missing or invalid screening disposition for {publication}")
        if status == "included" and (date[:4] < first_date[:4] or date > cutoff):
            raise ValueError(f"Included publication lies outside the frozen date window: {publication}")
        publication_mappings = mappings.get(publication, [])
        source_url = (
            f"https://pubmed.ncbi.nlm.nih.gov/{source['pmid']}/" if source["pmid"]
            else f"https://europepmc.org/articles/{source['pmcid']}" if source["pmcid"]
            else f"https://doi.org/{source['doi']}" if source["doi"] else None
        )
        rows[publication] = {
            "population": "primary_discovery", "identifiers": {k: source[k] for k in ("pmid", "pmcid", "doi")},
            "title": source["title"], "publication_date": date, "date_basis": date_basis,
            "indexed_year": indexed_year, "document_types": split(source["document_types"]),
            "source_url": source_url,
            "publication_languages": split(decision.get("language", "")),
            "related_pmids": split(decision.get("related_pmids", "")),
            "selected_slots": by_publication[publication],
            "eligibility": status, "reason": decision["reason"], "locator": decision["locator"],
            "initial_disposition": source["disposition"], "intent": decision.get("intent") or None,
            "mappings": publication_mappings,
            "intent_status": (
                "outside_eligible_set" if status != "included" else
                "matched" if any(m["status"] == "matched" for m in publication_mappings) else
                "ambiguous" if any(m["status"] == "ambiguous" for m in publication_mappings) else
                "unmatched" if publication_mappings else "unresolved_evidence"
            ),
        }
    return rows


def build_studies(publications, overlap):
    eligible = {identifier for identifier, row in publications.items() if row["eligibility"] == "included"}
    assigned = {}
    external = defaultdict(set)
    studies = {}
    for group in overlap:
        ids = group["publications"]
        status = group["status"]
        if not group.get("locator") or not group.get("reason"):
            raise ValueError("Campaign decisions require an evidence locator and rationale")
        if not ids or len(set(ids)) != len(ids) or not set(ids) <= eligible:
            raise ValueError("Campaign decisions must reference distinct eligible publications")
        if status == "reuses_external_data":
            doi = group["external_doi"]
            if any(row["identifiers"]["doi"].lower() == doi.lower() for row in publications.values()):
                raise ValueError("Reconcile dataset reuse inside the primary sample as a shared campaign")
            external[doi].update(ids)
            continue
        if status not in {"confirmed_shared", "possible_shared", "distinct"} or len(ids) < 2:
            raise ValueError("Shared campaign decisions require at least two eligible publications")
        if status == "confirmed_shared":
            if set(ids) & assigned.keys():
                raise ValueError("Confirmed campaigns must form disjoint publication groups")
            assigned.update(dict.fromkeys(ids, f"study:{min(ids)}"))
    for doi, ids in sorted(external.items()):
        if set(ids) & assigned.keys():
            raise ValueError(f"Overlapping shared campaign decisions for {doi}")
        study_id = f"study:{min(ids)}"
        assigned.update(dict.fromkeys(ids, study_id))
        studies[study_id] = {"publications": [], "intents": [], "reused_dataset_doi": doi}
    for identifier in sorted(eligible):
        study_id = assigned.get(identifier, f"study:{identifier}")
        study = studies.setdefault(study_id, {"publications": [], "intents": []})
        study["publications"].append(identifier)
        study["intents"].extend(dict(mapping, publication_id=identifier)
                                for mapping in publications[identifier]["mappings"])
        publications[identifier]["study_id"] = study_id
    for study in studies.values():
        rows = [publications[identifier] for identifier in study["publications"]]
        study["earliest_year"] = min(row["publication_date"][:4] for row in rows)
        study["source_cells"] = sorted({slot["cell"] for row in rows for slot in row["selected_slots"]})
        study["campaign_basis"] = (
            "documented_external_data_reuse" if "reused_dataset_doi" in study else
            "confirmed_shared" if len(rows) > 1 else "one_publication_default"
        )
    return studies


def coverage(manifest, retry, publications, owners):
    retries = index(retry["attempts"], "cell")
    cells = {}
    for cell in manifest["cells"]:
        name = cell["cell"]
        identifiers = [ids[0] for (key, _), ids in owners.items() if key == name]
        rows = [publications[identifier] for identifier in sorted(set(identifiers))]
        attempt = retries.get(name)
        if attempt and attempt["query"] != cell["configured_query"]:
            raise ValueError(f"Retry changed the registered query for {name}")
        cells[name] = {
            "frozen_retrieval_status": cell["status"],
            "frozen_ids": cell["candidate_id_count"],
            "inventory_status": "retrieved" if attempt and attempt["status"] == "retrieved" else cell["status"],
            "inventory_ids": attempt["hit_count"] if attempt and attempt["status"] == "retrieved"
            else cell["candidate_id_count"],
            "selected_slots": len(identifiers),
            "publications": len(rows),
            "dispositions": dict(Counter(row["eligibility"] for row in rows)),
            "eligible_studies": len({row["study_id"] for row in rows if "study_id" in row}),
            "retry_status": attempt["status"] if attempt else None,
            "retry_reported_hits": attempt["hit_count"] if attempt else None,
            "retry_unique_ids": attempt["unique_ids_in_responses"] if attempt else None,
        }
    missing = {c for c, record in cells.items() if record["frozen_retrieval_status"] != "retrieved"}
    if set(retries) != missing:
        raise ValueError("Retry record must account for every missing frozen search cell")
    return cells


def ineligible_demand_sources(scores, publications, revision, questions):
    by_pmid = {row["identifiers"]["pmid"]: row for row in publications.values() if row["identifiers"]["pmid"]}
    if set(index(scores, "sq_id")) != questions.keys() or any(row["catalog_commit"] != revision for row in scores):
        raise ValueError("Archived score rows must cover the pinned scientific questions")
    result = {}
    for row in scores:
        flagged = {}
        for pmid in row["scores"]["demand"]["pmids"]:
            record = by_pmid.get(pmid)
            status = record["eligibility"] if record else "outside_primary_sample"
            if status != "included":
                flagged[pmid] = status
        if flagged:
            result[row["sq_id"]] = flagged
    return result


def build_ledger():
    protocol = read_yaml(PROTOCOL_DIR / "protocol.yaml")
    manifest = read_json(RUN / "manifest.json")
    revision = manifest["catalog_commit"]
    raw_pools = (RUN / "candidate-ids.jsonl").read_bytes()
    if sha256(raw_pools).hexdigest() != manifest["candidate_ids_sha256"]:
        raise ValueError("Frozen candidate pool checksum does not match the manifest")
    pools = index([json.loads(line) for line in raw_pools.splitlines()], "cell")
    inventory = index(read_tsv(RUN / "screening.tsv"), "publication_id")
    retry = read_json(LEDGER / "retrieval-retry.json")
    if (retry["catalog_commit"], retry["recent_end"]) != (revision, manifest["recent_end"]):
        raise ValueError("Retry pin and cutoff differ from the frozen assessment")
    pools = {key: row["ids"] for key, row in pools.items()}
    resumed = dict(manifest, cells=[cell.copy() for cell in manifest["cells"]])
    additions = index(read_tsv(LEDGER / "retrieved-screening.tsv"), "publication_id")
    restore_cells(protocol, resumed, retry, pools, inventory, additions)
    check_publication_identifiers(inventory)
    owners = selected_slots(protocol, resumed, pools, inventory)
    questions, instances, objectives, domains = (
        load_catalog(revision, name) for name in ("questions", "instances", "objectives", "domains")
    )
    assessments = read_yaml(SCORE_DIR / "assessments.yaml")["assessments"]
    decisions = index(read_tsv(LEDGER / "decisions.tsv"), "publication_id")
    adjudication = [
        dict(row, review_source="v0.2.1_intent_adjudication")
        for row in read_tsv(LEDGER / "intent-adjudication.tsv")
    ]
    if any(decisions.get(row["publication_id"], {}).get("eligibility") != "included" for row in adjudication):
        raise ValueError("Intent adjudication must reference an eligible primary publication")
    mappings = collect_mappings(
        assessments, questions, inventory, read_tsv(LEDGER / "intent-mappings.tsv"), adjudication,
    )
    publications = screen(inventory, decisions, mappings, owners,
                          min(start for start, _ in protocol["time_windows"].values()), manifest["recent_end"])
    overlap = read_yaml(LEDGER / "campaign-overlap.yaml")
    studies = build_studies(publications, overlap)
    cells = coverage(manifest, retry, publications, owners)
    report = summarize({key: row["intents"] for key, row in studies.items()},
                       questions, instances, objectives, domains)
    prior = defaultdict(set)
    strict = defaultdict(set)
    for publication, row in publications.items():
        for mapping in row["mappings"]:
            if mapping["status"] != "matched":
                continue
            sq = mapping["sq"]
            if mapping["review_source"] == "v0.2_catalog_assessments":
                prior[sq].add(publication)
            if row["eligibility"] == "included":
                strict[sq].add(row["study_id"])
    report["reconciliation_by_sq"] = {
        sq: {
            "v0.2_matched_publications": len(prior[sq]),
            "eligible_matched_study_ids": sorted(strict[sq]),
            "removed_v0.2_publications": sorted(p for p in prior[sq] if publications[p]["eligibility"] != "included"),
        }
        for sq in sorted(questions)
    }
    # Merge only the specifically documented possible overlap pairs in this sensitivity.
    sensitivity_overlap = [
        dict(group, status="confirmed_shared") if group["status"] == "possible_shared" else group
        for group in overlap
    ]
    sensitivity_studies = build_studies(
        {key: row.copy() for key, row in publications.items()}, sensitivity_overlap,
    )
    sensitivity = summarize({key: row["intents"] for key, row in sensitivity_studies.items()},
                            questions, instances, objectives, domains)
    report["possible_overlap_sensitivity"] = {
        "included_studies": sensitivity["included_studies"],
        "study_counts": sensitivity["study_counts"],
    }
    report["ineligible_archived_demand_sources"] = ineligible_demand_sources(
        read_json(RUN / "priority-reviews.json")["rows"], publications, revision, questions,
    )
    # This is observed evidence support. A count of zero is not a demand score.
    return {
        "version": "0.2.1", "status": "provisional_screening_and_mapping",
        "assessment_provenance": {
            "v0.2_catalog_assessments": manifest["assessment"],
            "v0.2.1_abstract_review": "ChatGPT Codex, eligibility screen and targeted review of selected abstracts within the primary sample. Independent audit pending.",
            "v0.2.1_intent_adjudication": "ChatGPT Codex, study-level intent review using indexed abstracts and authorized full text as noted. Archived scoring citations guided candidate retrieval. Independent audit pending.",
        },
        "catalog_commit": revision, "protocol_commit": manifest["protocol_commit"],
        "recent_end": manifest["recent_end"], "selected_slots": len(owners),
        "complete_cells": sum(cell["inventory_status"] == "retrieved" for cell in cells.values()),
        "publication_dispositions": dict(Counter(row["eligibility"] for row in publications.values())),
        "eligible_intent_dispositions": dict(Counter(
            row["intent_status"] for row in publications.values() if row["eligibility"] == "included"
        )),
        "coverage_by_cell": cells, "targeted_searches": [],
        "campaign_evidence": overlap,
        "demand": report, "publications": publications, "studies": studies,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    ledger = build_ledger()
    output = json.dumps(ledger, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    path = LEDGER / "study-ledger.json"
    if args.check:
        if path.read_text(encoding="utf-8") != output:
            parser.exit(1, "Study ledger is stale. Regenerate without --check.\n")
    else:
        path.write_text(output, encoding="utf-8")
    print(f"{len(ledger['publications'])} publications, {len(ledger['studies'])} eligible provisional studies")


if __name__ == "__main__":
    main()
