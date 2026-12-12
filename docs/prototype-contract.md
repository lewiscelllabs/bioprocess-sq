# FEED contract check

This is the acceptance record for [#232](https://github.com/lewiscelllabs/bioprocess-sq/issues/232).
It checks the integrated prototype against the [#201 dictionary](../benchmarks/synthetic/entity-design-v1/dictionary.yaml).
The short, glucose-limited synthetic study illustrates representation and timing. It cannot
establish process realism, scientific qualification or sufficiency for MIAYBE or TERROIR.

## Acceptance matrix

| Question | Evidence | Disposition |
| --- | --- | --- |
| Does the compact export conform? | The original 32 runs and 476 reads use nine entity tables. The envelope accepts method definitions and generic unit labels. The dictionary rejects that file. | Only the two-vessel adapter below passes all 18 table definitions. No claim for the remaining runs, MEDIA, FEED_OBS or the separate #203 controls. |
| Are keys, times and units meaningful? | Two run keys, six events, six samples, ten digital aliquots and ten assay instances. Ten scalar records include two aliases. Two further cells form a 2 × 1 RNA matrix. Four product outcomes link to two harvests. | Pass for the slice. Event and sample keys are derived. Recovery is assumed. No independent aliquot replication. |
| Which alternatives resolve? | Both the dictionary and register validators run on the same in-memory slice. Tests resolve each selector to an observed cell on each matching harvest sample. | Two supported routes. Reconstruction is unavailable and proxy sufficiency untested. |
| Can timing reveal assignment? | All 24 FEED and FEED_OBS runs checked for exact event and assay coverage, uniqueness and release lag. | Yes. Exclude the raw schedule from blinded use. The two current SQI-0099 bundles are explicitly arm-aware. |
| What crosses the partition? | Two campaigns of eight runs, both clones and both lineages in each. Tests reject duplicate run IDs and reassigned campaigns or splits. | Campaign and run separation only. No unseen-clone performance claim. |
| Are the checks insulated from answers? | The adapter reads analyst files and design metadata only. Its CLI reports counts, pathway status and SHA-256s. No oracle read, change to methods, qualification, plots or corpus size. | The adapter is internal review evidence. [Explorer](explorer-prototype.md) exposes a separate bounded view. #55 remains open for maintainer review. |

## Trace one vessel

From [FEED](../benchmarks/synthetic/prototype-v1/analyst/feed-runs.csv), FC1-R01 is the
assignment unit and run in campaign block FC1, late arm, clone CL-A, lineage LN-P12.
The compact unit string `run` names the grain. The adapter uses the actual run ID as
`runs.unit`. FC2-R06 supplies the other arm, campaign and clone. These two deliberately
selected rows test joins only. They cannot estimate an effect.

The [long file](../benchmarks/synthetic/prototype-v1/analyst/measurements.csv) key is
(run, sampled hour since inoculation, method). Each method at a time gets one digital
aliquot and one assay with the same local key in separate tables. Sample keys group
simultaneous reads from the same run. The adapter retains the recorded batch and units.
It infers executed event times and immediate event visibility from the deterministic
design. No independent execution log or physical specimen tracking exists.

| FC1-R01 path | Observed result | First available |
| --- | --- | --- |
| h0 observation → lactate_ref | −0.003918 mmol/L | h24 |
| h48 feed then withdrawal → h48 sample → transcript_qpcr matrix row | 0.340897 relative | h96 |
| h72 harvest → FC1-R01-h72 → FC1-R01-h72-vcd_counter | 0.97963 billion cells/L | h72 |
| Same sample → FC1-R01-h72-titer_probe → outcome on harvest FC1-R01 | 0.034242 g/L | h72 |
| Same sample → FC1-R01-h72-titer_hplc → outcome on harvest FC1-R01 | 0.033787 g/L | h96 |

The whole-broth fraction assumes full recovery of the remaining nominal volume.
The [design parameters](../benchmarks/synthetic/mechanism-design-v1/parameters.yaml)
give 1.00 L initial + 0.15 L feed − 0.02 L withdrawal = 1.13 L. This satisfies the
positive `harvests.recovered_l` constraint under the explicit `assumed-full-recovery`
reporting model. It is bookkeeping only. Neither independent recovered volume nor
product mass is present. No mass is back-calculated from the titer.

## Routes and cutoffs

The compact [register](../benchmarks/synthetic/prototype-v1/analyst/derivation-register.yaml)
uses `elements`. Only the following pairs translate to typed selectors. Each reporting
closure contains the target alone. Each semantic closure contains both selectors.

| Target | Alternative | Interpretation |
| --- | --- | --- |
| `feature.vcd_billion_l` | `feature.vcd_million_ml` | Same h72 counter read. A billion cells/L equals a million cells/mL. The final wide alias must match the long read exactly. |
| `feature.titer_probe` | `feature.titer_hplc` | The two methods split the long `harvest_titer_g_l` feature into distinct reports in g/L. Both must join to the same fraction. HPLC cannot stand in at h72. |

Both titer methods name RS1. The generator draws independent read noise but does
not simulate common calibration drift. Distinct methods do not demonstrate independent
errors, accuracy or precision equivalence. The RNA read has no observed specific
productivity target. Neither the proxy nor the unavailable mass route is promoted
into the resolved register. The scalar aggregate, other process reads and wider
reporting profiles are outside this slice.

The protocol grid is the union of snapshot times. The diagnostic records state after
events and before the next reaction step. The early feed creates h24 reads in 8/8
randomized and 4/4 observational runs. Late feed coincides with the h48 withdrawal,
so h24 occurs in 0/8 and 0/4 respectively. This is structural absence. The presence
indicator alone classifies all 24 arms, even if every value and arm name is hidden.
Row counts, padding masks and event times can do the same. Never impute an h24 zero.
The slice selects only common sampling times but retains assignment and event metadata
for inspection. It is unsuitable as a blinded input. The SQI-0099 methods receive
run, assignment mechanism, arm and HPLC titer for all rows in their respective cohorts.
Neither uses the campaign partition for scoring.

Both sampling and release must be at or before an origin. At h72 the probe and
counter are visible, while the h48 transcript and h72 HPLC remain unavailable until
h96. Retain signed lactate signals as observed. At zero baseline the additive noise
floor permits negative values. These are instrument readings without a censoring
rule, never negative physical amounts or evidence of net uptake.

## Reproduce and challenge

Run from the repository root with requirements installed.

```sh
python scripts/prototype_contract.py
python scripts/validate_prototype.py
python -m unittest discover -s tests -p 'test_*prototype*.py'
```

[The adapter](../scripts/prototype_contract.py) returns the dictionary document,
typed register and h24 counts from `audit()`. The CLI hashes each source and the
sorted JSON pair of document and register. [Tests](../tests/test_prototype_contract.py)
challenge a cross-run event, a missing aliquot, wrong harvest, zero volume, wrong
units, mismatched clone, premature release, corrupt aliases and titer joins, unsupported
error independence, absent selectors, incomplete closure, missing snapshots and split drift.

Checked on [main](https://github.com/lewiscelllabs/bioprocess-sq/commit/7963867c76169f8416ab9b60a7601b64ed39f470)
and separately with [#230](https://github.com/lewiscelllabs/bioprocess-sq/commit/bd34a0dbbe4afd4a432b9142a991b0d663f6758e).
The protocol digest changes with #230's regime note. The FEED data and typed pair
are identical. #230 moves the RCA controls outside this prototype. Their independent
assessment belongs to #226. The generator edit here corrects a docstring only.
The two corresponding Explorer digests preserve the stale-input check. The display
receives numerical uncertainty magnitude and units only, since a relative share
would enable reconstruction of the withheld effect.

| Artifact | SHA-256 |
| --- | --- |
| Dictionary | `3cca4cf9dbd7f9adaea25d0c481081d750aa6aead02785ad35e008efcecde433` |
| Long reads | `0fcc5a0212891049906a42c294799997a8a5706d88c39bc58211c19bdf9a2dcf` |
| Typed pair | `ce74c80218cfa392c8ca8e9da376c7a42a88496f3726d101834eae3ac21ad5a6` |
