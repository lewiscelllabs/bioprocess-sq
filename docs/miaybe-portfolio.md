# MIAYBE-first portfolio demonstration (#286)

**Contract 0.1.0 | MIAYBE 1.0.0-provisional | TERROIR 0.1.0-pilot.** This is the bounded extension of accepted [#284](miaybe-demonstrator.md), merged at `bcec942049663a51118d2d654ad092999f1d90a4`. It does not change the catalog, historical #37/#38 outputs, frozen data, MIAYBE role definitions, TERROIR DDL, evaluator locks, scientific acceptance criteria, or the 286-SQI denominator. It is a local research demonstrator, not a release or a server.

## Result and scientific interpretation

The [versioned selection and mapping](../review/terroir/miaybe-portfolio-bindings.json) freezes **25 distinct existing SQI/EVAL identities**, all 25 previously executable legacy fixtures. It prioritizes reuse rather than selecting only successful routes, includes all four advisory-eligible biological SQIs, and covers diverse methods/objectives (characterization, association, explanation/intervention, comparison, forecasting, diagnosis, optimization, transfer and state estimation). Existing fixtures with a stronger scientific design but no locally qualified MIAYBE mapping are still retained in this denominator. Three limited simulator diagnostics, SQI-0243/0270/0285, remain outside this slice; reduced-omics is inapplicable to these four endpoints. No repeated layout, control, run, or view is counted as a new SQI.

| Evidence population | Matched | Abstained | Interpretation |
|---|---:|---:|---|
| 25 distinct analytical-fixture SQIs | 14 | 11 | Existing independent fixture reference comparison after reporting validation and CDM query; computational evidence only |
| Four distinct frozen biological SQIs | 4 | 0 | Advisory-eligible, computational synthetic biological evidence only |
| 12 eligible biological SQI/view pairs | 12 | 0 | 12 vessels each, 144 matched per-vessel comparisons; correlated views, not 144 questions or biological replicates |
| Union of distinct demonstrably matched SQIs | **14 / 25** | **11** | Four biological SQIs are among the 14, not additive |

All results, role dispositions, applicable conditions, pathway occurrence counts, mapping/fixture/implementation digests, canonical query counts and aggregate scoring details are in the [safe evidence manifest](../review/terroir/miaybe-portfolio-evidence.json). The successful legacy routes are SQI-0001/0002/0003/0006/0007/0008/0009/0011/0013/0014/0017/0020/0021/0212. The seven control families exercise missing vs recoverable declarations and measures, contradictory mappings, duplicate identity, documented manual fallback, unknown release at the prospective cutoff, and wrong numerical results. The 27 public source/as-of controls and 8 biological source controls are separate from the 25 selected cases. A regression test deliberately injects a wrong evaluated result and confirms rejection by the independent scorer. Historical legacy benchmark passes remain historical; an unresolved reporting obligation is not a failed historical formula or proof of global information insufficiency.

The accepted paired fixture-specific qualification (`benchmarks/qualifications.yaml`) remains provisional, with varying levels of reference correctness, computational independence and identifiability. A computational match here is not additional human qualification, experimental validation, forecast generalization or an operational intervention recommendation. For the three forecasting fixtures, exact fixed unit partitions and `execution_plan.CLOCKS` are retained; both observed and available times coincide by stipulation on the local relative day index, bounding acquisition at that same local time (not a physical instrument timestamp). Their held-out target is absent before representation and analysis. Test errors are compared to the registered held-out outcomes and baseline; do not generalize near-zero errors beyond deterministic fixture construction. The diagnosed divergence is an observed-profile rule, not a root-cause attribution. SQI-0006 and 0007 are association estimands, not causal effects. SQI-0011 is constrained maximization among tested levels and all replicates, not an optimum in untested space or actual feed guidance.

## Remaining blockers (11 selected SQIs)

| SQI | Reporting/scientific blocker | Next scoped remediation |
|---|---|---|
| 0004 | Actual intervention, linked clone and executed mode/phase not independently reported | Qualify exposure/assignment distinction and contextual source linkage; retain historical randomized computational assumption separately |
| 0005 | Supplier/in-house method labels without actual procedure revision | Obtain exact method revision/use and paired comparability declaration; not a new measurement invented from the labels |
| 0010 | Lot label without qualified actual material use, recipe revision or clone link | Link preparation/dispense and lot/clone/recipe to exact run; keep enriched group distinct from causal RCA |
| 0012 | No qualified delivered supplementation, clone or executed mode; transfer-effect assumptions | Link assignment, material use, execution context and scale-specific evidence |
| 0015, 0026 | Native VCD or titer unit not explicitly declared | Recover known native measurement basis and unit, without guessing from magnitude; even scale-invariant peak timing does not prove P002 |
| 0016, 0018, 0022 | Native units and executed constant-volume batch phase missing | Qualify source unit and phase/volume context; distinguish observed rates/switch from inferred biological flux |
| 0029 | Executed phase/constant volume not linked to actual unit | Qualify phase context for volumetric productivity |
| 0119 | Native culture/permeate units and actual perfusion phase not qualified | Qualify common denominator, paired observations and phase/flow context |

These are precise *source binding* gaps in the bounded legacy fixtures. We did not add mandatory fields to MIAYBE, rewrite historical evidence, invent physical samples or assay revisions, or extrapolate a causal effect from a fixture label. Further source qualification/remediation needs maintainer approval if it expands the 8-SP scope. #99 should report 14/25 demonstrated, not 25/25 or a change to the projected coverage/burden denominators. #287 can consume the explicit statuses, counts and gaps; it owns UI integration.

## Reproduction

From a full checkout including historical pins, with the existing requirements (recorded run Python 3.12.16, NumPy 2.3.5, DuckDB 1.4.3):

```sh
python -m pip install -r requirements.txt
# Safe analytical-only summary; 12 biological pairs explicitly untested.
python scripts/run_miaybe_portfolio.py
# Full operator replay: use the existing #210 exact verified bundle. See
# docs/corpus-assembly.md for clean pinned regeneration and verification.
python scripts/run_miaybe_portfolio.py --bundle /path/to/verified-private-freeze \
  --output /tmp/miaybe-portfolio-evidence.json
python scripts/run_miaybe_portfolio.py --bundle /path/to/verified-private-freeze --check
python -m unittest discover -s tests -p test_portfolio_demonstrator.py -v
TERROIR_P2_BUNDLE=/path/to/verified-private-freeze \
  python -m unittest discover -s tests -p test_portfolio_demonstrator.py -v
```

The `--check` result requires the recorded runtime and exact frozen bytes (not portable-only verification). The operator must retain the controlled bundle privately. A run without a bundle never silently reuses historical scores as newly verified biological results; those pairs are marked untested. An invalid bundle fails before projection. The output contains only the synthetic fixture summary and safe aggregate biological evidence, no controlled artifact paths, identity maps, original observations, sample IDs or oracle rows. The local `--input` interface is for the public analytical fixtures only, not a service or endpoint for controlled corpus records.

## Minimal #284-compatible local interface

`miaybe_portfolio.run(payload, validate_only=False)` and `run_miaybe_portfolio.py --input INPUT.json [--validate-only]` preserve the existing #284 envelope (`contract_version`, `sqi`, `source`, optional `claims`) and the top-level `validation`, `mapping`, `canonical`, `result`, `verification`, `versions`, `status`, `stage` names. SQI-0001 delegates to the unchanged #284 implementation and both existing layouts. Other selected fixture-local routes have mapping ID `SQI-NNNN/fixture`, original CSV text, and metadata `{ "dictionary_id": "fixture-dictionary" }`. `fixture_payload(sqi)` constructs the exact registered inputs. The mapping specifies explicit allowed columns, unit key or source-declared single-run identity, local field meanings/native units, cardinality and timing; unknown units stay null. A known explicit declaration can replace dictionary selection, using the exact documented metadata from `dictionary(route)` (grain, origin, serialized quantity, timing and group declarations); no automatic guessing. A reporter cannot supply held-out outcomes as predictors, new fields, arbitrary SQL, a custom method or scorer target. Caller claims are preview-only. Results from changed fixture bytes are never counted as reference-matched.

Validation calls the finalized reporting contract and #271 assessor for independently inspected source occurrences. Where no actual material-use or culture-phase entity exists, record typed role gaps instead of inventing records. For local observations, use the relative observation index explicitly described by the fixture; no physical sample or procedure is asserted. The public `canonical` array comes only from the CDM, and `result` exposes the scalar/aggregate and output unit (forecast results have a prediction count and metrics, not individual held-out predictions). Validation-only never loads CDM or invokes a worker. An unresolved measurement or reporting role blocks before scientific execution; an unavailable prospective predictor blocks at query; independent mismatch rejects and produces no scientific answer. Operational CDM/scorer/runtime failures propagate rather than being counted as scientific failures. The evidence aggregate contains role-by-role outcomes and pathway occurrences, not number of keystrokes or measured human-effort savings. No additional original measurements were generated.

### Representation and reference separation

* Public fixture loader: typed, versioned observations on the declared unit (no fabricated sample IDs from row numbers), source cell lexemes with redacted projection hash and locators, quantity/basis, relative clock, registered analysis contract and selected observation versions. Prospective queries require exact `v_asof_observation` eligibility and use `v_group_partition`; reconstruct worker inputs only from CDM records. Test targets are removed by the operator before loading and held in the operator scorer. Split labels are not treatment assignments. The separate operator comparator uses the existing registered #33 evaluator where available; otherwise the existing characterization function or the small baseline association/divergence formula is run on canonical inputs and compared with the prespecified catalog oracle. No fallback to original source rows for analytical input. A local shared timeline, local semantic declaration and finite exact fixture shape do not validate an external ontology or source-system mapping.
* Biological loader: verifies the entire #210 freeze, #199 qualification and #211 matched context/view inventory. Projects only the allowed scalar analyst tables; requires actual study/vessel, sample/aliquot/assay and measurement links; preserves original native VCD cell/L, titer g/L, viability fraction, actual collection and result release, provenance to exact source shard/record, and selected endpoint versions. Retains native units in the CDM; the accepted #211 worker scales VCD and viability for answers. Harvest selection uses the existing actual harvest sample ID and selection evidence points to that source record, not a day inferred to be harvest. P0 has no separate aliquot/harvest entity; exact supporting record provenance is preserved, and a transient assay→sample compatibility lookup adapts the existing evaluator's nested interface without inventing an aliquot identity. The independent #211 scorer receives only canonical analytical inputs plus the operator-controlled reference. Source method labels are local, not procedure certification. Both delayed-core-metabolites and stressed-core-measurements affect other quantities, not the selected VCD/titer/viability endpoints; matching all three views demonstrates view selection/preservation, **not** robustness to target perturbation. Missing final endpoint/grid and incompatible units abstain or reject per each biological SQI. No new simulator, view, or reference.
* No changes to MIAYBE or TERROIR were warranted by these source-local gaps. The exact-version adapter and known gap list are the focused refinement. A production source schema, generalized intervention/phase/lot or external ontology qualification, broader reference validation, publisher access and live services are separate work.

The full safe manifest is reviewed evidence, not automatic publication authorization. Human statement of scientific adequacy and #14 clearance remain separate. Historical pins and all existing paths are unchanged.
