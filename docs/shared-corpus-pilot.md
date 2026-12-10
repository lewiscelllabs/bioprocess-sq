# Four-case shared synthetic corpus pilot

This version 0.1.0 design exercises four scientific use cases for the
[#55 design gate](https://github.com/lewiscelllabs/bioprocess-sq/issues/55).
It uses the public catalog at
[`3c56f45`](https://github.com/lewiscelllabs/bioprocess-sq/tree/3c56f45b1c406a81ca28f75d1e4b554846813a81),
with 222 SQIs across 214 canonical SQs. Four SQIs have worked designs here.
The other 218 remain outside this pilot. The four cases were chosen to
test different joins, holdouts, and output shapes. This selection uses
equal case weight. The small [#97 literature pilot](literature/priority-pilot.md)
offers a provisional feeding signal and no production weights. Compare a
top-three-objective allocation with an equal-weight baseline after the
expanded #13 and #97 scope and priorities are frozen.

## Two studies and four evaluations

| Study | Case | Design and reference | Qualification boundary |
| --- | --- | --- | --- |
| FEED | SQI-0099 / EVAL-0099 | Randomly assign eight independent runs per timing arm with fixed total feed, matched context, and a common harvest definition. Estimate early minus late mean titer in g/L and its interval. Build the synthetic reference from the prespecified intervention effect and separately verify the realized mean difference from the run-level outcomes. | The hand-built fixture has two runs per arm and checks the realized contrast, including duplicate sample measurements. A full run evaluates bias and interval coverage against the planted estimand over replicate draws. |
| FEED | SQI-0217 / EVAL-0217 | Use fed-batch runs known to be above threshold on day 3. Forecast the event-time distribution and probability of depletion by day 7. Preserve last-above and first-below times and incomplete follow-up. Hold out whole campaigns. | The fixture checks time availability and interval construction. Specify and validate the censoring-aware Brier estimator before scoring. Preserve a complete latent event time behind the scorer boundary for a synthetic calibration check. Compare with a development-only intercept model. |
| MEDIA | SQI-0221 / EVAL-0221 | Block same-product, matched-feed formulation experiments by independent media preparation. Prespecify the growth integration window, charge assay, harvest viability limit, and finite candidate set including the incumbent. Freeze the shortlist before confirmation on separate preparation blocks. Use independently calculated objective means and feasibility to enumerate the synthetic frontier. | The fixture checks point membership with ties, infeasible dominance, and empty-feasible-set handling specified. For qualification, report joint uncertainty in feasibility and dominance and leave uncertain membership unresolved. |
| MEDIA | SQI-0222 / EVAL-0222 | Cross candidate and common incumbent within same-product clones with independent culture runs and aligned harvest assays. Estimate each candidate-minus-incumbent titer contrast with uncertainty and then summarize heterogeneity. Keep all runs from each clone in the same partition. | Confirm direction and precision in held-out clones. Report lack of overlap if a clone lacks either arm. A pooled comparison can conceal an adverse effect in one clone. |

FEED shares runs, titer, interventions, and assay history across two cases.
Run assignment is the unit of evidence for the feed contrast, while campaign
is the unit of the forecast holdout. A recorded planned sum and actual
executed feed can diverge. A full benchmark will record both and distinguish
an assignment effect from an analysis restricted by adherence. MEDIA shares
formulation, clone, process and product records. The preparation-block and
clone holdouts apply to their respective evaluations. An analysis that feeds
outputs from one evaluation into the other needs a joint split; these
demonstrations fit and score each evaluation separately.

For the forecast, an observation must be measured **and available** by the
origin to enter the features. Feature extraction uses the observed input
view, then an evaluation-only label view derives event information after
the origin. A crossing between observations gives `(last_above, first_below]`.
A run still above the limit at its last verified measurement is right-censored
there. A last-above measurement before day 7 leaves day-7 status unknown.
For the qualified benchmark, preregister the observation-process assumptions
of the survival score and stress-test informative follow-up. One tractable
core design has a planned horizon assay and independently simulated missed
visits conditional on recorded covariates. Score horizon status using the
prespecified observation probabilities and compare with a held-out complete
synthetic-truth calculation. Change the scoring design if the assessment
schedule or missingness mechanism makes that comparison invalid.

For the candidate set, eligibility, objective direction, precision and a
prespecified tie rule determine dominance. One candidate dominates another
when it is no worse on both objectives and strictly better on at least one.
Distinct tied IDs remain distinct options. Store membership and endpoint
estimates together, with separate states for empty, unresolved, and missing
reference. Compare held-out membership and endpoint uncertainty to the
independent reference. A set-size match alone can give credit to the wrong
formulations.

## Linked data

```mermaid
erDiagram
    STUDY ||--o{ RUN : contains
    RUN ||--o{ SAMPLE : yields
    SAMPLE ||--o{ OBSERVATION : anchors
    STUDY ||--o{ EVALUATION : supports
    EVALUATION ||--o{ REFERENCE : scores
```

| Record | Key and meaning |
| --- | --- |
| Study | Stable study ID. Declares product, host, and the origin of the run-relative clock. |
| Run | Stable run ID and study FK. Includes clone, campaign, assignment or formulation, and preparation block as applicable. A run belongs to one study. A clone or preparation block can recur on multiple runs. |
| Sample | Stable sample ID and run FK. Records sampling day and an optional event such as harvest. Multiple same-time samples are valid. |
| Observation | Sample ID plus variable ID in the smoke fixture. Unit comes from the variable declaration. Includes assay-batch identity and the time at which this result becomes available. A production observation key must also accommodate assay replicate and revision IDs. |
| Evaluation | SQI/EVAL link, study ID, declared output, variables and task-specific partition. An analysis-ready view preserves original keys. |
| Reference | EVAL ID, immutable dataset/split revision, result type and keyed answer. Holds independent truth or the scoring reference behind a separate distribution boundary. |

See the [scenario matrix](../benchmarks/synthetic/corpus-pilot/protocol.yaml),
[linked input](../benchmarks/synthetic/corpus-pilot/observed.yaml), and
[smoke references](../benchmarks/synthetic/corpus-pilot/reference.yaml).
Null has a local meaning. A null split is inapplicable for the feed contrast.
A null first-below time with a right-censor flag denotes incomplete event
timing. Missing results and interval bounds must remain distinct from zero.
The fixture uses standard units with artificial settings chosen for arithmetic
checks. It supplies no calibration evidence.

## Toward the design gate

- **Generative relationships.** Clone and batch influence initial state. Assigned
  timing or formulation influences process state, which drives sampled
  growth and nutrient trajectories and harvest outcomes. Assay batch, noise,
  reporting lag and missingness affect measurements. Simulate positive, null,
  adverse, and non-identifiable cases. Keep the latent and observation processes
  separate. Test equal-count and imbalanced groups, missing links, and failed
  transfer. Add declared seeds and independent scorer reproducibility before
  generation. Choose scale by precision and grouped generalization diagnostics.
- **Additional science.** Expand the scenario matrix under #55. The pilot
  defers genetic and expression stability designs, linked omics, and RCA.
  Clone IDs alone do not support an expression question. Cross-modal expansion
  needs clone/construct/lineage keys and an explicit sampling and assay dependency
  model. Evaluate the broader #13 portfolio and #97 weights, add independently
  checkable scientific references, and report actual support and blind spots.
- **Distribution.** Keep narrow linked tables and a task manifest with pinned
  IDs, splits, units, checksums, seed, author and code revision. Export tables
  as Parquet and link modality-specific data by sample and feature keys when
  needed. Plan the Hugging Face dataset card, loader and scorer for a
  qualified public release. In a scored benchmark, separate the visible and
  scorer assets by access as well as filename. The public YAML examples expose
  both sides for reproducibility and serve as smoke tests.
- **Handoff.** Use the worked cases as examples for
  [qualification #32](https://github.com/lewiscelllabs/bioprocess-sq/issues/32)
  and [evaluation #33](https://github.com/lewiscelllabs/bioprocess-sq/issues/33).
  The integrated design still requires review and versioning before the full
  [generator #30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30).

Run `python -m unittest discover -s tests -p test_corpus_pilot.py` from
the repository root. The checks validate contract links, grouping, sample
lineage, censoring and known illustrative answers. Scientific qualification
and the official evaluation statuses remain governed by their respective
review procedures.
