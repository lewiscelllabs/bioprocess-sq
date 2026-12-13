# Joint evaluation and reference contract

Interface revision **0.3.0**, status **provisional-design**. Delivered for #49
(reusable evaluation templates) and #203 (references, splits and configuration),
designed together because neither is usable alone: a template declares which reference
properties it needs, and a reference declares the split under which it is valid.

This revision is what downstream agents should consume. #33 should build the general
runner against it; #213 should render the public projection described below. It is
explicitly provisional: the unresolved decisions at the end have not been settled, and
the status stays `provisional-design` until a human reviewer has judged each binding
scientifically fit.

## What is where

| Path | Zone | Owner | Contents |
| --- | --- | --- | --- |
| `schemas/corpus/evaluation-common.schema.json` | — | #49/#203 | Shared definitions: zone, estimand, metric, acceptance, split, evidenced property |
| `schemas/corpus/evaluation-template.schema.json` | — | #49 | Template and binding contract |
| `schemas/corpus/reference-manifest.schema.json` | — | #203 | Family, reference, split and unsupported-combination contract |
| `schemas/corpus/portfolio-pin.schema.json` | — | #49/#203 | V1 portfolio content digest |
| `benchmarks/evaluation/templates.yaml` | runner | #49 | Templates and bindings, cross-checked against the catalog |
| `benchmarks/evaluation/references.yaml` | oracle | #203 | Families, references and their evidence |
| `benchmarks/evaluation/v1-portfolio-pin.json` | — | #49/#203 | Generated digests of the frozen portfolio |
| `scripts/evaluation_contract.py` | — | #49/#203 | Loading, zones, public projection, pin digests |
| `scripts/evaluation_templates.py` | analyst | #49 | The methods under evaluation |
| `scripts/run_template_pilot.py` | runner | #49 | Pilot runner and scorer |
| `scripts/validate_evaluation_contract.py` | — | #49/#203 | Contract validation |
| `scripts/generate_portfolio_pin.py` | — | #49/#203 | Pin generation and verification |

`schemas/corpus/common.schema.json` and `entities.schema.json` belong to #201 and are
unchanged. New shared definitions went into `evaluation-common.schema.json` rather than
into `common.schema.json` so that two parallel workstreams never edit the same file; if
#201 adopts any of them, they should move rather than be duplicated.

The `benchmarks/synthetic/interface-v0/` stub set from #212 remains at its existing
paths, so work already coding against it is unaffected. The two documents this
workstream owns were migrated there to 0.2.0; #201's entity and register stubs were not
touched.

Deliberately **not** under `catalog/`. The V1 scientific question portfolio is frozen;
evaluation bindings and reference evidence are expected to evolve, and keeping them
outside the catalog lets them be versioned independently of what is frozen.

## Zones, and why directories are not enough

Three zones, declared per document and per template input:

- **analyst** — what a method under evaluation may read.
- **runner** — scorer-only configuration: which reference scores a binding, how the
  partition is assigned, what precision the acceptance criterion demands.
- **oracle** — reference values and the reasoning that would disclose them.

Directory placement does not establish isolation, and neither does a filtering
accessor. Revision 0.2.0 of this contract got that wrong: the bundle handed to a
method kept the complete source rows in a `rows` field and filtered the target only in
`test_features()`, so any method could read the withheld answers directly. An
accessor protects nothing it does not own.

What enforces the separation now:

1. **The bundle is a projection, not the dataset.** Every row is rebuilt field by field
   from a permitted column list derived from the template's own input declarations:
   training rows carry the unit key, the permitted analyst columns and the target; test
   rows carry the unit key and the permitted columns, with anything marked
   `withheld_in_test` omitted. An unpermitted column — the withheld target of a test
   unit, a predictor excluded to make a censored-origin context, the partition
   assignment, any other column of the source file — is **absent from the object
   graph**. Raw rows and withheld values stay with the runner.
2. **Permitted columns come from the contract.** Because the permitted list is derived
   from the template's declared inputs rather than hard-coded, adding a template cannot
   widen what a method sees by accident.
