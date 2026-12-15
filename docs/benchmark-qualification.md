# Scientific qualification of benchmark datasets

A qualification record applies to one **dataset revision × SQI revision ×
evaluation revision × intended scope**. Read the SQI and its estimand before
interpreting a record. An observed maximum in one vessel, a population mean,
an intervention effect and a forecast require different evidence even when
they use the same measurements.

## Review rubric

| Criterion | Evidence to inspect |
| --- | --- |
| Experimental design | Study population, eligibility, intervention or sampling scheme, controls, blocks and dates. Match the design to the objective. |
| Independent units | Smallest independently assigned or sampled unit and enclosing levels shared across units. Separate repeated samples, aliquots and technical replicates from independent runs, clones, campaigns or sites. |
| Statistical adequacy | Usable independent units by cell and split, loss to follow-up and missing outcomes. For inference, justify precision or power against an effect size and variance scenario. For forecasting, justify the number and diversity of evaluation groups. For a finite observed summary, state why statistical precision is inapplicable. |
| Target, context and contrast | Target variable, population, comparator, aggregation, time window and effect scale. Check subgroup and joint contrast support, and whether endpoints operationalize the target. |
| Units and assay validity | Units, conversions, measurement range and detection limits, assay performance, and comparability between instruments or batches. Record synthetic assumptions separately from assay evidence. |
| Controls and assignment | Document the control condition, assignment, blocking, adherence and intended contrast. For diagnostic tasks, inspect relevant negative and alternative-cause controls. |
| Timing and censoring | Use both sampling and result availability relative to the time origin. Check schedule completeness, interval or right censoring, and whether follow-up relates to the outcome. |
| Confounding | Identify common causes, collisions between arm and batch, and unsupported contexts. Explain which adjustments are admissible and test overlap where possible. An association or early deviation is insufficient to establish a cause. |
| Representativeness and shift | Describe the source and target populations, unit/time/site holdouts and effect modifiers. State which shifts the benchmark actually instantiates. |
| Leakage | Check partitions at the intended unit or enclosing level, feature lineage, temporal cutoffs, label/proxy exposure, and train-only fitting (including preprocessing and threshold selection). |
| Reference correctness | Verify that the reference estimates the stated quantity, including its direction, units, time window and uncertainty. An analytic argument, independent recomputation or documented reference assay can supply evidence. |
| Computational independence | Trace dependencies of the reference and evaluated method. Held-out observations or planted truth can support independence if scoring evidence is generated separately from the method's internals and kept outside its view. |
| Estimand identifiability | Show how the quantity can be recovered from permitted observations under stated assumptions, or document why two admissible mechanisms imply different answers despite the same observed law. Explicitly distinguish identifiability from precision. |

Each criterion records a status, evidence, assumptions and uncertainty.
Use `not_applicable` with a reason for genuinely irrelevant criteria,
`unknown` for missing evidence, and `not_supported` for a demonstrated gap.
`partially_supported` names what holds and what the gap limits. Review all three
reference properties independently. A planted answer can be correct and
computationally independent even when the scientific quantity is unidentifiable.

## Record and adjudication

Copy a matching record from [qualifications.yaml](../benchmarks/qualifications.yaml)
and follow [the schema](../schemas/qualification.schema.json). Good starting
points are `QUAL-0001-FIXTURE` for an observed summary, `QUAL-0008-FIXTURE` for
held-out scoring, and `QUAL-0099-CONFOUNDED` for an abstention control.
The dataset fingerprint hashes the observed asset bytes. SQI and EVAL
fingerprints hash the canonical serialized records while ignoring mutable SQI
catalog review status. `scientific_hash` in
[benchmark_qualification.py](../scripts/benchmark_qualification.py) specifies
the serialization. Retain the stable record ID and increment `revision` for
new evidence or adjudication of the same pairing and scope. Use a new ID for
a new dataset/SQI relationship or target scope. Keep historical records
inspectable by exact repository revision. A mismatch in the current
projection shows version identifiers with a stale evidence label.

1. The author states the target, eligible analyst observations and intended scope,
   pins the inputs, runs diagnostics and drafts the criterion-level assessment.
   Separate observations, generator assumptions, analytic verification and calibrated
   evidence. Use published experimental summaries with explicit cohort,
   assay, units and limitations when available. The current pilot supplies
   no published calibration distributions.
2. The critic attempts to falsify the assessment. Recompute or trace the
   reference and challenge assignment, grouping, precision, censoring and
   proxy/feature availability. Record dissent directly, even if it persists.
   LLM assessments are advisory. If a single model performs both roles,
   document that provenance and avoid claiming independent review.
3. A human adjudicator reviews the precise evidence and enters reviewer, date,
   decision, rationale and any disagreement or resolution. Document the scope
   actually approved and retain the limitations. Catalog admission uses
   [its own review process](catalog-review.md). Qualification adjudication
   does not use the catalog review form or trigger private intake.
