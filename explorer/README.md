# Catalog explorer

Download and unzip the `catalog-explorer` artifact from a successful **Catalog validation** GitHub Actions run you can access. Open `index.html` in a browser. To build it from a local checkout, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_explorer.py
```

Open `explorer/index.html` directly. The file bundles the catalog and can be used offline without a server. It includes the catalog content from the checkout it was generated from, so keep it within the same access boundary as the repository. After changing YAML, rebuild it. Do not commit the generated HTML. CI builds it for each run.

Select an objective in the sidebar, or open **Browse by objective** on a narrow screen. Each row shows the number of distinct canonical SQs that match the current search and filters and the number of distinct SQIs linked to those SQs. The selected objective narrows the results while the navigation counts continue to cover all objectives. Supporting questions are excluded. **All objectives** clears the objective selection and restores the collapsible objective groups when browsing. Use **Browse by** for an alternate domain grouping. Search results retain their relevance order. On mobile, press Escape inside the drawer to close it and return focus to the toggle.

Click an objective or scope bar or a coverage cell to set browser filters. Expand an SQ to inspect its signature, patterns and linked instances. Use the SQ or SQI fragment to share a link to a record within a copy of the explorer. Per-record source YAML links are relative to the local checkout and require that directory structure.

Scroll within the coverage matrix to see more domains while keeping objective labels in view. Focus the matrix region and use the arrow keys to scroll, or tab to a count and press Enter or Space to apply its objective and domain filters.

Open **Help** beside **Supporting questions** to see an example and learn why these questions have no Objective label and are counted separately from canonical SQs.

The overview shows **Evaluations planned** and **Synthetic evaluations run** as fractions of all evaluation records. Open the help on either tile with a click, tap, or Enter or Space while focused.

Use **Contribute to the catalog** above the overview to open the contribution guide or the appropriate GitHub issue form. These links require internet access from both the hosted explorer and downloaded HTML.

## V1 shared studies

In **Benchmark Explorer**, open **V1 shared studies** or use
`#benchmark-corpus`. Trace observed samples to runs and assays, compare
sampling with result availability and expand an evaluation context. Each
context has a stable link and identifies its template version. Follow
compatible SQ, SQI and EVAL links back to this build. The original V1
population stays fixed as review decisions and the live catalog evolve.
The [compatibility guide](../docs/explorer-compatibility.md) covers source
pins, display limits, withheld records and the regression commands.

Open **Prototype v1** or use `#benchmark-prototype` to compare measured FEED and MEDIA series, inspect four smoke outcomes and follow the scoped evidence links. See the [revision audit and screenshots](../docs/explorer-prototype.md).

## Offline search

Open **Help** beside the search mode for a short explanation of the search available in your build.

The explorer combines weighted lexical search with a small domain-specific concept embedding model. Exact SQ and SQI lookups and lexical evidence continue to work. The model maps curated phrases to shared concept dimensions and ranks canonical questions and their linked instance text by cosine similarity. It has no external weights, inference dependencies, or network requests. Coverage depends on the curated vocabulary, including for paraphrases that use unfamiliar terminology.

The embedded index records the format version, model license status, SHA-256 model revision, and SHA-256 digest of the indexed question and instance text. The repository model is under the repository's copyright terms, with public licensing pending institutional approval.

To save and reuse an index locally:

```sh
python scripts/generate_catalog_explorer.py --write-semantic-index /tmp/bioprocess-semantic.json
python scripts/generate_catalog_explorer.py --semantic-index /tmp/bioprocess-semantic.json
```

A supplied index with a mismatched input digest, revision, format, or vector integrity check triggers a warning and lexical search. Rebuild without the cache to refresh it. Use `--lexical-only` to generate the lexical explorer directly.

## Retrieval benchmark

Run `node tests/catalog_explorer.cjs` after building the explorer. It reports embedded index size, warmed per-query Node latency, and Recall@5 for the six original lexical fixtures and four curated paraphrases. Two paraphrases share no words with their canonical question. These targeted regression fixtures measure expected behavior on this catalog snapshot. Representative query accuracy still needs independent evaluation.

## GitHub Pages release

