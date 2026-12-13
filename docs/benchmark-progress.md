# Reading benchmark progress

Open [Benchmark Explorer](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark) or the [downloaded build](../explorer/README.md#benchmark-explorer). The first view covers the frozen scientific portfolio. The catalog dataset browser below it can reflect later admissions.

![Hosted project-path build showing V1 design, computation, suitability and objective coverage](images/benchmark-progress.png)

## What the counts mean

| Measure | Interpretation |
| --- | --- |
| Design | One primary assignment per pinned SQI. An SQ counts once per matching category, even when several instances match. An SQ can span categories. Domains can overlap. The proposed study name does not identify the dataset used by a run. |
| Shared data | A compatible public study context must explicitly report availability. Study totals use distinct linked study IDs. Preview measurements, proposed assignments, older fixtures and prototype cohorts do not establish production coverage. |
| Executable | An available executable catalog fixture, an explicitly executable context or a context with a verified outcome. Each source card counts its own contexts. Different sources can use the same data. |
| Recorded | At least one verified pass or failure, including a matched or failed prototype smoke check. Abstention describes what the method did. Rejection describes what the scorer did. Either can overlap an outcome. The summary deduplicates SQs and SQIs across all sources. |
| Suitability | Current dataset assessments apply only within their stated scope. The controls for SQI-0099 concern the interface stub. Prototype limitations stay with the walkthroughs. Pending includes pending contexts, which can coexist with another dataset's assessment or with no assessment record. No category grants M4 eligibility. Human adjudication is deferred to V2. |
| Missing or stale | A missing run has no verified outcome in this build. A stale instance link, result or assessment excludes the affected evidence. An entire unavailable adapter is flagged on its source card because the withheld records cannot be attributed to individual SQIs. |

Select **Failed** to compare the interval miss and scorer rejection. The linked fixture assessment in the first row does not cover either pilot run. Select **Abstained** to see the disputed forecast control. Select **Unsupported** to see the design limitation even when a run is missing.

![Offline failure drill-down showing separate passed and failed outcomes, a limited fixture and missing assessment](images/benchmark-failures.png)

[Phone screenshot of an unsupported assignment with missing execution evidence](images/benchmark-gaps.png)

## Update and verify

The [builder](../scripts/generate_catalog_explorer.py) checks frozen scientific content and reciprocal evaluation links before attaching live evidence. The [browser](../explorer/progress.js) groups the existing public benchmark index at load time. It reads the shared design, available catalog fixtures, execution pilot, [prototype](explorer-prototype.md), shared contexts and scoped qualification records. No second index, live API, private review data or raw reference files are required.

A normal Pages rebuild picks up newly cleared rows from these adapters. Preserve their [disclosure and version checks](explorer-compatibility.md). New source formats and changes to locked evidence require adapter review before display. An updated file alone cannot grant clearance. The public data digest is SHA-256 over Python's sorted compact JSON serialization of the benchmark object, excluding the build clock. Changes to that projection can change the digest even when pass counts stay fixed.

The live baseline on December 12, 2026 was `fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d`. Its fixture totals showed zero failures even though EVAL-0122 included a rejected pilot answer. The screenshots above use the dashboard integrated with #240 at main revision `e7f2523`. Local Pages and offline builds produced the same public data digest, `f1fda88a0e97b7f3c7f0a1f86e64df033b754744a1205b05312a80f808ef9630`. The integration check exercised the complete browser payload across 511 files.

Run the [existing reproduction commands](explorer-compatibility.md#repeat-locally) in a fresh full clone. The corpus browser harness runs [progress checks](../tests/progress_browser.cjs) for both delivery modes, including keyboard activation, 320/390/1280 px layouts, links, filtering and simulated revision changes. Its screenshot directory is included in the existing CI preview artifact. [Build tests](../tests/test_explorer_progress.py) cover revision drift, a missing preview and unchanged scientific content.

**Live deployment verification remains open.** After maintainer merge and successful Pages deployment, compare the deployed build and review SHA to the Actions run. Check the overview against that run's downloadable artifact, follow the failed run and prototype links, return to the SQ and confirm the private handoff destination without submitting.
