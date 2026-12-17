# TERROIR: scientific CDM executable pilot proposal

**Status: assessment/design ready for separate review; local pilot scope approved December 16, implementation tracked separately.** [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38), assessment/design [#268](https://github.com/lewiscelllabs/bioprocess-sq/pull/268). December 16 methodology: derive information requirements independently from scientific questions, design the CDM to preserve them, then refine human reporting around the remaining gaps. The [original 3-SP assessment](terroir-adequacy.md) and its pinned results remain historical evidence; do not relabel its generic SQLite transport or #266 illustrative schema as a TERROIR implementation. This proposal specifies the smallest useful **local** executable scientific CDM, not an attempt to assess or replace an existing production schema.

## Evidence lock and scientific boundary

Review the following immutable inputs at commit [0b5262646294e5e902e1ff1e37035a3beec87338](https://github.com/lewiscelllabs/bioprocess-sq/tree/0b5262646294e5e902e1ff1e37035a3beec87338). Paths are relative to that tree; hashes are SHA-256 of file bytes.

| Input | Path | SHA-256 |
| --- | --- | --- |
| Independent #34 registry, 66 roles, 221 SQs / 286 SQIs | `review/requirements/registry.json` | `6e1798938c24d2a934a4aafd7bfe8eeea813193add7398796b9cf9f4d96a4f0e` |
| #37 profile, 0.2.0-logical-review | `review/miaybe-proposal/semantic-profile.json` | `ca490d8066708b5344f65e8691ca81c1b28cab6e06e02d5c6df49dd30a44ebde` |
| #37 specification, 0.3.0-proposal | `review/miaybe-proposal/specification.json` | `ad9d5756d24e8351aa55dc9c4be2db0be6a417b01bff764b8811fdefdba2ce7f` |
| #37 corrected examples | `review/miaybe-proposal/harmonization-examples.json` | `90f369a29d58c52c37771795252dbc6f3bb701193e2f16268d9b59c1ff6be1d3` |
| #37 methodology | `review/miaybe-proposal/methodology-assessment.json` | `57782cbdc041d24e6afce2c7716cc0d615992ef0d71fddb41ba6fd19f62c6b34` |
| #35 inputs | `benchmarks/analytical-fixtures/inputs.yaml` | `09d79b1d0be21cddef645ca4d104c5f95d062fcf5d3db530bfe1bda5c75aa495` |
| #35 references | `benchmarks/analytical-fixtures/references.yaml` | `0a91b386710c289e7caeb59c87b5b5cb3db0ecc254c9b140c6f121e3f165ff9b` |
| #35 role/route crosswalk | `benchmarks/analytical-fixtures/registry-links.yaml` | `741a5a1abc8b2060c71c247fe3062833b00c8338b94c9d306eea9c76f364d0fd` |
| #36 ablation | `benchmarks/ablation/results.json` | `268ae599d18bacd0d42293d40694a8aebbef89e6f2edb7cba312d9b2d82193a8` |
| #199 qualification | `benchmarks/synthetic/assembly/qualification-summary.json` | `39799bf56588b9f069aaac94bc791fb8a09cf394fbe3fd5d134d5a2e365a5862` |
| #210 freeze receipt | `benchmarks/synthetic/assembly/freeze-receipt.json` | `ec92342245794cd3796263b5d3aa648b51c91f3ca9987d9428450a7c24cfb645` |
| #211 execution | `benchmarks/synthetic/execution/summary.json` | `6d374efcf91162e3e82177b704f7cfa9de1000c7a8d9633a395aecf3b62c05ff` |

Use #34 as the union of candidate semantic requirements, not a checklist of 66 mandatory data-entry fields. #37's 11 proposed reporting fields and 17 baseline roles reviewed in #268 are priority design inputs, not the physical schema or a proof of sufficiency. The remaining 38 roles need explicit dispositions (covered by a logical relation, deferred/unexercised, conditional, or unresolved), not fabricated fields. Consult the registry templates, condition rules and alternatives directly. The #98 scores are compressed and context dependent; preserve the accepted projected-coverage/elbow analysis without recomputing rankings, declaring an empirical minimum, or substituting reporting burden for measurement burden. Build the thin vertical slice around the **seven fixed mechanisms**, then decide whether more roles deserve execution.

## Candidate portable model

Local implementation target: a version-pinned DuckDB library in a disposable, access-controlled Python environment, with relational DDL and parameterized SQL. No service, warehouse, graph database, live ARBOR, front end, external implementation dependency, ontology installation or new biological generation is required. A local ingestion adapter is a *test harness*, not ARBOR compatibility evidence. Keep SQL types portable (VARCHAR, BIGINT, BOOLEAN, DOUBLE PRECISION, DECIMAL when exact, TIMESTAMP for explicit normalized instants); avoid opaque JSON/EAV cell storage, engine-specific array/map types or implicit identity based on file row order. Use composite primary and foreign keys, explicit checks, non-nullability where applicable, and transaction-level validation for cross-row constraints that cannot be expressed portably in DDL. Record engine version, schema version, source checksums, adapter version and validation results in an analyst-side run manifest. The definitions below are proposed relation signatures, not installed tables or verified source mappings.

| Candidate relation (PK marks key; composite keys expanded in implementation) | Grain / minimum columns and invariants |
| --- | --- |
| `study(study_id PK, source_id, population_ref)`, `experimental_unit(study_id, unit_id PK, unit_kind, definition_ref, source_id)` | Explicit unit-of-analysis definition and stable namespace; a specimen/observation is not an independent experimental unit. Unknown identity stays unresolved; no row-number substitution. |
| `unit_group(study_id, group_id PK, group_kind, design_ref)`, `group_member(study_id, group_id, unit_id PK, source_id)` | Family, block, pair, confirmation or batch membership has its own grain and meaning; record scope/validity when supplied; no inference that a family is treatment. |
| `sample(study_id, sample_id PK, unit_id, collection_time_id, source_id)`, `assay(study_id, assay_id PK, sample_id, method_revision_id, signal_source_id, calibration_id, source_id)` | Trace sample to real unit, assay to actual sample; repeated assays remain distinct. Do not create fictitious samples, clocks or units where absent. |
| `source_artifact(artifact_id PK, source_namespace, revision, digest)`, `source_record(record_id PK, artifact_id, record_locator)` | Immutable original source and record identity. A record locator is provenance, not biological identity. Unique source locator within revision. |
| `clock(clock_id PK, scope_id, origin_event_ref, clock_kind, source_id)`, `time_point(time_id PK, clock_id, state, original_value, original_scale, elapsed_value, normalized_instant, source_id)`, `clock_alignment(alignment_id PK, from_clock_id, to_clock_id, transform_ref, evidence_ref)` | Elapsed time and timestamp are distinct representations. Only compare on same declared clock or qualified explicit alignment; preserve original scales, precision/timezone when supplied. Unknown actual acquisition is not nominal time. |
| `quantity(quantity_id, revision PK, analyte_or_property, basis, value_kind, canonical_unit, definition_ref)`, `method(method_id, revision PK, procedure_ref)`, `unit_conversion(conversion_id PK, quantity_id, quantity_revision, source_unit, target_unit, transform_ref, evidence_ref)` | Quantity includes denominator/basis, not just unit text. UCUM or other codes only when validated; original local vocabulary remains. Explicit approved dimension/basis conversion and revision; no silent mass/molar, total/viable, percent/fraction, or concentration/amount conversions. |
| `observation(study_id, observation_id PK, target_kind, unit_id, sample_id, assay_id, quantity_id, quantity_revision, acquisition_time_id, record_id)` | Exactly one declared target pointer consistent with kind (unit, sample, assay, or source-record-only if source grain unresolved). Parent links resolve redundantly through joins, not inferred from a label. Logical observation identity separate from version; acquisition correction is explicit, not overwrite. |
| `observation_version(study_id, observation_id, version_id PK, value_state, original_value, original_unit, normalized_value, normalized_unit, conversion_id, qualifier, censor_limit, method_revision_ref, release_state, release_time_id, record_id, supersedes_version_id)` | Preserve exact version and original representation, value/status vs release/status independently; canonical numeric only if authorized. Typed quantities and censoring/qualifiers; unknown/withheld/unavailable/not applicable never default to zero. No arbitrary “latest” version before cutoff. Retain multiple readings. |
| `calibration(calibration_id PK, method_revision_ref, signal_definition_ref, gain, offset, valid_range_ref, evidence_ref)`, `derivation(derivation_id PK, result_observation_version_ref, transform_revision, applicability_ref, evidence_ref)`, `derivation_input(derivation_id, input_observation_version_ref PK, input_role)` | Calibrated derivation and alternative pathway are conditional evidence, not synonyms; record exact input/output version, originating signal, method, independent reference and calibration separately; direct provenance edge as well as transitive lineage. |
| `design(design_id PK, study_id, design_kind, assignment_mechanism, evidence_ref)`, `factor(factor_id PK, design_id, quantity_ref, definition_ref)`, `assignment(design_id, unit_id, factor_id PK, assigned_level, source_id)`, `exposure(exposure_id PK, design_id, unit_id, factor_id, delivered_level, time_id, source_id)` | Assigned vs delivered exposure separate. Assignment, adjustment sets, support and time ordering are explicit, never inferred from the outcome. |
| `stratum_cell(cell_id PK, design_id, stratum_key, arm, observed_count, outcome_value, record_id)`, `stratum_member(cell_id, variable_id PK, level_value, evidence_ref)` | A3 source is aggregated counts; preserve cells and covariate/arm labels, not fictitious physical units or duplicate per-unit rows. Keep different designs separate. No causal interpretation absent accepted assumptions and overlap. |
| `analysis_contract(contract_id PK, sqi_ref, version, estimand_ref, decision_time_id, window_ref, endpoint_rule_ref, split_policy_ref, design_id)`, `partition_member(contract_id, member_kind, member_id PK, partition, evidence_ref)` | Analysis population, cutoff/window/endpoint, holdouts/group splits explicit; assessment only, not a generic modeling engine. Member kind checked against real group/unit, held-out targets inaccessible to predictor. |
| `candidate(candidate_id PK, contract_id, factor_id, tested_level, record_id)`, `criterion(criterion_id PK, contract_id, quantity_ref, comparator, bound, bound_unit, aggregation_rule)` | Tested candidates, constraints and objective are design metadata; replicate observation records remain individual; A7 checks every required criterion for every applicable replicate. |
| `role_binding(binding_id PK, registry_revision, role_id, relation_view, field_binding, applicability_ref, evidence_ref)`, `pathway(pathway_id PK, registry_revision, case_ref, applicability_ref, disposition)`, `pathway_requirement(pathway_id, role_id, binding_id PK)` | Reuse stable registry and fixture pathway IDs, not a second registry. AND within a route, OR among applicable routes for the same information target; proposed, tested sufficient, tested insufficient and unresolved are distinct. Do not count alternative information paths twice or claim universal equivalence. |

Signatures abbreviate composite references (e.g. `observation_version_ref` means study/observation/version; every study-scoped FK includes study). Provenance refs resolve to source records, definitions or reviewed rule versions; implementation must specify null/uniqueness/foreign-key constraints for each. Include phase/event, material/recipe/lot, clone, design context and analysis scope in the logical mapping as conditional extensions, using the accepted profile entities; no new synthetic clone/lot evidence, no speculation about actual source columns, and no full coverage claim. Prioritize preservation of observed endpoint, actual timing, decision origin, provenance, grouping, comparison and quantity before additional domain tables.

### Timing, eligibility and scientific queries

Apply merged #269 correction to exact observation versions. `release_state` is one of provided, unknown, unavailable, withheld, not-applicable; omission must become unresolved, not inferred from acquisition, planned time or database load. A provided value with unknown release can be available to a valid **retrospective** analysis, subject to its other evidence requirements. For prospective use require a provided value, provided release, known actual acquisition, compatible clocks, acquisition <= release <= cutoff, and acquisition <= cutoff, plus partition/target exclusions. Cutoff is inclusive. Correcting an observation creates a distinct version; a later correction cannot leak into an earlier forecast. Normalize only with documented clock alignment; retain original times. Multiple candidate versions without a qualified resolution policy cause an explicit ambiguity, not arbitrary row selection.

Expose analyst views such as `v_observed_quantity` (identity, version, quantity, original and canonical value/basis, acquisition, release and provenance), `v_retro_observation`, `v_asof_observation` (parameterized by analysis contract/cutoff), `v_group_partition`, `v_design_cells`, `v_candidate_replicates`, `v_route_evidence`. Source-code/semantic-mapping defects are not silently skipped: return rejected or unresolved records and reason codes. For A1/SQI-0001 an observed-grid peak query groups compatible, eligible observed VCD values in the declared window by experimental unit; no interpolation or continuous peak. The pilot must reconcile the reconstructed analyst inputs and scientific answers, not just count joined rows.

## Semantic interface for an ontology-backed VKG

Keep canonical relational definitions and scientific terms distinct. The pilot will expose SQL views with documented join keys, types, grain, original/canonical values, missingness and version. A versioned mapping manifest (YAML/JSON) is proposed with entries `mapping_id, mapping_version, registry_revision, logical_entity, logical_view, subject_key, iri_template, target_term, predicate_or_class, object_column_or_join, datatype, cardinality, null_policy, semantic_relation, condition, authority_ref, provenance_ref`. `semantic_relation` is exact, broader, narrower, or unresolved; unresolved or unapproved external terms do not emit an asserted equivalence. Stable local provisional term identifiers and encoded, study-namespaced IRI keys can be used in the pilot; no authoritative external ontology mappings are asserted. Version-specific observation identities, e.g. local prefix + encoded study/observation/version, must not collapse across revisions or source namespaces. Links to samples, units, quantities, clocks, release state, methods and source lineage must survive projection. Unknown values are represented explicitly by a state/provenance property, not an invented numeric literal. A release relation belongs to the observation version, not the sample.

Use a declarative R2RML-like SQL-to-triple interface so a later relational VKG adapter can map views, class, subject and predicate/object bindings without rewriting scientific estimands. This is an interface proposal rather than a claim of Ontop support for a particular DuckDB driver, a deployed reasoner, or an operational ontology. Acceptance is deterministic representative mapping projection with correct keys, cardinality, datatype, null and provenance behavior plus equivalence of selected relational and mapping-derived query results. Defer actual graph integration, ontology adoption, external term approval and cross-engine qualification.

## Ingestion → query → scientific answer

The following is a proposed test protocol, reusing existing reference files, frozen qualification, and workers. Immutable originals and analyst-side adapter outputs stay separate from the reference/scoring process. Record checksums; validate all keys, quantity/clock states, source coverage and rejection counts. Query typed relations/views and reconstruct the exact analyst-side projected inputs or documented equivalent (no answer-bearing oracle columns, no source-table passthrough to bypass semantic joins). Run existing #35 controls and #211 method, not new models. Score against the independent references **only after** outputs are sealed; round-trip comparisons include source values/grain/lineage, accepted/rejected records and numeric answers/dispositions. Negative tests deliberately remove or corrupt one mechanism and require rejection, abstention or a detected difference; do not turn missing metadata into an invented mapping.

| Fixture | Representative semantic query and independent acceptance |
| --- | --- |
| A1: identity/time | Resolve R1, actual day and observation window; peak 4 through day 2. Missing run/day unresolved; incorrect R2 join gives 9 and must be detected. Fixture lacks an explicit physical unit dictionary; preserve fixture-local numeric role without inventing VCD units. |
| A2: group split | Join family membership before split; accepted held-out predictions 11, 13. Reject family overlap/missing family and target leakage; never equate row IDs with family/independent units. |
| A3: design | Read randomized and observational stratum cells separately; assigned, W-adjusted and Z-adjusted contrasts 2; crude 3 is not the target; reject missing assignment/adjustment/support. Preserve counts without unit expansion; only the stipulated point-contrast assumptions apply. |
| A4: availability | Query available predictors at day 3 for day 5 horizon; timely predictions 9, 11; late, future, unknown release and held-out targets fail prospective selection. Also check unknown release + provided value remains eligible for otherwise valid retrospective use; compare distinct versions, release-before-acquisition, unresolved alignment, exact cutoff. |
| A5: independent reference | Join fixture-local same-sample grouping and independent signal/calibration lineage; reproduce the four reference-case dispositions. Shared/missing source or calibration must fail; method label alone insufficient. No invented physical sample IDs/timestamps where source lacks them. |
| A6: alternative derivation | Direct and calibrated signal routes recover 4, 6; missing calibration unresolved, imperfect proxy 4.5, 5.5 not equivalent. Require gain/offset validity and lineage; don't assume another assay qualifies. |
| A7: constraints | Query all replicates per tested rate and three criteria. Direct or declared exact complement yields 2; remove common required input/both viability routes -> unresolved; removing failing replicate at rate 5 falsely gives 5 and must be caught. Complement only with same sample/denominator; not biological optimization advice. |
| SQI-0001: accepted corpus | Verify frozen #210 and #199 eligibility, select reference-complete task and exact analyst projection, import only relevant core analyst rows. Preserve vessel, observed daily grid, VCD quantity/basis and time, and dataset identity; 72 rows / 12 vessels, observed grid 0–120 h. Existing #211 context scorer compares 12 run-level peaks, tolerance 1e-9 in 10^6 cells/mL; no intersample peak, no biological validation. Compare CDM result to the independently replayed baseline; negative unit/window/grain or missing endpoint tests fail/abstain. |

All 33 named fixture controls must match; reproduce the 12 tested-sufficient and 11 tested-insufficient named sets under their original assumptions; the two proposed fixture and four registry pathways remain proposed. For each source field report: source present/absent; semantically resolved/ambiguous; represented/unrepresented; transformation correct/failed; analytically sufficient/insufficient under the named route. These are distinct flags, not a single score. Original reference and route applicability cannot be changed just to pass. #35 mechanisms anchor 11 SQIs but verify zero catalog SQIs. SQI-0001 is a separate **previously qualified synthetic** baseline, not new qualification. Even 33/33 + 12/12 would be limited demonstration, not a coverage claim for 221 SQs or real-world validity.

### Exact #210 replay (operator-side)

Follow the checked-in [corpus assembly procedure](https://github.com/lewiscelllabs/bioprocess-sq/blob/0b5262646294e5e902e1ff1e37035a3beec87338/docs/corpus-assembly.md), in a clean checkout and private local directory. The receipt requires the generator commit and toolchain (Python 3.12.16, NumPy 2.3.5, zlib 1.4, threadpoolctl 3.6.0; see receipt for remaining versions) and exact freeze manifest. This is regeneration of the accepted fixed corpus only, not creation of a new study or biological protocol.

```sh
umask 077
WORK=$(mktemp -d /tmp/terroir38-replay.XXXXXX)
git clone --no-local https://github.com/lewiscelllabs/bioprocess-sq.git "$WORK/generator"
cd "$WORK/generator"
git checkout --detach 91e70c24071ef6e3a910bb7de5a650929426c605
test -z "$(git status --porcelain)"
python scripts/assemble_corpus.py --freeze "$WORK/v1-corpus"
python scripts/assemble_corpus.py "$WORK/v1-corpus" \
  --verify 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee
test -z "$(git status --porcelain)"
git worktree add --detach "$WORK/review" 0b5262646294e5e902e1ff1e37035a3beec87338
cd "$WORK/review"
python scripts/verify_portable_corpus.py "$WORK/v1-corpus"
```

Expected: strict `Verified V1 freeze` (72 payloads) and 25/25 portable payload checks. The portable analyst distribution check alone cannot substitute for strict identity of the controlled runner/oracle payloads. On failure, compare receipt versions or obtain operator-provided verified bundle privately; no alternative simulation or weaker unlabelled acceptance. The analyst CDM receives no `oracle/` data, controlled identity map, scorer answers or held-out outcomes; these remain in an independent scorer process. Use `runner/tasks.json` and `runner/coverage.json` on the controlled setup path, and project only the designated analyst evidence using existing `scripts/run_v1_corpus.py` functions. Do not distribute bundle, runner/oracle, or controlled per-run values and do not publish before #14.

**Observed December 16 replay:** exact generator checkout succeeded in an isolated Linux x86_64 / glibc 2.41 environment with the receipt's Python 3.12.16, NumPy 2.3.5, zlib 1.4, matplotlib 3.10.8 and threadpoolctl 3.6.0. The documented freeze and strict verification exited 0 and printed `Verified V1 freeze`; the independent portable verifier exited 0, 25/25. The clone needed the environment's CA file (`git -c http.sslCAInfo="$SSL_CERT_FILE" clone ...`), not altered security checks. Operator-only replay of the existing #211 reference-complete task at the pinned review commit read 72 projected observations, confirmed the existing #199 eligibility decision, and matched 12/12 with maximum absolute error 2.220446049250313e-16 against 1e-9 tolerance (10^6 cells/mL); last required result hour 120. Reproduction below runs on the controlled operator side after the strict verification. No raw values, oracle files, or generated bundle are committed; the scratch directory is not durable delivery. This is baseline execution only, no CDM ingestion/query, no DuckDB execution (library not installed), no new SQI qualification or real-data validation.

```sh
# from the pinned review checkout; WORK points to the verified private directory
python - "$WORK/v1-corpus" <<'PYCODE'
import json, sys
from pathlib import Path
sys.path.insert(0, "scripts")
from run_v1_corpus import (
    verify_bundle, analyst_tables, projected, run_context,
    qualification, frozen_records,
)
bundle = Path(sys.argv[1])
manifest, inputs = verify_bundle(bundle)
frozen = frozen_records(inputs["catalog"])
decisions, _ = qualification(inputs, frozen)
tasks = json.loads((bundle / "runner/tasks.json").read_text())
task = next(t for t in tasks if t["sqi"] == "SQI-0001"
            and t["view"] == "reference-complete")
assert decisions["SQI-0001"]["decision"] == "eligible"
tables = analyst_tables(bundle, manifest)
rows = projected(tables, task, manifest["views"][task["view"]], manifest["seed"])
assert len(rows) == 72
status, metrics, _ = run_context(
    bundle, task, rows, tables, frozen["evaluations"][task["evaluation"]]
)
assert status == "matched" and metrics["matched"] == metrics["compared"] == 12
print(status, {k: metrics[k] for k in (
    "matched", "compared", "max_absolute_error", "tolerance", "unit",
    "last_required_result_hour",
)})
PYCODE
```

## Acquisition and reporting decisions

| Information need | Prefer capture, reliable derivation or linkage | Manual fallback / measurement boundary |
| --- | --- | --- |
| Identity and grain | Stable instrument/LIMS/ELN or source composite with verified one-to-one key | Document true unit, sample relationship and independence if absent; impossible to reconstruct an unrecorded linkage reliably. |
| Quantity, units, method | Approved quantity dictionary, protocol revision, calibrated transform retaining original value | Annotate ambiguous denominator, analyte or method if known; missing endpoint or independent measurement needs experiment, not metadata. |
| Actual and availability time | Actual event logs and result version approval/release logs; verified relative-time derivation | Report known actual time/clock/release when no reliable link; unknown release does not erase value, blocks prospective use. |
| Design and context | Randomization records, assigned/delivered exposure, block/family and phase/lot/recipe links | Document genuine assignment, estimand assumptions and linkage; no retrospective invention of randomization or overlap. |
| Provenance and alternate routes | Exact source/version, derivation inputs, calibration range, complementary denominator with proof | Report known independent provenance; obtain an independent assay/calibration or missing endpoint if not measured. |

No live ARBOR access is essential for this independent pilot. Essential resources are the pinned public scientific artifacts, verified corpus privately or matching reproducible toolchain, pinned DuckDB/Python dependency for later execution, approved local fixture/corpus bindings and human scientific review of quantities/clock/route semantics. Optional: real data, operational adapters, live infrastructure, ontology/IRI approval and endpoint access; none are required or authorized for the pilot. Historical production-conformance claims remain blocked without the corresponding authorized artifacts. No external access escalation is requested.

## Approval gate: additional implementation effort

Retain #38's original 3-SP assessment scope; #268 is ready for review separately from implementation. The following **13 incremental SP** was approved December 16 and is tracked under parent #38 as M4 packages P0 #272, P1 #274, P2 #275, P3 #273 and P4 #276 (explicit acceptance dependencies in each issue); the assessment branch incorporates merged #269 and #271, with the original #266 assessment replayed from its immutable inputs in an isolated temporary tree. Do not overwrite those results. This assessment/design PR contains no P0 implementation. Execute P0 first; P1 and P3 wait for P0 acceptance, P2 for P1, and P4 for integration dependencies. Estimates are relative effort, not calendar durations.

| Priority / package | SP | Dependencies | Testable acceptance |
| --- | ---: | --- | --- |
| P0: portable core contract + local DuckDB DDL/validation | 3 | Approved design, exact merged #37/#34 pins | Fresh database created reproducibly from versioned DDL; declared PK/FK/grain, quantity/unit, state, acquisition/release and provenance constraints; 66-role disposition table (not 66 mandatory fields), #269 examples and targeted invalid rows rejected/preserved correctly. |
| P1: local source bindings, seven fixtures and round trips | 3 | P0, accepted #35/#36 crosswalk and references | Versioned reviewed bindings, independent analyst/reference split, reconstruct/query all seven fixtures; exact source/evidence integrity, 33/33 named controls, sufficient/insufficient dispositions maintained, mutations identified by failure layer. |
| P2: frozen SQI-0001 import and score | 2 | P0/P1, strict #210 verified bundle, #199/#211 evidence | 72 projected analyst observations, correct distinct units/grain and time/quantity, 12/12 run-level matches within pinned tolerance, no oracle leakage; missing/wrong identity/unit/window controls reject or abstain. Block if strict corpus cannot be acquired. |
| P3: semantic view/mapping interface | 2 | P0; P1 for integration | Versioned local mappings using explicit authority, relation and null policies, stable namespaced keys; representative mapping-derived relations/query values match relational results; unresolved term never produces an asserted equivalence. No deployed VKG. |
| P4: integration, reproducibility, feedback and bounded scientific review | 3 | P1/P2/P3; maintainer review | One clean local command sequence with dependency pins, execution logs and checksums, acceptance matrix with separate source/semantic/representation/transform/analytical states, no new benchmark claims; security isolation, #37/#99 feedback and limitations reviewed; tests/CI reported. |

Suggested dependencies: P0 → P1 → P2; P0 → P3 (P1 integration); P2 + P3 → P4. The approved implementation work packages are tracked in the linked M4 issues; P0 implementation is in [#277](https://github.com/lewiscelllabs/bioprocess-sq/pull/277). Proposed stable paths: `schemas/terroir/` for DDL/mapping contract, `scripts/` for test adapter/replay, `tests/` for regressions, `review/terroir-adequacy/` for bounded mapping dispositions and aggregate test receipt. Exact filenames and schema versions chosen at P0; no core catalog changes, production migration, new biological generation, full ontology, real experiment, platform integrations, publication or licensing. This document remains the assessment/design proposal; the explicit maintainer approval and implementation issues supply authorization.

## Feedback to #37 and #99

- **#37:** preserve conceptual role requirements independent of the shortlist, define an evidence pathway first, and solicit manual annotation only for an applicable gap not reliably captured/linked/derived. #269 is the accepted release/observation-state correction; apply it to exact versions and preserve retrospective use. Additional priorities: real experimental-unit grain, basis/denominator, compatible clocks, design/independence and transform lineage. Maintain conditional routes and distinguish an unresolved requirement from optional reporting. Do not yet add compulsory fields or re-estimate the elbow.
- **#99:** describe the SQ-driven co-design method (scientific requirements → logical CDM → scoped executable test → reporting optimization). Keep prior accepted simulator and #35/#36 findings distinct from new CDM results; #268's historical illustrative SQLite/probe results are mechanism evidence only. Pending executable CDM scientific replay, report this as a proposed executable pilot and planned evaluation. No claim of production TERROIR adequacy, full-catalog answerability, global minimum, validated ontology equivalence, biological validation or empirical burden reduction. The manuscript must preserve the distinction between projected information availability and demonstrated scientific answerability.
