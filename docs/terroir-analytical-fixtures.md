# TERROIR P1 — canonical analytical fixture replay

**Scope:** [#274](https://github.com/lewiscelllabs/bioprocess-sq/issues/274), 3 SP of the approved local [#38 pilot](terroir-cdm-proposal.md). This is a fixture-local, implementation-reviewed mapping proposal for maintainer scientific review, not an official TERROIR mapping or a biological validation. P0 [#277](https://github.com/lewiscelllabs/bioprocess-sq/pull/277) was accepted on main at `1f9c8ebd8ba54f3e006face9ad7e06801e6db1fc`. P0 DDL, public views and independent registry remain unchanged.

## Source and analyst boundary

The [versioned bindings](../review/terroir/analytical-bindings.yaml) lock the accepted #35 inputs and references, #34 crosswalk/registry, #36 result, P0 schema and existing worker/method files to that full commit and SHA-256 digests. The source scope is the seven existing [analytical fixtures](../benchmarks/analytical-fixtures/README.md); no new biological observations, oracle calculations, catalog content or role requirements are generated.

- Operator verifies frozen bytes, constructs the analyst-only projection, and alone reads the independent reference and scoring file. An explicit public selector exposes only route, reporting-field mask, source row selection and the simulated release intervention. Expected values, comparison targets, tolerances, dispositions and reference derivations never enter the adapter or DB. The release intervention is enacted as unknown availability in a separate A4 database, rather than simulated after the timing query.
- All 35 source rows are represented. The two A2 held-out family endpoints and six A4 held-out endpoint/late/future values are **withheld before ingestion**. The latter two predictors equal the target within this fixture and are answer-bearing. P0 records their existence, quantity, exact observation version, provenance, availability (where declared) and withheld status, with numeric value/source lexeme null. Only the operator holds the original source bytes. There is no synthetic placeholder or rejoin of held-out targets.
- Exact observation source IDs are based on fixture and source row locator, not inferred physical samples or units. Positional locators `fixtures/Ax/rows/000000/field` use zero-based source row index and the declared named column; `definition`, `columns/field`, `clocks/...`, `signals/label` and `routes/...` denote the corresponding source declaration or normalized local signal label. Source artifact revisions and source digests are retained, alongside the binding manifest digest and the digest of the explicitly redacted analyst projection (including any release intervention). The projection digest is not the original file digest. Original scalar representations are parsed from pinned YAML; numeric equality is tested at the supplied fixture precision, not byte-for-byte YAML formatting.
- Trusted local operator, adapter and worker interface isolation, **not** an access-control sandbox for malicious Python. A full repository checkout still contains the public synthetic references. Only the reviewed built-in workers are invoked using the existing isolated subprocess/interface; predictive workers receive train unit/feature/target and test unit/feature only. The historical bundle builder expects held-out targets for its scorer return, so P1 constructs the same `AnalystBundle` contract directly with already-redacted rows. No scorer, DB connection, reference path or full source row is passed to a worker.

## Canonical bindings and retrieval

All source quantities and contextual meanings are explicitly fixture-local. A missing unit is null (not dimensionless); only A7's two percentages have a qualified same-scale local unit. Physical sample and collection origin details that are not reported are not inferred from row order, IDs or reference answers. The local elapsed day clocks in A1/A4/A6 preserve the stated day index relative to local day-index zero, not an asserted physical event origin.

| Fixture | Rows | Canonical representation / query | Semantic limitation |
| --- | ---: | --- | --- |
| A1 | 4 | Run-linked observations and day clock, explicit run/window; `v_observed_quantity` with acquisition time and analysis contract | VCD unit and physical sample not specified; use source-local values for this exact observed-profile method only. |
| A2 | 6 | Units, family membership, family partition via `v_group_partition`; features and training endpoints via `v_observed_quantity` | Row split retained as an unqualified source partition proposal, not silently entered as a valid family split. Held-out targets withheld. |
| A3 | 8 | 16 aggregate design cells (eight per design), W/Z members, separate design and assignment evidence via `v_design_cells` | Counts are retained at aggregate grain, no invented independent unit IDs or actual exposures. Existing #35 randomized point-contrast method expands counts for its calculation only. Adjustment depends on the stipulated graph and overlap. |
| A4 | 4 | Units/partition, exact acquisition and release clocks, cutoff/horizon, selected predictor versions; `v_asof_observation` for inclusive cutoff, `v_group_partition` for split | Unknown release retains the observed value but earns no prospective eligibility; delayed/future/endpoint never reach forecast worker. No missing release imputation. |
| A5 | 4 | Source-record-only pair of observed readouts, shared local signal-source record identities and separate calibration-label observations; threshold criterion | Same sample/time and independence stipulated within row by fixture design. No physical sample ID, numeric clock, procedure revision, numerical calibration parameters or validity range reported, so no fabricated sample, assay or calibration relation. |
| A6 | 2 | Run-linked day-5 direct, signal, gain, offset and imperfect signal observations; local conditional pathway declarations | Calibration applicability at day 5 stipulated, but numerical range bounds and physical units unspecified; preserve coefficient and provenance evidence rather than inventing a P0 calibration range. Existing method reconstructs signal route, not a biological substitution. |
| A7 | 7 | Five tested candidates, seven source-record-only replicate records, three separately bound criteria and four observation quantities; `v_candidate_replicates` plus exact observation versions | No claimed independent physical replicates or delivered exposure; common denominator/complement valid only by stated fixture assumption. Ammonia/titer/rate units not inferred. Both rate-5 replicates retained, including failure. |

The manifest records the seven named **declared-complete** fixture routes in A3/A6/A7, their conjunctive field requirements, condition, independently registered role IDs and provenance. Qualification is restricted to the stated analytical fixture assumptions; `v_route_evidence` is a declaration-completeness check, not validation of the actual scientific answer or an external source. Alternative routes remain distinct and existing proposals in the accepted reference/crosswalk remain proposed. Reporting-field masks act on the canonical query projection before the established #35 checks; they are deliberate information withdrawals, not claims that the underlying CDM lost a value. The qualified routes and mask effects are evaluated separately, retaining #36's reporting versus semantic distinction without re-running its entire search through this adapter.

## Execution and evidence

From a full checkout:

```sh
python -m pip install -r requirements.txt
python scripts/terroir_cdm.py check-evidence
python scripts/check_terroir_fixtures.py
# Operator-only output with observed scientific results and hashes; don't place
# it in an analyst data bundle or ingest it into TERROIR.
python scripts/check_terroir_fixtures.py --json > /tmp/terroir-p1-results.json
python -m unittest discover -s tests -p 'test_terroir_analytical.py'
```

Expected from Python 3.12.16 / DuckDB 1.4.3: **7/7** analyst fixture round trips, **33/33** named controls (13 tested-sufficient, 20 tested-insufficient) match the unchanged independent reference values, reasons and dispositions at absolute tolerance 1e-9. The reported source row total is 35, with eight deliberately withheld cells retained as status/provenance rather than values. The runner emits individual control dispositions, binding/core versions, pinned artifact digests, adapter hashes and runtime. The reference scorer uses the existing #35 `matches` comparison and disposition logic; profile, assignment, paired reference, calibrated reconstruction and constrained maximum call the existing #35 implementations, and the predictive cases use the existing partition checks and linear worker. No newly authored expected answers or replacement evaluations.

| Fixture | Sufficient | Insufficient |
| --- | ---: | ---: |
| A1 | 1 | 2 |
| A2 | 1 | 2 |
| A3 | 3 | 3 |
| A4 | 1 | 4 |
| A5 | 2 | 3 |
| A6 | 2 | 2 |
| A7 | 3 | 4 |
| Total | 13 | 20 |

Named negatives separate simulated source-reporting omissions (12, including missing release), semantic/design/availability eligibility (6), and analytical failure despite computable inputs (2: crude observational contrast and imperfect proxy outside tolerance). Additional regression tests distinguish deliberate **representation** error (nonqualified numerical conversion fails P0 validation) from **transformation/query** error (omitted contract endpoint join passes structural validation but P1 refuses the incomplete replicate projection). These are injected test failures, not diagnosed defects in accepted P0. Other controls verify unknown release, separate aggregate designs, source-only grain, unit/basis, duplicate-rate preservation, exact source lineage, signal and calibration identity, and that changing held-out source values cannot change the analyst projection. Missing calibration range/sample/units are limitations of the source evidence, not reasons to invent data or declare P0 defective.

The results verify **zero catalog SQIs** and **zero qualified biological substitutions**, as in #35/#36. These deterministic mechanism controls do not establish external mapping validity, real-world performance, or portfolio coverage.

## P2/P3/P4 handoff

Use the unchanged [P0 contract and views](terroir-core.md), and the P1 adapter functions from `scripts/terroir_analytical.py`:

```python
# From repository root with scripts on PYTHONPATH.
from contextlib import closing
from evaluation_contract import load_yaml
from terroir_analytical import INPUT, ROOT, analyst_projection, load_analyst, retrieve
from terroir_cdm import new_database, assert_valid

# Operator verifies pins before creating the redacted input; no reference read
# is required to build the analyst projection or demonstrate P3 queries.
with closing(new_database()) as db:
    load_analyst(db, analyst_projection(load_yaml(ROOT / INPUT)))
    assert_valid(db)
    rows, public_options = retrieve(db, "A7")
    keys = db.execute("""
        SELECT study_id, observation_id, version_id, quantity_id, basis, value_state
        FROM terroir.v_observed_quantity ORDER BY 1,2,3
    """).fetchall()
```

- **#273 (P3):** no P0 schema/view/column changes. Use the full study/observation/version key, pinned local quantity revision, target kind and provenance; source-record-only is not a physical identity. A4 is a useful cutoff/withheld-state example, A3 aggregate design and A7 candidate-replicate examples test joins; A5 calibration labels and A6 numeric-range omissions must not be promoted to asserted external quantity or method equivalence. No added P1 view is required. Versioned bindings are candidate source mappings for this fixture, not a VKG mapping.
- **#275 (P2):** the [frozen corpus replay](terroir-corpus-replay.md) reuses P0 typed insertion/validation and canonical retrieval pattern with its own explicitly versioned frozen source projection and explicit unit/basis, time and unit identity; do not reuse the A1 unknown-unit binding for known-unit corpus measurements or ingest the raw freeze/reference payload wholesale.
- **#276 (P4):** run operator replay and tests, consume per-control/preservation records and digest pins, integrate P2/P3 results, and distinguish source/semantic/representation/transformation/scientific gaps. No upstream MIS mandate or catalog scoring revision from P1 alone.

No official release, production deployment, external repository change or newly generated biological data. Parent #38 stays open for integration and maintainer acceptance.
