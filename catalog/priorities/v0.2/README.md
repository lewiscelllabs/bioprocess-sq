# Literature priority scores v0.2

This catalog companion records preliminary canonical SQ scores for [#97](https://github.com/lewiscelllabs/bioprocess-sq/issues/97). It is keyed to the 221 canonical SQs at catalog commit `95eceef96760ae1cebebacabc039ab449a6b1197`. The stable identifiers let consumers join scores to canonical questions without changing their scientific signatures.

- [SQ scores and bounds](sq-scores.tsv) has one row per canonical SQ. Each complete provisional row has five raw dimensions and four stakeholder scenario scores on a 0–100 scale. Partial, ambiguous, and unconfirmed rows carry explicit missingness and bounds. A blank dimension is unknown. The current pass has 12 complete provisional scores, 42 partial scores, 12 SQs with ambiguous evidence, and 155 with no confirmed match so far. `uniform_sq` is the unweighted coverage control across the pinned catalog.
- [Evidence and feasibility](assessments.yaml) records the assessed dimensions as `[score, confidence, supporting PMIDs, rationale]`. Mapping records preserve research intent, abstract locator, and a second-pass assessment against the canonical signature. The separate feasibility profile stores measurement availability, annotation availability, collection burden, experimental capability, analytical capability, rationale, and supporting PMIDs in that order.
- [Candidate review queue](../../../review/priorities/v0.2/run/sq-candidates.tsv) gives a per-SQ list of mapped, ambiguous and lexical retrieval candidates for all 221 IDs. The lexical candidates are pointers for inspection and supply no score evidence.
- [Run record and corpus inventory](../../../review/priorities/v0.2/run/README.md) links each PMID to the selected records and documents retrieval and screening coverage. The [preregistered rubrics and scenarios](../../../review/priorities/v0.2/protocol.yaml) define the scores.

This is a partial, unaudited assessment. Abstract-only evidence does not establish an SQI match for the inspected mappings. Use the recorded scores for review of the evidence, rubric and process. Production allocation awaits full screening, study deduplication, mapping, further scoring, and the independent human audit. Feasibility does not enter the value calculation.

To regenerate or check the TSV, use a checkout that contains the pinned catalog:

```sh
python scripts/export_literature_priority_scores.py
python scripts/export_literature_priority_scores.py --check
```
