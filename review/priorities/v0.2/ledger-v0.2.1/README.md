# Provisional shared literature ledger v0.2.1

This ledger resumes the [v0.2 checkpoint](../run/README.md) for [#167](https://github.com/lewiscelllabs/bioprocess-sq/issues/167). It uses catalog commit `95eceef96760ae1cebebacabc039ab449a6b1197`, the registered query strings and selection seed, and the original search cutoff of December 10, 2026.

## Retrieval

The first 16 strata and their selections are preserved. [The retry log](retrieval-retry.json) records the remaining four strata, including two initial read timeouts. The broad-discovery retries used a longer HTTP timeout and the same search and pagination parameters. All four candidate pools were retrieved and their unique identifier counts match the service-reported hit counts.

| Europe PMC stratum | Identifiers retrieved | Selected slots |
| --- | ---: | ---: |
| Process transfer and scale, historical | 113 | 25 |
| Process transfer and scale, recent | 91 | 25 |
| Broad discovery, historical | 2,342 | 25 |
| Broad discovery, recent | 1,916 | 25 |

The combined frame has **20 of 20 strata, 500 selected slots, and 444 publication groups**. The four restored cells contributed 100 slots, including 82 publication groups new to the checkpoint. [Supplemental bibliographic records](retrieved-screening.tsv) come from PubMed for the Europe PMC MED identifiers selected in those cells. Multiple selections of the same publication retain their individual cell and native ID provenance. The recovered searches ran against the live index at the timestamps in the log. Complete pagination establishes coverage of those responses.

## Screening and study accounting

[The screening decisions](decisions.tsv) cover all 444 records. This provisional assessment uses titles, abstracts and PubMed indexing. It uses the earlier available public article date when indexed publication history provides one, and labels year-only dates. It records the original checkpoint decisions, keeps unresolved eligibility explicit and preserves links to indexed corrections and versions. The selected preprint PMID 41377521 is excluded and its linked later version is outside the selected frame. The analysis does not refill an excluded slot.

| Provisional disposition | Publication groups |
| --- | ---: |
| Included | 308 |
| Excluded | 135 |
| Eligibility unresolved | 1 |

The follow-up on #167 rechecked all 11 initially unresolved records. Six qualified and four were excluded. The remaining record, [PMID 32797268](https://pubmed.ncbi.nlm.nih.gov/32797268/), is a subscription chapter whose abstract describes a CHO case study. Its original-data status requires the case-study methods or data provenance. It remains outside the eligible denominator. Each recheck records its source and rationale in the screening decisions.

The [campaign review](campaign-overlap.yaml) identifies two confirmed uses of outside datasets and records the outcome of all four within-sample overlap checks. Three pairs describe separate principal experiments. The commercial NMR and Raman studies (PMIDs 37102403 and 38180295) still have uncertain overlap because the source records available for review do not identify the same-run membership. The strict tally keeps them separate. The overlap sensitivity merges that pair and has 307 eligible study clusters instead of 308.

[The study ledger](study-ledger.json) contains the decisions, exact discovery slot provenance, the per-cell denominator and the study clusters. The follow-up [intent adjudication](intent-adjudication.tsv) records a screened scientific aim, a candidate parent, a source locator, and the reason for each of the 209 decisions. Archived model citations prioritized review, with the remaining papers assessed from the selected sample. Across 308 eligible studies, 194 have at least one strict parent match, 108 have ambiguous mappings only and six have a relevant intent reviewed as unmatched. An ambiguous map remains outside the strict numerator. No individual SQIs received credit from the parent-level review. Independent evidence review and the human audit are tracked in [#174](https://github.com/lewiscelllabs/bioprocess-sq/issues/174).

## Handoff to provisional scoring

Use `demand.study_counts` for observed support counts and `demand.reconciliation_by_sq` to trace each canonical SQ's count to eligible study IDs. A study contributes once per matched SQ or objective. The reconciliation also lists sources removed from the earlier matched-publication count. For example, PMID 25384465 was released in 2014 and is out of window for SQ-0085 despite being returned by the registered historical query.

The strict tally currently has evidence for 72 pinned canonical SQs. An observed count of zero supplies no evidence for a demand score of zero. The scoring export under [#173](https://github.com/lewiscelllabs/bioprocess-sq/issues/173) can read `demand.ineligible_archived_demand_sources` for the 19 distinct excluded or eligibility-unresolved publications cited across 39 archived demand rows. Preserve the original scoring-run artifact and use the reconciled study IDs for recurrence. Targeted gap searches tracked under #174 have their own provenance and are outside these counts.

## Reproduce

From the repository root, replay the checked-in ledger without network calls.

```sh
python scripts/build_literature_study_ledger.py --check
python -m unittest discover -s tests -p 'test_literature*.py'
```

To retry the previously incomplete cells against the live index and capture a new independent retrieval log, run the following command. The checked-in ledger always uses the archived responses.

```sh
python scripts/retry_literature_inventory.py --timeout 110 --output /tmp/literature-inventory-retry.json
```
