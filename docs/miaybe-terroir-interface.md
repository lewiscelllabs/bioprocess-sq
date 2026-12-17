# Proposed MIAYBE – TERROIR reporting interface

**Historical accepted #271 contract:** provisional 0.1.0 interface under [#37](https://github.com/lewiscelllabs/bioprocess-sq/issues/37). Accepted [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38) feedback is incorporated in the [final V1 provisional specification](miaybe-provisional-specification.md); use its refined role checks with this unchanged common/pathway interface. This is the reporting side of the iterative design, not a physical data model, a production import API, an official MIS or a claim of conformance.

The [independent information registry](candidate-information-requirements.md) and accepted evidence remain the basis for TERROIR's independent executable design. The [merged #269 proposal](https://github.com/lewiscelllabs/bioprocess-sq/pull/269) (commit `0b5262646294e5e902e1ff1e37035a3beec87338`, proposal 0.3.0, logical profile 0.2.0) already defines 11 scoped information roles and their applicability/capture options. This interface makes the evidence required for these options machine-readable without altering the pinned specification, semantic profile, registry, assessments, SQ-derived alternatives, role-cost assumptions or elbow results. Preliminary [#38 review](https://github.com/lewiscelllabs/bioprocess-sq/pull/268) informed the distinction between source, representation and scientific failures; that review did not test an actual TERROIR implementation. No new role, benchmark, external integration or CDM design work is authorized here.

## Handshake and responsibility

