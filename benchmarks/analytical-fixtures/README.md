# Analytical fixtures for information sufficiency

[#35](https://github.com/lewiscelllabs/bioprocess-sq/issues/35) specifies seven small,
deterministic controls for the [M4 acceptance gate](https://github.com/lewiscelllabs/bioprocess-sq/issues/257).
The SQI anchors belong to the [frozen portfolio](../evaluation/portfolio-pin.json).
They identify where a mechanism matters. The fixture evidence verifies **zero catalog
SQIs** and covers **zero qualified corpus alternatives**. Each fixture simplifies the
anchor's design, endpoint, or evidence standard.

| Fixture | SQI anchors | Mechanism checked and scope |
| --- | --- | --- |
| A1 · Identity, experimental unit and time | SQI-0001, SQI-0054, SQI-0068 | A run and day select the peak's population and window. Comparison at matched times and association through lot linkage share these selection dependencies. The fixture computes the peak only. |
| A2 · Grouping and holdouts | SQI-0254, SQI-0187 | Family membership keeps related rows in one partition. Row-wise splitting is rejected before fitting even though the affine relation is exact. The transfer anchor represents the need to preserve product groups. |
| A3 · Assignment and adjustment | SQI-0099, SQI-0214 | Recorded randomization and either of two distinct pre-exposure adjustment routes recover the same finite target contrast in their stated designs. The crude observational contrast is biased. Removing within-stratum overlap blocks that route. |
| A4 · Information cutoff | SQI-0008 | A sample released at the origin is eligible. A sample drawn on time and released late, a future sample, an unknown release, and the target itself are rejected before forecasting. |
| A5 · Independent reference | SQI-0144 | A same-sample assay with independent signal and calibration separates two stipulated diagnoses. A copied signal, shared calibration, or missing source fails the evidence rule. |
| A6 · Direct and derived information | SQI-0115 | The direct count and an explicitly calibrated signal recover the same target. A signal without calibration has unspecified scale and offset. The imperfect proxy misses the exact target. |
| A7 · Constrained optimum | SQI-0011 | All replicates at a rate must meet the same three bounds. Either viability representation supports the maximum of 2. Losing both representations or any other common input leaves the optimum unresolved under the fixture rules. |

The anchors span the ten catalog objectives at mechanism level. The five dependency
classes in the fixture data cover identity/linkage, grouping/independence,
assignment/design, time/availability, and measurement/derivation. The source
inputs distinguish measured values such as VCD from contextual design facts such as
assignment and cutoff, provenance such as assay source and family membership, and
derived values such as calibrated VCD or viability reconstructed from its complement.
These are fixture-local names. Candidate registry IDs will come from #34.

## Replay

```sh
python scripts/check_analytical_fixtures.py
python scripts/check_analytical_fixtures.py --json
python -m unittest discover -s tests -p 'test_analytical_fixtures.py'
```

[Inputs](inputs.yaml) hold the fixed observations, analyst-side design assumptions and
route dependencies. A route's `requires` list is conjunctive. The named routes within
an archetype are alternatives for the same target only where their applicability
conditions hold. [References](references.yaml) hold the hand-derived answers and
expected control dispositions. The JSON replay emits observed values or reason codes,
the absolute numerical tolerance, runtime, and SHA-256 digests for the input and
method files. Keep it with the full Git commit for an immutable evidence citation.
The CLI exits unsuccessfully if a control disagrees with its expected value or disposition.

The fixture checks reuse the #33 worker for the profile, affine prediction, randomized
contrast, and constrained maximum. They reuse the qualification and execution split
checks for A2 and A4. Held-out endpoints, excluded columns and scoring criteria are
outside the worker bundle. The remaining arithmetic and provenance checks are
specific to these fixtures. Numerical tolerance addresses floating-point roundoff.
The tables are deterministic, so the replay makes no population uncertainty or
performance claim. In A3 the randomized route checks the point contrast only.
In A5 independence is stipulated by design and enforced through the declared lineage.
In A6 calibration provenance and validity are supplied assumptions.

## A7 exact minimum

For the fixed seven rows, rate 3 can become the highest feasible rate if ammonia is
unobserved, rate 4 if both viability representations are unobserved, and rate 5 if
titer is unobserved. In each case the missing values can also retain their original
failures with identical retained inputs. With rate labels withheld, reassigning their
values can change the numerical maximum while preserving the observed outcome rows.
Thus the exact fixture answer needs rate, ammonia, titer, and one of the two
complementary viability representations. Those are the only two inclusion-minimal sets
over the five declared columns, both with cardinality four. The controls recover the
maximum through each set and check each member's removal with the other viability
representation held out. The known sets are an independent target for #36's exhaustive
search, which owns semantic masking and recomputation.

## Handoff status

The replay checks 33 named controls. The matched-assignment-block route in A3 and
alternate calibrated assay in A6 remain analytically proposed. Their applicability
conditions are recorded without assigning them a result. Synthetic fixture success
by itself supplies neither a #34 registry mapping nor a qualified corpus result.

The #36 harness can call the fixture checks with already-projected rows and the
public route and options. It owns alias and dependency closure and separate
reporting-field versus semantic intervention results. The fixture runner applies
only the explicit projections for its named controls. In A7 this means either
viability field can be withheld on its own, while semantic removal withholds both.

[Registry links and named sets](registry-links.yaml) bind the eleven anchors to
specific #34 elements. Each link identifies a mechanism represented by a fixture.
Unmapped registry requirements remain outside the fixture scope. Multiple fixture
inputs can map to the same registry slot while supplying different pieces of
information. For example, W and Z each instantiate the covariate slot in A3.
In A7 the three distinct endpoint quantities share a slot, and only viable and
nonviable percentages are interchangeable under the stated common-denominator rule.
Use the fixture-local inputs and equivalence declaration when applying masks.

Fixture set IDs are scoped by archetype. Resolve a tested set through its named
control in `references.yaml`, including any removed inputs and public options.
A listed route also supplies its conjunctive requirements from `inputs.yaml`.
`tested-sufficient` and `tested-insufficient` here refer to the named fixture control
under its fixed assumptions and tolerance. A3's adjustment routes assume the stated
graph and overlap, A6's signal route requires exact external calibration, and
A7's complement route requires the same sample and denominator. Proposed routes
carry no execution claim. The two additional #34 examples are case-scoped
registry proposals. Follow their requirements and dependencies in the pinned registry.

The #211 advisory execution provides an eligible reference-complete peak-VCD baseline
for A1's SQI-0001 anchor. The baseline matched all 12 run-level answers on the observed
daily grid, with a maximum absolute error of about 2.2 × 10⁻¹⁶ against a tolerance of
10⁻⁹. The delayed-metabolite and stressed-measurement views preserved the endpoint
evidence. The reduced-omics view was inapplicable. Across the seven merged #211 contexts, all eight applicable alternate
view combinations preserve required evidence. Thirteen combinations are inapplicable.
The other three eligible characterization baselines retain their endpoint observations.
The media interaction, lineage and quality contexts supply limited diagnostics.
The bulk-only lineage and delayed-only aggregation controls returned insufficient
evidence within those diagnostics. The merged handoff therefore supplies zero
eligible biological substitution tests for #35. The compact context inventory in
the crosswalk records each disposition. The execution and qualification records
retain their original advisory scientific scope.

The merged #36 shared harness replayed all 33 fixture controls. Its
`analytical.*.named_sets` confirms 12 tested-sufficient and 11 tested-insufficient
named sets within the fixture assumptions. Two fixture proposals and four
candidate registry pathways remain analytically proposed. The fixture results
represent mechanisms for 11 anchors and verify zero catalog SQIs. Use the
`modes` records for inclusion-minimal sets and minimum cardinalities in each
enumerated fixture universe. [Pinned shared-harness evidence](https://github.com/lewiscelllabs/bioprocess-sq/blob/387c0e5b9e6ce055f72cd699ae778194caf18be5/benchmarks/ablation/results.json)

In the four eligible corpus contexts, the fixed method abstained after removal
of the required measurement. This measures the response of the frozen method
under the intervention. Biological substitutions and recovery by recomputation
remain unresolved because the frozen contexts lack qualified replacement
measurements. The three limited contexts retain their diagnostic scope.
[Shared-harness protocol](../../docs/information-ablation.md)

Replay the crosswalk checks with:

```sh
python -m unittest discover -s tests -p test_analytical_registry_links.py
```

See the pinned [M3.2 execution
summary](https://github.com/lewiscelllabs/bioprocess-sq/blob/eeca865001101d9a2f61630dffe5a4b76d60eb59/benchmarks/synthetic/execution/summary.json)
for the corpus baseline and view dispositions.
