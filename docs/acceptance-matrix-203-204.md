# Acceptance-criteria matrix: #203 and #204

Branch `codex/204-203-integrated-prototype`. Interface revision 0.3.0 of the joint
evaluation contract, built on the merged #200, #201, #202 and #221 deliverables.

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
| Reference-complete, null/negative and non-identifiable cases | Met | 13 references; 3 deliberately non-identifiable (`BIND-0008-censored-origin`, `BIND-0099-observational`, `BIND-0152-evidence-removed`); negative controls recorded per family | AI-assisted |
| Independent reference validation | Met, with a recorded limitation | `scripts/independent_reference.py`: mass-balance route agrees with the generator counterfactual to 2.3e-11 g/L by integrating a different quantity; lineage-stratified route agrees to 1.3e-4 from noisy reads. Authorship independence **not** claimed | AI-assisted |
| Distinguish knowledge of simulator truth from identifiability on observable data | Met | `BIND-0099-observational`: the method refuses on the recorded assignment mechanism, not on planted truth. `REF-feed-ate-observational` records correctness and computational independence as supported and identifiability as not supported | AI-assisted |
| Independent units, randomized/block designs, seeds, holdouts, time origins, availability cutoffs | Scoped | Whole FEED runs in disjoint campaigns FC1 and FC2, both with CL-A and CL-B. No clone holdout or held-out scoring. Release lags span 0–48 h. The h24 mask reveals assignment. See the [#232 acceptance matrix](prototype-contract.md). | AI-assisted |
| Separate oracle and analyst views; prevent latent-truth, future-measurement, group and proxy leakage | Met | Allowlisted analyst bundles from #221; `validate_prototype.py` checks analyst files against the oracle's own planted values; adversarial tests in `tests/test_evaluation_contract.py` | AI-assisted |
| Versioned reference manifest and split/config contract usable by #49/#33/#32 | Met | Interface revision 0.3.0; `withholding` now distinguishes unit partition from field omission and latent parameter | AI-assisted |
| Known reference examples and negative tests for broken or leaky splits | Met | 68 tests in `tests/test_evaluation_contract.py`, most of them negative; 33 in `tests/test_prototype.py` | AI-assisted |
| Record unsupported reference types rather than promise an oracle for every SQI | Met | 3 unsupported estimand-and-design records, each linked to #200's coverage matrix with a drift check | AI-assisted |
| **Manual checkpoint: walk through characterization, forecast, intervention and RCA; inspect independent reference derivation and test isolation** | **Executable and inspectable; maintainer walkthrough outstanding** | All four objectives execute: characterization (SQI-0001/0002/0003), forecast (SQI-0008/0009/0013), intervention (SQI-0099), RCA (SQI-0152). 13/13 contexts reach their expected outcome | **Outstanding — this row is the gate** |

## #204 — small integrated multimodal design prototype

| Criterion | Status | Evidence | Review |
| --- | --- | --- | --- |
| Small linked example with shared study/run/sample/assay/feature identities | Scoped | 32 runs, 476 reads and 7 methods in the compact pilot. Nine tables pass the envelope only. The separate [two-run FEED adapter](prototype-contract.md) passes all 18 #201 dictionary tables. | AI-assisted |
| Coherent process, lineage/genetic, molecular and product outcomes | Met | Trajectories from #202's balance equations; two lineages at different passage with a productivity scale; a transcript read; titer and aggregate-fraction outcomes | AI-assisted |
| Controlled comparisons, independent reference and analyst views, held-out/negative-control case | Met | Randomized FEED contrast; observational cohort as negative control; `analyst/` and `oracle/` separated and tested | AI-assisted |
| Reuse prior prototype ideas where valid | Met | FEED and MEDIA protocol reused from `codex/55-shared-corpus-pilot` at `3b0ae2d`; `PW-*` pathway identifiers reused from #201 | AI-assisted |
| At least one pathway of each register kind, including an alias and a non-identifiable case | Partial | Four declared. Two observed alternatives resolve on the typed slice. VCD is an alias and the titer methods share a standard. Measured mass and recovery are unavailable. RNA sufficiency remains untested. | AI-assisted |
| One lineage link and one molecular link | Met | Lineage crossed with the feed arm rather than nested, verified by test; transcript read with a 48 h availability lag | AI-assisted |
| Multiple SQIs and multiple eligible contexts where justified | Met, deliberately narrow | 10 instances across 13 contexts; SQI-0008, SQI-0099 and SQI-0152 each carry two contexts. Broad SQI demonstration belongs to #210 | AI-assisted |
| Exercise schema, joins, temporal availability, independent units, units, deterministic generation, oracle isolation | Met | Long measurement view joined to per-run tables; `--check` proves byte-identical regeneration; conservation residuals exactly zero | AI-assisted |
| Document limits of smoke fixtures | Met | 6 limits in `protocol.yaml`, per-reference `limitations`, and the limitations section of `docs/prototype-v1.md` | AI-assisted |
| Render actual plots and data summaries | Met for artifacts; Explorer wiring outstanding | 4 reproducible SVGs (84 KB total) built from the analyst view only, plus a public-safe summary. Rendering inside Benchmark Explorer is #213's deliverable and is **not** done here | Outstanding (#213) |
| Inspectable configurations, reproducible commands, tests, example artifacts, no huge files | Met | Commands in `docs/prototype-v1.md`; prototype totals under 350 KB | AI-assisted |
| **Explicit maintainer review of architecture, coverage map, biological assumptions, reference/qualification contracts and prototype** | **Outstanding** | Nothing here constitutes acceptance | **Outstanding — this row is the gate** |
| Record approved design revision in #55/#30; list remaining gaps and phased backlog | Partially met | Gaps and backlog listed in `docs/prototype-v1.md`; recording an *approved* revision requires the acceptance above | Outstanding |
| Do not start full generator until this gate is merged and accepted | Honoured | No production corpus generation; the prototype is unchanged at 32 runs with a 64-run test ceiling | AI-assisted |

## Coordination status

| Ticket | What this PR provides | What remains theirs |
| --- | --- | --- |
| #33 execution | Interval-valued acceptance with a width discipline, and an independent-reference demonstration, both previously unexercised. `scorer_rejected` is still only unit-tested | General runner; process isolation for untrusted methods; exercising scorer rejection on a noisy held-out fixture |
| #32 qualification | Per-reference three-property assessments with evidence, assumptions and uncertainty, in the shape a rubric can consume; `withholding` distinguishes partition from field omission | The rubric itself and the qualification decision |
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
