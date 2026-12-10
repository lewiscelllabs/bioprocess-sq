# Scientific adequacy of existing SQI scenarios

This advisory audit for [#142](https://github.com/lewiscelllabs/bioprocess-sq/issues/142) covers **216 canonical scientific questions (SQs), 239 concrete instances (SQIs), and 239 evaluation plans (EVALs)**. It found 168 provisionally adequate exemplar sets, 42 missing sibling scenarios, and six uncovered intents to check for separate canonical admission. Twenty-seven of the 48 gaps are high priority. Step 2 is [#143](https://github.com/lewiscelllabs/bioprocess-sq/issues/143).

- [Per-SQ audit ledger](sq-adequacy-ledger.csv)
- [Prioritized gap list](prioritized-gaps.csv)
- [Reconciliation tests](verify.py)

## Pinned catalog and reconciliation

The audit includes the proposed catalog from [PR #141](https://github.com/lewiscelllabs/bioprocess-sq/pull/141) at [`85c9370693a47ee827177ceee2d72984b174a439`](https://github.com/lewiscelllabs/bioprocess-sq/tree/85c9370693a47ee827177ceee2d72984b174a439/catalog). The [pin-time main revision](https://github.com/lewiscelllabs/bioprocess-sq/tree/12e4fa7002d01c7d21dcbd0b9265c6be9e4afb03/catalog) was `12e4fa7002d01c7d21dcbd0b9265c6be9e4afb03`. This choice lets the audit assess the #141 scenarios before deciding what remains missing.

| Record | Pin-time main | Audited revision | Additions to the audited revision |
| --- | ---: | ---: | --- |
| SQP | 48 | 50 | SQP-049 and SQP-050 |
| Canonical SQ | 214 | 216 | SQ-0216 and SQ-0217 |
| SQI | 222 | 239 | SQI-0223 through SQI-0239 |
| EVAL | 222 | 239 | EVAL-0223 through EVAL-0239, all planned |
| Supporting SQ | 1 | 1 | None |

All records in these five collections that were present on pin-time main are identical at the audit baseline. The additions comprise two new SQs with one exemplar each and 15 new exemplars under existing SQs. The separate objective and domain inventories contain 10 and 22 records. The 216 canonical SQs comprise 198 core-upstream questions and 18 extensions. Supporting record SQ-0138 is outside that count. Every canonical SQ has at least one SQI, with 196 having one and 20 having two or three. All 239 SQIs and EVALs reconcile through both the forward and reverse references. Each of the three pipe-delimited instance and evaluation fields in the ledger follows the same left-to-right order. The linked SQI review statuses use that order too.

## Method and interpretation

One agent reviewed the canonical question, pattern and signature alongside the linked instance designs and evaluation evidence. The review began with upstream RCA, media design and forecasting, then covered the other upstream and extension objectives. The review compared context, target, comparator, timing, experimental unit, granularity, design and acceptance conditions. Where signature fields were unbound, the canonical wording and instantiated design informed the advisory finding. MIAYBE fields and simulator feasibility were outside the scientific judgment.

Each row gives the most actionable disposition. The rationale also records what the existing examples support when a gap is present. **Provisionally adequate** means the set includes a representative design for the stated intent under identifiable assumptions. **Sibling scenario missing** means a materially different context or design appears to fit the parent intent. **Separate canonical intent uncovered** means the candidate calls for a different estimand or evidence standard from the anchor parent. These six candidates require a search for an existing home before deciding on admission. High priority reflects a consequential gap for upstream decisions, molecular coverage or pilot-supported relevance. Medium identifies a substantive boundary or generalization gap. Routine denotes rows without a proposed gap. Priorities are advisory and qualitative.

The ledger distinguishes the 214 protocol-only EVALs (status `planned`) from the 25 executed synthetic fixtures. Some protocol-only plans describe planted answers or exact acceptance thresholds. Their recorded execution status governs the count. The audit cites prior SQ and SQI review flags in separate columns. Seven SQs and six SQIs carry the source flag `reviewed`, and one SQI carries `deferred`. Each scientific adequacy judgment and proposed route in this audit is advisory and awaiting maintainer review. A synthetic pass demonstrates recovery in its defined fixture. Real-world adequacy remains to be assessed against representative experimental evidence.

## Findings by objective

EVAL columns count plans and fixtures. Disposition columns count canonical questions.

| Objective | SQs | Adequate | Sibling gap | Separate intent | Planned | Executed synthetic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Association | 43 | 37 | 6 | 0 | 42 | 2 |
| Characterization | 33 | 26 | 7 | 0 | 20 | 13 |
| Comparison | 17 | 12 | 4 | 1 | 16 | 1 |
| Diagnosis | 16 | 6 | 9 | 1 | 20 | 2 |
| Explanation | 27 | 23 | 3 | 1 | 28 | 1 |
| Forecasting | 14 | 8 | 5 | 1 | 17 | 3 |
| Optimization | 34 | 30 | 3 | 1 | 38 | 1 |
| Prediction | 14 | 11 | 3 | 0 | 14 | 0 |
| State estimation | 8 | 6 | 1 | 1 | 9 | 1 |
| Transfer | 10 | 9 | 1 | 0 | 10 | 1 |
| **Total** | **216** | **168** | **42** | **6** | **214** | **25** |

## Molecular and process outcome coverage

The IDs below identify representative plans and proposed gaps. Coverage refers to a design that links a measurement to the stated inquiry.

| Area | Current coverage at the audit pin | Proposed coverage for Step 2 |
| --- | --- | --- |
| Genomics and lineage | SQI-0035 describes copy-number trends across passages. SQI-0057 associates dosage with expression. SQI-0124 predicts later expression loss, and SQI-0155 compares early copy number and RNA for stable versus declining qP. | GAP-142-0024 distinguishes stable bulk means from passage-linked subclone shifts. GAP-142-0047 tests locus association at overlapping dosage. GAP-142-0117, GAP-142-0147 and GAP-142-0154 address founder-aware prediction, seed ancestry and loss of productivity. |
| Bulk expression | SQI-0049, SQI-0050, SQI-0086, SQI-0087 and SQI-0088 cover relationships with productivity, viability, growth and glycan quality. SQI-0141 uses a single available RNA profile in an incremental harvest-titer forecast. | GAP-142-0137 compares serial preharvest RNA, a snapshot and process-only inputs at the same information cutoff. GAP-142-0038 asks whether a joint parental-host RNA/protein contrast has a canonical home. |
| Single-cell expression and phenotype | SQI-0120 uses single-cell markers for apoptosis. SQI-0229 estimates low-proliferation fractions from single-cell expression through a transition. SQI-0225 tests a feeding intervention against a run-level day-5 S-phase fraction. | GAP-142-0039 separates within-state molecular differences from compositional shifts across viability groups. GAP-142-0092 tests feeding effects on phase dynamics. GAP-142-0113 calls for cell- or lineage-resolved evidence of transitions. |
| Proteomics | SQI-0228 adds host protein abundance linked to harvest aggregation. SQI-0109 links a biochemical activity measure to glycan quality through a proposed mediation design. | GAP-142-0078 links timed protein abundance to later specific productivity across lineages. GAP-142-0038 covers host-level RNA/protein comparisons. GAP-142-0146 distinguishes a host-linked production origin from handling-related aggregation. |
| Metabolomics and flux | SQI-0023 uses extracellular glucose balance for uptake. SQI-0080 links extracellular metabolites to growth phases. SQI-0107 and SQI-0230 compare identifiable modeled fluxes with exchange and tracer evidence. SQI-0227 proposes serial extracellular metabolites for a VCD forecast increment. | GAP-142-0010 and GAP-142-0011 capture dilution and continuous-exchange balances. GAP-142-0076 compares phase-specific exposure histories against glycan quality. GAP-142-0107 tests a contemporaneous metabolic state where multiple flux explanations remain plausible. |
| Process, productivity and product quality | SQI-0233 discriminates matched aggregation cases. SQI-0237 forecasts charge variants under assay latency. SQI-0235 ranks formulations across clone and scale contexts, and SQI-0224 adds a joint viability and aggregation reliability criterion. | GAP-142-0144 and GAP-142-0145 strengthen control and material RCA scenario coverage. GAP-142-0159 tests optimization within a fixed composition total. GAP-142-0128 and GAP-142-0134 add policy-aligned harvest and repeated-origin forecast targets. |

The planned single-cell transition example tests expression-derived state proportions against orthogonal labels. Cell-fraction trajectories alone leave individual transitions unidentified. Similarly, measured concentration trajectories, extracellular exchange rates and intracellular fluxes represent different evidence. The audit treats them accordingly.

## Priorities and open scientific decisions

- **RCA.** Separate clocks and process phase when locating onset (GAP-142-0139, GAP-142-0141). Require measured delivered actuation for execution discrepancies (GAP-142-0144). Trace overlapping lots and campaigns before attributing associations (GAP-142-0145). For GAP-142-0146, check whether SQ-0151 already admits the competing-origin scenario before pursuing a separate SQ.
- **Media design.** Resolve whether SQP-045 can express crossed complete basal/feed formulations (GAP-142-0086). Explicit substitution contrasts and closed-mixture constraints address different questions in association and optimization (GAP-142-0054, GAP-142-0159). Test phase carryover where nominal formulation pairs leave realized exposure underdetermined (GAP-142-0162).
- **Forecasting.** Lock input release times and forecast origin. A dynamic harvest definition or a competing intervention changes what can be observed (GAP-142-0128, GAP-142-0131). Comparing outcomes under alternative adaptive policies requires identification beyond conditional forecasting (GAP-142-0136).
- **Possible pattern review.** The six flagged candidates are parental-host joint molecular profiling, intact basal-by-feed interaction, lineage-resolved state transitions, adaptive policy effects, competing aggregation origins, and sequential harvest timing. Their gap rows record nearest-parent limitations and alternative mappings. The candidates require signature and pattern comparison in #143 before deciding whether any pattern should change.

### How #97 informed the audit

The [#97 pilot report](https://github.com/lewiscelllabs/bioprocess-sq/blob/10667b1922ae9ff08842c2235f762c614ed76757/docs/literature/priority-pilot.md) and [record-level evidence](https://github.com/lewiscelllabs/bioprocess-sq/blob/10667b1922ae9ff08842c2235f762c614ed76757/review/priorities/v0.1/evidence.yaml) screened nine records and included five primary studies. Its two intent matches and two unmatched intents were instructive. The feeding study (PMID 31342512) motivates the trajectory contrast in GAP-142-0092. SQI-0225 already covers the day-5 fraction. The soft-sensor study (PMID 25065633) informed SQI-0226, which covers evaluation at reserved irregular reference times under SQ-0110. Accuracy between those reference times remains unobserved. The basal-by-feed study (PMID 42862297) and parental-host molecular study (PMID 31066037) motivate GAP-142-0086 and GAP-142-0038. The feed study with ambiguous comparator and timing (PMID 37605365) remains a signal for checking SQ-0035 and SQ-0089. The pilot yielded zero confident SQI matches and has a small, CHO-heavy sample. RCA and forecasting priorities rely on scientific design judgment.

## Verification and handoff

From a checkout containing both pinned objects, run `python review/issue-142/verify.py` on the audit branch. If the catalog pin is absent, `git fetch origin 85c9370693a47ee827177ceee2d72984b174a439` retrieves it from GitHub. The three tests verify exhaustive SQ, SQI and EVAL membership, per-parent link and execution-status alignment, gap backlinks and allowed dispositions, and the pinned record-level delta from main. Inspect the gap list in priority order and join on `gap_ids` in the ledger to trace the judgment that motivated each scenario.

At the catalog pin, `python scripts/validate_catalog.py` and `python scripts/generate_catalog_summary.py --check` passed. `python scripts/run_benchmarks.py` passed 14 fixtures and `python scripts/run_characterization_benchmarks.py` passed 11. The regression suite (`python -m unittest discover -s tests`) passed all 76 tests at the same pin.

Maintainer confirmation of readiness for Step 2 and any deferred scientific adjudications belong on #142. Check whether the catalog incorporated #141 as proposed when selecting the Step 2 baseline. Any subsequent catalog changes need an ID-level reconciliation to this audit before reusing its findings.
