# Controlled media and feeding studies

[#206](https://github.com/lewiscelllabs/bioprocess-sq/issues/206) implements the MEDIA and FEED cohorts of [accepted design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). All cohorts use one synthetic CHO clone and an abstract mock antibody. Culture lasts 72 elapsed hours. The short regime becomes glucose-limited. Dose and mixture effects are illustrative couplings. Physiological calibration and experimental data are V2M3 work.

## Design and coverage

Each block has one independently assigned and inoculated vessel per arm. Randomization permutes arms over vessel slots within each fresh preparation block. Vessels within a block can share a separately identified preparation. The generator draws a shared block productivity effect, independent vessel inoculum variation, and feature-specific assay noise. Samples and assay releases are repeated observations within a vessel. Equal-weight block contrasts and bootstrap draws use entire blocks. The carrier control has one fixed arm per block.

| Cohort | Design | Frozen SQI applicability |
| --- | --- | --- |
| Factorial | Cross two intact basal and two intact feed formulations at common feed times and harvest. One synthetic interaction acts on production-phase qP. | SQI-0285 candidate. The interaction concerns intact formulations. |
| Dose | Five assigned levels of one abstract basal amino acid at fixed background. A quadratic qP input plants an interior peak. Development and confirmation use the same dose support. | SQI-0252 partial. Two predeclared shape contrasts probe reversal. The frozen monotone comparator remains open. |
| Mixture | Three abstract amino acids total 4 mmol/L. Each component ranges from 0.5 to 2.5 mmol/L on a half-unit grid. The 18 feasible compositions share a fixed feed. | SQI-0255 candidate. SQI-0221 partial, since this example trades titer against synthetic cost and has no charge-fraction assay. |
| Matched schedule | Two early versus two late pulses. The arms differ in timing and share the basal medium, formulation, total feed and observation clocks. | SQI-0099 candidate at eight blocks, with eight independent runs per arm. |
| Sham | Two randomized labels with the same basal, feed and schedule. Independent vessel variation and noisy measurements are retained. | Structural null for SQI-0099-like titer contrasts. |
| Dilution | A lactate-free carrier bolus adds liquid to a culture with lactate exchange disabled. | Negative control for SQI-0264. The known net lactate change is zero, while concentration decreases. |

The manifest lists candidate and partial applicability. It makes no changes to the coverage denominator, catalog bindings or qualification. The scope excludes comparisons that require a day-10 endpoint, alternative clones or scales, continuous delivery, qualified composition assays, product quality or adaptive schedules.

## Generation and assembly

The integration was tested with the [#205 implementation](https://github.com/lewiscelllabs/bioprocess-sq/commit/a6c993e6eec081a085e90b4a708c3ff61b72b676) and its [coupling interface](core-culture.md). Run from the repository root with the repository requirements installed.

```sh
python scripts/generate_media_feeding.py --seed 206 --blocks 8 --output /tmp/media-feeding
python scripts/generate_media_feeding.py --seed 1206 --blocks 24 --output /tmp/media-feeding-larger
python -m unittest discover -s tests -p test_media_feeding.py
python scripts/generate_catalog_explorer.py --lexical-only --output /tmp/media-feeding-explorer.html
```

Use four blocks for CI smoke checks. The default replay has 256 vessels in 48 preparation blocks and is small enough for local review. Eight blocks reproduce the frozen SQI-0099 sample count. Larger configurations increase independent preparations and vessels proportionally. The seed selects assignments, vessel effects and assay noise. Save the generator checkout SHA and the generated manifest. The manifest hashes the source files, mechanism parameter input, entity dictionary, and generated outputs.

- `analyst/entities.json` follows the #201 dictionary. Each sampled inventory joins run → executed sample/harvest event → sample → aliquot → assay → measurement. Process values release after two hours and titer after twelve. Reads at h24 and h48 are from the pre-withdrawal inventory. Other scheduled interim samples are non-destructive synthetic reads. Feed is applied before a simultaneous sample.
- `analyst/recipe-provenance.json` joins nominal formulation → actual preparation within block → applied run or executed feed event. Feed executions record stock concentrations in mmol/L, transferred mmol and delivered L. This sidecar carries generator metadata for #210 to map into its assembled export. Recipe concentrations are nominal synthetic inputs.
- `runner/preparation-partitions.json` records the preassigned development and confirmation blocks. Whole blocks, their runs and preparations are disjoint. Clone and site are shared. There is no unseen-clone or unseen-site inference.
- `oracle/confirmation-observations.json` seals post-inoculation dose and mixture measurements and outcomes by their typed keys. Selection inputs contain the development observations and the confirmation design. Restore sealed keys only for controlled confirmation. Runner bundles should pass the context-specific view only. The generation seed and unrestricted repository must stay out of evaluated method sandboxes.
- `oracle/reference-answers.json` holds contrast and inventory evidence, recipe selection and confirmation, and the dose and negative-control references. It is separate from analyst observations and the bounded Explorer projection. These files are tranche artifacts for #210 assembly. #199/#211 own qualification and scoring from the integrated freeze.

## Reference calculations and inspection

The factorial contrast is `(B×Y − B×X) − (A×Y − A×X)` on harvest titer. The schedule contrast is early minus late. For both, a direct weighted calculation on held-back noise-free endpoints gives the realized synthetic target. The analogous calculation on observed endpoints reports measurement and sampling variation. Halving the integration step estimates numerical sensitivity. The held-back calculation shares the #205 mechanism and is independent of the evaluated method. It provides no independent physiological corroboration. Reconstruct glucose use and culture volume from transfers and compare to the core step totals.

The mixture calculation uses production-phase qP between hour 24 and harvest. The analyst route adds withdrawn product to the change in broth product inventory and divides by trapezoidal viable-cell exposure. The reference route integrates per-step secreted mass and viable-cell exposure using the refined core. The finite search enumerates every tested composition and uses a mean harvest viability floor of 0.60. It records co-optima within an absolute qP tolerance of 1e-9 and all nondominated titer–cost candidates. A floor above all observed viability means returns `no_feasible_candidate`. Confirmation evaluates only the frozen shortlist and the incumbent, and reports the paired qP difference from the incumbent. Sample-based 95% bootstrap intervals are descriptive, especially at the four-block confirmation size. Numerical step differences describe a separate source of uncertainty.

Open **Benchmark Explorer → Media formulation and feeding studies** at `#benchmark-media-feeding`. The [checked-in plot inputs](../benchmarks/synthetic/media-feeding/explorer-summary.json) contain development-block means for the 2×2 factorial, dose curve, finite mixture tradeoff and both glucose trajectories. Inspect the generated reference file locally alongside these plots. In particular, verify comparable timing and support in all four factorial cells, that the feasible mixture shortlist and incumbent are represented in confirmation, and that the feed timing effect can arise through glucose limitation despite equal total delivery. Maintainer scientific inspection remains a review checkpoint.
