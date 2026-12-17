# How Much Information Is Enough? A Scientific-Question-Driven Framework for Metadata Specification Development

## Abstract

A dataset can satisfy a reporting checklist yet lack the timing, comparison or measurement needed for reuse. We describe how to discover a minimum information specification and co-design a common data model by starting with scientific questions. For each question we specify a target, admissible evidence and a test of answer recovery. We compare alternative information pathways, withhold information under controlled conditions and trace selected pathways from source records through canonical queries to independently scored answers. In mammalian cell bioprocessing, 52 analytical patterns organized 221 questions and 286 instances. A model of reporting burden projected coverage of at least one instance for 173 questions at a seven-role elbow (nine illustrative burden units), conditional on available measurements and design information. Compressed and incomplete priority scores limited discrimination among stakeholder scenarios. We defined 11 conditional reporting roles in MIAYBE and tested selected pathways in the executable TERROIR model. Among 25 deliberately selected synthetic instances, 14 matched their registered references and 11 required abstention. Four of the 14 also matched in linked biological simulations across three views each. The integrated inventory documented recovery for 14 of 286 instances and at least one instance for 14 of 221 questions. Thirteen of the 14 matches fell inside the seven-role projection. The results support conditional reporting and targeted source qualification. They leave a universal minimum and performance on experimental data undetermined.

## Introduction

A laboratory measures harvest titer at hour 120. The result is released at hour 126. A second investigator can use it to describe the harvest, yet a prediction made at hour 120 must exclude it. In another study, a feed adjustment follows a decline in culture viability. Knowing the feed and the outcome permits a comparison, while estimating the effect of changing the feed also requires evidence about the assignment decision. Shared terminology and interoperable records facilitate reuse [1, 2]. What counts as enough information depends on the inference and when it must be made.

A minimum information specification (MIS) states what investigators should report for a defined class of studies. Compliance asks whether applicable reporting rules are satisfied. Scientific adequacy asks whether a specific question can be answered to a declared standard with the measurements, study design, context and links available to the analyst. Both questions matter when setting requirements. Requiring every potentially useful item can impose substantial reporting or measurement burden. Omitting a design detail can make an otherwise well-documented study unusable for a particular inference. We ask how much information, and which combinations of information, are sufficient for a specified portfolio of scientific questions.

We approach this problem by designing two complementary artifacts. The MIS governs what information a study should make available. A common data model (CDM) specifies how records from different sources preserve that information for analysis. We first specify questions independently of either artifact. We then compare ways of answering them, test what is lost when information is withdrawn and ask whether the corresponding meanings survive harmonization. A failure in the final query can expose a missing design feature, an ambiguous reporting rule or a lossy transformation. Each calls for a different remedy.

We illustrate the approach with MIAYBE, a reporting specification for mammalian cell bioprocessing, and TERROIR, an executable research CDM. Small analytical examples isolate ambiguities that can be resolved exactly. A linked biological simulator then lets us examine how timing, study structure and observation availability interact in the same research program.

## Related work

**Question-led design and standards governance.** Competency questions specify the tasks a representation must support and can drive executable ontology tests. The Singapore Framework links metadata application profiles to functional requirements. The Data Tag Suite (DATS) traces elements to use cases and competency questions for dataset discovery. Reporting-guideline development and open-source standards development likewise provide established approaches to evidence gathering, community review and revision. Our endpoint is recovery of a scientific answer within an explicit tolerance, with eligibility determined by the study design. For example, a query can correctly retrieve an outcome and an intervention label while the available contrast remains unsuitable for causal inference. [3, 4, 5, 6, 7, 8]

**Empirical and modular reporting requirements.** MIBBI coordinated reusable reporting modules, and machine-actionable templates make the resulting obligations testable for conformance. Hecht et al. provide a direct empirical precedent. They varied experimental factors affecting bacterial growth and productivity and used those experiments to inform a draft reporting standard, with allowances for derivable or inapplicable information. The reuse-oriented nonclinical set from Moresis et al. also revisited what needs explicit reporting at a specified record granularity. In fermentation, MIFE and MIFD provide graded reporting requirements with validation tooling, and PREFER provides a domain ontology. These studies motivate conditioning requirements on purpose, scope and applicability. Our withdrawal analysis varies what an analyst receives while holding the underlying study fixed, so that a reporting omission and a change to the experiment have distinct interpretations. [9, 10, 11, 12, 13, 14, 15]

**Benchmarking and information value.** Simulation studies and computational benchmarks separate the estimand, data-generating mechanism, comparator and performance measure [16, 17]. Removal-based evaluation makes the intervention and the opportunity to adapt part of the test [18]. Gan et al. examined how field removal affects dataset retrieval [19]. Multiple predictive boundaries and database provenance give different accounts of why more than one set of inputs may suffice [20, 21]. Budgeted coverage and set-union knapsack formalize choices among tasks with overlapping costs [22, 23].

These precedents address components of the problem. Here we connect the scientific acceptance rule, alternatives that preserve the estimand, and the cost of providing their shared inputs. A record can be discoverable and structurally queryable even when its study design rules out the proposed inference. The [targeted review](../docs/literature/companion-review/README.md) examined overlap with prior work. Its scope cannot establish priority for this combination of methods.

## Materials and methods

The workflow below separates two decisions that draw on the same conceptual model. What must a study make available, and what must a data system preserve? The return paths show how a failed answer or disproportionate burden can change either decision.

```mermaid
flowchart TD
  A[Question and estimand] --> B[Reference and eligibility]
  B --> C[Alternative routes and withdrawals]
  C --> D[Conceptual information model]
  D --> E[Conditional reporting rules]
  D --> F[CDM and semantic bindings]
  E --> G[Query and score against reference]
  F --> G
  G --> H{Outcome}
  H -->|Meaning lost| F
  H -->|Missing fact| E
  H -->|Inadequate design| B
  H -->|Supported route| I[Compare coverage and burden]
  I -->|Revise capture| E
```

