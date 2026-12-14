# Shared corpus interfaces (provisional stubs)

These contracts exist so the #55 design subtickets can develop in parallel
instead of negotiating interfaces through each other's pull requests. They are
**provisional stubs**, not design decisions. Every contract declares
`status: provisional-stub`, and `scripts/validate_corpus_interfaces.py` fails if
one claims `approved` before the #55 gate accepts a revision.

Nothing here settles a scientific question. Entity attributes, mechanisms,
parameter ranges, metrics and acceptance criteria are deliberately left open for
the owning tickets. What is fixed is the shape of the handoffs between them.

## V1 catalog pin

| Field | Value |
| --- | --- |
| Commit | `95b6d11cb7ebdc3f0b9634b53038e535495b6dfe` |
| `catalog/` tree | `06cfb254579f33296e9c1f3e2191796784b680cd` |
| Catalog version | `0.4.0-review` |
| Canonical SQs | 221 |
| SQIs | 286 |
| Evaluation plans | 286 |
| Patterns | 52 |

This is the revision the #158 reconciled ledger and the #55 design handoff
already cite. The `catalog/` tree is byte-identical at `95b6d11`, at the last
commit touching the catalog (`b1e1cdaa`) and at this branch point, so the tree
hash is recorded alongside the commit and the equivalence is checkable.

