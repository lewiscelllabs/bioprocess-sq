# Explorer compatibility and disclosure

## Which revision am I seeing?

| View | Population and evidence | Link behavior |
| --- | --- | --- |
| SQ Explorer and the existing fixture dashboard | Catalog at the build SHA, with current review statuses, evaluation plans and separately verified results | Keep `#SQ-0001`, `#SQI-0001`, `#benchmark-EVAL-0001` and `#benchmark-fixture-SQI-0001`. Hosted catalog links use the build commit. Offline per-record links remain checkout-relative. |
| Scientific Review | Public scope, prior public decisions and digest-checked chunks at that same SHA | Load catalog checks both the source and comparison SHA. A packet with evidence drift is read-only. Pages also disables drafting and import for local packets compared against a different build. Offline sessions retain their own explicit comparison revision. |
| Benchmark Explorer → V1 shared studies | Frozen SQ/SQI intent and original EVAL links at [95b6d11](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog), illustrative [#212](https://github.com/lewiscelllabs/bioprocess-sq/pull/212) inputs at the [#221 migration](https://github.com/lewiscelllabs/bioprocess-sq/commit/722cd85a43c190a1d5ab54ef81e25770edbcbac7) | Use `#benchmark-corpus` or **Link to context**. Compare the frozen and preview source links with the current build. External source links require a connection. |

The [pin reader](../scripts/frozen_portfolio.py) verifies the full V1 commit, catalog tree, version and distinct IDs. It reads all four frozen collections from Git. A same-size replacement cannot change membership. The [adapter](../scripts/explorer_corpus.py) compares canonical records, their patterns and each instance, ignoring review metadata and operational status. Added records stay outside V1. Missing or changed intent, parent changes and broken reciprocal links disable live shortcuts. A changed evaluation retains the compatible SQ/SQI links and suppresses the live EVAL shortcut. A supersession needs explicit adjudication, never an automatic redirect.

The [prototype evidence audit](explorer-prototype.md) covers the separate `benchmark.prototype` view, its disclosure rules and the scoped qualification links. Counts for the illustrative interface below apply only to that example.

## Public browser contract

The build embeds `benchmark.corpus` alongside the legacy version 2 dataset index. Its version 1 format is a read-only display contract. Scientific owners retain the source records. In particular, the full study plan in #200 has a different scope from this binding example.

| Field | Meaning and limits |
| --- | --- |
| `state` | `ready`, `unavailable` for missing history or preview inputs, or `stale` when the reviewed input digests no longer match. Withhold records on failure. A contradictory pin fails the build. CI needs full history. |
| `pin`, `source`, `schema`, `comparison` | Frozen catalog identity and denominators, independently pinned pilot commit and source schema, and counts of additions and affected historical records. |
| `preview` | Total observations and at most 25 joined rows. Each row names study, campaign cohort, arm, run, sample, assay, variable, value, unit and both clocks. The timing bars share a day scale. They never compare values across assays. |
| `contexts[]` | Unique opaque fragment, SQ/SQI/EVAL, live-link state, explicit study assignments, template and version, required input names and reference properties. The pilot derives a stable fragment from the binding ID. IDs have no access-control function. Keep identifiers stable across reorderings and version evidence separately. |
| `mapping`, `available`, `qualification.status`, `execution.status` | Proposed or unsupported mapping, availability of a linked dataset, scoped scientific assessment and computational outcome respectively. Pending, provisional, qualified, limited, unsuitable and unsupported are separate from planned, missing, unverified, verified pass and verified fail. Catalog approval remains independent. |
| `coverage` | Distinct SQ and SQI numerators per stage over the V1 pin. A repeated context adds no extra question. Count verified failures as executions. No pass implies qualification. Compute totals before limiting previews in larger integrations. |

The pinned example uses template schema `0.3.0` inside the original `0.1.0-stub` corpus manifest. Only required analyst inputs are displayed. The adapter accepts only `protocol-only` bindings with no dataset. The separate executable contract in `benchmarks/evaluation/` supplies no results to this example.

The example has three planned contexts for two distinct SQs and two SQIs. Both comparison contexts identify FEED via their arms. The forecast binding specifies no study. Matching a phosphate observation does not authorize that join. Day 3 sampling with day 4 availability cannot supply a day 3 predictor. The two campaigns and four runs illustrate linkage only. They do not meet the replication requested by SQI-0099. All three bindings lack linked datasets. There are zero verified shared executions or qualifications. The reference summary describes required checks only, with no case-level assessment or inferred answer.

Keep each pilot payload within 32 KiB and each preview table within 25 records. These provisional limits align with #201. No molecular matrix values are shipped here. Use shape metadata first and cap any future cleared thumbnail at 16 rows by 16 features, with units and truncation explicit. Legacy CSV limits remain [documented separately](../benchmarks/README.md). Each review file remains bounded at 5 MiB.

### Distribution boundary

- Read only the two named pilot inputs whose bytes match the pinned #221 manifest. The adapter never opens an oracle asset. It emits selected fields, excluding parameters, binding and reference names, case labels, partitions, scoring rules and free-form runner notes. A new manifest alone cannot grant public clearance.
- The [legacy disclosure helper](../scripts/explorer_disclosure.py) retains the already public V1 fixture answers for matching plans and recorded values for matching verified result rows. Changed executed plans and results require explicit clearance before publishing scores. Public protocol prose and public CSV columns still need human clearance. Keep private metadata, labels and crosswalks out of those sources. Public IDs must be safe to disclose.
- Redact restricted instances before indexing search text. The hosted review builder uses its own public manifest, excluding restricted evidence and private drafts. Only same-build hosted packets offer pilot shortcuts. A shortcut adds no evidence to a decision or to the intake payload.
- Enforce access separately on runner storage and credentials. Neither a directory name, a digest nor a collapsed HTML control protects data. Never copy full source directories into the Pages artifact. A disclosure test injects synthetic sentinels into a disposable clone and inspects standalone HTML, hosted HTML, search JSON, review manifest, index and chunks.

### Integration owners

| Owner | Incremental integration |
| --- | --- |
| #213 | Shared navigation hooks, version checks, display limits, disclosure checks and compatibility tests. Keep copy in [messages.yaml](../explorer/messages.yaml). |
| #200 | Complete portfolio mapping, sequencing, objective/domain filters and unsupported gaps. Keep proposed counts distinct from evidence. |
| #201 and #202 | Typed relationships, shapes, mechanism summaries, calibration evidence, units and measured budgets. |
| #49 and #203 | Versioned templates, public parameter and eligibility summaries, reference and split summaries. Supply separate public property assessments only where disclosure is safe. |
| #32 and #33 | Scoped qualification diagnostics and separately fingerprinted execution evidence. Preserve current review status. |
| #204, #30/#210 and #199/#211 | Exercise actual integrated inputs, scale out, then qualify and execute. Repeat the three-view checks at each handoff. |

Add a feature-specific source adapter and tests beside the existing ones. Reuse the display fields when semantics match. Introduce a new projection version for incompatible changes. The production pagination strategy, release clearance for reference summaries and final accounting across datasets remain with the named owners.

## Baseline and verification

On December 11, 2026, [Catalog validation run 48902217676](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/48902217676) had succeeded. A live Chromium check at [Pages](https://lewiscelllabs.github.io/bioprocess-sq/) found the same build and review SHA as main, `f5904867e01588643bd6660cebfb30066b66522d`. Opened SQI-0099, the first fixture, Load catalog and the first SQ evidence chunk. The configured route was the private review intake. No submission was made.

- Generated summary and public site agreed on 10 objectives, 22 domains, 52 patterns, 221 SQs (203 upstream and 18 extensions), 286 SQIs and 286 plans. The supporting record is separate. All SQs had instances.
- There were 25 browsable public fixtures covering 25 SQs and 25 SQIs, 25 verified synthetic passes and 261 planned evaluations. Public scope included 214 pending and 7 reviewed SQs, plus 279 pending, 6 reviewed and 1 deferred SQI. No approved or rejected records.
- Local regression at `3598a6503d68da5879c62f0efa92e5ce04e0e1c6` used Python 3.12.16, Node 24.24.0, Playwright 1.58.2 and headless Chromium 143.0.7499.0. Standalone, lexical-only and project-path browsing passed at 320, 390 and 1280 px. Private route, save, import and prefill passed under interception. The pilot occupied 3,242 JSON bytes. The hosted HTML was 1,533,878 bytes. CI records the current screenshot in the **explorer-corpus-preview** artifact.
- Live verification of a new deployment requires a successful main push after review. Record its Actions URL and SHA, compare the header, review source and public queue with that commit, follow both pilot and legacy links, verify the V1 denominator, and inspect the configured private form destination without submitting. Invited Read access (#118) and human acceptance (#196) remain separate.

### Repeat locally

From a full checkout with the [browser prerequisites](../explorer/README.md#edit-explorer-copy), use a fresh temporary directory. The workflow also exercises historical packets and large reviews.

```sh
python scripts/validate_catalog.py
python scripts/generate_catalog_summary.py --check
python scripts/validate_corpus_interfaces.py
python -m unittest discover -s tests
out=$(mktemp -d)
sha=$(git rev-parse HEAD)
base="https://github.com/lewiscelllabs/bioprocess-sq/blob/$sha/catalog/"
intake=lewiscelllabs/bioprocess-sq-review-intake
python scripts/generate_catalog_explorer.py --output "$out/offline.html"
node tests/catalog_explorer.cjs "$out/offline.html"
node tests/catalog_explorer_browser.cjs "$out/offline.html"
python scripts/build_hosted_review.py "$out/site/review" --source "$sha"
python scripts/generate_catalog_explorer.py --hosted-review --review-intake-repo "$intake" \
    --catalog-source-base "$base" --output "$out/site/index.html"
EXPECTED_BUILD_SHA="$sha" CATALOG_SOURCE_BASE="$base" node tests/catalog_explorer_browser.cjs "$out/site/index.html"
node tests/corpus_browser.cjs "$out/offline.html" "$out/site" "$out/screens"
node tests/hosted_review_browser.cjs "$out/site" "$intake"
python scripts/generate_catalog_explorer.py --lexical-only --output "$out/lexical.html"
node tests/catalog_explorer_browser.cjs "$out/lexical.html"
```