*Method overview. Arrows describe a decision process. The extent of testing varies by route.*

### Define the question and the test before the reporting fields

The catalog classifies each question by a primary scientific objective and one or more scientific domains. A reusable scientific question pattern (SQP) describes an analytical form. A canonical scientific question (SQ) defines a distinct scientific intent, with a signature specifying the target or estimand, experimental unit, factors, comparator, timing, constraints and evidence standard. A scientific question instance (SQI) binds the question to a particular design or decision context. Its evaluation plan specifies the eligible observations, analysis, expected answer and criteria for judging it. Multiple instances can test one canonical question across study conditions. We report both denominators and assign value weights to the parent question.

Candidate admission compares signatures alongside wording. A new record can be equivalent to, narrower than, broader than, partly overlapping with or distinct from an existing question. A narrower question can become an instance if its scientific intent and evidence standard align. For example, a forecasting instance specifies when the prediction must be made and what outcome occurs later. A concurrent state estimate asks for a different inference, even if some measurements are shared. Review records preserve rationale and uncertainty. The implemented workflow supports deterministic structural preflight and advisory retrieval and model-assisted comparison. The research catalog retains provisional decisions. Stable identifiers and versioned decision records preserve provenance as wording, evaluation status or scope evolves.

The pattern of taking a maximum over observed values in an interval becomes a question about peak observed viable-cell density (VCD) within a culture run. An instance fixes the run and observation grid. Its evaluation compares the largest eligible measurement in canonical units with an independent reference. Recovery of a continuous biological peak between observations would require a different target and assumptions. We froze the review portfolio before evaluating reporting portfolios.

### Model alternative stakeholder priorities

Stratified PubMed and Europe PMC searches, screening and study reconciliation separated investigated questions from incidental mentions. Mapping used objective, target, comparison, timing and design. We retained ambiguous and unmatched intents. Study recurrence describes research activity in this title- and abstract-led sample. We assessed potential value separately.

The rubric gave each canonical question a score from 0 to 5 or an unknown designation for research demand, actionability, generalizability, unmet need and economic value. The literature evidence packets informed both a proposer and a critic using the same model. The academic, balanced, commercial and equal-dimension scenarios weighted those dimensions differently. The academic scenario gave 5% of its weight to economic value and the commercial scenario gave it 40%. The academic, balanced and commercial scenarios used 2.5 for unknown scores in the displayed sensitivity curves, with fills of 0 and 5 in supplementary checks. These are modeled stakeholder policies. The weights derive from the archived question assessments and literature, with independent stakeholder elicitation and calibration left for subsequent work.

For each policy we multiplied the weighted mean of the five scores by 20, then divided each question's score by the sum across questions. The uniform control gave each parent weight 1/221. Equal dimension weights can still favor one question over another. We compared fixed portfolios under alternative weights and separately examined selections made under each policy. [Supplementary Table S1](companion-supplement.md#s1-priority-model) gives the coefficients and missing-score analysis.

### Derive candidate information and test alternatives

For each concrete instance, the derivation began with its estimand, unit of analysis, design and permitted evidence. Reusable pattern skeletons supplied common roles, and instance-specific modifiers added requirements for conditions such as grouped assignment, longitudinal comparison or a forecast cutoff. Candidate sets expressed jointly required information, conditional applicability and alternative complete routes. A role denotes an information requirement that may be supplied by several fields or by a link, an eligible derivation or an independent measurement. Required observations and study design remain in the same route as context and provenance. The incumbent MIAYBE template and TERROIR schema enter downstream comparison after this derivation. Before drafting the pattern templates, the same agent separately derived pathways for four instances per objective, giving 40 cases for comparison.

An instance can have several routes. Within a route every applicable prerequisite must hold together at the required grain. Across routes any complete, permitted alternative suffices for projected credit. An observation and a validated derivation can supply the same quantity only if their units, basis, timing, uncertainty and lineage meet the evaluation rule. A second copy of a measurement cannot supply an independent reference. Unknown applicability remains unresolved in execution.

Seven small, exact-answer fixtures exercised identity and experimental grain, grouping and holdout, assignment and adjustment, release time, independent references, direct and derived observations, and constrained optimization. For each fixture, exhaustive subsets were evaluated within its declared field and semantic universes. A field withdrawal can leave a legitimate substitute in place. A semantic withdrawal also closes the intervention over equivalent aliases and disallowed reconstruction or proxy routes. For example, the density fixture evaluates a direct count and a separately calibrated signal under their declared assumptions. An uncalibrated signal leaves the scale and offset unresolved. The shared harness distinguishes performance of the fixed method from recovery with permitted alternatives and, where supported, refitting on the frozen training partition. Inclusion-minimal sets and lowest cardinality over the enumerated universe are reported separately.

### A biological simulator as a controlled reuse study

The shared synthetic program models suspension Chinese hamster ovary (CHO) culture producing an abstract antibody. The core evolves viable and dead cells, glucose and lactate inventories, volume and secreted product, with timing taken from executed feed, sample and harvest events. The linked studies add media and feeding contrasts, clone and passage histories, time-aligned molecular assays, and synthetic product-quality and handling comparisons. Distinct vessels can share lineage context while keeping their experimental identities. Assay-specific release times, censoring and missingness determine what a permitted analyst can see. The simulator uses illustrative kinetics. Its state variables and dependencies are documented in the [biological design](../docs/corpus-biological-mechanisms.md). Its day-five characterization window extends into terminal glucose starvation. Separate 72-hour media and feed cohorts have glucose-limited schedules. These regimes bound interpretation of the simulated trajectories and contrasts.

