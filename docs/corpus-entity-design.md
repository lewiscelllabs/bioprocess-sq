# Shared multimodal corpus entity design

Version 0.2.0-design · Provisional for [#55](https://github.com/lewiscelllabs/bioprocess-sq/issues/55) · Owner [#201](https://github.com/lewiscelllabs/bioprocess-sq/issues/201)

This design extends the [#212 interfaces](corpus-interfaces.md) and the shared FEED/MEDIA study spine from [#136](https://github.com/lewiscelllabs/bioprocess-sq/pull/136). The V1 scientific pin remains 95b6d11 (221 SQs, 286 SQI/EVAL pairs). The [example](../benchmarks/synthetic/entity-design-v1/design-manifest.yaml) is a one-run protocol illustration. Legacy fixture manifests retain their existing paths and evaluation status.

## Entity model and data dictionary

```mermaid
erDiagram
    HOST ||--o{ CLONE : backgrounds
    CONSTRUCT ||--o{ CLONE : defines
    LINEAGE ||--o{ LINEAGE : parents
    LINEAGE ||--o{ CLONE : establishes
    LINEAGE ||--o{ RUN : supplies
    CLONE ||--o{ RUN : seeds
    STUDY ||--o{ COHORT : contains
    COHORT ||--o{ ARM : contains
    ARM ||--o{ RUN : assigns
```

```mermaid
erDiagram
    RUN ||--o{ EVENT : records
    RUN ||--o{ SAMPLE : yields
    EVENT o|--o{ SAMPLE : anchors
    SAMPLE ||--o{ ALIQUOT : partitions
    ALIQUOT ||--o{ ASSAY : measures
    ASSAY ||--o{ MEASUREMENT : reports
    FEATURE ||--o{ MEASUREMENT : defines
    ASSAY }o--o{ MATRIX : row_axis
    FEATURE }o--o{ MATRIX : column_axis
    SAMPLE ||--o{ HARVEST : anchors
    HARVEST ||--o{ OUTCOME : attributes
    MEASUREMENT ||--o| OUTCOME : measures
```

The [machine-readable dictionary](../benchmarks/synthetic/entity-design-v1/dictionary.yaml) defines each table grain and column, foreign keys, nullable types, and unique keys. The [entity schema](../schemas/corpus/multimodal-entities.schema.json) defines the preview envelope. The validator checks row types and cross-table constraints. An ID is typed by table and scoped by corpus. For generated data, derive IDs from the normalized tuple (corpus namespace, table, entity natural key), using a versioned hash of canonical JSON and a type prefix. Keep identifiers stable under row reordering and reruns of the same configuration. Natural keys use deliberate design ordinals or parent keys and exclude treatment outcomes, split labels, and other hidden values. Reject collisions at materialization. Actual seed and input digests live in provenance, outside public browse data.

A study's experimental_unit declares the grain of inference. Each run has a unit ID at that grain, plus campaign and block IDs for dependence and partitioning. Use a common unit ID for vessels fed from one treatment-assigned preparation if the preparation received the intervention. Samples, technical aliquots, assay repeats and matrix cells are nested observations. Clone or site transport requires the corresponding group and overlap evidence. Crossing runs across sites in the tables does not establish scientific exchangeability.

Use elapsed hours from inoculation consistently across the linked tables. Events carry planned versus executed status and their own reporting time. Samples may belong to the same event but are distinct collections. For assay values, join sampled_at via aliquot and sample and available_at via the assay. A forecast uses both timestamps at or before its origin, inclusive. A planned feed known at the origin is eligible as intent. Its separately recorded execution becomes eligible when it occurs and is reported. Sensor windows use the window end for sampled_at. Run direction, phase labels, and inferred flux are reported only when their defining data are available.

Each feature declares modality, unit, logical data type and representation. The matrix row axis is ordered assay IDs and the column axis is ordered feature IDs. Distinct blocks require distinct assay/feature keys. Feature identity captures compartment, method-dependent representation and feature-axis revision when scientifically meaningful. A viable count in cell/mL selects a distinct feature representation from cell/L. Separate RNA integer counts, normalized protein abundances and measured or inferred flux units. A below-limit cell holds a limit and a null value. Unknown, not measured, not applicable and failed QC each have their own state and null value. Missing a scheduled row entirely needs schedule evidence before it can count as missing. Numeric zero is an observed value.

Trace C1 → L1 → R1 → E2 for actual feed at hour 25. S1 at hour 24 yields RNA1 via Q1, cell measurements via Q1, and MET1 via Q2. Only CELL1 is available at hour 24, MET1 is available at hour 26 and MX1 at hour 54. Harvest E3 anchors S2 → Q3 → PROD1, whose titer, recovered mass and aggregate fraction are available at hour 62. Treat concentration, mass and fraction as different quantities. The harvest fraction and assay sample must agree.

## Provenance, storage and access

The design manifest pins exact bytes with SHA-256. For the freeze, #210 records writer and schema versions, catalog and source commit, generation config digest and seed manifest, unit-registry version, per-artifact logical rows, shapes, physical bytes and hash, and executed budgets. Order rows and matrix axes deterministically, retain method revision, assay batch and analysis version, and record toolchain versions for byte-identical reruns. The pilot describes a mixed locale-independent JSON/YAML envelope. The proposed distribution uses typed Parquet tables sorted by study, then run or axis key, and columnar modality blocks with explicit ordered axis manifests and aligned value, state and detection-limit buffers. Chunk by study/modality and then assay range. Use Float32 where error is small against assay precision, Int32 for bounded counts, Float64 for clocks, mass conservation and higher-precision quantities. Keep physical dtype and conversion error in the manifest. Establish a reader round-trip and remainder/drop diagnostics in #208 and #210 before choosing a writer or compression profile.

The freeze manifest links to entities, the versioned design register, #49 template/binding configuration and the #203 reference/split manifest. Split and reference records resolve run or group keys from the controlled runner side. They record correctness, computational independence and identifiability separately. Analyst distributions carry only cleared observations and metadata, never scorer bindings, held-back state, future-outcome features or files directing a user to oracle content. Access control must operate at repository or storage ACL and export time. The directory names and sentinels are validation aids. Record independently inspectable checksums for public analyst packages; retain the orchestration manifest and oracle shards under controlled access. For future Hugging Face distribution, publish only approved analyst shards with a dataset card, fixed release revision, unit/representation documentation and frozen checksums. Confirm artifact licensing, portability, projected download cost and sharding before any publication.

## Alternative derivations

The [register](../benchmarks/synthetic/entity-design-v1/derivation-register.yaml) uses feature.ID and table.column selectors. Selectors resolve in the corpus dictionary; they are versioned independently of the catalog, generator config and any future M4 information-element IDs. Each route lists the inputs required together. Paths targeting the same information are alternatives. All quantities, join keys, interval completeness and loss conventions used by a reconstruction must be available at the intended decision time. A registry entry records the candidate even when the intended analysis lacks enough precision or a necessary context. The dedicated cut set in semantic_closure must block every equivalent route. For VCD, remove all three same-quantity representations. For harvest titer, remove the direct report and the alternate product mass report, which blocks the reconstruction without deleting the general-purpose harvest volume and joins. reporting_field_closure identifies single-field withdrawals while other legitimate routes remain; an empty list makes no claim of individual substitutability. Correlated RNA remains a separate quantity and untested proxy. M4's #34 derives requirements independently. #35/#36 later test candidates, then inspect the register for overlooked alternatives. No sufficiency decision follows from this design.

## Compute and distribution budget

The [budget](../benchmarks/synthetic/entity-design-v1/budget.yaml) is a proposed engineering envelope, pending measurements. The maximum design load is 2,000 runs × 5,000 process rows × 40 bytes, plus 2,000 × 12 molecular assays × 28,000 features × 9 bytes including value, state and limit, plus 512 MiB for linkage/index manifests. This totals about 6.50 GiB inflated. The maximum analyst package is 4 GiB compressed, with the oracle capped independently at 2 GiB compressed. The local budget is 32 GiB scratch, 8 GiB peak RSS and up to eight CPU threads for two hours. Limit shards to 256 MiB and stream validation rather than load the whole corpus. #208 profiles a representative stress shard and #210 checks the frozen release with CPU/runtime, RSS, sizes and decompression measured on a documented machine. If any cap fails, compare fewer high-dimensional timepoints or cohort-specific panels while preserving study design and all #200 priorities. Coverage remains #200's pinned SQ/SQI accounting.

[#213](https://github.com/lewiscelllabs/bioprocess-sq/issues/213) can consume the versioned browse_projection() shape for shared study/cohort/arm/run/sample/aliquot/assay links and shape metadata. This fixture returns up to 25 keys per table, total counts, and up to four example assay links per matrix without values. The preview reduces page size when longer keys would exceed the byte cap. Links to off-page parents resolve in the full source, so the browser adapter needs explicit pagination before wider use. Cap each response at 32 KiB; a future cleared numeric thumbnail is capped at 16 × 16 with explicit truncation and units. Current public previews can use shape metadata only. Legacy benchmark CSVs continue through the existing Explorer path. Browser routing and hosted/offline regression coverage belong to #213. The fixture and projection tests exercise the source shape and exclusion boundary.

## Review and integration

- [#200](https://github.com/lewiscelllabs/bioprocess-sq/issues/200) can assign SQIs to shared study/cohort designs and state which entity, measurement and timing grains those assignments need. A proposed mapping supplies neither execution nor qualification evidence.
- [#202](https://github.com/lewiscelllabs/bioprocess-sq/issues/202) owns dynamics and pathway calibration. Export only measured outputs, disclosed design covariates and time-eligible joins. Keep clean latent states and planted perturbations controlled.
- [#49](https://github.com/lewiscelllabs/bioprocess-sq/issues/49) and [#203](https://github.com/lewiscelllabs/bioprocess-sq/issues/203) own evaluation bindings and independent references. Group boundaries come from the question and study design, including preparation, campaign or clone; no one split is implied by these tables.
- [#32](https://github.com/lewiscelllabs/bioprocess-sq/issues/32) can use distinct unit counts, availability filters, censoring states, cross-context overlap and link integrity as inputs to qualification. The one-run fixture is suitable for structural checks only.
- At [#204](https://github.com/lewiscelllabs/bioprocess-sq/issues/204), trace C1 through the worked joins, test a separate reference-delivery path and independently check sample-time causality. Ask the maintainer to inspect units, stable keys, outcome attribution, reuse of shared studies, and the boundary with M4. Confirm the event-stream cut set, split grouping and time handling before #55 accepts the contract.

Open decisions include multi-clone inocula and multisample pooled assays (one parent per sample/assay in this proposal), multiple harvest fractions from a single event with one sample per assayed fraction, event order at identical timestamps, recipe and equipment metadata for analytical contrasts, feature type/precision by instrument, and interoperable external matrix readers. Document unsupported pooling and designs requiring omitted joins in #200/#203. This is a benchmark contract with no MIAYBE crosswalk or TERROIR mapping.

```sh
python scripts/validate_multimodal_entities.py
python -m unittest tests.test_multimodal_entities tests.test_corpus_interfaces
```
