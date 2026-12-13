# Acceptance-criteria matrix: #203 and #204

Branch `codex/204-203-integrated-prototype`. Interface revision 0.3.0 of the joint
evaluation contract, built on the merged #200, #201, #202 and #221 deliverables.

> **Revised after scientific review.** Four rows below were overstated in the original
> matrix and are corrected here: independent reference validation, the #203 manual
> checkpoint, the prototype's coherence claim, and reference correctness across the
> board. The review is at
> [#225](https://github.com/lewiscelllabs/bioprocess-sq/pull/225#issuecomment-7647154007).
> V1 governance no longer gates on human SME review; AI-assisted critique plus
> maintainer design acceptance is the standard, and formal SME adjudication remains
> deferred to V2.

## How to read the review column

V1 governance, as the maintainer set it for this cycle:

- **AI-assisted scientific critique** — an AI agent designed the case, wrote the
  checks, and argued against its own work. That is what has happened for every row
  below marked *AI-assisted*.
- **Maintainer design acceptance** — the maintainer inspects and accepts the design.
  **Outstanding for every row.** Nothing in this PR has been accepted.
- **Formal human SME adjudication** — deferred to V2 by decision, not attempted here.

**AI-assisted critique is not human approval and is not recorded as such anywhere in
this PR.** The distinction matters most for the reference derivations: the generator,
the evaluated methods and the independent reference were written in one session by one
agent, so their agreement cannot rule out a shared conceptual error. That is why
`REF-feed-ate-randomized` records reference correctness as *partially supported*
rather than supported, and why the row below for #203's manual checkpoint is marked
executable-and-inspectable rather than complete.

## #203 — independent ground truth, controls and leakage-safe partitions

| Criterion | Status | Evidence | Review |
| --- | --- | --- | --- |
| Per scenario family: estimands, eligible designs, reference oracles, expected output, metrics, acceptance strategy | Met | 7 families in `benchmarks/evaluation/references.yaml`, each with estimand, scale, eligible designs, acceptance strategy and controls | AI-assisted |
| Reference-complete, null/negative and non-identifiable cases | Met | 13 references. **Two cases are not identifiable from the permitted data** (`BIND-0008-censored-origin`, `BIND-0099-observational`), recorded as `insufficiency_kind: non_identifiable` / `insufficiency_scope: permitted_data`. **One is a refusal by the declared rubric** (`BIND-0152-evidence-removed`), recorded as `rubric_insufficient` / `declared_rubric` with identifiability `not_applicable`, because an outcome association over the retained rows still separates the candidates. The public projection exports the kind and scope rather than the legacy boolean, so the weaker case is not reported as the stronger one. Negative controls are recorded per family. The censored-origin control was replaced after #233 showed the previous one recoverable from the permitted observation alone to 2.8e-16; its non-identifiability now rests on a two-world witness, with attack resistance reported separately and the old fixture retained as a regression witness | AI-assisted |
| Independent reference validation | Met for V1 on documented terms | Separated into three layers, because conflating them was the original error. **Mathematical correctness:** supported — the #202 balances close below 1e-12, discretisation uncertainty is recorded at 1.86e-05 g/L, and the estimands are recovered as claimed. **Computational independence:** supported — references are fixed before execution and never reachable from an analyst bundle, enforced by `check_isolation` and by adversarial tests. **Biological validation:** absent, and deferred to V2M3 (#229, #222); nothing here is calibrated against a real process. The mass-balance route re-implements the generator's own recurrence, so it is recorded as a *mathematical consistency check* rather than an independent derivation — the 2.3e-11 figure cited as agreement was rounding plus summation order, 8e5 times smaller than the reference's own discretisation uncertainty. Model-dependent references are accepted on these terms, with `partially_supported` correctness and the limitation stated in `references.yaml` | AI-assisted |
| Distinguish knowledge of simulator truth from identifiability on observable data | Met | `BIND-0099-observational`: the method refuses on the recorded assignment mechanism, not on planted truth. `REF-feed-ate-observational` records correctness and computational independence as supported and identifiability as not supported | AI-assisted |
| Independent units, randomized/block designs, seeds, holdouts, time origins, availability cutoffs | Scoped | Whole FEED runs in disjoint campaigns FC1 and FC2, both with CL-A and CL-B. No clone holdout or held-out scoring. Release lags span 0–48 h. The h24 mask reveals assignment. See the [#232 acceptance matrix](prototype-contract.md). | AI-assisted |
| Separate oracle and analyst views; prevent latent-truth, future-measurement, group and proxy leakage | Met | Allowlisted analyst bundles from #221; `validate_prototype.py` checks analyst files against the oracle's own planted values; adversarial tests in `tests/test_evaluation_contract.py` | AI-assisted |
| Versioned reference manifest and split/config contract usable by #49/#33/#32 | Met | Interface revision 0.3.0; `withholding` distinguishes unit partition from field omission and latent parameter; `corroboration` distinguishes generator-held truth, consistency checks and independent corroboration; `basis` is public-safe and `evidence` restricted, with `references.yaml` authoritative for the three properties and `qualification_ref` linking #32's records | AI-assisted |
| Known reference examples and negative tests for broken or leaky splits | Met | 68 tests in `tests/test_evaluation_contract.py`, most of them negative; 33 in `tests/test_prototype.py` | AI-assisted |
| Record unsupported reference types rather than promise an oracle for every SQI | Met | 3 unsupported estimand-and-design records, each linked to #200's coverage matrix with a drift check | AI-assisted |
| **Manual checkpoint: walk through characterization, forecast, intervention and RCA; inspect independent reference derivation and test isolation** | Met for the walkthroughs; reference derivation remains limited | All four walkthroughs now execute and conform. RCA was the blocker and is resolved: SQI-0152 runs on a purpose-built fixture carrying the designated failure, a preceding feed deviation, a rival artifact, an independent assay and a randomized corrective trial, and each evidence leg is shown to eliminate a different candidate rather than merely being computed. Reference derivation is still not an independent oracle for the two model-only references, which is recorded above and in references.yaml rather than claimed otherwise | AI-assisted; no human SME adjudication |

## #204 — small integrated multimodal design prototype

| Criterion | Status | Evidence | Review |
| --- | --- | --- | --- |
| Small linked example with shared study/run/sample/assay/feature identities | Scoped | 32 runs, 476 reads and 7 methods in the compact pilot. Nine tables pass the envelope only. The separate [two-run FEED adapter](prototype-contract.md) passes all 18 #201 dictionary tables. | AI-assisted |
| Coherent process, lineage/genetic, molecular and product outcomes | **Partially met — corrected** | Linkage and modalities are coherent and the balances close exactly. The *process* is not physiologically coherent as a fed-batch: glucose supply/demand 0.56, terminal viability 61.8%, aggregate fraction 6.0-6.8% against a realistic 0.5-2%. Recorded machine-readably under `regime` in `protocol.yaml` and scoped to interface and scoring mechanics only | AI-assisted |
| Controlled comparisons, independent reference and analyst views, held-out/negative-control case | Met | Randomized FEED contrast; observational cohort as negative control; `analyst/` and `oracle/` separated and tested | AI-assisted |
| Reuse prior prototype ideas where valid | Met | FEED and MEDIA protocol reused from `codex/55-shared-corpus-pilot` at `3b0ae2d`; `PW-*` pathway identifiers reused from #201 | AI-assisted |
| At least one pathway of each register kind, including an alias and a non-identifiable case | Partial | Four declared. Two observed alternatives resolve on the typed slice. VCD is an alias and the titer methods share a standard. Measured mass and recovery are unavailable. RNA sufficiency remains untested. | AI-assisted |
| One lineage link and one molecular link | Met | Lineage crossed with the feed arm rather than nested, verified by test; transcript read with a 48 h availability lag | AI-assisted |
| Multiple SQIs and multiple eligible contexts where justified | Met, deliberately narrow | 10 instances across 13 contexts; SQI-0008, SQI-0099 and SQI-0152 each carry two contexts. Broad SQI demonstration belongs to #210 | AI-assisted |
| Exercise schema, joins, temporal availability, independent units, units, deterministic generation, oracle isolation | Met | Long measurement view joined to per-run tables; `--check` proves byte-identical regeneration; conservation residuals exactly zero | AI-assisted |
| Document limits of smoke fixtures | Met | A machine-readable `regime` block naming the glucose-limited classification with evidence and consequences, 7 limits in `protocol.yaml`, per-reference `limitations`, and 11 limitations in `docs/prototype-v1.md` | AI-assisted |
| Render actual plots and data summaries | Met for artifacts; Explorer wiring outstanding | 4 reproducible SVGs (84 KB total) built from the analyst view only, plus a public-safe summary. Rendering inside Benchmark Explorer is #213's deliverable and is **not** done here | Outstanding (#213) |
| Inspectable configurations, reproducible commands, tests, example artifacts, no huge files | Met | Commands in `docs/prototype-v1.md`; prototype totals under 350 KB | AI-assisted |
| **Explicit maintainer review of architecture, coverage map, biological assumptions, reference/qualification contracts and prototype** | **Outstanding** | Nothing here constitutes acceptance | **Outstanding — this row is the gate** |
| Record approved design revision in #55/#30; list remaining gaps and phased backlog | Partially met | Gaps and backlog listed in `docs/prototype-v1.md`; recording an *approved* revision requires the acceptance above | Outstanding |
| Do not start full generator until this gate is merged and accepted | Honoured | No production corpus generation; the prototype is unchanged at 32 runs with a 64-run test ceiling | AI-assisted |

## Corrections applied in this revision

| # | What was wrong | Correction |
| --- | --- | --- |
| 1 | The mass-balance route was recorded as a separate implementation and its 2.3e-11 agreement cited as evidence of independence | Recorded as a mathematical consistency check sharing the generating equations; `kind` changed to `held_back_truth`; the schema now requires `corroboration` to distinguish the three kinds, and forbids an independent corroboration that shares the equations |
| 2 | The reference carried no numerical uncertainty and was quoted to seven digits | `numerical_uncertainty` of 1.86e-05 g/L by step halving, with the value requoted as `0.00379` |
| 3 | Four references claimed fully supported correctness on model-only truth | Downgraded to `partially_supported`; the validator rejects supported correctness without an independent corroboration |
| 4 | The three properties were duplicated between this manifest and #32's records with no linkage | `references.yaml` is authoritative; `basis` public and `evidence` restricted; `qualification_ref` declares the pairing; a drift check reports any qualification recorded *more permissively* than its reference |
| 5 | `REF-zinc-method-bias` specified mg/L while frozen SQI-0005 specifies uM (raised by #33) | Both entries corrected to uM, and a unit-consistency check against the frozen SQI binding added |
| 6 | The fixture was described as having qualitatively reasonable trajectories | Withdrawn; the glucose-limited regime is now machine-readable with evidence |
| 7 | SQI-0099 was described as a 10-14 day fed-batch question | Withdrawn. The frozen instance sets no duration, so the binding is legitimate; only the mechanism's narrowness is noted |
| 8 | #203's manual checkpoint was reported as executable and inspectable | Corrected to not met, with the RCA conformance gap named |

## Coordination status

| Ticket | What this PR provides | What remains theirs |
| --- | --- | --- |
| #33 execution | Interval-valued acceptance with a width discipline, and an independent-reference demonstration, both previously unexercised. `scorer_rejected` is still only unit-tested | General runner; process isolation for untrusted methods; exercising scorer rejection on a noisy held-out fixture |
| #32 qualification | `references.yaml` is authoritative for the three properties; `basis` is the public-safe line a record may show, `evidence` stays restricted; `qualification_ref` declares the pairing and a drift check runs read-only over their file | The rubric and the qualification decision. **Two items for them:** QUAL-0099-CONFOUNDED records `reference_correctness: supported` where the authoritative reference is now `partially_supported` (warning, not a build failure, and its `human_review` is pending); and QUAL-0008-FIXTURE names no context, so its check is bounded by the most permissive candidate — a binding or reference identifier would make it exact |
| #213 visualization | Reproducible SVGs and a public-safe projection carrying reference kind, estimand, split policy, three-property assessments and limitations; no oracle material | Rendering inside SQ/SQI and Benchmark Explorer; Scientific Review regression check |
| #200 coverage | Unsupported records linked to the coverage matrix with a validated drift check | Whether the matrix should derive from the manifest |
| #30 / #205–#210 | A design to build against | Production generation, after this gate is accepted |

## Scope boundaries observed

V1 remains synthetic-only. No real experimental dataset curation (#31, V2M3). No MIAYBE
requirement derivation, field mapping or semantic ablation. Literature anchors from
#202 are cited by DOI and used for plausibility and context only; `calibration_status`
records zero fitted parameters, so no number here is a process recommendation.
Computational validation remains distinct from human scientific approval, and this
matrix records the latter as outstanding throughout.

## Changes in this revision

Prompted by the independent findings in #233 and #234.

| Finding | Resolution |
| --- | --- |
| Censored SQI-0008 was recoverable from day 0 alone (RMSE 2.8e-16), because the day-0 level was injective in the run index and the rate periodic in it | `BIND-0008-censored-origin` rebound to a purpose-built fixture whose accumulation rate is drawn independently of the origin level. Non-identifiability is certified by attack — training mean, OLS, polynomials to degree 5, nearest neighbour, periodic lookups on the quantised column, identifier-suffix lookups — against a floor declared in the fixture manifest. Best attack 4.06e-01 against a 0.421 conditional floor. The old fixture is kept as a regression witness, so the attack suite cannot become vacuous |
| SQI-0152 had neither temporal evidence nor a randomized corrective trial | Rebuilt on a purpose-built fixture with all four required elements and a new `rca-evidence-rubric` template. Each leg is shown to eliminate a different candidate; withholding a leg forces abstention. See `docs/prototype-v1.md` |
| The public projection passed through answer-bearing prose (planted FEED magnitude, RCA rationale, corroboration statements, family controls) | Six leaks corrected, and a `check_projection_prose` validator check added that scans every projected string for reference values, categorical answers outside the admitted candidate set, and phrases stating an expected outcome. A negative test asserts the check still fires |
| Both QUAL-0099 records target stub-FEED, not the prototype rows | Those two `qualification_ref` pairings removed; a test asserts every remaining pairing names the reference's own data |
| Candidate sets listed the answer first | Candidate sets are now canonically ordered, asserted by test, so position carries no information |

## Changes in the #228/#226 follow-up

| Finding | Resolution |
| --- | --- |
| The reduced SQI-0152 bundle still held 12 rows including T01–T08 with their outcomes; dropping the cohort selector counted them as investigation evidence, giving 10 comparable feed timings instead of 2 (#228) | A binding may now declare `withheld_rows`, and the runner removes that population **before** `build_analyst_bundle`. The reduced bundle holds the four investigation rows and no trial column. `build_analyst_bundle` additionally refuses rows a declared withholding should already have removed, so a caller that skips the step fails loudly. Five tests kill a mutant that defeats the withholding, including one pinning the exact counts #228 named |
| The pair shipped two independently drawn files, so 12/12 titers and 4/8 trial assignments differed and the reduced context was not the same investigation (#226, #228) | One source case, `investigation.csv`, bound twice. A test asserts every retained cell is identical across the pair, not merely the row set |
| Trial omission alone still yields an answer with the assays present, contrary to the strong necessity wording (#226) | Claim narrowed and pinned by test: the temporal and independent-measurement legs are each necessary; the intervention leg is confirmatory in this scenario and can veto a confirmation, which a separate test exercises by equalising the trial outcomes |
| The censored control's conclusion read as general non-identifiability (#228) | Limited to insufficient evidence **under the declared rubric**, with `insufficiency_kind: rubric_insufficient` in the schema and the identifiability status `not_applicable`. #228's observation that an outcome association over the retained rows still separates the candidates is recorded in the reference itself |
| Adversarial resistance was reported as though it proved non-identifiability | Separated. The attack suite reports `resisted_all_attacks` with `evidence_class: adversarial_resistance`, and the non-identifiability claim rests on `ambiguity_witness()`: two worlds with byte-identical analyst input whose targets differ in 40/40 test units, bounding the worst-case RMSE of **any** predictor of the permitted input at 0.41947 mM. #226 independently reported at least 0.41947 |
| The witness equality was circular: the helper used only `permitted[0]` and copied the first projection into the second, so passing day 0 and day 3 still returned identical inputs (#226) | Both worlds are now constructed and projected independently through the production `build_analyst_bundle`, and the original is first checked against its own stored targets. A negative control restores day 3 and the equality fails, as it must; a cyclic permutation is exercised as a second witness. Tests cover all four |
| Public prose paired a magnitude with its share of the effect, recovering the hidden value to within 1.85 percent even after the structured `share_of_estimand` key was removed (#226) | The ratio moved to restricted evidence. `check_recoverable_ratios` divides every percentage in a public string into every published magnitude and compares the quotient against the reference values, over both the complete serialized projection and the prototype's public summary, with a negative test |
| `share_of_estimand` combined with `magnitude` recovers the withheld FEED effect to within 2 percent (#233, #227) | Removed from the public uncertainty projection; a test asserts it is absent from the projection while still recorded in the restricted manifest |
| The MEDIA study summary disclosed the cause, and a dangling `The` sat in the randomized FEED assumptions (#228) | Both corrected. The MEDIA summary now states that no scored evaluation binds those runs and why |

### Disclosed gaps

- The replacement censored control is **provisionally unqualified** while #226 reviews it, per that reviewer's request.
- `fixture-censored-forecast` has no #32 qualification record. Qualification records live in `benchmarks/qualifications.yaml` under #32/#227, so this revision registers the dataset and reports the gap rather than writing someone else's record. A test pins the gap to exactly this dataset, so it cannot widen silently.
- `QUAL-0099-CONFOUNDED` still records `supported` where references.yaml records `partially_supported`. Reported as an advisory warning for #227.
- The intervention leg of the RCA rubric is confirmatory rather than decisive once the assay routes are present. Making it decisive needs a fourth candidate surviving the first two legs. Asserted by test rather than described, so the wording cannot drift back to claiming all three legs are necessary.
- The non-identifiability witness is conditional on the stated observation model with side channels closed. It is not a claim that the quantity is unknowable in general, and the same fixture is exactly recoverable when day 3 is also permitted.
- Explorer-side disclosure — held-out target previews, recoverable uncertainty metadata and obsolete revision warnings — is #227's, not addressed here beyond the upstream `share_of_estimand` removal and registering the new prototype digest.
