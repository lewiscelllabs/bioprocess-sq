# V1 synthetic mammalian-cell bioprocess benchmark

Local dataset candidate for maintainer review. Cite the pinned GitHub sources and the digest of `manifests/release.json` for this candidate. Record the immutable Hub revision and any authorized licensing and citation metadata at release.

## Scope and scientific evidence

The integrated corpus contains seven linked synthetic studies and 1,276 simulated vessels. It supports methods research, including the independent scientific-question-driven MIAYBE and TERROIR analyses in the [companion manuscript](https://github.com/lewiscelllabs/bioprocess-sq/blob/e5c0215badf3dc97e8a558254ae1ee205318cfcd/papers/companion-manuscript.md). It includes culture trajectories, media and feeding, lineage, linked RNA/protein/metabolite blocks, product quality, and transfer observations. The simulator combines documented assumptions and literature-informed design choices. These synthetic records do not establish empirical performance, validated biological calibration, experimental transferability, or minimum reporting requirements.

The [#210 corpus freeze](https://github.com/lewiscelllabs/bioprocess-sq/blob/1f30786268616947a6d8056e4255ae6f5c421eaa/benchmarks/synthetic/assembly/freeze-receipt.json) accounts for 221 canonical scientific questions and 286 SQI/EVAL pairs. Seven pairs have generated and executed contexts, 276 remain pending, and three are unsupported by design. The [#199 qualification](https://github.com/lewiscelllabs/bioprocess-sq/blob/d26dd441710a11b300e2da7f372854d15584b620/benchmarks/synthetic/assembly/qualification-summary.json) and [#211 execution](https://github.com/lewiscelllabs/bioprocess-sq/blob/2124910db2261cd7464c3a0b7471689a4ce1c824/docs/frozen-v1-execution.md) distinguish the following evidence tiers.

| Scope | Evidence |
| --- | --- |
| Four advisory eligible core contexts | Each matched the recorded endpoint or trajectory summary on all 12 vessels under the frozen synthetic starvation design. This supports finite observed characterization. |
| Three advisory limited contexts | Media interaction is a blocked whole-formulation comparison without a frozen practical margin. Lineage count routes share model probabilities. Aggregate attribution uses matched synthetic aliquots with a shared sample model. |
| Alternate views and controls | Eight applicable alternate executions retained required evidence. Thirteen combinations were inapplicable. Bulk-only lineage and delayed-only handling controls returned insufficient evidence. The alternate views are summarized as evidence. The candidate exports one baseline. |

The maintainer [accepted the scoped methodology and evidence](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178). Human subject-matter adjudication and representative real-data validation are deferred. The aggregate preserves reference correctness, computational independence, and estimand identifiability as separate judgments. A computational match does not certify any of those properties. Later versions may address the pending portfolio, broader designs and representative experimental validation. This candidate makes no claim about those outcomes.

## Files, joins, and availability

The export retains the freeze's canonical typed JSON Lines and JSON, stored uncompressed so that bytes are independent of local gzip encoding. Each table shard is under `data/tables/<table>/`. The dictionary at `schemas/dictionary.yaml` describes row grains, field types, and joins. For scalar data, join measurements to assays, assays to aliquots, aliquots to samples, and samples to runs. Features provide measurement units and representations. Study clocks are hours relative to inoculation. `sampled_at` is on the sample and `available_at` is on the assay. Enforce both clocks for prospective access and any task cutoff. Treat null, censored, missing, invalid, and observed-zero values according to the recorded `state` and `limit`.

The rows in `data/modalities/<modality>/<block>/part-*.jsonl` follow the ordered assay IDs in `axes.json`. Each row's cells follow the ordered features in the same file, preserving values, states and detection limits. RNA offsets in `data/metadata/rna-offsets.json` join by RNA assay ID.

## Loading a linked context locally

Run the example from the candidate directory using the Python standard library. The files form a browsable corpus. For context-specific replay, construct the restricted input before handing data to an evaluated method. Keep supplementary joins confined to the groups and observations permitted by that context.

```python
import json
from pathlib import Path

root = Path(".")

def records(path):
    with path.open(encoding="utf-8") as stream:
        yield from map(json.loads, stream)

def table(name):
    return {
        row["id"]: row
        for path in sorted((root / "data/tables" / name).glob("part-*.jsonl"))
        for row in records(path)
    }

tasks = records(root / "manifests/tasks.jsonl")
task = next(row for row in tasks if row["sqi"] == "SQI-0002")
runs = set(task["runs"])
assays, aliquots, samples = (table(name) for name in ("assays", "aliquots", "samples"))
features = table("features")
observations = []
for measurement in table("measurements").values():
    if measurement["feature"] not in task["features"]:
        continue
    assay = assays[measurement["assay"]]
    sample = samples[aliquots[assay["aliquot"]]["sample"]]
    if sample["run"] not in runs:
        continue
    cutoff = task["cutoff_hours"]
    if cutoff is not None and max(sample["sampled_at"], assay["available_at"]) > cutoff:
        continue
    observations.append({
        "run": sample["run"],
        "sampled_at": sample["sampled_at"],
        "available_at": assay["available_at"],
        "unit": features[measurement["feature"]]["unit"],
        **{key: measurement[key] for key in ("value", "state", "limit")},
    })
assert observations
```

For a matrix read, the axis order is explicit.

```python
rna = root / "data/modalities/rna/omics-rna"
axes = json.loads((rna / "axes.json").read_text(encoding="utf-8"))
first = next(records(rna / "part-00000.jsonl"))
assert first["assay"] == axes["assay_ids"][0]
assert len(first["cells"]) == len(axes["features"]) == axes["shape"][1]
assert first["assay"] in table("assays")
```

After an authorized release, the same manifest and individual data files can be read at the exact recorded Hub commit. Use explicit filenames and validate downloaded bytes before loading. For example, retrieve the manifest with `hf_hub_download(repo_id=repo, repo_type="dataset", filename="manifests/release.json", revision=full_hub_commit)`. The revision and repository name will be assigned only at authorized release.

## Evaluation boundary and known disclosures

The task manifest covers the seven frozen baseline contexts. The bindings assign no train/test partitions. Cohort diagnostics, including source-partition comparisons, do not create a scored holdout. The package has no raw runner binding, private split assignments, oracle data, sealed targets, derivation register, per-unit scoring report, or reference values. Its evidence projection includes contextual statuses without numerical reference metrics, diagnostic free text, or hashes of individual answers. Public links describe a reproducible scientific method. For operator-side scoring with authorized access, follow the pinned [#211 procedure](https://github.com/lewiscelllabs/bioprocess-sq/blob/2124910db2261cd7464c3a0b7471689a4ce1c824/docs/frozen-v1-execution.md#reproduce-and-inspect). No separate scoring bundle is covered by this candidate.

The baseline is suitable for observed-data inspection and methods reproduction, not a secret challenge. Some endpoints are computable from released observations, and the source and historical artifacts may reveal synthetic truth or proxies. [Historical Explorer audits](https://github.com/lewiscelllabs/bioprocess-sq/blob/f0b277fb2224ad7082e83deb0730fbf74efa598f/docs/design-review/verification.md#historical-checks-by-revision) document disclosed held-out rows and aggregate cues in earlier fixtures. Historical views and their public source remain relevant to the threat model. The baseline package carries no target-bearing tasks for the intentionally sealed confirmation, omics-harvest or transfer observations.
