# Linked bulk omics development fixture

[#208](https://github.com/lewiscelllabs/bioprocess-sq/issues/208) follows the [accepted #55 design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The standalone and integrated profiles exercise the same shared OMICS study and #201 entity vocabulary.

## Reproduce and inspect

Run from the repository root in a full checkout. The measured environment used Linux, Python 3.12.16 and NumPy 2.3.5. Each output path must be new.

```sh
python -m pip install -r requirements.txt
python scripts/generate_linked_omics.py --profile fixture --output /tmp/linked-omics-fixture
python scripts/generate_linked_omics.py --profile scale --output /tmp/linked-omics-scale
python -m unittest discover -s tests -p test_linked_omics.py
python scripts/generate_catalog_explorer.py --lexical-only --linked-omics-preview --output /tmp/linked-omics-explorer/index.html
```

Open Benchmark Explorer and expand **Linked omics development fixture**. Inspect the arm trajectories, the matrix counts by measurement state, and the paired correlations. The [checked preview](../benchmarks/synthetic/linked-omics/explorer-summary.json) is generated from seed 208. It contains training-campaign aggregates only. The local opt-in is separate from published and hosted builds. There are no preview links to underlying tables, holdouts, or reference files. The offline section leaves the catalog's benchmark counts and qualification signals alone.

## Model and controls

- The fixture uses abstract synthetic features and a single abstract mammalian host. An assigned process-context shift starts after the first draw, with a matched sham and two independent vessels per founder. These are illustrative driver histories with synthetic harvest outcomes.
- Dose and expression efficiency set the starting RNA level via a saturating transform. At each draw, process stress and the extracellular glucose/lactate contrast provide shared pathway inputs. RNA relaxes toward the current draw's pathway target over the preceding sample interval. This right-endpoint approximation stays on the sample clock. Protein responds to earlier RNA and stress. It does not take a same-draw RNA readout as input, and the module does not feed measured assays back into the core.
- Bulk RNA is drawn from an overdispersed negative-binomial count law. The independent synthetic depth offset changes expected read count and supports count-over-offset summaries. The offset is a synthetic exposure factor, and arbitrary input counts will require their own normalization. The model uses centered batch variation and shared preparation offsets with feature-specific stochastic errors. Protein intensities and extracellular metabolite assays carry multiplicative noise and separate detection limits. The two known extracellular analytes are represented in mmol/L. Other metabolite features use relative abundance and carry no concentration or flux interpretation.
- Assays are paired through a shared sample and distinct preparations. Samples are nested within the vessel, and vessels are stratified by founder and campaign. Sampling is at hours 24, 48 and 72. Release lags are 2 hours for metabolites, 30 for RNA and 34 for proteins, including a fraction of scheduled protein assays released with a not-measured status. Forecast builders must apply the release clock when selecting predictors and keep whole campaigns, founders, clones and runs in one partition.
- The lag control changes an input for one draw. Its immediate RNA signal changes, protein changes at a later draw, and the prespecified null sentinels have zero pathway loading. Descriptive correlations pool repeated samples and use observed pairs. They yield no independent-sample p-values or causal estimates. Saturation, stress, censoring and count dispersion parameters are illustrative and uncalibrated.

To reproduce the core-linked cohort, use a separate checkout of the #205 revision. The offline `core` preview shows that run's training aggregates and names the process revision.

```sh
git fetch origin main
git worktree add --detach /tmp/core-culture-for-omics 6299c7774c1c3e9e72347ea16ae7940bcf26b9a8
(cd /tmp/core-culture-for-omics && python scripts/generate_core_culture.py --profile expanded --output /tmp/core-culture-input)
python scripts/generate_linked_omics.py --core-bundle /tmp/core-culture-input --output /tmp/linked-omics-core
python scripts/generate_catalog_explorer.py --lexical-only --linked-omics-preview core --output /tmp/linked-omics-explorer/core.html
```

The joint profile hands actual #207 genotype-mixture capacity to both #205 and the RNA observation model. Both upstream paths default to the repository checkout. While PR #254 is open, use the pinned [#207 revision](https://github.com/lewiscelllabs/bioprocess-sq/tree/3cce37dbc317d32512baafb31a7c8c558c25ffbb) together with the core checkout above.

```sh
git fetch origin codex/207-lineage-genetics
git worktree add --detach /tmp/lineage-for-omics 3cce37dbc317d32512baafb31a7c8c558c25ffbb
python scripts/generate_integrated_omics.py --core-checkout /tmp/core-culture-for-omics --lineage-checkout /tmp/lineage-for-omics --output /tmp/linked-omics-joint
python scripts/generate_catalog_explorer.py --lexical-only --linked-omics-preview joint --output /tmp/linked-omics-explorer/joint.html
```

The joint profile uses nine founders, 36 clones and 216 passage states from #207. Two new independent vessels per passage are assigned to early and late feed using an opaque seeded assignment. The original host, construct, founder, clone and passage identifiers are preserved. The 72-hour #207 vessels supply lineage identities and partition membership only. The OMICS study has its own vessel IDs, exposure histories and harvest outcomes. Actual #205 simulation transfers supply the corresponding harvest quantities. The bridge checks founder, clone and passage keys and inherits the #207 `founder_split` for every vessel. One OMICS campaign per founder keeps siblings and all passages together. The 432 assignments matched the source partitions across 144 training, 192 validation and 96 test vessels. The joint preview contains aggregates from the three training campaigns and identifies both upstream revisions. The training view has 398 complete molecular triplets. Its paired RNA/protein stress correlation is 0.5363, RNA stress and lactate correlate at 0.0572, and the RNA null sentinel and lactate correlate at 0.0103. The stronger fixture-only RNA–lactate association does not carry into the core/lineage run. Both previews show their own measured results.

## Scientific limits and reference checks

The [independent #205 review](https://github.com/lewiscelllabs/bioprocess-sq/pull/250#issuecomment-7689219515) identifies a starved terminal regime. The core runs to 120 hours using the design’s 72-hour glucose budget. The joint run samples molecular assays through hour 72. At harvest, viability ranges from 34.21% to 37.98% across 432 vessels. The core-only run spans 34.26% to 37.77%. Restrict interpretation to descriptive associations, assay availability and measurement controls in this glucose-limited simulation. Neither feed efficacy, causal mediation nor healthy fed-batch performance follows from these results. Repeated draws share vessels and related vessels share founders. The configured run variation is preserved. Schedule power belongs to #206 and broader calibration to #229.

The controlled harvest value comes from the pre-measurement model state. The mass/volume check uses the same harvest equations and common calibration, so it provides arithmetic consistency only. All 432 matched reports reconstructed within 1.39 × 10⁻¹⁷ g/L. The check rejects duplicate reports and mismatched samples and respects release times. It supplies no independent corroboration of the generating biology. No upstream reference manifest is promoted as independent evidence. The joint generator requests no #207 analytical references. Two runs at the pinned revisions yielded identical manifests covering 40 files in the same environment.

## Inputs, outputs and handoff

The input adapter `RunInput.from_core(...)` consumes a trajectory's sampling events, pre-withdrawal inventories, process knots, executed events and terminal harvest transfer. The shape is based on the [#205 published coupling contract](https://github.com/lewiscelllabs/bioprocess-sq/blob/6299c7774c1c3e9e72347ea16ae7940bcf26b9a8/docs/core-culture.md). It preserves event and run keys at joins. The standalone fixture remains a unit-test control. The core-linked profile ran with the executable [#205 revision](https://github.com/lewiscelllabs/bioprocess-sq/tree/6299c7774c1c3e9e72347ea16ae7940bcf26b9a8) across 96 independent vessels and four campaigns. It consumed the controlled pre-withdrawal inventories and matched core harvest transfers, checked the source file hashes, and retained all executed event IDs. This process-only compatibility profile uses campaign-local mock lineages. The mock lineage state drives molecular readouts and does not affect the already simulated #205 productivity trajectory. Feed events are carried by the adapter. The `LineageInput` boundary takes founder, clone and passage-lineage keys and aggregate copy number and expression efficiency. The standalone fixtures map each founder to a single clone and working passage. The joint runner passes the original #207 entity rows without changing clone, host or construct identity. The bridge verifies the consumed code and configurations against their source Git objects.

- `analyst/entities.json` holds the typed linkage tables. Read sample → aliquot → assay, and sample → executed event → vessel → arm, cohort and study. The assay batch and availability clock are retained. The compatibility dictionary's inline matrix table is empty on disk. The companion matrix index describes the equivalent sharded physical representation.
- `analyst/matrix-index.json` defines ordered feature axes, per-shard assay axes and state codes. Read each NPZ with `np.load(path, allow_pickle=False)`. The arrays are `values` (int32 or float32), `states` (uint8) and `limits` (float32). Cells with code 0 are observed. Code 1 carries a detection threshold and no observed value. Code 2 identifies not-measured cells in a scheduled assay. Treat the zeros stored in missing numeric slots as placeholders and use the state before reading the value or limit. The array payload is nine bytes per cell precompression.
- `analyst/rna-offsets.json` keys exposure offsets by RNA assay. `controlled/` contains split membership, clean model-held harvest truth and a pathway audit. The full local manifest hashes both zones. Give analysts only the permitted files and rows for a specific task. Joining the complete development output across zones would reveal held-out labels.
- The #201-derived register includes `PW-harvest-titer` and `PW-rna-as-secretion-proxy`. The titer reconstruction uses a linked fraction's separately reported product mass and recovered volume with a common calibration assumption. It read back 36 fixture reports with a maximum numerical difference of 5.55 × 10⁻¹⁷ g/L. The readback uses exported measurements and clocks in a separate code path. It confirms a matched-fraction identity and shares the synthetic harvest state with the concentration output. The assay and controller truths carry no independent external corroboration. RNA remains an imperfect proxy of untested sufficiency. The VCD routes are outside this molecular fixture.
- Provenance includes the accepted design SHA, generator, model and configuration content hashes, the random seed, the NumPy version and per-file hashes. Downstream calls should supply full #205 and #207 revision and input hashes in the provenance argument.

## SQI scope

[Coverage](../benchmarks/synthetic/linked-omics/coverage.csv) traces every OMICS assignment in the frozen design. Fourteen assignments have component evidence and ten remain unsupported. No row establishes full SQI execution or qualification. Future inputs include independent qP and harvest quality outcomes, matched alternate host and mode cohorts, additional lineage time points, serial forecasts with frozen cutoffs, and independently controlled mediation. No single-cell, cell tracking, glycosyltransferase-activity, isotope, off-gas, intracellular flux or sequence measurements are generated. Extracellular abundance alone cannot identify a flux decomposition.

## Resource check

[Measured profiles](../benchmarks/synthetic/linked-omics/resource-measurements.json) compare full-scale dimensions and measured values with each applicable [#201 cap](../benchmarks/synthetic/entity-design/budget.yaml). The joint profile exercises 432 vessels with nine molecular assays per vessel. The high-dimensional standalone profile exercises 240 vessels and 2,048 RNA features. The approved 2,000-run envelope and combined corpus remain an assembly-level measurement for #210. The process-row budget does not apply to this molecular fixture. Peak RSS is Linux process high-water usage, wall time covers fixture consumption, validation and writing, and the numeric libraries were limited to one worker during generation. Local output bytes are measured before writing the resource report.

At review, trace one vessel to its clone, assay batch, sample and outcome. Compare the h24 shared baseline and later trajectories, inspect the lagged protein and the null correlation, and verify the exact-route readback after release. Maintainer inspection precedes #210 assembly.
