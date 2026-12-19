<img width="1672" height="941" alt="image" src="https://github.com/user-attachments/assets/ea805c58-fd67-4e64-b984-8d39125d3843" />

# Bioprocess SQ — scientific-question-driven reporting and data models

Developed by Lewis CellLabs at the University of Georgia, Athens.

**[Open the interactive Explorer](https://lewiscelllabs.github.io/bioprocess-sq/)** ·
**[Try MIAYBE](https://lewiscelllabs.github.io/bioprocess-sq/#miaybe-capture)** ·
**[Benchmark progress](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark)** ·
**[Documentation index](docs/README.md)**

What information is necessary to answer a scientific question? This repository
develops a generalizable methodology for deriving a minimum information
specification (MIS) and common data model (CDM) from scientific questions,
rather than from an existing reporting form. Mammalian cell bioprocessing
is the V1 worked application. The independent catalog separates objectives,
domains, reusable patterns (SQP), canonical questions (SQ), concrete instances
(SQI) and evaluation plans (EVAL).

**MIAYBE** is the provisional minimum information specification for reporting
and acquisition; **TERROIR** is the provisional canonical data model for
representing and querying those observations and their context. The scientific
contribution is the evidence-driven progression from questions through
answerability, alternative information routes and ablation to conditional
reporting and representational requirements.

```mermaid
flowchart LR
  A[Scientific questions] --> B[Instances and evaluation]
  B --> C[Synthetic reference evidence and ablation]
  C --> D[MIAYBE reporting and acquisition]
  C --> E[TERROIR representation]
  D --> F[Qualified scientific reuse]
  E --> F
```

<!-- BEGIN GENERATED CATALOG SUMMARY -->
## Current catalog and V1 evidence

**Live catalog:** `0.4.0-review` (schema `0.4.0`; `human-review-pending`). 221 canonical SQs (203 core-upstream, 18 extension), 286 SQIs, 286 evaluation plans, 52 patterns, 10 objectives and 22 domains. Evaluation status: 25 executed-synthetic, 261 planned. See the [catalog summary](catalog/README.md).

**Contracts:** independent requirements registry `0.1.0` (66 candidate roles); MIAYBE `1.0.0-provisional` (11 conditional roles, not mandatory manual fields); reporting interface `0.1.0-interface-review`; TERROIR `0.1.0-pilot`.

**Historical fixture execution:** 25/25 recorded passes in the [legacy results](benchmarks/results.json) and [characterization results](benchmarks/characterization_results.json). These are not MIAYBE-first matches.

**Accepted V1 reuse snapshot:** [assessment `0.1.0`](review/terroir/reuse-assessment.json), input commit [`8b98bfa`](https://github.com/lewiscelllabs/bioprocess-sq/commit/8b98bfab110e31e664c00c290953e72defa4cb25). Of 25 selected distinct SQIs, 14 independently matched and 11 justified abstentions; 261/286 snapshot SQIs were untested in this pathway. Demonstrated any-instance SQ coverage: 14/221; all-instance: 9/221. Biological view pairs: 12/12 matched (overlapping SQIs, not additional distinct answers).

**Conditional projection:** the 7-role candidate elbow projects 173/221 any-instance SQs, 158/221 all-instance SQs and 214/286 SQIs. Of the observed matches, 13/14 agree with the projection and 14/14 have observed satisfied role sets contained in the portfolio. This is not experimentally verified reduced-budget answerability or minimum reporting burden. Snapshot denominators do not change with catalog admissions.

<!-- END GENERATED CATALOG SUMMARY -->

## Explore and reproduce

- [Explorer guide](explorer/README.md): browse questions, benchmark evidence,
  scientific review and the guided Try MIAYBE synthetic walkthrough.
- [MIAYBE provisional specification](review/miaybe-proposal/provisional-specification.json)
  and [reporting interface](review/miaybe-proposal/reporting-interface.json)
  with [interpretation and limitations](docs/miaybe-provisional-specification.md).
- [TERROIR core contract](review/terroir/core-contract.json),
  [SQL schema and views](schemas/terroir/) and [adequacy assessment](docs/terroir-final-assessment.md).
- [Companion manuscript](papers/companion-manuscript.md),
  [supplement](papers/companion-supplement.md), [evidence ledger](papers/companion-evidence.tsv)
  and [reproduction checks](papers/VALIDATION.md).
- [Integrated scientific reuse and evidence pins](docs/scientific-reuse-handoff.md),
  [frozen corpus execution](docs/frozen-v1-execution.md) and [methodology](docs/methodology.md).

From a full checkout with Git history, using Python 3.12:

```sh
python -m pip install -r requirements.txt
python scripts/validate_catalog.py
python scripts/generate_catalog_summary.py --check
python -m unittest discover -s tests
python scripts/generate_catalog_explorer.py --lexical-only --output /tmp/explorer.html
```

Open the resulting HTML offline. Run the existing benchmarks in a disposable
checkout (they write results): `python scripts/run_benchmarks.py` and
`python scripts/run_characterization_benchmarks.py`. Controlled corpus reference
replay requires authorized access; see the [reproduction guide](docs/corpus-assembly.md).

### Export specifications locally

Use the [specification export guide](docs/specification-export.md) for the
allowlisted contracts, exact tag and full commit pin, checksums and restrictions.
In a clean checkout of an actual maintainer-authorized existing release tag:

```sh
make export-specs SPEC_TAG="$TAG" SPEC_BUILD_DIR="$HOME/bioprocess-contracts"
make verify-specs SPEC_TAG="$TAG" SPEC_BUILD_DIR="$HOME/bioprocess-contracts"
```

Set `TAG` to that tag; omit SPEC_TAG for a commit-pinned development preview.
Neither operation authorizes distribution.

## Repository map

| Path | Purpose |
| --- | --- |
| [catalog/](catalog/) | Authoritative question YAML and generated catalog summary |
| [schemas/](schemas/) | Machine-readable contracts |
| [review/](review/) | Scientific requirements, reporting/CDM specifications and review evidence |
| [benchmarks/](benchmarks/) and [synthetic/](synthetic/) | Synthetic fixtures, protocols and evidence |
| [explorer/](explorer/) | Interactive and offline Explorer |
| [scripts/](scripts/) and [tests/](tests/) | Generation, validation and reproducibility |
| [docs/](docs/) and [papers/](papers/) | Guides, manuscript and evidence |

## Limitations, contribution and release status

Structural conformance, synthetic answer recovery, human scientific approval
and experimental validation are distinct. Results do not establish universal
sufficiency, minimum cardinality, actual manual reporting effort, causal or
clinical validity, or generalizability to real data. Numerical fixture settings
are illustrative, not operating recommendations. See the [scientific roadmap](ROADMAP.md).

Use [CONTRIBUTING.md](CONTRIBUTING.md) and the [scientific admission guide](docs/question-admission.md)
to propose questions or review evidence. Cite the specific version and immutable
commit using [CITATION.cff](CITATION.cff); attribution, DOI and licensing decisions
remain with authorized maintainers. V1 names the scientific development cycle,
not a synchronized component version or approval of an official standard.
See the [V1 readiness checklist](docs/v1-release-readiness.md). Rights clearance
[#14](https://github.com/lewiscelllabs/bioprocess-sq/issues/14) and explicit
maintainer authorization govern external distribution; this repository's
preparation is not release authorization.
