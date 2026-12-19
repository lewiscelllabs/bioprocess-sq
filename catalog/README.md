# Authoritative catalog

[![Catalog summary refresh](https://github.com/lewiscelllabs/bioprocess-sq/actions/workflows/catalog-summary-refresh.yml/badge.svg?branch=main&event=push)](https://github.com/lewiscelllabs/bioprocess-sq/actions/workflows/catalog-summary-refresh.yml)

The versioned YAML files below are the authoritative catalog. Structured signatures live in each canonical question. Evaluation plans live in the catalog, and benchmark datasets and results live under [benchmarks](../benchmarks/).

<!-- BEGIN GENERATED CATALOG SUMMARY -->
## Catalog summary

Catalog version: `0.4.0-review` · Schema version: `0.4.0` · Status: `human-review-pending`

| Record type | Source | Count |
| --- | --- | ---: |
| Objectives | [objectives.yaml](objectives.yaml) | 10 |
| Domains | [domains.yaml](domains.yaml) | 22 |
| Question patterns (SQPs) | [patterns.yaml](patterns.yaml) | 52 |
| Canonical scientific questions (SQs) | [questions.yaml](questions.yaml) | 221 |
| Question instances (SQIs) | [instances.yaml](instances.yaml) | 286 |
| Evaluation plans | [evaluations.yaml](evaluations.yaml) | 286 |
| Supporting records (excluded from canonical SQs) | [supporting.yaml](supporting.yaml) | 1 |

- **Canonical SQs by scope:** `core-upstream` (203), `extension` (18).
- **Canonical SQs with at least one linked instance:** 221 / 221.
- **Canonical SQs by number of instances:** 1 (164), 2–5 (57), 6–10 (0), >10 (0); 0 (0).
- **SQIs per canonical SQ (min / median / max):** 1 / 1 / 4.
- **Evaluation plans by execution status:** `executed-synthetic` (25), `planned` (261).
<!-- END GENERATED CATALOG SUMMARY -->

These counts describe structural coverage at this revision. The generated
[instance index](../docs/instance_index.tsv) lists every SQI and its linked
evaluation status, grouped by parent SQ. The [coverage plan](../review/instance_coverage_plan.yaml)
records the advisory author/critic pass, proposed tranche and remaining gaps.
Its context-specific suggestions need human scientific adjudication. The proposed tranche is historical; consult the generated evaluation statuses above. The existing benchmark runners report synthetic
execution results.

The first tranche focuses on forecast timing and censoring, independent evidence
for root-cause diagnosis, constrained and Pareto media design, and transfer
across clones. The coverage plan leaves later medium-priority and extension
cases open and treats a single example as provisionally adequate where a
second binding would not yet add a distinct analytical case. Objective or
domain analyses should count canonical SQ IDs once at the chosen level. A SQ
can belong to multiple domains.

## Refresh the summary

After editing catalog, specification or evidence inputs, run these commands from the repository root and commit the regenerated root and catalog READMEs and instance index with the changes.

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_summary.py
python scripts/generate_catalog_summary.py --check
```

Catalog validation checks the committed summary and index on pull requests and relevant pushes. Relevant input or generator changes on the default branch run the refresh workflow. If all generated files are current, the run succeeds without opening a pull request. If regeneration changes any generated file, the workflow opens or updates a bot pull request for review. The badge shows the latest push-triggered refresh result and links to the workflow logs. Maintainers can also dispatch the workflow manually on the default branch. The workflow uses the repository's Actions token and requires permission to push the bot branch and allow GitHub Actions to create pull requests. If repository or organization policy blocks either operation, use the local commands above and submit the generated changes for review.

## Literature priorities

[The v0.2 priority score snapshot](priorities/v0.2/README.md) records preliminary evidence and scores by canonical SQ ID.

## Catalog explorer

[Build or download the offline catalog explorer](../explorer/README.md) to browse questions, instances and evaluation plans.
