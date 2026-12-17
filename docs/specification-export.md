# Scientific specification export — local consumption (#298)

This is a **pre-clearance contract bundle**, not an approved MIAYBE or TERROIR
standard, released dataset, licensed distribution, deployed service, or permission
to distribute. Institutional rights clearance (#14) and explicit maintainer
authorization remain necessary even for a tag-pinned build. V1 is a scientific
development cycle, not a synchronized version number for the independent contracts.

## Build and verify

Use a clean checkout with Git history and tags, Python 3.12, Make and the existing
`requirements.txt` dependencies. Choose an existing, maintainer-authorized release
tag; the exporter never creates a tag, fetches implicitly, falls back to main,
or publishes anything.

```sh
# Example only: substitute an actual existing release tag.
TAG=v1.0.0
SHARED_BUILD_DIR="$HOME/bioprocess-contracts"
git fetch --tags
git checkout --detach "refs/tags/$TAG"
python -m pip install -r requirements.txt
make export-specs SPEC_BUILD_DIR="$SHARED_BUILD_DIR" SPEC_TAG="$TAG"
make verify-specs SPEC_BUILD_DIR="$SHARED_BUILD_DIR" SPEC_TAG="$TAG"
# Independent checkouts can use exactly the same absolute shared directory.
cd "$SHARED_BUILD_DIR/$TAG"
sha256sum -c SHA256SUMS
```

`SPEC_BUILD_DIR` defaults to `$(CURDIR)/build/specs` (ignored by Git). Prefer an
absolute shared directory outside all source checkouts. Tags must be single safe
path components, e.g. `v1.0.0`; `dev-*` names are reserved. The exact tag's peeled
commit must equal HEAD, even for annotated tags. The full SHA is recorded alongside
the tag; pin **both** in consuming systems, not the tag alone. There is no mutable
latest alias. If no tag exists, use a commit-pinned development preview:

```sh
make export-specs SPEC_BUILD_DIR="$HOME/bioprocess-contracts"
make verify-specs SPEC_BUILD_DIR="$HOME/bioprocess-contracts"
# Output: $HOME/bioprocess-contracts/dev-<full HEAD SHA>/
```

The preview has `kind: development-preview` and a null release tag; a tagged
checkout without an explicit tag also creates only a preview. Neither is an external
release authorization. Both commands refuse dirty checkouts, including untracked
nonignored files; use a disposable checkout if needed. Build runs source validators
and writes a new immutable directory; repeating with identical inputs verifies and
reuses it. A moved tag, missing/tampered file or unexpected payload is rejected
rather than silently repaired. Keep old revisions separate; explicitly remove or
move a corrupt output before rebuilding. No generated output is checked in.

The README, manifest and checksum ledger have no build-time clock, host path or
mutable branch identity. The manifest lists independently versioned contracts,
each relative file and its SHA-256, source path, source SHA-256 and whether it is
an original or a restricted projection. `SHA256SUMS` additionally covers the
manifest itself. Offline checksums detect accidental alteration, not authenticity
by themselves; `make verify-specs` independently reproduces the expected exact
inventory and bytes from the pinned source checkout.

## Consume the contracts

The package retains repository-relative paths for copied originals. Use the
following entry points (source locations are in the manifest).

| Contract | Entry point / consumption |
| --- | --- |
| Current MIAYBE reporting roles | `review/miaybe-proposal/provisional-specification.json` and its definition schema. Eleven conditional effective-information roles, never eleven mandatory manual fields. |
| Reporting/acquisition | `reporting-interface.json` and its schema in the same directory. Use common/pathway gates and the **final** provisional element acceptance checks, not the historical role checks. `specification.json` and `semantic-profile.json` are pinned historical/logical inputs, not a competing current reporting specification. |
| Independent scientific requirements | `review/requirements/registry.json` and schema; retain the independent 66 roles and disjunctive alternative routes (OR of AND dependencies). |
| TERROIR | `review/terroir/core-contract.json` with `schemas/terroir/core.sql` then `views.sql` (DuckDB 1.4.3 local qualification); use `semantic-mapping.json` for provisional local semantic reads, not external ontology equivalence. |
| Mapping and queries | `review/terroir/analytical-bindings.yaml`, `corpus-binding.json`, `miaybe-portfolio-bindings.json` retain scoped mappings, grain, eligibility, query/view and method bindings. Referenced source/controlled records are **not** part of this bundle; no arbitrary query promise. |
| SQ/SQI/SQP/EVAL | `catalog/{objectives,domains,patterns,questions,instances}.yaml` with their original schemas, and `supporting.yaml`. Join canonical question, instance, pattern, and evaluation by persistent ID; consume `catalog/evaluations.public.json` as the answer-free protocol projection. It is **not** the complete source EVAL YAML and is not valid against the operator-only full evaluation schema. |
| Registered analysis | `benchmarks/evaluation/interface.public.json` and `benchmarks/execution/interface.public.json` expose versioned template and binding identities, typed analyst input declarations, output, metric, and status via the existing public projection. The legacy execution set is schema-checked only, not newly qualified against the joint reference contract. No reference records, runner inputs, scorer, split members or answer-bearing parameters. |
| Composition | `review/compositions/use-cases.json` provides the six advisory compositions and their scoped constituent links, not executable composite-answer claims. |
| Illustrative conformance | `review/miaybe-proposal/provisional-examples.json` (fictional claim dispositions) and `harmonization-examples.json` with the harmonization schema; `synthetic/miaybe-demo/{long,wide,source-mappings}.json` are the accepted two public layouts of the same SQI-0001 synthetic observed profile. See `docs/miaybe-demonstrator.md` for the versioned input/result envelope and reporting handshake; this is documentation of the original public example, not a controlled reference or an executable scorer. |

The original reporting and CDM artifacts retain their historical provenance pins
(including pins to evidence that is **not** distributed). These are citations,
not paths consumers should dereference or attempt to load. All shipped sources
are accounted for by the manifest; original evidence-dependent validators and
scorers remain in the authorized checkout. The exporter reuses source catalog,
MIAYBE evidence, evaluation-contract, TERROIR structural/semantic and integrated
portfolio integrity checks. The public projections do not redefine the catalog,
admission rules or evaluation protocols. The exact accepted M4 source revision
is a content allowlist boundary; changes to the enumerated scientific inputs
require review of the export policy/pin, not automatic inclusion of new data.

## Scope and disclosure

The accepted local #287 demonstration recovered 14 of 25 selected distinct
analytical-fixture SQIs and justified 11 abstentions. Four of the matched
SQIs also passed 12 frozen biological SQI/view pairs under the scoped simulator
conditions; these are not additional distinct SQIs, independent experiments,
or experimental validation. The full catalog contains 221 canonical SQs and
286 instances; the other 261 SQIs were not tested by this selected demonstration.
Projected coverage, reporting burden and the seven-role elbow are conditional,
not a verified minimum or measured collection burden. Mapping/representation
and candidate reporting checks are distinct from independent recovery. Unknown,
withheld, missing and unsupported states remain explicit. Untested external
ontology/links, general procedures, other routes, deployment and real-data
performance are not validated by this package.

The explicit file allowlist excludes controlled corpora (including all raw
frozen corpus shards), oracle/reference payloads, target/split data, score
reports, private reviews, legacy crosswalks, credentials and repository
implementation code. Public conformance inputs are limited to the accepted
illustrative examples and two historical SQI-0001 re-expressions, with no raw
reference payload. Even public historical fixture oracles and answer-bearing
criteria are removed from the EVAL projection. Validation and independent
scoring must occur in their authorized source environment; this bundle cannot
by itself reproduce the controlled independent reference comparisons. No
specific downstream service or repository is a dependency.
