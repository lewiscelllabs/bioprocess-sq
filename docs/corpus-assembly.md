# V1 corpus assembly and freeze

[#210](https://github.com/lewiscelllabs/bioprocess-sq/issues/210) produces the single corpus freeze for [#199 qualification](https://github.com/lewiscelllabs/bioprocess-sq/issues/199) and [#211 execution](https://github.com/lewiscelllabs/bioprocess-sq/issues/211), under the [accepted v0.6.0 design](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The [freeze receipt](../benchmarks/synthetic/assembly/freeze-receipt.json) pins the generator commit, exact manifest and coverage digests, toolchain, and measured resource costs. Its source commit is where downstream consumers regenerate the local bundle.

## Independent handoff for #199 and #211

Both tickets regenerate the same bundle from the immutable generator commit and verify it against the checked-in receipt. Each operator can do this from a separate checkout and output directory. Repository access and the matching runtime are sufficient.

The exact manifest indexes controlled oracle and runner files and records their individual sizes and checksums. Keep it beside those files in operator-controlled storage. The checked-in receipt carries the manifest digest, source revisions, toolchain, and aggregate evidence needed to identify the freeze. Pass an allowed analyst view to evaluated methods. Keep the manifest, runner, oracle and raw replay workspace on the operator side. The synthetic source is reproducible by design, so this boundary applies to the evaluation workflow.

### Reproduce and verify

Use Linux x86-64 with Python 3.12.16 and zlib runtime 1.4 for exact regeneration. The freeze used NumPy 2.3.5, Matplotlib 3.10.8 with FreeType 2.6.1, PyYAML 6.0.3 and threadpoolctl 3.6.0. The verification environment also used jsonschema 4.26.0 and referencing 0.37.0. Start in a private scratch directory. Use fresh paths if either example path already exists.

```sh
umask 077
git clone --no-local https://github.com/lewiscelllabs/bioprocess-sq.git /tmp/bioprocess-210-consumer-clean
cd /tmp/bioprocess-210-consumer-clean
git -c advice.detachedHead=false checkout --detach 91e70c24071ef6e3a910bb7de5a650929426c605
test -z "$(git status --porcelain)"
python scripts/assemble_corpus.py --freeze /tmp/bioprocess-210-consumer-clean-bundle
python scripts/assemble_corpus.py /tmp/bioprocess-210-consumer-clean-bundle \
  --verify 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee
test -z "$(git status --porcelain)"
```

The verifier prints `Verified V1 freeze` after validating the exact manifest digest and all 72 payloads. Use `runner/coverage.json` and `runner/tasks.json` from that verified bundle for downstream review and execution setup. In both tickets, cite the manifest SHA-256 from the receipt and use it to reject a different generated bundle. If exact regeneration fails on another runtime, compare the environment with the receipt or use an operator-supplied verified bundle through private access.

`freeze-manifest.json` and its detached checksum identify the corpus. Each gzip shard has a compressed SHA-256 and a separate SHA-256, byte count and row count over its ordered, uncompressed canonical JSONL. Verification checks both by default. The `--portable` option accepts recompressed shards when their uncompressed bytes exactly match the pinned manifest, and still requires the same manifest and exact checksums for all uncompressed files. It does not claim that different numerical runtimes regenerate identical values. Resource telemetry in `resources.json` is observational and outside identity. The contract-only command with no `--freeze` flag exercises the small #201 and #232 fixtures and emits a candidate.

### Verify distributable content across runtimes

The [portable content manifest](../benchmarks/synthetic/assembly/portable-content-manifest.json) comes from the exact freeze verified against the receipt. It indexes the 24 analyst artifacts and the one checked-in Explorer aggregate. The aggregate is indexed under its repository path and verified against its staging copy at `runner/explorer-summary.json`. The verifier reads only these listed payloads and checks for unexpected analyst files. Keep the full inventory, other runner records, and oracle files on the controlled verification path.

From the PR checkout, point the standard-library verifier at an existing bundle or a regenerated bundle from the pinned generator. The bundle needs only the analyst files and the staged copy of the published aggregate for this check.

```sh
python scripts/verify_portable_corpus.py /path/to/bundle
```

Each payload reports PASS or FAIL. A missing, unexpected, or changed analyst payload gives a nonzero exit status. The verifier hashes exact ordered uncompressed bytes and checks size and row count without consulting the bundle's private manifest. For JSON, row counts mean assay-axis entries, RNA offsets, or the single Explorer summary object. Continue to use the receipt's strict verification path for controlled payloads and whole-bundle identity.

The [final review](https://github.com/lewiscelllabs/bioprocess-sq/pull/256#issuecomment-7706135667) replayed generation on zlib 1.3 with NumPy 2.5.5 and threadpoolctl 3.8.0. The freeze used Python 3.12.16, zlib 1.4, NumPy 2.3.5 and threadpoolctl 3.6.0. The follow-up independently checked the frozen bundle without rerunning generation, using Python 3.13 and zlib 1.3.1 to recompress all 20 shards. All 25 distributable payloads verified, with a separate check rejecting altered JSONL at the same size and row count.

| Local path | Contents |
| --- | --- |
| `analyst/tables/` | Linked, typed tables with stable IDs, sorted and sharded by table and key. |
| `analyst/modalities/` | Per-modality assay and feature axes and aligned value, state and limit data. The source NPZ blocks are validated on decode and converted into canonical JSONL. |
| `analyst/metadata/rna-offsets.json` | RNA exposure offsets keyed by the same remapped assay axis. |
| `runner/` | Source manifests and identity maps, partition membership, alternative routes, generated task bindings, coverage ledger and bounded Explorer summary. |
| `oracle/` | Controlled reference values, withheld observations and scorer evidence. Source IDs resolve through the runner identity maps. |
| `freeze-manifest.json` | Authoritative inventory with digests, exact source revisions and release-view rules. |

## Scientific and release boundaries

- **#205 and #206.** Day-five core characterization uses the 120-hour fully starved regime. The 72-hour media and feed cohorts use separate glucose-limited schedules. The eight-run SQI-0099 schedule comparison remains descriptive and underpowered. Observed-profile readback is a mathematical consistency check with partially supported correctness. Independent execution of a calculation and biological corroboration are separate properties. [Core review evidence](https://github.com/lewiscelllabs/bioprocess-sq/pull/250#issuecomment-7689219515) · [Media design and power check](media-feeding.md)
- **#207 and #208.** The passage and omics studies share remapped host, construct, clone and lineage records while retaining distinct physical vessels. The #208 paired feed generator uses #205 trajectories, the #207 lineage state and the same founder split. Assay axes link to the same ordered sample sequence and preserve modality-specific release clocks, state codes and limits. The held-out titer and matched product-mass reports are sealed together. Observational molecular components remain components when the frozen binding requires an absent modality, comparator or independently defined target. [Lineage](lineage-genetics.md) · [Linked omics](linked-omics.md)
- **#209.** The linked backend uses the merged process, lineage and molecular APIs. The source and target transfer groups remain disjoint by founder, clone, site, campaign and vessel. Post-origin samples, events and outcomes in the held-out group are sealed. The handling context retains prompt, delayed and protected aliquots and a separately drawn controlled readout about the same synthetic sample. [Quality, RCA and transfer](quality-rca-transfer.md)
- **Views.** All availability variants use one set of analyst tables. They delay metabolite or RNA release, omit the protein panel or thin metabolite assays without changing retained values or sample clocks. A separate measurement-stress view perturbs a core glucose read and applies a detection limit. Forecast consumers apply both clocks, the allowed population and the specified view before providing inputs. #206 confirmation observations remain sealed. Runner and oracle files require separate access from analyst inputs.
- **Coverage.** The ledger accounts for all 221 SQs and 286 SQI/EVAL pairs, including the 250 planned, 33 partial and three unsupported design assignments. Generated bindings identify a population, view and staged reference. All counts distinguish generation from #199 qualification and #211 execution. V1 remains synthetic, with no broader biological calibration, M4 ablation or commercial transfer claims.

## Inspect in Benchmark Explorer

```sh
python scripts/generate_catalog_explorer.py --lexical-only \
  --assembly-review /tmp/v1-corpus/runner/explorer-summary.json \
  --linked-omics-preview joint --lineage-preview \
  --output /tmp/v1-corpus-explorer.html
```

Open **Benchmark Explorer → V1 shared studies** and compare the baseline and reduced-view availability bars, matrix dimensions, and generated and pending counts. The build accepts only the digest-pinned aggregate for the offline review. It exposes neither raw split membership nor reference paths or values. The [candidate-stage review](https://github.com/lewiscelllabs/bioprocess-sq/pull/256#issuecomment-7703816029) records the original two-tranche checkpoint and the rationale for dual shard digests.

## Dataset card and eventual export

The bundle supports synthetic mammalian-cell bioprocess methods research and information-sufficiency analysis. Its stable tables, axis definitions, state semantics, binding and reference inventories, and exact source revisions are the inputs for the [accepted export design](hugging-face-benchmark-export.md). Reference computation, reference correctness and experimental plausibility are distinct. This freeze provides generated evidence for qualification. The eventual export requires the accepted #211 handoff and #14 clearance, with a default-deny review of any selected public views and companion metadata.
