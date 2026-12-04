<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/ea805c58-fd67-4e64-b984-8d39125d3843" />

# Bioprocess SQ

A machine-readable scientific question catalog for mammalian cell bioprocessing, developed independently of the MIAYBE minimum information specification (MIS).

**Status:** Repository scaffold; scientific catalog import and expert review pending. No scientific validation is claimed for this repository yet.

## Scientific framework

Scientific objectives (what we want to learn) and biological/engineering domains (what we study) classify canonical scientific questions. Reusable natural-language patterns (SQP) describe question structures; canonical scientific questions (SQ) express scientific intent; concrete instances (SQI) specify computationally evaluable tasks. Structured signatures support equivalence review. Evaluation specifications define benchmark procedures and acceptance criteria.

## Repository layout

| Path | Purpose |
|---|---|
| `catalog/` | Authoritative YAML objectives, domains, patterns, questions, signatures and instances |
| `benchmarks/` | Evaluation specifications and synthetic/experimental benchmark materials |
| `schemas/` | JSON Schemas for machine-readable artifacts |
| `scripts/` | Validation, question admission and benchmark tooling |
| `tests/` | Automated regression tests |
| `docs/` | Scientific methodology and governance |
| `review/` | Scientific equivalence assessments and adjudication records |

## Scope

The initial import will be based on the 214-question review candidate (196 upstream, 18 extensions), with concrete instances expanded before release. The catalog remains independent of MIAYBE field definitions, information-element registries, SQ-to-field mappings, and unpublished legacy crosswalks. Future MIAYBE analyses should distinguish data generation, contextual annotation, and provenance/linkage burdens.

MIAYBE can consume a pinned catalog release from this repository: https://github.com/lewiscelllabs/MIAYBE.

## Release and review

Use stable identifiers and independently version the catalog and schema. Structural validation, synthetic benchmark execution, scientific equivalence assessment, and human scientific approval are distinct milestones. Review candidates are not scientifically approved releases.

Licensing and public release are pending institutional review; do not redistribute unpublished material without authorization.
