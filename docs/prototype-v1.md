# Integrated multimodal design prototype (prototype-v1)

Delivered for #204 to support the #203 manual checkpoint. A **small
integration prototype**, not a miniature production corpus: it exists to show that the
pieces designed separately in #200–#203 and #49 fit together, and to let a reviewer
walk an intervention and an RCA case end to end. Full generation is #30 and the
tranches #205–#210, and a test caps the prototype at 64 runs so it cannot quietly grow
into one.

**Nothing here has been scientifically accepted.** V1 governance is AI-assisted
scientific critique plus maintainer design acceptance; the acceptance is outstanding,
and formal human SME adjudication is deferred to V2. See
[the acceptance matrix](acceptance-matrix-203-204.md).

## What it contains

| | |
| --- | --- |
| Runs | 32 — 16 FEED (randomized), 8 FEED_OBS (observational), 8 MEDIA |
| Measurements | 476 across 7 methods and 5 modalities |
| Entity tables | 9 compact tables. The [two-run FEED adapter](prototype-contract.md) validates all 18 #201 tables |
| Pathways | 4 declared, 2 resolved on the typed slice |
| Evaluation contexts | See the current [bindings](../benchmarks/evaluation/templates.yaml) for the datasets used by SQI-0099 and SQI-0152 |
| Plots | 4 reproducible SVGs, 84 KB total |
| Size | under 350 KB |

Dynamics come from #202: `scripts/check_corpus_mechanisms.py` supplies the balance
equations and `benchmarks/synthetic/mechanism-design-v1/parameters.yaml` the
parameters. The generator imports them rather than restating them, so a change there is
visible here. The #202 volume, carbon and product residuals are **exactly zero** for
every run, which is the evidence that the balance the references rest on closes.

The FEED and MEDIA protocol is reused from the preserved pilot on
`codex/55-shared-corpus-pilot` at `3b0ae2d`, and the `PW-*` pathway identifiers from
#201, rather than reinvented.

## The three views

Methods receive allowlisted columns only. Full analyst files and review plots may
reveal assignment or candidate labels. Use the [bounded Explorer projection](explorer-prototype.md)
for public display. FEED separates campaigns FC1 and FC2 by whole runs. CL-A and
CL-B occur in both. The h24 schedule reveals the arm. See the
[clock, split and route checks](prototype-contract.md) before reusing any read.

- `analyst/measurements.csv` — the long multimodal view, one row per assay read, with
  `sampled_at` and `available_at` on every row. This is the view that demonstrates the
  joins the full corpus will need.
- `analyst/{feed,feed-obs,media}-runs.csv` — the per-run projection of that view, which
  is what the evaluation contract's bundles consume. The join is written once in the
  generator rather than repeated per evaluation.
- `analyst/entities.yaml`, `analyst/derivation-register.yaml` — structure and pathways.
- `oracle/planted-truth.yaml` — carries a `warning` field and is never referenced by
  any analyst file.

## The lineage and molecular links

**Lineage.** Clones descend from two banks at different passage, and the later-passage
lineage carries a reduced specific-productivity ceiling, so lineage enters the process
rather than being bolted on. It is **crossed** with the feed arm rather than nested: a
lineage confounded with the arm would make the contrast unidentifiable, which is a
different case from the one the randomized cohort tests. A test asserts the crossing.

**Molecular.** A transgene transcript read on the day-2 sample, carrying a 48-hour
availability lag. It is the imperfect-proxy pathway: informative about specific
productivity, lagged by the translation time constant, and not a substitute for the
product measurement. Its sufficiency is recorded as `assumed_untested`, because nothing
in this prototype scores the proxy against productivity.

## Alternative information pathways

| Pathway | Kind | What it demonstrates |
| --- | --- | --- |
| `PW-vcd-unit-alias` | equivalent_representation | Two unit conventions for the same quantity. The alias claim is checkable and a test checks it numerically |
| `PW-titer-assay-pair` | independent_measurement | Two titer routes with different precision and lag, and `errors_independent: not_supported` because both calibrate against the same standard RS1 |
| `PW-harvest-titer` | derived_reconstruction | Unavailable. The analyst rows lack measured recovered volume and mass |
| `PW-rna-as-secretion-proxy` | imperfect_proxy | RNA is observed. Specific productivity is unavailable and sufficiency untested |

