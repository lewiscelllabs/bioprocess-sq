# Proposed scientific-question-driven MIAYBE reporting specification

**Status:** v0.1.0-proposal, human review only. [#37](https://github.com/lewiscelllabs/bioprocess-sq/issues/37) implements the scoped lean V1 handoff, not an official MIAYBE release or publication mandate.

## Recommendation

Review five high-priority **information roles**, not five universally mandatory spreadsheet fields. Preserve reportable identity and linkage, obtain applicable metadata from the data and its source systems wherever possible, and use selective extensions for the study designs that need them. Only request manual annotation where an applicable necessary information role cannot be supplied by a valid existing representation or reliable derivation. Do not require a measurement merely to improve the coverage curve.

The independent [#34 registry](candidate-information-requirements.md), [#35/#36 mechanism and ablation evidence](information-ablation.md), and [#98 figure protocol](companion-figure-protocol.md) precede and constrain the scientific claims. The [#257 acceptance](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178) accepts the methodology and shortlist for review, not a proven minimum. No legacy MIAYBE field was used in deriving or selecting the roles.

## Concrete review package

- [Machine-readable proposed definitions](../review/miaybe-proposal/specification.json), with [definition schema](../review/miaybe-proposal/specification.schema.json). Each proposal-local ID has a registry role, value schema, entity, cardinality/grain, conditional rule, units/basis, scientific rationale, capture alternatives and provenance requirements.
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
| P007 | release-time | Exact-version information availability for prospective use | Result availability/approval log, not collection time |
| P008 | clone-id | Clone identity when clone context is relevant | Cell-bank/lineage accession |
| P009 | recipe-id | Actual formulation revision in relevant recipe-use context | Versioned preparation record |
| P010 | material-lot-id | Actual lot use where material-lot context matters | Dispensing/inventory trace |
| P011 | culture-mode | Actual mode/phase when relevant | Executed process configuration |

P006–P008 follow the six-to-eight role field-count portfolios in #98; P009 and P010 are the following two extensions. P011 appears in the illustrative burden-driven alternative at budget eight, making it a useful optional conditional definition. None is universally applicable. The five remaining field-scale candidates (site, scale, event status, follow-up time, condition ID) are explicitly deferred to long-tail review, not deemed unnecessary. The 50 other registry roles remain non-plotted baseline requirements or unresolved gaps; the proposal does not redefine them as annotation fields.

### Information, not data-entry obligations

The proposal uses this order of operations:

1. Establish applicable scientific scope and independence, existing observations and design; identify the context conditions, constraints and valid alternative paths.
2. Resolve each effective information role from an existing source: automatically capture or link native observations, metadata and provenance at their correct grain.
3. Use reliable derivation only when all required source inputs, units, scopes, transformations and verification are present. Record method/revision, stable source identifiers and validation. Do not use hidden reference truth, outcome-derived group assignments, nominal time schedules as actual times or delayed information as a predictor.
4. If the information is applicable and still missing, ask for **known** information once at the relevant grain. If unavailable, withheld or unknown, record that status and reason; do not report a fabricated value or claim answerability. If applicability is unknown, adjudicate the condition. If false, omit or explicitly mark not applicable.
5. Keep data-generation, linkage, external acquisition and computation distinct from annotation burden. A missing observation may make the question infeasible; it does not create a universal reporting or experimental obligation. Preserve independently justified provenance, governance, safety and reproducibility requirements regardless of their SQ incidence.

Examples require explicit design-context flags (true/false/null); they are assertions to validate during human review, not deduced by field presence. Experimental-unit and clock records supply required identity/origin once when such entities exist. Relative times must point to a declared clock and compatible scope. Timestamps include offsets; for two different clocks, the sample/release comparability remains a gap until aligned. The example schema checks types, requiredness, status and derivation provenance; the validator checks links and selected semantic constraints (e.g., unit uniqueness and release chronology on the same clock). It does not certify UCUM compatibility, assay equivalence, source validity, causal design, real availability or scientific adequacy. Repeated claims represent reference-resolved information occurrences, not repeated manual entries.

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
python -m unittest discover -s tests -p test_miaybe_proposal.py
python -m unittest discover -s tests -p test_companion_figures.py
```

For a verified offline snapshot, pass `--evidence-root /path/to/snapshot` and set `MIAYBE_EVIDENCE_ROOT` for the proposal test; the runner checks every input digest, including the #98 implementation. Optionally use `--legacy-workbook /path/to/workbook.xlsx` (requires openpyxl) to verify the checksum and referenced guide IDs, without copying content or certifying semantic adequacy.

Human reviewers should adjudicate: (1) equivalence of each type/unit and semantic grain; (2) applicability and explicit unknowns; (3) actual system capture and derivation feasibility; (4) alternatives and baseline availability by study; (5) incremental burden including repeated observations, provenance and feasibility. Retain the original standard and existing data during any migration. A future approved release could assign official IDs, publish capture guidance and test migration/compatibility with the verified version, but those governance decisions belong to MIAYBE maintainers. The proposed profile may inform #38 and #99; it is not a TERROIR mapping or a scientific approval.

Lean V1 is satisfied by scoped definitions, candidate coverage, explicit unresolved evidence, structural examples and the limited downstream comparison. Long-tail mapping, additional bindings/experiments, real-data validation, workflow instrumentation and official release are not part of this PR.
