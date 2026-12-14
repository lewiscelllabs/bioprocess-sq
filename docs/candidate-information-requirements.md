# Candidate scientific information requirements

[#34](https://github.com/lewiscelllabs/bioprocess-sq/issues/34) derives candidate roles for all **221 questions, 286 instances, 286 evaluations and 52 patterns** in the frozen catalog. Each of the 286 SQIs has a provisional candidate set and records unresolved binding or applicability. The versioned registry is derived and carries no catalog or standard authority. Human review remains pending. The catalog and pair-review files match the [#210 catalog pin](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe) byte for byte.

- [Candidate registry, JSON](../review/requirements/registry.json) and [derived export schema](../review/requirements/registry.schema.json)
- [Browse all SQIs by catalog ID](../review/requirements/instance-index.md)
- [Element definitions](../review/requirements/elements.tsv) and [52 template critiques](../review/requirements/templates.tsv)
- [40 direct SQI derivations](../review/requirements/audit.tsv) and [comparison checkpoints](../review/requirements/audit-comparison.tsv)
- [Candidate field participation, TSV](../review/requirements/candidate-field-support.tsv)

## Derivation

Start with the SQ signature and its evidence standard, then use the SQI to identify the scenario and experimental unit. Use EVAL intent to determine the eligible population, observable outcome, analysis and split or follow-up constraints. Reason backward from the answer to the observations, context, joins and transformations it would take to produce it. Review each pattern for counterexamples, such as sampling an event after its real onset, comparing unpaired measurements, using a post-origin assay, or treating an observational contrast as causal. The starting skeletons and critic objections are in the templates table. Rules instantiate design-specific candidates and point to the triggering SQ/SQI/EVAL fields. Case-level refinements resolve known errors or record an open scientific issue.

This derivation used the frozen SQ, SQI, EVAL and pattern records. The pair-review file is pinned for review provenance. MIAYBE, TERROIR, runner columns, synthetic datasets, hidden answers and #210 design-limit notes were outside the derivation input. The registry contains roles that can be reused across instances. A generic role such as `endpoint-observation` resolves to different quantities across SQIs and therefore cannot be counted as a single reporting field. `unbound_canonical_signature` identifies nulls in the canonical record only. Scenario and evaluation prose may clarify some of those values.

## Direct re-derivation and comparison

The separate direct pass derived each answer pathway from its SQ/SQI/EVAL intent before the templates were drafted. It selected four SQIs per objective using SHA-256 order of `issue-34-v1/<SQI ID>`. Each objective contributed one legacy executable fixture when available. Selection then favored distinct patterns within the objective, with additional distinct SQs used when an objective had fewer than four patterns. The direct derivation and the template work used the same agent. Adjudication is pending.

| Selected agreement measure | Draft batch | After critique and refinement |
| --- | ---: | ---: |
| SQIs with every recorded checkpoint represented | 29 / 40 | 40 / 40 |
| Individual role checkpoints represented | 153 / 166 | 166 / 166 |

The draft metric uses the skeletons, conditional rules and explicit alternatives before the pattern and case refinements. Scoring checks presence in core roles, indicated conditional roles or a relevant alternative route. It does not score the exact set, applicability, feasibility or performance. The sample informed these corrections, so the revised result is an in-sample check. Equal weighting by objective, preference for different patterns and enrichment for fixtures make a population confidence interval inappropriate. False-positive candidate associations were not estimated. Cases may have remaining uncertainty even when all recorded roles are present.

The critique found that generic roles hid actual needs for release clocks, independent assays, shared condition identifiers, and balance quantities. It also found a false implication in the draft state-estimation template. Deterministic retention from paired compartment concentrations requires sampling alignment and a valid denominator. Learned soft sensing needs a decision landmark and independent held-out reference data. Generic EVAL boilerplate about scoring a deterministic answer against a separate calculation must never trigger reference-assay or holdout requirements.

## Worked cases

| SQI | Candidate answer pathway | Open scope |
| --- | --- | --- |
| [SQI-0264](https://lewiscelllabs.github.io/bioprocess-sq/#SQI-0264) | Characterize a lactate exchange reversal from synchronized assays, liquid inventory and transfer records, plus a sustained-sign criterion and uncertainty. | A concentration slope can disagree with exchange across a volume-changing feed. Preserve an unresolved crossing when the data cannot localize it. |
| [SQI-0008](https://lewiscelllabs.github.io/bioprocess-sq/#SQI-0008) | Forecast from day-0 and day-3 inputs available at the origin. Day-5 outcomes are reference-only, and evaluation separates whole runs and includes persistence. | Sampling time may differ from analyst availability. Equating them requires evidence about the assay turnaround. |
| [SQI-0224](https://lewiscelllabs.github.io/bioprocess-sq/#SQI-0224) | Rank formulations using titer and joint viability/aggregation eligibility with linked same-run outcomes and preparation-block confirmation. | Marginal rates cannot establish joint pass probability. Independent confirmation and precision at the decision floor require evidence. |
| [SQI-0234](https://lewiscelllabs.github.io/bioprocess-sq/#SQI-0234) | Evaluate competing explanations for early lag using chronology, independent cell counts and adjudicated corrective or repeat evidence. | Available observations may fail to separate causes. Adjudication is held out from the ranker. |
| [SQI-0043](https://lewiscelllabs.github.io/bioprocess-sq/#SQI-0043) | Compare qP across clones using a method-qualified derived value or calculating product mass change per viable-cell exposure over the same run interval. | Validate common volume, window and source-lineage conventions before considering the paths interchangeable. |

## Downstream interface

The top-level `version` versions the derived interface. `input_pin` pins input bytes and `source_sha256` pins the derivation inputs. Cite the registry's full Git commit SHA and file SHA-256 in a tested evidence record. Do not use the candidate ID alone to identify a tested quantity, scope or route.

| Consumer | Join and interpretation |
| --- | --- |
| [#35](https://github.com/lewiscelllabs/bioprocess-sq/issues/35) | Join on `sqi_id` via the keys of `instances`. Start with `core`, apply case-level `refinement.add` and `refinement.remove`, then resolve `conditions` using the actual scenario. A condition flagged `indicated` has a textual cue; `unknown` needs adjudication. Absence of a cue is not evidence that a condition is false. The case-level `refinement.conditional` entries have prose conditions. Each route in `alternatives.routes` is an OR option with an AND of `requires` and its route-scoped `dependencies`. Case-qualified route identity is `(sqi_id, route.id)`. |
| [#36](https://github.com/lewiscelllabs/bioprocess-sq/issues/36) | Join the element ID to `elements` for its definition, origin, granularity and burden kind. Bind it to concrete benchmark variables and all relevant aliases or reconstruction routes before masking. This export contains no benchmark bindings or per-field masking instructions. Keep experimental generation, reporting, linkage, computation and external acquisition burdens separate. |
| [#98](https://github.com/lewiscelllabs/bioprocess-sq/issues/98) | Use `canonical_index` or `sq_id` to count each SQ once and preserve the 221/286 denominators. The support TSV includes 16 field-scale candidates only. `core_sq` and `conditional_or_alternative_sq` are overlapping participation counts. Candidate incidence is distinct from tested support. Compute complete-set portfolio coverage only after resolving applicability and dependencies and crediting an admissible complete route under declared baseline observations and evidence strata. Report verified-only sensitivity using tested sets from #35/#36. |

`analytically-derived` is the sole per-SQI evidence label in this revision. `computationally-verified`, `synthetic-ablation-supported` and `mechanism-represented` are reserved for scoped evidence joins. Mechanism representation is inferential. Passing registry validation or legacy fixture tests does not upgrade any information requirement. There are no tested minima, sufficiency claims, estimated reporting costs or MIAYBE mappings in this handoff.

## Reproduce

From a checkout containing this change and the pinned catalog bytes, run the following commands.

```sh
python scripts/generate_requirement_registry.py --output /tmp/requirement-registry
python -m unittest discover -s tests -p test_requirement_registry.py
```

The generator checks the frozen input hashes, counts, references, alternative-route dependencies and audit membership. It writes `registry.json`, `instance-index.md` and `candidate-field-support.tsv`. Run with `--output review/requirements` to refresh the tracked outputs. If the catalog has moved, use the original PR revision for this version or explicitly revise the input pin and reassess the derived registry.