Only the alias and assay pair have resolved #201 selectors. For these pairs, `semantic_closure` is what must be
removed together to remove the underlying information; `reporting_field_closure` is
what may be withheld individually while an alternative representation survives.

## The intervention walkthrough — SQI-0099

Randomized early-versus-late feed timing on harvest titer, eight runs per arm, which is
the design SQI-0099 actually specifies. EVAL-0099 asks for uncertainty, so the template
returns an interval.

`BIND-0099-randomized` → `matches_reference`. The Welch interval
(0.00238, 0.00686) g/L covers the reference 0.003791 g/L, with a half-width of 0.00224
within the 1.5 pooled-SD discipline (0.00311). **Coverage alone is not acceptance**: a
wide interval covers everything, so the template declares a width discipline and a test
confirms a (−1000, 1000) interval fails with "too wide".

`BIND-0099-observational` → `insufficient_evidence`, by method abstention. The
observational cohort's arm is driven by an operator preference that also depresses
productivity and is **absent from the analyst view**, so no adjustment on recorded
covariates can recover the effect. The method reaches this from the recorded
`assignment_mechanism` field, not from planted truth — which is #203's requirement to
"distinguish knowledge of simulator truth from identifiability using observable data".

This is a weaker test than it may look, and is recorded as such: the method passes by
reading a design field that announces the problem, not by detecting confounding from
the data.

## The RCA walkthrough — SQI-0152

A harvest-titer excursion in the MEDIA study with two recorded candidate causes. The
rubric is the one EVAL-0152 names: outcome contrast plus corroboration by an
independent measurement route.

| Candidate | Outcome contrast (g/L) | Route discrepancy (mmol/L) | Verdict |
| --- | --- | --- | --- |
| `preparation_deviation` | −0.0058 | ≈ 0 | Supported: a process cause |
| `sensor_artifact` | −0.0006 | ≈ 1.61 | Rejected: a recording artifact |

`BIND-0152-full-evidence` → identifies `preparation_deviation`, matching the reference.
The artifact is **crossed two and two** with both preparation block and clone, so it
cannot masquerade as the deviation; a test asserts that balance. A rubric that ranked by
association alone would have selected it, which is why the route discrepancy is part of
the rubric.

`BIND-0152-evidence-removed` → `insufficient_evidence`. With the independent lactate
route withheld, a reported-value shift cannot be separated from a process change. This
is EVAL-0152's own stated acceptance criterion: *return inconclusive if evidence
removed*. Its limitation is recorded too — the non-identifiability is partly a threshold
choice rather than a structural impossibility, which makes it a weaker control than the
observational FEED case.

## Independent reference derivations

`scripts/independent_reference.py` reaches the FEED contrast two ways that are not the
generator's titer accumulator:

| Route | Value (g/L) | Difference from generator |
| --- | --- | --- |
| Generator counterfactual (each run under both arms) | +0.00379100 | — |
| Mass-balance reconstruction via `PW-harvest-titer` | +0.00379100 | +2.3e-11 |
| Lineage-stratified within-stratum differences | +0.00366320 | −1.3e-04 |

The mass-balance route integrates a different quantity, shares no code path with the
evaluated method and never reads its output, so **computational independence holds by
construction**. The stratified route is computed from noisy analyst reads, so its
small disagreement is measurement error; it doubles as a lineage-balance check.

**Authorship independence does not hold, and is not claimed.** The generator, the
evaluated method and the independent derivation were written in one session by one
agent. A shared conceptual error about the estimand would not be caught by their
agreement. This is recorded on the reference itself —
`separate_implementation.distinct_author: false`, and reference correctness as
*partially supported* rather than supported — and it is the single strongest reason
#203's manual checkpoint still needs a reviewer who wrote none of it.

