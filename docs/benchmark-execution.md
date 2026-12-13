# Replaying the M3 evaluation pilot

This is the small-fixture runner for [#33](https://github.com/lewiscelllabs/bioprocess-sq/issues/33).
It consumes the [0.3.0 contract](evaluation-contract.md) at #221 plus
[additional bindings](../benchmarks/execution/templates.yaml) and
[references](../benchmarks/execution/references.yaml) in the same format.
The shared registry also supports the [#204 prototype](prototype.md).
After #225, `run_template_pilot.py` runs the original nine shared contexts
plus four intervention and RCA walkthroughs. This runner explicitly selects
the original nine and six #33 contexts. The coverage table below is scoped
to this selection and the legacy fixtures. It excludes the four separate
prototype walkthroughs.

The [execution record](../benchmarks/execution/execution.json) has its own
[schema](../schemas/execution.schema.json), version 1.0.0. All records are synthetic.
V1 uses AI-assisted scientific critique and maintainer design acceptance.
The maintainer accepted the scoped design in #55. Formal human SME adjudication is deferred to V2.

## Reproduce

Use a clean checkout with Python 3.12 and the repository requirements for
portable replay. This checks the same frozen inputs, manifests, result fields
and decisions, with the existing numerical regression tolerance
(`atol=1e-12`, `rtol=1e-7`). This tolerance applies only to replay comparison
of floating-point results. The scorer still applies the declared scientific
criteria on every run.

```sh
python -m pip install -r requirements.txt
python scripts/generate_portfolio_pin.py --check
python scripts/validate_evaluation_contract.py
python scripts/check_execution_replay.py
python scripts/run_evaluations.py --output /tmp/m3-replay.json
python scripts/execution_coverage.py > /tmp/m3-coverage.csv
diff -u benchmarks/execution/coverage.csv /tmp/m3-coverage.csv
python -m unittest discover -s tests -p test_execution.py
python scripts/generate_catalog_explorer.py --output /tmp/m3/index.html
node tests/catalog_explorer_browser.cjs /tmp/m3/index.html
```

The optional exact replay command, `python scripts/run_evaluations.py --check`,
is for an isolated checkout of the review revision at
`6da6531156a6dc0cc10466c5c687445e45a794c8`. It also requires the recorded
runtime and identical numerical output bytes. The current checkout uses the
[stable paths](stable-artifact-paths.md) for new local replay candidates.
The portable comparison requires the exact migrated input file checksums
before it compares the manifests and results with the original report.
The reviewed #241 run records Linux x86-64, CPython 3.12.3, NumPy 2.5.5,
PyYAML 6.0.3, jsonschema 4.26.0 and referencing 0.37.0. See the report's
`environment` field for the recorded worker settings. BLAS builds and CPU
instructions can affect the last digits even when these versions match.
Each candidate report records the runtime that actually executed it.

For Chromium setup see the [Explorer instructions](../explorer/README.md).
Open **Benchmark Explorer → M3 execution pilot**. Inspect EVAL-0122, EVAL-0005,
EVAL-0008 and EVAL-0012. A different build runtime shows a notice and retains
the reviewed scores. Changed inputs or an unverified artifact withhold scores
with distinct messages. Coverage includes reviewed evidence on a different
build runtime.

### Regenerate a candidate after a reviewed input change

Use the portable replay environment above. If the execution selection lock
has changed, first calculate and review a candidate lock in isolation.

```sh
PYTHONPATH=scripts python - <<'PYLOCK' > /tmp/m3-inputs.json
import json
from execution_plan import selection, source_files
print(json.dumps(source_files(selection()), indent=2, sort_keys=True))
PYLOCK
diff -u benchmarks/execution/inputs.json /tmp/m3-inputs.json
```

After reviewing the changed inputs and assumptions, copy the candidate lock
to `benchmarks/execution/inputs.json` in the review branch if needed. Generate a
candidate report and print both checksums for review.

```sh
python scripts/run_evaluations.py --output /tmp/m3-replay.json
PYTHONPATH=scripts python - <<'PYREPORT'
from hashlib import sha256
import json
from pathlib import Path
from execution_evidence import science_checksum
data = Path("/tmp/m3-replay.json").read_bytes()
print("REPORT_SHA", sha256(data).hexdigest())
print("SCIENCE_SHA", science_checksum(json.loads(data)))
PYREPORT
```

Review manifest and result changes, expected failures, and the public
projection before proposing a new publication pin. The
[pin module](../scripts/execution_evidence.py) records both checksums. The
reviewed #241 artifact is pinned at
[`6da6531156a6dc0cc10466c5c687445e45a794c8`](https://github.com/lewiscelllabs/bioprocess-sq/blob/6da6531156a6dc0cc10466c5c687445e45a794c8/benchmarks/execution/execution.json).
A runtime-only replay requires no lock or publication change. The runner
aborts on an invalid plan, broken independent reference, unexpected worker
failure or malformed answer before writing a candidate.

## What ran

Of 15 contexts on 12 SQIs, 12 answers met their numerical or categorical criteria.
One expected method abstention also met its test. One interval missed and one
answered prediction was rejected. All 15 contexts await separate qualification.

| SQI | Estimand and design | Observed result and interpretation |
| --- | --- | --- |
| 0001–0003 | Peak and two flagged endpoints on a complete six-day profile | All three exact. One run supplies no between-run uncertainty. |
| 0004 | OLS slope on 16 balanced runs | Recovered 0.4 to floating-point precision. Catalog objective is explanation. The tested statistic is an association. #32 deems the intervention claim unsuitable because assignment records are absent. |
| 0005 | Eight paired differences, then a separate noisy eight-lot sample | The legacy arithmetic matched. The paired percentile interval was 0.1660–0.1969 µM around 0.1811. It met the width bound and missed the generating bias. |
| 0008, 0009, 0013 | Training-only OLS with 20 runs and 10 held-out runs each | All three RMSEs below 3 × 10⁻¹⁵, beating persistence or the training mean. Removing the later predictor in 0008 produced method abstention. |
| 0010 | Rank lots by observed failure fraction with a lexical tie break | Exact category match. This is enrichment, with no causal RCA inference. |
| 0011 | Largest tested candidate satisfying all replicate constraints | Exact discrete match. No extrapolation or recommendation for operation. |
| 0012 | Difference of arm contrasts at two scales | Absolute discrepancy below 2 × 10⁻¹⁶ g/L against a separately computed balanced interaction. |
| 0122 | Ridge regression on early VCD and qP in 30 training clones, 10 held out | Test RMSE 0.863 versus 2.858 pg/cell/day for the training mean. Spearman 0.782. The separate high-precision context rejected the fit before scoring test labels. |

![Explorer showing the clone prediction, bootstrap interval and separate rejection](images/execution-screening.png)

**Paired-bias units.** The #203 correction aligned both reference entries with
the frozen SQI-0005 unit, uM. The historical unit mismatch remains in the
earlier evidence revision.

## Scientific critique and limitations

- Numerical tolerances on exact profiles, contrasts and linear forecasts check
  computational precision. The deterministic generator makes forecasting
  artificially easy. The censored-origin negative tests the response to a
  missing predictor. The generator uses run order in its construction, so a
  method exploiting identifiers could behave differently. A residual cannot
  prove non-identifiability. The reference assessment remains separate.
- The [two smoke fixtures](../scripts/evaluation_fixtures.py) use independent
  random streams. Lot scatter uses seed 33. Resample intact pairs 4,096 times
  with seed 5005. The prespecified full-width cap excludes uninformatively
  wide intervals. A miss in eight pairs measures one realization. Assess
  calibration over many independent samples before using this as a reliability
  criterion. The missed interval and width rule were retained.
- Clone labels use seed 122 and a whole-clone split sampled with seed 42.
  Standardization uses training data only. The fixed unit penalty requires no
  tuning or inner model selection. Standardized coefficients for VCD and qP
  were 0.539 and 4.322 pg/cell/day per training SD. They describe the fit.
  The primary criterion requires improvement over a training constant and
  Spearman ≥0.7 per EVAL-0122. Rank both vectors using midranks at 12
  decimal places to preserve ties across BLAS implementations. Compute
  RMSE on unrounded predictions. Constant ranks yield an undefined correlation. The two precision gates bracket the simulated
  noise scale. Training RMSE 0.520 clears the coarse gate and exceeds the
  stricter one. Rejection cannot satisfy a negative intended to test abstention.
- Prediction uncertainty uses 4,096 paired prediction–label resamples of whole
  test units, seed 3301, conditional on a fixed fit. For 0122 the 95% percentile
  interval is 0.616–1.084 and bootstrap SD is 0.121 pg/cell/day. Ten test
  units give fragile rank estimates. Neither training-set variability nor
  variation across mechanisms is measured. For the deterministic forecasts,
  variation at machine precision has no scientific interpretation.
- The [independent reference](../scripts/transfer_reference.py) uses signed
  Decimal accumulation on raw rows, checked against the frozen value before
  method execution. The analyst computes nested floating-point means. Both
  paths share an author and specification. A shared sign error remains possible.
  The transfer result is conditional on balance and paired arm definitions.
- No causal intervention, molecular, RCA attribution, state-estimation or
  external-validation claim follows. #204/#203 own the linked intervention
  and RCA designs. Require assignment, exchangeability and positivity evidence
  before enabling causal estimation. #199 owns corpus qualification. #211
  consumes #210's freeze for the larger run. These pilots cannot size that run.

## Coverage and migration

[Coverage CSV](../benchmarks/execution/coverage.csv) counts distinct pinned
questions and instances by catalog objective, domain and dataset type. The
eight engine objectives and catalog strata differ for SQI-0004. Domains overlap.
A question can have both executed and outstanding instances. The portfolio
row counts an SQ covered if any child qualifies for that column.

| Evidence | Distinct SQs / 221 | Distinct SQIs / 286 |
| --- | ---: | ---: |
| Legacy fixtures | 25 | 25 |
| Versioned runner pilot | 12 | 12 |
| Union of executions | 26 | 26 |
| No execution or materialized scoring reference in either set | 195 | 260 |
| At least one current legacy #32 scoped or limited assessment | 23 | 23 |
| No such scoped assessment | 198 | 263 |

The catalog still contains 25 executed and 261 planned records. Eleven pilot
SQIs reuse legacy fixtures. EVAL-0122 has separate execution evidence while
its catalog plan remains unchanged. The two additional CSVs are small test
inputs outside the legacy browsing manifest. The coverage script counts a
legacy reference only with verified execution and a recorded answer. A pilot
requires a reference under 0.3.0. A reference count says nothing about
independence, correctness or identifiability. Each is separately recorded
with assumptions, evidence and uncertainty. The scoped column joins existing
[#32 assessments](benchmark-qualification.md) by current legacy dataset and
instance. No qualification transfers to a new context, even on a shared SQI.

Keep the reciprocal SQI ↔ EVAL link as the default plan. Bind additional
datasets, splits and precision requirements as distinct contexts under it.
The repeat uses of 0005, 0008 and 0122 demonstrate all three. A change to
scientific meaning still requires catalog governance. A future one-to-many
catalog migration would need an explicit default, reciprocal validation,
stable fragments and a review of historical packet resolution.

## Execution and disclosure boundaries

1. Validate both pairs of 0.3.0 documents and their combined links. The
   [selection lock](../benchmarks/execution/inputs.json) pins data, references,
   templates and fixture reconstruction before fitting. The runner reconstructs
   both small inputs in memory, checks disjoint complete partitions, and
   enforces sampled and available times against declared origins. The forecast
   clocks assume immediate reporting on the legacy wide tables. Clone times
   denote screening and harvest stages. An assay delay requires a new clock.
2. Each invocation starts a fresh isolated-mode interpreter with a temporary
   working directory, a minimal environment, closed extra descriptors and a
   timeout. JSON carries only a built-in method selector and #221's projected
   bundle. There is no dynamic import from bindings. **External methods are
   disabled.** The interpreter still has host filesystem and network privileges.
   Before any third-party execution require a separate, tested sandbox with
   no network, no credentials, no repository or scorer mounts, read-only
   runtime, bounded resources and output, and an independent leakage test.
   A subprocess alone provides no adversarial isolation.
3. Each manifest fingerprints its SQI, evaluation, binding, template, dataset,
   reference, source code and runtime. The evidence digest also binds the
   result. Review status is excluded from SQI identity. The scientific
   checksum covers the full-precision inputs, manifests and results, excluding
   the runtime stamp and its derived fingerprints. The exact artifact
   checksum protects the archived bytes, including all provenance.
4. The Explorer verifies both report checksums and current input hashes before
   projecting selected aggregates. The publication pin authorizes only the
   reviewed report. Raw runner records, predictions, labels, split
   membership, thresholds and private evidence stay out of the projection.
   The legacy public fixtures retain their pre-existing answers.
5. For V2, prespecify an authorized orthogonal assay, controlled outcome,
   held-out observation or blinded adjudication with uncertainty and ambiguity
   handling. Extend the reference vocabulary before adding unsupported kinds.
   A dataset without appropriate independent truth stays analysis-only,
   ineligible for an oracle pass. Real data remain with #31.
