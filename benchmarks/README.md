# Benchmarks

Synthetic fixtures, documented expected outputs, reproducible evaluation procedures and results. Experimental datasets should be referenced with provenance and access conditions. Synthetic correctness does not establish real-world scientific validity.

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
