# Shared-study coverage for 222 scientific question instances

This version 0.1.0 proposal maps the catalog at
[`3c56f45`](https://github.com/lewiscelllabs/bioprocess-sq/tree/3c56f45b1c406a81ca28f75d1e4b554846813a81)
to shared studies for the [#55 design gate](https://github.com/lewiscelllabs/bioprocess-sq/issues/55).
It builds on the two studies prototyped in
[PR #136](https://github.com/lewiscelllabs/bioprocess-sq/pull/136).
Read the [222-row coverage matrix](../benchmarks/synthetic/coverage-v0.1/sqi-study-coverage.csv)
alongside the [study and cohort definitions](../benchmarks/synthetic/coverage-v0.1/studies.yaml).

## Coverage and gaps

| Work relative to the two pilot studies | SQIs | What to do |
| --- | ---: | --- |
| Expand the FEED or MEDIA core | 42 | Retain the pilot links and extend run counts, time coverage and outcome/confirmation records. |
| Add a distinct cohort to FEED or MEDIA | 37 | Add the named comparison or sampling cohort and preserve its eligibility and analysis unit. |
| Create an additional study family | 134 | Of these, 33 use the proposed core of their new family and 101 require a named cohort within it. |
| Use a model or design fixture | 6 | Freeze inputs and assumptions and build an independent analytic or graph reference. |
| Defer to separate product review | 3 | Keep visible scope and evidence gaps for the three instances. |
| **Total** | **222** | Each SQI has one primary home and can draw on linked data from other studies where eligibility matches. |

**135 SQIs** need a measurement, measurement schedule, or reference assay
beyond the core data proposed for their study family. **138** need an additional
cohort or study panel. The flags overlap. The three separately governed product
cases are included in the 135 and have their own study-work status. The CSV
`additional_study_family` field includes those three as well as the 134 new
study cases.

Every shared benchmark needs an evaluation-specific reference. Of the 222,
**25** have references on existing standalone fixtures and need new reference
values for the shared runs, **4** have smoke examples from PR #136 and need
fuller benchmarks, **190** need a reference materialized from the proposed
design, and **3** defer their reference work with their product scope.
Existing fixture references are evidence of computational correctness on
their source fixtures. The shared study assignments are proposed.

## Study portfolio

| Study family | SQIs | Shared design anchor |
| --- | ---: | --- |
| FEED | 51 | Fed-batch histories, assigned timing and sealed future trajectories |
| MEDIA | 28 | Crossed formulations and clones with independent preparation blocks |
| CONTROL | 23 | Planned and actual process trajectories plus controlled policy contrasts |
| LOTS | 19 | Supplier/material lots, preparations and actual usage lineage |
| LINEAGE | 16 | Clone, passage, seed train and linked production measurements |
| RCA | 16 | Matched incidents, independent adjudication and corrective trials |
| OMICS | 14 | Cross-modal clone/run/sample linkage and orthogonal evidence |
| BATCH | 11 | Constant-volume trajectories and terminal batch cohorts |
| SCALE | 11 | Paired bench/pilot cohorts, independent replication and assay/site bridges |
| PURIFY | 8 | Upstream-to-downstream batch links and stage mass balance |
| STABILITY | 6 | Lot-to-aliquot storage, handling and independently measured outcomes |
| PERF | 4 | Linked perfusion streams, interruptions and matched mode comparisons |
| PRODUCT | 3 | Cross-product or cross-host/product designs |
| CELL_THERAPY | 2 | Independent donors and donor-paired contrasts |
| BIOMASS | 1 | Cultivated-cell source and measured biomass |
| VECTOR and POTENCY | 3 | Separately governed product evidence scopes |
| DECISION | 6 | Frozen model inputs, calibration provenance or graph assumptions |

The mapping uses **17 study families** plus the model-fixture family. A study
family is a reusable design with common records and shared context. Named
cohorts define compatible contrasts within it. Families may share observations
only when the actual run, sample, assignment, timing and holdout restrictions
match. A single mode-comparison view, for example, can combine eligible batch,
fed-batch and perfusion runs while retaining their study and run identifiers. It still
needs a common measurement protocol and explicit treatment of mode-specific
context. Reuse of the same assay label across studies is insufficient.

### How to use the matrix

- **Study and panel.** Use `study_work` to distinguish expanding a pilot core,
  adding a pilot panel, building another study, planning a separate review,
  or constructing a model fixture. A panel names the kind of cohort. Several
  EVALs may require separate randomized arms or holdouts within it.
- **Eligibility.** Read `design_condition` with the pinned SQI and EVAL.
  SQI-0099 and SQI-0217 share FEED, but their randomized treatment and forecast
  holdout units remain independent design constraints. SQI-0221 and SQI-0222
  share MEDIA, but one holds out preparation blocks and the other holds out
  clones. A pipeline combining their model outputs would require an appropriate
  joint split.
- **Measurements.** `additional_measurements` is relative to the study's
  proposed `core_data`, even where those core records have yet to be produced.
  `measurement_additions` names the assay, threshold follow-up, timed series
  or related linked record. For example, SQI-0009 adds a paired harvest
  high-mannose assay to the day-5 forecast cohort, while SQI-0013 can use the
  core timed VCD series. Study counts describe planning scope rather than
  collection burden.
- **Reference.** `reference_kind` identifies the primary independent
  reference strategy. A descriptive calculation should use a separately
  computed, frozen answer on the eligible population. A planted effect needs
  its declared estimand and a separately measured or calculated realization.
  Held-out and orthogonal references preserve the scorer boundary. A feasible
  set needs defined candidates, thresholds, ties, and empty/unresolved states.
  The per-case `reference_answer_proposal` states what to build or verify.
- **Evidence.** `current_evidence` separates existing standalone fixtures,
  the four design smoke checks, and protocol-only records. Confirm each
  design's sample size, scientific adequacy, units, threshold semantics,
  and scoring through [#32](https://github.com/lewiscelllabs/bioprocess-sq/issues/32)
  and [#33](https://github.com/lewiscelllabs/bioprocess-sq/issues/33).

Expand FEED and MEDIA first. Together they provide proposed study homes for
79 SQIs, subject to the named cohort and measurement requirements. LOTS,
CONTROL and LINEAGE add shared material, process and lineage links to those
studies. RCA and SCALE can then test independent evidence and transport.
This sequence is based on design reuse and the cases already exercised in
PR #136. Literature-based weights from [#97](https://github.com/lewiscelllabs/bioprocess-sq/issues/97)
still need review before they drive corpus allocation. Use the matrix as a
worklist within #55 and carry its approved version into the full generator
work under [#30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30).