4. Assessments start pending and may be qualified for the stated scope,
   qualified with limitations, or unsuitable. A diagnostic result never
   writes an assessment or changes human review. The checked-in examples
   are advisory. Human approval is pending for every pilot record.

Structure is checked by schema and input joins. Execution is verified by the
current runner and its sidecars. Scientific suitability comes from the scoped
rubric. The human decision is an independent adjudication record.

## Reproduce and inspect

```sh
python scripts/benchmark_qualification.py
python scripts/benchmark_qualification.py --summary
python scripts/generate_catalog_explorer.py --output /tmp/bioprocess-explorer/index.html
python -m unittest discover -s tests -p 'test_benchmark*.py'
```

The qualification script emits public-safe assessment records, version
fingerprints, observed diagnostic counts and declared constraint summaries.
Browse them under an SQI's evaluation in Benchmark Explorer or in scoped
Scientific Review evidence. The existing Benchmark Explorer plots show
row-level distributions and trajectories for CSV fixtures. Group sizes in
qualification diagnostics count distinct declared units, not sample rows.
The diagnostic policy can declare a minimum per arm, a required schedule,
allowed feature timing, disjoint partition grouping and justified numeric
bounds. Counts of missing required cells, unavailable features, overlapping
groups, sparse arms and arm pairs without a shared block are descriptive
signals. Version 1 treats blank fields as missing and assumes a single common
time origin within a case. No biological threshold is built in. The pilot's
percentage bound checks the measurement scale, and arm minima come from
the stated design. Intentional extremes can be valid stress cases.

The public projection reads only public fixture CSVs and the analyst FEED
stub. It excludes restricted records, oracle artifacts, per-unit split
membership and reviewer identities or deliberations. Mark narrative text and
provenance public only if already cleared for display. Maintain any private
adjudication outside the public repository. The generated review snapshot
tracks qualification evidence for drift and displays it read-only.

## Pilot results and gaps

| Example | Evidence and interpretation |
| --- | --- |
| SQI-0001 observed peak | Six sampled rows belong to one named run. The observed maximum is recoverable for that run. The fixture gives no between-run precision and original independent reference provenance is unknown. |
| SQI-0008 forecast | There are 20 train runs and 10 test runs, with no run overlap. Declared inputs are available by the modeled cutoff. The deterministic relation and assumed same-day availability limit this to testing synthetic forecast computation. |
| SQI-0004 zinc dose response | Execution recovers its planted slope and cells are balanced. The fixture lacks recorded assignment evidence for the randomized scientific claim, so the advisory assessment is unsuitable for that claim. |
| SQI-0012 cross-scale intervention | Four runs per cell support an arithmetic interaction. Whole-scale assignment and any independent scale-level replication need adjudication. |
| SQI-0099 FEED intervention | The stub provides two runs per arm. Both arms occur within each campaign. The case is unsuitable for the requested eight-runs-per-arm design. |
| SQI-0099 confounded FEED control | The negative control expects `insufficient_evidence`. It is suitable for testing abstention, with no executed score. |
| SQI-0217 phosphate forecast | The only candidate feature samples at day 3 and becomes available at day 4. The diagnostic detects use after the day-3 cutoff. Follow-up for depletion and its censoring is missing. |

### FEED examples

The observed endpoint rows in PR #212 exercise the linked-study adapter.
The split diagnostic treats each declared stub campaign as one partition.
The confounded variant uses the same observation topology as a design
illustration. Its correct answer follows from observational equivalence.
For a binary timing choice \(A\) and unobserved Bernoulli variable \(U\),
both designs set \(A=U\). In one design the illustrative outcome is
\(Y=A+\varepsilon\), in the other it is \(Y=U+\varepsilon\), with the same
independent error distribution. The observed joint distribution of \(A,Y\)
is identical, but setting \(A\) by intervention changes the mean only in the
first design. Therefore the confounded design class gives no unique causal
answer. This analytic example supplies an independent abstention reference.
It neither estimates a causal effect from the FEED rows nor executes an
evaluation.

### Coverage and decisions for follow-up

The pilot includes 29 pairings or scope variants covering **27/221 canonical
SQs and 27/286 SQIs** at catalog pin `95b6d11`. It includes the 25 existing
executed fixtures, one additional observed-summary pairing on a shared
profile, and three qualification cases on the shared stub. The shared
pairing has the same underlying observation bytes and adds no independent
experiment. Advisory assessments are five qualified for scope, twenty qualified
with limitations, three unsuitable and one pending. The coverage export counts distinct SQs and SQIs independently
by objective, domain and scope. Multi-domain and overlapping scopes cannot
be added together for a portfolio count. A covered pairing may be unsuitable
or pending. The remaining 194 SQs and 259 SQIs have no pilot record.

- **#49 / #203** will finalize how template bindings identify reference
  versions, how split policy is executed, and how access isolation and
  independent derivation evidence are verified. The three properties here
  match PR #212's names and status semantics.
- **#200** owns planned coverage and the catalog denominator. **#201 / #202**
  own corpus-local keys, linked cohorts, assignment, measurement lineage and
  calibration evidence. Replace the FEED adapter with their frozen interfaces
  during downstream integration.
