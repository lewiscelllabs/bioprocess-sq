# TERROIR local executable core — 0.1.0-pilot

**Status:** P0 of the maintainer-approved M4 [#38 pilot](https://github.com/lewiscelllabs/bioprocess-sq/issues/38) ([#272](https://github.com/lewiscelllabs/bioprocess-sq/issues/272)). This is an independent scientific CDM, not an official TERROIR/MIAYBE standard, a production warehouse, or an actual ARBOR adapter. The [assessment/design PR #268](https://github.com/lewiscelllabs/bioprocess-sq/pull/268) remains separate and its historical #266 review is unchanged. P0's schema, typed input gate, relational queries and structural controls are executable; fixture ingestion (#274), frozen corpus query (#275), semantic projection (#273), and integrated scientific evaluation (#276) remain unexecuted.

## Evidence and scope

The [versioned core contract](../review/terroir/core-contract.json) records the independent 66-role [#34 registry](candidate-information-requirements.md), merged #269 profile/specification, #271 [acquisition reporting interface](miaybe-terroir-interface.md), fixed #35/#36 evidence, #199 qualification, #210 freeze receipt and #211 summary at immutable main commit `6aa6b3e3f80fcdd1873c4bfad0b25888cef40e4f`. It locks 11 input hashes and the two SQL definitions. The 23 core-structure, 27 partial-structure and 16 deferred roles are **design dispositions**, not representational coverage, mandatory reporting fields, an exhaustive physical mapping or demonstrations of scientific adequacy. All have scientific validation status untested. Do not rederive #34 or #37 MIS fields or recalculate portfolio scores.

Scope boundaries: local source evidence (version/locator, source units, status, design and provenance) is admitted when provided; missing, ambiguous and unsupported data remain unresolved. No actual proprietary implementation, versioned external mapping, live ARBOR, ontology deployment, newly generated biological data, oracle/reference answer payloads, or public release. No biological or real-world performance claims.

## Install and reproduce

Use Python 3.12 and the repository requirements (including DuckDB 1.4.3, an exact pin); DuckDB itself is a local process, not a network service. The executable DDL is [core.sql](../schemas/terroir/core.sql) and [views.sql](../schemas/terroir/views.sql). The DDL uses standard relational types and constraints; the Python validation uses DuckDB's local SQL interface. Portability to another engine is a design intention, not a tested deployment. Create a *new* database; existing TERROIR schemas are rejected, not replaced.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
# Operator only (hashes scientific evidence, including controlled reference artifacts)
python scripts/terroir_cdm.py check-evidence
# Disposable analyst-side database: no fixture/oracle records loaded
python scripts/terroir_cdm.py init
# Optional persisted local database, NOT in the repository
T=$(mktemp -d)
python scripts/terroir_cdm.py init "$T/pilot.duckdb"
python scripts/terroir_cdm.py validate "$T/pilot.duckdb"
python -m unittest discover -s tests -p 'test_terroir_cdm.py'
```

Expected: 11/11 immutable artifact hashes verified on the operator side, valid TERROIR 0.1.0-pilot structural contract, 66 design-only role dispositions, 13 regression tests. No ingest, biological evidence or scientific scoring claim. Normal initialization/validation verifies the locked registry and DDL, not reference/ablation/scoring bytes; the database stores the version and SHA-256 of the DDL, views and contract manifest. Controlled references remain separate from analyst data; a SHA digest does not reveal answers. The analyst adapter must receive only the designated analyst projection, never controlled oracle, answer-bearing worker artifacts, held-out targets or identity map. The P0 source classification check rejects undeclared artifact classes but is not an access-control sandbox or a guarantee against malicious mislabeling; P1/P2 must enforce actual isolation.

## Stable P1/P3 interface

Use `scripts/terroir_cdm.py` from the repository root (add `scripts` to the import path). Public functions: `new_database(path=":memory:")`, `initialize(connection)`, `insert_rows(connection, relation, records)`, `validate(connection)`, `assert_valid(connection)`, `exact_time_us(value, scale, kind)`. DuckDB parameter binding is used for insertion; callers supply records with the same explicit column set per batch, parent relations first. Do not insert into control tables. New records for corrections contain an explicit new `version_id` and `supersedes_version_id`; do not overwrite observation versions, source records, contract identities or evidence. A new analysis contract revision gets a distinct contract ID within the study in this pilot. Initialize outside any caller transaction. Use the caller's single transaction for insertion and validation; rollback failures. Consumers must invoke `assert_valid` after data loading and before querying; views cannot enforce all cross-row integrity by themselves.

```python
# P1/P3 pattern; data source bindings intentionally omitted in P0.
from terroir_cdm import new_database, insert_rows, assert_valid
db = new_database()
db.execute("BEGIN TRANSACTION")
try:
    # insert_rows(db, "source_artifact", analyst_artifact_rows)
    # insert_rows(db, "source_record", analyst_record_rows)
    # ... insert applicable parent and child relations ...
    assert_valid(db)
    db.execute("COMMIT")
except Exception:
    db.execute("ROLLBACK")
    raise
rows = db.execute(
    "SELECT study_id, observation_id, version_id, value_state "
    "FROM terroir.v_observed_quantity ORDER BY study_id, observation_id, version_id"
).fetchall()
db.close()
```

An empty database legitimately contains no observations and can pass structural validation. `validate` returns ordered discrete `Finding(code, relation, key, detail)` values; `assert_valid` raises `ContractError` with those findings. PK/FK/CHECK issues raise the engine's constraint error during insertion. Neither test layer evaluates scientific assumptions, recognizes unmeasured endpoints, approves transformations or computes sufficient-set coverage. Adapters distinguish missing source, ambiguous semantics, constraints/representation, transformation/access, and analytical outcome independently, using #271 feedback fields. Do not label missing sources as a schema defect or treat any accepted declaration as externally verified.

### Relation families, keys and intended use

All names are qualified by SQL schema `terroir`; see DDL for complete types, nullable fields, keys, ordering and checks. Every study-scoped foreign key includes study identity.

| Relations | Grain / contract |
| --- | --- |
| source_artifact, source_record | Artifact namespace/revision/digest; exact record locator unique in artifact. Access class analyst-data, analyst-metadata or contract only. Source record ID is provenance, not a physical sample/unit. |
| study, experimental_unit, unit_group, group_member | Study-local unit accession plus explicit unit kind/definition; group kind/member relation with separate study-scoped keys. No inferential independence from row IDs. |
| clock, time_point, clock_alignment | Scoped origin/clock, exact time record, directed evidenced alignment; original representations retained. |
| quantity, unit_conversion, method, calibration | Versioned quantity/property+basis and value kind; no implicit conversion by unit label. Conversion is a declared reviewed affine transform for the exact quantity revision. Separate method revision, signal definition, calibration range and provenance. |
| sample, assay | Sample linked to actual independent unit; assay linked to sample and exact procedure/signal/calibration. Unknown grain is not assigned a fictional sample. |
| observation, observation_version | Logical observation target (unit/sample/assay/source-record-only) and quantity revision; each exact version carries value, raw lexeme, original unit/numeric, canonical unit/numeric only when qualified, censor limit/qualifier, actual acquisition, independent availability and source record. |
| derivation, derivation_input | Exact version output and input references, transform/revision/applicability/source; cyclic/missing lineage rejected. Validity of calibration, independent signal and derivations remains scientific evidence, not inferred from presence. |
| design, factor, assignment, exposure | Declared study design/assignment mechanism, factor, assigned level vs delivered exposure. Preserved categorical or numerical local levels are not automatically harmonized. |
| stratum_cell, stratum_member | Aggregate cell with counts, arm, stratum, outcome and recorded covariate levels, separate design ID. No expansion to fake independent units. |
| analysis_contract, partition_member, analysis_observation | Case and revision, cutoff, endpoint/window references; group or unit partition, explicitly selected analyst observation version and usage (predictor, endpoint, reference-measurement or other). Reference-measurement means an analyst-accessible measurement, not oracle answers. |
| candidate, criterion, candidate_replicate | Tested candidate, explicit quantity/criterion limit and aggregation rule, each replicate identified at real unit or source-record-only grain. No invented physical units or duplicate unresolved source rows. |
| registry_role, pathway, pathway_requirement | Registry identifiers only. Per case and target, AND conditions inside each named route, OR across applicable qualified complete routes. Qualification, applicability, individual fulfillment and evidence are separate. One requirement may optionally link the exact observation version. |

The DDL supports declared clock alignments only, with integer offset in exact microseconds. For elapsed clocks, supported source scales are s/min/h/d; instant clocks use explicit ISO-8601 offset, origin `unix-epoch-utc`. `exact_time_us` returns an integer or None for an unresolved/unrepresentable source scale/precision; never round times across a cutoff. An unnormalizable provided original time can be retained with null normalized microseconds and earns no timing eligibility. Contradictory conversion or reverse alignment, unit-scoped clock misjoin, or release preceding collection/acquisition on a common qualified clock fails validation. Only identity/direct alignment is implemented, no inferred inverse or chained transform. Original quantities retain input lexemes; nonprovided states retain source lexeme, reason and censor limit without pretending these are values. Numeric source parsing must agree with stored numeric value; canonical conversion validation compares the pinned declared transform using relative tolerance 1e-12 (not the #211 scientific scorer tolerance); never infer an unapproved conversion, denominator, substance or calibration. Unqualified unit/quantity mapping retains the original value, canonical numeric/unit null.

### Public analyst views

| View | Key/output and limit |
| --- | --- |
| v_observed_quantity | (study_id, observation_id, version_id); resolves unit/sample via qualified joins and retains target kind, quantity/version/basis, original/canonical status and units, censoring, time IDs, release reporting state and provenance. No arbitrary latest version. |
| v_retro_observation | Same key; provided, unit-resolved canonical numerical candidate independent of release. Not a claim of valid analysis. |
| v_time_alignment | (study_id,time_id,target_clock_id); exact normalized/explicit directly aligned microseconds; omitted for unresolved clocks/times. |
| v_asof_observation | (study_id,contract_id,observation_id,version_id); only explicitly selected predictor version, provided value and actual acquisition/release on compatible clock by inclusive cutoff (sample and assay require actual collection too). Exposes acquisition/release/cutoff_us. Timing gate only; source-local units, quantity comparability, feature lineage, and split/scientific eligibility still require independent analysis. Non-predictors never enter this view. No unknown release imputation. |
| v_group_partition | (study_id,contract_id,member_kind,member_id,unit_id); expands explicit group membership, validates split overlaps, declared split-group type and unresolved unit partition. |
| v_design_cells | (study_id,cell_id); aggregate cells and design/assignment metadata; stratum variables separately linked. No causal inference. |
| v_candidate_replicates | (study_id,contract_id,candidate_id,replicate_id,observation_id,version_id); left join every declared replicate, exact contract-selected endpoints only. Unresolved records stay unresolved; no dropping failures, constraint optimization or aggregation claim. |
| v_route_evidence | (study_id,contract_id,pathway_id); requirement count and declared completeness only when applicable, qualified and every declared requirement satisfied; no automatic source fulfillment, scientific validity or preferred route. No duplicate counting of alternative routes as reporting burden. |

For P3, SQL view columns and namespaced composite subject key (encoded study, observation, version) are stable at this revision. Use these for provisional mapping manifest fields (logical view, full subject key, datatype, object column/join, condition/status semantics, authority and provenance) with separate unresolved relation. No ontology term equivalence is asserted by P0; P3 owns mappings and equivalence probes. For P1, map source fields explicitly to these relations, preserve source-record-only grain when source identity is ambiguous, and query the existing analyst input form. Do not pass a source table directly to evaluators as a CDM demonstration or populate missing observation units or timings from reference answers.

## Acceptance and handoff

P0 runs 13 targeted Python structural controls: empty/file database + version guard, identity/grain and joins, #269 illustrated cells/mL vs cells/L and 25 h vs 30 h releases, unknown/withheld and late exact versions, explicit aligned clocks and microsecond cutoff, impossible release/time normalization, wrong-basis unit conversion and nonfinite values, censoring/source-local units, overlapping declared split, assignment vs delivery and aggregate/source-only replicate, independent assay/calibration and derivation lineage, qualified conditional pathway declaration, reference access classification and controlled-operator hash separation. These deterministic small records do not generate a new biological benchmark or reproduce the #35/#36 or #211 scientific references through TERROIR. Qualified source mappings, actual calibration validity/independence, role applicability, window/estimand and route behavior remain P1/P2/P3/P4 acceptance. Input pins and DDL hashes are versioned; do not adjust them merely to pass a new data source. Avoid retaining database files or controlled payloads in git.

After P0 acceptance, #274 and #273 can proceed in parallel against this stable contract. The [P1 local analytical fixture adapter and replay](terroir-analytical-fixtures.md) use it without changing the P0 DDL or views. #275 follows #274 using the accepted verified freeze. #276 integrates and returns bounded #37/#99 feedback. Parent #38 remains open until integrated maintainer acceptance.