One versioned freeze preserved the generated studies and the coverage ledger. Qualification and execution used that same inventory and verified the distributable payloads against their uncompressed content digests. The evaluation contract distinguishes reference correctness for the estimand, computational independence from the evaluated method, and identifiability from permitted observations. These properties were assessed separately. The analyst received the permitted observations and links, and the scoring operator compared results against controlled references. Shared simulator assumptions limit biological corroboration even where the calculation is independent. Applicability of alternate data views was determined per context. Sample time and release time both constrain prospective inputs, and eligible comparisons keep truth and study populations fixed.

The paired withdrawal test is illustrated by day-five harvest titer. The baseline uses the harvest concentration linked to the vessel and harvest event. The sample was taken at hour 120 and the result became available at hour 126. It can support retrospective harvest characterization or prospective use after release. Withholding the endpoint from the analyst view preserves the target and evaluation population. Candidate reconstruction from product mass requires compatible observations and linkage. The tested view excludes that candidate input, and the frozen context provides no qualified substitute. This example connects a scientific estimand to observation identity, timing, allowed derivation and the evidence needed to justify a reporting choice.

### Select portfolios under a reporting budget

For a portfolio and a set of assumptions, let $z_i$ equal one if an instance $i$ has a complete candidate route and zero otherwise. For question $q$ with instances $I_q$, the any-instance indicator is the maximum of $z_i$ over $I_q$, the all-instance indicator is the minimum and fractional credit is their mean. Summing each statistic over questions with normalized weights gives three distinct measures of coverage. This keeps a question with many variants from dominating. The priority export allocated instance weights among 285 eligible designs. For portfolio comparison we retained all 286 designs and computed fractions within each parent anew.

We compared prefixes ranked by frequency or weighted incidence with a heuristic that selects bundles of roles to complete routes, maximizing weighted any-instance coverage and favoring lower burden on ties. The heuristic considers additions that complete a route and compares them with the previous budget’s selection and affordable prefixes. Each distinct selected role incurs its cost once. This proxy omits variation in the number of records per study. We separated the cost of generating measurements from contextual annotation and provenance or linkage. The primary budget counts annotation roles. An illustrative second budget assigns two units to linkage roles and one to each other role. The search offers candidate portfolios without a guarantee of global optimality.

The optimistic projection supplies all unplotted measurements, design, context and links, admits declared alternatives and charges no extra roles for unresolved conditions. Sensitivity analyses withhold conditional routes or the baseline endpoint. On each normalized curve we locate the greatest positive distance above the chord joining its endpoints and inspect adjacent gains. Such an elbow depends on the chosen axes, endpoint assumptions and candidate universe. We report a descriptive diagnostic, distinct from a statistical change point or a fitted adoption threshold [24].

### Co-design reporting and representation

The independent roles inform an implementation-neutral conceptual model of experimental identity and grain, observations and design, interpretation and provenance. The worked logical profile resolves study, independent unit, sample and assay identity. It binds quantity, analyte and measurement basis to original and canonical values and units. It carries actual time, clock origin, result release, design factor and level, assignment and actual membership, and versioned method and material identifiers where applicable. A compatible conversion preserves meaning and provenance. The same numerical unit can occur for different quantities, such as viable and total cell density. Likewise, elapsed times are comparable only after the reference events and clocks have been resolved.

We turned these meanings into conditional reporting rules and canonical relational structures. For each obligation, we recorded whether qualified native records, automated capture, a reproducible derivation or a versioned external link could supply the fact. Manual entry requires a known fact and traceable support. An absent measurement may require new data collection. The earlier MIAYBE workbook served only for a limited downstream comparison. Partial and ambiguous correspondences cannot establish interchangeability.

We loaded permitted projections into a local DuckDB implementation of TERROIR. Registered queries tested preservation of identity, basis, time, availability, provenance and allowed links. We compared typed row multisets to preserve multiplicity and checked numerical answers separately. A prospective value requires the applicable acquisition and release by the inclusive cutoff on an aligned clock. Unresolved release can leave retrospective characterization usable. The scorer accessed references separately after retrieval. This separation depends on a trusted operator.

### Test the reporting pathway and compose questions

We selected the 25 previously executable analytical instances, one per distinct parent, before assessing the MIAYBE pathway. Each attempt began with source data and declared mappings. We checked the applicable reporting obligations, harmonized eligible records, retrieved the canonical inputs and compared the analysis with the registered reference. Missing evidence triggered abstention. Contradictory submissions could be rejected, and a numerical mismatch after valid retrieval counted as a failed comparison. Repeated layouts, controls and simulation views contributed no extra distinct instances.

We also examined six deliberately elicited research and commercial questions. A model-assisted workflow generated them before catalog exposure and then mapped them to canonical questions. We counted distinct reused and proposed questions in the archived mapping. A later curated demonstration linked selected elementary instances and dependencies to each objective. We kept the original expressibility probe separate from the smaller executable examples. A composite inference must also satisfy the dependencies between its constituents.

### Computational instruments

