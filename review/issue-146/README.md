# M2.1 catalog expansion closeout review

Step 5 of [#13][parent], prepared for maintainer decision in [#146][step5]. The 40 planned sibling designs in [#157][batch] and six further planned designs in [#159][admissions] are merged. The [maintainer scope decision][scope] requires four additional designs for #13. Closure awaits their catalog merge and the checks below.

## Acceptance checklist

| #13 criterion | Disposition at review | Evidence |
| --- | --- | --- |
| Complete the M2 scientific-review prerequisite and accept a pilot on existing records | **Working-pilot gate met. Formal #23 closeout is open.** | [#58–#62][review] are closed. The maintainer-authored [#141][proposal] records pilot verification, [#67][pilot] documents the automated dry-run, and [#122][live-review-a] and [#123][live-review-b] record live reviews of existing SQ/SQI pairs. See the [prerequisite reconciliation](#scientific-review-prerequisite). |
| Complete #76 and use it before expansion | **Verified.** | [#76][overlap] is closed; implementation merged in [#78][checker]. |
| Audit every canonical SQ and SQI, prioritizing upstream RCA, media design and forecasting | **Verified.** | The [#142 audit][audit] enumerates 216 SQs and 239 SQIs at its candidate pin and records the rationale and 48 gaps. The [#143 matrix][dispositions] assigns all 48 a route. Readiness confirmations are recorded on [#142][audit-confirm] and [#143][decisions-confirm]. |
| Add distinct SQIs with stable IDs, concrete bindings, assumptions, aligned parents/patterns and reciprocal EVALs; route distinct intents to admission | **Step 3 batch merged. Four required designs pending catalog merge.** | [#144 ledger][ledger], [#157][batch] and [#159][admissions] account for 46 merged pairs. All 46 are planned. [#150–#155 were adjudicated][admissions], with #152 reusing an existing parent. The [maintainer decision][scope] adds four required designs to closeout scope. [#160][triage] owns implementation through #141 or a successor. |
| Review material remaining gaps using the merged catalog, audit, dispositions and research demand | **Verified.** | [#145][step4] closed via [#161][handoff-pr]. The [gap review][gaps] covers nearest records, scientific distinction, uncertainty and disposition. All 48 rows of the [reconciliation][reconciliation] match the two earlier ledgers. |
| Run #76 by batch against existing siblings and within the batch, document flags and scientific rationale, and file standalone cases selectively | **Verified as advisory evidence.** | [#157's batch report][batch] and the [#144 ledger][ledger] record the flagged pairs and retention rationale. The pinned catalog rerun found 53 comparisons with insufficient comparable bindings, including 43 involving #157 designs and two involving #159 designs, with one pair shared across those counts. #152's ammonia forecast rationale is in [#159][admissions]. These cases remain available for scientific review with the binding limitations disclosed. |
| Maintain per-SQ coverage and separate advisory author/critic findings, maintainer decisions and gaps | **Coverage plan reconciled. Scientific closeout pending.** | The [coverage plan](../instance_coverage_plan.yaml) now includes every merged SQI under its parent, including 41 links omitted in Step 3. The [regression check](../../tests/test_instance_coverage.py) requires exact membership. The audit and #144 overlap rationales are advisory. The [admission PR][admissions] links recorded maintainer route decisions on #150–#155. Catalog review flags and unresolved decisions are reported below. |
| Validate catalog records, links, EVALs, generated index/summary/explorer and tests, and report coverage and execution status | **Verified.** | [#157 PR validation][batch-ci] and [merged catalog validation][main-ci] passed. The checks for this closeout are recorded below. Counts derive from the pinned YAML. |
| Submit a documented, tested PR per AGENTS.md | **Verified for expansion.** | [#157][batch] and [#159][admissions] document the batches and validation. This closeout is submitted for review through #146. |
| Audit genomics/engineering, bulk and single-cell expression, proteomics, metabolomics/flux and cross-modal outcomes, including timing, granularity, evidence design and analytical objective | **Verified.** | The [#142 modality audit][audit] and [#145 remaining-gap review][gaps] document representative designs and gaps by objective, measurement layer and scientific use. See the coverage table below. |
| Expand meaningful modality scenarios and route missing canonical intents through admission | **Step 3 scope merged. Direct proteomics–aggregation and two media admissions remain required.** | [#144][ledger] and [#159][admissions] cover the added molecular and cross-modal examples. [#160][triage] and [#158][next] track the additional cases below. |
| Share a versioned benchmark subset and remaining gaps with #55 | **Verified.** | [#55 handoff][handoff] identifies [v0.3][priorities], the same catalog pin, the selected designs and the remaining gaps. The 15 triples reconcile to 13 planned designs and two existing executed synthetic controls. |
| Use #97 demand evidence and refresh it against the expanded catalog before benchmark prioritization | **Provisional handoff delivered. Full demand refresh pending.** | [#145][gaps] rechecked all five included studies against the expanded catalog and records the provisional alignments. The [v0.1 pilot][literature] supplied two strict objective signals and zero confident SQI matches or allocation weights. [#97][demand] owns the broader refresh. Confirm whether the provisional handoff satisfies M2.1 and keep the refresh as a dependency before #55 allocates benchmarks. |

## Scientific review prerequisite

[#13][parent] requires a working scientific-review workflow and maintainer acceptance of a pilot on existing records. The five component issues #58–#62 are closed. [#67][pilot] exercises the queue, findings, illustrative decision export and release dry-run. The maintainer-authored [#141][proposal] explicitly confirms end-to-end pilot verification. The merged [#122][live-review-a] and [#123][live-review-b] record actual maintainer-submitted decisions on two existing SQ/SQI pairs and corroborate the live review path. This satisfies the working-pilot gate for the expansion.

[#23][review] remains open as the parent workflow ticket. Its formal closeout and the detailed manual dry-run record requested in #67 remain to be reconciled on #23. The evidence cited here establishes maintainer acceptance of the pilot and actual review use. A public release and #14 rights clearance are outside the #13 pilot gate.

## Catalog at the current merged pin

The current merged catalog reviewed here is [`876ecdd73651aa7f9e83a2c09b20ccfd121743be`][pin], the same revision cited by [#55][handoff]. At the start of this PR, main was [`28653d90550b5786154ba83eda02b13f792a3107`][step4-merge]. Comparing those commits gives three added #145 review artifacts and identical catalog and instance-index trees. The closeout changes coverage documentation and its regression test.

| Record | Main at audit start [`12e4fa7`][base] | #142 audit including #141 [`85c9370`][audit-pin] | Merged closeout [`876ecdd`][pin] | Delta from audit / from starting main |
| --- | ---: | ---: | ---: | ---: |
| SQPs | 48 | 50 | 50 | 0 / +2 |
| Canonical SQs | 214 | 216 | 219 | +3 / +5 |
| SQIs | 222 | 239 | 268 | +29 / +46 |
| EVALs | 222 | 239 | 268 | +29 / +46 |
| Planned EVALs | 197 | 214 | 243 | +29 / +46 |
| Executed synthetic EVALs | 25 | 25 | 25 | 0 / 0 |

The audit included two proposed patterns, two proposed canonical questions and 17 SQI/EVAL pairs from #141. Those proposed patterns, canonical SQs and pairs remain outside the merged pin. The 46 added pairs are 40 #157 siblings and six #159 admission follow-ups, which include five new parents and one sibling under SQ-0134. The 268 total is the verified interim count while the four required designs await catalog merge. All catalog records shared with the original main baseline in the four counted collections are unchanged.

The 219 canonical SQs comprise 201 upstream and 18 extension SQs. The catalog has 10 objective and 22 domain terms. Supporting SQ-0138 is outside the canonical population. Of the canonical SQs, 174 have one design, 41 have two, and four have three. A single example may be provisionally sufficient where an alternative changes only sampling density or implementation without a different analytical case. The [per-SQ audit][audit] and [coverage plan](../instance_coverage_plan.yaml) record where different comparators, timing, evidence or deployment contexts justify more designs.

| Objective | Starting main SQIs | #142 audit SQIs | Merged SQs | Merged SQIs |
| --- | ---: | ---: | ---: | ---: |
| Association | 43 | 44 | 43 | 49 |
| Characterization | 33 | 33 | 34 | 40 |
| Comparison | 16 | 17 | 17 | 20 |
| Diagnosis | 18 | 22 | 16 | 28 |
| Explanation | 27 | 29 | 29 | 32 |
| Forecasting | 17 | 20 | 14 | 22 |
| Optimization | 35 | 39 | 34 | 39 |
| Prediction | 14 | 14 | 14 | 17 |
| State estimation | 8 | 10 | 8 | 9 |
| Transfer | 11 | 11 | 10 | 12 |
| **Total** | **222** | **239** | **219** | **268** |

| Modality or evidence context | Representative merged coverage | Remaining distinction |
| --- | --- | --- |
| Genomics, engineering and lineage | SQI-0270 characterizes passage-linked subclone composition. SQI-0245 tests lineage evidence for diagnosis. SQI-0262 tests founder-held-out prediction of expression loss. | Additional construct, lineage or context cases need a different estimand or validation regime. |
| Bulk expression and cross-modal forecasting | SQI-0261 tests incremental serial RNA information for a harvest glycan forecast with campaign holdout. SQI-0280 compares paired parental-host RNA and protein. | SQI-0227 proposes a separate perfusion and extracellular-metabolite forecast. |
| Single-cell state and expression | SQI-0271 compares within-state expression. SQI-0283 characterizes tracked-cell first transitions. SQI-0253 measures an intervention effect on a run-level phase-occupancy trajectory. | SQI-0229 concerns repeated population fractions. SQI-0225 concerns a fixed day-5 response. |
| Proteomics | SQI-0273 links production-stage protein abundance with later specific productivity. SQI-0280 covers paired RNA/protein host comparisons. | SQI-0228 targets a direct protein–aggregation association. |
| Metabolomics, balances and flux | SQI-0264 characterizes dilution-aware exchange reversal. SQI-0269 estimates contemporaneous metabolic state under ambiguous flux explanations. | SQI-0230 addresses intracellular mechanism around reversal and needs identifiable independent evidence. |
| Process, phenotype, productivity and CQAs | SQI-0243 tests source-discriminating aggregation RCA. SQI-0277 addresses intervention and mediator controls. SQI-0285 compares crossed basal and feed formulations. SQI-0282 forecasts ammonia excursion risk before terminal intervention. | Joint reliability optimization and irregular-time titer estimation are separate coverage decisions below. |

Modalities overlap and are not a catalog-wide partition. These are representative designs with traceable IDs. The 243 protocol-only EVALs await execution evidence. The 25 executed EVALs are standalone synthetic fixtures with known answers. The pinned canonical SQ review flags are 212 pending and seven reviewed. The SQI flags are 261 pending, six reviewed and one deferred. All 46 newly merged SQIs are pending. Historical review decisions, approval of admission routes, and acceptance of the expansion scope are distinct decisions.

## Required merges and remaining closeout work

| Gap and criterion affected | Disposition and evidence requirement | Follow-up |
| --- | --- | --- |
| Basal-medium equivalence (SQ-0216/SQP-049; SQI-0223). Media design and canonical admission. | **Required for #13, pending catalog merge.** Admit the SQ and SQP with a same-clone incumbent equivalence contrast, a prespecified practical margin, and its linked planned EVAL. | [#160][triage] for admission via [#141][proposal] or a successor. [#156][dependent] stays blocked until the parent is admitted. |
| Titer optimization under joint viability and aggregation reliability (SQ-0217/SQP-050; SQI-0224). Media design and canonical admission. | **Required for #13, pending catalog merge.** Admit the SQ and SQP with an exemplar and planned EVAL for expected titer under a joint viability and aggregation probability constraint. | [#160][triage] via [#141][proposal] or a successor. |
| Irregular-reference titer estimation (SQI-0226, under SQ-0110). Priority and demand representation. | **Required for #13, pending catalog merge.** Add the sibling and planned EVAL for independently observed, withheld irregular assay draws. Accuracy between draws requires independently observed or planted reference truth. | [#160][triage] via [#141][proposal] or a successor. The oracle remains in [#55][handoff]. |
| Direct proteomics–aggregation (SQI-0228 under SQ-0080). Multimodal expansion. | **Required for #13, pending catalog merge.** Add the sibling and planned EVAL for direct production-stage protein abundance versus later aggregate fraction. Specify the lag and collection controls for the association. | [#160][triage] via [#141][proposal] or a successor. Study design needs remain visible in [#55][handoff]. |
| Continuous-exchange productivity (GAP-142-0018). Remaining scientific coverage. | **Carry the Step 2 deferral.** Specify whether the estimand is net generation or recovered output and define the volume-time denominator before drafting. | [#143 handoff][decisions-confirm] and [#158][next]. |
| Weighted clone-population equivalence (GAP-142-0216). Parent-dependent sibling. | **Defer with its parent.** The population estimand requires the equivalence question, shared margin and target population weights. | [#156][dependent]. |
| Remaining #141 variants and broader demand signals. Next coverage batch. | **Implement the distinct candidates in the #160 ledger.** The ledger records all 17 dispositions, including a revision to clarify the fixed-day S-phase endpoint. Reconcile overlapping #158 drafts against that ledger before implementation. Retain the broader and ambiguous literature intents for evidence extraction. | [#145 gap review][gaps], [#160][triage], [#158][next] and [#97][demand]. |

The [maintainer scope decision][scope] is recorded. Before closing [#146][step5] and [#13][parent], verify the four merged designs and reciprocal planned EVALs from [#160][triage], reconcile counts and coverage to the resulting merged SHA, and update the [#55 handoff][handoff] or document any revision difference. Record the #97 refresh disposition and final maintainer closeout confirmation on #146, then post the accepted evidence summary on #13.

## Verification

The scope refresh changes this review document only. The catalog, coverage-plan repair, and regression test are identical to the version tested in [the prior PR validation][prior-ci].

- Reconciled the four catalog collections across the original main, #142 audit, merged catalog and #145 merge. Joined all 48 gap IDs across three ledgers, checked reciprocal links and final SQP IDs for all 46 merged rows, and verified all 15 #55 handoff triples and execution states.
- `python scripts/validate_catalog.py`, `python scripts/generate_catalog_summary.py --check`, `python review/issue-142/verify.py` (3 checks), `python review/issue-143/verify.py` (4 checks), and `python -m unittest discover -s tests` (77 tests) passed.
- `python scripts/check_sqi_siblings.py` reran advisory comparison on the merged catalog.
- `python scripts/run_benchmarks.py` (14/14) and `python scripts/run_characterization_benchmarks.py` (11/11) on an isolated copy of the pinned catalog tree.
- Explorer build and Node smoke tests passed in hybrid and lexical modes with `python scripts/generate_catalog_explorer.py [--lexical-only] --output <html>` and `node tests/catalog_explorer.cjs <html>`. The local Playwright run could not start Chromium because the installed launcher had no browser binary. GitHub Catalog validation covers the browser checks.

[parent]: https://github.com/lewiscelllabs/bioprocess-sq/issues/13
[step5]: https://github.com/lewiscelllabs/bioprocess-sq/issues/146
[review]: https://github.com/lewiscelllabs/bioprocess-sq/issues/23
[pilot]: https://github.com/lewiscelllabs/bioprocess-sq/pull/67
[live-review-a]: https://github.com/lewiscelllabs/bioprocess-sq/pull/122
[live-review-b]: https://github.com/lewiscelllabs/bioprocess-sq/pull/123
[scope]: https://github.com/lewiscelllabs/bioprocess-sq/issues/146#issuecomment-7606308289
[prior-ci]: https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/48688590226
[proposal]: https://github.com/lewiscelllabs/bioprocess-sq/pull/141
[overlap]: https://github.com/lewiscelllabs/bioprocess-sq/issues/76
[checker]: https://github.com/lewiscelllabs/bioprocess-sq/pull/78
[audit]: https://github.com/lewiscelllabs/bioprocess-sq/tree/f6b1105b11e2130a06a3dfd1570d08e8d36e8bca/review/issue-142
[audit-confirm]: https://github.com/lewiscelllabs/bioprocess-sq/issues/142#issuecomment-7591057478
[decisions-confirm]: https://github.com/lewiscelllabs/bioprocess-sq/issues/143#issuecomment-7591622152
[dispositions]: https://github.com/lewiscelllabs/bioprocess-sq/blob/c8831e2b56a39446b8250797dfc92cb96fc9f81c/review/issue-143/gap-dispositions.csv
[ledger]: https://github.com/lewiscelllabs/bioprocess-sq/issues/144#issuecomment-7591964872
[batch]: https://github.com/lewiscelllabs/bioprocess-sq/pull/157
[admissions]: https://github.com/lewiscelllabs/bioprocess-sq/pull/159
[batch-ci]: https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/48622037040
[main-ci]: https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/48622910407
[step4]: https://github.com/lewiscelllabs/bioprocess-sq/issues/145
[handoff-pr]: https://github.com/lewiscelllabs/bioprocess-sq/pull/161
[gaps]: https://github.com/lewiscelllabs/bioprocess-sq/blob/0646ec7dfb1e2ef85f1c6ed6fbe016d85792d1fa/review/issue-145/README.md
[reconciliation]: https://github.com/lewiscelllabs/bioprocess-sq/blob/0646ec7dfb1e2ef85f1c6ed6fbe016d85792d1fa/review/issue-145/reconciliation.csv
[handoff]: https://github.com/lewiscelllabs/bioprocess-sq/issues/55#issuecomment-7605594658
[priorities]: https://github.com/lewiscelllabs/bioprocess-sq/blob/0646ec7dfb1e2ef85f1c6ed6fbe016d85792d1fa/review/issue-145/benchmark-priorities-v0.3.md
[literature]: https://github.com/lewiscelllabs/bioprocess-sq/blob/10667b1922ae9ff08842c2235f762c614ed76757/docs/literature/priority-pilot.md
[demand]: https://github.com/lewiscelllabs/bioprocess-sq/issues/97
[base]: https://github.com/lewiscelllabs/bioprocess-sq/tree/12e4fa7002d01c7d21dcbd0b9265c6be9e4afb03/catalog
[audit-pin]: https://github.com/lewiscelllabs/bioprocess-sq/tree/85c9370693a47ee827177ceee2d72984b174a439/catalog
[pin]: https://github.com/lewiscelllabs/bioprocess-sq/tree/876ecdd73651aa7f9e83a2c09b20ccfd121743be/catalog
[step4-merge]: https://github.com/lewiscelllabs/bioprocess-sq/commit/28653d90550b5786154ba83eda02b13f792a3107
[triage]: https://github.com/lewiscelllabs/bioprocess-sq/issues/160
[next]: https://github.com/lewiscelllabs/bioprocess-sq/issues/158
[dependent]: https://github.com/lewiscelllabs/bioprocess-sq/issues/156