3. **The method's signature.** Every implementation takes `(bundle)` and nothing else.
   There is no parameter through which a reference, a threshold or a withheld value
   could arrive.
4. **A whitelist on the way out.** The public projection names the fields that may leave
   the oracle zone, so a field added to the manifest is withheld by default.
5. **Enforcement in the validator, not only the tests.** `check_isolation` builds every
   executable binding's bundle and fails the contract if a row exposes an unpermitted
   column, if the withheld target is a permitted test column, or if a training row
   includes a held-out unit.

### What this isolation is, and is not

This is **in-memory interface isolation**: a method handed a bundle cannot reach
scoring information *through that object*. It is **not filesystem or process
isolation**. A method is ordinary in-process Python; it could open
`benchmarks/evaluation/references.yaml` itself, import the runner, or read the source
CSV. Nothing here prevents that, and the contract does not claim to.

Enforcing that would mean running methods in a separate process with a restricted
filesystem view and no network. That decision belongs to #33 and should be settled
**before any externally contributed method is executed**. Until then the guarantee
holds only for methods that are not actively trying to cheat, which is adequate for
in-repository pilots and inadequate for a public benchmark.

The adversarial tests in `tests/test_evaluation_contract.py` treat the bundle as
hostile input and walk the whole object graph rather than trusting accessors. Five of
them fail if the 0.2.0 defect is reintroduced. One of them tests the traversal helper
itself, because a check of the form `isinstance(value, Mapping)` over a traversal that
yields only leaves is silently vacuous — which is how an earlier draft of these very
tests passed against the defective bundle.

## The three reference properties

Recorded separately, each with evidence, assumptions and uncertainty — never a Boolean.
They do not imply one another:

- **Reference correctness** — the value matches the estimand it claims to represent.
- **Computational independence** — it was produced without using the evaluated method's
  output or internals.
- **Estimand identifiability** — the estimand is recoverable from the observations the
  analyst is permitted.

Held-back simulator truth can supply correctness and computational independence for a
causal estimand under an identifiable design, and still not establish identifiability.
Neither a separate author nor an analytic solution guarantees correctness. A template
declares which properties it requires; the validator refuses a binding whose reference
does not record them as supported, with one deliberate exception below.

Unsupported combinations are recorded at the estimand-and-design level, with a
`reconsider_if` note, so a gap does not harden into a permanent exclusion of a whole
scientific objective.

### Three layers, kept apart

Synthetic-only V1 does not preclude reference validation; it bounds which layer is
available. Conflating them was the original error, so they are recorded separately:

