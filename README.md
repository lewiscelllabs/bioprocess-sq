<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/ea805c58-fd67-4e64-b984-8d39125d3843" />

# Bioprocess SQ — v0.4.0 review candidate

A machine-readable catalog of scientific questions for mammalian cell bioprocessing, independent of the MIAYBE reporting specification. Target repository: https://github.com/lewiscelllabs/bioprocess-sq.

**[Open the catalog explorer](https://lewiscelllabs.github.io/bioprocess-sq/)** · **[Benchmark progress](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark)**

## Status

[![Catalog summary refresh](https://github.com/lewiscelllabs/bioprocess-sq/actions/workflows/catalog-summary-refresh.yml/badge.svg?branch=main&event=push)](https://github.com/lewiscelllabs/bioprocess-sq/actions/workflows/catalog-summary-refresh.yml)

- 10 scientific objectives, 22 domain terms, 52 language patterns.
- 221 canonical scientific questions (203 upstream, 18 extension), all with provisional structured signatures and pattern references.
- 286 concrete instance designs and 286 linked evaluation plans across 221 canonical questions. See the [catalog summary](catalog/README.md) for the distribution. Original SQ and SQI identifiers preserved. The supporting model-evaluation question SQ-0138 remains outside the canonical count.
- 25 executable synthetic fixtures (14 inherited, 11 added); all 25 pass. The catalog lists 261 planned evaluations. The separate [M3 execution pilot](docs/benchmark-execution.md) runs 15 contexts for 12 SQIs, including a prototype for planned EVAL-0122.
- [M3 integrated design review](docs/design-review/README.md) for #55 and #228. The maintainer accepted v0.6.0 in #55. See the [stable-path handoff](docs/stable-artifact-paths.md) for #205–#210.
- 57 preliminary scientific equivalence pair assessments inherited from v0.3; no new independent review or exhaustive equivalence adjudication. No human scientific approval claimed.

## Files

`catalog/` contains authoritative YAML objectives, domains, patterns, questions (including signatures), instances, evaluations and supporting question dispositions. `schemas/` contains JSON Schema contracts. `synthetic/generated/` contains small benchmark CSV fixtures; `benchmarks/` contains test results. `review/` contains provisional pair assessments and the [per-SQ coverage plan](review/instance_coverage_plan.yaml). `docs/instance_index.tsv` is a generated, human-readable index, not an authoritative catalog. `scripts/` contains validation, local benchmark execution and candidate question retrieval.

## Validate locally

```sh
python -m pip install -r requirements.txt
python scripts/validate_catalog.py
python scripts/run_benchmarks.py
python scripts/run_characterization_benchmarks.py
python scripts/propose_question.py 'What is the peak viable-cell density in a culture run?'
```

The validator checks schema compliance, stable identifiers, references, objective-pattern compatibility, signature presence, one-or-more SQI coverage, and the separation between plans and executable fixtures. It cannot establish scientific validity of natural-language bindings. The new instance designs have a concrete scenario, objective, domain, linked pattern, analytical procedure, split policy, expected output description and acceptance criterion; scenario bindings are largely textual and are not yet a fully typed parameter vocabulary. For planned evaluations, dataset references and oracles remain null intentionally. Before they become executable, materialize fixtures or select representative datasets, specify precise model/estimator and metrics where necessary, freeze partitions and reference answers, and review assumptions. All numerical settings are illustrative, not operating recommendations.

## Scientific review

See the [maintainer manual](docs/maintainer-manual.md) for repository access, CI, and GitHub Pages operations.

See the [catalog review and release guide](docs/catalog-review.md) for recording scientific decisions and releasing an approved scope.

Candidate retrieval and LLM equivalence proposals should be followed by a critic pass and human adjudication (equivalent, narrower, broader, partial overlap, distinct). The included lexical retrieval tool is a prototype, not a deployed LLM service. Preserve stable IDs and document changes in meaning. Reuse a narrower question as an instance only when its intended evidence and estimand align with the canonical question. Structural checks and synthetic answers are not human scientific approval. Test scientific utility using representative experimental data separately.

## Deferred

No legacy crosswalk, collaborator source CQ collection, MIAYBE field definitions, information-element registry, SQ-to-field mapping or ablation results are included. Derive information requirements later, separating data generation, contextual annotation, and provenance/linkage. Identify alternative sufficient sets and distinguish local minimality from minimum cardinality. License and public release remain subject to institutional approval.

## Import

Unpack into a checkout of the private `lewiscelllabs/bioprocess-sq` repository on a review branch. The package includes a revised README and files under existing scaffold directories; keep the existing contribution and citation files. Validate before committing. Do not replace the current MIAYBE specification. The repository's original `benchmarks/synthetic/` directory is a placeholder; the v0.4 runners retain the existing v0.3 fixture path `synthetic/generated/` for compatibility.

## Catalog explorer

[Build or download the offline catalog explorer](explorer/README.md) to browse questions, instances and evaluation plans.

The same offline artifact includes the [Benchmark Explorer](explorer/README.md#benchmark-explorer) for dataset design, fixture rows, scientific coverage and recorded evaluation evidence.

[Inspect the FEED and MEDIA prototype](docs/explorer-prototype.md) for measured trajectories, interval evidence, aggregate-only controls and limits on scientific use.

### Local specification export

Use [the versioned specification bundle](docs/specification-export.md) to build
and verify the allowlisted scientific contracts from a pinned checkout
(`make export-specs`, `make verify-specs`). This is local release preparation;
external distribution still requires rights clearance and maintainer approval.
