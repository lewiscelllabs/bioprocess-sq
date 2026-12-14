# Synthetic clone genetics and passage

[#207](https://github.com/lewiscelllabs/bioprocess-sq/issues/207) implements the LINEAGE core in the [accepted #55 v0.6.0 design](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The generated records use the [shared entity dictionary](../benchmarks/synthetic/entity-design/dictionary.yaml). The [mechanism design](corpus-biological-mechanisms.md) motivates the dosage saturation and shared-founder effects. Parameters are illustrative.

## Run the study and inspect the plots

From the repository root with the dependencies in `requirements.txt` installed:

```sh
python scripts/generate_lineage.py --profile fixture --output /tmp/lineage-fixture
python scripts/generate_lineage.py --profile expanded --output /tmp/lineage-expanded
python scripts/generate_catalog_explorer.py --lexical-only --lineage-preview --output /tmp/lineage-explorer.html
python -m unittest discover -s tests -p 'test_lineage_genetics.py'
```

Open the generated Explorer at `#benchmark-lineage`. Four plots show bulk copy number, low-dosage genotype fraction, relative expression capacity and specific productivity across six passages in four sibling clones. Each point averages two nested vessel measurements. The panel uses one founder from a separate showcase seed. It is available in explicit offline inspection builds. The generated study remains local pending #210 assembly.

![Offline Benchmark Explorer plots of dosage, genotype composition, expression and productivity for four sibling clones.](images/lineage-explorer.png)

In this showcase, clone 1's mean measured dosage stays near two copies per cell. Its low-dosage genotype rises from 6.6% to 49.6% and measured qP falls from 0.256 to 0.161 pg/cell/h from passage 1 to 30. Clone 3 is the stationary mixture comparison. Its measured qP moves from 0.324 to 0.305 pg/cell/h.

| Profile | Founders | Clones | Passage nodes | Vessel runs |
| --- | ---: | ---: | ---: | ---: |
| Fixture | 9 | 36 | 216 | 432 |
| Expanded | 30 | 120 | 720 | 2,160 |

The [configuration](../benchmarks/synthetic/lineage/config.yaml) controls seed, sampling, measurement noise, retention and profile size. The manifest records the design pin, full checkout SHA, source digests, exact configuration checksum and generated artifact checksums. A checkout SHA and source digests together identify the generation inputs for worktrees with edits. Namespace-specific draws keep clone variation, assay noise and reference sampling independent of traversal order. Reproduce in the Python environment used for the PR tests when comparing exact bytes.

## Founder, clone and passage biology

Two synthetic host backgrounds and two abstract construct revisions describe one surrogate product. Sibling clones share founder expression and growth effects and have additional clone-level variation. Copy dosage and an independently sampled expression-efficiency component both contribute to capacity. Each founder has four clone regimes assigned to opaque slots by a seeded permutation.

| Regime | Change with passage | Expected reference behavior |
| --- | --- | --- |
| Stable homogeneous | A single state persists | Flat genotype, copy number and qP |
| Dosage loss | Two-copy-lower state increases | Falling average dosage and qP |
| Stable mixture | Ancestral two-copy and equal zero- and four-copy fractions persist | Stable heterogeneity, bulk dosage and qP |
| Masked mixture | The zero- and four-copy fractions replace the two-copy state symmetrically | Bulk mean remains two copies per cell, while composition and qP change |

Genotype counts represent predefined abstract categories in a synthetic assay. Each category contains an integer dosage at a given clone. The population mean can be fractional. Per-cell response uses `copies / (K + copies)`, averaged over the mixture and multiplied by expression efficiency. Averaging saturating responses makes the two-copy state more productive than a zero-/four-copy mixture with the same bulk dosage. The analytical reference applies a fixed standardization factor of 0.5 pg/cell/h to capacity. This scale cancels in the relative loss label. Vessel qP comes from the [merged #205 simulator](https://github.com/lewiscelllabs/bioprocess-sq/commit/6299c7774c1c3e9e72347ea16ae7940bcf26b9a8) with its design ceiling, vessel variation, nutrient stress and subsequent measurement noise.

### Scientific scope of the coupled fixture

Each vessel starts with the design's 1 L inventory and follows #205's early bolus schedule with non-destructive observations through the accepted 72 h endpoint. The core draws vessel kinetic effects at log SD 0.06. The 432-vessel fixture reached 60.3–63.2% viability at 72 h under severe glucose limitation. Use it for controlled comparisons of passage trajectories under this synthetic stress regime. Healthy production, process optimization and extrapolation to sustained fed-batch cultures fall outside its applicability. The [#250 review](https://github.com/lewiscelllabs/bioprocess-sq/pull/250#issuecomment-7689219515) measured 33.3–38.3% viability for the separate 120 h core fixture with withdrawals. Physiological calibration remains with #229.

The serial bank model assumes constant fractional retention per passage after the first observation. Each observed passage belongs to one serial branch of one clone. Repeated vessels and cell counts are nested observations. Clones are the design units within shared founder blocks. Inference that generalizes to new founders needs the founder as the independent grouping unit.

## Interfaces for #205, #208, #209 and #210

Generation code runs from the repository root via the commands above. Other generators using the repository's script imports can use `generate_lineage.build` and `lineage_genetics`.

| Consumer | Interface |
| --- | --- |
| #205 core | Resolve a run's `lineage` in `states` and pass `core_callback(state)` as `simulate(..., coupling=...)`. The adapter uses `Coupling(growth_scale=..., qp_scale=...)` from [#205's interface 0.1.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/638d07eb79ab64e0a397e04b2a6b49c030e4c94e/docs/core-culture.md). The caller owns initial inventory, events and rates. The inoculum state stays fixed for a vessel. |
| #208 molecular modalities | Use `states[run["lineage"]]` for `expression_capacity`, `mean_copies` or the typed genotype components during generation. Link measured molecular rows through run → sample → aliquot → assay and use each assay's release time. |
| #209 quality and RCA | Join founder, clone and passage through run and lineage keys. Combine lineage with #205's realized process and harvest history. The lineage layer supplies context and clean capacity, with no direct construct-to-CQA effect. |
| #210 assembly | `build(config, profile)` returns analyst tables, controlled states keyed by lineage, controlled partitions keyed by run, and controlled references keyed by clone. Preserve local identifiers within a single generation. Namespace identities if combining multiple generation seeds or study sources. Freeze and bind them through the shared corpus interface. |

The founder is the root `lineages` row at passage 0. Each clone points to its earliest passage node, and each later node points to the prior observed node. Both vessels drawn from an expansion use the same node. The study grain and run `unit` carry clone identity, and `block` and `bank` identify the founder. The passage clock counts serial progression. Sample and availability times use elapsed hours from each vessel's inoculation.

The regression test replays both endpoint passages with common random numbers within each clone. All 36 harvest mass ratios reproduce the standardized capacity ratios to 12 decimal places. This is a mathematical consistency check under shared model assumptions. The study itself uses independent vessel draws. This generator consumes the core simulation API directly and leaves the core reference manifest to #210.

| Assay | Sample (h) | Available (h) | Quantity |
| --- | ---: | ---: | --- |
| Bulk dosage | 0 | 4 | Copies per cell, multiplicative assay noise |
| Genotype | 0 | 6 | Counts and denominator, finite categorical sample |
| Expression capacity | 24 | 36 | Relative measurement, multiplicative assay noise |
| Viable-cell density and viability | 72 | 72 | cell/L with multiplicative noise and idealized viable fraction, characterization only |
| Specific productivity | 72 | 96 | pg/cell/h, multiplicative assay noise |

## Reference and split checks

The full analyst characterization view resolves all measured rows. For prediction, select only eligible whole-group partitions and use `screen_measurements(analyst, clone_ids, origin_hour)` to retrieve released early measurements. This projection allowlists genotype, dosage, expression and productivity fields. Apply each SQI’s narrower feature restrictions during assembly. Keep late observations and reference files outside the prediction input. Use the whole-founder split for unseen founders. The separate whole-clone split allows sibling clones across partitions and estimates performance when related founders are represented in training. Each keeps a clone's entire passage series and nested vessels together. Clone/founder keys are for blocking and joins. Exclude raw IDs, slots, configuration and seeds from fitted predictors.

The generation path advances fractions recursively between passage observations. A separately written analytical route starts from the predeclared plan and computes each passage directly from the elapsed passage count. It also generates a separate high-depth categorical sample with a separate seed namespace and marginal 95% Wilson intervals. This checks reference values without reading simulated trajectories, noisy analyst rows or predictor outputs. Both routes share the declared biological model. The verification draw assumes error-free genotype classification. Its random sampling is independent, but it uses the same model probabilities and provides no external corroboration. Its intervals describe count uncertainty for one fraction at one passage. Exact simulator changes have no sampling error conditional on the plan. The 20% standardized qP-loss target compares first and final passage, with pg/cell/h convertible to pg/cell/day by multiplying by 24.

The analytical checks support correctness conditional on the planted plan. The reference code is computationally independent of evaluated methods. Identifiability depends on the permitted view. The stable-mixture and masked-mixture regimes have identical clean bulk dosage curves. Bulk measurements alone have the same measurement distribution in the two regimes. The observed genotype-count route can distinguish the trajectories with finite precision. The statement applies to bulk dosage alone. Early qP or genotype data, process covariates, or administrative keys change the information available to an analysis.

## SQI coverage and maintainer checkpoint

The [coverage table](../benchmarks/synthetic/lineage/sqi-coverage.csv) resolves all 20 frozen LINEAGE assignments to their SQI and EVAL IDs. It records one demonstrated synthetic context, seven partial contexts and twelve deferred contexts. The catalog and execution denominator remain pinned. No EVAL readiness or qualification is inferred from generation.

Inspect the clone-to-bank joins and the four plots for the same showcase. Compare the two mixture clones' bulk, composition and productivity traces. In the generated fixture, follow a masked-mixture clone through the controlled reference and compare its analytical changes with the independent count estimates and intervals. Verify grouped partitions using the tests before passing the cohort to #210. Maintainer inspection remains open for the PR.

This tranche has no locus or sequence resolution, genetic intervention/sham experiment, independent seed-train arm, production-titer trajectory or fitted prediction/comparator. Physical assay error, state-specific expression distributions, calibrated population dynamics and real genotype calls remain future work. #205 supplies culture dynamics, #208 supplies molecular assays and #209 supplies quality outcomes. Qualification and execution remain in M3.2. Broader biological calibration remains in V2M3.
