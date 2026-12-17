# TERROIR P2 — verified SQI-0001 frozen-corpus replay

**Scope:** [#275](https://github.com/lewiscelllabs/bioprocess-sq/issues/275), 2 SP of [#38](terroir-cdm-proposal.md). Implementation and local evidence for maintainer review; not a new qualification, an official standard, a release, a production adapter, or an application to the rest of the corpus. The accepted P0 ([#277](https://github.com/lewiscelllabs/bioprocess-sq/pull/277), `1f9c8ebd8ba54f3e006face9ad7e06801e6db1fc`) and P1 ([#279](https://github.com/lewiscelllabs/bioprocess-sq/pull/279), `7cf09d637d73be641b35b0bceb265dcb005e0d9a`) contracts are unchanged. #38 remains open; #276 integrates P1–P3 and returns reporting/manuscript feedback.

## Freeze and exact reproduction

Use the documented [#210 freeze procedure](terroir-cdm-proposal.md#exact-210-replay-operator-side), not a substitute corpus, a new simulation configuration, or solely portable verification. In a clean checkout with the receipt's runtime and existing requirements:

```sh
# From the repo root (full Git history, exact runtime below).
# Keep the generator and controlled corpus outside every publication/export path.
umask 077
WORK=$(mktemp -d /tmp/terroir275.XXXXXX)
git worktree add --detach "$WORK/generator" 91e70c24071ef6e3a910bb7de5a650929426c605
(
  cd "$WORK/generator"
  test -z "$(git status --porcelain)" || exit 1
  python scripts/assemble_corpus.py --freeze "$WORK/v1-corpus" &&
  python scripts/assemble_corpus.py "$WORK/v1-corpus" \
    --verify 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee &&
  test -z "$(git status --porcelain)"
) || exit 1
# The separate portable verification is supplementary; the runner below
# repeats both checks and checks #199 and #211 pins before projection.
git worktree add --detach "$WORK/review" 0b5262646294e5e902e1ff1e37035a3beec87338
(cd "$WORK/review" && python scripts/verify_portable_corpus.py "$WORK/v1-corpus") || exit 1
python scripts/check_terroir_corpus.py "$WORK/v1-corpus" > "$WORK/p2-results.json"
TERROIR_P2_BUNDLE="$WORK/v1-corpus" python -m unittest discover -s tests -p 'test_terroir*.py'
# After review: remove the temporary worktrees and private directory.
# git worktree remove "$WORK/review"; git worktree remove "$WORK/generator"
# rm -rf "$WORK"
```

Observed runtime: Linux x86_64, glibc 2.41, Python 3.12.16, zlib 1.4, NumPy 2.3.5, PyYAML 6.0.3, matplotlib 3.10.8, threadpoolctl 3.6.0, DuckDB 1.4.3, jsonschema 4.26.0 and referencing 0.37.0. The clone required the local CA file (`git -c http.sslCAInfo="$SSL_CERT_FILE" clone ...`); no relaxed TLS check. The regeneration and strict `--verify` exited 0 (`Verified V1 freeze`); separate portable verification exited 0 (25/25). Runner verifies all 72 declared inventory payloads including controlled files, checks the exact digest above and the accepted coverage ledger, and checks every #199 qualification pin against the frozen catalog. If strict verification fails, the runner stops before analyst projection; obtain the exact verified bundle privately or report blocked. No portable-only success is admitted.

The [binding manifest](../review/terroir/corpus-binding.json) records accepted full source commit, immutable artifact/code hashes, explicit table/column mappings, scope, assumptions, and the canonical output contract. The [aggregate replay record](../review/terroir/corpus-replay.json) records actual verification counts, toolchain, data/projection/code digests, reference properties, counts, and control outcomes; no per-vessel values or reference payload. This is not the immutable original #211 evidence: it is a subsequent independently reproducible CDM replay. The #199 advisory decision is eligible for the selected context only, with human review pending. Reference computation independence and observed-grid identifiability are supported; reference correctness is partially supported, not externally corroborated biological truth.

## Analyst-only binding and retrieval

`check_terroir_corpus.py` is trusted local **operator** orchestration. `checked_context` admits exactly `SQI-0001 / EVAL-0001 / core-peak_observed_vcd / reference-complete` and validates #210/#199/#211. `project_analyst` calls the existing `projected` function on the relevant scalar analyst tables and constructs an allowlisted projection with 72 observed `core-vcd` rows, one study and 12 source-declared vessels. It reads analyst table shards for joins, but no other corpus context is ingested, scored or qualified. Runner task selectors, identity map, oracle data, reference answers and other features do not cross the adapter interface. The adapter receives no bundle path or controlled task object. It admits only the declared source keys, values, exact shard digest/record locators and selected source metadata. No answer-derived identifiers or values are created. The separate #211 comparator reads controlled files only after canonical retrieval and database closure; its existing isolated worker receives the profile values and statistic, not the reference, source table, CDM connection or held-out answers. This is the same trusted-process/interface isolation convention as P1, not an OS security sandbox; the local operator controls the full repository and private corpus.

`terroir_corpus.load_analyst(db, source)` initializes the binding's records through the P0 insertion/validation interface in one transaction (rollback on failure). It preserves exact study, source unit, run locator, sample, assay and measurement IDs. The CDM observation target is the assay, not a physical unit constructed from a measurement row. One source-declared vessel per run is explicitly checked, not inferred from a row-count split. Source JSON numeric lexemes, source and canonical `cell/L` values, native viable-cell-count per liquid culture volume, and a local versioned quantity are retained without a storage unit conversion. Only the existing #211 method scales to `10^6 cells/mL` by `1e-9` (cells/L divided by 1,000 mL/L and by one million). Source shard SHA-256, original row ID, freeze manifest revision, projection digest and method/quantity binding revision remain explicit. Source aliquot IDs remain traceable via exact source record and the original assay-to-aliquot-to-sample foreign-key path; P0 has no separate aliquot table. The method has a source-local `viable-count` label; revision `1` versions the frozen declaration, not a physical procedure revision or independent assay certification. No calibration is invented.

The source provides actual sample collection hours and assay result availability on the inoculation-relative clock. These enter separate exact time points (unit-scoped elapsed clocks, microseconds), not a shared absolute chronology. Separate assay acquisition time is not reported and stays null; the release is reported, not imputed from a nominal assay delay. The selection is explicitly retrospective endpoint use, not a forecast; no claim of prospective feature eligibility. Source arm/cohort metadata is used to resolve the study in the existing projection; exposure, comparative design, calibration, recipe, clone transport, and alternative measurement pathways are not tested by this one descriptive estimand.

`retrieve(db)` queries `v_observed_quantity` joined to the exact `analysis_observation` endpoint selection and declared sample, unit, clock, provenance relations. It rejects incompatible grain/unit/basis or out-of-window/repeated clocks; it does not interpolate, fabricate, infer or silently fill endpoints. `analytical_rows` reconstructs the exact existing #211 input shape from those canonical rows alone. The operator compares all source and canonical identities, numbers, units, times, provenance joins and the complete analytical row projection, then independently invokes the unmodified #211 `core` method and `run_context` scorer. No new expected answer, biological data, alternate context, schema change or scoring method.

## Actual results and controls

| Check | Actual result |
| --- | --- |
| Strict / portable verified | 72/72 / 25/25 payloads |
| Canonical population | 1 study, 12 experimental vessels, 72 samples, 72 assays, 72 observations and 72 exact versions |
| Source-to-canonical preservation | 72/72 observations; 302 distinct supporting source record locators/digests verified; full #211 row projection equal |
| Independent scorer | **12/12** vessel peak answers matched |
| Maximum absolute error | `2.220446049250313e-16` in `10^6 cells/mL`, tolerance `1e-9` |
| Last required result hour | 120 |

The comparison is the same as the accepted #211 reference-complete baseline. It estimates a maximum at the six **observed** times (0, 24, 48, 72, 96, 120 h), not an interpolated or continuous maximum.

All eight deliberate negatives passed their expected failure/abstention checks. The following are local mutations of admitted evidence/selection in disposable databases, not newly generated biological data or newly qualified contexts.

| Control | Layer | Actual behavior |
| --- | --- | --- |
| Wrong source unit (`cell/mL`) | Source/semantic | rejected, no implicit relabeling |
| Wrong window (121 h) | Source/semantic | rejected, no broadened grid |
| Wrong grain (misassigned vessel unit) | Source/semantic | rejected, no conflated independent units |
| Wrong canonical unit | Representation | P0 validation rejected unqualified canonical relabeling |
| Missing one final measurement in projection | Source | 11 answered, one vessel abstained |
| Missing one final selected version, underlying 72 observations retained | Transformation/query | 11 answered, one vessel abstained; structural validity alone insufficient |
| Wrong analytical scale, with complete grid | Analytical | independently scored `failed`; 11/12 matched |
| Missing all final endpoints | Source | independently scored `abstained`; 0/12 compared, no forced answer |

The wrong canonical unit probe removes endpoint selection FKs in a separate disposable CDM before altering versions because DuckDB disallows updates to referenced parent rows. The normal loader never updates versions. The incomplete-source cases deliberately withdraw observations after exact verification; they are **not** evidence that the accepted source actually lacks them. The wrong numerical scale probe is intentionally injected at the analytical boundary, not a claim of failure in the unmodified worker. No control changes the freeze or persisted catalog evidence.

## Regression tests

Local verification also passed `python scripts/validate_catalog.py`, `python scripts/validate_corpus_interfaces.py`, `python scripts/generate_catalog_summary.py --check`, and the 36 targeted TERROIR tests with `TERROIR_P2_BUNDLE` set (including the actual private-frozen replay, four additional P2 contract tests, P0/P1 and historical assessment regressions). In a separate disposable checkout of accepted main, `python scripts/run_benchmarks.py` passed 14/14 and `python scripts/run_characterization_benchmarks.py` passed 11/11. The exact corpus integration test intentionally skips when no private bundle is provided; default CI still executes the P2 pin, field boundary and strict-gate regressions. This does not weaken the operator's strict replay requirement.

## P4 feedback (#276)

The [#34 independent registry](candidate-information-requirements.md) direct SQI-0001 route requires the measured endpoint, its observation link and unit identity, and the indicated timing, quantity/basis and missingness modifiers. The following feedback applies only to this route, with source revision/digest/target mapping in the P2 binding and preservation/control evidence in the replay record. It does not change #271, 66-role dispositions, MIAYBE coverage, burden or requiredness. `Existing/captured` means source evidence present and mechanically extractable in this particular generated corpus, not an assertion of field availability elsewhere.

| #34 role / #271 proposal where relevant | Source and acquisition evidence | Canonical representation / limitation | Independent evidence |
| --- | --- | --- | --- |
| `unit-id` / P001; `observation-link` | `studies`, `runs`, `samples`, `aliquots`, `assays`, `measurements` existing keys, explicit vessel grain and verified joins | exact study/unit/sample/assay/observation joins; aliquot lineage source-linked, not a separate CDM entity | 12 distinct vessels, 72 keyed observations; misassigned grain rejected |
| `endpoint-observation`; `measurement-unit` / P002 | Native measured `core-vcd` and declared unit, generator quantity definition; existing/captured | exact numeric/lexeme, local basis and `cell/L`; transformable via existing method to output scale | 72/72 intact, wrong unit rejected, unqualified relabel rejected, 12/12 scored |
| `sample-time` / P003; `time-origin` / P004 | `samples.sampled_at`, `studies.time_origin`, existing/captured | exact per-vessel elapsed hours, source and microseconds retained; no common absolute clock | all six expected time points per vessel; wrong window rejected; incomplete grid abstains |
| `release-time` / P007 | `assays.available_at` existing/captured | exact reported result availability, independent of collection; actual assay acquisition absent; retrospective route only | reported release preserved for 72/72; no prospective scientific validation |
| `method-id` / P006 | `assays.method` source label only | partial: source label retained, actual procedure revision/calibration unresolved, not a representational loss of provided evidence | no independent method/calibration conformance claim; capture actual procedure revision via qualified source linkage if later needed |
| missingness / grid completeness | exact source roster and accepted grid | transformation preserves all rows; absent endpoint or lost selection must not force answer | one-unit and all-unit abstention; distinguish missing evidence from CDM-query omission |

P4 can use `python scripts/check_terroir_corpus.py "$WORK/v1-corpus"`; the replay JSON is a safe aggregate for integration. Do not ingest this report, accepted references, or the verified private bundle into an analyst database or release it. #276 should reconcile these role-specific results with P1 and P3; preserve untested roles and reporting obligations, separate semantic/representation/transformation/analytical failures, and give bounded feedback to #37/#99. No additional SQI, biological substitution, full-portfolio/release claim or scope expansion is authorized.