- **#213** owns cross-workstream browser compatibility. The qualification
  projection is optional for historical builds, and its public fields are
  allowlisted. Preserving registry and reference links through future
  multi-context builds remains an integration check.
- **#199** applies the rubric to the frozen corpus. Resolve group-level
  precision targets, acceptable reference uncertainty, distribution-shift
  tests and presentational limits for larger artifacts there with human
  scientific review. This pilot uses small in-memory records and does not
  verify hidden-truth isolation in arbitrary runners or detect unknown
  proxies, unmeasured confounding, or mislabeled independent units.
- V2 experimental applications can use the same record and review structure.
  Real dataset acquisition, curation and experimental qualification belong
  to #31.

## Frozen V1 assessment (#199)

Use the existing [#210 handoff](corpus-assembly.md#reproduce-and-verify)
and [reviewed aggregate](../benchmarks/synthetic/assembly/qualification-summary.json).
The replay reads the controlled bundle locally. It verifies the public
portable manifest, then validates the exact private manifest and its
artifacts. It checks the coverage digest before reading the frozen context
inventory. Use a private output directory for the unchanged ledger, which
preserves every frozen SQ/SQI/EVAL key, design status, and gap reason.

```sh
umask 077
python3.13 scripts/verify_portable_corpus.py /path/to/bundle
python scripts/qualify_frozen_corpus.py /path/to/bundle --check \
  --ledger-output /private/output/coverage.json
```

The existing #210 replay passed 25/25 distributable checks under Linux
x86-64, Python 3.13.5 and zlib 1.3.1, and also under Python 3.12.16 with
zlib 1.4. Strict verification on the receipt runtime passed all 72
controlled-inventory payload checks. No new runs were produced for
qualification. The checked-in summary pins the generator, complete freeze,
portable inventory, original coverage ledger, catalog and advisory rubric.

| Frozen context | Advisory decision | Diagnostic evidence and scope |
| --- | --- | --- |
| SQI-0001 observed peak, SQI-0002 harvest titer, SQI-0003 harvest viability, SQI-0017 integrated VCD | Eligible for stated scope | All 12 vessel-level reductions agree for each context. The estimands concern the observed starved culture, with concentration, viability and elapsed-time unit conversion. Harvest titer releases at h126, six hours after the h120 sample. |
| SQI-0285 basal-by-feed interaction | Limited | Eight complete four-cell preparation blocks. The observed block contrast agrees with the staged observed reference. The noise-free reference shares the process model. The full bound cohort pools both design partitions. Practical-size or equivalence claims need a locked margin and reserved confirmation analysis. |
| SQI-0270 lineage composition | Limited | 432 vessels nest in 216 clone-passage combinations, 36 clones and nine founders. Count reconciliation and coverage by the controlled verification sample pass. Whole-founder groups are disjoint in the source partitions. Bulk dosage alone is unsuitable for identifying changes in composition. |
| SQI-0243 source versus handling | Limited | All 32 frozen investigation harvests contain matched prompt, delayed and protected readings. The independently simulated reads agree within their combined error bounds. Delayed aggregate alone is unsuitable for attributing origin. An earlier-campaign rubric and empirical adjudication remain outstanding. |

Two frozen alternate views apply to the four core populations. The
metabolite delay changes the release clock of 144 auxiliary readings, and
the glucose stress changes 72 auxiliary readings. The required endpoints,
sample and release clocks, and values are identical within each comparison.
The reduced omics view applies to a separate study with no bound context.
None of the three alternate views intersects the required evidence for the
media, lineage or handling bindings. The bulk-only and delayed-only
comparisons are existing negative controls. They exercise insufficiency and
do not register additional corpus views or evaluation bindings. Reuse the
existing #203 certificate tests for the other deliberate refusal cases.

The frozen denominator is **221 SQs / 286 SQI/EVAL pairs**. The 7 generated
contexts map to seven distinct SQs, with four eligible and three limited.
The remaining 276 pending and three unsupported dispositions are imported
unchanged from the verified ledger. Pending pairs span 213 distinct SQs and
unsupported pairs span three. Canonical SQs can overlap across dispositions.
No additional assessment of those pairs was performed. The three #97
stakeholder sensitivities use all 221 SQ weights and report the range across
defined unknown-score fills. The older weighted SQI allocation covers 285
SQIs, so the report gives unweighted counts for all 286 pairs.

Inspect **Benchmark Explorer → V1 shared studies → Frozen V1 qualification**
and the corresponding SQI and EVAL panels. The Scientific Review packet uses
the same read-only evidence for the matching revision. The public projection
contains aggregate diagnostics and authorized advisory text. The exact
controlled manifest, keys, measurements, oracle values and private
partitions stay with the operator. Review the eligible harvest-titer case,
limited factorial and lineage cases, and both unsuitable negative controls.
Human scientific adjudication is pending. #211 owns execution and records
any provisional use at the final V1 handoff. #257 owns maintainer acceptance.
