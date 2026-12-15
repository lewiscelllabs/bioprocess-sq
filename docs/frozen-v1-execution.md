# Frozen V1 execution and evidence handoff

[#211](https://github.com/lewiscelllabs/bioprocess-sq/issues/211) ran the seven contexts in the [#210 corpus freeze](corpus-assembly.md). The [execution aggregate](../benchmarks/synthetic/execution/summary.json) pins the verified freeze, catalog, code, coverage ledger and exact [#199 advisory decisions](https://github.com/lewiscelllabs/bioprocess-sq/blob/9eeb5a8d094abd170de74890fe73d5c1f56541ad/benchmarks/synthetic/assembly/qualification-summary.json). Maintainer acceptance and human scientific review remain pending.

| Frozen context | Executed evidence | #199 advisory scope |
| --- | --- | --- |
| SQI-0001, SQI-0002, SQI-0003, SQI-0017 | Each of the four summaries matched on all 12 vessels within its existing tolerance. Harvest titer sampled at h120 was available at h126. | Eligible for the observed endpoints and daily trajectories of the synthetic starvation profile. |
| SQI-0285 | Eight preparation blocks gave an interaction of 0.01669 g/L, with a block-bootstrap 95% interval of 0.01084–0.02165 g/L. It contains the noise-free model reference. The four confirmation blocks gave 0.01476 g/L, with an interval of 0.00474–0.02300 g/L. | Limited synthetic whole-formulation comparison. The bound cohort pools the design partitions. The confirmation analysis has no frozen practical margin or equivalence decision. |
| SQI-0270 | Among 216 clone-passage pairs from nine founders, the mean absolute difference against the separate count draw was 0.01279 in fraction units. The synthetic model fraction fell inside 208 of 216 marginal Wilson intervals. Bulk dosage alone returned insufficient evidence. | Limited synthetic composition estimates. The count routes share model probabilities. The marginal intervals describe count sampling and leave between-founder uncertainty unestimated. |
| SQI-0243 | All 32 matched harvests agreed with the separate synthetic read. The complete cases comprised 16 handling and 16 mixed attributions. The delayed-only control returned insufficient evidence. | Limited synthetic aliquot comparison. Both routes share the sample model. Independent-campaign rubric validation and human adjudication remain pending. |

The 28 context/view rows comprise seven reference-complete executions, eight alternate executions and 13 inapplicable combinations. Both core alternate views changed auxiliary measurements. All four core tasks reran under each rule with identical required evidence. Reduced omics applies to a separate study. The two insufficiency controls reproduce existing restricted comparisons and add no contexts to the denominator.

Coverage remains **221 SQs and 286 SQI/EVAL pairs**, with seven tested, 276 pending and three unsupported by design. The four matched contexts represent 4/221 SQs and 4/286 pairs. The aggregate gives uniform and provisional balanced, scientific and commercial weights using the midpoint unknown-score fill. The source weights cover 285 SQIs and omit SQI-0286. The checksum-pinned #210 ledger preserves the full denominator and gap reasons.

## Reproduce and inspect

Follow the [#210 independent replay instructions](corpus-assembly.md#independent-handoff-for-199-and-211) on Python 3.12.16 / zlib 1.4. This replay independently verified all 25 portable payloads and all 72 inventory payloads before execution.

```sh
git fetch origin refs/pull/258/head
python scripts/verify_portable_corpus.py /path/to/bundle
umask 077
python scripts/run_v1_corpus.py /path/to/bundle --check \
  --controlled-output /private/output/v1-runner-results.json
python scripts/generate_catalog_explorer.py --lexical-only \
  --assembly-review /path/to/bundle/runner/explorer-summary.json \
  --output /tmp/v1-explorer.html
```

The replay reads #199 at the exact Git commit and verifies the decision artifact digest. The controlled output contains per-unit results and input/reference digests. Keep it outside the repository and frozen bundle. Analyst computations use allowlisted observations. Reference comparisons run on the operator side. The offline Explorer reads the checked aggregate.

Open **Benchmark Explorer → V1 shared studies → Frozen V1 execution results**. Inspect the h126 harvest titer release, limited media interval, both abstentions and the applicable and inapplicable views. The EVAL and SQI evidence links open the corresponding context. [#199’s Scientific Review evidence](benchmark-qualification.md) shows the related qualification details once that PR lands. Deployed inspection requires the accepted revision.

## Downstream inputs

Use the immutable PR revision of the aggregate and its controlled evidence digest, the exact #199 decision revision and the #210 catalog and ledger pins for #34–#38, #98, #99 and #257. The four eligible and three limited scopes remain synthetic. Retain pending and unsupported pairs in denominators. Requirement derivation, redundancy claims and semantic ablation remain with M4. The [dataset card and allowlist design](hugging-face-benchmark-export.md) describes eventual export packaging after clearance and acceptance.