**Later V2M2 admissions do not enter V1** (#200 amendment). Thirteen question
proposals were filed on V2M2 on 11 December; if any are admitted, the V1
denominator does not move. The validator resolves the exact frozen Git commit
and catalog tree, then checks version and distinct counts against that snapshot.
Use a full checkout. The [Explorer compatibility guide](explorer-compatibility.md)
explains how the build compares live scientific records and later evidence.

## Contracts and ownership

| Contract | Schema | Owner | Consumed by |
| --- | --- | --- | --- |
| Entities and linkage | `schemas/corpus/entities.schema.json` | #201 | #202, #204, #205–#210 |
| Alternative-derivation register | `schemas/corpus/derivation-register.schema.json` | #201 representation, #202 scientific rationale | #36, #35, #210, #204 |
| Reference and split contract | `schemas/corpus/reference-manifest.schema.json` | #203, co-designed with #49 | #32, #33, #199, #211 |
| Evaluation templates and bindings | `schemas/corpus/evaluation-template.schema.json` | #49, co-designed with #203 | #33, #211 |
| Provisional corpus manifest example | `schemas/corpus/corpus-manifest.schema.json` | #201 | Interface smoke fixture |
| Authoritative V1 freeze inventory | `schemas/corpus/freeze-manifest.schema.json` | #210 | #199, #211 |
| Shared definitions | `schemas/corpus/common.schema.json` | #201 | all of the above |

Freezing the #49 and #203 interface does not serialise the rest: #200, #201,
#202 and #32 proceed against these stubs in parallel.

The [multimodal entity design](corpus-entity-design.md) proposes a separate
versioned preview of #201’s dictionary, storage budget, and derivation register.
The runnable interface-v0 examples below still exercise the original stubs.

## Terminology

**Analyst view and oracle view.** The analyst view is what a method under
evaluation may see. The oracle view holds reference answers and latent truth.
An analyst artifact must not name an oracle path or an oracle record, and the
validator enforces both. Evaluation templates and bindings are **runner
configuration**, not analyst data: a binding names the reference that scores it,
so it sits outside `analyst/`.

**Sampling time and availability time.** `sampled_at` is when a sample was
taken; `available_at` is when its result could be used. A forecast at origin *t*
may use an observation only when both are at or before *t*. This convention
comes from the closed #136 pilot and is kept.

**Pathway.** A candidate alternative route to the same information. Four kinds:

| Kind | Relation to the original | What ablation learns |
| --- | --- | --- |
| `equivalent_representation` | Identical information, different encoding | Nothing. A correctness hazard: removing one column must remove its alias too |
| `independent_measurement` | Same quantity, different instrument and error | Whether either suffices, and at what precision |
| `derived_reconstruction` | Same quantity, recoverable under stated assumptions | Whether a direct measurement is required |
| `imperfect_proxy` | A different, correlated quantity | Whether the proxy is sufficient, which must be demonstrated |

Each pathway also carries one or more **information categories** — measured
data, contextual annotation, identifier and linkage — as #34 separates them. A
pathway may span several: a reconstruction can require measurements, annotations
and linkage together.

For `independent_measurement`, **independent methods and independent errors are
recorded separately**. Two instruments can share a systematic bias, and the
shipped example shows exactly that case.

**Semantic closure and reporting-field closure** are distinct relations.
Semantic closure lists what must be removed together when the intervention
removes the underlying information. Reporting-field closure lists what may be
withheld individually while a legitimate alternative representation is retained.
The first supports claims about **information necessity**, the second about
**reporting-field necessity**, and #36 reports them separately. The validator
requires the reporting closure to be contained in the semantic closure.

**The register declares candidates, not sufficient sets.** #34 derives candidate
information requirements independently from the scientific questions; the
register is consulted afterwards as a completeness check and as a source of
testable alternatives for #35 and #36. This mirrors the second-pass rule #34
already applies to MIAYBE.

## Reference properties

Three properties, each recorded with evidence, assumptions and uncertainty
rather than a Boolean flag. None implies another.

| Property | Question it answers |
| --- | --- |
| `reference_correctness` | Does the reference value match the estimand it claims to represent? |
| `computational_independence` | Was it produced without using the evaluated method's output or internals? |
| `estimand_identifiability` | Is the estimand recoverable from the observations the analyst is permitted? |

Held-back simulator truth can supply correctness and computational independence
under an identifiable design; it never establishes identifiability. Held-out
target-domain observations support a synthetic transfer evaluation without
establishing real-world transferability.

**Deliberately non-identifiable cases** are included so the evaluation is tested
on whether it recognises insufficient evidence instead of returning a confident
answer. Such a case must declare `expected_result: insufficient_evidence`, and
the validator rejects one that also claims identifiability.

**Unsupported combinations** are recorded at the estimand-and-design level in
the reference manifest, never by excluding a whole scientific objective.

## Example

`benchmarks/synthetic/interface-v0/` holds a minimal linked example built on the
FEED study from the closed #136 pilot. Four runs, two campaigns, one clone. It
exercises every contract: all four pathway kinds, a pathway spanning three
information categories, a measurement pair whose methods are independent while
their errors are not, an availability lag, a grouped campaign holdout, a
deliberately non-identifiable confounded case, an unsupported combination, and
one availability variant.

The values are artificial and exist only to exercise joins and invariants.

```sh
python scripts/validate_corpus_interfaces.py
python -m unittest tests.test_corpus_interfaces
```

## Recovered from the closed prototypes

Reviewed as design input, not restored. The unrelated form pilot (#139) is not
touched.

| Source | Reused |
| --- | --- |
| PR #136, `codex/55-shared-corpus-pilot` at `3b0ae2d` | The protocol / observed / reference three-file split, the analyst-versus-reference separation, the `available_day` convention now generalised to `available_at`, the study-run-sample-observation spine, and the FEED study shape used in the example |
| PR #137, `codex/55-sqi-study-coverage` at `36fa2f7` | The study-family framing and the columns that become #200's matrix: reference kind, reference work, reference answer proposal, current evidence |

Both pin catalog `3c56f45b` and a 222-SQI portfolio. Every row needs rechecking
against the pin above, and rows whose SQI or EVAL meaning changed need
re-deriving rather than carrying forward. #200 owns that work.

## Unresolved interface decisions

Deliberately open. Each belongs to a named ticket and none blocks parallel work.

1. **Entity attributes beyond identity and linkage** are unspecified. #201 fixes
   the attribute sets; #202 fixes their scientific content.
2. **Variable naming and units.** The example uses ad-hoc names. Whether a
   controlled variable vocabulary is needed, and whether units are validated
   against it, is #201's call.
3. **Element granularity in the register.** Entries name elements as dotted
   strings. Whether these resolve to a typed element identifier shared with
   #34's registry, or stay corpus-local, is open — and it matters, because #34
   must derive its registry independently.
4. **Storage format.** Examples are YAML for reviewability. #201 and #210 decide
   where Parquet or another columnar format takes over, and the budget fields in
   the manifest are placeholders until #201 sets real limits.
5. **Whether `reporting_field_closure` must be non-empty.** Currently it may be
   empty, meaning no field can be withheld individually. #36 may want that
   distinction sharpened.
6. **Multi-dataset SQIs.** An SQI may be evaluated on several datasets. The
   binding contract currently assumes one reference per binding; several
   bindings per SQI are allowed, but the accounting rule for coverage is #200's.
7. **Availability-variant identity.** Variants declare the pathways they
   withhold. Whether a variant may also withhold a whole assay or modality,
   and whether that is still an availability variant rather than a design
   change, is #210's call.
8. **Cross-evaluation split compatibility.** When one evaluation's output feeds
   another, a joint split is needed. The contract does not express that
   dependency; #203 decides whether it should.

## Superseded in part by interface revision 0.2.0

#49 and #203 delivered the joint evaluation and reference contract; see
[the evaluation contract](evaluation-contract.md). The two documents this page
describes as theirs — the evaluation template and binding contract, and the
reference manifest — are now at schema 0.2.0, and the authoritative, executable
instances of both live under `benchmarks/evaluation/`. The stub examples in
`benchmarks/synthetic/interface-v0/` stay at their existing paths and were migrated
to 0.2.0; #201's entity and derivation-register stubs are unchanged.

Of the unresolved decisions above:

- **1 (evidence granularity)** and **8 (cross-evaluation split compatibility)** remain
  open; 8 is still #203's call and is not settled by this revision.
- **6 (multi-dataset SQIs)** is resolved for the binding side. A binding carries a
  `context` id unique within an instance, and coverage counts distinct instances with
  contexts reported separately. The validator fails if contexts are ever counted as
  instances. How that interacts with #200's coverage denominator is still #200's.
- The V1 pin is strengthened. #212 compared record counts and pin declarations only; a
  content digest over the scientific fields now detects a count-preserving edit and
  names the records that changed. Review, design and execution status are excluded so
  evaluation evidence can evolve.
- The `approved` status is no longer rejected unconditionally. It is permitted when
  every binding carries a recorded human review, which gives the versioned transition
  the previous validator lacked.
