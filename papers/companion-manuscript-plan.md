# Companion manuscript and figure plan

The [manuscript draft](companion-manuscript.md) incorporates the accepted V1 evidence and the December 16 refinement. Final MIAYBE and TERROIR findings await the joint review of the specification and the representational assessment. [#99](https://github.com/lewiscelllabs/bioprocess-sq/issues/99) · [Gate acceptance](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178)

## Manuscript structure

| Section | Status | Review focus |
| --- | --- | --- |
| Introduction and related work | Drafted | A transferable method for discovering an MIS and co-designing its CDM. Retain competency questions and DATS, empirically informed standards, machine-actionable reporting, retrieval ablation and cost-sensitive selection as precedents. |
| Methods | Drafted | Independent derivation, three evidence tiers, stakeholder rubric, complete-route coverage, shared semantics, and conditional reporting burden. Retain instrument provenance and the distinction between deterministic replay and model-assisted curation. |
| Results through scoped V1 and the PI figures | Drafted | Separate catalog-wide candidate roles, mechanism tests, scoped synthetic tests and assumption-based projections. Use the frozen denominators and preserve negative, inapplicable and unresolved outcomes. |
| MIAYBE and TERROIR results | Preliminary profile described | Insert authorized TERROIR mappings, applicable round-trip or blocked outcomes, uncertainties, and MIAYBE revisions after feedback. Distinguish data capture and semantics from warehouse representation, transformations, access and analytical adequacy. |
| Discussion and limitations | Drafted through accepted evidence | Preserve the linked biological simulator as the worked example. Scope findings to tested regimes, reference limits and reporting-cost assumptions. Discuss V2 experimental validation and the prospective workforce implication in [#125](https://github.com/lewiscelllabs/bioprocess-sq/issues/125). |
| Abstract conclusions and final recommendations | Pending feedback | Synthesize the results of the joint review and agree the scope of the resulting MIAYBE proposal. |
| Supplement and availability | Evidence pins and replay documented | Finalize source attribution, admissible examples, author contributions, institutional rights and the data/code availability statement before submission. |

The *analytical* tier derives candidate requirements for the full catalog. The *mechanism* tier tests selected information dependencies in finite known-answer fixtures. The *synthetic corpus* tier replays eligible tasks and controlled withdrawals on linked simulated studies. For the worked application, reviewed harmonization and preservation evidence must accompany a demonstrated portfolio route. Field incidence only records participation in a candidate set. Any-instance coverage, all-catalog-instance coverage and normalized fractional within-question utility capture different aspects of the portfolio. Retain the accepted weighted any-instance objective and present fractional utility as a candidate objective for later optimization.

Review proposed obligations against priority, burden and information substitutability. Weights are provisional and compressed. Burden assumptions are role-level proxies. Availability sensitivity changes the achievable projection and can move the knee. The CDM should handle relevant information when available. The reporting specification can then favor native or automatically captured records, linked evidence or validated derivation, with manual reporting or further measurement where scientifically justified.

## Figures and captions

| Manuscript placement | Caption draft and evidence boundary |
| --- | --- |
| Figure 1 · Question-driven MIS and CDM co-design | Scientific questions specify the evidence needed for reuse. Candidate requirements and alternative pathways inform a shared semantic model. A provisional MIS and CDM representation undergo scoped harmonization and preservation tests. Findings inform reporting-burden decisions and the next iteration. Conceptual schematic. |
| Figure 2 · Catalog and research priorities | Patterns, canonical questions, instances and evaluations connect scientific intent to a concrete test. Show the different denominators for the catalog (221 SQs and 286 SQIs) and the literature sample (308 eligible study clusters). Separate study recurrence from the provisional stakeholder composites and show known and unknown scores by dimension. |
| Figure 3 · Linked bioprocess simulator and evidence | Show shared entities, distinct experimental units, assay collection and release, and separate analyst and scoring views. Pair the 120-hour starvation characterization example with the matching baseline and fixed-method abstention on endpoint removal. Retain 4 eligible, 3 limited, 276 pending and 3 unsupported pairs in the accounting. Use only the approved public projection for any trajectory or data display. |
| Figure 4A · Ranked candidate information counts | At each canonical SQ, show the range across its instances of the smallest candidate role counts among declared routes. The range describes the catalog instances. Flag unresolved and conditional roles. Scoped tested requirement counts are unavailable for the 286 catalog instances. Reuse the accepted SQ-requirement-count PDF. |
| Figure 4B · Ranked candidate annotation-role support | Rank 16 field-scale role proxies by distinct canonical SQ participation under at least one candidate instance route, out of 221. Individual role incidence measures neither necessity nor complete answerability. Reuse the accepted annotation-field-support PDF. |
| Figure 4C · Cumulative coverage by role count and illustrative burden | Plot the accepted candidate complete-route projection with uniform weights primary and academic/scientific, balanced and commercial sensitivities. Report any-instance, all-catalog-instance and fractional summaries with 221 SQs and 286 SQIs. Assume available non-plotted requirements, feasible declared OR routes and no additions for unresolved optional conditions. Five SQs project at zero selected roles on the assumed baseline. At full budget, 221 SQs project for any instance and 220 for all catalog instances. Verified-only panels are empty because no complete tested reporting routes were admitted. Retain the accepted coverage-versus-burden PDF, with the descriptive knee and availability results reported alongside. |
| Figure 5 · Co-design feedback | Show selected harmonization examples and document reviewed TERROIR preservation outcomes by source, semantic, representational, transformation, access and analytical gap. Hold final panels and captions for MIAYBE–TERROIR feedback. |

~~~mermaid
flowchart TD
  Q["Define scientific questions"] --> I["Derive and test information routes"]
  I --> M["Specify shared semantics"]
  M --> S["Draft reporting specification"]
  M --> D["Assess common data model"]
  S --> H["Test preservation and reuse"]
  D --> H
  H --> P["Review coverage and burden"]
  P --> S
  P --> Q
~~~

## Evidence and release gates

Full commit links below identify the reviewed artifacts. The figure and methodology runners verify source checksums. The frozen manifest and portable inventory document the separately controlled and distributable corpus contents.

| Evidence | Pinned source |
| --- | --- |
| Literature and methodological precedents | [Targeted review and search log](https://github.com/lewiscelllabs/bioprocess-sq/tree/6c030386a18a2d7f7f0b9c5679ef5727f0d2cb4f/docs/literature/companion-review) and [verified bibliography and DOI files](https://github.com/lewiscelllabs/bioprocess-sq/tree/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/docs/literature). |
| Scientific question portfolio and probe | [Frozen catalog](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog) and [record digests](../benchmarks/evaluation/portfolio-pin.json). The [expressibility probe](https://github.com/lewiscelllabs/bioprocess-sq/blob/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/papers/VALIDATION.md) has a separate catalog pin and generation context. |
| Stakeholder scores and weights | [Provisional v0.2.1 priority handoff](https://github.com/lewiscelllabs/bioprocess-sq/tree/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/handoff-v0.2.1). The [independent audit](https://github.com/lewiscelllabs/bioprocess-sq/issues/174) is deferred. |
| Integrated simulator | [Design manifest v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml) and [accepted corpus freeze receipt](https://github.com/lewiscelllabs/bioprocess-sq/blob/1f30786268616947a6d8056e4255ae6f5c421eaa/benchmarks/synthetic/assembly/freeze-receipt.json). Full freeze manifest SHA-256 `929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee`. |
| Qualification and execution | [Advisory qualification decisions](https://github.com/lewiscelllabs/bioprocess-sq/blob/9eeb5a8d094abd170de74890fe73d5c1f56541ad/benchmarks/synthetic/assembly/qualification-summary.json) and [merged execution summary](https://github.com/lewiscelllabs/bioprocess-sq/blob/2124910db2261cd7464c3a0b7471689a4ce1c824/benchmarks/synthetic/execution/summary.json). |
| Requirements, alternatives and ablation | [Merged candidate registry](https://github.com/lewiscelllabs/bioprocess-sq/blob/d483738f65b170aa8ac30934ab1db5ab5fd8549c/review/requirements/registry.json), [merged fixture crosswalk](https://github.com/lewiscelllabs/bioprocess-sq/blob/fa21263255215af5ec9f0ad767031b2dd5ee5897/benchmarks/analytical-fixtures/registry-links.yaml) and [merged withdrawal results](https://github.com/lewiscelllabs/bioprocess-sq/blob/387c0e5b9e6ce055f72cd699ae778194caf18be5/benchmarks/ablation/results.json). |
| Accepted PI figures and December 16 diagnostics | [Figure protocol](https://github.com/lewiscelllabs/bioprocess-sq/blob/24d606ea02c34318ac7be28e4617db046eb61cae/docs/companion-figure-protocol.md), [accepted figure runner](https://github.com/lewiscelllabs/bioprocess-sq/blob/24d606ea02c34318ac7be28e4617db046eb61cae/scripts/analyze_companion_figures.py) and [priority and knee assessment](https://github.com/lewiscelllabs/bioprocess-sq/blob/332720693de2450685a3bad5b23041ee6e307ecb/review/miaybe-proposal/methodology-assessment.json). |
| Provisional MIAYBE and pending TERROIR | [Merged semantic profile](https://github.com/lewiscelllabs/bioprocess-sq/blob/332720693de2450685a3bad5b23041ee6e307ecb/review/miaybe-proposal/semantic-profile.json), [proposal](../docs/proposed-miaybe-reporting.md), and [TERROIR assessment](https://github.com/lewiscelllabs/bioprocess-sq/issues/38). |

For the accepted PI PDFs and the checked diagnostic JSON, run the existing analyses from the repository root with Git history and the declared Python dependencies. Use a fresh output directory and compare the diagnostic output with the reviewed JSON. For controlled-corpus replay and safe release views, use the separate handoff instructions in the [corpus assembly guide](../docs/corpus-assembly.md#independent-handoff-for-199-and-211).

~~~sh
python scripts/analyze_companion_figures.py --output /tmp/companion-figures
python scripts/assess_miaybe_methodology.py --output /tmp/miaybe-methodology.json
cmp /tmp/miaybe-methodology.json review/miaybe-proposal/methodology-assessment.json
~~~

For final synthesis, the review needs each TERROIR example's source and target revision, applicability and evidence, preservation of grain, units and clocks, and the resulting action on automatic capture, derivation, linkage, manual reporting or measurement. Record blocked and unresolved cases with the same care as passing cases. A later experimental cycle can test the portability of the semantic bindings and measure the actual cost of adoption. [Research roadmap](../ROADMAP.md)
