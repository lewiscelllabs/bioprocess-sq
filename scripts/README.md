# Scripts

Run from the repository root using the existing requirements. See the
[quick start](../README.md#explore-and-reproduce) and [documentation index](../docs/README.md).

- `validate_catalog.py`: structural and referential checks.
- `generate_catalog_summary.py`: refresh current catalog and accepted-evidence
  documentation and instance index; `--check` enforces freshness.
- `propose_question.py`: candidate retrieval and advisory review prompts; human adjudication remains required.
- `run_benchmarks.py` and `run_characterization_benchmarks.py`: historical fixture execution in an isolated checkout.
- `generate_catalog_explorer.py`: hosted/offline Explorer build.
- `export_specs.py`: exact revision contract export through the [Makefile](../docs/specification-export.md).
