# Proposed scientific-question-driven MIAYBE reporting specification

**Historical proposal and projection record:** v0.3.0-proposal (#269/#271). The [final V1 provisional specification](miaybe-provisional-specification.md) incorporates accepted #38 and is the implementation entry point; the prior proposal, analysis, and earlier pending statuses below are retained for reproducibility. [#37](https://github.com/lewiscelllabs/bioprocess-sq/issues/37) implements the scoped lean V1 handoff, not an official MIAYBE release or publication mandate.

## Recommendation

The objective is to maximize scientifically valid, interoperable data reuse relative to incremental acquisition and curation burden. Review five high-priority **information roles**, not five universally mandatory spreadsheet fields. Preserve reportable identity and linkage, obtain applicable metadata from the data and its source systems wherever possible, and use selective extensions for the study designs that need them. Only request manual annotation where an applicable necessary information role cannot be supplied by a valid existing representation or reliable derivation. Do not require a measurement merely to improve the coverage curve.

The independent [#34 registry](candidate-information-requirements.md), [#35/#36 mechanism and ablation evidence](information-ablation.md), and [#98 figure protocol](companion-figure-protocol.md) precede and constrain the scientific claims. The [#257 acceptance](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178) accepts the methodology and shortlist for review, not a proven minimum. No legacy MIAYBE field was used in deriving or selecting the roles.

## Concrete review package

- [Machine-readable proposed definitions](../review/miaybe-proposal/specification.json), with [definition schema](../review/miaybe-proposal/specification.schema.json). Each proposal-local ID has a registry role, value schema, entity, cardinality/grain, conditional rule, units/basis, scientific rationale, capture alternatives and provenance requirements.
- [Shared conceptual semantic profile](../review/miaybe-proposal/semantic-profile.json) with explicit dispositions for all 66 registry roles and eleven concrete semantic bindings, plus [illustrative cross-source observations](../review/miaybe-proposal/harmonization-examples.json) and their [typed schema](../review/miaybe-proposal/harmonization-examples.schema.json).
- [Methodology assessment](../review/miaybe-proposal/methodology-assessment.json) contains normalized example records, pinned score diagnostics, stakeholder cross-evaluation and descriptive knee/sensitivity results.
- [Representative effective-information records](../review/miaybe-proposal/examples.json) with [record schema](../review/miaybe-proposal/examples.schema.json): a timed contrast, a categorical cross-section, an unresolved prospective example and manual fallback. These are invented metadata examples for structural review, not validated experiments or a proposed warehouse schema.
- [Reproducible assessment](../review/miaybe-proposal/assessment.json) with immutable input revisions and SHA-256, coverage denominators, evidence dispositions, role incidence and mechanism anchors, explicit uncovered SQIs, availability sensitivity and example-specific burden.
- [Limited downstream legacy review](../review/miaybe-proposal/legacy-review.json) with source checksum, five candidate core mappings and explicit extension deferrals.

IDs MIAYBE-P001–P011 are stable *within this proposal* and not official MIAYBE IDs. Each concept can be represented through a native data key, metadata inheritance, external link or structured annotation; it may need several physical columns or none newly entered. The normalized example transport tests the effective claims, not a mandated table structure. Actual implementation may resolve shared definitions at study, assay, clock or unit grain instead of requiring repeat entries. Multi-clone mixtures, time-varying comparison membership and unresolved multi-clock alignment require more information than this narrow profile represents.

| Proposal | Registry role | Information needed when applicable | Preferred capture |
| --- | --- | --- | --- |
| P001 | unit-id | Stable independent experimental unit identity and links | Existing persistent unit key or validated surrogate |
| P002 | measurement-unit | Quantity-specific unit/scale and basis for existing numerical observations | Instrument/column/unit dictionary; preserve original conversion basis |
| P003 | sample-time | Actual acquisition or event time for timed observations | Timestamp or verified elapsed time |
| P004 | time-origin | Reference event and its scope for elapsed/aligned timelines | Reuse declared clock and actual anchor when needed; once per clock |
| P005 | comparison-group | Contrast-specific actual/assigned membership for units in a comparison | Linked design or assignment table |
| P006 | method-id | Method identity and revision when method compatibility matters | Assay protocol/version linkage |
| P007 | release-time | Exact-version information availability for prospective use; independent of observation validity | Result availability/approval log, not collection time; preserve unknown separately |
| P008 | clone-id | Clone identity when clone context is relevant | Cell-bank/lineage accession |
| P009 | recipe-id | Actual formulation revision in relevant recipe-use context | Versioned preparation record |
| P010 | material-lot-id | Actual lot use where material-lot context matters | Dispensing/inventory trace |
| P011 | culture-mode | Actual mode/phase when relevant | Executed process configuration |

P006–P008 follow the six-to-eight role field-count portfolios in #98; P009 and P010 are the following two extensions. P011 appears in the illustrative burden-driven alternative at budget eight, making it a useful optional conditional definition. None is universally applicable. The five remaining field-scale candidates (site, scale, event status, follow-up time, condition ID) are explicitly deferred to long-tail review, not deemed unnecessary. The 50 other registry roles remain non-plotted baseline requirements or unresolved gaps; the proposal does not redefine them as annotation fields.

## Shared conceptual information model and iterative design

```mermaid
flowchart TD
    SQ[Scientific question universe] --> VAL[Independent scientific value]
    SQ --> REQ[Independent information requirements and alternatives]
    REQ --> MODEL[Implementation-neutral logical semantic model]
    MODEL --> MIS[Proposed MIAYBE reporting profile]
    MODEL --> CDM[TERROIR representational adequacy]
    VAL --> OPT[Coverage and burden portfolio analysis]
    MIS --> OPT
    CDM --> OPT
    CDM --> FEEDBACK[Preservation and harmonization gaps]
    FEEDBACK --> MIS
    OPT --> REVIEW[Review conditional core, extensions and data collection guidance]
    REVIEW --> MIS
```

Conceptual design comes before finalizing MIAYBE, not before every provisional experiment or production CDM implementation. The model grows out of the independent #34 scientific roles, not the legacy workbook or TERROIR. It accounts for all 66 roles at a logical level (11 scoped concrete reporting bindings, five deferred field-scale roles, 50 baseline or unresolved information roles). This is a logical contract, **not** a completed production CDM, a new ontology release, a new benchmark schema or a requirement to populate all roles. The CDM should represent all relevant information when available; the MIS should require only justified information when applicable and minimize incremental work to obtain it.

For the scoped worked profile, the baseline observation contract identifies study, independent unit and sample/observation target; quantity, analyte, value and basis; original and compatible canonical units/values; actual collection/event clock and independent availability state/release clock for prospective use; method, provenance, applicable design/factor/level context and route dependencies. More than sample metadata may be needed for a specific scientific question. A missing endpoint, uncertain contrast, inaccessible material composition or unverified alternative can prevent answerability even with a technically compliant report. Maintain status for unknown, unavailable, withheld, censored and not applicable; never substitute a guessed or numeric value for these states. A censored value requires its limit and qualifier to be preserved, not equated to the limit.

### Semantic harmonization and controlled vocabularies

The primary specification links each of the eleven elements to the versioned logical profile. It supplies a bounded **proposal-local** quantity dictionary (e.g. viable cell density versus total-cell density; glucose versus lactate mass concentration; viability with explicit viable/total count basis), documented exact unit scale factors, event origins, factor identity and process-mode vocabularies. Preferred production terminology should reuse established controlled vocabularies and unit systems where an approved versioned exact binding can be established (for example UCUM for units). No external ontology mappings are certified here; the local example terms are not claimed to be official UCUM codes. Maintainers must review vocabulary authority, release, aliases, assay meaning, and scientific compatibility. Unresolved or broader/narrower mappings remain gaps, not equivalent terms inferred from labels.

The [demonstration example](../review/miaybe-proposal/harmonization-examples.json) uses two invented data-source structures, each with explicit mappings, unit and sample grain, a controlled production-inoculation clock, resolvable procedure and material-use references, and explicit contrast factor/level and membership basis. The typed transport is illustrative; a real dataset can provide the effective information through data dictionaries, logs, tables, external references or derived metadata.

| Demonstration | Source A | Source B | Canonical (local scoped profile) |
| --- | --- | --- | --- |
| Viable cell density | 1,000,000 cells/mL | 1,000,000,000 cells/L | 1,000,000 cells/mL |
| Viability | 90% | 0.9 fraction | 0.9 viable/total |
| Glucose concentration | 2 g/L | 2,000 mg/L | 2 g/L |
| Collection time | 24 h | 1 d | 24 h relative to actual production inoculation |
| Release time | 25 h | 1.25 d | 25 h vs 30 h: preserve distinct availability |
| Comparison membership | early | arm-42 | Same explicit assigned feed-start factor/level (4 h); not label equivalence |

Checks demonstrate compatible conversion with original values, source/mapping version and provenance retained, distinct study namespaces and grain, explicit clocks and same-clock alignment provenance, method revision and contrast factor semantics. Preserve repeated observations and exact result versions even when the sample and quantity coincide. Negative tests reject viable/total analyte mismatch even with the same unit, mass/molar mismatch without a qualified conversion, incorrect unit or clock links, release before acquisition, wrong-grain material references, different factor level, different method version and numeric substitution for missing status. Censored status preserves the original limit/qualifier without claiming a point value. This is **representative semantic normalization only**: shared quantity and even shared procedure ID do not guarantee comparable assays, valid independence, actual exposure, biological equivalence or answerability. The example does not add a verified SQI or real-data finding.

Actual source values, measurement compatibility, external identifiers, recipe composition, multiple clocks, complex longitudinal/factor designs, true capture cost and unresolved baseline roles must be evaluated in context. This is why structural conformance and valid semantic normalization are necessary but insufficient for scientific adequacy. No blanket requirement for new data generation.

### Preliminary #38 feedback and availability correction

[PR #268 at 27c3dcf7681fefe8df867cf77247d66e3cee5ea2](https://github.com/lewiscelllabs/bioprocess-sq/pull/268) replayed seven analytical fixtures and 33 controls locally and identified a concrete limitation of the [prior #266 illustrative schema](https://github.com/lewiscelllabs/bioprocess-sq/blob/332720693de2450685a3bad5b23041ee6e307ecb/review/miaybe-proposal/harmonization-examples.schema.json): numeric release was required even for retrospective observations. That observation is **not** a demonstrated limitation of TERROIR. No authorized versioned TERROIR mappings or actual CDM round-trips were available; the selected frozen corpus payload was unavailable. Harmonizable portfolio coverage remains unknown, not zero. Final #38 feedback is still needed.

Do not confuse a recorded measurement's value/status with the time it became available. P007 preserves known release evidence even when not needed by a retrospective analysis; it does not require data entry for such use. When the exact-version release is missing, unknown, unavailable or withheld, keep the observed value, acquisition time, units, links and provenance unchanged. An omitted release record becomes an explicitly unresolved availability state in this example, not a missing measurement or fabricated timestamp. "Not applicable" also provides no availability evidence. A numeric value may remain a candidate for retrospective analysis, subject to method, population, design and other route-specific requirements; censored/missing measurements remain subject to their own handling rules.

| Observation state | Availability evidence relative to a declared cutoff | Retrospective numeric candidate* | Prospective timing eligibility* |
| --- | --- | --- | --- |
| Provided | Known actual release at or before cutoff, same aligned clock and sample acquired by cutoff | Yes | Yes |
| Provided | Released after cutoff | Yes | No |
| Provided | Unknown, omitted, unavailable, withheld, inapplicable or unaligned release | Yes | No |
| Missing/censored | Any | No point value | No numeric predictor |

*These are example-level value/timing gates, not evidence of scientific answerability or an assertion that a censoring-aware method cannot use censored data. Prospective use additionally requires the exact version, appropriate design/partition, no leakage, and any other scientific conditions. Acquisition and release must not be conflated or guessed from a nominal turnaround. Align actual distinct clocks only with documented origin, scope, transform/version and source. The executable demo handles only the same scoped declared clock and rejects incompatible or unbound claimed clocks. It does not implement a multi-clock transform; actual target representation should preserve unresolved timing/source rather than dropping the value.

The illustrative transport now permits omission or an explicit release-state object. A provided release has time, unit, clock and source; an unresolved state records reason and source without a numeric timestamp. Its normalizer preserves original/canonical time and the same-clock scale, scope and provenance. The replay checks a 25 h decision cutoff: timely at 25 h, delayed at 30 h, and a retained VCD value with unknown release (retrospective numeric candidate, never prospective without new timing evidence). Result versions in the demonstration have distinct observation identifiers; actual versioning and availability logs require validation. This is a proposal/transport revision (0.3.0-proposal and 0.2.0-logical-review); the earlier known-only example can be migrated by adding truthful release status and source, or omitting/marking unresolved release if not evidenced. Frozen #266 evidence remains reproducible at its immutable commit; no official schema migration is implied.

Other #38 preservation recommendations refine the existing baseline, not the eleven proposed roles or their conditional selection:

- Prioritize existing unit and observation links, analyte/quantity/basis, acquisition clock and actual vs assigned contrasts. Preserve repeated observations, sample grain and cardinality, original values/units, versioned conversions and source lineage instead of collapsing records on sample/quantity.
- Retain actual recipe revision, lot use and phase links. Link a composition or certificate only if its version, scope and actual use are established; recipe identity is not composition. Assigned intervention is not delivered exposure. Same method does not prove assay independence or calibration; qualified alternative routes need their independent lineage and dependencies. Missing outcomes or independent measurements cannot be supplied by annotations.
- Where source information exists, incorrect mappings, transformations or joins are representation/ETL remediation rather than new manual reporting burden. First use existing metadata, controller/LIMS records, verified derivation and linkage, then ask for known manual clarification where applicable. Keep missing source, ambiguous semantics, representation, transformation/query failures and analytical limitation separate. No actual CDM gap is diagnosed without versioned target schema, mapping and replay evidence.

No new SQI, sufficiency claim, role cost, priority score, portfolio or elbow result changes in this follow-up.

### #38 feedback contract

The [proposed MIAYBE–TERROIR reporting interface](miaybe-terroir-interface.md) supplements this unchanged specification with versioned acquisition evidence conditions, fictional positive/negative examples and a machine-readable feedback checklist for #38. It separates candidate reporting-pathway satisfaction from executable preservation and scientific answerability; final requirements remain pending #38 validation.

Use the logical model for scoped static TERROIR mapping and seven analytical/one eligible corpus round-trip checks where authorized. #38 should return a role/SQI-specific matrix with source binding, versioned CDM path, entity/link/grain parity, unit/basis transforms, time and provenance, mapping status (exact, transformable, partial/lossy, unsupported, ambiguous, untested) and gap class (source-reporting, semantic mapping, representational, ETL, access/query, scientific adequacy). Identify whether each gap may be resolved by existing/automatic/qualified-derived information, additional manual reporting, external linkage or new measurement; do not conflate a reporting gap with a CDM gap. Feed findings back to #37 before final recommendation; #99 synthesizes only reviewed evidence. The agreed V1 limits remain; external terminology binding, production warehouse design and expanded real-data testing require later review.

### Information, not data-entry obligations

The proposal uses this order of operations:

1. Establish applicable scientific scope and independence, existing observations and design; identify the context conditions, constraints and valid alternative paths.
2. Resolve each effective information role from an existing source: automatically capture or link native observations, metadata and provenance at their correct grain.
3. Use reliable derivation only when all required source inputs, units, scopes, transformations and verification are present. Record method/revision, stable source identifiers and validation. Do not use hidden reference truth, outcome-derived group assignments, nominal time schedules as actual times or delayed information as a predictor.
4. If the information is applicable and still missing, ask for **known** information once at the relevant grain. If unavailable, withheld or unknown, record that status and reason; do not report a fabricated value or claim answerability. If applicability is unknown, adjudicate the condition. If false, omit or explicitly mark not applicable; retain available release evidence independently of whether a retrospective analysis needs it.
5. Keep data-generation, linkage, external acquisition and computation distinct from annotation burden. A missing observation may make the question infeasible; it does not create a universal reporting or experimental obligation. Preserve independently justified provenance, governance, safety and reproducibility requirements regardless of their SQ incidence.

Examples require explicit design-context flags (true/false/null); they are assertions to validate during human review, not deduced by field presence. Experimental-unit and clock records supply required identity/origin once when such entities exist. Relative times must point to a declared clock and compatible scope. Timestamps include offsets; for two different clocks, the sample/release comparability remains unresolved until aligned. Missing release does not invalidate an otherwise usable retrospective value; applicable prospective claims remain gaps until availability is established. The example schema checks types, requiredness, status and derivation provenance; the validator checks links and selected semantic constraints (e.g., unit uniqueness and release chronology on the same clock). It does not certify UCUM compatibility, assay equivalence, source validity, causal design, real availability or scientific adequacy. Repeated claims represent reference-resolved information occurrences, not repeated manual entries.

### Alternatives and evidence

The original registry has AND within each route, OR between applicable routes, plus dependencies, indicated conditions, refinements and unresolved conditions. The assessment reuses #98's candidate-route and canonical-coverage functions rather than inventing alternative sets. No cross-view borrowing or independent credit for field participation.

- A1's run/day/VCD fixture, A2/A3's group/assignment mechanisms, A4's sample/release clock controls, and A5's method/calibration distinctions support review of these roles as mechanisms; their linked SQI anchors are listed by role in the assessment. They do not certify a reporting-field portfolio or prove necessity in all contexts.
- A6 distinguishes direct versus calibrated signal routes and inclusion-minimal sets of different sizes; A7 has two independently known four-field optima in its restricted universe (direct viability vs complement). These illustrate why reliable derivation or a qualified alternate representation should fulfill the information requirement instead of requiring duplicate fields. Equivalence must be scientifically validated for the actual data, measurement error, calibration, population and scope.
- SQI-0037 (direct zinc versus qualified disposition) and SQI-0043 (qualified qP versus mass/cell-exposure calculation) remain analytically proposed alternatives with dependencies, not demonstrated interchangeable routes. A recipe ID is not composition; comparison membership is not causal identification; method identity is not calibration or an independent reference; sample time is not release time.
- The accepted scope includes 33/33 analytical controls, 12 sufficient and 11 insufficient named fixture sets, two fixture proposals and four registry proposals, 11 anchors and zero newly verified catalog SQIs. Four eligible existing synthetic baselines matched 12/12 each (SQI-0001/0002/0003/0017); fixed-method withdrawals led to abstention. This is method-specific dependence, not proof of intrinsic non-identifiability or manual field necessity. Qualified substitution/recomputed recovery are unresolved; three contexts remain limited diagnostics. Eight alternate views retained required observations and 13 were inapplicable; no new verified routes.

## Portfolio projection and burden

All numbers below are **conditional role-portfolio projections**, with all 221 canonical SQs and 286 catalog SQIs retained. Counts require a *complete candidate route*, not just an associated role. Any-instance counts each canonical SQ once when at least one instance has a candidate route; all-catalog counts require every instance. All nonplotted roles (observations, design, context, linkage, computation and provenance) are optimistically assumed available, unresolved modifiers omitted and declared OR paths presumed feasible. At zero plotted roles five SQs have candidate routes entirely in that assumed baseline. These results cannot be interpreted as measured answerability or actual coverage of a dataset.

| Portfolio (additional roles beyond baseline) | Role proxies | Illustrative burden | Any-instance SQ / 221 | All-catalog SQ / 221 | SQI / 286 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline only | 0 | 0 | 5 | 5 | 5 |
| Five-role shortlist | 5 | 6 | 138 | 116 | 150 |
| + method | 6 | 8 | 151 | 136 | 180 |
| + release time | 7 | 9 | 173 | 158 | 214 |
| + clone | 8 | 11 | 182 | 173 | 231 |
| + recipe | 9 | 13 | 191 | 188 | 246 |
| + lot | 10 | 15 | 205 | 202 | 262 |
| All defined roles (including mode) | 11 | 16 | 208 | 205 | 266 |

The five-role shortlist covers 62.4% of canonical SQs by the optimistic any-instance projection, 52.5% by all-instances. Costs count each selected role proxy as 1 (reporting) or 2 (linkage), not actual columns, minutes, dollars or manually entered values. The five-role set was stable across #98's scientific/commercial/balanced and uniform matched field-count scenarios and missing-score fills; burden-based choices differ. #98's heuristic is not a global optimum and no defensible minimum coverage threshold or empirical elbow is established. Choose conditional modules by scientific use case and data availability, not a compulsory cutoff.

Sensitivity: if unresolved modifiers or route-specific conditions are withheld, instead of optimistically admitting them, the shortlist projects only 124 any-instance SQs, 107 all-catalog SQs and 136 SQIs (eight roles: 170, 158 and 213). This is a conservative scenario **still assuming the nonplotted baseline**, not a statistical bound. The eligible candidate-route population in this sensitivity is 207 SQs / 263 SQIs; full denominators remain 221/286. Independently removing a shortlist role while retaining the optimistic baseline changes projected any-instance coverage to 14 (unit ID), 38 (measurement unit), 73 (sample time), 73 (time origin), or 99 (comparison group). This is conditional portfolio leverage, not tested field necessity. If endpoint-observation, observation-link or design-assignment is unavailable across the candidate population, the shortlist projects 17, 18 or 109 any-instance SQs respectively: metadata alone does not supply those baseline requirements.

The verified-only stratum is **unavailable**: 0 admitted complete tested reporting routes, 286/286 SQIs without a scoped tested requirement count. No verified coverage percentage is computed. Every figure and estimate is synthetic/advisory or candidate-level; real-data validation and independent scientific adjudication remain outstanding.

### Priorities, coverage utility and the PI's elbow analysis

Retain the PI-requested ranked field-support figure and unweighted cumulative complete-route coverage versus role count, as in the accepted [#98 figure protocol](companion-figure-protocol.md). Also retain stakeholder-weighted versus count and illustrative role-burden comparisons. The ideal objective is impact-weighted **harmonizable** scientific reuse versus incremental acquisition and curation burden; do not treat projected role coverage as that realized outcome. A normalized fractional objective splits a canonical SQ's weight across its representative SQIs, avoiding both full credit for a single instance and overweighting parents with more instances. Retain any-instance and all-catalog-instance interpretations. In V1, evaluate the existing #98 weighted-any-instance selections using the fractional metric; do not imply that fractional portfolios were newly optimized or that the original figures were replaced.

[#97/#173 frozen priority handoff](https://github.com/lewiscelllabs/bioprocess-sq/tree/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/handoff-v0.2.1) supplies the five registered dimensions independently of current feasibility and cost. Uniform canonical weighting remains primary; the academic/scientific, balanced and commercial policies are provisional sensitivities with unknown scores filled at 0, 2.5 and 5. These are policy scenarios, not empirical cost or impact estimates. The handoff distributes weights across 285 eligible designs; #98 uses all 286 catalog SQIs when splitting each of the 221 parent weights for fractional coverage. We reuse that convention for comparability.

| #97 dimension | Known | Known mean / 5 | Known scores 4–5 | Unknown / 221 |
| --- | ---: | ---: | ---: | ---: |
| Demand | 189 | 3.93 | 153 | 32 |
| Actionability | 177 | 3.97 | 158 | 44 |
| Generalizability | 180 | 3.34 | 76 | 41 |
| Unmet need | 188 | 3.76 | 147 | 33 |
| Economic/commercial value | 30 | 3.93 | 28 | 191 |

Of 1,105 dimension entries, 764 are known and 341 unknown. Of known values, 562 (73.6%) are 4–5 and 503 (65.8%) exactly 4; only 29 canonical SQs have all dimensions scored. Economic value has 28/30 at 4, two at 3, none at 5, and 191 unknown. Midpoint-imputed academic/commercial composite scores have Pearson correlation 0.9100; their mean (SD) scores are 70.30 (12.10) and 64.60 (9.51) out of 100 respectively. This is score compression, not literal equality. Publication/sample selection, common model/evidence, missingness and imputation may produce apparent stability. It is not established whether the rubric was too generous or the independently selected questions genuinely concentrate value. No invented economic ROI, artificially inflated variance or new scoring run. Independent evidence and calibration review remain [#174](https://github.com/lewiscelllabs/bioprocess-sq/issues/174).

Cross-evaluation of the fixed #37 portfolios (any-instance percent of total SQ weight, midpoint fill; *conditional* projection):

| Roles | Uniform | Academic | Balanced | Commercial |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 62.4% | 63.7% | 63.8% | 63.7% |
| 8 | 82.4% | 82.9% | 83.0% | 83.0% |
| 11 | 94.1% | 94.1% | 94.2% | 94.2% |

The machine artifact retains all three aggregation measures at each fill/scenario (e.g., the five-role midpoint weighted fractional projection is ~58.2% for each stakeholder policy versus 57.2% uniform). The close results should **not** establish robustness to genuinely distinct priorities: score compression and missingness matter.

To directly address the PI's elbow request, apply a descriptive normalized maximum positive distance to the endpoint chord on the existing complete-route curves (report tied knees; no knee for a flat/linear gain; retain adjacent marginal gains). This is a shape diagnostic, not a new optimizer or an empirically justified target. The accepted heuristic maximizes weighted any-instance coverage. The illustrative primary and all three stakeholder/fill scenarios identify a candidate knee at **seven role proxies**, or **nine role-burden units**, selecting the original five plus method and release time at that point. Uniform projection at seven is 173/221 any-instance, 158/221 all-catalog, 214/286 SQIs. The five-role shortlist remains a separate agreed review-priority set, not the calculated knee.

Sensitivity to unresolved applicability and actual baseline availability, using the same #98 algorithm with restricted candidate routes (uniform weighting, full role universe; not verified harmonization):

| Scenario | Role-count knee | Role-burden knee | Any-instance at role knee / 221 | Full-budget any-instance / 221 |
| --- | ---: | ---: | ---: | ---: |
| Optimistic accepted projection | 7 | 9 | 173 | 221 |
| Withhold unresolved/route conditions | 7 | 9 | 160 | 207 |
| Endpoint-observation unavailable | 8 | 10 | 33 | 38 |

The missing-endpoint case selects a different provisional portfolio including deferred event-status/follow-up roles. This is not an instruction to add those fields; it illustrates instability and the consequences of optimistic data availability. The full denominator remains 221/286 even where candidate routes are excluded. Costs are illustrative role proxies, not measured manual effort; actual cost curves and harmonizable portfolio projections require source-specific availability and semantics, #38 feedback, qualified alternatives and later empirical workflow data. Reporting an apparent knee with its sensitivity and limitations preserves the PI figure without asserting a universal mandatory minimum.

### Effective claims versus manual burden

| Illustrative record set | Applicable occurrences | Existing / automatic / derived | Manual | Gaps in applicable information | Unknown applicability |
| --- | ---: | ---: | ---: | ---: | ---: |
| Timed contrast | 18 | 11 / 6 / 1 | 0 | 0 | 0 |
| Categorical cross-section | 1 | 1 / 0 / 0 | 0 | 0 | 0 |
| Unresolved prospective use | 6 | 2 / 2 / 0 | 0 | 2 | 1 |
| Manual fallback | 3 | 2 / 0 / 0 | 1 | 0 | 0 |

The alternative all-manual scenario would reenter 18, 1, 4 and 3 provided occurrences respectively, including repetitions that would normally be resolved by reference. Missing information cannot be fixed merely by declaring manual entry mandatory. These are deterministic counts from the examples and not observed workload/cost savings. Reused definitions and capture infrastructure/provenance overhead can change actual effort. Human workflow measurement belongs in later validation.

## Limited downstream legacy comparison

After independent definitions and projections were established, inspected the supplied comparison workbook's guide, worksheet instructions, fields and unit information. The filename states v0.16-b, but the internal Start Here and Field Guide label it draft v0.1. Its SHA-256 and field locators are recorded in the limited review; do not claim a verified official revision or semantic equivalence. Only the five review-priority roles were compared; no workbook or source data is redistributed.

The comparison suggests partial run/sample-key support, quantity-specific measurement units, timestamp/time-zone and elapsed-time support and a study-level origin convention. Explicit contrast membership at the independent unit grain is ambiguous or missing. Existing protocol/factor fields are not automatically equivalent to a comparison-group key. Check actual unit grain, identifier linkage, units/basis, actual versus scheduled times, reference-clock scope and assigned vs observed group. Other legacy fields not mapped here are **unassessed**, not deletion candidates. For V2, confirm source authority and revision with MIAYBE maintainers, review concrete semantics and alternatives, then test complete legacy routes against suitable data. No legacy coverage or field-count saving estimate is warranted. This optional comparison never gates the de novo proposal.

## Reproduce and review

From a full checkout with the pinned Git history and requirements installed:

```sh
python scripts/assess_miaybe_proposal.py --output /tmp/miaybe-assessment.json
cmp /tmp/miaybe-assessment.json review/miaybe-proposal/assessment.json
python scripts/assess_miaybe_methodology.py --output /tmp/miaybe-methodology.json
cmp /tmp/miaybe-methodology.json review/miaybe-proposal/methodology-assessment.json
python -m unittest discover -s tests -p 'test_miaybe*.py'
python -m unittest discover -s tests -p test_companion_figures.py
```

For a verified offline snapshot, pass `--evidence-root /path/to/snapshot` and set `MIAYBE_EVIDENCE_ROOT` for the proposal and methodology tests; the runners check every input digest, including the #98 implementation. Optionally use `--legacy-workbook /path/to/workbook.xlsx` (requires openpyxl) to verify the checksum and referenced guide IDs, without copying content or certifying semantic adequacy.

Human reviewers should adjudicate: (1) equivalence of each type/unit and semantic grain; (2) applicability and explicit unknowns; (3) actual system capture and derivation feasibility; (4) alternatives and baseline availability by study; (5) incremental burden including repeated observations, provenance and feasibility. Retain the original standard and existing data during any migration. A future approved release could assign official IDs, publish capture guidance and test migration/compatibility with the verified version, but those governance decisions belong to MIAYBE maintainers. The proposed profile may inform #38 and #99; it is not a TERROIR mapping or a scientific approval.

The revised proposal supplies scoped conceptual and reporting definitions, candidate coverage, explicit unresolved evidence, structural and illustrative semantic examples, frozen priority and descriptive elbow diagnostics, and the limited downstream comparison. Final #37 recommendation awaits review and scoped #38 feedback; do not merge as a final standard. Long-tail mapping, external terminology qualification, production redesign, additional scientific bindings/experiments, real-data validation, workflow instrumentation and official release are not part of this PR.
