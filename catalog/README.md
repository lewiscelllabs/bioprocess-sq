# Authoritative catalog

The versioned YAML files below are the authoritative catalog. Structured signatures live in each canonical question. Evaluation plans live in the catalog, and benchmark datasets and results live under [benchmarks](../benchmarks/).

<!-- BEGIN GENERATED CATALOG SUMMARY -->
## Catalog summary

Catalog version: `0.4.0-review` · Schema version: `0.4.0` · Status: `human-review-pending`

| Record type | Source | Count |
| --- | --- | ---: |
| Objectives | [objectives.yaml](objectives.yaml) | 10 |
| Domains | [domains.yaml](domains.yaml) | 22 |
| Question patterns (SQPs) | [patterns.yaml](patterns.yaml) | 48 |
| Canonical scientific questions (SQs) | [questions.yaml](questions.yaml) | 214 |
| Question instances (SQIs) | [instances.yaml](instances.yaml) | 214 |
| Evaluation plans | [evaluations.yaml](evaluations.yaml) | 214 |
| Supporting records (excluded from canonical SQs) | [supporting.yaml](supporting.yaml) | 1 |

- **Canonical SQs by scope:** `core-upstream` (196), `extension` (18).
- **Canonical SQs with at least one linked instance:** 214 / 214.
- **Evaluation plans by execution status:** `executed-synthetic` (25), `planned` (189).
<!-- END GENERATED CATALOG SUMMARY -->

These counts describe the records at this revision. Scientific approval requires human review, and benchmark pass/fail results come from the benchmark runners.

## Refresh the summary

After editing catalog YAML, run these commands from the repository root and commit the regenerated README with the YAML changes.

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_summary.py
python scripts/generate_catalog_summary.py --check
```

Catalog validation checks the committed summary on pull requests and relevant pushes. When authoritative YAML changes land on the default branch, the refresh workflow opens or updates a bot pull request if regeneration produces a diff. Maintainers can also dispatch the workflow manually on the default branch. The workflow uses the repository's Actions token and requires permission to push the bot branch and allow GitHub Actions to create pull requests. If repository or organization policy blocks either operation, use the local commands above and submit the README change for review.