Following Dunn et al. [25], we distinguish software written with model assistance from judgments made by models during analysis. Codex assisted implementation and documentation. The investigator-reported development designation was OpenAI GPT-6.2 Sol-light. It does not identify a verified backend snapshot for each historical run. Replaying the versioned code and archived scores reproduces computations while leaving original model judgments conditional on their inputs and settings. [Table S4](companion-supplement.md#s4-computational-instruments) separates provenance by task. Responsibility for interpretation and verification remains with the authors.

## Results

### What the catalog could express

The catalog contained 203 upstream and 18 extension questions across 10 primary objectives and 22 overlapping domains. Its 52 patterns described 221 SQs with 286 SQI–evaluation pairs. Of these, 25 had legacy synthetic executions and 261 had plans only. One pattern could support several scientific targets. For example, peak VCD and peak product titer both require a maximum over an observed series, while the analyte and measurement basis differ.

The six-question probe reused 78 of 89 distinct canonical questions in its mapping (87.6%) and proposed 11 additions. Proposed gaps included competing events during clonal drift and linking a cell's exposure history to the quality of its secreted product. One assistant workflow generated and mapped the questions in successive stages without independent adjudication. These counts measure vocabulary reuse for six non-random examples. They give no estimate of the fraction of scientific inquiries that the catalog can answer.

### Priority estimates had little separation and extensive missingness

Across 20 search cells, 500 selected slots reconciled to 444 publication groups. Screening excluded 135 and left one unresolved. Of 308 eligible study clusters, 194 had a strict parent match, 108 had ambiguous matches only and six had a reviewed unmatched intent. Strict matches covered 72 of 221 SQs. No study had an adjudicated instance assignment. This gives evidence of recurrence for a subset of the portfolio and limited information about commercial priorities.

Of 1,105 dimension scores, 764 were known and 341 unknown. Of the known ratings, 562 (73.6%) were 4 or 5 and 503 were exactly 4. Only 29 questions had complete scores. Economic value was unknown for 191 of 221 questions and 28 of the 30 observed ratings were 4. After midpoint imputation the academic and commercial composites had a Pearson correlation of 0.91. For the five-role shortlist, the three midpoint scenarios projected 63.68–63.75% of total question weight, compared with 62.44% under uniform weighting. Filling unknowns at the extremes widened the scenario range to 61.71–67.38%. Apparent agreement can reflect compression, imputation, shared scoring inputs or selection of intrinsically high-priority questions.

### Information can survive withdrawal through a different route

The derivation used 52 pattern skeletons and 66 information roles. In a 40-instance audit the presence of selected expected roles increased from 153/166 to 166/166 after in-sample correction. The audit did not measure false positives or independent exact-set agreement. Seven analytical fixtures passed 33 registered checks. Exhaustive enumeration within their declared universes characterized 12 named sufficient and 11 insufficient sets. Eleven catalog anchors linked these mechanisms to instance designs. The links themselves provided no additional execution evidence.

In the holdout fixture, splitting related rows across partitions invalidated evaluation despite an exact affine relation. In the adjustment fixture, the crude observational comparison was biased. Two eligible pre-exposure adjustment routes recovered the target under their stated designs. Removing within-stratum overlap blocked recovery by that route. In the independent-reference fixture a copied assay and a shared calibration both failed the independence rule.

The density example had inclusion-minimal sets of two and four fields. The direct route used two fields. The alternative required calibration to recover scale and offset. Removing any member of that larger set invalidated that route even though a smaller route existed elsewhere. The constrained optimization fixture had two four-field solutions. Both retained rate, ammonia and titer, plus one of two complementary viability representations. They gave a maximum of 2 on that fixture’s rate scale. The separately bound feed example in Table S3a uses different input data. These cases separate indispensability within a pathway from indispensability across pathways. Removing a field without closing aliases or permitting a legitimate substitute can give opposite impressions of necessity.

### Candidate requirements and portfolio trade-offs

![Minimum candidate counts range from 20 to 4 roles across 221 ranked questions. Shading shows variation across instances.](figures/publication/sq-requirement-counts.png)

**Figure 1. Candidate information requirements by scientific question.** For each of 286 instances we counted the roles in its smallest candidate pathway, including dependencies and applicable conditions. The line ranks 221 questions by the smallest count among their instances. Shading spans the counts across instances of the same question. Ticks indicate conditional pathways or unresolved applicability. Existing records, automatic capture or qualified derivation may supply a role without manual entry. The historical analysis did not establish a tested minimum for any instance.

![Experimental unit identifier leads with 204 questions, followed by unit of measurement with 174, sample collection time with 122, time reference point with 121 and comparison group with 58.](figures/publication/annotation-field-support.png)

**Figure 2. How often a candidate role could support reuse.** The bars rank 16 reporting roles by the number of distinct questions in which they occur. Each of 221 questions counts once per role if any candidate pathway for any of its instances uses that role. Green bars and asterisks mark the same five roles shortlisted for specification review. Blue bars show the other candidates. Frequent use identifies opportunities for shared capture. Answering a question requires a complete, eligible pathway.

![Conditional projections have descriptive knees at seven roles and nine illustrative units. Among 25 selected instances, 14 were recovered and 11 required abstention. The other 261 were untested. The projection included 13 of 14 recoveries, and all 14 satisfied role sets fit within the seven roles.](figures/publication/coverage-versus-burden.png)

**Figure 3. Conditional coverage and demonstrated synthetic answerability.** **A–B** show the share of weight across 221 questions for which at least one instance has a complete projected pathway. The historical search assumes that unplotted prerequisites are available and alternatives feasible. With uniform weights, the descriptive knees correspond to the same seven roles and 173/221 questions (78.3%). The burden scale assigns two units per linkage role and one per other role. These are illustrative costs. Compressed scores and midpoint imputation of missing ratings can explain the near overlap of the stakeholder curves. **C** separates the 25 selected instances from 261 untested instances, then partitions the 25 into 14 independently recovered answers and 11 justified abstentions. **D** compares the 14 recoveries with the seven-role portfolio. The projection included 13/14 instances. For 14/14, all roles recorded as satisfied fell within the portfolio. Each block represents one recovered instance. Neither comparison tested answerability after removing roles or established a minimum.

Five questions projected from the assumed baseline alone. The shortlist of unit identity, measurement unit, sample time, time origin and comparison group projected 138/221 SQs with at least one covered instance, 116/221 with every instance and 150/286 SQIs. Selection at five roles was stable across registered stakeholder policies and fills. Adding method identity and release time gave 173/221, 158/221 and 214/286, respectively. From six to seven roles the projected count rose from 151 to 173, then to 182 at eight. Fractional utility at seven roles was 74.92%, compared with 78.28% any-instance coverage. Frequency and bundle selection agreed on the any-instance counts at five and seven roles. At eleven roles their counts diverged (205 versus 209).

| Availability assumption | Role-count elbow | Burden elbow | Any-instance SQs at role-count elbow | Any-instance SQs at full budget |
| --- | ---: | ---: | ---: | ---: |
| Optimistic baseline | 7 | 9 | 173/221 | 221/221 |
| Conditional or unresolved routes withheld | 7 | 9 | 160/221 | 207/221 |
| Baseline endpoint unavailable | 8 | 10 | 33/221 | 38/221 |

At full budget the optimistic heuristic covered every instance for 220/221 parents. Its tie rule could leave roles unselected once all parents had any-instance credit. Losing the baseline endpoint reduced projected utility far more than changing the stakeholder weights. Extending the annotation list alone could recover little of that loss. Removing unit identity from the fixed five-role shortlist left 14 projected parents. Omitting comparison group left 99. These are projections with no replacement search. The [supplementary plots](companion-supplement.md#s8-catalog-and-simulator-views) show how role participation varies across instances.

### Biological simulation exposed design and observation limits

The freeze comprised seven synthetic studies, 13 cohorts, 1,276 runs and 6,263 samples. In the paired molecular series, 1,296 assays per modality covered 16 metabolite, 48 protein and 96 RNA features. The shared sample order allowed alignment across modalities while distinct release clocks constrained use at a decision time. A common lineage could link different vessels without making them replicates of the same physical unit. The design ledger classified 250 instance designs as planned, 33 as partial and three as unsupported. Separately, the generation ledger recorded seven generated contexts, 276 pending pairs and three unsupported pairs. Four characterization contexts qualified provisionally for the observed regimes. Peak observed VCD, day-five harvest titer, harvest viability and integrated VCD on the daily grid each matched the registered reference for 12/12 vessels. Withdrawing the relevant endpoint from each context caused the fixed method to abstain in all four. No qualified substitute was available to test reconstruction. Eight applicable alternate views retained the endpoint evidence and 13 other context–view combinations were inapplicable.

The other three contexts illustrate why qualification matters even when an answer can be calculated.

| Limited context | Synthetic diagnostic | Boundary on interpretation |
| --- | --- | --- |
| Formulation interaction | Across eight preparation blocks the interaction was 0.01669 g/L (block-bootstrap 95% interval 0.01084–0.02165). The four confirmation blocks gave 0.01476 g/L (0.00474–0.02300). | The pooled estimate includes design partitions. No practical margin had been fixed for a confirmation decision. |
| Clone composition across passage | Among 216 pairs from nine founders, mean absolute difference against a separate count draw was 0.01279 in fraction units. The model fraction lay within 208 marginal Wilson intervals. | Bulk dosage alone was insufficient. Both count routes shared probabilities and the intervals omit between-founder variation. |
| Sample handling | All 32 paired harvests agreed with the separate synthetic read, split between 16 handling and 16 mixed attributions. | Delayed-only information was insufficient. Both reads shared a sample model. |

### From conceptual roles to an executable reporting pathway

The resulting MIAYBE research specification (1.0.0-provisional) defines 11 conditional roles. It retains the five shortlisted roles, method and release, and actual clone, recipe, lot and executed culture mode. Site, scale, event status, follow-up time and condition identity remained deferred. The other 50 conceptual roles include baseline data, context and unresolved requirements. [Table S2](companion-supplement.md#s2-conditional-reporting-decisions) gives the conditions for use. This definition differs from an unconstrained eleven-role search, which selected scale in place of culture mode. The fixed specification projected 208/221 any-instance SQs, 205/221 all-instance SQs and 266/286 SQIs under optimistic assumptions.

TERROIR (0.1.0-pilot) classified 23 of the 66 roles as core, 27 as partial and 16 as deferred. In the original preservation assessment 24 roles had at least one passing scoped occurrence and 42 were untested. Core status describes a schema commitment. A preservation pass requires an observation or relation that actually survived the tested transformation. Seven analytical fixtures preserved all 35 source rows, keeping eight withheld cells as statuses. All 33 reference controls behaved as expected, comprising 13 sufficient and 20 insufficient cases. These are control outcomes, distinct from counts of enumerated sets or recovered SQIs.

The local semantic mapping covered 37 classes. Seven traversals across three snapshots produced 21 exact typed multiset comparisons. Eight external terms remained unresolved in each snapshot. Equal empty results establish agreement only for that query. For example, making release unknown reduced four eligible prospective candidates to zero. Retrospective access could remain valid. Preserving a procedure label also left its actual revision unknown. The reporting rules therefore distinguish a declaration revision from a procedure revision and sample collection from acquisition and release.

**Tracing a biological answer.** The original CDM replay tested one of 12 eligible biological instance–view pairs. For peak observed VCD, 12 declared vessels each contributed six measurements at 24-hour intervals from 0 to 120 hours. Canonical retrieval preserved all 72 observations and links to 302 supporting source records. The native quantity was viable cells per liquid culture volume. Multiplication by 10⁻⁹ converted cells/L to units of 10⁶ cells/mL. Grouped SQL provided a second numerical check. All 12 maxima matched, with maximum absolute error 2.22 × 10⁻¹⁶ against tolerance 10⁻⁹ in those units.

Eight deliberate perturbations distinguished invalid units, grain or observation windows from unavailable evidence and bad analysis. Removing a required endpoint for one vessel left 11 answers and one abstention. Removing all such endpoints left no comparison. A wrong analysis scale produced 11/12 matches and failed evaluation. The successful baseline remains conditional on the observed grid, the declared vessel identities and the shared biological model.

### Independent synthetic recovery after MIAYBE validation

Two source layouts for the same synthetic run both recovered peak observed VCD of 8 × 10⁶ cells/mL with zero error and distinct source provenance. Across the 25 selected analytical instances, 14 (56%) independently matched and 11 (44%) abstained. The [instance ledger](companion-supplement.md#s3-selected-instance-ledger) identifies each outcome. The synthetic associations support no causal contrast. The optimization result concerns tested levels only. The three forecasting fixtures used fixed partitions and stipulated same-day availability, withholding targets before representation. Their deterministic behavior cannot establish transfer to another process.

A missing native measurement basis blocked six instances, unqualified executed mode or phase seven, and missing clone linkage three. Method, lot and recipe each blocked one. These counts overlap. Even a time of peak that is invariant to rescaling could fail the reporting check if the source unit was undeclared. An earlier successful formula thus remained compatible with a later abstention. The pathway included 27 analytical and eight biological source controls outside the 25. A separate wrong-result test confirmed that the independent scorer rejected a deliberately incorrect answer.

The expanded replay recovered all four eligible biological instances in the complete, delayed-metabolite and stressed-measurement views. All 12 instance–view pairs matched across 12 vessels each. The two perturbations left these endpoints available. These 144 comparisons reuse the same vessels across views. The four instances already occur among the 14 successful analytical cases.

### Integrated reuse and the limits of the elbow

The local Explorer indexed all 221 questions and 286 instances, marking each instance as matched, abstained or untested on the MIAYBE pathway. For the registered peak-density example it displayed the original records, mappings, normalized observations, release states, provenance and peak comparison. The static page replays computed evidence. For changed CSV or manual input, the browser checks the form and exports a synthetic request. A local Python run validates the reporting rules, loads TERROIR, executes the registered query and returns the scored result for display. The other 24 cases use their registered portfolio procedures.

The reporting pathway produced an independently matched answer for 14/286 instances (4.90%). Fourteen of 221 parents had at least one match (6.33%) and nine had every instance matched (4.07%). Eleven instances abstained and the remaining 261 were untested in this pathway. The table places these counts beside the conditional projections. Only the final row uses observed answers. The purposive selection precludes estimating a population success probability.

| Evidence | At least one instance per SQ (of 221) | Every instance per SQ (of 221) | Instances (of 286) |
| --- | ---: | ---: | ---: |
| Projected with five shortlisted roles | 138 | 116 | 150 |
| Projected at the seven-role elbow | 173 | 158 | 214 |
| Projected with the eleven defined roles | 208 | 205 | 266 |
| Demonstrated through MIAYBE and TERROIR | 14 | 9 | 14 |

Across the 25 analytical attempts, 897 satisfied occurrences came from automatic capture, 740 from existing records and six from derivation. None of these satisfied occurrences used external or manual input. Four fallback controls with documented manual declarations used 217 occurrences in aggregate. The corresponding dictionary-based controls required no manual declarations. Omission without replacement triggered abstention. The information mattered even when no person had to re-enter it. These counts include repeated values and partial progress on blocked cases.

At the seven-role elbow, 13 of the 14 matches lay inside the historical projection (Figure 3D). For all 14, the reporting roles recorded as satisfied in the actual attempt were a subset of those seven. The discrepancy arose in SQI-0011. The projection included clone and recipe identity in the feed-rate route. The narrow fixture compared the tested levels under fixed local conditions and recorded satisfied obligations for identity, measurement basis, time, origin and group. It recovered 3 mmol/L/day as the largest tested level meeting all constraints. The fixture leaves open whether the same result would hold for another clone or preparation.

The [portfolio comparison](companion-supplement.md#s5-integrated-reuse-assessment) reports both measures for each prespecified role set. The historical analysis had no complete tested reporting pathways from which to estimate a recovery curve at reduced budgets.

### Six objectives assembled from elementary questions

The [six curated compositions](companion-supplement.md#s3-selected-instance-ledger) contain 39 links to 36 distinct canonical questions. They illustrate how questions can share inputs while requiring different designs. They sample the earlier probe and do not reconstruct its missing per-question reuse lists. Only three linked instances occurred in the 25-case reporting exercise. No composite answer was established.

| Objective | Dependency between elementary questions | Evidence still needed |
| --- | --- | --- |
| R1. What sets a productivity ceiling as clones drift? | Align the interval for cell-specific productivity before comparing lineages and separating passage from selection. | Initial integration and chromatin state, lineage tracking, competing events and perturbations. An observed maximum gives no ceiling. |
| R2. Which secretion step limits each product format? | Link earlier pathway activity to productivity, then ask whether perturbation effects transfer between formats. | Step-specific graded perturbations, comparable designs and a qualified flux model. |
| R3. Do extreme cell exposures explain quality beyond the vessel mean? | Reconstruct trajectories, compare tail and mean exposure, then connect each cell to secreted product. | Cell-level provenance, nested sampling and independent exposure references. Vessel means alone cannot identify a cell-level relationship. |
| C1. Can sequence predict manufacturability? | Define comparable endpoints first. SQI-0212 recovered observed peak titer. | Candidate selection history, incomplete records, comparable hosts and processes, and molecule-level holdouts without outcome leakage. |
| C2. Which early clone decision improves commercial performance? | Validate an early prediction across lineages before evaluating scale transfer and the selection policy. SQI-0012 abstained. | Actual supplementation, clone and mode links, commercial outcomes and sequential costs. |
| C3. Which deviations matter for quality, and when can one act? | Confirm the excursion before measuring exposure and forecasting harvest quality. SQI-0009 matched a synthetic high-mannose target. | Verified assay availability, independent runs and effects of feasible corrective actions. |

## Discussion

### What does the elbow tell us?

The seven-role elbow identifies a candidate set for capture planning. The projection included 214 instances, of which 13 belonged to the 14 independently recovered cases. The 13/14 comparison in Figure 3D asks how often the projection included a known recovery. It cannot estimate the probability of success among all 214 projected instances. The 14/14 comparison asks a different question. Could the portfolio accommodate the roles recorded as satisfied during each successful run? Those runs still relied on the measurements, design and contextual assumptions of the original fixtures.

The distinction matters for reporting policy. The feed-rate example succeeded under a fixed context even though the projection allowed for variation in clone and recipe. Removing those identifiers from other studies could obscure the conditions under which their results apply. Similarly, the near overlap of the weighted curves offers limited evidence about stakeholder agreement given missing economic ratings and the concentration of scores near four. Neither the elbow nor the occurrence counts measure staff time or savings.

### What should a laboratory report?

The distinction between information and entry burden changes the design decision. Consider peak VCD. A laboratory can preserve the actual vessel identity, native measurement basis, collection times and reference event in a reusable source dictionary and instrument record. A later analyst can check those records while reproducing the maximum. Asking for the same facts on every row would add work with little benefit. A forecast introduces a new obligation to establish when the relevant version was available. A causal question may require a different study design altogether.

We favor a shared capture policy for identity, quantity and time whenever observations are reported, with comparison groups activated by design. Actual method, release, clone, preparation, lot and mode depend on the intended use. The results do not justify a universal set of compulsory manual fields. In particular, infrequent roles can be decisive. Culture mode appeared in only three projected question associations (Figure 2), yet unresolved mode or phase blocked seven selected instances under the reporting rules. The two counts refer to different populations and criteria. Conversely, a frequent role may already be supplied automatically. Verifying source dictionaries, executed material links and clock alignment is a concrete priority for reuse. Where the needed endpoint was never observed, the decision belongs in study planning.

### What transfers to another domain?

The transferable steps are to define an estimand, enumerate admissible evidence, challenge proposed substitutes by withdrawal, compare reporting portfolios and test retrieval against the same acceptance rule. Versioning preserves the question when a reporting policy, model or source changes. If source evidence exists but the query loses it, the remedy belongs in mapping or representation. If the retrieved inputs are faithful yet the answer fails, the analysis or its assumptions require scrutiny. If no eligible contrast exists, the reporting specification should make the gap visible.

This sequence exposes which decisions must be made locally. Investigators in a new domain would need their own question distribution, experimental units, dependence structure, measurement semantics, tolerances, qualified references and costs. The simulated CHO kinetics, observation schedules and illustrative linkage charges have no demonstrated validity outside this example.

### From composition to assisted inquiry

A future agent working through a scientific query layer such as ALCHEMIST could propose a decomposition, ask which estimands and alternatives are admissible, and retrieve only qualified inputs. Shared requirements should be counted once where the grain and source agree. Alternatives must be retained until a compatible set can be chosen across all dependencies. For C3, an agent could present a supported forecast alongside the unavailable evidence for an intervention and abstain from recommending a corrective action. Any synthesis would need to propagate uncertainty and preserve provenance. The implemented examples are curated links and bounded executions. Autonomous decomposition, planning, causal reasoning and validation of composite answers remain prospective.

### Scientific knowledge engineering as apprenticeship

Automating junior tasks could reduce opportunities to practice judgment. Workplace evidence of improved assisted productivity and classroom evidence of weaker unaided performance under some forms of AI assistance concern different outcomes and populations [26, 27]. Neither establishes what happens to scientific trainees. Drawing on knowledge engineering and cognitive apprenticeship [28, 29], we propose a *Scientific Knowledge Engineering Associate* role. A junior colleague could elicit an investigator's target, formalize assumptions, inspect machine-generated mappings and defend an abstention. An expert could first model the reasoning, then coach revisions and gradually withdraw support. Training would pair formal elicitation and AI-assisted verification with domain practice. Competence on unfamiliar tasks could support progression to knowledge engineering or domain specialization. Whether this develops independent expertise is an educational hypothesis. No training outcomes were studied.

### Limitations and next use

The catalog is a review sample with provisional signatures. Prompting and mapping were related, study recurrence was sparse and the same model family supplied both priority passes. The small fixture universes permit exact tests by construction. Simulator references and observations share mechanisms, and several checks share the same vessels. A separate computation can detect a query error while missing a common error in the generator. Perturbations that preserve the target provide little evidence about recovery after the target itself disappears.

The selected instances favor previously executable examples. Missing source declarations, uncertain assay comparability, incomplete aliquot representation, unresolved external terminology and the absence of measured curation costs limit claims about practical sufficiency. Representative experimental studies could next test transfer, prospective timing and actual reporting effort. Subsequent iterations could revisit the candidate portfolios as coverage, mappings and costs change. The present results concern synthetic data only.

## Conclusions

A reporting requirement is most useful when its purpose can be traced from a scientific question through capture, representation and recovery of an answer. In the worked application, 14 independent synthetic matches and 11 justified abstentions identified where qualified reuse succeeded and where missing context prevented it. The seven-role projection helps prioritize capture. Its agreement with most recovered cases leaves the cost of omitting any one role unresolved. The minimum across studies, the cost of adoption and scientific adequacy on experimental data remain open.

## Data and code availability

The [supplementary evidence](companion-supplement.md) identifies the frozen records, software revisions, figure inputs, analysis commands and access boundaries. The public analytical examples and aggregate reports support inspection without access to controlled scoring materials. Full biological replay requires a separately verified operator environment. This work confers no distribution permission.

## References

1. [Wilkinson et al. (2016), The FAIR Guiding Principles for scientific data management and stewardship](https://doi.org/10.1038/sdata.2016.18). Sci Data 3, 160018.
2. [Tacu et al. (2026), Need for a shared language and minimum information standards for bioprocess development](https://doi.org/10.1038/s41587-025-02929-w). Nat Biotechnol 44, 19–20, online 19 Nov 2025.
3. [Grüninger & Fox (1995), The Role of Competency Questions in Enterprise Engineering](https://doi.org/10.1007/978-0-387-34847-6_3). Benchmarking — Theory and Practice, 22–31.
4. [Keet & Ławrynowicz (2016), Test-Driven Development of Ontologies](https://doi.org/10.1007/978-3-319-34129-3_39). ESWC, LNCS 9678, 642–657.
5. [Nilsson, Baker & Johnston (2008), The Singapore Framework for Dublin Core Application Profiles](https://www.dublincore.org/specifications/dublin-core/singapore-framework/). DCMI, 14 January.
6. [Sansone et al. (2017), DATS, the data tag suite to enable discoverability of datasets](https://doi.org/10.1038/sdata.2017.59). Sci Data 4, 170059.
7. [Moher et al. (2010), Guidance for Developers of Health Research Reporting Guidelines](https://doi.org/10.1371/journal.pmed.1000217). PLoS Med 7, e1000217.
8. [Rokem et al. (2025), Open-source models for development of data and metadata standards](https://doi.org/10.1016/j.patter.2025.101316). Patterns 6, 101316.
9. [Taylor et al. (2008), Promoting coherent minimum reporting guidelines for biological and biomedical investigations: the MIBBI project](https://doi.org/10.1038/nbt.1411). Nat Biotechnol 26, 889–896.
10. [Musen et al. (2022), Modeling community standards for metadata as templates makes data FAIR](https://doi.org/10.1038/s41597-022-01815-3). Sci Data 9, 696.
11. [Batista et al. (2022), Machine actionable metadata models](https://doi.org/10.1038/s41597-022-01707-6). Sci Data 9, 592.
12. [Hecht, Filliben, Munro & Salit (2018), A minimum information standard for reproducing bench-scale bacterial cell growth and productivity](https://doi.org/10.1038/s42003-018-0220-6). Commun Biol 1, 219.
13. [Moresis et al. (2024), A minimal metadata set (MNMS) to repurpose nonclinical in vivo data for biomedical research](https://doi.org/10.1038/s41684-024-01335-0). Lab Anim 53, 67–79.
14. [Georgakilas et al. (2026), MIFE and MIFD: Minimum information for fermentation experiments and devices](https://doi.org/10.1093/gigascience/giag038). GigaScience 15, giag038.
15. [Amigó et al. (2026), PREFER: An Ontology for the PREcision FERmentation Community](https://doi.org/10.1038/s41597-026-08099-x). Sci Data 13, 1811.
16. [Morris, White & Crowther (2019), Using simulation studies to evaluate statistical methods](https://doi.org/10.1002/sim.8086). Stat Med 38, 2074–2102.
17. [Weber et al. (2019), Essential guidelines for computational method benchmarking](https://doi.org/10.1186/s13059-019-1738-8). Genome Biol 20, 125.
18. [Covert, Lundberg & Lee (2021), Explaining by Removing: A Unified Framework for Model Explanation](https://jmlr.org/papers/v22/20-1316.html). JMLR 22(209), 1–90.
19. [Gan et al. (2026), Keywords Are Not Always the Key: A Metadata Field Analysis for Natural Language Search on Open Data Portals](https://doi.org/10.1007/978-3-032-16451-3_26). Computer-Human Interaction Research and Applications, 421–440.
20. [Statnikov et al. (2013), Algorithms for Discovery of Multiple Markov Boundaries](https://www.jmlr.org/papers/v14/statnikov13a.html). JMLR 14, 499–566.
21. [Buneman, Khanna & Tan (2001), Why and Where: A Characterization of Data Provenance](https://doi.org/10.1007/3-540-44503-X_20). ICDT, LNCS 1973.
22. [Khuller, Moss & Naor (1999), The budgeted maximum coverage problem](https://doi.org/10.1016/S0020-0190(99)00031-9). Inf Process Lett 70, 39–45.
23. [Goldschmidt, Nehme & Yu (1994), Note: On the set-union knapsack problem](https://doi.org/10.1002/1520-6750%28199410%2941%3A6%3C833%3A%3AAID-NAV3220410611%3E3.0.CO%3B2-Q). Nav Res Logist 41, 833–842.
24. [Satopaa et al. (2011), Finding a “Kneedle” in a Haystack: Detecting Knee Points in System Behavior](https://doi.org/10.1109/ICDCSW.2011.20). ICDCS Workshops.
25. [Dunn, Schultz & Musser (2026), Designing reproducible large-language-model-assisted scientific analyses](https://doi.org/10.1016/j.patter.2026.101644). Patterns 7(9), 101644.
26. [Brynjolfsson E, Li D & Raymond L (2025). Generative AI at Work](https://doi.org/10.1093/qje/qjae044). *Quarterly Journal of Economics* 140, 889–942.
27. [Bastani H et al. (2025). Generative AI without guardrails can harm learning: Evidence from high school mathematics](https://doi.org/10.1073/pnas.2422633122). *Proceedings of the National Academy of Sciences* 122, e2422633122.
28. [Uschold & Gruninger (1996), Ontologies: principles, methods and applications](https://doi.org/10.1017/S0269888900007797). Knowl Eng Rev 11, 93–136.
29. [Collins A, Brown JS & Newman SE (1989). Cognitive apprenticeship: Teaching the crafts of reading, writing, and mathematics](https://doi.org/10.4324/9781315044408-14). In Resnick LB, ed. *Knowing, Learning, and Instruction*, 453–494. Lawrence Erlbaum Associates.
