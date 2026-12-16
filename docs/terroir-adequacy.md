# TERROIR representational adequacy — lean V1 review

**Status:** [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38) review evidence; actual TERROIR/ARBOR conformance blocked. This 3-SP assessment is a design-level review and local test of the information-preservation contract, not a CDM implementation, validated mapping, production redesign, or operational recommendation.

**December 16 continuation:** see the [independently SQ-derived executable CDM pilot proposal](terroir-cdm-proposal.md) for the corrected #37 inputs, local demonstration and additional effort approval gate. The observations below remain pinned historical assessment evidence. The merged #269 correction is the current MIAYBE contract; this report retains the #266 behavior only as historical evidence, not a current MIAYBE or TERROIR defect.

## Evidence and scope

The independent SQ-derived registry (#34, 221 SQs, 286 SQIs, 66 roles) is the conceptual model input. The accepted #35/#36 seven analytical fixtures and #199/#211 eligible corpus evidence are the scientific inputs. Consume the shared #37 profile and proposed definitions from merged [#266](https://github.com/lewiscelllabs/bioprocess-sq/pull/266) at 332720693de2450685a3bad5b23041ee6e307ecb. [Gate #257](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178) accepted the lean methodology, not an empirical minimum or independent scientific adjudication. See [#37 proposal](proposed-miaybe-reporting.md), [#36 evidence](information-ablation.md), and [#98 protocol](companion-figure-protocol.md).

- [Pinned review plan](../review/terroir-adequacy/review-plan.yaml): input commit, per-artifact SHA-256, source paths, grain, timing, units/basis, provenance, acquisition/remediation and resource status.
- [Generated results and feedback matrix](../review/terroir-adequacy/results.json): element-level design review, exact candidate SQI IDs, SQ incidence, mechanism anchors and named alternative sets, blocked CDM mappings, executable local tests, deferred role dispositions and selected corpus context.
- Eleven candidate specification roles and 17 necessary baseline roles are reviewed concretely; the remaining 38 inherit logical dispositions outside concrete review. A role in the union of required and alternate paths is not necessarily required for every SQI.
- Connected-repository searches for TERROIR and ARBOR, the main tree and available project material yielded no authorized versioned TERROIR CDM definition, source-to-target mapping, ARBOR ETL conventions/code or test endpoint. The project description specifies intended functionality, not actual tables or constraint behavior. No unpublished collaborator sources or legacy crosswalks are reproduced. No external endpoint was probed or modified.
- The source corpus freeze receipt and portable manifest exist in this repository; the frozen payloads and controlled runner outputs were not available. A matched #211 aggregate proves prior synthetic execution, not a payload for a new round-trip. Neither a guessed target table nor an alternative biological simulation is admissible.

## What was actually tested

Use disposable in-memory SQLite cell transport (field identity, source-record ordinal, typed value, fixture-level declaration). Row ordinals are not experimental unit IDs; this representation is deliberately **not** proposed as TERROIR's layout. Import A1–A7 source values, query rows with preserved identity, reconstruct the exact analyst fixture, and reuse existing #35 controls, methods and independent references. Verify the reconstructed fixture equals the source and that outcomes, including abstention, match both prespecified references and accepted #36 results. Expected answers are not stored in SQLite or passed to methods.

| Fixture / SQI anchor(s) | Preserved distinction | Positive and failure examples (local mechanism controls) |
| --- | --- | --- |
| A1 / 0001, 0054, 0068 | run and actual observation day | Peak 4 through day 2 for R1; absent run/day abstains; false join of R2 gives 9. |
| A2 / 0254, 0187 | independence grain vs row split | Group-held-out predictions 11, 13; row-split overlap and missing family rejected. |
| A3 / 0099, 0214 | separate randomized counts and observational strata, assignment evidence | Assigned, W-adjusted and Z-adjusted routes recover 2; crude 3 is not the estimand; missing assignment/adjustment rejected. |
| A4 / 0008 | actual sample and release times, decision origin, horizon and partition | Timely predictions 9, 11; delayed/future/target/unknown release inadmissible. |
| A5 / 0144 | independent assay source and calibration lineage | Independent normal/readout distinguishes artifact/process deviation; copied source or shared calibration fails. |
| A6 / 0115 | direct and calibrated signal routes | Both recover 4, 6; missing calibration abstains; imperfect proxy 4.5, 5.5 is not equivalent. |
| A7 / 0011 | candidate rates, limits and each replicate; alternate viability basis | Direct and complement routes give 2; deleting the failing replicate at rate 5 gives false optimum 5. |

All seven source fixtures and 33 reference controls were preserved. This still represents 11 SQI mechanism anchors, **zero newly verified catalog SQIs**; the fixture-local sufficient sets, insufficient sets and untested alternatives retain #35 dispositions. Do not promote implicitly declared quantities to a real measurement dictionary: A1 has run/day/value columns but no explicit measurement unit; A7 has numeric constraint columns whose basis depends on fixture assumptions. A6 calibration and A7 complement routes retain their conditional assumptions; their existence is not a demonstration of alternative routes in a biological corpus.

Eight deliberate failure probes discriminate layers. The mutations are **constructed tests**, not diagnosed production defects:

| Layer | Observation and disposition |
| --- | --- |
| Missing source information | Withhold A1 run key: method abstains. Logging/linkage can remove a manual requirement but cannot invent a missing key. |
| Ambiguous semantic binding | #37 example rejects mismatched analyte at same unit, mass/molar mismatch, unbound clock, actual/assigned comparison mismatch, numeric substitution for unknown. Retain source and unresolved state until reviewed mapping exists. |
| Representational loss | Removing A7's failing replicate changes optimum 2 to 5. Preserve observation and replicate identity/cardinality. Local illustrative #37 example also rejects missing release metadata outright; a demonstrated limitation of that example contract, not TERROIR. |
| Transformation failure | Wrong A1 run key changes 4 to 9; wrong scale changes 4 to 4000; wrong sample join rejected. Preserve original value + versioned transform, enforce referential integrity and reconcile against source. |
| Access/query failure | Dropped cell causes incomplete join, rejected before evaluation. Access failure is not evidence source or CDM lacks element. |
| Analytical/design limitation | Intact rows still yield A3 crude contrast 3, A6 imperfect-proxy mismatch, and A4 delayed availability abstention. More fields or successful ingestion cannot establish causal identification, assay equivalence or forecast admissibility. |

The additional **19 local semantic probes** replay the existing #266 illustrative cross-source normalizer and transport individual normalized observations and linked context. Retain original/canonical value, analyte, basis, source and mapping revision; study namespaces, unit/sample/observation keys; collection and release (24 h, 25 vs 30 h); method revision; factor level and assignment basis; clone/recipe/lot references and culture phase. Explicit unknown, not-applicable, withheld, unavailable and censored statuses survive without imputation. A repeat at the same sample/quantity retains distinct ID. Wrong grain, clock, method revision and absent recipe revision rejected. This is **illustrative semantic preservation**, not additional scientific fixtures, biological equivalence or TERROIR mapping. In particular the current example requires numeric release time even for a valid retrospective observation; it supports neither unknown release nor a multi-clock transform.

## Coverage and interpretation

All scoped matrix rows have CDM_path null, semantic_mapping_status untested and gap_class unresolved for **actual TERROIR**. Local classifications are separate. No exact, transformable, partial/lossy, unsupported or ambiguous production mapping can be assigned without target schema, source binding and evidence. Matrix requirements are acceptance conditions, not assumed paths.

| Denominator | Conceptual / local disposition | Actual TERROIR |
| --- | --- | --- |
| 66 independent roles | 11 proposal + 17 baseline reviewed; 38 deferred/baseline unresolved | 0 versioned mappings; coverage unknown |
| Seven fixtures, 33 controls | 7/7 source round-trips, 33/33 controls | 0 executed; 7 blocked |
| One eligible corpus context | #211 baseline previously matched 12/12 | 0 executed; 1 blocked |
| Sufficient sets / 221 SQs / 286 SQIs | Named alternatives and affected SQI IDs retained; no new verification | Not estimable |

Candidate role incidence uses the independent registry's candidate_slots (including alternatives) and checks against #37/#98 counts for field-scale roles. It is not completeness, harmonizability or answerability. Uniform canonical SQ weighting is primary. Prioritize joins (unit ID 204/221; observation link 197/221), actual endpoints (190/221), quantity/basis (measurement unit 174/221), clocks (sample 122/221; origin 121/221) before claiming coverage. Comparison group (58/221) can be high-consequence even if less frequent. Withholding endpoint, observation link or design-assignment lowers #98 conditional five-role projected any-instance counts to 17, 18 and 109 respectively. These are inherited projections, not actual availability.

Retain PI field-count elbow and illustrative burden curves: five-role shortlist conditionally projects 138/221 any-instance, 116/221 all-catalog-instance; seven roles at descriptive elbow project 173/221, assuming baseline and alternatives feasible. No recalculated elbow or empirical verified-only percentage. Stakeholder academic/scientific, balanced and commercial sensitivity results are inherited from #97/#98/#266; only 29 of 221 SQs have complete rubric scores, 562/764 known ratings are 4–5, and midpoint academic/commercial correlation is 0.910. Score compression and missingness limit discrimination; no rescoring.

## Actionable feedback

**P0 — prerequisite for actual TERROIR assessment (maintainer/TERROIR and ARBOR owners):** provide a read-authorized immutable CDM definition (entities, constraints, vocabulary bindings, versions), versioned ingestion mapping/transform conventions, query interface, isolated approved test target or documented adapter, and accepted #210 frozen bundle. Retain analyst/reference separation and #199/#211 context. No outside repository issue or change until approved. If unavailable, report an unresolved transferability test, not a failed CDM.

**P1 — high-value acquisition and integrity (#37):** keep the five-role shortlist conditional; require evidence of identity/grain and joins, explicit quantity/analyte/basis with source unit, actual sample and reference clock, actual/assigned contrast and factor/level. Observed value, observation linkage, design assignment and independent population are baseline requirements, not automatically manual fields. Reuse persistent ELN/LIMS keys, instrument dictionaries and actual controller events; derive only when documented and validated; request known manual definitions only where no valid route exists. Missing endpoint measurements cannot be recovered by annotation. Use status and conditional eligibility.

**P1 — distinguish release from observation validity (#37):** revise the illustrative semantic contract to support unknown/unavailable release of a previously observed measurement, retaining source value for eligible retrospective use but never prospective use until actual availability resolves it. Preserve separate sample and release clocks, and explicit alignment provenance. Separate observation status from timing status. This correction is warranted by the local example rejection; no new universal field mandate.

**P1 — transformation/query proposals (TERROIR/ARBOR owners, contingent on actual schema):** check namespace and ID joins across study/unit/sample/assay; preserve repeated observations and source grain, original plus canonical quantity and conversion version, explicit original/canonical times and release, versioned method/recipe and actual lot use/phase. Where source evidence exists, missing mappings or lossy transforms are CDM/ETL remediation, *not* annotation burden. Propose production fixes only after owner review of confirmed paths/failures.

**P2 — designs and qualified alternatives (#37):** conditional method + calibration/source independence, clone, recipe, lot, culture mode; no automatic biological equivalence based on unit/method/label. Recipe identity is not composition, contrast membership is not causal identification, planned intervention is not delivered exposure. A5/A6 may need independent calibration or orthogonal measurement; A7 missing constraints require measured outcomes if no qualified alternative. Link external certificate/composition only if revision, scope and use proven. Preserve direct/derived routes and their conditions; no new verified substitutes. Prioritize by independent SQ value and complete-route impact, not mere incidence.

**#99 manuscript synthesis:** present the generalizable workflow: independently derive conceptual information; distinguish reporting burden from representation, transformation and analysis; compare preservation and deliberate loss; feed gaps back to conditional MIS. Report 7 local fixture round-trips/33 controls, 8 authored failure probes, 19 semantic probes, 0 actual TERROIR conformance tests. Disclose 1 blocked biological context, unavailable CDM/ETL versions, no measured harmonizable coverage, no generalizable experimental claims. Keep optimistic projected routes distinct from verified sufficiency and actual representation. Do not assert TERROIR was found inadequate; evidence is unavailable. #38 remains open until maintainer scope decision and/or actual mapping evidence.

## Reproduce and complete blocked cases

From repository root in a full Git checkout (CI fetches full history):

```sh
python -m pip install -r requirements.txt
python scripts/check_analytical_fixtures.py
python scripts/check_terroir_adequacy.py
python scripts/check_terroir_adequacy.py --check
python -m unittest discover -s tests -p 'test_terroir_adequacy.py'
```

Local run from a GitHub file snapshot, not full checkout: original controls 33/33; new runner 7 fixtures/33 controls, 8 mutation and 19 semantic probes; deterministic report check passed; 5 regression tests passed. This targeted change does not edit catalog or evaluation contracts. Full catalog validation, corpus suite and repository-wide regressions not run locally because full checkout unavailable; ordinary CI remains to be inspected. Replay pins accepted inputs byte-for-byte and compares accepted reference outcomes. On a newer checkout such as merged #269, the runner detects changed inputs, archives the immutable #266 input commit into a temporary directory, verifies every recorded SHA-256, overlays only the #38 review runner and plan, and executes the original review in isolation. The tracked historical report must still match exactly; no current MIAYBE file is replaced. A missing commit or failed archive pin check fails loudly. See the pilot proposal for the separately replayed corpus baseline and current semantic contract.

The actual test remains small: for each A1–A7 use pinned source/reference and documented target paths; query required records and compare field value, status, timing, linkage and cardinality before rerunning existing controls. Record exact schema version, source/target paths, applicable conversion, query path, mapping classification, preservation and separate analytical result. For the **one** eligible context: core-peak_observed_vcd, SQI-0001/EVAL-0001, reference-complete from freeze SHA-256 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee; frozen qualification #199 and #211 aggregate linked by registry-links manifest. Obtain verified bundle (see [portable corpus verifier](../scripts/verify_portable_corpus.py) and [execution harness](../scripts/run_v1_corpus.py)); use existing context population/projection, not raw oracle data. Maintain unit/study/run, sample, assay, feature, actual sample and availability times, original unit/value/state and provenance, repeated daily measurements 0–5; compare source projection and existing per-run reference with 1e-9 absolute tolerance in registered 10^6 cells/mL unit. Confirm 12/12 only if independently recovered; preserve discrepancies and reasons. No other corpus contexts, new bindings, biological generation or large-scale experiments authorized. Blocked is neither pass nor unsupported mapping.

No official MIAYBE/TERROIR/ARBOR changes, exports, external communications, or production changes in this review.
