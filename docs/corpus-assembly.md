# V1 corpus assembly

[#210](https://github.com/lewiscelllabs/bioprocess-sq/issues/210) assembles the linked corpus under the [accepted design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The current assembly combines the [#201 entity fixture](../benchmarks/synthetic/entity-design/) and the [#232 typed FEED slice](prototype-contract.md). Its output is a smoke candidate. The three runs exercise common keys, joins, scalar and matrix formats, alternate measurement routes, provenance and visibility cuts. The structural split exercises whole groups. It has no scientific train/test interpretation.

## Reproduce and inspect

```sh
python scripts/assemble_corpus.py /tmp/bioprocess-candidate
python -m unittest tests.test_corpus_assembly
python scripts/generate_catalog_explorer.py --output /tmp/bioprocess-explorer.html --lexical-only
```

Use a new output directory for each run. The command writes a staged candidate, verifies its inventory and exposes the directory after validation. The manifest and checksum sidecar identify the deterministic output. Compare candidates produced from the same checkout and writer environment by manifest digest. Time and memory go in the separate `resources.json` measurement. The local bundle contains controlled material. Keep its manifest, runner records, oracle and all task inputs in their authorized locations.

| Local path | Contents |
| --- | --- |
| `analyst/tables/<table>/part-*.jsonl.gz` | Typed JSON scalar rows, stable keys, one shard set per table, sorted by row ID. The data dictionary defines join columns, grain and state enums. |
| `analyst/modalities/<modality>/<block>/` | Ordered assay and feature metadata in `axes.json`, with one assay per JSONL row and aligned value, state and limit cells. Matrix shapes and feature units are explicit. |
| `runner/` | Configuration, dictionary, derivation registers, structural split, task inventory and the complete SQI/EVAL coverage ledger. |
| `oracle/` | Original #204 synthetic prototype oracle retained verbatim to exercise the access boundary and checksum invariance. The fixture supplies no new independent reference or production binding. |
| `candidate-manifest.json` | Artifact paths and roles, formats, physical bytes, SHA-256, row counts or axis links, and generator, source, catalog and configuration pins. |

`Inventory.shards()` and `read_records()` work one shard at a time. The smoke adapter reads the original YAML fixture tables into memory for the existing #201 validator. Full-size ingestion still needs a streaming cross-shard key/index strategy, measurements from accepted #208 matrix shards, and a writer choice informed by those results. The smoke JSONL writer retains native JSON number precision and state/limit values. It has no Parquet dependency.

On the local Linux x86-64 executor the three-run smoke bundle used about 4.2 kB of analyst shards, 12.6 kB inflated, 14 kB of oracle bytes, around 125 kB total staged disk, 28 MB peak RSS and roughly 0.7 s on one CPU thread. The build enforces the applicable [#201 caps](../benchmarks/synthetic/entity-design/budget.yaml). It measures the local uncompressed oracle conservatively against the distribution limit. Production resource costs and cluster portability remain open.

## Observation views

[The configuration](../benchmarks/synthetic/assembly/smoke.yaml) defines an identity baseline plus two views over the same studies. Assay thinning simulates an irregular observation schedule by dropping selected assay records while preserving sampling and intervention timestamps. Release delays advance only availability time. Modality omission and registered feature cuts remove affected scalar and matrix observations from the iterator. Forecast projections apply both clocks and the authorized run population before any value is returned.

The measurement stress view combines reproducibly seeded relative noise, shared site and assay-batch biases, time-dependent relative drift and lower-limit censoring. The fixture applies them only to a continuous native measurement with an explicit limit in native units. The view iterator retains inherited censoring and rejects out-of-range transformations. Relative errors share a draw within the relevant site, batch or assay for each rule, study and feature. Keep alias relationships and independent method/error properties explicit. Study-level biological heterogeneity, confounding, engineered controls and changes to biological sample timing belong in the upstream study generator interfaces and need independently appropriate references. These view rules do not change the simulated biology.

The Benchmark Explorer shows aggregate counts, release by hour 36, and matrix dimensions from the actual smoke run. It loads an exact allowlisted summary digest and exposes no task bindings, row-level records, planted values or raw matrix cells from this bundle. The coverage ledger includes all 221 SQs and 286 SQI/EVAL pairs. There are 250 planned, 33 partial and 3 unsupported design assignments. The fixtures leave 283 pairs pending generation, with zero production contexts.

## Freeze and distribution handoff

For integration, use the #201 dictionary and #205 coupling interface for source exports. Pass compatible table documents to `merge_entities()`. IDs shared across exports resolve to a single row, with conflicts reported before assembly. Reconcile whole-group partitions against each task's actual population. Record its approved view, required inputs, grouping, sampling and availability cutoffs, and #49/#203 reference and evaluation bindings. The grouped split helper fails on overlap, unknown membership and incomplete coverage.

After #205–#209 are integrated and accepted, run byte replay, inspect baseline and reduced views and certify source and oracle separation, count actual generated contexts against the full pinned design, and measure production assembly, shard readback and Explorer build size. Record the maintainer's checkpoint and emit one authoritative freeze manifest plus detached checksum for both #199 and #211. The smoke command can emit only a candidate manifest.

The [accepted export preparation](hugging-face-benchmark-export.md) gives #245 the eventual layout. The freeze supplies the input file inventory, versioned shared-base views, ordered matrix axes, split rules, and design and generation counts. The Hub snapshot will need the accepted #211 handoff and #14 clearance before an exact package can be approved. A default-deny projection must review downloadable files together, including conflicting views and sources that could reconstruct answers.

### Dataset card draft

- **Purpose and scope.** Shared synthetic mammalian-cell bioprocess studies for information-sufficiency methods research. The current fixtures exercise FEED and linked-entity contracts. They provide no experimental validation.
- **Data and provenance.** Report the accepted generator revisions, seeds, study families, observation units, missingness, elapsed-hour sampling and release rules, linked tables, ordered matrix axes and selected file readers with the final release inventory.
- **Tasks and evidence.** Document the frozen SQI/EVAL denominator, approved task contexts, exact input views and partitions, unsupported contexts, reference properties, qualification and execution evidence. Include one verified study-to-observation join and one matrix read at an immutable release revision.
- **Disclosure and limitations.** Review retained source history and reproducible generator access before describing any held-out task. Record measurement assumptions and simulator limitations. Human scientific adjudication and real-experiment validation have separate evidence requirements.
- **Version and rights.** Record immutable corpus and Hub revisions, SHA-256 inventory and approved citation and notices when cleared.

## Integrated candidate from merged tranches

Generate the candidate on the #210 branch, which contains the accepted #205 and #206 merge revisions and the core reference-claim correction.

```sh
python scripts/assemble_corpus.py --integrated /tmp/bioprocess-integrated
python scripts/generate_catalog_explorer.py --lexical-only \
  --assembly-review /tmp/bioprocess-integrated/runner/explorer-summary.json \
  --output /tmp/bioprocess-integrated-explorer.html
```

This profile runs the #205 CI generator and the #206 eight-block generator at seed 206. It preserves each source's exact manifest and a controlled lookup from source IDs to corpus IDs. Study, modality feature, vessel and sample IDs from separately generated sources cannot imply an experimental join. The adapter namespaces IDs and rewrites dictionary-declared foreign keys, including matrix axes. The joined entity validator checks the resulting foreign keys, assays, units, sample and availability clocks, and outcome attribution. There is no integrated omics consistency result until #208 is merged.

In the #206 selection data, post-inoculation dose and mixture confirmation measurements and outcomes stay sealed. The original recipe provenance and preparation split stay under runner control. The assembler verifies the split at whole-block and independent-unit grain and records the remapped split alongside the source partition map. The baseline view retains all **permitted** observed measurements, with the complete controlled evidence kept separately. The alternate view advances only core metabolite release timestamps, leaving sample clocks and all source truth fixed.

The offline Explorer projection shows 268 vessels, 7,908 retained scalar observations and no matrices. At hour 36 the baseline has 3,704 available observations and the delayed view has 3,680. The aggregate is digest-bound and the review flag is rejected for hosted configurations. The core and media plots remain in their respective Explorer panels.

The frozen denominator is unchanged. The ledger annotates the source-declared candidate, partial or descriptive contexts at their pinned SQIs. The candidate carries no production evaluation bindings. #205 day-five characterization uses the starved 120-hour profile. #206 schedule comparisons use a separate short, glucose-limited 72-hour profile. The eight-run SQI-0099 endpoint remains descriptive and underpowered. See the [core regime note](core-culture.md) and [media power check](media-feeding.md). Reference correctness, method independence and biological corroboration are separate claims. The #205 manifest now reports the observation readback as a mathematical consistency check with partially supported correctness.

#207–#209 and the maintainer inspection of the assembled studies remain prerequisites for the authoritative freeze. The local candidate and the underlying references have no publication approval.
