# TERROIR — #38 final acceptance assessment

**Decision (2026-12-17): recommend closure following maintainer acceptance of this PR for the bounded V1 assessment and approved executable pilot.** This is not an official CDM or MIAYBE release, a general minimum-information certification, a biological validation, or qualification of a deployed reference server. The 4–6 SP extension is not a prerequisite to accepting this scope or refining the provisional MIAYBE proposal; require separate maintainer approval and further evidence before claiming the remaining context/view pairs. No new adapter, corpus context, biological data, reference answer, ontology alignment or deployment is implemented here.

## Independent review and immutable evidence

Review baseline: merged main `b2a375c74f2a7d4863b4f89acd597752734cde7f` (#281). The original 3-SP design/adequacy assessment (#268) and additional approved 13-SP P0–P4 pilot constitute the scope of [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38). Review the merged artifacts, rather than treating the earlier blocked illustrative schema assessment as evidence of defects in the executable CDM.

| Accepted work | Relevant deliverable / decision evidence |
|---|---|
| #268 design/assessment | [method and separate baseline](terroir-adequacy.md), [pilot proposal](terroir-cdm-proposal.md); merge `7c3d037819dc8d72fd124865f8fd0bbebaf309ec` |
| #272 / #277 P0 | [versioned core](terroir-core.md), [contract](../review/terroir/core-contract.json); merge `1f9c8ebd8ba54f3e006face9ad7e06801e6db1fc` |
| #274 / #279 P1 | [fixture preservation](terroir-analytical-fixtures.md), [bindings](../review/terroir/analytical-bindings.yaml); merge `7cf09d637d73be641b35b0bceb265dcb005e0d9a` |
| #275 / #280 P2 | [strict frozen-corpus replay](terroir-corpus-replay.md), [binding](../review/terroir/corpus-binding.json), [aggregate](../review/terroir/corpus-replay.json); merge `6a6280f31ddf7ffb7c6ed88fde2ce2b94563b1e7` |
| #273 / #278 P3 | [local mapping](terroir-semantic.md), [contract](../review/terroir/semantic-mapping.json); merge `0d1b30dfd6b393ba493e7e51fe85ff4b9c7a8b78` |
| #276 / #281 P4 | [integrated replay](terroir-integrated-validation.md), [results](../review/terroir/integrated-results.json), [reporting occurrences and role dispositions](../review/terroir/integrated-feedback.json); merge `b2a375c74f2a7d4863b4f89acd597752734cde7f` |
| #37 corrections and reporting interface | [availability correction](proposed-miaybe-reporting.md#preliminary-38-feedback-and-availability-correction) (#269, `0b5262646294e5e902e1ff1e37035a3beec87338`), [#271](miaybe-terroir-interface.md) (`6aa6b3e3f80fcdd1873c4bfad0b25888cef40e4f`) |

The historical pins, accepted reports, independent 66-role registry, qualification/evaluation contracts and frozen references are unchanged. The added audit verifies the P4 report bytes against an explicit immutable hash, the control ID/status/reason set against the independent #35 references, the eligible context/view denominator against #211, and the role set against #34. It also independently calculates the *same registered estimand* with grouped SQL from canonical selected observations, using the accepted P2 source projection and CDM loader, not the existing worker's numerical reduction. This is one additional computational cross-check, not an independent biological model or new benchmark.

## Reproducibility

Use the exact [P4 documented operator procedure](terroir-integrated-validation.md#reproduce) and [P2 freeze receipt](terroir-corpus-replay.md#freeze-and-exact-reproduction). On a fresh full-history clone, regenerate privately at detached generator `91e70c24071ef6e3a910bb7de5a650929426c605`, not current main; require the exact #210 digest `929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee`. Use the pinned runtime from P2/P4 (Python 3.12.16, NumPy 2.3.5, PyYAML 6.0.3, matplotlib 3.10.8, threadpoolctl 3.6.0, DuckDB 1.4.3, jsonschema 4.26.0, referencing 0.37.0). With these installed, from this assessment branch, using an operator-only directory:

```sh
umask 077
WORK=$(mktemp -d /tmp/terroir38.XXXXXX)
git worktree add --detach "$WORK/generator" 91e70c24071ef6e3a910bb7de5a650929426c605
(
  cd "$WORK/generator"
  test -z "$(git status --porcelain)" &&
  python scripts/assemble_corpus.py --freeze "$WORK/v1-corpus" &&
  python scripts/assemble_corpus.py "$WORK/v1-corpus" --verify 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee &&
  test -z "$(git status --porcelain)"
) || exit 1
python scripts/check_terroir_integrated.py "$WORK/v1-corpus" > "$WORK/integrated-results.json" || exit 1
cmp "$WORK/integrated-results.json" review/terroir/integrated-results.json || exit 1
python scripts/check_terroir_final_assessment.py "$WORK/v1-corpus" "$WORK/integrated-results.json" > "$WORK/final-audit.json" || exit 1
TERROIR_P2_BUNDLE="$WORK/v1-corpus" python -m unittest discover -s tests -p 'test_terroir_corpus.py'
python -m unittest discover -s tests -p 'test_terroir_final_assessment.py'
# Remove controlled generator worktree and private outputs after review.
```

**Actual independent run:** fresh clone at the stated review baseline (Linux x86_64; pinned runtime above), detached generator clean before/after. Exact freeze exited 0 (`Verified V1 freeze`). Fresh P4 JSON matched the accepted report byte-for-byte, SHA-256 `2ee77b02b1dcdb2f6faff9043076ac0032d5900d3efa48f0a3a3d641cc0f398c`, including all 67 targeted regressions without skips. The independent SQL check recovered 12/12, same max absolute error `2.220446049250313e-16`; [aggregate audit](../review/terroir/final-assessment.json) records the observed denominators and result. Five P2 tests with the private bundle and two new assessment tests passed. Separately ran `validate_catalog.py`, `generate_catalog_summary.py --check`, `validate_corpus_interfaces.py`, `check_miaybe_interface.py`, `check_terroir_adequacy.py --check` under `scripts/`; all exited 0, as did seven historical adequacy and three analytical-registry-link regressions, Python compilation and `git diff --check`. The historical adequacy and interface validators correctly print their original blocked/pending statuses; they do not supersede the subsequent P0–P4 evidence. Full remote CI is a separate PR gate; no claim of deployment or testing other contexts.

No per-unit answers, crosswalks, payloads or database files belong in git. A failed pin, differing report, inappropriate control outcome, or failed SQL reference comparison blocks acceptance rather than silently falling back to a portable-only or partial result.

## Assessment against approval criteria

| Criterion | Independently reviewed evidence | Disposition |
|---|---|---|
| Independently derived executable, versioned CDM; scientific contract and provenance | P0 11 pinned artifacts, 13 regressions; relational keys, declared grain, quantity/basis and value states, time/availability, design, provenance, qualified route relations | Pass, bounded structural capacity, not proof of adequacy for every role |
| Seven accepted analytical fixtures and representative round trip | 7/7 exact analyst projections, 35/35 source rows, eight withheld cells remain statuses; 33/33 registered controls (13 tested-sufficient and 20 tested-insufficient), not 33 answered SQs | Pass, scientific mechanisms under stipulated fixture conditions |
| Exact #210 replay and scientific answer recovery | Strict 72/72 inventory and supplemental 25/25 portable checks; 72/72 observations, 12 source-declared vessels, 302 distinct supporting source records; 12/12 matched at the registered tolerance | Pass for SQI-0001 / EVAL-0001 / core-peak_observed_vcd / reference-complete only |
| Semantic preservation and query equivalence | 37 local mapped classes, full typed keys/literals and seven traversals × three snapshots (21 row-multiset comparisons); 11 P3 controls; eight explicit unresolved external mappings each snapshot | Pass for bounded traversals and local terms; no OWL/RDF/VKG or external semantic interoperability qualification |
| Negatives, abstention, leakage prevention | P1 reference controls, P2 eight deliberate failures/abstentions, P3 unknown-release and forced mismatch, P0 artifact gate and P4 strict failure gate | Pass for local, trusted-operator contract; not a hostile-client security assessment |
| Feedback and limitations | 66-role reconciliation and #271 occurrences; role-specific acquisition conditions, remaining uncertainties and follow-up below | Pass for scoped reporting feedback; no universal requiredness or reporting-burden claim |

### What the results establish

* Seven analytical fixtures exercise grain-sensitive aggregation, grouped holdout, adjustment versus crude contrast, time-specific feature eligibility, independent measurement/calibration, conditional proxy routes and replicate/complement requirements. Local layouts and assumptions are deliberate. All expected insufficient or abstaining controls count as successful **controls**, not recovered numerical answers. No catalog SQI is newly qualified by P1.
* The biological worked example recovers an observed-grid maximum of viable cells per liquid culture volume, six time points (0, 24, 48, 72, 96, 120 h) for each of 12 vessels. The original worker/reference comparator matched 12/12 in `10^6 cells/mL`, max error `2.220446049250313e-16` versus `1e-9`. Not continuous peak, forecast, causal effect, or real experimental validation. #199 eligibility is advisory (human review pending); estimand identifiability/computational independence are supported for this case, reference mathematical correctness is partially supported and external biological corroboration is absent.
* P2 rejections distinguish wrong source unit, measurement window or vessel grain and wrong canonical unit. Deliberate endpoint removal in one vessel induces one abstention (11 answers) in either the source or the canonical selection, despite 72 underlying observations for the latter; all final endpoints missing produces zero compared. Wrong analysis scale gives an explicit failed evaluation (11/12 match), not success or source missingness. These mutations are controls, not observed defects of the exact accepted corpus.
* The semantic interface preserves typed joins and source lineage; e.g., 92 fixture observation-provenance rows, four timely prospective candidates (zero after unknown-release perturbation), 10 group rows, seven qualified-route rows, 16 design rows and 28 replicate rows; 72 biological provenance and retrospective rows, zero prospective candidates. Empty paired outputs show query equivalence only, not evidence for a positive unexercised route or route sufficiency. 37 classes are not 37 ontology mappings verified externally.

### Isolation review

The operator verifies the entire private freeze (including controlled files) **before** constructing the exact source allowlist. P2 receives analyst projection records rather than a corpus path, controlled task, identity map or oracle; the relational CDM and mapped snapshots do not contain reference/target values as inputs. P1 removes deliberately withheld answer-bearing cells before loading; P0 refuses non-analyst artifacts; the P3 guarded read checks and P4 tests exercise boundary failures. The existing evaluation comparator opens the controlled oracle and identity map only after canonical retrieval and database closure, and passes analytical inputs (not the reference) to the worker. The separate SQL audit uses the same boundary and compares after DB closure; emits aggregates only. The trusted operator itself can read both sides. This is interface/process discipline in a local checkout, **not** authorization, filesystem isolation, adversarial query containment or proof of zero side channels. Do not combine analyst and reference storage or expose the operator runner as a server endpoint.

## Scientific utility and the gaps that matter

| Gap class | Evidence / current limitation | Appropriate next remedy |
|---|---|---|
| Missing source / measurement | Eight withheld or nonprovided values; 76 unresolved releases, 56 unqualified numerics, 44 unresolved physical-grain occurrences in P1 (overlapping, not unique records); P2 separate actual acquisition unreported | Reuse known source keys and actual clocks; capture a missing log or known fact if available; if the requisite measurement was never made, measure it, not annotate/infer it |
| Ambiguous semantics | Unspecified basis/unit is not dimensionless; a local method label or binding revision is not actual SOP/calibration/independence; group splits not treatment assignments; nominal/culture phase not actual delivered exposure | Qualify definitions, compatible basis, source/version, method and clock; exact qualified external links where available; otherwise mark unresolved and abstain as necessary |
| Representation | Aliquot traceable through original IDs/path and provenance, no first-class aliquot entity; local terms/provisional mapping, eight unresolved external terms; core/partial/deferred roles not proof of conformance at additional grains | Retain traceable paths; extend only with evidence of a scientifically necessary unsupported grain/relationship, not invent equivalences |
| Transformation/access | Missing selected version control fails target completeness despite intact source; corresponding typed multiset comparisons guard exact admitted queries | Enforce versioned selection and provenance invariants; fail closed on incomplete grids, mismatched keys, units or source pin |
| Analytical | Wrong scale, unadjusted contrast and imperfect proxy can give numbers despite insufficient evidence; no positive prospective biological, causal intervention, multimodal, lineage or transfer demonstrations | Validate estimand/method and route assumptions independently; additional qualified measurements/design or scoped evaluation, not merely more reporting fields |

The core is scientifically useful for the evidenced retrospective endpoint with identity, observation grain, basis, separate actual/sample and result-availability clocks and provenance. It can preserve nonprovided states and design/route evidence without erasing valid retrospective measurements when release is unknown. It is not yet an experimentally qualified universal bioprocess warehouse.

## Definitive feedback to #37 (MIAYBE)

Denominator: 66 independently derived roles; 23 core, 27 partial, 16 deferred structural dispositions. 35 scoped #271 occurrences, 24 roles with at least one scoped preservation pass, 42 with none. Neither 23 nor 24 is a validated count of mandatory fields. These denominators are not the 11 proposed MIAYBE obligations. Coverage by sufficient set is limited to the tested #35/#36 mechanism routes and the named biological route; [#36](information-ablation.md) retains named sufficient/insufficient sets and untested alternatives. The seven fixture archetypes anchor 11 instances; no catalog-level answerability is verified by these anchors. Of the frozen 221 SQs and 286 SQI/EVAL pairs, only the one selected SQI/view is demonstrated through this CDM; no coverage extrapolation to full SQ, SQI, role or alternative-set denominators. The historical unavailable external CDM/ARBOR remains unassessed; local pilot validation is the accepted substitute, not a claim about a live implementation.

Use the existing [occurrence-level ledger](../review/terroir/integrated-feedback.json) rather than replacing #34 requirements or #37 coverage/burden outputs.

| #271 obligation | Evidence-based decision for provisional specification |
|---|---|
| P001 identity/grain | Retain actual study/unit and exact observation/sample/assay keys; already supplied and automatically captured in this source. Require qualification of physical grain, not free-text names or row-derived units. Preserve aliquot linkage when applicable. |
| P002 quantity/unit/basis | Preserve all three, source lexeme and qualified conversion. Exact native `cell/L` and explicit scale are demonstrated. Never default missing unit to dimensionless. |
| P003 collection/actual time | Separate actual sample/measurement/acquisition time from planned schedule and result availability. Capture existing actual collection; unreported acquisition remains unresolved rather than copied. |
| P004 origin/alignment | Keep explicit inoculation-relative unit scope and origin; exact elapsed conversion is qualified here. Do not align different clocks without evidence. |
| P005 design/exposure | Retain conditional assignment/comparator, block/covariate, actual intervention/exposure and unit roles. A3 demonstrates local comparative-design distinctions, not actual delivered per-unit exposure; A2 split is not treatment. Capture/link known design and execution records before manual entry. |
| P006 method | Retain local method label and declaration revision; actual procedure, qualification/calibration/independence conditions must be linked or known explicitly where required. No assumption of certification. |
| P007 availability | Adopt #269 correction as validated for the fixed prospective fixture: unknown release excludes prospective use for the exact version and cutoff, not otherwise valid retrospective use. Capture actual release/availability and acquisition/alignment evidence when necessary; no imputed release. |
| P008 clone, P009 recipe, P010 lot, P011 culture mode | Entirely untested here, not established unsupported. Maintain conditional obligations and precise link/known-fact alternatives; no mandatory-field elimination or universal addition based on this replay. |

**Acquisition decisions:** Reuse existing qualified fields; automatic capture extracts actual declared identifiers, state, values, clocks and provenance from the tested versioned sources. Reliable derivation is demonstrated for exact elapsed normalization and scale; A6 calibration and A7 complement are conditional analytical mechanisms only (zero qualified biological substitutions). External linkage remains a conditional candidate, no live resolver exercised. Manual reporting is a fallback for *known, traceable facts* after qualified existing/capture/derivation/linkage options fail, not a remedy for absent experimental measurements. No measured reduction in manual burden, measured field cost or validated universal substitution is established.

For prioritized remediation, reuse the #98 uniform canonical-SQ candidate-role incidence (not observed availability): unit identity 204/221; observation link 197/221; endpoint 190/221; quantity/basis 174/221; sample time 122/221 and origin 121/221. Prioritize capture/linkage and exact query contracts for these high-incidence roles; comparison group (58/221) can be high-consequence despite lower incidence. See the [original adequacy crosswalk](terroir-adequacy.md#coverage-and-interpretation) for inherited ranking/sensitivity. Then independently scope measurement method, design, calibration/independent alternatives and actual process provenance where required, rather than imposing universal manual fields. No new rankings or estimates of empirical availability.

Retain the current independent registry, alternative pathways, projected SQ/SQI coverage, #98 portfolio, scoring/missingness and PI-requested elbow evidence; no recalculation from these scoped passes. Refine P001–P007 semantic/eligibility rules and evidence language; preserve P008–P011 unresolved conditional requirements. Human review of the candidate minimum remains necessary; do not equate proposed coverage or the elbow with demonstrated answerability.

## Definitive feedback to #99 (manuscript)

The defensible conclusion is a demonstrated SQ-driven derivation/co-design **methodology** and a bounded executable worked example, not a certified universal minimum or CDM. Keep four separate evidence categories:

| Evidence level | Permissible claim |
|---|---|
| Demonstrated answerability | One of 12 advisory-eligible biological SQI/context/view pairs; 12/12 per-vessel observed-grid answers at stated tolerance. Seven mechanisms with 33 expected-control dispositions provide corroborating synthetic analytical evidence, not 33 SQs. |
| Representational capacity and semantic preservation | Executable core, scoped round-trip fidelity, local query multiset equivalence, explicit unknowns and conditional pathways; structural dispositions of 66 requirements. |
| Projected coverage and burden | Existing independent SQ derivations, #37 conditional obligations, simulated/projected coverage and burden/elbow analysis; preserve score compression/missingness limitations; no causal or measured collection-burden conclusion. |
| Untested and unresolved | 42 roles with no passing scoped occurrence; eleven other eligible pairs, actual procedure/aliquot-grain and external ontology/links, real-world outcome/clinical/biological generalization, server deployment; not negative results simply because untested. |

Use the actual simulator as the substantive example: source→qualified versioned projection→canonical observations→query→registered independent comparator, and deliberate source/representation/selection/analytic negatives. Highlight that the independent SQL computation confirms the same synthetic estimand, not independent biological truth. Report that no additional measurements/data were generated by this assessment (exact regeneration of accepted freeze only). Final qualification and real-data validation remain distinct from computational evidence.

## 4–6 SP extension: value and recommendation

The pinned #211 execution summary has **four** advisory-eligible characterization SQIs × three applicable views, not twelve distinct questions. The existing deterministic source/evaluators and selected route yield a scientifically useful bounded demonstration. The other eleven pairs comprise three additional reference-complete endpoints and eight other views. Earlier #211 results are baseline evidence on the source, not TERROIR round trips.

| Priority and estimate (total 4–6 SP) | Proposed acceptance if separately authorized | Scientific value |
|---|---|---|
| 1: 1–2 SP — SQI-0002 harvest titer and SQI-0003 harvest viability | Versioned harvest/quantity/basis/unit and identity binding; verify actual endpoint selection, percent denominator/conversion, missing/ambiguous endpoint rejection; match existing comparator and pins | Tests different measurement basis and endpoint selection, not just VCD |
| 2: 1 SP — SQI-0017 integrated observed VCD | Exact reported time grid and interval units; verify trapezoidal observed integral and scale using the existing reference, missing/duplicate/out-of-window grid negatives | Tests longitudinal integration rather than an observed maximum |
| 3: 1–2 SP — delayed-core-metabolites and stressed-core-measurements for four SQIs (eight pairs) | Allowlisted version/view/grain and actual availability checks; exact projection and existing reference disposition in each pair; deliberate route-withholding/abstention | Tests view-specific robustness/eligibility; correlated views of the same synthetic corpus, not independent experiments |
| 4: 1 SP — integrated report | Pin freeze/projections/evaluators, reproduce all 12, independent negatives, isolation and no raw export; update scoped #271 evidence only if supported | Makes support declarations auditable |

Estimate assumes exact freeze and existing qualified evaluators/source formats, no new model, new biological generation, external systems, expanded grain or requalification. If an endpoint's quantity, identity, harvest semantics or view cannot be qualified, document blocked binding and return for revised effort; never manufacture a mapping. Reduced-omics is inapplicable here; SQI-0243, SQI-0270 and SQI-0285 are advisory-limited diagnostics, excluded. Even full extension would not settle P008–P011, prospective biological use, causal inference, multimodal/transfer adequacy, real-world validation or the universal minimum.

**Recommendation:** do not gate this assessment, #37's *provisional* MIAYBE refinement or #99's scoped synthesis on the extension. Its incremental endpoints and view checks are scientifically warranted before claiming support for **all four** characterization SQIs or robust availability/view handling in a reference-server application, not before the existing method/one-case claim. If a broader validated minimum or these additional routes are required for finalization, obtain explicit 4–6 SP approval and implement/review the separate package first. No extension work or schedule commitment is authorized by this assessment.

## Reference-server handoff

Recommend proceeding to interface design and an isolated reference-server prototype on the **one** qualified pilot route and the named fixture controls; not production operation. The executable core and local mapping are stable evidence for a contract design, not an assertion of interoperability with any existing external server.

Before a server is qualified, separately require:

1. Pin CDM/mapping/adapter/source and allowable SQI/context/view/estimand contracts; exact versioned identifiers, typed quantities, null/withheld/unknown states, clocks and evidence-qualified alternatives. Return explicit unsupported/insufficient status for other routes. No arbitrary query promise.
2. Validate request → allowlisted analyst projection → canonical query → result at the same grain and basis with provenance. Require row-multiset and result equivalence for each supported path plus missing, changed pin, bad unit, unavailable and identifier-drift controls.
3. Keep analyst access and reference scorer physically/process-separated, with access control, storage/query allowlists, operator-only oracle/identity map, restricted logging and regression tests for leakage/unauthorized access. Local trusted-operator tests are necessary, not sufficient.
4. Resolve and review actual external ontology mappings, only if a supported server interface needs them; preserve unresolved local terms. Independently qualify deployment security, service reliability, performance and real-data use before external access. No such work is part of #38.

No external services or production changes. Human scientific review and rights/release gates remain in force. Keep #38 open while the assessment PR and maintainer decision are pending; close on merge only if this bounded scope is accepted. Any wider validation, implementation, or live-server work is separate and requires explicit approval.
