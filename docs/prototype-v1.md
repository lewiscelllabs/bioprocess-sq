# Integrated multimodal design prototype (prototype-v1)

Delivered for #204 to support the #203 manual checkpoint. A **small
integration prototype**, not a miniature production corpus: it exists to show that the
pieces designed separately in #200–#203 and #49 fit together, and to let a reviewer
walk an intervention and an RCA case end to end. Full generation is #30 and the
tranches #205–#210, and a test caps the prototype at 64 runs so it cannot quietly grow
into one.

> **Regime: glucose-limited batch culture, not a sustained fed-batch.** Glucose supply
> over the run is 56% of demand, viability falls to 61.8% by 72 h and viable-cell
> density barely doubles before declining. Only the interface, isolation,
> reproducibility and scoring mechanics are usable; no quantitative result transfers to
> a real process. This is recorded machine-readably under `regime` in `protocol.yaml`.
> See [the scientific review](https://github.com/lewiscelllabs/bioprocess-sq/pull/225#issuecomment-7647154007).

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
every run, which is the evidence that the balance the references rest on closes — it
constrains bookkeeping, not the choice of mechanism or parameters.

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

SQI-0152's frozen text reads: *"F01 failure preceded by feed deviation; rival sensor
artifact; independent assay and randomized corrective trial fixture"*, and SQ-0151 asks
which cause is best supported by **temporally ordered observations and independent
evidence**. EVAL-0152 names three rubric legs: timing, independent measurement, and
intervention contrast.

An earlier version of this walkthrough ran on the prototype's MEDIA rows and had neither
a timing leg nor a corrective trial, which was recorded as #203's remaining blocker. It
is now built on a purpose-built fixture that carries all four required elements, at
`benchmarks/evaluation/fixtures/rca-investigation/`.

### Why it moved off the prototype rows

The prototype's MEDIA mechanism plants a persistent stress floor, and once glucose
collapses around 40 h the availability-driven stress term (0.86) swamps it: clean and
deviated runs differ in viability by 61.8% against 61.7%. The cause is effectively inert
for the last third of the run, so there is no temporal signature to key on, and a timing
leg bolted onto those rows would have manufactured conformance rather than demonstrated
it. The prototype rows also carry no onset times and no corrective cohort.

Giving that mechanism a metabolic fingerprint and a corrective arm is a generator change,
which is V2 work under #229 and #222 — not what V1 needs. V1's objective is the
companion paper and the MIAYBE/TERROIR specifications, and what the methodology requires
here is a walkthrough whose evidence legs demonstrably do work. So the scored context now
uses a small transparent fixture, and the prototype's MEDIA rows keep the role they can
actually support: the dual measurement route, asserted directly in
`tests/test_prototype.py`.

### One source case, bound twice

12 runs. Titer is `3.0 − 0.60·(deviation and not corrected) + N(0, 0.02)`; the artifact
adds a constant 1.5 to the probe route only. No physiological claim is made or implied —
it is simple arithmetic, chosen so every number below can be checked by hand.

| Element SQI-0152 requires | How the fixture carries it |
| --- | --- |
| F01 failure | Run F01, flagged `designated_failure` |
| Preceded by a feed deviation | `feed_deviation_hour` 24 h, before the 30 h excursion |
| Rival sensor artifact | `sensor_artifact_hour` 20 h, also before the excursion |
| Independent assay | `lactate_probe` against `lactate_ref` |
| Randomized corrective trial | Cohort T01–T08, `corrective_action` balanced four and four |

An earlier version shipped two independently drawn files, one per context. #226 and #228
both caught that this made 12 of 12 titers and 4 of 8 trial assignments differ, so the
reduced context was not the same investigation. Both contexts now bind this one file, and
the reduced one declares a withheld population:

```yaml
withheld_rows:
  column: cohort
  values: [corrective]
```

The runner removes those eight rows **before** the analyst bundle is built, so the trial
outcomes and assignments are absent from the method's inputs rather than present and
unused. #228 had found the reduced bundle still holding all 12 rows, which made the
temporal leg count ten comparable feed timings where the investigation has two. Tests
assert the four investigation rows are identical cell-for-cell across the pair, that no
withheld run identifier or value appears anywhere in the reduced bundle, and that
mutating any withheld trial value leaves the reduced inputs, evidence and result
unchanged.

### What each leg does, stated precisely

| Candidate | Timing | Independent route | Corrective trial | Verdict |
| --- | --- | --- | --- | --- |
| `feed_deviation` | 2/2 precede | gap ≈ 0.0 | +0.579 g/L recovery | Survives all three |
| `sensor_artifact` | 1/1 precedes | gap ≈ 1.5 | — | Rejected: a recording artifact |
| `late_handling` | 0/1 precede | — | — | Rejected: recorded after the excursion |

`BIND-0152-full-evidence` → identifies `feed_deviation`, matching the reference.

The temporal and independent-measurement legs are each **necessary**: withholding the
independent route makes the method abstain, and timing alone leaves two of the three
candidates standing. The intervention leg is **confirmatory** once the assay routes are present —
#226 pointed out that omitting the trial alone still yields an answer, so the earlier
"all three legs are load-bearing" wording was wrong. It is not decorative either: a test
equalises the trial outcomes and the leg vetoes the confirmation. All three statements are
pinned by tests so the documentation cannot drift back.

`BIND-0152-evidence-removed` → `insufficient_evidence`, with the corrective cohort
removed and the assay columns withheld. Three candidates enter; the timing leg rejects
one and two survive it, and the
method reports which legs it did not have. This is EVAL-0152's own criterion: *return
inconclusive if evidence removed*. A further test restores the withheld legs and recovers
a determinate answer, which shows the abstention is caused by the missing evidence rather
than by the data.

The witness for the forecast control is checked the same way: both worlds are built and
projected independently, and a negative control that restores day 3 must break the
equality. See `docs/evaluation-contract.md`.

**The conclusion is limited to insufficient evidence under the declared rubric.** #228
observed that an outcome association over the four retained rows still separates the
candidates, so this is not a non-identifiability claim, and the reference records it as
`insufficiency_kind: rubric_insufficient` with identifiability `not_applicable`.

## Corroboration of the FEED reference, and what it is worth

`scripts/reference_corroboration.py` — renamed from `independent_reference.py`, because
the old name was the overclaim:

| Route | Value (g/L) | What it is |
| --- | --- | --- |
| Generator counterfactual (each run under both arms) | +0.0037910 | Generator-held truth |
| Mass-balance via `PW-harvest-titer` | +0.0037910 | **Mathematical consistency check** |
| Lineage-stratified within-stratum differences | +0.0036632 | **Statistical cross-check** |

An earlier revision recorded the mass-balance route as a *separate implementation* and
cited an agreement of 2.3e-11 g/L as evidence of independence. Both halves were wrong.
The route re-implements the **same recurrence** — same Monod availability, stress, birth,
death and productivity expressions, same parameters — differing only in accumulating
product mass rather than reading the generator's titer accumulator. At matched
integration step the two agree **bit-identically**; the 2.3e-11 was rounding in the
recorded value plus summation order.

The figure was also meaningless in scale. Under step halving the same reference moves:

| Step (h) | Reference contrast (g/L) |
| --- | --- |
| 0.25 | +0.0037910 |
| 0.125 | +0.0037804 |
| 0.0625 | +0.0037751 |
| 0.03125 | +0.0037724 |

So **discretisation uncertainty is 1.86e-05 g/L, 0.5% of the effect being certified and
about 8e5 times the "agreement" cited.** That is 1.8% of the measurement standard error
(1.04e-03 g/L), so it changes no scoring decision — but it bounds how precisely the
reference may be quoted, which is why the recorded value is now `0.00379` and carries a
`numerical_uncertainty` block.

The lineage-stratified route is a genuine *statistical* cross-check: it uses the
committed analyst reads rather than the generating equations, and it would diverge if
the design were unbalanced on lineage. It is **not** a second noiseless oracle — it
carries measurement error the counterfactual does not.

**No check here is independent corroboration** in the sense the schema now defines:
nothing determines the estimand without the generating model's equations. Authorship
independence is absent too. Both are recorded on the reference, and
`reference_correctness` is `partially_supported` as a result. The validator now enforces
this: a reference may claim fully supported correctness only if something corroborates
it that does not share the generating equations.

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
9. **The fixture is glucose limited**, as recorded under `regime` in `protocol.yaml`:
   supply/demand 0.56, terminal viability 61.8%, aggregate fraction 6.0-6.8% against a
   realistic 0.5-2%. Trajectory shapes are not qualitatively reasonable for viability or
   growth, and the earlier claim that they were has been withdrawn.
10. **No check corroborates a reference independently of the generating equations**, so
    the four model-only references are `partially_supported` on correctness.
11. **Plot bytes are not portable.** The figures depend on the matplotlib build and the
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