**Catalog validation** builds the project site on pull requests and tests it at the `/bioprocess-sq/` path. Both the site and the offline artifact rebuild the semantic search index from the current catalog and embed it in a self-contained `index.html`. Overview tile labels link to the corresponding YAML on GitHub. The coverage tile links to both the questions and instances YAML files. Hosted and downloaded builds use the build commit for overview links when available. A build without commit metadata labels its default-branch fallback. In downloaded builds, per-record source links remain relative to the local checkout.

The overview shows the version declared in the catalog YAML. Builds from a Git checkout also show the seven-character checkout SHA and the nearest reachable version tag (names starting with a digit or with `v` followed by a digit). When the tag points to an earlier commit, the explorer labels it as the previous release. Local builds can include uncommitted edits. Expand the commit line in the shared header or the pinned-catalog line in Scientific Review to select the full SHA, including offline.

### One-time setup for repository administrators

Complete this checklist once, after the lab approves public release. The workflow and the approved rights notice must be on `main` before the first deployment can succeed.

1. Confirm the repository contents and history are cleared for public release. Confirm the formal rights holders, years, attribution to Lewis CellLabs and the University of Georgia in Athens, and wording for copyright and reuse with the lab and the appropriate UGA office. Add the approved plain-text notice in `explorer/rights.txt` for the code, catalog, documentation, and generated explorer as applicable. The generator includes the notice in the footer. Preserve third-party notices and have the authorized maintainer add any approved license. [UGA intellectual property policy](https://research.uga.edu/documents/intellectual-property/)
2. In **Settings → General → Danger Zone → Change repository visibility**, select **Public** and complete GitHub's confirmation. Private Pages is unavailable for this repository. If organization policy blocks the change, ask an organization owner.
3. In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**. If this option is unavailable, ask an organization owner to check **Organization Settings → Member privileges → Pages creation** and the Actions policy. [GitHub Pages publishing settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
4. In **Settings → Secrets and variables → Actions → Variables**, add the repository variable `PUBLISH_EXPLORER` with the value `true`. In **Settings → Environments → github-pages**, restrict deployments to `main` if available and configure any required reviewers.

### Verify the first deployment

Once setup is complete, merging the workflow to `main` triggers the first deployment. If the workflow was already merged before setup was complete, open **Actions → Catalog validation → Run workflow**, select `main`, and run it. A designated reviewer can approve the `github-pages` deployment if required.

In **Settings → Pages → Visit site**, open the explorer signed out. Check search, filters, record fragments, and source links. Confirm the catalog version and commit SHA agree with the build recorded in Actions. The deployment job provides the site URL.

### Routine updates and recovery

Catalog changes merged to `main` rebuild and redeploy automatically after validation passes. If validation requires a generated summary or instance index refresh, merging the refresh triggers another run. If a release tag is pushed after deployment, or if you need to rebuild the latest catalog, dispatch **Catalog validation** on `main`.

Add **Open catalog explorer** to the repository README when the lab clears the announcement. The deployed project URL is publicly accessible and may be indexed.

In an SQI’s **Evaluation plan**, select the path beside **Dataset ref** to open
the exact file on GitHub. The link uses the build commit when available and
falls back to `main` otherwise. Opening GitHub requires an internet connection.
The downloaded explorer itself works offline. Evaluations without a dataset
show **No dataset linked**.

## Benchmark Explorer

[Benchmark progress](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark) opens the frozen V1 overview. Choose **Failed**, **Unsupported** or **Unsuitable** to find different kinds of gaps. **Coverage by group** compares a selected measure within each objective or domain. Choose SQs or SQIs and select a bar to see the matching instances. The summary and chart always describe the full portfolio. Filters below them narrow the table.

**Study assignments** shows one row per pinned SQI, with its primary design, current evidence and scope-specific limitations. Follow **Data & plots** for a fixture or **Run & reference** for an individual execution. An SQI can have both a pass and a failure. A decision for the interface example cannot qualify a prototype. **Revisions** gives the source and frozen commits, build time and evidence digests. See the [count definitions, screenshots and regression notes](../docs/benchmark-progress.md).

Use the sticky **SQ Explorer** and **Benchmark Explorer** tabs to switch views.
Use Left/Right or Home/End while a tab has keyboard focus. Both explorers keep
their search and filters as you switch. Existing SQ, SQI, dataset and evaluation
fragments select the relevant tab and open the linked record, even if the current
filters exclude it. Back and Forward revisit those links and tab selections.

You can also choose **Open Benchmark Explorer** from the catalog overview or
**Inspect benchmark evidence** from an SQI. Search by dataset, SQ, SQI, evaluation ID,
question, objective or domain, then filter by evidence and source. Expand a
dataset for observations, design balance, variable ranges and missingness.
Plots and raw rows use a bounded preview, and tables report full-file summary
statistics where available. Open the related SQI from its evaluation detail.
Share a fragment such as `#benchmark-fixture-SQI-0001` or
`#benchmark-EVAL-0001` with a copy of the same hosted or offline explorer.

Open **Shared-study coverage plan** for the frozen V1 proposal. The filters
show planned, partial and unsupported assignments with pinned SQI and EVAL
links. Historical fixture evidence is labeled separately from the shared-study
design. The [coverage design](../docs/shared-corpus-coverage.md) documents
the scientific rationale and the review checkpoint.

The same build command and **Catalog validation** artifact include this view.
See the [benchmark manifest and evidence guide](../benchmarks/README.md) for
data access, provenance, and how to refresh results after changing inputs.
In an evaluation, expand **Scientific qualification evidence** to review the
pinned dataset/SQI pairing, criteria, diagnostics, and separate human review
status. The same read-only evidence appears in Scientific Review packets.
See the [qualification rubric](../docs/benchmark-qualification.md).

Below the pinned overview, **Catalog datasets and evaluation plans** shows live dataset types, family bars and a switchable SQ /
SQI coverage matrix. The numerator counts catalog questions with an
available linked dataset independently of execution status. The denominator
counts all catalog questions in the cell. Multi-domain membership and
multi-family dataset tags are non-additive. Select a family or matrix cell
to browse matching datasets and gaps. The dataset cards show observed
variables, design, independent-unit counts where known, and available
evidence. Expand a card for full statistics, the bounded observation
preview, provenance and links back to the SQ Explorer.

Open **Help** under an overview tile to see how its count is calculated.
Select the count to browse the matching records. Coverage counts open distinct
SQ or SQI links. The unit count opens only the files that contributed to it,
with the unit identifier and count in each dataset's design details. Evidence
counts can include evaluations with unavailable datasets. Use **Clear
filters** or a view button to leave the tile's results.

Use **Evaluations with data** for recorded or missing execution evidence on
available datasets and **Coverage gaps** for planned evaluations and those
without available data. Search matches all entered terms across the
catalog and manifest text using case-insensitive lexical matching. The
completeness view compares column presence with datasets in the same
families, and reports missing cells and undeclared unit metadata.

[Review screenshots](../docs/images/benchmark-dashboard-review.jpg) show the previous landing page, the redesigned dashboard, and two fixture drill-downs.

## Scientific Review Explorer

Build the explorer and generate the repository's four-record inspection packet from the same checkout.

```sh
python scripts/generate_catalog_explorer.py --output /tmp/catalog-explorer/index.html
python scripts/generate_review_packets.py review/example-review-manifest.yaml --preflight > /tmp/catalog-explorer/review.json
```

Open `index.html` directly and select **Scientific Review**, then **Open review packet**. Use a local offline copy for nonpublic packets and drafts. Both the Pages and downloadable builds ship the workspace with an empty queue. The file picker reads the packet into memory. No packet or draft is uploaded or written into the catalog. Keep the JSON files outside the published site and its artifact. Generate a new packet using the [review guide](../docs/catalog-review.md) for a different scope or revision.

### Maintainer inspection checkpoint

1. Open the sample packet and confirm its named session, catalog version, seven-character pinned SHA, and four pending records. Expand the pinned-catalog line to verify the full SHA. Filter by `forecasting` or by the `recorded-overlap` finding rule. The progress counts cover the loaded queue even when filters hide a row.
2. Open `SQ-0127` from the queue. Compare its canonical signature and the `SQ-0128` preliminary assessment. Try setting a disputed relation and entering a rationale. Open **Review this instance separately** to inspect `SQI-0132` and its planned evaluation. Set a draft deferral and add a rationale.
3. Inspect `SQI-0001` separately and compare its executed-synthetic result with the planned evaluation. Select **Download draft JSON**, reload the explorer, reopen the packet, and import the draft. Verify the restored deferral and disputed pair. The `#review-SQI-0132` fragment opens that record once the matching packet is loaded, including when the current filters hide it.
4. Share feedback about the evidence, decision controls, or export contract on the pull request before [#61](https://github.com/lewiscelllabs/bioprocess-sq/issues/61) integrates validated decision application. Keep draft files with the authorized reviewers.

[Queue screenshot](../docs/images/scientific-review-queue.png) · [Decision controls screenshot](../docs/images/scientific-review-decision.png)

### Draft exchange with decision application

The workspace accepts the v1 JSON preview from the packet generator, including its optional preflight results. A packet with evidence drift opens for inspection with decision controls disabled. Decisions for an SQI with withheld evidence are disabled. The browser uses the revision check recorded by the generator. Regenerate the packet from Git to check for subsequent repository changes.

The v1 draft envelope has the following fields.

| Field | Value |
| --- | --- |
| `schema_version` | `1` |
| `review_name`, `catalog_version`, `source_sha` | Exact packet session name, catalog version and full source SHA |
| `scope_ids` | Sorted IDs of the loaded queue, including for a packet filtered at generation time |
| `decisions` | Array of entries sorted by record ID |
| Decision entry | `record_id`, `record_type` (`SQ` or `SQI`), `reviewer`, `date` (ISO date), `decision`, `rationale`, `evidence`, `exclusions`, `objections`, `equivalence` |
| `decision` | Both SQ and SQI support `pending`, `reviewed`, `deferred`, `approved`, and `rejected`. Changes to an existing approval require separate human adjudication. |
| `equivalence` | An SQ-only array of `candidate_id`, `relation` and `rationale` for related SQs. Relation can use the admission vocabulary, `deferred` or `disputed`. |

Rationale, evidence references, exclusions and objections are plain text fields. Use **Save progress** to resume unfinished work. **Download draft JSON** requires completed decision fields for every edited record. Import checks the envelope, record types, named reviewers, dispositions and pair membership. It adds drafts together when entries are disjoint or identical and rejects conflicting edits without replacing them. A reviewer name records attribution. The [catalog review guide](../docs/catalog-review.md#submit-scoped-decisions-through-github) covers validation, Git-backed audit records, and authorized application. Keep decisions within the intended audience and use the original manifest to verify authority and scope. Follow the [release checklist](../docs/catalog-review.md#release-checklist) to preview a candidate from the exported drafts and inspect the version, statuses and patch provenance offline.

Each JSON file is capped at 5 MiB with bounded depth, value count and individual strings. For larger reviews, generate explicitly scoped offline batches or serve a cleared hosted bundle with on-demand evidence files. The default Pages build accepts local packets. See the [large-review guide](../docs/catalog-review.md#review-a-large-catalog-scope) for both workflows. The queue supports up to 1,000 rows. Drafts stay in memory across tab navigation. Download them before closing or replacing the packet.

## Edit explorer copy

Edit [messages.yaml](messages.yaml) to revise English UI copy for both
explorers. Rebuild the HTML to see the changes. The Catalog validation
workflow watches `explorer/**` and rebuilds both the downloadable artifact and
the Pages entry point when the catalog changes.

Use a stable `topic.purpose` key based on where the message is used. Keep help
copy concise and put longer explanations in the
[catalog review guide](../docs/catalog-review.md),
[methodology](../docs/methodology.md), or
[benchmark evidence guide](../benchmarks/README.md). Keep link destinations and
markup in the template or browser code. External guide links require connectivity.

- For plain text, add a YAML string. Reference it with `@@MSG:topic.purpose@@`
  in a template text node or quoted label attribute, or with
  `message("topic.purpose")` in JavaScript.
- For dynamic text, use a `text` value with named slots such as `{count}` and a
  `parameters` mapping such as `{count: number}`. Use `formatMessage` with
  a named argument object. Supported types are `text` and finite `number`.
  Use separate singular and plural messages where the existing UI inflects
  counts. Keep the corresponding case selection in JavaScript.
- Keep keys literal at call sites so the builder can check every reference.
  Render text through `textContent`, text-node insertion, or safe attribute
  assignment. The build validates YAML structure, duplicate keys, slots,
  missing references, and unused entries. The formatter checks arguments at runtime.

The refactor adds readable SQ evaluation status labels and singular SQ/SQI
count labels where those counts are displayed. Evidence filter option values
use stable codes. An evaluation plan, a listed execution, a verified pass,
dataset qualification, and human catalog approval describe different evidence.
The build still draws scientific records and vocabulary, dataset metadata,
review and qualification values, schema-derived field names, and identifiers
from their source data. Numeric ranges and separators remain presentation
syntax. The approved legal footer remains in `rights.txt`.

From the repository root:

```sh
python -m unittest discover -s tests
python scripts/generate_catalog_explorer.py --output /tmp/catalog-explorer/index.html
node tests/catalog_explorer.cjs /tmp/catalog-explorer/index.html
npm install --no-save --no-package-lock playwright@1.58.2
npx playwright install chromium
node tests/catalog_explorer_browser.cjs /tmp/catalog-explorer/index.html
```

Run the browser checks with `--lexical-only` on the generator to exercise the
alternative search help. The Catalog validation workflow also exercises the
Pages project path and revision-pinned links.

### Hosted scientific review

On GitHub Pages, open **Scientific Review** and click **Load catalog** to open the public SQ and SQI queue across all dispositions for the deployed commit. Select your decisions with **Submit for review**, then create the prefilled GitHub issue. An Action validates the decisions and posts the pull request link or validation feedback. See the [review workflow and repository setup](../docs/catalog-review.md#review-the-current-catalog-on-github-pages).

Open **Media formulation and feeding studies** or use `#benchmark-media-feeding` to view development-block plots for factorial, dose, fixed-total mixture and matched-feed timing cohorts. The [study guide](../docs/media-feeding.md) describes the controls, fixture and confirmation boundary.

## MIAYBE capture and scientific reuse

<a id="offline-miaybe-capture"></a>

The synthetic-only dashboard (#285/#287) is included in the normal Pages
build and remains opt-in for catalog-only offline builds. Select **MIAYBE
capture**, then **Try MIAYBE — five-minute walkthrough**. It begins with the
actual SQI-0001 question and the accepted six-timepoint synthetic example:

1. **Capture:** inspect the prefilled vessel, elapsed time and viable-cell
   density. Switch between the accepted long (days, million cells/mL)
   and wide (hours, cells/L) source layouts. Edit cells, use the blank
   manual grid or import a registered CSV; document source context using the
   matching dictionary or explicit local declarations. Unknown is not zero.
2. **Harmonize:** compare original times and values with the canonical
   measurement records qualified by the existing mapping.
3. **Validate:** inspect acquisition counts, recorded gaps and conditional
   reporting states. The browser preview only checks source shape and values.
4. **TERROIR:** trace vessel, sample, assay, observation and selected version.
   Expand the canonical records and pinned query for technical details.
5. **Answer:** inspect the observed peak, measurement profile and independent
   comparison. Back and Next navigate; Reset walkthrough restores the first
   example. Any change to exact source bytes or declarations clears the replay
   unless it matches another accepted input. To actually execute a new
   synthetic request, expand **Advanced — export and execute locally**, export
   the JSON, and run the displayed command in a full checkout.

The **Scientific coverage summary** separates the historical conditional
conditional any-instance SQ projection from independently recovered,
abstaining and untested SQIs (see the [generated evidence summary](../README.md#current-catalog-and-v1-evidence)). It links to the full coverage and
portfolio evidence. The six composition examples and **General reporting
specification — draft preview** are separate expandable sections.
The general draft is not a registered execution request. See the [scientific
reuse handoff](../docs/scientific-reuse-handoff.md) for execution, full coverage,
burden and elbow reassessment, and disclosure boundaries.

```sh
python scripts/generate_catalog_explorer.py --lexical-only --miaybe-capture --output /tmp/miaybe.html
# Open /tmp/miaybe.html locally, choose MIAYBE capture.
```

In the separate general reporting form:

- **Capture:** load the clearly illustrative SQI-0001 CSV (one vessel, registered
  grid, made-up measurements), import a local ordinary CSV (128 KB, 200 records,
  60 columns maximum), or manually enter measurements. Mapping to the six
  baseline roles (observation, actual independent vessel, sample, assay, elapsed
  time, value) is explicit. Enter **documented** reusable quantity, units, basis,
  source identity/revision and clock context; don't apply shared declarations to
  heterogeneous sources. A new source clears old context; source edits invalidate
  the previous preview. Empty numeric values are missing, never zero.
- **Harmonize:** inspect original mapped values and separate missing-measurement,
  identity/linkage, and numeric/time gaps. The form reads the finalized
  `review/miaybe-proposal/provisional-specification.json` definitions (including
  their typed object/array/union/enum schemas, condition flags, entity grain and
  final acceptance checks) and the pinned #271 reporting-interface schema and
  common/pathway checks at build time. No second field registry. Review automatic
  candidate occurrences by actual key; a shared vessel/clock is represented once,
  not once per measurement. Conflicting shared claims remain unresolved.
  Local route terms are drawn from the accepted SQI-0001 pilot binding; custom
  terms retain original text and require qualification. Other roles can be
  reviewed at their specified grain using a known target key. No record is
  created for an unknown target identity. Conditional applicability and
  unknown/unavailable/withheld/not-applicable are distinct. Manual known-value
  entry is gated by evidence-backed review of all four nonmanual paths.
- **Validate:** the client provides a bounded typed-value and assertion-state
  preview, using the finalized role checks plus #271 rules. Actual evidence
  references are not resolved or verified; user declarations are not proof of
  semantic equivalence. Counts are draft information occurrences by pathway,
  not independently validated facts or estimates of time savings. Unreviewed
  roles and source context remain gaps; reporting cannot turn missing
  measurements into data. Export the local JSON draft (no network, persistence
  or execution).
- **TERROIR / Scientific answer:** inspection of expected pilot target bindings
  and the registered SQI-0001 estimand, deliberately **not executed**. Neither
  canonical database rows nor scientific results are fabricated. The final
  execution, actual row/query inspection and independent answer comparison are
  provided by #287 in the registered workflow above, using #284/#286; the general draft remains separate.

### High-value scientific question compositions

Expand **High-value scientific question compositions** in the same
dashboard. Select any of the six advisory use cases, trace constituent SQ/SQI
and EVAL links, inspect dependencies, registry requirements and scoped evidence.
The broader question is not established even if a constituent has a verified
fixture result. See the [composition mapping, evidence boundary and manuscript
handoff](../docs/composition-demonstrator.md). No extra capture or execution mode
is introduced.

### Capture-draft adapter boundary for #284/#287

The browser export is `miaybe-capture-draft.json`, version
`0.1.0-capture-draft`. It is an analyst-side UI envelope, **not** a validated
backend execution request. It exposes the selected `sqi_id`, specification and
interface versions and SHA-256 pins; `source` includes original headers and
string cells (logical CSV record order), explicit column mapping, source
artifact/revision and reusable context; `claims` use the existing #271 claim
shape with final MIAYBE role keys, exact target grain, status, applicability,
typed value, pathway, evidence and expected candidate disposition. The
`reporting_preview` contains mapped original records and separate gap codes and
claim dispositions. The `execution` slot is always null. No reference values or
operator data are embedded.

The stage component has explicit local capture, harmonize, validate, TERROIR and
answer panels; #287 provides a bounded registered-source editor exporting the exact #284
input contract; only actual Python validation and execution provides a
canonical result or abstention. The broader generic reporting draft is not
a qualified #284 request. Do not send the draft's client preview or its user-supplied
evidence assertions as authoritative outcomes. The #284 interface was requested
on that issue early; this UI envelope keeps the translation localized and is not
a competing CDM/request contract. No deployment, user accounts, unrestricted
uploads, real data, external term resolution or production ingestion.

Tests:

```sh
python scripts/check_reporting_specification.py
python scripts/generate_catalog_explorer.py --lexical-only --output /tmp/explorer.html
node tests/miaybe_capture.cjs /tmp/miaybe.html
node tests/miaybe_capture_browser.cjs /tmp/miaybe.html /tmp/explorer.html
# Normal hosted build (no capture flag):
python scripts/generate_catalog_explorer.py --lexical-only --catalog-source-base "https://github.com/lewiscelllabs/bioprocess-sq/blob/$(git rev-parse HEAD)/catalog/" --output /tmp/pages/index.html
node tests/scientific_reuse_browser.cjs /tmp/pages/index.html /tmp/miaybe-preview
```

The model test replays all 24 finalized illustrative disposition cases without
bundling them into the UI, plus CSV, identity, missingness, custom terms, clock
conflict and typed input negatives. The browser test runs with the existing
Playwright dependency and checks the five-stage keyboard flow, CSV import, manual
grid, conditionality, fallback gating, mobile width and download. Use
`CHROMIUM_EXECUTABLE_PATH` only to test against an available local Chromium;
CI uses the existing Playwright browser.
