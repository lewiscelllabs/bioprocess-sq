# Companion manuscript and figure plan

Preparation for [#99](https://github.com/lewiscelllabs/bioprocess-sq/issues/99). The [manuscript draft](companion-manuscript.md) contains the sections supported by current evidence. This planning document records dependencies and figure specifications for maintainer review.

## Manuscript structure

| Section | Status | Contents and evidence needed |
| --- | --- | --- |
| Abstract | Awaiting results | Frame the scoped scientific question, method and worked application. Add measured outcomes and limits after the evidence freeze. |
| Introduction and related work | Drafted | Scientific answerability and reporting burden, with DATS and competency questions, empirical MIS precedent, machine-actionable reporting, retrieval ablation and cost-sensitive selection. Use the evidence matrix and access notes when revising the closest comparisons. |
| Methods · question catalog, research demand and instrumentation | Drafted from recorded work | Instrument provenance, frozen scope, provisional priority estimates and exploratory expressibility. Freeze the final reference list and attribution with the paper. |
| Methods · benchmark design | Drafted from design and scoped prototype evidence | Linked studies, independent units, reference properties, analyst visibility and qualification. Add actual generator, environment and execution details after M3.1/M3.2. |
| Methods · information sufficiency, ablation and portfolios | Proposed | Independent derivation from scientific intent and eligible design, baseline recovery, paired information interventions, tests of alternative sufficient sets, and coverage at fixed burden. Prespecify the analysis before seeing outcomes. |
| Results · catalog, priorities and benchmark evaluation | Mixed | The frozen catalog and provisional literature-priority handoff support descriptive summaries. Eligibility, qualification, recovery, uncertainty and failure rates await M3.2. |
| Results · portfolio and worked application | Awaiting M4 | Question support, sufficiency, burden and robustness. Report the MIAYBE comparison and the TERROIR representation and analysis-preservation tests as separate results. |
| Discussion, limitations and conclusion | Empirical synthesis pending | Scope claims to tested designs and assumptions. Discuss transferable procedures and domain-specific choices, proposed V2 experimental and V3+ independent and community cycles, and the prospective workforce-development implication in [#125](https://github.com/lewiscelllabs/bioprocess-sq/issues/125). The latter is conceptual and has no role in V1 evidence eligibility. |
| Supplements and availability | Planned | Catalog and benchmark pins, review decisions, instruments, reproducibility package, uncertainty and exclusions, and publication-cleared data and code references. PI review, author contributions and rights clearance precede submission. |

## Proposed analysis and decision criteria

The subsequent information study would first establish recovery on a qualified, reference-complete baseline. It would derive candidate requirements from the scientific question and eligible design before consulting the incumbent specification or the benchmark derivation register. Paired semantic removal would withhold all available representations of the information under study. Reporting-field removal would permit a declared alternative pathway to remain available. Compare single and joint removals with sham and matched removal controls and distinguish reliance of a fixed analysis from recovery after allowed recomputation or refitting using training data. Preserve baseline failures, unsuitable and unsupported cases, and unresolved alternatives in the inventory. A result would establish sufficiency or failure under the tested conditions. Only an explicitly justified search or certificate could support a global minimum within a stated search space.

At a given budget, credit an eligible instance when the chosen portfolio and declared baseline data provide a complete tested route under the applicable design and access constraints. Count a question once in the field-support ranking and distinguish any eligible instance from all eligible instances in coverage summaries. Include normalized within-question weighting as a sensitivity. Compare frequency ranking, priority-weighted ranking, constrained portfolio selection and the pinned incumbent specification at matched burden. Report field count and burden on separate axes. Charge shared prerequisites once on their actual billing unit and track separately new measurements, contextual reporting, and identity, linkage and provenance work.

Evaluate portfolio stability across three axes:

| Axis | Prespecified contrasts and interpretation |
| --- | --- |
| Scientific priorities | Uniform canonical weights, academic/scientific and commercial views, and all-objective and top-three sensitivity. Show the implications of uncertain or missing scores. |
| Acquisition and reporting burden | Vary upfront and recurring costs for assays, contextual annotation, linkage and verification. Show feasible portfolios and separate measurement investment from reporting obligations. |
| Information substitutability | Compare direct-only records, verified derivations and eligible imperfect alternatives. Disable or degrade plausible measurement, derivation and linkage routes under realistic access, timing and precision constraints. Use held-out scenarios to test sensitivity to designed redundancy. |

Score the same portfolio across scenarios as well as reoptimizing per scenario. Report coverage loss, membership stability and alternative portfolios near each candidate elbow. A bend in a curve is a decision aid. A defensible core also needs declared applicability, adequate held-out utility and acceptable scope-specific trade-offs. If the evidence supports several interchangeable portfolios or an unstable or absent core, report those outcomes. Distinguish universal reporting proposals from conditional extensions, strategic measurement investments and independently justified obligations. After derivation, compare with MIAYBE and assess whether ARBOR transformations into TERROIR preserve units, timing, joins, provenance and answers. Document collection, reporting, representation, access and analytical failure modes separately.

## Planned figures

| Figure | Panels and caption intent | Evidence and release gate |
| --- | --- | --- |
| 1 · Question-driven MIS development | Workflow from scientific inquiry and review through benchmark qualification, information tests, specification and data model assessment. Feedback from failures and new questions informs versioned revision. | Conceptual schematic available for drafting now. Label stages as procedures and distinguish planned evaluation from executed work. |
| 2 · Scientific questions and demand | A: pattern → canonical question → concrete instance → evaluation. B: canonical SQ objective-by-domain and separate instance coverage. C: strict study recurrence and sensitivity to alternative intent assignments, with provisional weighted priorities shown separately. | Current catalog and priority pins. Use 221 canonical SQs, 286 instances for the benchmark design, and 308 eligible study clusters for strict prevalence. Multi-domain categories can overlap. The six-question probe can appear in a supplement with its own denominator and limits. |
| 3 · Benchmark design and scoped evidence | A: linked study/run/sample/assay design with analyst and scoring views. B: planned, partial and unsupported assignments. C: generated trajectories and one qualified recovery and one stress or refusal example, with allowed data, held-out grouping and reference uncertainty. | A/B are design evidence. C awaits the frozen M3.1 corpus and M3.2 qualification and execution. Any separately labeled prototype panel must use only its reviewed public projection and reporting scope. |
| 4 · Ranked field support and cumulative answerability | A: descending distinct canonical SQ count per annotation field based on tested sufficient routes, with optional versus present in all tested routes and unresolved evidence indicated. B/C: cumulative answerability versus field count and versus burden, with strategy curves, eligible denominators, uncertainty, and candidate elbows or frontier segments. | M4 only. Include the SQ/SQI-by-element incidence matrix, requirement count distribution and alternative tested routes in the supplement. Individual support counts are not additive measures of answerability. |
| 5 · Portfolio robustness and worked application | A: coverage and membership stability across the three axes at matched budgets. B: supported MIAYBE proposals and remaining measurement gaps. C: TERROIR representation, round-trip and answerability outcomes, including layer-specific failure reasons. | M4 only. Retain unfavorable and unresolved cases. Label prototype or synthetic evidence and scope the recommendation to the published dataset population under evaluation. |

Figure 1 storyboard, with no quantitative results:

~~~mermaid
flowchart TD
  Q["Define and review questions"] --> B["Qualify reference benchmarks"]
  B --> I["Test information sufficiency"]
  I --> P["Compare reporting portfolios"]
  P --> M["Test data model adequacy"]
  M --> R["Review findings and revise"]
  R --> Q
~~~

## Evidence and release gates

| Evidence | Pin and status |
| --- | --- |
| Literature | [Targeted review and search log](https://github.com/lewiscelllabs/bioprocess-sq/tree/6c030386a18a2d7f7f0b9c5679ef5727f0d2cb4f/docs/literature/companion-review) and [verified bibliography and DOI files](https://github.com/lewiscelllabs/bioprocess-sq/tree/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/docs/literature). Targeted review with access limits. Human synthesis review remains pending. |
| Catalog | [V1 portfolio at 95b6d11cb7ebdc3f0b9634b53038e535495b6dfe](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog), with [record digests](../benchmarks/evaluation/v1-portfolio-pin.json). Later admissions do not change the frozen denominator. [Expressibility probe](https://github.com/lewiscelllabs/bioprocess-sq/blob/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/papers/VALIDATION.md) uses its own catalog pin. |
| Research priorities | [Provisional v0.2.1 handoff at c09903c4cd7f3171d6dea326c2578216ef8f359b](https://github.com/lewiscelllabs/bioprocess-sq/tree/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/handoff-v0.2.1), with input hashes and a protocol catalog pin of 95eceef96760ae1cebebacabc039ab449a6b1197. The independent evidence audit remains [future work](https://github.com/lewiscelllabs/bioprocess-sq/issues/174). |
| M3 design | [Merged control evidence at 6da6531156a6dc0cc10466c5c687445e45a794c8](https://github.com/lewiscelllabs/bioprocess-sq/commit/6da6531156a6dc0cc10466c5c687445e45a794c8) and [candidate integrated design manifest v0.6.0 at 0b100fdc3667f7ae4d8b1c4f44fec2dee1bbac26](https://github.com/lewiscelllabs/bioprocess-sq/blob/0b100fdc3667f7ae4d8b1c4f44fec2dee1bbac26/docs/design-review-v1/manifest.yaml). Maintainer acceptance remains pending under [#55](https://github.com/lewiscelllabs/bioprocess-sq/issues/55). The map has 250 planned, 33 partial and three unsupported SQIs. Typed conformance covers two FEED vessels, four reference correctness assessments remain partial, the replacement forecast control is provisional, and the reduced RCA example supports refusal under its declared rubric. The 27 SQIs with any dashboard result do not confer full-corpus or M4 eligibility. [#231](https://github.com/lewiscelllabs/bioprocess-sq/issues/231) tracks cross-environment replay differences. |
| M3.1 and M3.2 | [#30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30) and [#210](https://github.com/lewiscelllabs/bioprocess-sq/issues/210) provide the single corpus freeze. [#199](https://github.com/lewiscelllabs/bioprocess-sq/issues/199) and [#211](https://github.com/lewiscelllabs/bioprocess-sq/issues/211) provide qualification, execution and the reviewed handoff with explicit eligibility and limitations. |
| M4 | [#34](https://github.com/lewiscelllabs/bioprocess-sq/issues/34), [#35](https://github.com/lewiscelllabs/bioprocess-sq/issues/35), [#36](https://github.com/lewiscelllabs/bioprocess-sq/issues/36), [#37](https://github.com/lewiscelllabs/bioprocess-sq/issues/37), [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38) and [#98](https://github.com/lewiscelllabs/bioprocess-sq/issues/98) provide evidence for independent derivation, alternative routes, semantic ablation, coverage and portfolio trade-offs, MIAYBE and TERROIR. Final empirical text, figures, and conclusions await those artifacts. |

V1 evaluates the method in a controlled synthetic corpus. Representative experimental benchmark acquisition, curation and validation are deferred to V2, and broader replication and continued revisions to later cycles. Preserve exact versions and hashes, source and analyst-view access limits, and independently governed releases at each handoff. See [ROADMAP.md](../ROADMAP.md).
