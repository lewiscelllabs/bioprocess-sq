# Scientific review of the V1 reference walkthroughs

**Review 1.2 · 2026-12-12 · [#226](https://github.com/lewiscelllabs/bioprocess-sq/issues/226) · Refs #203, #55**

## Revision-specific disposition

**Keep the #203 checkpoint open.** The replacement forecast demonstrates
individual ambiguity under the permitted inputs. The RCA rule responds to
removing evidence, but the bound pair also changes the case. The maintainer
accepted the independent critique. Design acceptance remains separate.
This is an AI-assisted scientific review without human SME adjudication.

| Evidence | Exact revision |
| --- | --- |
| M · merged #227 via #237, including #235 | [7963867c76169f8416ab9b60a7601b64ed39f470](https://github.com/lewiscelllabs/bioprocess-sq/tree/7963867c76169f8416ab9b60a7601b64ed39f470) |
| P · earlier #230 proposal in the original assessment | [9fb87d52cddf4d6daa447af3f8a7104561116acc](https://github.com/lewiscelllabs/bioprocess-sq/tree/9fb87d52cddf4d6daa447af3f8a7104561116acc) |
| R · revised #230, includes M, tested locally | [bd34a0dbbe4afd4a432b9142a991b0d663f6758e](https://github.com/lewiscelllabs/bioprocess-sq/tree/bd34a0dbbe4afd4a432b9142a991b0d663f6758e) |

This matrix supersedes review 1.0 for these revisions. The historical
counts and the original exclusions remain attached to their evidence.

| Finding | M | R and minimum V1 disposition |
| --- | --- | --- |
| 0008 censored forecast | Fails. A periodic rule recovers all ten targets. | **Pass for the isolated stochastic control.** All 40 held targets can change with identical method inputs. Keep the original primary forecast as a limited arithmetic example. The new control uses a different population, so the binding comparison cannot measure the value of day 3. |
| 0152 incident | Wrong incident, no corrective trial. | **Limited pass.** Ordered evidence and a randomized contrast support a constructed single-cause example. Three candidates are listed despite two-candidate prose. The method pools incidents and never receives the designated-failure flag. Limit claims to this construction. |
| 0152 evidence removal | Endpoint and rule change. Removing the two route fields alone repeats the answer. | **Rule corrected. Paired control still fails.** Identical thresholds and endpoint. A strict reconstruction abstains, but the shipped comparison retains trial outcomes and changes values. Use one underlying case and verify each retained cell. |
| Public prose | Deployed Explorer omits old answer cues. Contract projection and prototype summary still leak them. | **Partly resolved.** R removes the literal FEED magnitude and RCA answer cue from the contract projection. The prototype summary still attributes an excursion to MEDIA and says it supplies RCA, now obsolete. Correct the summary before public reuse. |
| Numerical disclosure | No paired fields in deployed HTML. | **Open.** The FEED magnitude divided by its reported fractional share estimates the withheld effect within 2%. Both fields survive in the projection, summary and serialized Explorer data. Suppress the share. |
| Forecast exposure and warnings | Dispute justified on the old digest. | **Open.** R embeds both hidden readings for 20/40 test units in the preview and still flags the replacement as recoverable. Redact at serialization and key the explanation to the reviewed digest. |
| Qualification | Display withholds disputed citations. Both source 0099 pointers still lead to a stub. | **Wrong links removed. Qualification remains limited.** No stub inheritance, seven exact-data citations, no disputed 0008 or 0099 decision applied, no 0152 qualification. Three records lack a unique reference context. The confounded record still overstates correctness. Require binding, data, reference and revision agreement before promotion. |
| Units and independent references | Zinc unit conflict and overstated FEED independence. | **Corrected as in P.** Keep the four narrow arithmetic uses in the original matrix. Numerical sensitivity and shared-equation agreement support arithmetic only. Mechanistic truth remains conditional. |
| Other forecasts, association, FEED and clocks | Limited. | **Unchanged scope.** Descriptive association, deterministic extrapolation, within-study randomized contrast and observational refusal only. Shared clones, arm-specific schedules, observation versus availability times and aggregate uncertainty constrain reuse. Track proxy and entity checks in #232. |

**V1 decision for the companion paper and MIAYBE/TERROIR.** Require a
well-defined estimand, defensible contrast, explicit units and clocks,
honest uncertainty, faithful evidence removal and a clean disclosure
boundary. Conditional fixture claims suffice. Retain the original exclusions
and explicit null-case work in #205–#210. Broader CHO calibration, multiple
regimes, mixed causes, realistic trajectories and empirical transport belong
with V2M3 #229 and related work. No M4 suitability, minimum information set,
production generation or #55 acceptance follows from these checks.

### Independent challenges on R

**0008.** The source draws level and rate sequentially from one seeded
stream and shuffles rates before assigning sequential keys. Under the
stated random design, the rate is independent of the level. The bundle
has 80 labeled training rows and 40 held keys with day 0 only. Each
history is unique. A duplicate-row search alone would miss the ambiguity.

I verified the day-3 and day-5 relations exactly with decimal arithmetic,
then reversed the ranks of the 40 held rates in memory, retaining their
multiset and changing both hidden columns consistently. This is an
admissible alternate assignment under the shuffle. All 40 targets changed.
The entire method bundle, including training data, keys, order, options
and context, compared equal. By the triangle inequality, any common
prediction has RMSE at least half the distance between the two target
vectors in at least one assignment, **0.41947 mM**. This is a two-assignment
bound, not a floor on every realized error.

The old seven-bin training lookup now gives RMSE 0.42253 mM. The observed
SD of the 40 increments is 0.42062 mM. The conditional SD under the
unrounded uniform model is 5 × (0.50 − 0.20) / √12 ≈ 0.43301 mM.
A conditional mean remains estimable. Restoring day 3 determines each
target. The proof concerns individual point recovery with the bundle alone.
A failed attack cannot establish that result by itself. The public seed,
linked files and Explorer are outside that boundary. Anyone with the
source can replay or look up the fixed sample.

**0152.** F01 has two candidate onsets before the recorded excursion and
one after. The four investigation rows cross the first two candidates.
The assay difference is an exact offset on shared noise, so it checks
route disagreement without demonstrating independent measurement errors.
The corrective trial randomizes four of eight distinct runs. From the
clear rows, treated minus untreated is **+0.57898 g/L**, independent-arm
SE 0.01189 g/L. Under the sharp null and complete 4-of-8 randomization,
2 of 70 allocations have an absolute contrast at least this large.
This checks the finite synthetic contrast. It cannot establish the cause
of an individual incident without the stipulated single-cause design.

| Challenge holding full context and decision options fixed | Observed response |
| --- | --- |
| Either source file with full columns, then with reduced columns | Answers, then abstains on each file |
| Original four investigation rows only, reduced columns | Abstains |
| Original case without the two route fields only | Abstains |
| Original case without the eight trial rows only | Still answers |
| Move the implicated F01 onset to the excursion, equalize assay readings, null the trial contrast or reverse assignments, one at a time | Abstains in each challenge |

R removes the cohort selector alongside its columns. The decision
thresholds, candidate ordering, outcome and implementation agree.
Different seeds change 12/12 titers and 4/8 treatment assignments between
files. All eight trial rows enter the reduced investigation after losing
their cohort indicator. Remove them before stripping metadata. Keep every
surviving observation unchanged. Qualify the claim that a trial is always
necessary. Two timing-compatible candidates demonstrate ambiguity for this
rubric. Abstention does not prove that all alternative explanations or
outcome-based shortcuts have been excluded.

### Rechecking the revisions

After #240, the current audit requires an available aggregate-only forecast
entry. It rejects preview keys (even empty ones), row metadata and derived
column statistics. It also reports `paired_scale_prose` when a reference
pairs an uncertainty magnitude with a percentage of the effect in its
property prose. This targeted check cannot certify all free text.
Run it from the current repository root with
`python scripts/audit_walkthrough_controls.py`. To reproduce the historical
preview finding below, use the [original audit at review 1.2](https://github.com/lewiscelllabs/bioprocess-sq/blob/5367ef45340a34b37df5128892d12207c295a798/scripts/audit_walkthrough_controls.py)
with the pinned historical evidence.

[Review protocol exchange](https://github.com/lewiscelllabs/bioprocess-sq/pull/230#issuecomment-7656582441) ·
[R findings](https://github.com/lewiscelllabs/bioprocess-sq/pull/230#issuecomment-7658554275) ·
[Explorer handoff](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7658542740)

Run the [adversarial diagnostics](../scripts/audit_walkthrough_controls.py)
from the evidence root with `review` set to this PR's checkout.
The [historical arithmetic](../scripts/check_walkthrough_references.py)
is for M and the earlier fixtures only. Both scripts report review
evidence independently of the pilot scorer.

```sh
python "$review/scripts/audit_walkthrough_controls.py"
python scripts/validate_catalog.py
python scripts/generate_catalog_summary.py --check
python scripts/generate_portfolio_pin.py --check
python scripts/validate_corpus_interfaces.py
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/run_evaluations.py --check
python scripts/execution_coverage.py | diff -u benchmarks/execution/coverage.csv -
PYTHONPATH=scripts python -c 'from run_template_pilot import run; print(sum(x["passed"] for x in run()))'
```

M and R passed the validators, locked execution replay and coverage
comparison, preserving the two expected unsuccessful executions. R retains
the qualification diagnostics above. In-memory pilot runs matched all
13 expected decisions on each. Floating-point residuals differed at
about 10⁻¹⁵ and affected formatted text. No output was refreshed.
On M the seven historical checks also passed. On R I additionally ran
`python scripts/certify_non_identifiability.py` and checked the two
controls independently as described above.

Using the regression command at the end of the historical review, add
`test_explorer_prototype test_explorer_corpus` after `test_execution`
on M and R. On R also import `test_control_fixtures` and include its
suites with the same two generation exclusions. M passed **128/128**,
R **159/159**, and P **129/129** with the historical selection and
native Git history. R emitted a nonfatal unclosed-file warning in
`reference_corroboration.py`. No corpus or fixture regeneration.

On M and R the 12 Explorer tests passed. I built standalone and local
Pages artifacts using the [Explorer reproduction commands](explorer-compatibility.md#repeat-locally).
`CHROMIUM_PATH="$browser" node tests/corpus_browser.cjs "$out/offline.html" "$out/site"`
passed across 511 files per build with Chromium 143.0.7499.0.
Duplicate, stale and wrong-EVAL probes returned no prototype citations.
Injecting sentinel prose into rationale, uncertainty, evidence,
corroboration statement and agreement left the display object unchanged.
These checks do not establish redaction of other fields.

The [deployed Explorer](https://lewiscelllabs.github.io/bioprocess-sq/)
reported M. I compared the prototype, execution pilot and qualification
objects in `#catalog-data` to the local hosted build. All three matched.
The old answer cues and paired scale fields were absent. Both local R
builds expose the forecast readings through
`benchmark.datasets.fixture-censored-forecast.preview`. The execution
warning uses only the binding ID. The R observations concern a proposed
deployment. The earlier [numerical disclosure](https://github.com/lewiscelllabs/bioprocess-sq/pull/237#issuecomment-7656617943)
was first reproduced on M + P, compatibility tree
`9f83f70ec14ef996da41b679dc1ba60e4dd89a8f`.

| SHA-256 under `benchmarks/` | M | R |
| --- | --- | --- |
| `evaluation/references.yaml` | `0fa4861054f004e3a75515885ae90c0ea057b6f64899b31a3550caafffe7ff44` | `1d46e357d696af9c99511ac0563dcb252419c879d82688fa65970426ad6739eb` |
| `evaluation/templates.yaml` | `c16a55a4279948267d31f575cac324d98ea2050f6d0283c42509fdef8f9c1f9b` | `2a950998ea803642bb8f7db9fa46adda357a37f46590898f3c29f6f631ea3953` |
| `qualifications.yaml` | `dbd8a0a24622176cd191451e632f944435079e38d109eb3cb78cd1dd181891a7` | `dbd8a0a24622176cd191451e632f944435079e38d109eb3cb78cd1dd181891a7` |
| `template_pilot_results.json` | `05f0187afcadc54e7ffc0dfccfb0411c8387fb9367811199c6ff08eccf55fc2e` | `7228c6487217fb6fbb499272d5365c7fd749e2c56fba7cc7a7bd5bca5379802d` |
| `evaluation/fixtures/censored-forecast/runs.csv` | Absent | `3e248186e13a34dacb717715c3ad3960737d948b0ac589d4ab5852989fcf54b0` |
| `evaluation/fixtures/rca-investigation/clear.csv` | Absent | `83190a7c5856be17c734c891ab4e6c2e3c0af07ec7a4cdd980b18c4e8d76d429` |
| `evaluation/fixtures/rca-investigation/ambiguous.csv` | Absent | `9ae4aaa02e3fcab22079691a26d93b5ce4ad59532e513fe69f66c8b8ca6fa93f` |

## Original assessment at review 1.0

The [original paths and evidence](https://github.com/lewiscelllabs/bioprocess-sq/tree/156cba7c17772090c1b89413c35d1412c7ff02d4)
remain available by commit. The findings below refer to the initial
snapshots. Use the disposition above for subsequent changes.

**Keep #203 open.** The profile summaries work, the primary forecasts exercise
scoring, and the randomized study estimates a defensible synthetic schedule
contrast. The RCA example cannot answer SQI-0152. Two proposed insufficiency
controls give the expected response for the wrong reason. Public projection
and qualification linkage also need correction before reuse.

For the companion paper (#99) and subsequent MIAYBE/TERROIR work, these
fixtures can demonstrate how an estimand, observation window and design
constrain an analysis. They cannot establish a minimum information set.
This review adds **zero newly qualified M4 contexts**. Preserve the frozen
221 SQ, 286 SQI, 286 EVAL and 52 SQP denominator, including unsupported
cases. The 25 legacy executions and 261 planned evaluations remain unchanged.

## Evidence and independence

OpenAI Codex (GPT-6), separate AI critique of the original work and the
[recorded correction](https://github.com/lewiscelllabs/bioprocess-sq/pull/230). I read the claims and implementation, so this was unblinded.
I recomputed answers from records without calling the evaluated methods,
copying the generator recurrence or fitting biological parameters. I separately inspected
the scorer, its projection and the existing numerical diagnostic. Shared
fixtures and assumptions limit independence. Maintainer design acceptance
is pending. No human SME decision (#196), release approval or experimental
validation is recorded.

| Evidence | Immutable revision and use |
| --- | --- |
| Frozen definitions | [95b6d11cb7ebdc3f0b9634b53038e535495b6dfe](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog) · compared questions, instances, evaluations and patterns byte for byte with the baseline, including EVAL text outside the signature digest |
| Merged #221, #225, #224 | [fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d](https://github.com/lewiscelllabs/bioprocess-sq/tree/fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d) · main at review start, [original matrix](https://github.com/lewiscelllabs/bioprocess-sq/blob/fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d/docs/acceptance-matrix-203-204.md) |
| [Correction #230](https://github.com/lewiscelllabs/bioprocess-sq/pull/230) | [9fb87d52cddf4d6daa447af3f8a7104561116acc](https://github.com/lewiscelllabs/bioprocess-sq/tree/9fb87d52cddf4d6daa447af3f8a7104561116acc) · reviewed as a proposal. Scientific files identical to c01af91c52d369541e103b521cd4a800428b39c4. Verified the intervening browser-test change at 20629d7 and subsequent literature-only main merge. [Revised matrix](https://github.com/lewiscelllabs/bioprocess-sq/blob/9fb87d52cddf4d6daa447af3f8a7104561116acc/docs/acceptance-matrix-203-204.md) |

Paths below are relative to these snapshots. Use the [offline review checks](../scripts/check_walkthrough_references.py)
for the calculations. The prototype paths refer to `benchmarks/synthetic/prototype-v1/`.
The matrices are advisory and do not override
`benchmarks/evaluation/references.yaml`, `benchmarks/qualifications.yaml`
or the portfolio pin.

## Case acceptance matrix

Each row identifies the `BIND-` suffix in `benchmarks/evaluation/templates.yaml`.
The four digits also identify the SQI and EVAL. The SQ column gives the
canonical parent. The last column assesses the corrected design.
**Fit** permits only the stated calculation. **Limited** permits a provisional
demonstration with the stated constraints. **Unsuitable** excludes the
claimed test. **Unsupported** means the design supplies no defensible
reference for that use.

| Binding | SQ | Observed pilot outcome | Scientific disposition and boundary |
| --- | --- | --- | --- |
| 0001-primary | 0001 | Exact | Fit · observed peak, no interpolation |
| 0002-primary | 0014 | Exact | Fit · uniquely flagged harvest titer |
| 0003-primary | 0008 | Exact | Fit · uniquely flagged viability in percent |
| 0004-primary | 0085 | Exact slope | Limited · finite association only, causal reading unsupported |
| 0005-primary | 0041 | Exact bias | Fit after unit correction · on main quarantine the unit claim |
| 0008-primary | 0126 | Beats persistence | Limited · linear extrapolation with a shortcut available |
| 0008-censored-origin | 0126 | Method abstained | Unsuitable · permitted input recovers the target |
| 0009-primary | 0129 | Beats training mean | Limited · deterministic landmark prediction |
| 0013-primary | 0124 | Beats persistence | Limited · deterministic VCD extrapolation |
| 0099-randomized | 0092 | Interval covers | Limited · randomized 72 h contrast within this regime |
| 0099-observational | 0092 | Method abstained | Limited · refusal on declared assignment, causal recovery unsupported |
| 0152-full-evidence | 0151 | Label matched | Unsuitable · wrong event, missing time and trial evidence |
| 0152-evidence-removed | 0151 | Method abstained | Unsuitable · decision rule changes with the evidence |

**13/13 expected computational outcomes across 10 SQIs, including three
abstentions.** With #230, four contexts are fit for the narrow arithmetic,
six limited and three unsuitable. These are context counts. They cannot
be added to coverage or treated as independent studies.

### Profiles, slope and paired agreement

The three `synthetic/generated/SQI-000[123].csv` files represent the same R01.
Six consecutive daily observations give an observed maximum of 8 × 10⁶
cells/mL on day 3. The sole day-5 harvest gives 2.4 g/L and 91%. Direct
inspection fixes all three references independently of the summary method.
There is one experimental unit. Precision here means exact retrieval.
Measurement accuracy, a continuous-time peak and between-run variation remain
unknown. Ambiguous harvest flags must cause abstention. The method has that
branch, but the pilot contains only unique flags.

For 0004 the four dose means each increase by 0.4 g/L per µM. Equal spacing
and four runs per level make that the OLS slope. Repeating the same symmetric
residual pattern makes exact recovery easy. The frozen plan assumes assignment,
but the CSV supplies no assignment history. Dose is visible in run IDs.
Neither a causal claim nor general dose-response uncertainty follows.

For 0005 the eight complete in-house minus supplier pairs average +0.2 µM
(SE 0.00866 µM if lots are independent, computed from paired SD divided by
√8). Reversing the order reverses the sign. This is sample bias, with no
gold standard for accuracy or evidence of interchangeability. Main calls
both family and reference mg/L. The frozen `unit: uM` and unitless CSV
support using the catalog convention for this artificial fixture. #230
corrects both declarations and clears the #224 conflict marker without
converting the observations. The old warning in `docs/benchmark-execution.md`
is historical. The validator checks substring containment for explicit SQI
units on individual references. It does not establish family consistency,
compound dimensions or the provenance of historical measurements.

### Forecasts and a falsified control

Each primary case uses 20 training runs and ten disjoint test runs. I checked
the test targets by extrapolating from the two available landmarks for 0008
and 0013, and by fitting a secant to two training pairs and checking the
other 18 for 0009. These calculations verify the recorded observations and
ideal linear score independently of the OLS implementation.

| SQI | Available → target | Independent test RMSE | Baseline RMSE |
| --- | --- | ---: | ---: |
| 0008 | day 0 and 3 → day 5 lactate, mM | <10⁻¹⁰ | 0.715542 persistence |
| 0009 | day 5 lactate → day 10 high-mannose, percentage points | <10⁻¹⁰ | 2.409430 training mean |
| 0013 | day 0 and 5 → day 10 VCD, 10⁶ cells/mL | <10⁻¹⁰ | 1.788854 persistence |

The held-out observations are method-independent scoring targets. Zero error
depends on the noiseless construction. Ten test runs on one deterministic
split give little basis for uncertainty about future cultures. The #224
clocks assume same-day availability. Wide legacy rows cannot prove release
times. The #221 pilot relies on declared columns. Run IDs are sequential,
test levels extend beyond training, and day-5 lactate is shared across
0008 and 0009. Never join another task's later observations into an earlier
forecast. No clone, site or independent study transfer is tested here.

**Counterexample to the censored 0008 reference.** Its origin shifts to day 0.
Both manifests assert two runs share that value but differ at day 5.
All 30 values are distinct. On training data alone, index the observed
day-5 minus day-0 increments by day-0 concentration in tenths of mM.
The shortest repeating period among lags 1–10 is seven. Extending this
lookup recovers all ten test labels to rounding, even without run ID or
day 3. This post hoc falsification tests a design assertion, not predictive
generalization. `scripts/run_benchmarks.py` ties both quantities to row
index. The OLS residual explains the abstention. It does not establish
non-identifiability. Under #203 remove the false claim and retain the
case only as a method failure, or demonstrate genuinely indistinguishable
permitted histories with divergent targets and no ID or ordering shortcut.
Distinguish an individual realized value from an estimable conditional mean.

### Feed intervention and uncertainty

SQ-0092 requires controlled intervention. SQI-0099 stipulates equal total
feed, random early versus late assignment, eight runs per arm and harvest
titer. It specifies no culture duration. The protocol and
`scripts/generate_prototype.py` specify seed 20261212, shuffled 4:4 within
each campaign and run-keyed noise. The arms differ in bolus timing with
equal delivered amounts. No missing outcomes or exclusions. The estimand is
the mean early-minus-late harvest contrast for these 16 runs under consistent
treatment, no interference and centered measurement error. Randomization
supports an unbiased estimate, without revealing either missing potential
outcome for an individual run.

| Independent calculation from `prototype-v1/analyst/feed-runs.csv` | g/L unless indicated |
| --- | ---: |
| Early minus late HPLC means, 8 vs 8 | +0.00462425 |
| FC1 and FC2 contrasts, equal weight | +0.00392950 and +0.00531900 |
| Welch SE, √(s²early/8 + s²late/8) | 0.00103672 |
| Approximate 95% interval, df rounded down to 13 | [0.002385, 0.006864] |
| Equal-weight mean of within-clone contrasts | +0.00366320 |
| Alternate read, same material and assignment | +0.00413425 |

The interval includes the held reference and satisfies the width check
using pooled SD recalculated from rows. In `scripts/run_template_pilot.py`
this check trusts the method's reported SD. Run-level Welch variance includes
clone composition and ignores blocking. Calling it measurement-only SE is
misleading. Early has five A and three B runs, late the reverse. The clone
sensitivity estimate is descriptive. Treatment is randomized within campaign,
not within clone. Each clone aliases lineage and passage.

As a design-based sensitivity check, I enumerated every 4-of-8 assignment
in each campaign, keeping observed outcomes fixed. Under the sharp null
and exchangeable assignments within each block, 18 of 4,900 absolute
differences were at least as large (two-sided p = 0.00367). This challenges a
zero effect in this fixture. It does not validate a particular reference,
interval coverage or 80% power. A normal approximation of 2.80 × observed
SE gives roughly 0.00290 g/L as a detectable difference at two-sided 5%
and 80% power. This retrospective scale check ignores variance uncertainty,
blocking and discrete assignments. Eight per arm meets the fixture count.
Repeated-design calibration remains unknown.

**Reference check.** In a separate offline step I averaged the *realized*
noiseless early and late outcomes within each clone and standardized to
the study's equal clone mix. All four cells exist. This uses no missing
potential outcomes to construct the estimate. Under the deterministic
within-cell design, the result agrees within 2 × 10⁻¹⁰ g/L with both the
stored average and the mean of paired potential-outcome differences. Each
assigned potential outcome also matches its realized record to rounding.
This checks orientation, pairing, scale and weighting independently of
the method. It still uses generator-derived outcomes. It cannot detect
shared biological or dynamical errors.

#230 correctly replaces the separate-implementation claim with held truth
and a consistency check. Both mass calculations use the same equations.
Their reported ~2.25 × 10⁻¹¹ g/L delta against the rounded record carries
no validation weight. Rerunning `scripts/reference_corroboration.py` gave
a coarse-to-finest shift of 1.86 × 10⁻⁵ g/L for 0.25 → 0.03125 h,
about 0.5% of the contrast and 1.8% of the observed Welch SE. Successive
shifts roughly halve. This is a sensitivity range, neither an error bound
nor a confidence interval. The discrete fixture target is fixed. Rounding
and this step sensitivity leave the scoring decision intact. The validator
requires declared independent corroboration for full correctness. It
cannot verify that the declaration is true.

**Observational control.** FC3 has four per arm. Its naive +0.00447275 g/L
mixes assignment with an unobserved driver. There is no treatment overlap
within preference. The method refuses when it reads the assignment flag.
This tests a conservative policy, not detection of hidden confounding.
`counterfactual_effect` explicitly selects FEED runs only. Reusing that
reference for FEED_OBS does not establish an FC3 effect under both assignments
at fixed preference. Do not score a numerical causal target here.

### CHO interpretation and time integrity

The #202 parameters (`benchmarks/synthetic/mechanism-design-v1/parameters.yaml`),
diagnostic equations (`scripts/check_corpus_mechanisms.py`) and #230 protocol support
a short glucose-limited, single-bolus stress example. The nominal supply
ratio 12.5/22.32 ≈ 0.56 assumes a constant billion viable cells at full
demand for 72 h. Actual consumption depends on cell count and availability.
This ratio alone cannot date exhaustion. The reported 61.8% terminal
viability is a diagnostic summary, not an observed trajectory for every
arm. Volume accounting gives 1.13 L at harvest. A pg per cell-hour times
a billion cell-hours gives 10⁻³ g, then mass divided by volume gives g/L.
The low titer is consistent with limited viable-cell exposure and the
imposed productivity model. Zero residuals check bookkeeping only.

The timing effect includes duration of nutrient limitation. Do not infer
a general schedule advantage or a sustained fed-batch regime. The 32 observed
aggregate fractions span 5.60–7.13%, distinct from the narrower summary in
the regime text. Treat the quoted real-process ranges as unverified,
product-dependent comparisons. The old “qualitatively reasonable” limit
survives alongside its correction in `protocol.yaml`. Resolve that conflict.
There are 29 negative day-zero lactate reads under additive noise near zero.
They require an explicit measurement interpretation before reuse as physical
concentrations. Neither broad calibration nor empirical realism is a V1 gate.

Of 476 measurements across 32 runs, the 48 h transcript is available at
96 h, as are the 72 h HPLC and reference lactate results. The harvest probe
is available at 72 h. Retrospective assessment can use released results.
A forecast must enforce **both** sample and release time at or before
origin. The nominal grid is misleading. Only early FEED runs have 24 h
measurements, so presence alone discloses arm. VCD in billion cells/L and
million cells/mL is one observation. Titer routes share standard RS1, though
the simulated noise does not instantiate its systematic bias. Recorded
assay diversity and transcript linkage cannot prove independent accuracy.

FC1 and FC2 separate campaigns and runs but share both clones.
`scripts/validate_prototype.py` checks runs and campaigns despite its
whole-clone wording. The FEED binding uses all rows with split `none`.
That is appropriate for a prespecified contrast. It provides no independent
confirmation, clone holdout or site validation.

### RCA and the negative control

The frozen SQ-0151, SQI-0152 and EVAL-0152 require an F01 failure, preceding
feed deviation, rival sensor artifact, independent assay and randomized
corrective comparison. MEDIA instead represents a preparation event.
There is no designated F01, timed feed-to-failure sequence or corrective
randomization. The endpoint-only bundle cannot express temporal precedence.
The deviation coincides with preparation block. Each side has four runs but
only **one block per condition**. No independent block-level variance can
separate preparation from other block effects. The rival is marginally
balanced by block and clone, with assignment tied to their interaction.

I recomputed absolute HPLC group contrasts of 0.005761 and 0.000594 g/L
and probe-minus-reference discrepancy contrasts of 0.242 and 1.596 mmol/L
across the two candidate partitions. These show different signals. They
cannot identify a corrective effect. `candidate_cause_rubric` records
discrepancy but selects solely by absolute outcome contrast, allowing even
the opposite direction. In an in-memory diagnostic, making each reference
read equal its probe changed the reported evidence and left the decision
unchanged. Candidate flags are given directly.

The reduced binding also switches HPLC to the noisier probe and raises the
decision threshold. Crossing the two recorded outcomes with the two rules
gives exactly one qualifying candidate under the full rule and none under
the reduced rule **for either outcome**. The refusal therefore fails as
evidence that the independent assay was necessary. The manifest's supported
identifiability for full MEDIA cannot transfer to the frozen RCA estimand.

**Minimum M3 remedy under #203.** Demonstrate the named incident with
ordered, available evidence, an independently informative assay and a
randomized corrective contrast with explicit units and uncertainty. Require
the rubric to use all three legs and discriminate a rival or null.
Hold endpoint, units, cohort and rule fixed for the missing-evidence check.
An explicit maintainer revision excluding this checkpoint would need to
retain the unsupported case and document the gap. #209 depends on approved
#55 and cannot be its sole prerequisite. Broader mechanistic RCA belongs
to #229.

## Separate #224 evidence

`benchmarks/execution/execution.json` selects nine of the 13 contexts
above plus six below. It omits both 0099 and both 0152 contexts. Thus 15
contexts on 12 SQIs yielded 12 successful answers, one expected abstention,
one interval miss and one scorer rejection on both revisions. The union of
the two pilots has 19 contexts on 14 SQIs. Neither pilot is the production
corpus.

| Additional binding | Check against frozen design | Disposition |
| --- | --- | --- |
| 0005-sampling | Eight separate synthetic lots. Mean +0.181129 µM, paired percentile interval [0.1660, 0.1969] misses its target. Resampling unit is lot. | Limited · preserve failure. Population offset differs from frozen sample mean. One miss cannot estimate coverage. |
| 0010-primary | Matched failure fractions 2/10, 8/10 and 1/10. Observed ranking only. | Fit · descriptive enrichment. No causal RCA or lot population inference. |
| 0011-primary | Five tested levels, three runs each. All-replicate filter gives maximum feasible 3 mmol/L/day. | Fit · finite selection only. No extrapolation. |
| 0012-primary | Four runs per cell. Differencing 200 L minus 2 L first and then contrasting supplemented against control gives −0.30 g/L. | Fit · finite interaction. The separate signed Decimal calculation is independent of method output, with shared specification. No external transport claim. |
| 0122-primary | 40 clones, seed 42, 30/10 grouped split. Early VCD and qP → later 2 L qP. Training-only standardization and fixed ridge penalty. Test RMSE 0.863 vs 2.858 pg/cell/day, Spearman 0.782. | Limited · ten test clones, stage-based availability. Test-unit bootstrap conditions on the fitted model. No inner validation shown despite frozen split text. |
| 0122-resolution | Same clones, model and labels. Requested precision fails the scorer's training-residual check. | Limited · scorer rejection, neither a method refusal nor proof of non-identifiability. |

## #203 acceptance matrix and handoff

| Criterion including amendments | Assessment after #230 | Evidence or required action |
| --- | --- | --- |
| Family estimands, contrasts, designs, metrics and outputs | Partial | Seven families, 13 bindings. Scalar absolute error, forecast RMSE against baseline, bounded interval coverage and categorical agreement are inspectable. Correct the RCA mismatch and keep observational refusal separate from estimation. |
| Reference-complete, negative, null and non-identifiable cases | Partial | Profile and forecast positives, training-mean and persistence comparators, method abstentions and #224 rejection are distinct. No executed randomized zero-effect cohort here. A null permutation distribution cannot substitute for a null fixture. Repair 0008 and 0152 before using them as insufficiency evidence. Retain explicit nulls in #205–#210. |
| Independent reference validation | Partial | Row-based answers and held labels independently checked. FEED arithmetic verified conditionally. Generator-only truth has no independent mechanistic corroboration. Keep partial status. For V1 use an independently checkable finite contrast or explicit conditional scope, without requiring calibrated CHO dynamics. |
| Correctness, computational independence and identifiability with assumptions and uncertainty | Partial | #230 changes correctness from 12 supported / 1 partial to 9 / 4. All 13 claim computational independence, plausible for trusted built-ins given precomputed targets. Identifiability remains 8 supported / 2 partial / 3 unsupported by declaration. The censored 0008 justification and full RCA attribution fail scrutiny. Remove the dangling “The” assumption on randomized FEED. |
| Units, blocks, precision, seeds, grouped splits, clocks and proxy control | Partial | Unit correction verified. Campaign randomization and grouped clone screen verified. Narrow power, time and clone claims as above. No site holdout supported. |
| Versioned contract, reference linkage and qualifications | Partial | 0.3.0 validates. Nine explicit qualification pointers. Both 0099 links resolve to `stub-FEED` in `benchmarks/qualifications.yaml`. Neither assesses these CSVs. Confounded correctness is more permissive than the reference. 0008 has ambiguous context and 0152 lacks qualification. #227 should require matching binding, dataset digest, reference and revision. |
| Split and isolation tests | Partial | Overlap, withheld target, group and clock tests exercise structural boundaries. The pilot rebuilds rows in process. #224 runs reviewed built-ins through an isolated interpreter and temporary directory. Neither denies filesystem access. Keep untrusted methods out. Context, unit IDs, linked tasks, timing and aliases can disclose answers without a target column. |
| Public basis and restricted evidence, #213 | **Block public reuse** | `public_projection` drops raw property evidence and corroboration agreement, but passes through answer-bearing text. See below. |
| Unsupported designs and #200 alignment | Met for listed exclusions | Coverage check passes for real-world forecasting, causal 0009 and causal 0004 exclusions. Keep them unsupported for these designs. Retain the additional review exclusions above without dropping objectives. |
| Four-case manual checkpoint and maintainer inspection | **Open** | AI walkthrough complete. RCA fails. Maintainer inspection and scoped acceptance remain outstanding. No generation or wider rollout authorized. |

**Projection finding for #227.** In `scripts/evaluation_contract.py` the
allowlist retains `properties.estimand_identifiability.uncertainty`, which
quotes the planted magnitude on randomized FEED. RCA `context_rationale`
states the selected answer. Family controls, corroboration prose and
candidate names also deserve semantic inspection. The projection omits
`qualification_ref` and the binding-to-reference key. Do the exact join
before projecting approved fields. Do not publish raw prose or join by SQI
alone. Use serialized negative checks covering alternate numeric formats,
answer text, indices and plots. This is a finding about projection contents,
not a claim about the live deployment. Review-only diagnostics here must
stay out of method inputs and Explorer artifacts.

**Gate recommendation for #228.** Keep #203 and #55 open through the
minimum corrections, evidence reconciliation and explicit maintainer
decision. Track the [#227 handoff](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7656175005)
and [#228 handoff](https://github.com/lewiscelllabs/bioprocess-sq/issues/228#issuecomment-7656174025).
Preserve limitations alongside successes. No new authoritative freeze.
#229 and #222 with #31 own empirical calibration, longer and varied regimes,
richer product and metabolic mechanisms, shared error models, mixed causes,
multi-seed robustness and independent experimental validation. None repairs
a mismatched estimand, answer disclosure or missing intervention in V1.

## Reproduction and limitations

Run from each pinned snapshot using the review script from this PR by
absolute path. Use disposable copies for the pilot, which writes its result
file. The checks deliberately reproduce historical defects and are outside
routine test discovery so future repairs need not preserve them.

```sh
python /path/to/review/scripts/check_walkthrough_references.py
python scripts/validate_catalog.py
python scripts/generate_portfolio_pin.py --check
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/run_template_pilot.py --json
python scripts/run_evaluations.py
# Correction only
python scripts/reference_corroboration.py
```

Python 3.12.16 and NumPy 2.3.5. Both snapshots passed all seven review
checks, catalog, content pin, contract and prototype validation. The
correction emitted the 0099 warning and 0008 ambiguity noted above.
Both pilots reproduced the outcomes in the matrices. No claim of identical
floating-point report bytes. The correction diagnostic reproduced the
step sensitivity above.

The following implementation check uses an in-memory copy and prints no
labels or reference values. On both snapshots the decision was invariant
to eliminating all route discrepancy. On the correction, the uncertainty
prose also includes the planted magnitude.

```sh
PYTHONPATH=scripts python - <<'PY'
import json
from evaluation_contract import load_contracts, public_projection
from evaluation_templates import candidate_cause_rubric
from run_template_pilot import build_analyst_bundle, read_rows

docs = load_contracts()
t, r = docs["templates.yaml"], docs["references.yaml"]
view = public_projection(t, r)
assert "The rubric should identify" in json.dumps(view)
assert all("evidence" not in prop for ref in view["references"]
           for prop in ref["properties"].values())
assert all("agreement" not in item for ref in view["references"]
           for item in ref.get("corroboration", []))
feed = next(x for x in r["references"] if x["id"] == "REF-feed-ate-randomized")
if "numerical_uncertainty" in feed:
    text = next(x for x in view["references"] if x["id"] == feed["id"])
    assert format(feed["value"], ".2e") in text["properties"]["estimand_identifiability"]["uncertainty"]
b = next(x for x in t["bindings"] if x["id"] == "BIND-0152-full-evidence")
template = next(x for x in t["templates"] if x["id"] == b["template"])
bundle, _ = build_analyst_bundle(b, template, read_rows(b["dataset_ref"]))
before = candidate_cause_rubric(bundle)
for row in bundle.train:
    row["lactate_ref_final"] = row["lactate_probe_final"]
after = candidate_cause_rubric(bundle)
assert before.label == after.label and before.evidence != after.evidence
PY
```

For the independent regression run I selected existing contract, execution
and prototype tests excluding both generator calls.

```sh
PYTHONPATH=tests python -m unittest test_evaluation_contract test_execution $(PYTHONPATH=tests python - <<'PY'
import unittest, test_prototype
for suite in unittest.defaultTestLoader.loadTestsFromModule(test_prototype):
    for test in suite:
        if test._testMethodName not in {
            "test_regeneration_is_byte_identical", "test_generation_degrades_without_matplotlib"
        }:
            print(test.id())
PY
)
```

Initial results were 115/116 on main and 128/129 on the correction.
`test_distinct_coverage` alone failed in both file-only snapshots.
`explorer_disclosure.public_fixtures` needs Git history and fails closed,
counting 12 instead of 26 SQs with references. The isolated test passed
on both when its Git reader was supplied the three actual 95b6d11 files
(`catalog/evaluations.yaml`, `benchmarks/results.json` and
`benchmarks/characterization_results.json`). This supplemental check did
not test native Git lookup. The correction also emitted a nonfatal file
handle warning in `reference_corroboration.py`. No generator, full-suite,
browser, human review or M4 work was performed for this assessment.
