# Stable artifact paths and M3.1 handoff

[#238](https://github.com/lewiscelllabs/bioprocess-sq/issues/238) moves maintained files from the [#246 merge](https://github.com/lewiscelllabs/bioprocess-sq/commit/395a137eff16f6a400a3d538889b92f1d37456d5). The accepted design is v0.6.0 at [`e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40:docs/design-review-v1/manifest.yaml`](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml), as recorded in [#55](https://github.com/lewiscelllabs/bioprocess-sq/issues/55) and [#30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30). Use that exact commit and path for design conformance. Use these destinations for live checkout dependencies.

| Previous path | Current path |
| --- | --- |
| `benchmarks/synthetic/prototype-v1/` | `benchmarks/synthetic/prototype/` |
| `benchmarks/synthetic/coverage-v1/` | `benchmarks/synthetic/coverage/` |
| `benchmarks/synthetic/entity-design-v1/` | `benchmarks/synthetic/entity-design/` |
| `benchmarks/synthetic/mechanism-design-v1/` | `benchmarks/synthetic/mechanism-design/` |
| `benchmarks/evaluation/v1-portfolio-pin.json` | `benchmarks/evaluation/portfolio-pin.json` |
| `docs/prototype-v1.md` | `docs/prototype.md` |
| `docs/design-review-v1/` | `docs/design-review/` |

Directory moves preserve child names. The original guide and design review landing page carry links for old bookmarks. For exact historical assets, use the original commit-qualified paths. The design review manifest and verification notes retain their historical coordinates. The pinned `interface-v0` compatibility fixture is byte-identical, including its historical coverage locator. The priority archives and release-specific documentation retain their names. The prototype corpus identifier remains `prototype-v1`.

## Replay and publication evidence

- The [#241 execution report](https://github.com/lewiscelllabs/bioprocess-sq/blob/6da6531156a6dc0cc10466c5c687445e45a794c8/benchmarks/execution/execution.json) retains its original bytes, report and scientific digests, and context fingerprints. The [current input lock](../benchmarks/execution/inputs.json) records the live names and checksums. The [execution evidence adapter](../scripts/execution_evidence.py) maps the six changed report entries to exact current checksums and still requires exact checksums for every other file. A change outside those verified inputs withholds the report. Candidate replays record current provenance and require separate review before publication.
- The [prototype adapter](../scripts/explorer_prototype.py) maps one exact migrated input digest to the previously reviewed digest. It verifies the manifest's payload checksums and the existing distribution and disclosure rules before projection. The persisted context identifiers and Explorer routes continue to resolve. The four tracked SVGs retain their original bytes.
- The frozen catalog commit remains `95b6d11cb7ebdc3f0b9634b53038e535495b6dfe` with **221 SQs, 286 SQI/EVAL pairs and 52 patterns**. The [portfolio pin](../benchmarks/evaluation/portfolio-pin.json) retains SHA-256 `b1deafb0fadc2d768a125eed4895488245b9909f0d95ed4b6bce1791f01214b3` and aggregate `221759be45be91f08c0924ae6b43c2f9a444452ae1979af8d9a32375466c5db3`. The 33 partial and three unsupported assignments stay in scope.

## Generation tranches

Reconcile path-dependent changes with the table before integrating. Use the existing [schemas](../schemas/corpus/) and stable corpus, study, run, sample, dataset, binding, SQI and EVAL identifiers. Record the schema and contract versions, generator and configuration revisions, seeds, split and release rules, and checksums in per-study manifests. Keep analyst inputs and scorer evidence in their declared zones.

| Issue | Stable inputs and handoff |
| --- | --- |
| [#205](https://github.com/lewiscelllabs/bioprocess-sq/issues/205) | Use the [entity dictionary](../benchmarks/synthetic/entity-design/dictionary.yaml) and [mechanism dependencies](../benchmarks/synthetic/mechanism-design/dependencies.yaml). Supply common process, lineage, event and availability interfaces. |
| [#206](https://github.com/lewiscelllabs/bioprocess-sq/issues/206) | Build on #205's core for media, preparation, assignment and feeding. Use the [prototype conformance check](prototype-contract.md) as the bounded fixture example. |
| [#207](https://github.com/lewiscelllabs/bioprocess-sq/issues/207) | Integrate clone, ancestry and passage against the shared dictionary and #205 process state. Preserve whole-unit grouping. |
| [#208](https://github.com/lewiscelllabs/bioprocess-sq/issues/208) | Consume #205 and #207 keys and use the [derivation register](../benchmarks/synthetic/entity-design/derivation-register.yaml). Report measured dimensions, sizes, decompression and peak memory against the [#201 budget](../benchmarks/synthetic/entity-design/budget.yaml). |
| [#209](https://github.com/lewiscelllabs/bioprocess-sq/issues/209) | Use the shared core, interventions, lineage and available molecular joins with the [evaluation and reference contracts](evaluation-contract.md). Preserve scoped eligibility and evidence links. |
| [#210](https://github.com/lewiscelllabs/bioprocess-sq/issues/210) | Assemble reviewed #205–#209 outputs against the [coverage matrix](../benchmarks/synthetic/coverage/sqi-study-coverage.csv). Own the sole generated corpus freeze manifest, including its alternatives register, resource measurements and immutable input checksums. #199 and #211 consume the same freeze. |

Keep each tranche's maintainer inspection and the scoped limitations recorded in the [design review](design-review/README.md#m31-readiness-and-handoff). Validate with `validate_catalog.py`, `generate_portfolio_pin.py --check`, `validate_corpus_interfaces.py`, `validate_multimodal_entities.py`, `validate_evaluation_contract.py` and `shared_study_coverage.py` under `scripts/`. Use `generate_prototype.py --check` and `check_execution_replay.py` for the small fixtures, and the [Explorer regression recipes](explorer-compatibility.md) for links and disclosure.
