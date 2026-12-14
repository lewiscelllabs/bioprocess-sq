# Linked bulk omics development fixture

[#208](https://github.com/lewiscelllabs/bioprocess-sq/issues/208) follows the [accepted #55 design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The two profiles exercise the same shared OMICS study and #201 entity vocabulary.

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
git fetch origin codex/205-core-culture
git worktree add --detach /tmp/core-culture-for-omics a6c993e6eec081a085e90b4a708c3ff61b72b676
(cd /tmp/core-culture-for-omics && python scripts/generate_core_culture.py --profile expanded --output /tmp/core-culture-input)
python scripts/generate_linked_omics.py --core-bundle /tmp/core-culture-input --output /tmp/linked-omics-core
python scripts/generate_catalog_explorer.py --lexical-only --linked-omics-preview core --output /tmp/linked-omics-explorer/core.html
```

## Inputs, outputs and handoff

The input adapter `RunInput.from_core(...)` consumes a trajectory's sampling events, pre-withdrawal inventories, process knots, executed events and terminal harvest transfer. The shape is based on the [#205 published coupling contract](https://github.com/lewiscelllabs/bioprocess-sq/blob/638d07eb79ab64e0a397e04b2a6b49c030e4c94e/docs/core-culture.md). It preserves event and run keys at joins. The development commands above use fixture records. The core-linked profile ran with the executable [#205 revision](https://github.com/lewiscelllabs/bioprocess-sq/tree/a6c993e6eec081a085e90b4a708c3ff61b72b676) across 96 independent vessels and four campaigns. It consumed the controlled pre-withdrawal inventories and matched core harvest transfers, checked the source file hashes, and retained all executed event IDs. This profile uses campaign-local mock lineages while #207's lineage payload is pending. The mock lineage state drives molecular readouts and does not affect the already simulated #205 productivity trajectory. Feed events are carried by the adapter. The `LineageInput` boundary takes founder, clone and passage-lineage keys and aggregate copy number and expression efficiency. The fixture maps each founder to a single clone and working passage. #210 should retain the upstream authoritative entity rows and check lineage membership against the assembled table graph, especially for multiple hosts, constructs, transitions and clones per founder.

- `analyst/entities.json` holds the typed linkage tables. Read sample → aliquot → assay, and sample → executed event → vessel → arm, cohort and study. The assay batch and availability clock are retained. The compatibility dictionary's inline matrix table is empty on disk. The companion matrix index describes the equivalent sharded physical representation.
- `analyst/matrix-index.json` defines ordered feature axes, per-shard assay axes and state codes. Read each NPZ with `np.load(path, allow_pickle=False)`. The arrays are `values` (int32 or float32), `states` (uint8) and `limits` (float32). Cells with code 0 are observed. Code 1 carries a detection threshold and no observed value. Code 2 identifies not-measured cells in a scheduled assay. Treat the zeros stored in missing numeric slots as placeholders and use the state before reading the value or limit. The array payload is nine bytes per cell precompression.
- `analyst/rna-offsets.json` keys exposure offsets by RNA assay. `controlled/` contains split membership, clean model-held harvest truth and a pathway audit. The full local manifest hashes both zones. Give analysts only the permitted files and rows for a specific task. Joining the complete development output across zones would reveal held-out labels.
- The #201-derived register includes `PW-harvest-titer` and `PW-rna-as-secretion-proxy`. The titer reconstruction uses a linked fraction's separately reported product mass and recovered volume with a common calibration assumption. It read back 36 fixture reports with a maximum numerical difference of 5.55 × 10⁻¹⁷ g/L. The readback uses exported measurements and clocks in a separate code path. It confirms a matched-fraction identity and shares the synthetic harvest state with the concentration output. The assay and controller truths carry no independent external corroboration. RNA remains an imperfect proxy of untested sufficiency. The VCD routes are outside this molecular fixture.
- Provenance includes the accepted design SHA, generator, model and configuration content hashes, the random seed, the NumPy version and per-file hashes. Downstream calls should supply full #205 and #207 revision and input hashes in the provenance argument.

## SQI scope

[Coverage](../benchmarks/synthetic/linked-omics/coverage.csv) traces every OMICS assignment in the frozen design. It records development evidence for individual input components and assignments whose key modality or design is missing. No row establishes full SQI execution or qualification. Future inputs include independent qP and harvest quality outcomes, matched alternate host and mode cohorts, additional lineage time points, serial forecasts with frozen cutoffs, and independently controlled mediation. No single-cell, cell tracking, glycosyltransferase-activity, isotope, off-gas, intracellular flux or sequence measurements are generated. Extracellular abundance alone cannot identify a flux decomposition.

## Resource check

[Measured profiles](../benchmarks/synthetic/linked-omics/resource-measurements.json) compare full-scale dimensions and measured values with each applicable [#201 cap](../benchmarks/synthetic/entity-design/budget.yaml). The largest exercised profile is 240 runs with nine molecular assays per vessel. The approved 2,000-run envelope and combined corpus remain an assembly-level measurement for #210. The process-row budget does not apply to this molecular fixture. Peak RSS is Linux process high-water usage, wall time covers fixture consumption, validation and writing, and the numeric libraries were limited to one worker during generation. Local output bytes are measured before writing the resource report.

At review, trace one vessel to its clone, assay batch, sample and outcome. Compare the h24 shared baseline and later trajectories, inspect the lagged protein and the null correlation, and verify the exact-route readback after release. #207 lineage integration and the combined-data checkpoint remain open.