| Layer | Status in V1 | What establishes it |
| --- | --- | --- |
| Mathematical correctness | Supported | Balances close below 1e-12, discretisation uncertainty recorded, estimands recovered as claimed |
| Computational independence | Supported | References fixed before execution and unreachable from an analyst bundle, enforced by `check_isolation` and adversarial tests |
| Biological validation | Absent | Requires representative real data; V2M3 (#229, #222). Nothing here is calibrated against a real process |

A model-dependent reference is accepted on these terms, with `partially_supported`
correctness and the limitation written into the reference rather than left implicit. What
it is not is a second noiseless oracle: a check that shares the generating equations
cannot detect a conceptual error in the mechanism.

### Reconciliation with #200's coverage matrix

Both this manifest and #200's SQI study matrix record something called "unsupported",
at different levels, so the relationship is stated rather than inferred.
`unsupported_authority` declares it: the coverage matrix is authoritative for **per-SQI
portfolio disposition** across all 286 instances (planned, partial or unsupported);
this manifest is authoritative for **reference-level availability**, meaning whether an
admissible reference exists for a given estimand-and-design pairing and on what
evidence.

Each record names the instances it bears on, the matrix's `mapping_status` for them,
and the relationship: `different_estimand` (the matrix row asks a different question of
the same instance, so both are right), `agrees`, or `escalates` (no admissible
reference where the matrix still records the instance as planned — which needs the
maintainer's attention). The validator reads the matrix and fails if a declared status
disagrees with it, so the two records cannot drift apart silently. All three current
records are `different_estimand` against instances the matrix records as `planned`.

## Abstention, rejection, and what the residual does not prove

An insufficient-evidence outcome is reached by one of two routes, recorded separately
in `outcome_source` because they carry different weight:

- **`method_abstained`** — the method declined on grounds it could evaluate from
  analyst-visible data alone. `linear_forecast` abstains when its in-sample residual
  exceeds a quarter of the target's own spread: a scale-free judgement that the
  permitted predictors account for little of the variation the question asks about. The
  method never sees the evaluation's precision requirement.
- **`scorer_rejected`** — the method answered and the runner declined to admit the
  answer, because the in-sample residual exceeds the precision this evaluation
  requires. That is a statement about the evaluation's requirement, not a finding about
  the estimand.

**Neither establishes that an estimand is non-identifiable.** The in-sample residual is
a *limited precision diagnostic*. A large residual is consistent with a target the
permitted predictors do not determine, but equally with a misspecified method, an
unlucky sample, or an estimand that is recoverable only at a coarser resolution.
Non-identifiability, where it is claimed at all, is established analytically in the
reference's own `estimand_identifiability` evidence — not inferred from a fit.

### The precision gate is template-scoped

A template must declare `precision_gate: true` for the runner to apply the gate, and
only a `per_unit_rmse` template may do so. The reason is concrete.
`BIND-0004-primary` estimates a dose-response slope on a fixture with roughly 0.02
residual scatter at each dose level, while the dose-level means are exactly linear, so
the slope is recovered to 1e-16. Gating that estimand on the in-sample residual would
reject a provably correct answer. A contrast or a slope is not a per-unit prediction,
and the residual does not bear on whether it was recovered. The validator enforces the
restriction; a test asserts it.

No binding currently exercises `scorer_rejected`, because no M3 fixture combines a
held-out split with enough measurement noise. The mechanism is covered by a unit test
that calls the scorer directly rather than by a fabricated corpus case, and exercising
it on real data is listed for #33 below.

## Deliberately non-identifiable cases

A reference may be marked `deliberately_non_identifiable`. Such a case must expect
`insufficient_evidence`, must not claim supported identifiability, and must bind a
template that can express the outcome.

The shipped example is `BIND-0008-censored-origin`: SQI-0008 with only the origin-time
lactate permitted.

**This control was replaced.** #233 found that the original fixture,
`synthetic/generated/SQI-0008.csv`, was recoverable from the permitted column alone to
an RMSE of 2.8e-16 — the day-0 level was injective in the run index and the accumulation
rate was periodic in it, so a train-only lookup keyed on the quantised level reproduced
the withheld target essentially exactly. The claim had been argued from the generator's
structure and never attacked, and the argument was wrong: independence of level and rate
does not prevent the *index* from carrying the rate.

The replacement, `benchmarks/evaluation/fixtures/censored-forecast/runs.csv`, draws the
rate independently and shuffles it against the level, so neither the level nor the run
identifier carries information about it.

### Adversarial resistance is not proof

The attack suite establishes that the predictors tried all failed. That is bounded
evidence: it says nothing about a predictor nobody thought of. It is reported as
`resisted_all_attacks` with `evidence_class: adversarial_resistance`, and it is not the
non-identifiability claim.

The claim rests on `ambiguity_witness()`, which is constructive. It builds a second world
by reversing the ranks of the held increments and recomputing every hidden column
consistently, holding the permitted columns, the unit identifiers, their order and the
train/test labels exactly fixed. The analyst input is then byte-identical between the two
worlds while 40/40 test targets differ, so no function of that input can return both.
The reported bound, 0.41947 mM, is the lowest worst-case RMSE **any** predictor of the
permitted input could achieve across the worlds — the pointwise midpoint of the two
targets is the best possible predictor, so the bound holds for predictors that were never
tried. #226 independently reported at least 0.41947 mM.

Both worlds are constructed and projected **independently**, through the production
`build_analyst_bundle`. An earlier version of the helper used only the first permitted
column and copied the first projection into the second, so the equality compared an
object with itself and held even when day 3 was permitted; #226 caught it. The original
world is now checked against its own stored targets first, and a negative control
restores day 3 and requires the equality to fail. A cyclic permutation of the held
increments is exercised as a second witness, which also changes 40/40 targets.

The witness is conditional on the stated observation model with side channels closed: no
generator seed, no fixture file, no access to this manifest. It is not a claim that the
quantity is unknowable in general, and the same fixture is exactly recoverable when day 3
is permitted.

### The attack suite, and why it is still run

`scripts/certify_non_identifiability.py` tries to break the claim: the training mean,
OLS, polynomials to degree 5, nearest neighbour, periodic lookups over a range of
quantisation steps and moduli, and identifier-suffix lookups. A context is certified
only when the best attack's test RMSE stays above half the *irreducible spread* declared
in the fixture's manifest — the spread that remains given the permitted data, not the
marginal spread, which would make the comparison circular and which an earlier version
of this certificate got wrong.

Three cases run, and two of them must fail certification:

| Case | Result |
| --- | --- |
| The replacement control | Not identifiable: best attack 4.06e-01 against a 0.421 floor |
| Day 0 and day 3 permitted | Identifiable: OLS recovers the rate to 1.6e-15 |
| The original fixture | Identifiable: a periodic lookup reaches 0.0 — retained as a regression witness |

The third case is the one that matters for trust in the first: without a case the suite
is known to break, a certificate that passes everything would be worthless.

The case tests one route to non-identifiability. It does not test recognition of
confounding, which the `interface-v0` stub covers, nor weak identification.

## Multiple evaluation contexts per SQI

A binding carries a `context` id, unique within an instance. SQI-0008 has two:
`primary` and `censored-origin`. Coverage counts distinct SQs and SQIs and reports
contexts separately, so additional contexts cannot inflate the denominator — the
contract currently holds nine evaluation contexts across eight instances. The
validator fails if the coverage summary ever counts bindings as instances.

## The V1 portfolio pin

#212 pinned the portfolio by record counts and by agreement among the pin declarations
in each contract. That detects a dropped or added record but not an edit that preserves
the counts, so it did not protect the scientific content.

`v1-portfolio-pin.json` digests, per record, only the fields that carry scientific
meaning: a question's text, objective, domains and signature; an instance's parent
question, text and typed bindings; a pattern's template and slots. Review status,
design status, execution status and evaluation linkage are excluded, so evaluation
evidence may evolve while the portfolio stays frozen. The validator names which records
changed rather than only reporting that something did:

```sh
python scripts/generate_portfolio_pin.py --check
```

### V2 admission does not move the V1 denominator

The frozen denominator is the **pinned record set**, re-derived from the pin file and
never from the current catalog. A record admitted after the pin is therefore not an
error: it is reported as an admission outside V1 scope, and it leaves the 221 / 286 / 52
denominator untouched. What remains an error is a pinned record changing its scientific
fields or disappearing, and a pin file whose declared counts disagree with the records
it digests.

This is what lets V2 admission proceed — the eleven SQ proposals on V2M2, for instance
— while V1 stays frozen and the expressibility statistic in `papers/VALIDATION.md`
keeps the same base.

Regenerating the pin is an authorized portfolio change, not routine maintenance.

The pin is verified by content against `catalog/`. At the time of writing the
`catalog/` tree at HEAD is byte-identical to the tree at the pinned commit
`95b6d11`, so the content check and the tree check agree.

## The public projection

`public_projection()` builds the review-safe view: template summaries and analyst
inputs, binding contexts and review decisions, and per reference its kind, estimand,
split policy, the three property assessments with assumptions and uncertainty, and its
limitations. It withholds reference values, `value_source`, the property `evidence`
text, partition membership and every acceptance threshold.

#213 owns rendering it. This contract owns what is safe to render. The leakage checks
run two ways, because neither alone is sound: structurally, each projected record's
keys must stay inside the whitelist; textually, the manifest's long free-text fields
must not appear in the projection. Short enum tokens are deliberately not
substring-matched — `beats_baseline` legitimately occurs elsewhere in the projection,
and matching it reports collisions rather than leaks.

### Withholding keys is not sufficient

#233 also found that omitting the `evidence` and `agreement` keys left the answer
reachable through prose that was itself projected: an identifiability `uncertainty` field
that named the planted FEED magnitude, an RCA `context_rationale` that named the cause,
corroboration statements, and family `controls` that stated the expected outcome. Six
such fields were corrected.

`check_projection_prose` now scans every string in the projection for three things: a
reference value rendered at any reasonable precision; a categorical answer appearing
outside the admitted candidate set; and a phrase that states an expected outcome ("the
correct outcome", "should identify", and similar). Candidate sets are canonically
ordered for the same reason — the answer being first every time is a positional tell that
no amount of withholding elsewhere repairs. A negative test mutates a reference to carry
answer-bearing prose and asserts the check fires, so it cannot quietly become vacuous.

Projected prose may describe mechanics, assumptions and limits. It may not describe the
answer. Where a magnitude is needed to make a limitation meaningful, it belongs in the
restricted `evidence`, and the public `basis` says so.

Nothing in this workstream is wired into the Pages build. `benchmarks/datasets.yaml`
drives the benchmark index by explicit manifest rather than by directory scan, so no
new artifact is swept into a published projection by being added to the tree. That held
in practice when the replacement control was added: the Explorer withheld the rebound
context until the fixture was registered, which is the redaction behaving as designed
rather than a defect. Keeping
that property is a constraint on #213, not an accident.

## Withholding a population, not just a column

Column withholding was not enough. #228 found the reduced SQI-0152 context still carrying
the eight corrective-trial rows with their outcomes: dropping the cohort selector from the
parameters stopped the intervention leg from running, but left those rows to be counted as
investigation evidence — ten comparable feed timings where the investigation has two.

A binding may therefore declare a withheld population:

```yaml
withheld_rows:
  column: cohort
  values: [corrective]
  rationale: ...
```

`withhold_rows()` removes those rows and the runner calls it **before**
`build_analyst_bundle`, so the observations are absent from the method's inputs rather
than present and unused. `build_analyst_bundle` refuses rows that a declared withholding
should already have removed, so a caller that forgets the step fails loudly instead of
projecting the withheld population. The reference records this as
`withholding: population_omission`, which is distinct from `unit_partition`: a partition
holds units back as a scored test set, whereas this removes them from the evaluation
entirely.

Both SQI-0152 contexts bind **one** source case. Shipping two independently drawn files
had made 12 of 12 titers and 4 of 8 trial assignments differ between them, so the reduced
context was not the same investigation; a test now asserts every retained cell is
identical across the pair.

### Rubric-insufficiency is not non-identifiability

A context that expects `insufficient_evidence` must declare `insufficiency_kind`:

| Kind | Scope | Claim |
| --- | --- | --- |
| `non_identifiable` | `permitted_data` | The estimand is not a function of the permitted data |
| `rubric_insufficient` | `declared_rubric` | The declared decision rule cannot reach a determination, while another analysis of the same inputs might |

The schema enforces the distinction: a non-identifiable case must record a refuted or
partially supported identifiability status, and a rubric-insufficient case must record
`not_applicable`, since it makes no claim either way. The reduced SQI-0152 context is
`rubric_insufficient`, because #228 observed that an outcome association over the retained
rows still separates the candidates. The weaker claim must not be reported as the stronger
one.

## Purpose-built control fixtures

`benchmarks/evaluation/fixtures/<purpose>/` holds fixtures built for a specific
evaluation property rather than for a scientific instance. Each carries a
`manifest.yaml` recording a `fixture_version`, the generating script and seed, a sha256
per file, the permitted columns and claim per context, and the notes that keep the
fixture honest — including, for the censored control, the declared irreducible spread the
certificate compares against.

Paths are purpose-based and carry no version (#235); versions and checksums live in the
manifest. `scripts/generate_control_fixtures.py --check` regenerates and asserts
byte-identical output. `scripts/execution_plan.py` registers these fixtures through their
manifests, so a change to a fixture's recorded version, seed or checksum invalidates
#224's frozen-input lock exactly as a change to the fixture bytes does.

These fixtures are arithmetic, not process models, and each manifest says so. Their
purpose is to make an evaluation property checkable by hand.

## Running it

```sh
python scripts/validate_evaluation_contract.py
python scripts/generate_portfolio_pin.py --check
python scripts/run_template_pilot.py
python -m unittest tests.test_evaluation_contract
```

The pilot executes nine evaluation contexts across eight instances and four objectives
through four template implementations. Reuse by configuration alone is demonstrated
twice: SQI-0008, SQI-0009 and SQI-0013 share `linear-forecast`, and SQI-0001, SQI-0002
and SQI-0003 share `run-profile-summary` with different statistics and columns. It
reuses the existing fixtures in `synthetic/generated/` and generates no data, so it
adds no corpus content and is not the production generation that belongs to #30 and
#205–#210. The general runner is #33.

## Unresolved decisions

1. **Interval-valued outputs are specified but unexercised.** The acceptance schema
   requires an `interval_discipline` for `interval_covers_reference`, so a trivially
   wide interval cannot pass. No executed binding uses it yet. To be demonstrated with
   #33 and #204: an interval-valued binding needs a fixture with genuine sampling
   variation, which the current deterministic fixtures do not provide.
2. **The identifiability test is precision-relative.** Comparing an in-sample residual
   against a declared precision detects one route to non-identifiability. A general
   treatment, covering confounding and weak identification, is not in this revision.
3. **Independent-reference demonstrations are unexercised.** The schema requires a
   statement of how a second implementation was kept separate, but every shipped
   reference is analytic or held-back. To be demonstrated with #33 and #204, which
   between them own the runner and the limited independent fixtures; whether distinct
   authorship is tracked procedurally or merely asserted is unresolved, and a reference
   written by the same author as the method is weak evidence of independence whatever
   the manifest records.
4. **Intervention and RCA walkthroughs are still protocol-only.** Four objectives are
   now executable from existing M3 fixtures — forecasting, characterization, comparison
   and association — across nine evaluation contexts and eight instances. What remains
   needs an explicit intervention representation with recorded assignment covariates:
   `two-arm-mean-contrast` stays protocol-only, and the remaining walkthroughs should be
   completed against #204's limited fixtures rather than by starting production
   generation under #210.
5. **Approval requires affirmative review.** `status: approved` is permitted only when
   every binding carries a recorded human review whose decision is affirmatively `fit`
   or `fit_with_reservations` — not merely the absence of a negative, so a future
   decision value cannot be approved by default. No binding carries a review yet, so
   the contract cannot be approved today. Whether review is per binding or per family
   is unresolved.

8. **Process isolation.** The isolation above is in-memory only. Running untrusted
   methods under filesystem and process restriction is #33's decision and must be
   settled before any externally contributed method is executed.

9. **Scorer rejection is untested on data.** No M3 fixture combines a held-out split
   with measurement noise, so `scorer_rejected` is covered only by a direct unit test
   of the scorer. #33 should exercise it on a noisy fixture.
6. **Metric vocabulary.** Metric names are free text with a declared direction. Whether
   a controlled vocabulary is needed is deferred until #33 has more templates.
7. **Corpus-local identifiers.** Reference, binding and template ids are local to this
   contract and carry no dependency on the future #34 information-element registry. A
   test asserts no registry identifiers appear. How the two are related, if at all, is
   #34's decision.

## Scope boundaries observed

V1 remains synthetic-only. MIAYBE requirement derivation stays independent; no field
mapping, information-element identifier or ablation result appears here. Computational
validation remains distinct from human scientific approval: every check in this
workstream is structural or numerical, and none of it constitutes scientific approval
of a question, a template or a reference.
