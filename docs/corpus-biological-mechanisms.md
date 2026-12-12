# Biological and statistical design for the shared synthetic corpus

Version 0.1.0-design · Provisional for [#55](https://github.com/lewiscelllabs/bioprocess-sq/issues/55) · Owner [#202](https://github.com/lewiscelllabs/bioprocess-sq/issues/202)

This design covers synthetic suspension CHO studies producing an abstract antibody. The catalog pin is 95b6d11 with 221 SQs and 286 SQI/EVAL pairs. V1 scenarios share biological states and study designs. Each modality observes different aspects of the same trajectory, with assay-specific timing, error and eligibility. The [parameter registry](../benchmarks/synthetic/mechanism-design-v1/parameters.yaml) separates experimental summary anchors from diagnostic assumptions. All diagnostic values are illustrative. The fitted-parameter list is empty.

## Dependencies

```mermaid
flowchart TD
  D["Assigned arm and protocol"] --> E["Executed events"]
  C["Clone, passage, site and scale"] --> E
  C --> G["Dosage and lineage state"]
  E --> B["Extracellular inventories (t)"]
  E --> V["Viable and dead cells (t)"]
  C --> M["Metabolism and stress (t)"]
  B --> M
  V --> M
  M --> T["Transcripts (next)"]
  R["Transcripts (t)"] --> T
  G --> T
  P["Proteins and assembly (t)"] --> M
  M --> VN["Viable and dead cells (next)"]
  V --> VN
  B --> BN["Extracellular inventories (next)"]
  M --> BN
  V --> BN
```

```mermaid
flowchart TD
  T["Transcripts (t)"] --> PN["Proteins and assembly (next)"]
  P["Proteins and assembly (t)"] --> PN
  P --> FN["Product inventory (next)"]
  M["Metabolism and stress (t)"] --> FN
  V["Viable cells (t)"] --> FN
  E["Executed events"] --> F["Product inventory (t)"]
  F --> FN
  F --> H["Harvest fractions (t)"]
  E --> H
```

The [machine-readable graph](../benchmarks/synthetic/mechanism-design-v1/dependencies.yaml) records all update inputs, including the previous value of each integrated state. At time t, executed feed and withdrawals change the opening inventories. Withdrawal records carry the material removed using the concentration at the withdrawal. Compute rates using the resulting amounts and viable-cell inventory at t. The continuous increments advance the inventories, transcripts, proteins and product to the next time step. The desktop diagnostic uses the concentrations and viable cells at t for rate calculation and uses RNA at t for the protein update. Protein-dependent metabolic capacity is a proposed coupling for the richer linked design.

Lag 0 in the graph means a dependency within time t. Lag 1 means an input used in the update to the next time step. A lagged self-edge carries state forward through the balance or relaxation equation. Assays follow their own sampling and result-availability clocks. Restricted reference readback is a separate sink. Preserve the distinction between planned and executed events, account for the position of each sample relative to tied events, and assess causal identifiability from the study design.

## Mechanisms and state interfaces

**Lineage and genetics.** Use stable host, abstract construct, clone, bank and passage keys. Seed a clone-specific dosage state and an independently variable expression efficiency; avoid recoding construct identity as a titer label. An optional mixed subpopulation uses integer copy values per component and nonnegative mixture fractions that sum to one. Its assay may report a non-integer bulk mean. An illustrative bank-to-passage transition uses clone-level effects, passage-dependent drift, and sibling variation seeded from a shared bank effect. Track the same state across runs from the same expansion and keep related lineages together when required by the split. Map dosage to saturating RNA capacity through c/(K+c), multiplied by expression context; only change dosage at a declared lineage transition. An integration-copy intervention needs matched, supported construct backgrounds. Copy-number association across selected clones alone is descriptive.

**Process and metabolism.** Use amounts for solver states and derive concentrations. With elapsed time h, viable and dead whole-vessel cells N_v and N_d, liquid volume V in L, and constituent inventory M_j in mmol or g, set C_j = M_j/V. For stream rate F and cell retention r, use separate physical volume and cell balances:

```text
dV/dt     = Σ F_in − Σ F_out − evaporative volume loss
dM_j/dt   = Σ F_in C_in,j − Σ F_out C_out,j + N_v q_j − k_j M_j
dN_v/dt   = (μ − k_d) N_v − Σ F_out (1 − r_v) N_v/V
dN_d/dt   = k_d N_v − k_lysis N_d − Σ F_out (1 − r_d) N_d/V
VCD       = N_v/V
viability = N_v/(N_v + N_d), undefined when both are zero
```

Feed and sample events integrate as amount jumps. Withdrawals remove material, not just liquid volume. Pure evaporation carries no nonvolatile solute. Perfusion uses at least separate cell bleed and clarified harvest streams, with species-specific retention or recovery where applicable. A discrete diagnostic with tied events applies feed, then withdrawal, then observations. Production ordering at ties and which phase a sample represents must appear in the approved event contract. Use actual rather than planned streams in balances. Propagate missing or unresolved streams as unknown reconstruction, with an explicit incomplete-stream control.

Represent glucose/glutamine uptake, net lactate secretion or consumption, nitrogen by-product production, dissolved oxygen capacity, and a stress state. Use bounded saturation and inhibition and nonnegative inventory updates. Oxygen supply can be modeled as kLa × V × (C* − C), and cellular demand as N_v × q_O2; rate limits depend on site/scale equipment context. For nitrogen, ammonia appearance can depend on glutamine use and lysis. A tracked nitrogen sink covers biomass and other losses; no full nitrogen balance is claimed by the diagnostic. Glucose-to-lactate yield has an upper bound of two mmol/mmol when glucose is the sole lactate carbon source. Net exchange balance can anchor extracellular flux, but simultaneous secretion and uptake, alternate intracellular routes and inferred isotope flux are distinct. Optional full flux scenarios require a stated stoichiometric network, tracer design, constraints and an independent reference. Dynamic flux deconvolution from transcript abundance and extracellular totals alone remains insufficient.

**RNA, proteins and secretion.** Use a small shared set of metabolic/secretory pathway states such as substrate limitation, redox stress and translation capacity. Map each pathway to signed feature loadings with host and clone effects. RNA state relaxes toward its pathway-dependent target. Protein relaxes toward earlier RNA-dependent translation capacity and can receive a shared stress-driven degradation term. Assay counts sample an overdispersed count model with library size; typical illustrative bounded dispersions are defined in the registry. Protein assay intensities observe relative abundance with multiplicative errors. A delayed protein response or activity change can occur with constant RNA, and enzyme abundance does not fix flux without substrate and context. In the test, HC RNA is a scaled continuous latent state, not an RNA-seq read count. In the architecture, a molecular assay result arrives at available_at, independent of when the simulator advanced the state.

**Quality and harvest.** qP is g/cell/h (often reported as pg/cell/day), whereas titer is g/L. Product classes receive secretion rate N_v × qP × p_k, with p_k nonnegative and summing to one within each mutually exclusive glycoform composition. Use softmax over a baseline product-specific mixture plus ER/Golgi state, assembly, ammonia or other supported effects. Maintain separate compositional axes for aggregate, charge and glycan readouts when categories overlap; summing fractions across those axes is meaningless. Time in the vessel can transform or remove product, so preserve mass for conversion and account for explicit degradation or stream losses. Integrate product mass over time and compute fractions in each harvest from recovered class masses. Compare cumulative collected mass with per-timepoint concentration separately. Harvest volume and assay recovery need the same material definition. The diagnostic tracks aggregate mass as a part of product mass, independent of any glycan mixture.

## Statistical design and calibration

1. Draw site, campaign, clone, passage and run effects in a declared hierarchy. Named latent log-scale Normal effects give positive multiplicative factors; reuse one draw across modalities that share the same biological or handling context. Clip only at declared bounds or use a bounded distribution. Prespecify whether allocation is crossed, randomized, blocked, or confounded. Link actual events to assignments so departure from planned dosing can be represented.
2. Simulate measurements from the sampled compartment and bounded clock. Use log-normal multiplicative error for positive concentrations, negative-binomial library counts for RNA, and compositional sampling for relative product fractions. Add shared sample handling offsets, instrument-specific residuals, and assay batch offsets. Separate site effects on physiology from batch effects on measurement. Estimate drift only where shared controls or repeated measurements permit it.
3. Independently record fixed detection limits, values censored by a detection range, failed QC, scheduled-but-missed samples, and never scheduled observations. Create masked-at-random, recorded-covariate-dependent and latent-stress-dependent failure variants using disclosed conditional mechanisms. Only the design/scorer can use hidden dropout determinants. Document time-to-availability lags by method as part of eligibility; never backfill future results at the sampling time.
4. Anchor published ranges to clone, product, process mode, phase, source and measurement units. Compare joint trajectory shape, signal/noise, replicate variation and plausible within-study ordering, including plausible negative and null effects. If no suitable summary supports a magnitude, carry an illustrative interval and run sensitivity. Fitting any parameter later requires a documented summary target, fitting loss, applicable scope, uncertainty and independent check. Leave out-of-scope and deliberately extreme stress tests flagged, with a descriptive range rather than a universal pass/fail threshold.

| Evidence | Design use and limit |
| --- | --- |
| Targeted-integration IgG study reported context-dependent relationships among copy dosage, heavy/light ratios and quality, including a plateau around four to five integrated copies in one setting. | Supports saturating capacity and product/context effects. The diagnostic half-saturation of 1.2 is illustrative, not a fit to that plateau. [Lee et al.](https://doi.org/10.1002/btpr.3433) |
| Three selected single-copy high producers showed 18–29 pg/cell/day. | A context-specific order-of-magnitude check. The diagnostic mean is ~12 pg/cell/day and makes no prediction for those clones. [Single-copy CHO study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7058118/) |
| A CHO DG44 cysteine perturbation was linked with changes in redox measures, qP and glycoform profile. | Supports shared stress and downstream quality nodes. Do not copy the feed regimen or infer universal sensitivity. The observed changes cannot isolate all mediators. [Cysteine multi-omics study](https://doi.org/10.1002/biot.201900565) |
| A fed-batch intensification study observed a lactate production-to-consumption shift. | Supports allowing signed net exchange. The illustrative glucose switch threshold does not estimate the biological driver. [CHO intensification study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7320070/) |
| One bispecific study observed differing viability, product concentration and aggregate profiles across culture modes. | Supports separating stress, qP, recovered mass and concentration programs. Product-specific percentages and unisolated process-mode differences are local to the study. [CHO bispecific study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7538420/) |

## Alternative pathways and reconstruction

| #201 pathway | Mechanistic and evidence requirement |
| --- | --- |
| PW-vcd-unit-alias | For the same sample and identical numeric precision, VCD in cell/L = 1,000 × VCD in cell/mL. Exact up to rounding. Labels for the two representations do not imply independent assays. This is a dimensional identity in an illustrative dataset. |
| PW-vcd-alternate-assay | Distinct VCD methods observe VCD plus common preparation error and independent instrument errors. Conditional on true VCD, Cov(errors) = Var(shared preparation effect) under the stated independent residuals model. Evidence of two methods therefore leaves covariance open in experimental data. Both channel errors are illustrative. |
| PW-harvest-titer | Recover fraction concentration as product mass divided by that fraction's positive recovered volume. If mass was produced by multiplying reported titer by volume, it fails independence as an alternate measurement. Independent product mass must use the same recovery basis as the concentration. For a run-interval productivity reconstruction, ΔM + outflow mass + degradation − inflow mass divided by integrated N_v gives interval mean qP. Missing terms or a mismatched interval break that alternative. Propagate shared recovery uncertainty in any scored reconstruction. The identity follows from balance, with illustrative reporting assumptions. |
| PW-rna-as-secretion-proxy | RNA is upstream of translation, assembly and secretion and can carry signal. Sufficiency is untested and is context- and time-dependent. The worked diagnostic starts with identical RNA under two stress contexts and ends with different titer. Coupling is biologically plausible; the proxy's magnitude and error are illustrative. [Copy-number and ratio evidence](https://doi.org/10.1002/btpr.3433) |

These settings arise from balance, assay and biological assumptions. Downstream coverage and elbow-curve targets are excluded from parameter selection. Carry the register and scorer-side evidence independently of generator configuration. Corpus-local pathways serve as a second-pass source of alternatives after M4 derives its own candidate requirements.

## Diagnostic and qualification boundary

```sh
python scripts/check_corpus_mechanisms.py
python -m unittest tests.test_corpus_mechanisms
```

Illustrative 72-hour time course for a single desktop calculation. Round display values, preserve precision in the calculations. This is separate from benchmark truth and evaluation evidence.

| Hour | Volume L | Glucose mmol/L | Lactate mmol/L | VCD billion/L | Viability | Titer g/L |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1.00 | 8.000 | 0.000 | 0.800 | 0.976 | 0.0000 |
| 24 | 1.15 | 5.609 | 5.974 | 1.030 | 0.913 | 0.0148 |
| 48 | 1.13 | 0.166 | 8.187 | 1.223 | 0.821 | 0.0307 |
| 72 | 1.13 | 0.000049 | 5.878 | 0.922 | 0.618 | 0.0377 |

A distinct timing control in this parameter set produces 0.0336 g/L with the later feed and the same feed volume. Identical executed schedules return equal outputs independent of labels. A sustained synthetic stress increases aggregate fraction from 0.060 to 0.086 and reduces titer in the worked example. These comparisons exercise positive, null and adverse responses. They establish no universal response sign. Volume, carbon carried by glucose/lactate plus the explicitly lumped unmeasured carbon sink, and product balances close to within 1e-10 of their respective units. This checks arithmetic, not biological completeness or independently measured intracellular carbon.

For an unmatched site A = arm A and site B = arm B, model columns for site and arm are identical. Two different attributions give the same observed contrast. For a single net lactate exchange value, adding the same latent flux to intracellular production and consumption gives the same net value. Both cases require insufficient_evidence in #203, even when the simulator knows the planted answer. Keep the target truth, independent readback, uncertainty and evidence for estimand identifiability separate. Test observed equivalence and an explicit abstention at #204.

## Integration and reviewer checkpoint

| Module | Inputs → outputs | Handoff |
| --- | --- | --- |
| Study and lineage | Assigned arm, clone/bank keys, passage, block and equipment context → run-level initial state and intervention schedule | [#200](https://github.com/lewiscelllabs/bioprocess-sq/issues/200) routes compatible SQIs to shared studies. [#201](https://github.com/lewiscelllabs/bioprocess-sq/issues/201) provides typed keys, clock and run/sample relationships. |
| Amounts and rates | Inoculum and executed stream ledger → volume, amount, cellular and extracellular trajectories | #205 independently checks residuals and reconstruction. Block and clock boundaries travel with the study. |
| Molecular and product | State and pathway histories → RNA, proteins, flux and product class states → sampled assays and harvest outcomes | The architecture separates analyte/representation IDs, timing, assay matrices and outcome-join grains. Whole-assay omission remains an explicit variant decision. |
| Evidence | Observed joins, designs and separately held trajectories → reference and qualification records | [#49](https://github.com/lewiscelllabs/bioprocess-sq/issues/49), [#203](https://github.com/lewiscelllabs/bioprocess-sq/issues/203) and [#32](https://github.com/lewiscelllabs/bioprocess-sq/issues/32) own bindings, reference/split evidence and scope-sensitive qualification. |

For [#213](https://github.com/lewiscelllabs/bioprocess-sq/issues/213), consume the read-only JSON from python scripts/check_corpus_mechanisms.py --public-summary for the graph and evidence anchors. The output omits reference nodes and cohort-specific trajectories. Link to the design and declared limitations. Keep the review-only trajectory distinct from any released benchmark record. No revealed cohort-specific truth, scorer paths, label-reconstructing config or restricted measurement row belongs in a public preview. #204 must verify the integrated redaction and scientific join behavior.

At the manual checkpoint, inspect trajectory signs and step sensitivity, shared-error and proxy assumptions, the mechanistic cut for the mass reconstruction, and one paired and one non-identifiable scenario. Ask a scientific reviewer to confirm the strata and independent units, sampling/availability logic, which CQA compartments are distinct, and whether literature anchors apply. Remaining decisions include stochastic rate distributions and precedence at simultaneous events, oxygen/scale limitations and retention calibration, mechanistic versus empirical glycoform detail, phase-specific assay laws and row-level noise/censoring magnitudes, product-specific quality shifts and minimal tracer contrast. With the present diagnostic, pooled clones, intracellular flux decomposition, authoritative biological thresholds, and full plant-scale extrapolation lack evidence. Scientific approval, experimental validation and corpus generation remain separate stages.
