# Benchmarks

Synthetic fixtures, documented expected outputs, reproducible evaluation procedures and results. Experimental datasets should be referenced with provenance and access conditions. Synthetic correctness does not establish real-world scientific validity.

## V1 shared-study design

The [V1 coverage design](../docs/shared-corpus-coverage.md) links each frozen
SQI and EVAL to its proposed study or design fixture, reference requirements
and limitations. Open **Shared-study coverage plan** in Benchmark Explorer
to inspect those assignments alongside the separate dataset evidence view.

## Reproducible small-fixture execution

See [the M3 execution guide](../docs/benchmark-execution.md) for the 0.3.0
contract consumer, locked smoke fixtures, scorer outcomes, uncertainty,
coverage and disclosure controls. Run `python scripts/run_evaluations.py --check`
for exact replay in the recorded environment. The original fixtures and
template pilot retain their own results and commands.

## Benchmark Explorer manifests and evidence

The optional dataset metadata in [datasets.yaml](datasets.yaml) describes this
explorer's distribution and display policy. Catalog YAML remains authoritative
for the SQI and evaluation plan, and CSV remains authoritative for observations.

Each version 1 entry declares a stable `id`, a `source_type` of `synthetic` or
`experimental`, and a `distribution` of `public` or `restricted`. Evaluation
`dataset_ref` may match the dataset ID or its repository-relative CSV `path`.
Multiple evaluations can reference the same dataset. Current runners continue
to use their existing paths. Mark each asset `public` only after approving both
the file and its manifest metadata for public distribution. Use an opaque ID
for a restricted dataset and keep sensitive metadata and rows outside the
repository. The explorer shows a redacted placeholder and does not read
restricted CSVs. The catalog itself must continue to contain only approved
scientific question text for the intended distribution.

Optional keys include `source_ref`, `access_conditions`, `generation_method`,
`seed`, `design`, `assumptions`, `reference_truth`, `limitations`, and
`qualification_status`. For a CSV, `unit_key` identifies independently assigned
or sampled units, `time_key` identifies observation time, and `group_keys`
identifies columns that define interventions, controls or splits. Declare
`variables` as a map from column names to optional `description`, `unit`, and
`role` values. Numeric columns with no separately declared design role can be
plotted descriptively. Declare a role such as `identifier` to exclude a numeric
column from plotting. Missing metadata is displayed as unknown.

For example, an approved experimental manifest could point to
`benchmarks/experimental/released.csv` with `source_type: experimental`,
`distribution: public`, `unit_key: vessel_id` and
`group_keys: [treatment, batch]`. A referenced file may be absent from the
checkout. The viewer shows the manifest without observations. The index keeps
the first 100 rows for offline inspection and plots, plus whole-file counts,
missingness and numeric ranges computed in a streaming pass. Unit and group
counts and schedules are displayed only when complete within the distinct
value cap. CSV paths must resolve within the repository.

Run `python scripts/run_benchmarks.py` and
`python scripts/run_characterization_benchmarks.py` to refresh the checked-in
results and evidence sidecars. A sidecar binds the batch to the result file,
runner, and evidence writer, and binds each row to its evaluation record, SQI
record and fixture bytes using SHA-256. Python and NumPy versions are recorded
for interpretation. Small numerical differences can occur across environments.
A missing or mismatched fingerprint leaves the result unverified in the explorer.
Human qualification is recorded independently of synthetic execution and
descriptive statistics.

### Scientific dashboard metadata

Public manifests can add `title`, `description`, `dataset_type`,
`families`, `featured_variable`, and `intended_use`. The historical legacy
datasets are `computational-fixture` records. See [the manifest](datasets.yaml) for current inventory. The other types are
`synthetic-simulation` and `experimental-dataset`. Families tag scientific
use cases drawn from the dataset design and linked SQIs. The first family
is the default browsing group, and any family can be selected as a filter.
Families and objectives describe different aspects of a dataset. An
untagged record appears under Unclassified.

A variable with role `reference-outcome` or `prediction` is labeled as
such on plots. Roles `latent-truth` and `hidden-oracle` omit the column
and its metadata from explorer data and summaries. Keep hidden truth
and restricted records in separate protected assets. Manifest
`qualification_status` remains a description of supplied review status.
The [scientific qualification rubric](../docs/benchmark-qualification.md) defines
versioned, scoped records and a reproducible diagnostic pilot for [#32](https://github.com/lewiscelllabs/bioprocess-sq/issues/32).

The generator computes whole-file counts, observed ranges, sample variance
and means using streaming updates. An additional pass counts observations
in eight equal-width bins across each numeric column's observed range (one
bin when constant), and counts values more than three sample standard
deviations from their mean as a descriptive screening statistic. No
biological thresholds or pooled cross-dataset statistics are applied.
These are row-level results. Repeated measures can contribute multiple
rows per run. Unit counts are reported separately, and summed unit counts
across files may include the same underlying run more than once.

The raw preview shows up to the first 100 rows. For larger longitudinal
files, trajectories retain up to 24 evenly spaced observations in file
order per series, across the first 12 series. Missing numeric values are
excluded from plotted points. Declare a unit key and sort each series by
time for representative downsampling. Schedules or group unit totals that
exceed the existing design cap are unknown. The completeness view reports
blank cells, absent columns, and undeclared units distinctly. It uses no
MIAYBE fields.

The dashboard joins dataset and evaluation records by their persistent
IDs and counts available datasets, questions and instances distinctly.
Multiple evaluation records can refer to one dataset. New execution
contexts can reuse this join by supplying separate evaluation IDs and
the same SQI ID. The current catalog's reciprocal link and current
runner interface are still required for generating execution evidence.
See [#33](https://github.com/lewiscelllabs/bioprocess-sq/issues/33) for multiple protocol and execution contexts,
[#30](https://github.com/lewiscelllabs/bioprocess-sq/issues/30) for richer simulations, and [#31](https://github.com/lewiscelllabs/bioprocess-sq/issues/31)
for experimental data acquisition.

## Evaluation contract

`evaluation/` holds the joint evaluation and reference contract for
[#49](https://github.com/lewiscelllabs/bioprocess-sq/issues/49) and
[#203](https://github.com/lewiscelllabs/bioprocess-sq/issues/203): reusable evaluation
templates with typed inputs, bindings that supply one evaluation context per SQI, and a
reference manifest recording reference correctness, computational independence and
estimand identifiability separately with evidence. `templates.yaml` is runner
configuration and `references.yaml` is oracle evidence; neither is an analyst input, and
neither is read by the Pages build. See
[the evaluation contract](../docs/evaluation-contract.md) for the zone model, the public
projection and the unresolved decisions, and run `python scripts/run_template_pilot.py`
for the pilot.

## Integrated design prototype

`synthetic/prototype/` holds the small integrated multimodal prototype for
[#204](https://github.com/lewiscelllabs/bioprocess-sq/issues/204), which also completes
the manual-checkpoint criterion of
[#203](https://github.com/lewiscelllabs/bioprocess-sq/issues/203). It carries a
randomized intervention cohort, an observational cohort used as a negative control, and
a MEDIA excursion for root-cause analysis, with analyst, oracle and plot views kept
separate. Regenerate it with `python scripts/generate_prototype.py` and check it with
`python scripts/validate_prototype.py`. See
[the prototype design note](../docs/prototype.md) for the walkthroughs, assumptions
and limitations, and [the acceptance matrix](../docs/acceptance-matrix-203-204.md) for
criterion-by-criterion status. Nothing in the prototype has been scientifically
accepted; maintainer design acceptance is outstanding.
