# V1 masking and recovery

[#36](https://github.com/lewiscelllabs/bioprocess-sq/issues/36) owns the shared mask and replays the [#35 analytical fixtures](../benchmarks/analytical-fixtures/README.md) and eligible contexts from [#199 and #211](frozen-v1-execution.md). The versioned [protocol](../benchmarks/analytical-fixtures/ablation.yaml) binds the original fixture columns to declared routes and withdrawal rules. The [aggregate](../benchmarks/ablation/results.json) gives the immutable input revisions, method digests, outcomes, and coverage for [#98](https://github.com/lewiscelllabs/bioprocess-sq/issues/98) and [#257](https://github.com/lewiscelllabs/bioprocess-sq/issues/257).

## Protocol and acceptance

- Freeze the original fixture rows, methods, assumptions, and independent references. Keep the #210 bundle, the #199 dispositions, the #211 outcomes, and the #34 registry pinned. Read the named sets and scope declarations from the exact [PR #262 revision](https://github.com/lewiscelllabs/bioprocess-sq/blob/e4ea5b8b5b4a158535c3fd0c21368fbb9058f073/benchmarks/analytical-fixtures/registry-links.yaml). Treat its SQI links as provisional mechanism anchors.
- For a reporting-field withdrawal, remove the selected field and any dependent fields that lose required inputs. For a semantic withdrawal, also close the cut over declared aliases and disallowed reconstruction or proxy routes. A7 viability is one semantic quantity with two field representations. A6 density withdrawal cuts the direct count, calibrated signal and imperfect proxy. A4 rejects late and future predictors, including the delayed and future response copies. The A4 training response, release checks and frozen grouping remain subject to the existing worker contract.
- Enumerate every subset in both fixture universes, including the empty and complete sets. The universe is the fixture's column list or the declared semantic groups over that list. Fixed evidence, such as cutoff rules, the independent measurement requirement, and the A7 constraint bounds, stays in force throughout. Scope the method input to the selected route. Score using the original exact or tolerance-based references after the method returns.
- Record the originally selected route and recovery allowing the declared alternative routes. With a viable forecast route, the existing method refits on permitted training rows using the frozen split. The comparison holds model form and fitting procedure fixed. A wrong value, missing prerequisite or abstention is evidence about the evaluated route. A7 supplies independent counterexamples showing why each constraint is needed for its finite decision. Other fixture failures leave intrinsic identifiability open.
- Enumerate inclusion-minimal sets and report the least cardinality separately. A6, for example, has inclusion-minimal sets of two and four fields, with only the two-field set attaining the global minimum over that fixture's reporting universe. The two equally small A7 reporting sets agree with the independently specified optimum. These are exact cardinalities within the enumerated universe and declared routes. A burden analysis needs separate acquisition and reporting cost assumptions.

## Corpus interventions

The four advisory-eligible characterization contexts use their frozen reference-complete measurements, original run memberships, linkage, sample and release clocks, and acceptance tolerances. Replay each baseline and compare all aggregate metrics to #211. Mask the bound endpoint observations through the existing corpus view operator. Audit the design and frozen derivation registers for equivalent representations and reconstruction inputs. The existing method receives only the deliberately projected observations and required linkage. Runner truth, broader tables, partition membership for unrelated tasks, and generator internals stay with the operator. The preserved experimental population and reference are digest-pinned.

| SQI | Measurement withdrawn | Scope |
| --- | --- | --- |
| SQI-0001 | Observed VCD | Maximum on the existing daily grid |
| SQI-0002 | Observed harvest titer | Day-five matched harvest concentration. Product mass is checked as a candidate reconstruction input and excluded from the method projection. |
| SQI-0003 | Observed harvest viability | Day-five matched harvest viability |
| SQI-0017 | Observed VCD | Integration over the existing daily grid |

Each baseline matches 12/12 runs. The fixed method abstains under each withdrawal. A recomputed route and reporting-field substitution remain unresolved for all four because the frozen contexts supply no qualified alternative measurement. The eight applicable #211 availability comparisons retain required observations. Thirteen other context/view combinations are inapplicable. Both groups retain their original availability labels.

The three limited contexts remain diagnostic evidence. SQI-0285 lacks a frozen confirmatory margin. SQI-0270 and SQI-0243 carry forward the existing bulk-only and delayed-only insufficient-evidence controls. Broadening these cases would require a new binding or a new evidence standard. Grouped holdout is evaluated by the A2 analytical fixture.

The full denominator is 221 canonical SQs and 286 SQI/EVAL pairs, including 276 pending and three unsupported. Seven contexts have dispositions, four enter the new corpus experiment, and three retain limited diagnostics. The seven fixture archetypes anchor 11 instances and establish zero new catalog SQI verifications. The three V1 synthetic evidence sources remain advisory. The fixed finite populations give exact replay counts, with no sampling interval or claim about other populations. The original #211 uncertainty remains available for the limited diagnostics.

## Replay and figure inputs

Fetch [PR #262](https://github.com/lewiscelllabs/bioprocess-sq/pull/262) if its pinned commit is missing. The corpus replay requires the exact existing local #210 freeze. Follow the [independent handoff](corpus-assembly.md#independent-handoff-for-199-and-211) to recover it from the pinned generator checkout.

```sh
git fetch origin refs/pull/262/head
python scripts/run_information_ablation.py --fixtures-only
python scripts/run_information_ablation.py --fixtures-only --include-subsets
python scripts/run_information_ablation.py --bundle /path/to/bundle --check
python scripts/run_information_ablation.py --bundle /path/to/bundle --include-subsets
```

`analytical.*.named_sets` records tested and proposed #35 pathways. `analytical.*.modes` provides cardinality, inclusion-minimal sets, sets attaining the global minimum, the intersection of passing subsets, and a digest of the complete subset results. Use `--include-subsets` to inspect failures and fixed-versus-alternative route results. `analytical.*.field_burden_categories` gives fixture-local measurement, context and linkage classes. `biological.contexts` joins each case to its canonical SQ, SQI, EVAL and frozen context. Figure inputs carry mechanism and observed corpus evidence labels. Use the #34 registry for candidate population counts and #98 for field mapping, weights and portfolio aggregation.
