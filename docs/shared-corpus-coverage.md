# V1 shared-study coverage design

Design version **0.2.0** covers the complete V1 portfolio pinned in the
[shared corpus interfaces](corpus-interfaces.md) at [`95b6d11`](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog).
The [SQI study matrix](../benchmarks/synthetic/coverage-v1/sqi-study-coverage.csv)
and [study, control and reference definitions](../benchmarks/synthetic/coverage-v1/studies.yaml)
are the versioned design inputs for #55 and #204. Later V2M2 admissions do not enter V1.

## Recovery and accounting

Recovered the 222 rows and study definitions from [PR #137](https://github.com/lewiscelllabs/bioprocess-sq/pull/137)
at `36fa2f7`. Compared the parsed original SQIs, reciprocal EVALs and parent SQ
records at `3c56f45b` with the frozen V1 versions. All 222 SQIs and EVALs
and their 214 parent SQs matched field for field. The matrix preserves their
study/panel, design, measurement and reference proposals, and historical
evidence levels. It refreshes the pinned source locators, adds independent-unit
guidance and identifies missing evidence. No recovered scientific record
required remapping due to meaning drift. The 64 V1 additions include seven new
canonical parents. The four FEED and MEDIA smoke cases from [PR #136](https://github.com/lewiscelllabs/bioprocess-sq/pull/136)
at `3b0ae2d` retain their historical status and design lessons, including
separate reference records and the distinction between sampling and release.
No pilot data or form changes were brought forward.

| V1 accounting | Count and denominator |
| --- | ---: |
| SQI/EVAL pairs with an explicit disposition | 286 / 286 |
| Planned design and reference strategy | 250 / 286 |
| Partial design, with a material evidence or design gap | 33 / 286 |
| Unsupported estimand-and-design combination | 3 / 286 |
| Canonical SQs with at least one planned mapping | 204 / 221 |
| Canonical SQs with all pinned instances planned | 192 / 221 |
| Existing standalone executable fixture evidence | 25 / 286 |
| Historical prototype smoke evidence | 4 / 286 |
| Protocol-only evidence | 257 / 286 |
| Shared corpus generated, executed or scientifically qualified | 0 / 286 |

A planned design specifies a plausible eligible cohort and strategy for an
independent answer. Partial marks an unresolved material dependency, including
the recovered orthogonal-reference cases with no fixture or smoke demonstration
of those independent observations. Unsupported marks a concrete combination
without a proposed V1 implementation. The three retained rows cover a governed
feasible-set decision (SQI-0206), an intervention contrast (SQI-0207) and a
held-out potency label (SQI-0208). Each needs separate product-specific endpoint,
design and reference approval. Other questions in those objectives remain in
scope. The matrix records conditional limits on all mappings, including the
planned ones.

Each SQI has one primary home for auditing. Bridge cohorts can contribute
observations or later support additional bindings under #49/#203. Count the union
of distinct SQIs or parent SQs across views. A second dataset, split, scenario
variant, or binding gives no additional portfolio credit. Objective counts
partition the portfolio. Studies and domains can share canonical parents, and
multi-domain counts overlap.

## Shared studies and eligible bridges

All row counts below use the frozen 286-SQI denominator.

| Study homes | SQIs per home | Why they share a design |
| --- | --- | --- |
| FEED / MEDIA | 65 / 40 | Run and preparation-block backbones respectively. Assigned feed, observational feedback and frozen stopping policies have distinct eligibility. Dose responses, mixture families, equivalence and full factorials share laboratory context while preserving their assignment structure. |
| CONTROL / BATCH / PERF | 25 / 11 / 9 | Control telemetry and policy trials use shared process clocks. Constant-volume batch and exchanging perfusion have distinct boundary terms. A mode bridge requires matched biological phase and compatible assays. |
| LOTS / LINEAGE / RCA | 20 / 20 / 29 | Actual material use and seed-tree ancestry connect upstream records to runs. RCA needs chronology and independent evidence for rival explanations. Cluster-assigned corrective trials remain distinct from retrospective matching. |
| OMICS / PRODUCT / SCALE | 24 / 4 / 12 | Matched samples link molecular and phenotypic layers. Tracer, host-balanced and tracked-cell designs need separate cohorts. Cross-product and cross-scale evaluation require independent target support and explicit bridges. |
| PURIFY / STABILITY | 8 / 6 | The harvest-to-batch-to-operation-to-lot spine supports linked outcomes. Paired storage/handling aliquots remain nested within lots. |
| DECISION / CELL_THERAPY / BIOMASS | 7 / 2 / 1 | Frozen decision fixtures, donor-blocked designs and independent cell-source-linked cultures have different sampling frames. |
| VECTOR / POTENCY | 2 / 1 | Separately governed product scopes with explicit unsupported dispositions. |

Bridge only with verified entity, assignment, context, time and assay
compatibility. For example, the RCA handling bridge can use a PURIFY-linked
harvest only with paired stabilized and routine aliquots and independent
aggregation evidence (SQI-0243). A campaign-disjoint glycan forecast can share
FEED run history with OMICS only when serial assays were released by cutoff
(SQI-0261). Cell-state composition from repeated snapshots (SQI-0229) cannot
supply individual first-entry incidence (SQI-0283). The extracellular lactate
balance (SQI-0264) can verify a reversal in net exchange. Attribution to
intracellular flux (SQI-0230) requires independent tracer evidence and may
still yield feasible ranges. Full factorial support is essential for the
basal-by-feed interaction (SQI-0285).

The matrix gives the primary study and panel, design and independent grouping,
extra observations relative to study core, frozen EVAL result type and split,
reference work and conditional unsupported case. Read the linked SQI and EVAL
for detailed landmarks, exact variable definitions, eligibility and proposed
metrics. Whole run, preparation, lot, clone/founder, seed tree or campaign
groups follow the design and split. Repeated measurements, cells, aliquots
and technical replicates do not increase independent sample size. In cutoff
evaluations enforce both `sampled_at` and `available_at`. Retain censoring,
competing events, and missing inputs separately from negative labels.

## Independent answers and controls

Use the pinned EVAL's estimand and result type with the row's
`reference_answer_proposal`. The study definitions specify the associated
correctness, computational independence and estimand identifiability review
requirements separately. Each bound scenario will need evidence, assumptions,
and uncertainty for each property under #49/#203. Calculation references
need a frozen eligible population and an independent implementation.
Held-out labels require locked, grouped partitions and independently
produced outcomes. A planted mechanism can support reference correctness
and independence after verification. Whether the analyst can identify its
effect depends on observable design, assignment, overlap and assumptions.
An orthogonal measurement needs its own error assessment, including shared
sources of bias. Existing fixture references must be recomputed for the new
eligible cohorts.

The control plan includes positive/reference-complete targets in planned rows,
negative equivalence and dilution-only or no-increment controls, and explicit
`insufficient_evidence` dispositions for exchange-only flux attribution,
campaign-aliased lot attribution and death-rate recovery without lysis evidence.
The design controls have no generated observations or oracle values. #203
owns instantiation, reference and split verification, including held-out truth
and its separation from analyst-visible data. #32 owns scientific qualification
against a precisely scoped, versioned design. Computational recovery and human
scientific approval are separate.

## First tranche and sequencing

The prior FEED/core and MEDIA/core cohorts are the first design tranche. They
exercise randomized contrast, time-bounded forecast, a constrained candidate
set and grouped confirmation through SQI-0099, 0217, 0221 and 0222. The
proposed tier contains 46 / 286 planned SQIs in those two panels. Another
204 / 286 planned SQIs enter coverage expansion. The 36 / 286 partial or
unsupported SQIs enter evidence resolution and stay in all V1 denominators.
Work on difficult cases can proceed in parallel. These are design tiers,
not a generation schedule or sample-size commitment.

Within expansion, the default greedy order maximizes the number of newly
represented canonical SQs per panel, with each SQ weighted `1/221`. Ties use
the #97 balanced midpoint score over those same new parents and then stable
panel ID. Siblings give one contribution under any scenario. LOTS/culture-link,
MEDIA/nutrient-response, CONTROL/core and RCA/matched-runs are the first four
expansion panels in that order. Scientific, commercial, balanced and
equal-dimension alternative orders each use the exported unknown-score fills
0, 2.5 and 5. For example the scientific zero-fill starts with MEDIA, CONTROL,
LOTS and BATCH after the anchors, while the commercial midpoint starts with
LOTS, MEDIA, CONTROL and RCA. These imputation scenarios are sensitivity
analyses. A zero fill does not change a portfolio membership or evidence status.

Use the [provisional #97 exports](../review/priorities/v0.2/handoff-v0.2.1/README.md)
at their original 221-SQ / 285-SQI pin. The canonical IDs reconcile exactly
to V1. SQI-0286 is the one V1 design outside that export. Its parent SQ-0216
participates under its existing weight, with no imported SQI-level evidence or
new weight. This preserves all 149 / 221 canonical SQs with no strict observed
study match. Feasibility does not enter value weights. All 15 rows in the
[#145 v0.3 handoff](../review/issue-145/benchmark-priorities-v0.3.md) resolve at
V1 per [the #158 reconciliation](https://github.com/lewiscelllabs/bioprocess-sq/issues/158#issuecomment-7625192206).
The older 268-SQI denominator is historical. Weighted clone equivalence
(SQI-0286) is in V1, and continuous-exchange productivity remains an external
admission decision in #181.

## Parallel interfaces and open decisions

| Workstream | Handoff from this design and decision still open |
| --- | --- |
| #201 | Study/panel IDs are planning keys. Bind identities, nested units, bridges and assay availability via the entity contract. Decide units and storage/budget, especially dense schedules and tracked cells. |
| #202 | Use cohort-level compatibility, inventory cases, mechanism-dependent gaps and controls when selecting coupled mechanisms. Calibrate plausible ranges, delays and variation. Numeric settings inherited from #136/#137 (including eight runs per arm for the feed pilot design) are illustrative pending power and precision review. |
| #49 / #203 / #33 | Bind scoped EVALs and output shapes against the joint template/reference contract before runner implementation. Resolve reference units, uncertainty, metrics, power, overlap, split groups and cross-EVAL split dependencies. Keep runner and oracle configurations outside the browser and analyst projections. |
| #32 | Review adequacy by study and EVAL, distinguish reference properties, include partial, unsupported and computational-only legacy fixtures. No qualification status has been assigned by #200. |
| #213 | The coverage panel uses an allowlisted projection of the versioned pinned matrix. Objective, domain, study and status filters operate on V1. Frozen links point to exact catalog lines. Existing fixture/result display keeps its original live scope. Shared entity drilldowns and actual qualification/execution views remain with their producing workstreams. |
| #204 / #55 | Walk through the first four pilot cases, the SQI-0243 aliquot bridge, SQI-0286 blocked equivalence and a deliberately non-identifiable case. Confirm units, constraints, support, release-time checks, tranche and reference independence with a maintainer before approving the integrated design. |

V1 is a synthetic design with no experimental validation. Transfer estimates
apply to supported synthetic contexts, rather than establishing transport to
real sites, scales or products. The plan leaves open precision and compute
budgets, confirmation block counts, thresholds, product assay qualification
and outcomes under insufficient support. #55 approval precedes corpus
generation. MIAYBE requirement derivation and TERROIR mapping are separate.

## Validate and inspect

Run from a checkout with the frozen catalog commits in its history.

```sh
python scripts/shared_study_coverage.py > coverage-report.json
git fetch origin pull/136/head pull/137/head
python scripts/shared_study_coverage.py --check-recovery > coverage-report.json
python -m unittest discover -s tests -p test_shared_study_coverage.py
python scripts/generate_catalog_explorer.py --output /tmp/catalog-explorer/index.html
node tests/catalog_explorer_browser.cjs /tmp/catalog-explorer/index.html
```

The report includes the global pin and distinct SQ/SQI counts for each study,
objective and domain, planned any/all-instance coverage, the priority handoff
discrepancy and all panel orders. In Benchmark Explorer open **Shared-study
coverage plan**. The panel reports the frozen denominator under every filter,
shows historical evidence separately, and links to the pinned SQI and EVAL.
Offline and Pages builds use the same projection. Live deployment and human
inspection follow the maintainer's review.