1. **MIAYBE**: identify an applicable information-role occurrence (stable proposal/registry identifier, study namespace, correct entity/grain, exact record/version and context); supply the effective value/status and acquisition evidence. Do not make a form field compulsory just because a scientific route needs information.
2. **ARBOR/source adapter**: capture or resolve data at the existing grain and preserve raw identity, original value, unit/basis, time/source/status and versioned transformations. Report lack of source or access separately from ambiguous mappings; no guessed values or joins.
3. **TERROIR (#38)**: independently choose canonical representation and executable mapping/query path from the SQ requirements. Use the interface to test preservation of the information and its provenance—not to derive warehouse tables from the proposed MIS. No physical path is asserted by #37. The interface records both the reporting entity/grain and the already declared logical entity identifier (e.g. unit-level comparison membership relates to the comparison-design concept); neither is a physical table name. The target record and revision in the example envelope identify the effective claim via source/snapshot linkage, not an additional manual-data-entry requirement.
4. **Scientific evaluation**: confirm complete applicable scientific routes and recover the existing reference results under the existing assumptions. Passing acquisition evidence conditions establishes neither representational adequacy nor an answerable SQ/SQI.

The [machine-readable interface](../review/miaybe-proposal/reporting-interface.json) references the immutable SHA-256-pinned [specification](../review/miaybe-proposal/specification.json), [semantic profile](../review/miaybe-proposal/semantic-profile.json), [coverage assessment](../review/miaybe-proposal/assessment.json) and [methodology assessment](../review/miaybe-proposal/methodology-assessment.json). It includes the common and pathway-specific evidence conditions, a role-specific check and external-link condition for each of the eleven stable proposal IDs, a feedback checklist, and 17 fictional acquisition examples. Its [schema](../review/miaybe-proposal/reporting-interface.schema.json) and [checker](../scripts/check_miaybe_interface.py) intentionally validate **illustrative evidence declarations**, not live source records. A declared supported condition with a source reference is a candidate for independent verification, not evidence that a URL, key, transform or external certificate was actually validated.

## Acquisition acceptance

All candidate pathways require known applicable context, a value valid against the pinned role value schema, matching identity/grain/semantics and source record/revision. Unknown or unresolved applicability earns no credit. Additional evidence depends on the method:

| Pathway | Evidence needed | Example | What does not qualify |
| --- | --- | --- | --- |
| Existing data | Verified dataset key/dictionary or existing record bound to the correct entity and meaning | Quantity, basis and unit inherited from a column dictionary | A header or row number alone |
| Automatic capture | Versioned extraction, source inputs and validated mapping; preserve multiplicity and original values | Persistent experimental-unit key or release log | Automatically generated guess or unqualified join |
| Reliable derivation | Versioned method, complete accessible input records, documented applicability and validated derivation independent of reference truth | Actual sample elapsed time from acquisition and origin records | Nominal schedule; undocumented conversion or calibration |
| External linkage | Resolvable versioned record, access for intended authorized recipient, exact semantic and use linkage | Protocol accession with revision and observation binding; actual recipe-use record | DOI/URL/identifier without accessible content or actual linkage |
| Manual annotation | Known, traceable information at the correct grain and evidence that all existing, automatic, derived and external paths are unavailable, unqualified or inapplicable | One documented actual clock definition | Re-keying available qualified information, or fabricating unavailable facts |

The scoped rule is AND across all common, element and pathway evidence conditions for one candidate route, OR across qualified **acquisition** pathways for that occurrence. The underlying **scientific** sufficiency alternatives, applicability and AND dependencies in the independent registry are separate and unchanged. The checker reviews one occurrence at a time, not an entire dataset: the consumer should avoid double-entry/credit for multiple successful acquisition routes for the same occurrence. No empirical cost or selection algorithm is introduced.

All 11 definitions retain the applicability and preferred capture/derivation/manual options from the pinned specification; external linkage is conditional on the following evidence, not a requirement to publish all external records:

| Role (ID) | Key condition for all pathways | Example nonmanual route and external linkage condition |
| --- | --- | --- |
| Unit identity P001 | Independent experimental-unit grain, unique namespaced key | ELN/LIMS or persistent dataset key; external registry with validated actual-unit join |
| Measurement unit P002 | Quantity/analyte/basis and original unit; qualified conversion | Instrument dictionary, compatible conversion; versioned assay/column dictionary bound to observation |
| Sample time P003 | Actual sample/event and declared clock | Acquisition log or verified elapsed derivation; external sample log linked to exact event |
| Time origin P004 | Actual origin event and scope; no invented absolute anchor | Actual controller event or documented relative clock; external defined event at correct scope |
| Comparison group P005 | Contrast, factor/level, assigned vs observed membership | Actual design record or documented deterministic rule; external design/assignment record keyed to unit |
| Method P006 | Actual procedure revision; not proof of assay independence | LIMS or versioned protocol accession bound to observation |
| Release P007 | Exact-version actual availability on declared clock | Result approval log or verified availability record; never infer from nominal delay |
| Clone P008 | Actual clone/lineage at use; not host species | Cell-bank/lineage registry and actual inoculation/use linkage |
| Recipe P009 | Actual recipe/preparation revision and use | Inventory/preparation key or verified revision; external recipe with demonstrated use |
| Lot P010 | Material and lot actually used | Dispensing trace or versioned batch record/certificate with actual-use linkage |
| Culture mode P011 | Executed unit/phase mode; conditional local definition | Controller configuration or qualified rule from actual phase/feed records |

Manual clarification is possible for each **known** item if all alternatives are assessed and no qualified route exists. It does not create a new universal annotation requirement or justify new experimental measurements. Scientific baseline needs (e.g., endpoint observation, observation-link, design assignment, independent population, calibration/independent reference lineage) remain separate from the eleven proposed reporting roles. Missing a genuinely needed measurement is an acquisition/experimental limitation, not something manual metadata can cure. Existing source information lost during mapping or query is a representation, transformation or access problem, not a new reporting burden. A certificate or recipe ID does not establish composition, assignment does not establish delivered exposure, and shared methods do not establish independent measurements. Preserve alternative conditions and dependency lineage; no new substitutes are admitted here.

## State and feedback semantics

The checker yields `candidate-satisfied`, `rejected-evidence`, `unresolved-evidence`, `unresolved-value`, `unresolved-applicability`, `not-applicable`, `manual-fallback-unjustified`, or `unresolved-alternatives`. These are reporting pathway dispositions; a rejected/unjustified path does not invalidate an otherwise valid observation or other pathway. The manual fallback example records reviewed nonmanual alternatives with reasons/evidence, not a new mandate. A qualified nonmanual path or still-unresolved alternative prevents demanding manual re-entry.

Keep observation status independent of release state. A captured late release can be **good reporting** but not eligible at an earlier prospective cutoff. Unknown, omitted, withheld or unavailable release is a prospective timing gap and does not invalidate an otherwise valid retrospective observed value. P007 is conditional on prospective use; preserve available release evidence even if not required for a retrospective use. The existing #269 scoped-clock availability check, not the new interface checker, gates eligibility against the decision cutoff. Cross-clock transforms, actual evidence truth, assay validity, role-wide applicability, resolution of external references and real costs remain to be established. Never impute a release timestamp or claim prospective credit merely because an information-role value was supplied.

**Requested #38 feedback:** for each scoped mapping/fixture or SQI, return the stable role/proposal and scientific route identifiers, source path and full source revision, source grain and acquisition pathway/condition evidence; CDM version, target path, mapping classification (exact, transformable, partial/lossy, unsupported, ambiguous, untested); independent preservation result and scientific result including expected abstention, gap class, remediation and immutable evidence reference. See the interface's machine-readable feedback contract. Null/unavailable physical paths and unexecuted cases remain untested/blocked, not mapped or unsupported. Demonstrate value/status, joins/cardinality, clock and exact-version availability preservation from the seven existing analytical fixtures and agreed SQI-0001 corpus case once #38 is executable; do not expand the current #37 scope. Where the source cannot support a role or assumptions, investigate alternative scientific routes, not new mandatory fields. Review #38 findings before adjusting the MIS recommendation or presenting results for #99.

## Reproduction

From the repository root with the existing requirements:

```sh
python scripts/check_miaybe_interface.py
python -m unittest discover -s tests -p 'test_miaybe*.py'
```

The checker validates structural consistency of the scoped artifacts and replays the 17 fictional acquisition cases, including unresolved external access, a nominal rather than actual sample schedule, unqualified manual fallback, and unknown availability under both retrospective and prospective conditions. It fails on changed pinned artifacts, wrong IDs/grain, invalid value types, omitted evidence conditions and unversioned required source/transform declarations. The test suite also checks failure of unsupported manual obligation. It does not ingest an actual dataset, compute coverage, execute a TERROIR mapping, verify the truth of a supplied source reference or measure cost. Do not revise evidence pins or freeze decisions without explicit review. Keep #37 open pending executable validation and final #38 feedback.
