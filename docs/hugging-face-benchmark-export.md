# Hugging Face benchmark export design

This proposal prepares [#245](https://github.com/lewiscelllabs/bioprocess-sq/issues/245). [#210](https://github.com/lewiscelllabs/bioprocess-sq/issues/210) owns the single authoritative corpus freeze. [#199](https://github.com/lewiscelllabs/bioprocess-sq/issues/199) supplies qualification decisions. [#211](https://github.com/lewiscelllabs/bioprocess-sq/issues/211) reconciles execution and qualification in the accepted M3.2 handoff. Build the distribution from those exact inputs. Public release is independent of M4 entry and requires the accepted handoff, [#14 clearance](https://github.com/lewiscelllabs/bioprocess-sq/issues/14), and explicit maintainer approval of the exact package, dataset repository, license, and visibility.

## Lean V1 local workflow

The [maintainer-approved #245 scope](https://github.com/lewiscelllabs/bioprocess-sq/issues/245)
uses a credential-free local candidate and a future maintainer-run release.
The integrated #210 corpus is the release anchor. A separate analytical
fixture configuration and automated Actions upload are deferred. The original
design below records the intended distribution and review controls. Its
illustrative Parquet configs and deployment environment are future options.

1. Regenerate the frozen corpus using the [#210 procedure](corpus-assembly.md#independent-handoff-for-199-and-211)
   or use an existing local copy. Keep the operator bundle in private scratch.
2. Run the following commands from this repository checkout. The output parent
   must exist. The export takes a fresh output path outside the input bundle.
   Dry-run uses temporary local staging and writes only the review manifest to stdout.
3. Review the manifest and card alongside [#14](https://github.com/lewiscelllabs/bioprocess-sq/issues/14).
   The candidate awaits authorization of the exact package, destination, license
   and visibility before any upload. An authorized release will need a remote
   reload and checksum, access and viewer verification at the recorded Hub SHA.

```sh
umask 077
python scripts/export_v1_benchmark.py dry-run /private/v1-bundle > /private/v1-review.json
python scripts/export_v1_benchmark.py export /private/v1-bundle /private/v1-candidate
python scripts/export_v1_benchmark.py validate /private/v1-candidate
cmp /private/v1-review.json /private/v1-candidate/manifests/release.json
(cd /private/v1-candidate && sha256sum -c SHA256SUMS)
```

The command verifies all 25 portable entries and exports exactly the 24
analyst payloads as canonical JSON/JSONL under `data/`. The public Explorer
aggregate participates in source verification and remains outside the package.
The portable content hashes pin the complete canonical bytes, including every
field and record. Recompression differences in the local bundle do not affect
the candidate.

The generated allowlist adds only the [dataset card](hugging-face-dataset-card.md),
the pinned dictionary, seven scoped baseline task records and a status-only
evidence projection. Task records include the permitted run IDs, feature IDs
and cutoff where applicable. All seven bindings have no assigned split.
The package has no raw alternate views, per-unit outcomes from the scorer,
reference values, runner configuration or partition files. Alternate
execution and control statuses are preserved in the evidence projection.

`manifests/release.json` identifies the accepted Git inputs, the exporter byte
digest, and each payload's role, size and SHA-256. `SHA256SUMS` additionally
covers the release manifest itself. Keep the candidate manifest digest and exact
exporter Git commit with the authorization record. Validation checks package
contents against the original source pins and regenerated metadata. It rejects
changed, missing, extra and symlinked payloads even if the local checksum file
has been changed to match. This validation is local and uses no Hub services.

## Dataset organization

Propose one Hub dataset repository for the approved analyst-facing release. The following paths and config names illustrate the layout. Final inventory and formats follow the accepted handoff and rights decision.

| Path | Contents |
| --- | --- |
| `README.md` and approved notices | Dataset card and applicable dataset, software, and third-party terms as authorized. |
| `data/tables/<table>/` | Typed, sharded Parquet for cleared linked entities and observations. Preserve study, cohort, arm, run, sample, aliquot and assay keys where present, plus measurement units and missingness semantics. Use an explicit card config and an enumerated shard list for each table selected for browsing. |
| `data/modalities/<modality>/` | Cleared matrix blocks in the selected corpus format, with ordered assay and feature axes, shapes, dtype, units, and aligned observation state and detection-limit data where applicable. Document the matching reader. Keep matrix assets outside tabular viewer configs. |
| `manifests/tasks.jsonl` and `manifests/splits/` | Public projections keyed by SQI, EVAL and context, with approved dataset/cohort/view IDs, input paths, split IDs, permitted partition membership, group and time rules, and output shape. Multiple contexts retain their own records. |
| `manifests/coverage.json` | Reconciled catalog denominator and design coverage, generated and eligible cases, evaluated cases, and gaps. Report distinct SQ/SQI counts separately from EVAL/context counts. |
| `evidence/` | Approved qualification and execution summaries, with separate states for structural validity, execution, pass/fail, scientific qualification and human approval. Preserve provisional, failed, unsupported, planned, and missing/stale evidence distinctions where applicable. |
| `schemas/` and `manifests/release.json` | Public schemas and dictionary, versions, approved provenance pins, exact file inventory, byte lengths and SHA-256 checksums, and logical row counts or matrix shapes where applicable. Record the release manifest's own digest outside it. |

Use Hub configs to browse individual approved tables. An `observations` config can expose a `data` split as a storage grouping. The task and split manifests define benchmark partitions. The evaluator must apply the pinned task-specific analyst view, group membership and observation cutoffs, including both sampling and availability time. Keep availability variants keyed to the same base studies. A public base table or a second view must pass the same cross-artifact disclosure review as the first view. If combining downloadable files reveals a withheld value or bypasses a task’s allowed inputs, omit the conflicting files from that distribution or release only the approved projection. Report any wider access through archived sources in the card.

## Dataset card and loading examples

1. **Overview and intended use.** Describe the shared synthetic studies, intended benchmark and methods research, exact release scope, and limits on interpreting simulated results as experimental evidence. Explain the role of the companion paper and independent MIAYBE/TERROIR studies.
2. **Data and provenance.** Describe study families, generation assumptions versus calibration evidence, modalities, units, missingness and timing, IDs and joins, ordered matrix axes, supported readers, and the approved provenance and checksum records.
3. **Tasks and evidence.** Describe the pinned V1 denominator, how to select an SQI/EVAL/context and apply its split, how to prepare predictions for the pinned scoring interface, and where cleared scoring or verification instructions live. Report eligibility, execution, qualification, gaps, and reference correctness, computational independence and estimand identifiability separately. Describe deliberately non-identifiable cases at a level that preserves answer isolation.
4. **Disclosure and limitations.** Describe known historical disclosures, publicly reconstructible truth through generator/source access, and the resulting evaluation threat model. Avoid claims of a secret held-out challenge. Describe any independently authorized scoring artifact and access model. Record deferred human SME adjudication and real experimental validation.
5. **Versions, citation and rights.** Link the exact GitHub evidence and Hub revisions, companion manuscript when available, citation information, release notes, authorized license and notices. Populate the Hub license metadata only after clearance.

Illustrative card front matter for a reviewed Parquet config. List each approved shard explicitly.

```yaml
---
configs:
  - config_name: observations
    data_files:
      - split: data
        path: data/tables/observations/part-00000.parquet
---
```

Illustrative Python example for an authorized snapshot. The table sample is for inspection. Task execution selects the input views and partitions declared by its manifest before joining observations or reading modality blocks.

```python
import json

from datasets import load_dataset
from huggingface_hub import hf_hub_download

repo = "<approved-org>/<approved-dataset>"
revision = "<full-hub-commit-sha>"

observations = load_dataset(
    repo, "observations", split="data", revision=revision, streaming=True
)
print(next(iter(observations)))

task_path = hf_hub_download(
    repo_id=repo,
    repo_type="dataset",
    filename="manifests/tasks.jsonl",
    revision=revision,
)
with open(task_path, encoding="utf-8") as task_file:
    tasks = [json.loads(line) for line in task_file if line.strip()]
```

For linked data, extend the final example with one accepted context, its actual join columns and split, and a matrix read where that context uses one. Reuse the pinned evaluators. When scoring references are restricted, show the public prediction format and approved verification options and explain the limits of independent scoring. [Hub dataset configuration](https://huggingface.co/docs/hub/datasets-manual-configuration) · [Datasets loading](https://huggingface.co/docs/datasets/loading) · [Hub downloads](https://huggingface.co/docs/huggingface_hub/guides/download)

## Publication allowlist and revisioning

- Default deny at both the file and field levels. Build from explicit output paths, reviewed schemas and allowed columns, approved record scope, and approved free-text fields. Stage into an empty directory and reject unexpected files, link traversal, symlinks and unknown fields. Review Parquet schema and metadata, matrix axes and attributes, identifiers, nested payloads and embedded links. Compare the final package with the approval manifest by exact path, size and SHA-256.
- Exclude scorer answers, latent truth, hidden targets and future observations disallowed by the task, scorer configuration and raw reference bindings, restricted derivation evidence, private intake/reviewer data, collaborator files and logs. The authoritative freeze and full execution/reference manifests may carry restricted locations or details. Publish approved projections and a source pin if safe to disclose. Reuse the existing exposure model in the [evaluation contract](evaluation-contract.md) and [Explorer compatibility guide](explorer-compatibility.md). Apply it to the entire downloadable snapshot, including card, previews and generated metadata. Viewer configuration controls presentation. All files in a public repository must pass review regardless of viewer settings.
- Preserve stable semantic paths and persistent IDs. The export manifest records the corpus freeze digest, accepted #211 handoff and #199 evidence pins, catalog/contract and release versions, source Git commits and writer versions as cleared. Record the actual full Hub commit SHA in the GitHub release record after verification, along with the release manifest digest and Hub URL. Keep prior immutable pins available and document corrections in a new revision. Any human-readable release tag requires explicit approval and a recorded mapping to its immutable commit.
- If any reference or scoring bundle is separately authorized, use a separate access-controlled location and review its scope independently. Test for reconstruction from other public tables, variants, splits, prior revisions, public links, and retained viewer assets before exposing a target-bearing task.

## Proposed maintainer-triggered workflow

1. **Prepare offline.** Read the pinned freeze and accepted handoff, build the redistribution projection, and emit a dry-run inventory with paths, sizes, hashes, source pins and destination. Validate the public schema, joins, matrix axes, split constraints, approved exposure, and coverage reconciliation. Test negative cases such as unexpected files/columns, answer leaks across views, and a stale or mismatched manifest. Run with no credentials or upload calls. Use cleared smoke fixtures during implementation and the accepted export for release review. Keep full inputs out of public Actions artifacts and logs.
2. **Approve exact bytes.** Record the rights decision and maintainer authorization against the exact manifest digest, approved destination, license and visibility. Future upload uses `workflow_dispatch` from protected default-branch code and a dedicated protected environment with required review, self-review prevention, and bypass disabled where supported. The dispatch identifies the reviewed release record and digest. Restrict the runnable ref and validate authorization of the maintainer and referenced release record before using the secret. An ordinary push, pull request, or issue comment cannot trigger upload. Grant the GitHub job only the access it needs. Pin actions and dependencies. Use a repository-scoped fine-grained Hugging Face write token exposed only to the approved upload step.
3. **Upload the exact inventory.** Bind upload to the preflight digest and recheck the staged files, destination and visibility. Serialize runs per target. Use explicit Hub commit operations against the expected remote parent. Stop on a changed parent or unexpected candidate tree. Prefer a cleared private staging repository before any public visibility change, if authorized. Review the whole candidate tree, including inherited files, and any history/refs or derived viewer assets that would become accessible. Abort on divergence or partial staging and retain the prior verified revision. Retry only after confirming the remote state and the same approved bytes.
4. **Verify the result.** Download the committed inventory by immutable Hub SHA, compare byte hashes, confirm card/license and access settings, and exercise a linked load, task/split lookup, modality read and representative result reproduction where permitted. Inspect the viewer for disclosure. Record verification results and the immutable URL in GitHub and #99. If a check fails, stop further publication and follow the maintainer’s incident procedure. A later commit does not retract previously accessible bytes.

[GitHub manual workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) · [Protected environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [Hub commit API](https://huggingface.co/docs/huggingface_hub/package_reference/hf_api#huggingface_hub.HfApi.create_commit) · [Hub access tokens](https://huggingface.co/docs/hub/security-tokens)

## Export requirements for #210

| Retain in the #210 freeze or an existing companion contract | Used by the distributor |
| --- | --- |
| Stable file inventory with role/view, deterministic paths, checksums, byte sizes, rows or shapes, writer/schema versions, and reproducibility pins. | Builds and verifies a release projection from the single accepted freeze. |
| Readable linked tables and modality blocks with explicit IDs, join grain, ordered axes, units, state/limit semantics and declared formats. | Reads an individual study and checks joins and matrix round-trips without materializing the full corpus. Follow the #201 storage and shard budget confirmed by #210. |
| Declared analyst versus oracle boundaries, task/context-to-input and split linkage, sampling/availability rules, and versioned view identities over shared studies. | Selects exact inputs without unpacking oracle data or duplicating underlying studies unnecessarily. Keep full runner bindings, restricted paths and derivation records in their controlled zones. |
| Coverage and provenance needed by #199/#211, including the pinned catalog denominator and generated/unsupported context status. | Reconciles the release inventory against accepted qualification and execution, with no change to coverage denominators or scientific claims. |

The #210 delivery can reuse existing manifests and schemas for every item above. #211 supplies the accepted evidence states and freezes the handoff. #245 owns Hub packaging, card presentation, publication approval records and upload verification. The dataset name, license, visibility, final shard/config inventory and any separately distributed scoring materials remain pending.
