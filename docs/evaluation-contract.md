# Joint evaluation and reference contract

Interface revision **0.2.0**, status **provisional-design**. Delivered for #49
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

Directory placement does not establish isolation. A file under `analyst/` can still
name an oracle record, and a method handed a configuration dictionary can still read a
threshold out of it. Three things enforce the separation instead:

1. **The method's signature.** `linear_forecast(bundle)` takes an `AnalystBundle` and
   nothing else. There is no parameter through which a reference, a threshold or a
   withheld value could arrive. The bundle's `test_features()` returns test rows with
   the target column removed; the runner keeps the withheld targets.
2. **Input zones.** Every template input declares a zone. `split_column`, `baseline`
   and `identifiability_precision` are runner-zone, so a method cannot tune to the
   acceptance criterion. The runner refuses to build a bundle if a runner-zone input
   would reach a bundle field.
3. **A whitelist on the way out.** The public projection names the fields that may
   leave the oracle zone. A field added to the manifest is withheld by default.

The division of labour follows from this. The method fits, predicts and reports its own
in-sample residual as a diagnostic. The runner holds the precision requirement and
decides between a point answer and an insufficient-evidence outcome. The method is
never told what would count as passing.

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

## Deliberately non-identifiable cases

A reference may be marked `deliberately_non_identifiable`. Such a case must expect
`insufficient_evidence`, must not claim supported identifiability, and must bind a
template that can express the outcome. This is the exception to the property
requirement above: the missing property is the point of the case.

The shipped example is `BIND-0008-censored-origin`. It is the same instance, SQI-0008,
with only day-0 lactate permitted at the forecast origin. In the fixture a run's day-0
level and its accumulation rate vary independently, so two runs sharing a day-0 value
have different day-5 values and the target is not a function of the permitted
observation. The correct answer is that the evidence is insufficient.

The detection has a real limit, recorded in the reference's own `limitations`: it
identifies non-identifiability *at the precision the acceptance criterion demands*, by
comparing the method's in-sample residual against that precision. A weaker question —
an interval, or a population mean — could still be identifiable from day 0 alone. This
case tests one route to non-identifiability and does not test recognition of
confounding, which the `interface-v0` stub covers instead.

## Multiple evaluation contexts per SQI

A binding carries a `context` id, unique within an instance. SQI-0008 has two:
`primary` and `censored-origin`. Coverage counts distinct SQs and SQIs and reports
contexts separately, so additional contexts cannot inflate the denominator. The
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

Nothing in this workstream is wired into the Pages build. `benchmarks/datasets.yaml`
drives the benchmark index by explicit manifest rather than by directory scan, so no
new artifact is swept into a published projection by being added to the tree. Keeping
that property is a constraint on #213, not an accident.

## Running it

```sh
python scripts/validate_evaluation_contract.py
python scripts/generate_portfolio_pin.py --check
python scripts/run_template_pilot.py
python -m unittest tests.test_evaluation_contract
```

The pilot executes four evaluation contexts across three instances through one template
implementation, configuration only. It reuses the existing fixtures in
`synthetic/generated/` and generates no data, so it adds no corpus content and is not
the production generation that belongs to #30 and #205–#210. The general runner is #33.

## Unresolved decisions

1. **Interval-valued outputs are specified but unexercised.** The acceptance schema
   requires an `interval_discipline` for `interval_covers_reference`, so a trivially
   wide interval cannot pass. No executed binding uses it yet. #33 should exercise it
   before the contract is approved.
2. **The identifiability test is precision-relative.** Comparing an in-sample residual
   against a declared precision detects one route to non-identifiability. A general
   treatment, covering confounding and weak identification, is not in this revision.
3. **Separate-implementation references are unexercised.** The schema requires a
   statement of how a second implementation was kept separate, but every shipped
   reference is analytic or held-back. Whether distinct authorship is tracked
   procedurally or only asserted is unresolved.
4. **`two-arm-mean-contrast` is protocol-only here.** The executable comparison and RCA
   cases #203's manual checkpoint asks for need the mechanism-bearing generators from
   #202 and #210. The walkthrough is therefore partial: forecasting is executable now,
   characterization and intervention are not.
5. **Approval transition.** `status: approved` is now permitted but conditional on a
   recorded human review of every binding, replacing #212's unconditional rejection. No
   binding carries a review yet, so the contract cannot be approved today. Whether
   review is per binding or per family is unresolved.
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
