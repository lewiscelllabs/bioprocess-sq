# Provisional literature priority handoff v0.2.1

[Issue #173](https://github.com/lewiscelllabs/bioprocess-sq/issues/173) combines the [archived local model run](../run/README.md#completed-local-scoring-run-provisional) and the [reconciled study ledger](../ledger-v0.2.1/README.md). The [registered v0.2 protocol](../README.md) fixes the catalog at `95eceef96760ae1cebebacabc039ab449a6b1197`. Independent evidence review and human audit are tracked in [#174](https://github.com/lewiscelllabs/bioprocess-sq/issues/174).

| Export | Contents |
| --- | --- |
| [evidence.json](evidence.json) | Input SHA-256 hashes and pins, study-count denominators and rankings, strict SQ-to-study links, all five archived dimensions, and objective-by-domain coverage counts with pinned denominators |
| [weights.json](weights.json) | Complete SQ scores, bounds, uniform SQ control, scenario weights at the objective/SQ/SQI levels, and sensitivity runs |
| [feasibility.json](feasibility.json) | Separate interim feasibility profiles and their cited PMIDs, with citations outside the eligible ledger flagged |

## Corpus and scoring coverage

The frozen protocol and replayed retrieval cover 20 of 20 search cells, 500 selected slots and 444 publication groups. The strict eligible denominator is 308 study clusters. It includes 194 studies with a strict parent match, 108 with ambiguous mappings only and six with a reviewed unmatched intent. The screen excluded 135 publication groups and left one eligibility decision unresolved. The strict count covers 72 of 221 pinned SQs. No study had an adjudicated SQI assignment. This stratified, title/abstract-led sample describes observed investigation in the screened corpus. Study recurrence is separate from market demand and from the five-dimensional model rubric.

| Prevalence view | Eligible denominator | Leading objectives and distinct study counts |
| --- | ---: | --- |
| Strict | 308 | Explanation 72, comparison 29, association 26 |
| Recent (2022 through the frozen cutoff) | 151 | Explanation 36, association 12, comparison 11 |
| PubMed retrieval view | 166 | Explanation 44, comparison 13, state estimation 13 |
| Europe PMC retrieval view | 173 | Explanation 33, comparison 18, association 15 |
| Plausible ambiguous parent credit | 308 | Explanation 101, comparison 40, state estimation 37, transfer 37 |
| Possible campaign merge | 307 | Explanation 72, comparison 29, association 26 |
| Unresolved eligibility included for denominator sensitivity | 309 | Explanation 72, comparison 29, association 26 |

Interface views retain every study with a selection in that interface, including studies shared across interfaces. Recent status uses the earliest eligible publication in each cluster. Plausible ambiguous credit counts each recorded candidate parent once per study and preserves the strict SQI mapping count. The unresolved eligibility view adds the subscription-limited chapter as a possible eligible study and leaves its intent unassigned. Eligible ambiguous and unmatched records already contribute to the strict denominator. The corpus and intent review retain uncertainty about campaign reuse, host, process mode and scale. The ledger provides the source records for stratified comparisons where those attributes can be established. Targeted gap searches and ELN evidence contribute no counts.

The model archive contains 764 numeric values and 341 unknowns across 1,105 dimension entries, with no final invalid-output flags. Twenty-nine SQs have all five dimensions scored. The evidence export retains the critic's values, cited PMIDs and rationale, with both passes preserved in the original archive. Archived packets precede the final eligibility and intent decisions. Thirty-nine archived demand rows cite at least one excluded or eligibility-unresolved publication. The export keeps the archived values and supplies a separate sensitivity that treats the affected demand components as unknown. Observed zero counts never become zero rubric scores. The model passes used the same model and evidence pool. The remaining provenance and possible scoring effects belong to #174.

The feasibility file carries forward the 67 interim assessment profiles with a source field. Other questions have unknown profiles. A profile with a citation outside the eligible ledger is flagged for review. Feasibility supplies no term in the value calculation.

## Using the weights

- `uniform_sq.weights` assigns each of the 221 pinned SQs `1/221`. It is the coverage control.
- Each named value scenario supplies its registered coefficients and the score `20 × sum(coefficient × dimension value)` on the 0–100 scale. `complete_scores` includes the 29 complete SQs. `score_bounds` uses 0–5 for unknowns and a supported range when present. The archive provides no ranges for known entries, so those bounds use the observed value at both ends. Objective mean score bounds average over pinned SQs in that objective.
- `unknown_score_sensitivity` uses fills of 0, 2.5 and 5 across all pinned SQs. Each weight equals the SQ score divided by that run's `score_sum`. Objective weights sum their canonical children. SQI weights split the parent's weight across the pinned specified designs with reciprocal evaluations, including planned and deferred designs. The unallocated-weight map accounts for any parent without eligible SQIs. This export allocates all parent weight across 285 eligible SQIs. SQI allocations describe scenarios for planning and have zero observed instance coverage.
- A weight multiplied by its run's `score_sum` recovers the imputed SQ score, the objective's summed score or the SQI's allocated score. A zero score sum produces undefined weights. `supported_range_sensitivity` gives the all-lower and all-upper endpoint runs. The endpoints describe score uncertainty and are not statistical confidence intervals on normalized weights.
- `stakeholder_interpolation` uses the registered fractions between balanced and each of scientific and commercial, crossed with the three unknown-score fills. `flagged_demand_as_unknown_sensitivity` reruns the four named scenarios with the affected demand scores blanked before imputation. Each defined run includes the leading three objectives with ties at the cutoff. Rankings can be reconstructed by descending count or weight, with catalog ID as the stable secondary key.

Association, optimization and characterization lead the balanced value scenario at midpoint fill. The scientific scenario at zero fill brings explanation into the top three. The prevalence leadership differs from the value rankings because the latter combine all five archived dimensions. Use the full set of policy scenarios in staged allocation.

## Downstream handoff

- [#13](https://github.com/lewiscelllabs/bioprocess-sq/issues/13) can use observed coverage, missingness and SQ-level sensitivity to identify areas for question expansion. Refresh the crosswalk after freezing an expanded catalog.
- [#55](https://github.com/lewiscelllabs/bioprocess-sq/issues/55) and [#30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30) can use the objective totals and SQI allocations to stage benchmark design and generation while retaining lower-ranked and unobserved scenarios.
- [#98](https://github.com/lewiscelllabs/bioprocess-sq/issues/98) can compare the uniform SQ control and value sensitivities when testing portfolio robustness. Freeze the agreed scenarios for that analysis and credit question value when a complete tested sufficient information set is available.

## Reproduce

Run from the repository root with its Git history and Python requirements installed. These commands use the committed inputs and make no model or literature API calls.

```sh
python scripts/build_literature_study_ledger.py --check
python scripts/export_literature_priority_handoff.py
python scripts/export_literature_priority_handoff.py --check
python -m unittest discover -s tests -p 'test_literature*.py'
```

The verifier checks the full pinned SQ and dimension coverage, study-count reconciliation, deterministic output, and conservation of weight across objectives and each parent's eligible scenarios. To compare a clean regeneration, pass `--output-dir` and a separate directory.
