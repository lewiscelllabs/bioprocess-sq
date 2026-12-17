# TERROIR local semantic mapping interface — 0.1.0-pilot

P3 ([#273](https://github.com/lewiscelllabs/bioprocess-sq/issues/273)) of the
approved local pilot [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38).
Consumes the accepted [P0 contract](terroir-core.md) from the merge of
[#277](https://github.com/lewiscelllabs/bioprocess-sq/pull/277), immutable
commit `1f9c8ebd8ba54f3e006face9ad7e06801e6db1fc`. The [mapping
manifest](../review/terroir/semantic-mapping.json) locks the exact core
contract SHA-256; the latter locks the existing SQL and independent
scientific inputs. No evidence revision, source ingestion, new reporting
obligation, physical schema change or scientific scoring is introduced.

## Contract and semantics

The manifest is a declarative, versioned *local* semantic mapping, not
an external ontology alignment. Its namespace, class and predicate
terms are explicitly provisional; the source of authority is the
accepted P0 logical interface, not MIAYBE fields, labels, an ontology
repository or an asserted external vocabulary. Every mapping inherits
the manifest revision, authority, source and core provenance. For each
class it defines:

- A qualified logical source (one of eight stable P0 analyst views or
  a supplementary P0 base relation), full ordered subject key and
  explicitly nullable key components for outer-join row identities.
- A scientific meaning and source-column/target-predicate/datatype
  triples. Scalar slots preserve the P0 typed literal or JSON null
  (cardinality 0..1). Null is absence of a literal, never zero, false,
  an empty string, an asserted unknown term or an equally joinable key.
  Source-declared statuses, lexemes, reasons, qualifiers, and evidence
  remain distinct.
- Explicit predicate/target class, ordered source columns, optionality,
  nullable components and relation meaning. Every link resolves to
  exactly one full target key or is absent when explicitly optional.
  No join on labels or nulls, cross-study identity collapse, inferred
  inverse/chain, transitive equivalence or guessed quantity conversion.
  Partial or dangling references and nonunique mapped rows fail
  projection instead of silently dropping records.
- A separate register of external term mappings that remain unresolved
  or ambiguous (null target, reason, authority), and declared
  per-record unresolved conditions (e.g. unknown physical grain,
  unqualified numeric measurement, nonprovided value, unknown release,
  unresolved time, missing selected endpoint, unfulfilled pathway
  requirement). All other local terms are also **not mapped externally**;
  absence from the explicit register is not approval. No `owl:sameAs`,
  equivalence assertions, external identifiers or external terminology
  service is used.

Subject IDs are the local class namespace followed by an ordered JSON
array of the exact source key components, percent-encoded as UTF-8. The
class qualifies the key; e.g. study A/o1/r1 and study B/o1/r1 are
different exact observation versions. This framing avoids delimiter
collisions. For a `CandidateReplicate` with no matched endpoint,
its row subject includes the two explicit null key components but no
observation edge or fictional endpoint node; `ReplicateDeclaration`
preserves its independent declared identity. A missing physical unit
is not replaced with a source-row ID. `RetrospectiveCandidate` and
`ProspectiveCandidate` are scoped membership nodes pointing to the
same exact observation-version class rather than new observations.

The manifest deliberately carries no implied unit or property
equivalence: viable-cell and total-cell densities can share cells/mL
yet differ in property/basis. Original unit and numeric lexeme,
canonical numeric and unit only when P0 supplies them, conversion's
exact quantity revision and evidence, and separate release/source
status are retained. A provided measurement with an unknown release
may be a retrospective candidate; it is not made a predictor by a
mapping. Direct clock alignments and exact normalization are preserved;
neither collection nor acquisition time is substituted for release.
Derivation input and output links retain exact versions, input roles,
declared applicability and transform provenance; they do not assert
independent biological validation. Design/assignment/delivered exposure
and grouping remain distinct; aggregate cells are not expanded to
invented independent units. Route evidence is declaration-level AND
within a route, with alternatives separately represented, not a claim
of scientific sufficiency.

### Bounded surface

| Public view | Local class | Key and semantics |
| --- | --- | --- |
| `v_observed_quantity` | `ObservationVersion` | Full study/observation/version, declared target, quantity/basis, original/canonical values, censoring, times, provenance |
| `v_retro_observation` | `RetrospectiveCandidate` | Full observation version; candidate membership only |
| `v_asof_observation` | `ProspectiveCandidate` | Study/contract/observation/version, exact aligned times, explicit selection evidence |
| `v_time_alignment` | `AlignedTime` | Study/time/target clock, exact microseconds |
| `v_group_partition` | `Partition` | Study/contract/member kind/member/unit, declaration link |
| `v_design_cells` | `DesignCell` | Study/cell, observed aggregate and design metadata |
| `v_candidate_replicates` | `CandidateReplicate` | Study/contract/candidate/replicate/observation/version, optional endpoint link |
| `v_route_evidence` | `RouteEvidence` | Study/contract/pathway, requirements and declared completeness |

Supplementary base relations expose exact record/analyst artifact
locators, study/unit/sample/assay and measurement definitions,
procedure/calibration/conversion provenance, clocks, selected
observation versions, derivation lineage, group and partition
declarations, design factors/assignment/exposure, stratum members,
candidate declarations and route requirements. This intentionally
does not promise complete reconstruction of every physical table or
unprojected source field. No optimizer, inference rules, external
equivalence validation, RDF serialization, SPARQL execution, actual
VKG engine, ontology installation or general query-language coverage
is part of this pilot. The local typed node/edge representation is a
small executable interchange for a future authorized VKG mapper.
Scientific validity and source qualifications must still be reviewed.

## Reproduce

With the existing pinned requirements (Python 3.12 and DuckDB 1.4.3;
no new dependency), run from repository root:

```sh
# Operator-only evidence lock check; never performed by P3 projection.
python scripts/terroir_cdm.py check-evidence
python -m unittest discover -s tests -p 'test_terroir_cdm.py'
python -m unittest discover -s tests -p 'test_terroir_semantic.py'
# Smoke test a new, deliberately empty, valid database.
T=$(mktemp -d)
python scripts/terroir_cdm.py init "$T/pilot.duckdb"
python scripts/terroir_semantic.py "$T/pilot.duckdb" > "$T/semantic.json"
```

The last command opens the DB read-only within a read transaction and
emits a deterministic JSON document, including the mapping SHA-256,
core provenance, external unresolved mappings and per-record
unresolved findings. Empty input produces an empty node array, not
positive scientific evidence. Local analyst output may contain
analyst measurements and provenance; do not commit database files,
raw projection outputs, or controlled reference information. P0's
source-class check is not a security sandbox; callers remain
responsible for analyst/reference isolation. JSON integer values
include exact microseconds and counts; consumers must use lossless
integer parsing (for example Python integers, not binary64 JS numbers
for integers above 2^53).

### P1 / P4 handoff

P1 [#274](https://github.com/lewiscelllabs/bioprocess-sq/issues/274) owns
reviewed source-to-CDM mappings, data import, fixture-specific query
reconstruction and the independent scorer. P3 runs on its resulting
validated database or connection, not its source tables, and does not
read or generate any scientific fixture or reference answers.
P1 does not need to import P3, change the P0 version, or duplicate
semantic projection. P4 [#276](https://github.com/lewiscelllabs/bioprocess-sq/issues/276)
can exercise both interfaces over the same analyst-side snapshot:

```python
# Repository root, scripts on import path. The connection already
# contains only qualified P1/P2 analyst-side data and is in a
# caller-managed consistent read transaction.
from terroir_semantic import project
graph = project(db)  # invokes P0 assert_valid and P3 mapping checks
for member in graph.select("RetrospectiveCandidate"):
    obs = graph.follow(member, "observationVersionRef")
    quantity = graph.follow(obs, "quantityRef")
    # Query using exact scoped node keys, not label equality.
    print(obs["key"], graph.value(quantity, "basis"),
          graph.value(obs, "canonical_numeric"))
```

`project(db)` returns a `Projection` with sorted nodes, unresolved
records and revision metadata. `select(class)` yields nodes for the
declared local class; `get(class, *key)` returns a node or None;
`follow(node, relation)` resolves only declared full-key relations or
returns None for an absent optional link; `value(node, column)` reads
the mapped typed literal. `to_json()` returns stable serialized data.
No graph query method accesses the DB, source files or external
services. CLI or caller should keep source static from integrity gate
through projection. A mapping error is an access/representation
failure, not an analytical failure; preserve P0 errors separately,
compare relational versus mapping-derived rows on same data, and
distinguish unresolved source/semantic/reporting information from
tested loss. Do not equate successful projection with an answerable
SQ or change the MIAYBE burden/coverage denominators.

## Executed evidence and limits

P3 reuses P0's A/B example and structural-control helpers from
`tests/test_terroir_cdm.py`, not the seven #35/#36 analytical datasets.
These are deterministic local schema/semantic controls, not new
biological data. `tests/test_terroir_semantic.py` compares relational
SQL result **multisets** against results reconstructed in Python by
following mapping-derived nodes and links; it also checks independent
reconstruction of the bounded retrospective, prospective timing and
route-AND predicates against P0 views. Representative checks:

| Probe | Distinction tested |
| --- | --- |
| Study-scoped equal local keys; quantity/basis and provenance | A/B cannot collapse; converted values link to precise transform and record/artifact |
| Same unit label, different quantity basis | Two groups remain distinct even with equal canonical values |
| Unknown/withheld release and source-only grain | Exact versions preserved, no timely release or physical unit fabricated |
| Prospective eligibility | Exact contract-selected predictor only; late version and endpoint excluded, inclusive cutoff preserved |
| Direct clock alignment | Evidenced direct alignment permitted, one-microsecond-late case excluded |
| Censoring, unknown and unitless numeric | No inferred canonical unit/value; explicit unresolved findings |
| Derivation and assay provenance | Version-level input/output, signal/calibration evidence; invalid lineage rejected |
| Design/candidate outer join | Aggregate count, assignment vs delivery, unmatched replicate retained with no endpoint |
| Group and qualified alternative routes | Explicit group expansion, incomplete/unqualified routes not counted complete |
| Negative manifest controls | Missing scope, wrong type, cross-study and dangling join, unapproved external equivalence, wrong core hash fail closed |
| Determinism and isolation | Byte-identical local projection on same inputs; guarded reference reads; empty read-only DB |

The test suite is not evidence of P1's 33 scientific controls, corpus
replay, general VKG query equivalence, experimental validity, complete
CDM coverage, or externally approved equivalence. P4 must re-evaluate
the relevant bounded probes on the qualified fixture/corpus handoffs;
differences must be classified at the correct layer. Parent #38
remains open and #37/#99 conclusions remain pending integrated review.
