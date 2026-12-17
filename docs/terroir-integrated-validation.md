# TERROIR P4 — bounded integrated scientific validation

Scope: [#276](https://github.com/lewiscelllabs/bioprocess-sq/issues/276), 3 SP of the approved [#38](https://github.com/lewiscelllabs/bioprocess-sq/issues/38) pilot. Review evidence only; no official standard, experimental validation, live VKG, production service, additional contexts, biological generation or payload distribution.

## Reproduce

Use a clean full-history checkout containing accepted P0–P3 (main at `0d1b30dfd6b393ba493e7e51fe85ff4b9c7a8b78`, the merge of P3 [#278](https://github.com/lewiscelllabs/bioprocess-sq/pull/278)). The original P4 evidence pins P0/P1/P2 main at `6a6280f31ddf7ffb7c6ed88fde2ce2b94563b1e7` and P3 review head `8b0371e7609e10e0de3d89cfb7025349940bde6f`. All four P3 dependency files are byte-identical on accepted main, including the three pinned executable artifacts. The P4 operator still refuses changed P3 bytes. The original pins, evidence and dependency history remain intact; the current PR diff contains only P4 changes.

Use the existing [P2 operator procedure](terroir-corpus-replay.md#freeze-and-exact-reproduction) and full immutable #210 generator commit; no alternative simulation. Runtime Python 3.12.16, Linux x86_64/glibc 2.41, zlib 1.4, NumPy 2.3.5, PyYAML 6.0.3, matplotlib 3.10.8, threadpoolctl 3.6.0, DuckDB 1.4.3, jsonschema 4.26.0, referencing 0.37.0. Install existing requirements, matching these pinned freeze packages for strict replay. From repository root:

```sh
umask 077
WORK=$(mktemp -d /tmp/terroir276.XXXXXX)
git worktree add --detach "$WORK/generator" 91e70c24071ef6e3a910bb7de5a650929426c605
(
  cd "$WORK/generator"
  test -z "$(git status --porcelain)" &&
  python scripts/assemble_corpus.py --freeze "$WORK/v1-corpus" &&
  python scripts/assemble_corpus.py "$WORK/v1-corpus" --verify 929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee &&
  test -z "$(git status --porcelain)"
) || exit 1
python scripts/check_terroir_integrated.py "$WORK/v1-corpus" > "$WORK/integrated-results.json"
# No private bundle, database, raw mapped values, or per-vessel answers in git.
# After review, remove the worktree and private directory.
```

The runner verifies the unchanged P0 operator evidence pins, P1, P2 and P3 artifacts; independently replays P1 and P2 using the existing frozen reference scorers, then recreates their validated analyst-only snapshots and compares relational and local mapped queries. It runs the relevant regression tests and validates the separately reviewed [#271 scoped feedback](../review/terroir/integrated-feedback.json). Non-matching controls, invalid mapping/failed freeze or regression are errors, not zero scores or missing-as-success. The [machine-readable aggregate report](../review/terroir/integrated-results.json) is new P4 evidence, not a rewrite of #199/#210/#211, #34/#35/#36, #269/#271 or #268 evidence. Hashes of operator-approved inputs and code identify the exact replay. The scope is the fixed source and query contract, not arbitrary relational or graph queries. The mapping is not an external ontology/VKG alignment.

**Post-P3 reconciliation (2026-12-17).** Tested reconciled PR #281 head `b19209ae46820e9788d3879b96b0757a78f20ba6` on merged main `0d1b30dfd6b393ba493e7e51fe85ff4b9c7a8b78`, with the same pinned generator and strictly verified #210 freeze. The integrated runner completed all 67 targeted regressions without skips; the resulting aggregate JSON matched the original checked-in report byte-for-byte (SHA-256 `2ee77b02b1dcdb2f6faff9043076ac0032d5900d3efa48f0a3a3d641cc0f398c`). All existing scientific evidence and report contents are unchanged. Catalog validation, corpus interface validation, catalogue summary check, MIAYBE interface validation, compileall and diff checks also passed. No change to the runner, reference, feedback, or semantic implementation was required.

## Actual scientific and representation results

| Evidence layer | Observed versus registered expectation |
| --- | --- |
| P0 structural/pin evidence | 11/11 immutable artifact hashes, 13/13 P0 tests |
| P1 source transport | 7/7 fixture projections; 35/35 source rows; eight deliberately withheld cells retained as statuses, not values |
| P1 independent evaluations | 33/33 reference controls matched at 1e-9 (13 sufficient, 20 insufficient); zero catalog SQIs qualified by these mechanisms |
| P2 strict/portable intake | 72/72 controlled inventory checks, 25/25 portable checks; exact frozen digest |
| P2 preservation | 72/72 observations in 12 vessels, 302 distinct supporting source records verified; analytical projection equal |
| P2 independent evaluation | 12/12 peak estimates; max absolute error 2.220446049250313e-16 in 10^6 cells/mL against 1e-9 tolerance |
| P2 deliberate negatives | 8/8 expected rejections or abstentions; incorrect scale independently scored failed (11/12); missing all endpoints abstained, zero compared |
| P3 structural controls | 11/11 passed; local mapping only |
| P4 same-snapshot equivalence | 37 mapped classes and seven independent traversal queries, each compared as exact row multisets in three snapshots; deterministic projection, eight unresolved external term mappings per snapshot |
| Reporting-interface regressions | 29/29; 11 proposal roles and 17 illustrative acquisition cases preserved |
| P4 focused regressions | 3/3 (actual fixture graph and deliberate query mismatch; role/register reconciliation; strict gate failure blocks mapping) |

P4 compares all mapped typed literals and full keys, not just counts. The independent observation traversal follows quantity, exact unit, collection/acquisition/release, source-record and artifact links; additional traversals reconstruct retrospective and prospective gates, actual partition expansion, design and replicate joins and route conjunction. Zero rows in a query indicate no members under the fixed scope, **not** a positive result on an unexercised scientific route.

| Traversal | Seven fixtures | A4 unknown release | SQI-0001 |
| --- | ---: | ---: | ---: |
| Observation provenance | 92 | 16 | 72 |
| Retrospective candidates | 0 | 0 | 72 |
| Prospective candidates | 4 | 0 | 0 |
| Group partition | 10 | 4 | 0 |
| Route conjunction | 7 | 0 | 0 |
| Design cells | 16 | 0 | 0 |
| Candidate-replicate rows | 28 | 0 | 0 |

P1's local numeric measurements with unspecified units/basis require the original scoped analytic adapter; no qualified retrospective numeric CDM candidate is silently inferred for them. A4's four timely candidates disappear with unknown availability without deleting their observed values. P1's unresolved findings include 8 withheld/nonprovided values, 76 unresolved releases, 56 unqualified numerics and 44 unresolved physical grain occurrences (overlapping categories, not distinct rows). All 72 P2 observations are retrospective candidates, no prospective selection was made, and zero record-level unresolved findings in the declared P3 rules does **not** establish complete assay or external semantics. The 8 unresolved external mappings are retained in every snapshot.

## Distinguish the failure layers

- **Source/reporting**: wrong source unit/window/grain, intentionally absent required endpoint, physical grain and calibration range unreported in A5/A6. Neither guessed metadata nor a new compulsory form field cures unavailable measurements.
- **Semantic qualification**: wrong unit/basis, inappropriate family partition, missing or late availability, copied signal/shared calibration and unqualified proxy. Do not assert external equivalence from local terms.
- **Representation**: unqualified canonical unit change fails validation; aliquot identity is source-traceable but not a separately modeled P0 entity. No loss of the accepted peak route was observed. Structural representation of other roles is not tested adequacy.
- **Transformation/access/query**: intentionally removed canonical selection causes one-unit abstention even though 72 source observations remain. Exact row multiset mismatch is an integration error, not an analytical score. No actual mapping loss occurred in the tested queries.
- **Analytical adequacy**: complete inputs with an intentionally wrong scale, crude confounded contrast or imperfect proxy can produce a number but fail the independent comparator. Declared complete routes are not evidence of sufficiency outside the named fixture assumptions.

The three snapshots are read from allowlisted analyst projections; the trusted local operator verifies controlled files and scores independently. P1 withholds predictively answer-bearing cells before loading; P2 loads only selected analyst rows, exact source keys/lineage, never runner task identity maps, oracle or reference payload. #211 scorer sees independent controlled references after canonical retrieval and database closure; the worker gets only analytical arguments. Original P1 held-out target perturbation, P0 non-analyst artifact gate and P3 guarded reference-read controls pass. This is an interface/process separation, not a hostile-code isolation sandbox; the trusted operator has full checkout and private freeze access. All persisted results here are aggregate counts/dispositions/pins; no source rows or answers exported.

## #37 reporting feedback

The machine-readable feedback returns #271 fields per scoped role/route, retaining the original 66 dispositions and explicit indexes into the reviewed occurrences. 24 roles have at least one scoped preservation occurrence; 42 have none and are marked untested. This is **not** 24 scientifically validated elements, nor a revised required-field count. All eleven proposed obligations have a disposition, including four wholly untested (clone, recipe, lot and culture mode). Some tested role occurrences have unresolved source or partial structural representations. See details in the aggregate report.

| Reporting pathway | Actual evidence and decision |
| --- | --- |
| Existing data | Reuse actual study/vessel key, observation/assay linkage, native quantity and basis, declared units, sample time, inoculation clock, release log already present in the selected corpus. |
| Automatic capture | Existing versioned P1/P2 adapters demonstrably extract source identity, grain, values, statuses and provenance. No routine re-entry of available qualified fields. |
| Reliable derivation | Exact elapsed-clock normalization and cell/L to 10^6 cells/mL scaling; local A7 same-denominator complement and A6 calibration only under stipulated qualified conditions. No general substitution or cost benefit established. |
| External linkage | No live external resolver exercised. Actual procedure revision, clone-at-use, recipe/lot actual use, executed culture phase and assignment evidence are conditional linkage candidates, not assumed available. |
| Manual annotation | No demonstrated necessity for manual entry. Only known traceable facts after existing/capture/derivation/linkage routes are ruled out. Unknown facts and absent measurements remain unresolved. |

P006 method label is not an actual procedure revision or calibration/independence evidence. P005 aggregate assignment/covariate evidence is not a unit's actual treatment or delivery; grouped prediction split is not a comparative treatment design. P007 is prospective-use conditional: retain observed value with unknown release, gate exact declared version/time separately. P002 must preserve basis and unit; missing source units in P1 are not dimensionless. Do not revise the existing projected coverage, burden assumptions or elbow evidence, or infer a universal minimum. #37 should refine the proposed interface from demonstrated routes and preserve unresolved conditional needs, including external/manual decision conditions; human review needed before mandatory reporting decisions.

## #38 acceptance and #99 synthesis

Recommend acceptance of the bounded executable interface and named results **after** maintainer review of this integrated PR, independent evidence pins and applicable CI (P3 already accepted in #278). Keep parent #38 open until integrated decision. The record provides demonstrated synthetic answerability for **one SQI/context/view** (observed-grid peak, not continuous peak or future prediction), and mechanism-level evidence for seven fixtures. No new qualified biological substitutions or whole-portfolio answerability/real-world efficacy. Use these exact denominators and distinctions in #99: separately present candidate/projected coverage and burden versus the actual recovery results, status/abstention controls, mapping limitations, and simulator's concrete worked example. Neither reference correctness nor method equivalence is externally biologically confirmed; #199 remains advisory with human review pending.

## Remaining eligible contexts (estimate only, outside 3 SP)

The pinned #211 summary has four advisory-eligible SQIs, each three applicable views; one of 12 SQI/view pairs was exercised. Remaining **11** pairs are explicitly untested by TERROIR. Three new reference-complete contexts, SQI-0002 harvest titer, SQI-0003 harvest viability, SQI-0017 integrated observed VCD, likely reuse the source link/clock/quantity contract and existing reference comparators; eight delayed/stressed views (two for each of four contexts) retain the same required evidence in prior #211, but need controlled view-specific eligibility and abstention validation, not new biological contexts or a new reference calculation. Reduced omics is inapplicable; three advisory-limited diagnostic contexts require separate qualification and are not included.

Proposed incremental planning estimate **4–6 SP** (not authorized): 1–2 SP for quantity-specific titer/viability bindings and harvest/time basis plus tests; 1 SP for integrated VCD grid/interval derivation and independent scoring; 1–2 SP for view-specific eligibility, missingness and release controls across eight remaining views; 1 SP for reconciliation, privacy review and reproducible evidence. Assumes existing exact freeze, unchanged current evaluators, no new physical grain or source format, no requalification; if actual source quantities, units or lineage fail, stop and revise estimate rather than broaden scope. No implementation or new biological data under #276. Propose a separately approved follow-up to #38 after acceptance; no claim of marginal burden measured by this engineering estimate.