## Reproducing it

```sh
python scripts/generate_prototype.py            # regenerate every artifact
python scripts/generate_prototype.py --check    # prove byte-identical regeneration
python scripts/validate_prototype.py            # structure, links, views, conservation
python scripts/validate_prototype.py --public-summary   # the #213 projection
python scripts/validate_evaluation_contract.py  # the joint contract
python scripts/run_template_pilot.py            # execute all 13 evaluation contexts
python scripts/independent_reference.py         # the independent derivations
python -m unittest tests.test_prototype tests.test_evaluation_contract
```

Generation is deterministic: the trajectory is a function of the arm and the recorded
covariates, and every assay read's noise comes from a generator seeded per run id, so
adding a run cannot shift another's values.

`--check` gates **data** artifacts byte for byte, which is the reproducibility claim the
scientific content rests on. It reports re-rendered plots without failing, because SVG
bytes vary with the matplotlib build and the installed fonts even when the figure is
identical. The figures are deterministic given one matplotlib build; the data is
deterministic across builds.

## Assumptions

1. The #202 balance equations are the intended process model, and their parameters are
   literature-anchored for plausibility only — `calibration_status` records **zero**
   fitted parameters.
2. Measurement error is independent Gaussian per read, specified as a coefficient of
   variation so it scales with the signal.
3. A single root cause is the intended answer for the RCA case.
4. Recorded assignment reflects what was executed, and there is no interference between
   runs.
5. The planted effect is the estimand of interest for the intervention case.

## Limitations

1. **Absolute concentrations are not usable.** The #202 diagnostic runs 72 hours and
   yields a harvest titer around 0.03 g/L, one to two orders below a real fed-batch
   harvest. Relative effects and trajectory shapes are the content; this is left
   visible rather than rescaled to look plausible.
2. **Sixteen runs per intervention arm pair.** Enough to estimate the planted contrast
   with an interval, not enough to characterise estimator behaviour, power or tail risk.
   The interval half-width is close to the pooled SD, so this design would not detect
   an effect much smaller than the planted one.
3. **One site, one product, one scale.** Nothing supports a transfer or scale-up claim.
4. **Both non-identifiable controls are announced.** One by a design field, one by a
   configured threshold. Neither requires a method to detect a problem nobody told it
   about.
5. **The RCA hands over its candidates.** It does not test candidate generation,
   unrecorded causes, several simultaneous causes, or temporal ordering.
6. **No drift, batch effects or limits of quantitation**, except the deliberate
   calibration offset that is the RCA rival cause.
7. **Single-feature stand-ins** for what would be multi-feature modalities.
8. **Authorship independence of the reference is absent**, as above.
9. **Plot bytes are not portable.** The figures depend on the matplotlib build and the
   fonts available, so they are regenerated rather than diffed in CI. Only the data is
   byte-reproducible across environments.

## Remaining gaps and phased backlog

Immediate, and owned elsewhere:

- **#213** — render these plots and the public summary inside SQ/SQI and Benchmark
  Explorer, and check Scientific Review for regression. Not done here.
- **#33** — the general runner; process isolation for untrusted methods, which must be
  settled before any externally contributed method executes; and exercising
  `scorer_rejected` on a noisy held-out fixture, which no current fixture supports.
- **#32** — the qualification rubric over the three-property assessments this provides.
- **Maintainer acceptance** of the architecture, coverage map, biological assumptions
  and reference contracts, which is the #204 gate itself.

Phased, after the gate:

1. A confounding case that is *not* announced by a design field, so a method must detect
   it from the data.
2. A forecasting case with real sampling variation, which would also give #33 an
   interval-valued forecast and a scorer-rejection case.
3. Multi-cause and unrecorded-cause RCA, and candidate generation.
4. A second synthetic site with independently parameterised dynamics, which is what
   would make the transfer objective addressable at all.
5. Broad SQI demonstration across the portfolio, which belongs to the #210 coverage
   report and is deliberately off this critical path.
