# MIAYBE-first local synthetic demonstrator

**Contract 0.1.0** | #284 | MIAYBE 1.0.0-provisional | TERROIR 0.1.0-pilot

This is the reverse/use-path counterpart to the accepted simulator-specific
replay (#275/#38), not a replacement or a new biological experiment. It
re-expresses the already executed six-point
[SQI-0001 profile](../synthetic/generated/SQI-0001.csv) as two ordinary source
layouts, exercises reporting and transforms through the actual TERROIR
relations and selected exact-version query, then evaluates the registered
observed-grid maximum. The two layouts are **one experiment, one SQI**, not
two independent biological validations or two additional answered SQIs.

## Run locally

From a full checkout (including accepted historical evidence):

```sh
python -m pip install -r requirements.txt
python scripts/run_miaybe_demo.py synthetic/miaybe-demo/long.json
python scripts/run_miaybe_demo.py synthetic/miaybe-demo/wide.json
python scripts/run_miaybe_demo.py --validate-only synthetic/miaybe-demo/long.json
python -m unittest discover -s tests -p test_miaybe_demo.py -v
```

No service, credentials, arbitrary SQL, external release or real data. The
CLI emits a JSON result including original synthetic observations; execution
errors (e.g., CDM or dependency failures) propagate as operational failures
rather than being presented as scientific abstentions.

## Input contract for #285 and #286

The Python entry point is `run(payload, *, validate_only=False)` in
`scripts/run_miaybe_demo.py`. CLI and function accept the same JSON object.

```json
{
  "contract_version": "0.1.0",
  "sqi": "SQI-0001",
  "source": {
    "mapping_id": "sqi-0001-long",
    "csv": "vessel,day,vcd\nR01,0,0.5\n...",
    "metadata": {"dictionary_id": "synthetic-long-dictionary"}
  },
  "claims": []
}
```

The complete executable inputs are
[long.json](../synthetic/miaybe-demo/long.json) and
[wide.json](../synthetic/miaybe-demo/wide.json).
Source fields and fixture-local declarations are in the one versioned
[source mapping](../synthetic/miaybe-demo/source-mappings.json).

| Mapping ID | Layout | Original quantity unit | Collection clock scale |
|---|---|---|---|
| `sqi-0001-long` | `vessel,day,vcd`, one observation per record | 10^6 cells/mL | elapsed days |
| `sqi-0001-wide` | `vessel,h0,h24,h48,h72,h96,h120`, one vessel per record, actual collection time of each VCD cell explicitly mapped | cell/L | elapsed hours |

The local dictionary is a versioned source-side artifact selected explicitly,
not an inference from familiar headers. It supplies the stipulated synthetic
study identity, vessel grain, one-to-one actual sample/assay linkage, VCD
quantity/basis, unit, time scale/kind and inoculation origin. These metadata
declarations make the synthetic re-expression executable; they are **not**
new discoveries about the original historical CSV (whose day index alone does
not establish a physical clock origin), nor evidence for method certification.
Each sample/assay/observation uses the documented study/vessel/actual-time
compound key; there is no fabricated independent replicate or aliquot record.
Both originally recorded peak and represented output are on the observed grid,
not an interpolated or latent peak.

The metadata object supports these optional string or null fields:
`dictionary_id`, `study_id`, `unit_kind`, `linkage`, `quantity_kind`,
`basis`, `native_unit`, `time_scale`, `time_kind`, `clock_origin`.
The exact locally qualified values are in the selected mapping's dictionary,
not in a duplicate MIAYBE definition. With the matching `dictionary_id`,
omit other fields to recover the known reusable facts. Explicit duplicates
must agree. Without it, the reporter may supply the same known,
documented source-local facts; unknown or absent fields remain missing.
No user-entered unknown term is promoted to equivalent meaning, and arbitrary
unit conversions or vessel linkage inference are not implemented. Blank
measurement cells are unavailable measurements, not metadata to request or
values to impute. Only R01 and its registered six daily samples are eligible
for the current SQI. Inputs outside those explicit source bindings must
abstain or reject; future SQIs require their own reviewed mapping/eligibility.

### Reporting validation handshake

Generate form fields from the accepted [provisional specification JSON](../review/miaybe-proposal/provisional-specification.json)
and existing [claim schema](../review/miaybe-proposal/reporting-interface.schema.json)
`$defs.claim`, not from the source metadata keys as if they were a new MIS.
The optional `claims` array accepts that schema (including the legacy
`expected` member required by #271's example record shape). It is a
**preview**: `expected` is not authoritative and caller-supplied check states
cannot establish actual source qualification. The implementation checks every
preview claim with the resolved #271/V1 contract, but only its own verified
source mapping and declarations can supply effective information. The capture
UI must not show a candidate-satisfied caller claim as scientifically verified.
Manual capture of these known source-local facts is via `source.metadata`;
there is no external resolver or general claim-to-source binding in this
slice. A custom term remains unqualified until a reviewed mapping exists.

The runner calls the actual finalized `load_provisional()` (including accepted
evidence checks) and `assess_claim()` with resolved checks. Its required
scoped role occurrences are unit ID, numeric measurement unit/basis, actual
sampling clock and clock origin. Comparison, method comparability, prospective
availability, clone/formulation/lot/mode are not required for this narrowly
registered retrospective observed-profile statistic, not globally unnecessary.
Where an entity exists it checks not-applicable claims at that grain; there are
no material-use/culture-phase occurrences to invent. Missing declarations
yield explicit unresolved claims where a traceable target exists, otherwise
typed gaps. Release/acquisition remain unknown/unreported in the CDM and are
not fabricated for the retrospective statistic. Prospective use is out of
scope. No claim that the other seven proposed roles were demonstrated.

## Result contract

Both `run()` modes return the following keys; arrays may be empty. The version
and SQI identify the binding. UI stages are capture → harmonize → validate →
TERROIR → answer. `--validate-only` stops before CDM creation or the evaluator.

| Key | Type and interpretation |
|---|---|
| `contract_version`, `sqi`, `stage` | Strings; stage `validation` or `execution` |
| `status` | `ready` (validation-only, no blocking gaps), `answered`, `abstained` (insufficient source/measurement/eligibility), `rejected` (malformed, incompatible, ambiguous, or failed independent check) |
| `validation.claims[]` | `{claim, disposition, evidence}`: existing #271 claim + actual scoped disposition; evidence is source-binding-checked, unresolved-source or registered-use-context |
| `validation.preview_claims[]` | `{id, disposition, evidence:"caller-asserted-only"}`; never used as proof |
| `validation.applicability[]` | `{proposal_id, flag, disposition, scope}`; applicability for this use only |
| `validation.gaps[]` | `{code, classification, detail, target}`; missing-information, missing-measurement, semantic-or-structural, scientific-eligibility, scientific-verification. No possible reference-score substitute for missing measurement |
| `validation.pathway_counts` | Integer counts by existing/automatic/derived/external/manual; **satisfied role occurrences**, not manual entry actions, time savings or a demonstrated burden reduction |
| `mapping` | null before binding; otherwise ID, version, mapping/source/metadata SHA-256, selected dictionary ID or null, effective metadata |
| `canonical` | null before load; otherwise ordered selected exact-version observation rows from TERROIR; registered contract/exact version and unit/sample/assay/quantity IDs, original lexeme/unit/numeric, clock origin/scope, original time/scale and normalized microseconds, canonical numeric/unit, value/release state, collection/source locator and source SHA-256. Blank source cell stays traceable by hash and locator; CDM uses null lexeme/numeric with unavailable state (no empty string provided value) |
| `result` | null unless answered; `{"values":{"R01":8.0},"unit":"10^6 cells/mL"}` for the registered example |
| `verification` | `{status:"not-run"|"not-applicable"|"matched"|"failed", ...}`; matched/failed include reference and evaluation IDs, error/tolerance and exact input pins. A valid but different profile may have an unverified computed result; never count it as a verified fixture |
| `versions` | Accepted base commit, explicit MIAYBE and TERROIR versions and specification/interface/core-contract SHA-256 |

An abstention never returns an answer. An incompatible or missing input
cannot become `answered` merely by passing caller preview assertions.
When metadata is qualified but measurements are missing, canonical records
can be preserved; the full-grid eligibility gate abstains. There is no
invented substitute for missing rows.

## Representation and answer verification

Baseline VCD measurements use the existing fixture values, not the existing
oracle. The long representation scales original million-cells/mL to cell/L
with an explicit TERROIR unit_conversion record and normalizes days to exact
microseconds. The wide representation retains original cell/L and hour
lexemes. The loader independently checks source grain/cardinality, source
values, qualified quantity/basis, actual clock, source artifact/hash and cell
locator; it inserts actual `study`, `experimental_unit`, `clock`,
`time_point`, `sample`, `assay`, `quantity`, `observation`,
`observation_version`, `analysis_contract` and `analysis_observation` records
and calls the existing CDM validator. Query uses exact selected versions
from `v_observed_quantity`, preserving unknown release and original source
lexemes. Canonical scientific inputs equal across layouts while provenance
properly differs. The registered EVAL-0001 full-grid eligibility is retained.

The query's eligible projected run/VCD values (only those columns) enter
the already registered `BIND-0001-primary` / `run-profile-summary` method in the
existing isolated worker. After query and inference, only the operator-side
verifier checks the exact accepted fixture profile and reads
`REF-profile-peak-vcd` from the existing reference manifest, uses the
existing independent `run_evaluations.score` and checks the EVAL-0001 catalog
oracle and tolerance. The source mapping's reference pins are checked before
scoring. The evaluator never receives the oracle/reference. The baseline
reference was read by inspection, not by this worker; this is computational
reference recovery, not independent experimental corroboration.

Both representations returned 8.0 × 10^6 cells/mL, error zero, tolerance
1e-9, six source observations preserved each, and no manual fallback for
the qualified dictionary route. Negative tests cover missing source
identity/linkage, missing metadata vs dictionary recovery and known manual
fallback, incompatible semantics and clock, duplicate observations,
missing grid and value, unsupported numeric data, unverified preview
assertions, changed profile, and deliberately wrong method output detected
by the independent scorer. Validation-only asserts no CDM or worker call.

## Evidence and scope

Implementation base: `2db297c482d02e741b361c14cdc6a263b386927f` (merged #283
after #282); the historical freeze/P4 replay, catalog, evidence files and
baseline fixtures remain unchanged. Mapping version and immutable source
reference file checksums are in source-mappings.json. Reports return exact
artifact digests and input provenance. See the PR for the exact test commands
and outcomes. The 221 SQ / 286 SQI catalog denominator is unchanged. This
demonstrates one previously executable synthetic question via two alternative
source layouts; it adds no catalog SQI and does not establish a validated
universal MIS, biological generalization, empirical burden savings,
production readiness or a new standard release. No existing projection/elbow
or historical evidence is recalculated.

#285 can consume the envelope, sample files and reporting preview in the
capture UI. #286 can reuse the versioned envelope/validation/result pattern
with explicit per-SQI mapping and independent eligibility/reference; the
initial implementation deliberately does not accept arbitrary SQI identifiers,
unqualified dictionaries, claims as executable evidence, or user SQL.
#287 owns final live dashboard integration and coverage reporting.
