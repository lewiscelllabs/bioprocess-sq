# Product quality, deviation, and transfer studies

[#209](https://github.com/lewiscelllabs/bioprocess-sq/issues/209) implements a
tranche fixture against [accepted design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml).
The parameters illustrate evidence sufficiency in synthetic CHO-like cultures.
Physiological calibration and fuller quality mechanisms belong to #229 and #222.

## Reproduce the fixture

From the repository root:

```sh
python -m pip install -r requirements.txt
python -m scripts.generate_quality_studies --output /tmp/quality-rca-transfer
python scripts/generate_catalog_explorer.py --lexical-only \
  --quality-review /tmp/quality-rca-transfer/plots --output /tmp/quality-review.html
python -m unittest tests.test_quality_studies tests.test_control_fixtures tests.test_walkthrough_audit
```

The [configuration](../benchmarks/synthetic/quality-rca-transfer/config.yaml)
sets the seed, clocks, cell sizes, read error bounds and synthetic shifts. Open the generated Explorer at `#benchmark-quality-review` for the
deviation and handling plots from the actual replay. The offline panel uses only
development-cohort plots. Controlled transfer summaries stay in the separate
maintainer inspection artifacts.
The generated manifest includes exact configuration values, input and output
SHA-256 digests, and table counts. Record the PR commit and Python,
matplotlib and font versions for byte-level SVG reproduction. The committed
[coverage report](../benchmarks/synthetic/quality-rca-transfer/coverage.json)
retains #200's mapping statuses. Its fixture statuses describe what this issue
generates. Broader coverage, executable bindings, freeze and qualification
remain in #210, #199 and #211.

## Designs and observations

| Design | Independent unit | Observable contrast | Reference and its limits |
| --- | --- | --- | --- |
| RCA investigation | Vessel, matched within campaign | On-time vs delayed feed, crossed with a transient probe artifact. Compare with an independent bench glucose assay and a later handling log. Use this cohort for diagnostic attribution under the stated synthetic candidates. | Independent read errors. The bench assay and probe share the sampled culture. A late handling entry postdates the glucose excursion. |
| Randomized correction | Vessel, blocked by campaign | On-time corrective policy vs usual delayed policy at equal nominal total feed. | Separate terminal titer assay. Report the two campaign contrasts and their descriptive standard error. |
| Product and handling | Harvest lot from one vessel | SEC aggregation in prompt, delayed and protected sibling aliquots from the same harvest. Glycan fraction and titer share the harvest link. | A held-back synthetic orthogonal aggregation read with separate error applies to each treatment. Aliquots contribute within-lot comparisons. |
| Transfer and forecast | Vessel, grouped by site, campaign, founder and clone | Source-site training and target-site holdout, crossed with bench and pilot scales. Both predictor views stop at h48. | A sealed synthetic reference assay supplies h72 titers for scheduled completers. A competing h60 abort has an event record and no h72 target. Report eventual harvest titer and abort burden separately. |

The entity tables follow the [shared #201 dictionary](../benchmarks/synthetic/entity-design/dictionary.yaml).
Samples carry collection time, assays carry result release time and planned
versus executed feeding have separate event records. The protein measurement
is a noisy state correlate for interface testing. The fixture supports release
lags and explicit `not_measured` states. It offers no evidence for molecular
mediation or reconstruction of a product attribute from protein abundance.

`StudyInputs` provides culture history and harvest inventory, lineage identity
and productivity factors, and sample-linked molecular readouts. The default
provider uses merged #205 for process histories and retains small lineage and
molecular inputs. The explicit `--backend fixture` option exercises all three
interfaces in isolation. The `core` provider
consumes the published #205 trajectory and event contract
([interface pin](https://github.com/lewiscelllabs/bioprocess-sq/blob/638d07eb79ab64e0a397e04b2a6b49c030e4c94e/docs/core-culture.md))
and requires a compatible #205 implementation in the checkout. A replay
against [#205 implementation `a6c993e`](https://github.com/lewiscelllabs/bioprocess-sq/commit/a6c993e6eec081a085e90b4a708c3ff61b72b676)
completed for all 144 runs. The [core-backed summary](../benchmarks/synthetic/quality-rca-transfer/core-summary.json)
records h36 orthogonal glucose means of 4.26 and 0.18 mmol/L for on-time and
delayed feed and a 0.0103 g/L corrective titer increase across two campaigns.
The `linked` backend combines that simulator with [#207 passage states](https://github.com/lewiscelllabs/bioprocess-sq/commit/97ee2def144b6e3c20aa7835d5a402ef34ada57b)
and the [#208 observation model](https://github.com/lewiscelllabs/bioprocess-sq/commit/b623881ced87bd36e6d5ac76ce81ba1e26beb9ab).
With those modules available in the checkout, run:

```sh
python -m scripts.generate_quality_studies --backend linked --output /tmp/quality-rca-transfer-linked
```

The linked run creates 10 founder families and preserves their full passage
chains through passage 30. Dosage and expression efficiency enter the #208
model. Lineage capacity and growth scale enter the #205 simulator. The
linked [summary](../benchmarks/synthetic/quality-rca-transfer/linked-summary.json)
and plots come from that replay of 144 vessels. The h36 protein samples
release at h70, so the h48 forecast projection contains none of those results.
This tranche consumes one protein feature from #208's minimal axes. The bulk
matrix exports remain with #208.

The full entity export supports assembly. A forecast method receives the
projected runner bundle only. Source outcomes enter as separate training
labels. Test inputs carry neither outcome values nor event status after h48.
Keep the orchestration files, generating seed and per-run reference artifacts
in controlled storage for the eventual freeze. This public fixture is
reproducible from its source and serves as a review example.

## Scientific applicability

The default replay against merged #205 has 124 scheduled h72 harvests and
20 competing aborts. At h72 the scheduled harvests have measured viability of
66.6–71.1%, orthogonal glucose of 0.006–2.572 mmol/L, and titer of
0.024–0.051 g/L. The [#205 replay evidence](https://github.com/lewiscelllabs/bioprocess-sq/pull/250#issuecomment-7689219515) records a fully starved h120 endpoint
in the separate five-day core profile. The h72 quality tranche uses its own
schedules and remains a nutrient-limited diagnostic fixture. Use its contrasts
to inspect measurement timing, source attribution, handling and leakage.
Quantitative transfer, normal production viability, and CQA effect sizes
require calibration beyond this fixture. Physiological calibration belongs to #229.

The corrective contrast averages two campaign contrasts and serves as a
directional control. The fixture supplies no minimum detectable effect or
power claim for a production experiment. Transfer run-level summaries are
descriptive and share campaign context.

Separate scorer and analyst read-error draws provide computational separation.
They share the synthetic endpoint model, so reference correctness is
partially supported and the manifest records generator-held support. Public
basis text summarizes each claim while the controlled evidence describes the
specific readout or design.

## Maintainer inspection

1. Inspect the [deviation trajectories](../benchmarks/synthetic/quality-rca-transfer/plots/deviation.svg).
   At h36 the independent assay shows the glucose excursion after the missed
   h24 feed and before the h48 delivery or h84 handling entry. The probe-only
   fault is crossed with feed timing. Inspect the [sibling aliquots](../benchmarks/synthetic/quality-rca-transfer/plots/handling.svg)
   for source-only, handling-only, mixed and null evidence by comparing the
   appropriate prompt, delayed and protected endpoints. For the delayed-only
   observation, the reference example shows the same measured excess under a
   source-only and a handling-only decomposition. That ambiguity applies to the
   delayed-only scalar with unrestricted origin effects. The separate #203
   reduced-evidence control tests the narrower RCA rubric refusal.
2. Inspect the [transfer plots](../benchmarks/synthetic/quality-rca-transfer/plots/transfer.svg).
   Confirm that source and target sites have disjoint campaigns and clone/founder
   families. Reserve administrative identifiers for joins and blocking. Compare h48 eligible inputs with the separate h60 abort events and h72
   terminal measurements. Plotted target values are pooled over completers.
   Site and lineage are co-held out and site is coupled to campaign in this
   fixture. The contrast characterizes distribution shift. It cannot identify
   a pure site effect or verify transfer to a new facility.

The [aggregate summary](../benchmarks/synthetic/quality-rca-transfer/summary.json)
records measurements, descriptive standard errors and the #203 control
replay. Inspect sample handling provenance and release clocks before assembly.
The frozen site/clone transfer contrast, exact recurrence and adjudicated
contamination panels, and plant-scale spatial mechanisms require additional
design evidence. This tranche does not change evaluation or qualification
status. The Explorer review option is offline only.
