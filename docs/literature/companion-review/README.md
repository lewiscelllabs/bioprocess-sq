# How much information is enough?

**The defensible claim is a proposed test of a reporting specification.** Each major operation has precedent, including empirical selection of reporting information, derivability exceptions, question-to-element mapping, metadata ablation, preference weighting and cost-constrained selection. The open scientific question is whether a reporting recommendation survives changes in what scientists value, what it costs to collect and report information, and which substitutes are actually available.

[Reviewed bibliography and evidence matrix](evidence.md) · [Search log and access limits](search.md) · [Review brief](https://github.com/lewiscelllabs/bioprocess-sq/issues/105) · [Manuscript plan](https://github.com/lewiscelllabs/bioprocess-sq/issues/99)

This targeted review found no demonstration in the material examined of the entire sequence below with the same scientific endpoint. The review cannot establish priority. The strongest potential contribution is the evidence connecting the steps, especially a test that could reject a proposed common core. A workflow diagram or a single attractive elbow would leave that contribution untested.

## Related work for the manuscript

The information needed to reuse a dataset depends on the intended use (Wang & Strong, 1996). Competency questions have long served to specify what a representation must support (Grüninger & Fox, 1995), and the Singapore Framework makes functional requirements a basis for evaluating metadata profiles (Nilsson et al., 2008). The Data Tag Suite translates use cases into questions and traces metadata elements to use cases or existing models (Sansone et al., 2017). In cell migration research, reporting guidelines, vocabularies and formats were developed together, with competency questions helping to define vocabulary scope (Gonzalez-Beltran et al., 2020).

Empirical evidence has also informed minimum reporting standards. Hecht et al. (2018) tested how experimental factors affected bacterial growth and productivity and proposed a modular standard that allows some information to be omitted when derivable or inapplicable. In animal research, Moresis et al. (2024) reconsidered reporting requirements for reuse of individual records. For fermentation experiments and devices, community workshops informed graded requirements and tools for validating submissions (Georgakilas et al., 2026). These examples raise a further question. If a scientist receives a reduced record of an otherwise adequate study, can the scientist still recover a specified answer to an agreed tolerance?

Musen et al. (2022) and Batista et al. (2022) describe how to make adherence to reporting requirements measurable. Utility can also be tested directly. Standardization improved retrieval in a biomedical metadata benchmark (Sundaram et al., 2026), and field ablation has been used to measure dataset discovery performance (Gan et al., 2026). For scientific inference, the target of such a test is the answer obtained from the data. Interpretation depends on the removal rule (Covert et al., 2021), the permitted analysis and the availability of alternative evidence (Statnikov et al., 2013).

We propose to establish which questions can be answered against independent references, then test which combinations of measurements, context and provenance preserve those answers. Building on budgeted coverage (Khuller et al., 1999) and shared-cost selection (Goldschmidt et al., 1994), we would count a question only when an entire tested route remains available. We would then assess whether the recommended reporting set changes with scientific priorities, acquisition and reporting costs, or access to alternative evidence. A synthetic bioprocessing application can test this procedure under controlled assumptions. Experimental generalization remains an open question.

## What a competing approach could already deliver

Keys refer to the [matrix](evidence.md). Each comparison specifies what would count as additional evidence. These are proposed comparisons, with no benchmark results reported here.

| Competing decision rule | What it already delivers | Discriminating comparison |
| --- | --- | --- |
| Functional profiles, ontology tests and DATS (B02, B08–B11, X03–X04) | Questions, executable checks, use-case traceability and scoped coverage | Include a valid query returning data from an unsuitable design. Can the evaluation decline the inference even though the query succeeds? |
| Consensus, modular checklists and reuse-specific pruning (B03, B06–B07, B12–B13, B24, X02, X07) | Justified tiers, domain expertise and practical implementation | Compare the same eligible questions at matched burden with expert tiers and the pinned incumbent specification. Credit obligations outside the question set separately. |
| Experimental factor screening (H) | Direct biological evidence that varying conditions can alter outcomes, plus conditional reporting | Keep the observations fixed and vary what the analyst can see. A factor may matter biologically yet be recoverable by another route. Conversely, a linkage can be essential without affecting biology. |
| Weighted completeness, conformance and retrieval (B04–B05, X05–X10) | Field ranking, stakeholder profiles, empirical quality checks and downstream ablation | Compare ranks to complete-answer recovery, including a compliant record with inadequate evidence. Use discovery and adherence as separate outcomes. |
| Predictive selection, provenance witnesses and database planning (B20–B21, X11–X15) | Removal and retraining, multiple minimal predictors, alternative derivations, costed query plans | Require the same target, timing, evidence standard and permitted assumptions after substitution. A similar prediction score cannot rescue an unidentified causal contrast. |
| Budgeted coverage, union costs and robust selection (X16–X19) | Cost-aware decisions, shared prerequisites, worst-case objectives and knee detection | Estimate the price of using one fixed specification across scenarios. Separate stable utility from stable field membership and test whether any candidate meets the declared floor. |

**What could weaken the paper.** A simpler expert or frequency rule may perform as well at matched burden. A stable recommendation may reflect only one generator’s redundancy structure. Different cores can deliver indistinguishable utility. If independent held-out tests fail, restrict claims to the evaluated designs and explain the failures. If equivalent prior integration is found, position the study as a comparative application and reproducible evaluation. Do not claim a first empirical MIS, first question-led framework, first metadata ablation, new optimization algorithm, globally minimal standard or demonstrated cross-domain transfer.

## Recommended protocol changes before analysis

### Establish what can be answered

1. Freeze scientific questions independently of the incumbent specification and corpus derivations. For each concrete instance, fix the estimand, unit of assignment, eligible design, decision time, permissible inputs and methods, reference, threshold and uncertainty rule. Separate verification of code, scientific qualification and human approval. Catalog expressibility in the [six-question probe](../../../papers/VALIDATION.md) measures a different endpoint.
2. Require a reference-complete pass before attributing any failure to withheld information. Use independent calculations or planted truth isolated from analysts, a leakage audit and a deliberately non-identifiable control. Flag shared assumptions between generator and evaluator. Retain unsuitable, baseline-failed, ambiguous and untested cases in the full inventory with reasons. Report both population and eligible denominators.
3. Use the ADEMP structure of aims, data-generating mechanisms, estimands, methods and performance measures (B18–B19). Pair interventions on identical studies, repeat across independent seeds and report Monte Carlo uncertainty. Hold out whole study or lineage groups and at least one mechanism family from selection and tuning. Resample independent groups jointly across questions sharing studies. Do not count repeated measurements or related instances as independent replications.

### Separate a missing field from missing information

Use two interventions. **Field removal** leaves legitimate alternate representations intact. **Information removal** blocks all routes that would reveal the targeted fact under the declared access rules, including aliases, cached derivatives, joins and external lookup. Audit time cutoffs, oracle exposure and preprocessing fitted before the split. Distinguish exact reconstructions from noisy proxies. Test proxy availability as a scenario and document any changes to precision, assumptions or bias. An inferred substitute must pass the original criterion.

For example, an elapsed interval can be reported directly or computed from two aligned timestamps with valid event linkage. Removing the interval alone tests direct reporting. Also breaking the timestamp route tests loss of the information. Record any other facts lost through that intervention and use matched controls to detect collateral damage. This is a conceptual example, with no catalog mapping or tested result.

Run single and joint removals, a sham intervention and matched random removals. Separate a fixed pipeline’s dependence from recovery after allowed recomputation or refitting on training data alone (B20, X11). Validate candidate routes independently before crediting them. A successful route establishes conditional sufficiency. Failure of one method does not establish necessity. Report the explored search space and unresolved alternatives. Single deletions certify inclusion-minimality only with a justified monotonicity argument or additional subset checks. A global minimum needs an exhaustive search or certificate for the stated objective.

### Count complete answers and charge shared costs once

For eligible instance *i* under scenario *s*, let *Rᵢₛ* contain only routes that passed with the required assumptions. Credit *i* if at least one route is wholly contained in the allowed information recoverable from the selected portfolio and baseline. Require the appropriate measurements and links. Where extra inputs can degrade a fixed method, allow explicit selection of the tested subset or retest the actual portfolio. Otherwise containment is only a projected opportunity.

Give each canonical question one weight. Within it, average the eligible instance indicators with weights summing to one, and report any-instance and all-instance sensitivity. Sum these fractions with normalized canonical weights. Show raw counts alongside. For each ranked field, distinguish presence in any tested route from presence in every tested route for an instance. Never infer total answerability by adding support counts.

**Counterexample to greedy selection.** Suppose two unit-cost fields A and B together unlock a question worth three, and C alone unlocks another worth one. At budget two, greedy marginal gain picks C first and can never finish the pair. B gains zero alone and three after A, violating diminishing returns. Ordinary weighted maximum coverage (X16) cannot supply the usual guarantee. With one required bundle per task and additive costs on the union of fields, set-union knapsack (X17) is a closer model. With alternatives, use a binary decision for each field, require every prerequisite for an active route, and cap task credit at one across routes. Charge a shared prerequisite once per actual billing unit. Verify small cases by enumeration, report solver gaps or bounds and label heuristic candidates.

### Test the proposed core on three axes

Cross the axes below. First vary one at a time at a fixed budget to identify causes, then cross them to expose interactions. Freeze a common evaluation population where possible and report losses of feasibility separately when availability changes.

| Axis | Prespecified contrasts | Stress test |
| --- | --- | --- |
| Scientific priorities | Uniform canonical weights, equal-dimension, balanced, academic and commercial scenarios, plus objective-specific and top-three views | Keep demand proxies distinct from impact and cost. Bound missing scores and retain rare questions in the primary inventory. |
| Burden | Field count, recurring annotation time, fixed setup, linkage and validation work, and separate measurement investment | Vary automation, reuse frequency and joint costs. Require units and evidence ranges. Keep assumed prices separate from observed costs and prohibit unpriced new measurements in annotation-only comparisons. |
| Substitutability | Direct only, independently verified deterministic routes, and qualified imperfect substitutes under realistic access, precision and timing limits | Hold truth fixed, disable a route or degrade it, and retest. Challenge the designed redundancy with an independently specified held-out variant. Track eligibility shifts and collateral losses. |

Compare frequency, weighted ranking, optimized and incumbent portfolios on the same cost and eligibility basis. Plot coverage against count and burden separately. Prespecify the budget range, normalization and knee sensitivity, compare distance to the endpoint chord with marginal gains and a threshold-based decision, and retain the Pareto frontier when knees disagree or disappear (X19). Reoptimized portfolios need not be nested. Show swaps between budgets.

For each budget, score every selected portfolio in **every** scenario without reselecting it. Mark over-budget portfolios infeasible. For feasible ones report the difference from that scenario’s best coverage, distinguishing exact regret from a gap to the best known candidate. Report selection frequency and Jaccard overlap across near-ties and resampled studies alongside coverage loss. Retest the intersection as its own portfolio. Two equally useful routes can have an empty intersection.

Set minimum acceptable coverage and subgroup safeguards with stakeholders before viewing outcomes. Recommend a universal annotation item only within declared applicability. Separate conditional extensions, measurement investments and independent regulatory, safety, stewardship or provenance obligations. If no portfolio meets the prespecified criteria, report the competing portfolios and sources of instability. A null or unstable core is a valid possible outcome.

### Keep the handoff auditable

The proposed reporting specification (MIAYBE) and its representation in the ARBOR warehouse common data model (TERROIR) need separate tests. After independent derivation, compare with pinned standards, then check whether transformations preserve joins, timing, units and answers. Distinguish collection, reporting, representation, access and analysis failures. Retain versioned evidence and rerun old cases. Experimental testing belongs to the subsequent cycle described in the [roadmap](../../../ROADMAP.md).

Record model-assisted curation separately from engineering and any live analytical calls (D). Freeze artifacts, revisions and human decisions, state missing model metadata and test whether reported outputs can be regenerated without a live model. Human review of this synthesis and of proposed scientific decisions remains outstanding.
