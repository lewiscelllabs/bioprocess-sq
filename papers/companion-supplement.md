# Supplementary evidence for *How Much Information Is Enough?*

[Manuscript](companion-manuscript.md) · [Review and clearance checklist](companion-manuscript-plan.md) · [Immutable evidence index](#s7-immutable-evidence-index)

## S1. Priority model

**Table S1a. Rubric coefficients and missingness.** Each column of coefficients sums to one. The model could assign an integer from zero to five or leave a dimension unknown. The economic dimension was known for only 30 questions. The equal-dimension scenario gives all dimensions the same coefficient. Uniform question weighting bypasses the rubric altogether.

| Dimension | Academic | Balanced | Commercial | Equal dimensions | Known | Unknown | Rated 4 | Rated 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Demand | 0.30 | 0.25 | 0.15 | 0.20 | 189 | 32 | 119 | 34 |
| Actionability | 0.20 | 0.25 | 0.25 | 0.20 | 177 | 44 | 143 | 15 |
| Generalizability | 0.20 | 0.15 | 0.10 | 0.20 | 180 | 41 | 69 | 7 |
| Unmet need | 0.25 | 0.15 | 0.10 | 0.20 | 188 | 33 | 144 | 3 |
| Economic value | 0.05 | 0.20 | 0.40 | 0.20 | 30 | 191 | 28 | 0 |

**Table S1b. Sensitivity of projected any-instance utility.** Entries are percentages of total question weight captured by the same fixed portfolio under each policy. Columns give the common value used for unknown ratings. Extreme fills are scenarios, without probabilistic interpretation. The uniform score is independent of imputation.

| Role count | Policy | 0 | 2.5 | 5 |
| ---: | --- | ---: | ---: | ---: |
| 5 | Uniform | 62.44 | 62.44 | 62.44 |
| 5 | Academic | 66.40 | 63.72 | 61.71 |
| 5 | Balanced | 66.83 | 63.75 | 61.82 |
| 5 | Commercial | 67.38 | 63.68 | 61.90 |
| 7 | Uniform | 78.28 | 78.28 | 78.28 |
| 7 | Academic | 81.39 | 79.32 | 77.77 |
| 7 | Balanced | 81.90 | 79.41 | 77.84 |
| 7 | Commercial | 82.68 | 79.42 | 77.85 |

Search cells, reconciliation decisions, disagreement records, uncertainty bounds and interpolation are documented in the [priority handoff](../review/priorities/v0.2/handoff-v0.2.1/README.md). The 285-design eligibility denominator belongs to the priority export. Figures 1, 2 and 3A–B use all 221 questions and 286 instances. Figure 3C separates the selected 25 from the remaining 261. Figure 3D is restricted to the 14 recoveries.

## S2. Conditional reporting decisions

**Table S2. What each obligation means at the point of use.** The [resolved specification](../review/miaybe-proposal/provisional-specification.json) supplies datatypes, cardinality, units, granularity, provenance and applicability. Its 24 illustrative cases exercise reporting rules. The table summarizes decision boundaries, rather than introducing new requirements.

| ID | Information | Evidence sufficient to proceed or reason to abstain |
| --- | --- | --- |
| P001 | Unit identity | Resolve independent unit, study and observation lineage. Multiple samples from a vessel share the unit. A row index supplies no independence evidence. |
| P002 | Measurement basis | Retain native value, unit, quantity, analyte, basis and qualified conversion. Total and viable cells are different even in the same units. |
| P003 | Actual time | Bind collection or event time to the source observation. Keep schedules and acquisition clocks distinct. |
| P004 | Time origin | Align actual reference events and clocks. A qualified relative timeline can suffice. |
| P005 | Comparison group | Record factor, level, assignment and observed exposure as applicable. A holdout partition alone cannot establish treatment. |
| P006 | Method | Resolve the actual procedure revision and use, including calibration or independence when required. A supplier label is inadequate for agreement testing. |
| P007 | Release | Resolve availability of the exact version. Unknown release blocks prospective use where required while leaving applicable retrospective routes open. |
| P008 | Clone | Link actual inoculation and versioned lineage. Host identity alone cannot establish the clone. |
| P009 | Recipe | Qualify the preparation revision and actual use. A recipe name alone misses delivery. |
| P010 | Material lot | Link the dispensed lot to the run. A certificate alone establishes no use. |
| P011 | Culture mode | Qualify actual phase and mode at the relevant unit and interval using execution records or a validated derivation. |

The original biological preservation case used P001–P004. P005–P007 had scoped analytical evidence. In the biological case a local method label and release metadata survived transformation, with actual procedure and acquisition unresolved. P008–P011 were untested at that stage. Later binding failures identify gaps without establishing necessity in every study. The [legacy comparison](../review/miaybe-proposal/legacy-review.json) is partial and downstream. The [reporting interface](../review/miaybe-proposal/reporting-interface.json) distinguishes qualified external references from names or unverified links. No live resolver was qualified.

## S3. Selected instance ledger

**Table S3a. Independent analytical comparisons and reporting abstentions.** SQ and SQI entries are zero-padded identifier suffixes. Each SQI uses the corresponding EVAL suffix. All numerical examples in this table come from the public analytical fixtures. The four starred instances also have linked simulator results. The [evidence manifest](../review/terroir/miaybe-portfolio-evidence.json) records result units, eligibility and verification separately.

| SQ | SQI | Target | Decision | Recovered value or unresolved evidence |
| --- | --- | --- | --- | --- |
| 0001 | 0001∗ | Peak observed VCD | Matched | 8 × 10⁶ cells/mL |
| 0014 | 0002∗ | Harvest antibody titer | Matched | 2.4 g/L |
| 0008 | 0003∗ | Harvest viability | Matched | 91% |
| 0085 | 0004 | Zinc dose response | Abstained | Actual intervention, linked clone and executed phase |
| 0041 | 0005 | Zinc assay agreement | Abstained | Actual procedure revision and paired comparability |
| 0056 | 0006 | Zinc–glucosamine interaction in galactosylation | Matched | 6 percentage points |
| 0057 | 0007 | Ammonia association with feeding | Matched | 0.30 mM per (mmol/L/day) |
| 0126 | 0008 | Day-five lactate forecast | Matched | RMSE 2.06 × 10⁻¹⁵ versus baseline 0.716 mM |
| 0129 | 0009 | Day-ten high-mannose forecast | Matched | RMSE 7.94 × 10⁻¹⁶ versus baseline 2.409 percentage points |
| 0145 | 0010 | Lot enrichment in high-mannose failures | Abstained | Actual lot use, recipe revision and linked clone |
| 0166 | 0011 | Largest feasible tested glucose feed | Matched | 3 mmol/L/day |
| 0188 | 0012 | Scale difference in supplementation effect | Abstained | Delivered intervention, actual clone and executed mode |
| 0124 | 0013 | Day-ten VCD forecast | Matched | RMSE 1.38 × 10⁻¹⁵ versus baseline 1.789 (both in 10⁶ cells/mL) |
| 0139 | 0014 | First VCD profile divergence | Matched | Day 3 |
| 0002 | 0015 | Time of peak VCD | Abstained | Native VCD unit |
| 0003 | 0016 | Maximum net growth rate | Abstained | Native unit and constant-volume phase |
| 0004 | 0017∗ | Integrated VCD | Matched | 17.5 × 10⁶ cell-days/mL |
| 0005 | 0018 | Interval net growth rate | Abstained | Native unit and constant-volume phase |
| 0007 | 0020 | Duration above viability threshold | Matched | 6.5 days |
| 0009 | 0021 | Glucose threshold crossing | Matched | 6.5 days |
| 0010 | 0022 | Net lactate switch | Abstained | Native unit and constant-volume phase |
| 0015 | 0026 | Time of peak titer | Abstained | Native titer unit |
| 0018 | 0029 | Volumetric productivity | Abstained | Actual phase and volume linked to the unit |
| 0112 | 0119 | Perfusion retention | Abstained | Paired native units and actual perfusion phase |
| 0213 | 0212 | Peak observed product titer | Matched | 2.5 g/L |

Root mean square error (RMSE) compares ten predictions per forecast with held-out outcomes. The near-zero values reflect deterministic construction. The associated [qualifications](../benchmarks/qualifications.yaml) distinguish reference correctness, computational independence and identifiability. The three limited biological diagnostics in the manuscript are outside this selection.

**Table S3b. Traceability of the six compositions.** Entries are SQI suffixes in the curated mapping. The [composition record](../review/compositions/use-cases.json) supplies canonical parents, estimand limits, alternative evidence, dependencies and proposed additions. The [original probe](VALIDATION.md) lists 78 reused canonical identifiers in aggregate and 11 proposals. Its per-probe reuse lists cannot be reconstructed from those totals.

| Case | Representative instances | Overlap with Table S3a |
| --- | --- | --- |
| R1 | 0028, 0270, 0043, 0272, 0059, 0086, 0277 | None |
| R2 | 0028, 0273, 0092, 0108, 0187 | None |
| R3 | 0076, 0077, 0079, 0090, 0103, 0120, 0189 | None |
| C1 | 0058, 0125, 0202, 0212 | 0212 matched |
| C2 | 0122, 0123, 0130, 0155, 0158, 0012, 0190 | 0012 abstained |
| C3 | 0031, 0032, 0085, 0144, 0110, 0118, 0009, 0154, 0278 | 0009 matched |

## S4. Computational instruments

**Table S4. Model-assisted stages and reproducibility boundaries.** The stage labels below describe the recorded instruments. A session display or investigator report cannot verify the model that served every request.

| Stage | Instrument and version | Input and output | Reproducibility boundary |
| --- | --- | --- | --- |
| Software and writing | OpenAI GPT-6.2 Sol-light in Codex, investigator-reported development label. Exact backend snapshot, build and settings unavailable. | Instructions and versioned artifacts to proposed code, tests and prose | Review and test the accepted implementation. Execution of the resulting analysis does not require a development model. |
| Catalog work | Structured preflight, lexical retrieval and advisory model output as recorded. Historical model details incomplete. | Candidate questions and signatures to retrieval and review records | Deterministic structural checks reproduce references. Model suggestions do not supply independent scientific review. |
| Expressibility | Session-reported Claude identifiers `claude-opus-5-5` for generation and `claude-opus-5` for mapping. Exact snapshots and settings unavailable. | Six prompts without catalog access followed by catalog mapping | One workflow with a reported model switch. The lists support a recount, without independent replication of judgments. |
| Priority scoring | Both passes report OpenAI `gpt-5-mini-2025-08-07` and runner prompt `0.2-local-1`. | Public evidence packets and questions to provisional ratings, rationales and critique | The [archive](../review/priorities/v0.2/run/README.md) supports deterministic export without new model calls. Common instrumentation limits independence. |
| Simulation and evaluation | Python 3.12.16, NumPy 2.3.5, freeze-reported zlib 1.4, PyYAML 6.0.3, DuckDB 1.4.3, jsonschema 4.26.0, referencing 0.37.0. | Configuration, seeds, analyst views and isolated scoring resources to aggregate comparisons | Preserve pinned inputs, splits, masks and runtime. Cross-platform byte identity requires separate confirmation. |

## S5. Integrated reuse assessment

**Table S5. Projected routes and observed reuse.** The denominators are 221 questions, 286 instances and 14 unique matches from Table S3a. The last two columns count distinct matches that satisfy different predicates. The first asks whether the projection included that instance. The second asks whether the recorded candidate roles satisfied in the actual demonstration fit inside that role set. Neither is a reduced-set execution.

| Roles in projection | Burden units | SQs with any instance | SQs with all instances | Projected SQIs | Projected and matched | Observed role set contained |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 5 | 5 | 5 | 0 | 0 |
| 5 | 6 | 138 | 116 | 150 | 10 | 11 |
| 6 | 8 | 151 | 136 | 180 | 10 | 11 |
| 7 | 9 | 173 | 158 | 214 | 13 | 14 |
| 8 | 11 | 182 | 173 | 231 | 13 | 14 |
| 9 | 13 | 191 | 188 | 246 | 14 | 14 |
| 10 | 15 | 205 | 202 | 262 | 14 | 14 |
| 11 | 16 | 208 | 205 | 266 | 14 | 14 |

The demonstrated synthetic coverage is 14/286 instances, 14/221 parents with any match and 9/221 with every instance matched. The selected denominator is 14 matched plus 11 abstentions. The remaining 261 are untested in this pathway. The eleven-role row uses the defined reporting set. At seven roles the single matched case outside the projection was SQI-0011, whose projected route included clone and recipe identity. Figure 3A–B uses the historical search at each budget. Figure 3D uses the seven-role row of Table S5, with the 14 recovered instances as the denominator for each comparison.

The last two columns differ because the original projection and fixture implementation make different context assumptions. In the first comparison the projected and matched instance identifiers must coincide. In the second comparison each matched case contributes once if all its documented satisfied role identifiers belong to the portfolio. Neither test checks removal of a role while holding every other input fixed.

**Burden accounting.** The 1,643 satisfied analytical occurrences include 897 automatic, 740 existing, six derived and zero external or manual, including occurrences in abstaining attempts. Four documented fallback controls reached reporting readiness with 7 (SQI-0002), 141 (SQI-0008), 8 (SQI-0017) and 61 (SQI-0011) manual occurrences (217 total). Their dictionary-supported counterparts required none. Removing the dictionary without qualified replacement led to abstention. These are repeated information occurrences at specified grains. They cannot be converted to entry events, labor time, savings or the illustrative units in Figure 3.

## S6. Reproduction

Start from a clean, full-history checkout of the [repository](https://github.com/lewiscelllabs/bioprocess-sq) containing the manuscript. Run from its root with Python 3.12.16 and the repository dependencies. The figure environment used Matplotlib 3.10.8. The public commands below use synthetic examples and frozen decisions. The [figure protocol](../docs/companion-figure-protocol.md) specifies the historical inputs. Replaying these commands requires no new priority scoring.

```sh
python -m pip install -r requirements.txt
python scripts/validate_catalog.py
python scripts/check_reporting_specification.py
work=$(mktemp -d)
python scripts/analyze_companion_figures.py --output "$work/plots"
python scripts/assess_miaybe_methodology.py --output "$work/methodology.json"
cmp "$work/methodology.json" review/miaybe-proposal/methodology-assessment.json
python papers/render_companion.py "$work/plots/figure-data.json" "$work/figures"
python scripts/run_miaybe_demo.py synthetic/miaybe-demo/long.json > "$work/long.json"
python scripts/run_miaybe_demo.py synthetic/miaybe-demo/wide.json > "$work/wide.json"
python scripts/run_miaybe_portfolio.py --output "$work/portfolio.json"
```

The plot runner preserves the historical analysis, including the unestimated lower panels, in three PDFs and a numerical report. The manuscript renderer reproduces the [earlier manuscript images](https://github.com/lewiscelllabs/bioprocess-sq/tree/4c14383d63a0bcc0786d5954ed487af5e6fb2b17/papers/figures) in `$work/figures` and writes the publication views to `$work/figures/publication` as vector PDFs and 300 dpi PNGs. Compare the plotted values before comparing image bytes across environments.

| Publication figure | Inputs and checks |
| --- | --- |
| [1. Candidate requirements](figures/publication/sq-requirement-counts.pdf) | Preserve the parent order, smallest candidate counts, ranges and conditional flags from `question_counts`. |
| [2. Role support](figures/publication/annotation-field-support.pdf) | Count distinct `candidate_sq` identifiers in `field_support`. Translate labels for display and mark the five `candidate_shortlist` roles. |
| [3. Coverage, recovery and the elbow](figures/publication/coverage-versus-burden.pdf) | Use the historical uniform and midpoint curves with the recorded uniform knees in A–B. C uses `summary` in the [merged assessment](https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/review/terroir/reuse-assessment.json). D uses `projected_and_matched` and `matched_with_observed_used_roles_contained` in its seven-role row. |

The two demonstration inputs represent the same six-point series in different layouts. The analytical replay should report 14 answered and 11 abstained with the 12 biological pairs explicitly untested in this run.

**Integrated Explorer replay.** Check the manuscript inventory in the manuscript checkout, then use a separate checkout of [3623186714e459ae81c46e3ea2068ff9c6080ab9](https://github.com/lewiscelllabs/bioprocess-sq/tree/3623186714e459ae81c46e3ea2068ff9c6080ab9) for these commands. The assessment checks the aggregate manifest. This pin identifies the scientific analysis used here. No hosted service is required.

```sh
python papers/check_companion.py
git worktree add --detach "$work/explorer" 3623186714e459ae81c46e3ea2068ff9c6080ab9
(
  cd "$work/explorer" || exit 1
  python scripts/explorer_reuse.py --check
  python scripts/generate_catalog_explorer.py --lexical-only --miaybe-capture --output "$work/miaybe.html"
)
```

Open the local page and select **MIAYBE capture**. Compare the long and wide examples, inspect the original and canonical units, clock and source links, then locate the peak and scoring decision. Coverage entries and composition links expose gaps as well as matches. The general reporting form is a preview. Interactive execution is restricted to the registered peak-density example. Manual or CSV changes clear prior verification. Export a synthetic request locally and run the supplied Python command with `--miaybe-input` to produce a new local result. The browser handles input checks and displays computed replays. Keep request and result pages local.

**Biological evidence.** The versioned [freeze receipt](../benchmarks/synthetic/assembly/freeze-receipt.json), [qualification decisions](../benchmarks/synthetic/assembly/qualification-summary.json) and [execution summary](../benchmarks/synthetic/execution/summary.json) document the run. The generator revision is `91e70c24071ef6e3a910bb7de5a650929426c605`. Require full manifest SHA-256 `929648442389fd3bbd9cdc9f0a55298844d19ad8312ccc2a909300a5773725ee`. Preserve its configuration, seeds, versions and masks. The accepted reports use the verified freeze with separate analyst projections and scoring references. For authorized local operators, the [assembly procedure](../docs/corpus-assembly.md#independent-handoff-for-199-and-211), [CDM replay](../docs/terroir-final-assessment.md#reproducibility) and [portfolio replay](../docs/miaybe-portfolio.md#reproduction) specify the private regeneration and `--bundle` verification steps. Do not transfer controlled files, lookup tables, local databases or per-unit outputs into the manuscript or Explorer.

## S7. Immutable evidence index

The table links to exact historical files. The [tab-separated inventory](companion-evidence.tsv) pairs every file with a full Git revision and SHA-256 of the file bytes. The digest of the freeze receipt is distinct from the full manifest digest above. The three integrated records are pinned to the merged scientific handoff. The historical projection inputs remain at their original revisions. The [review matrix](../docs/literature/companion-review/evidence.md) records literature locators and reading depth. The three apprenticeship and workforce references added for discussion are cited directly in the manuscript.

| Claim or method | Pinned records |
| --- | --- |
| Prior work | [evidence.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/6c030386a18a2d7f7f0b9c5679ef5727f0d2cb4f/docs/literature/companion-review/evidence.md), [search.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/6c030386a18a2d7f7f0b9c5679ef5727f0d2cb4f/docs/literature/companion-review/search.md) |
| Bibliography and exploratory probe | [MIAYBE_companion_verification.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/docs/literature/MIAYBE_companion_verification.md), [VALIDATION.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/papers/VALIDATION.md) |
| Catalog identities and record digests | [portfolio-pin.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/benchmarks/evaluation/portfolio-pin.json), [instance_index.tsv](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/docs/instance_index.tsv) |
| Priorities | [protocol.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/protocol.yaml), [weights.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/handoff-v0.2.1/weights.json), [README.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/c09903c4cd7f3171d6dea326c2578216ef8f359b/review/priorities/v0.2/handoff-v0.2.1/README.md) |
| Study program | [manifest.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml) |
| Freeze and generator settings | [freeze-receipt.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/1f30786268616947a6d8056e4255ae6f5c421eaa/benchmarks/synthetic/assembly/freeze-receipt.json), [integrated.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/1f30786268616947a6d8056e4255ae6f5c421eaa/benchmarks/synthetic/assembly/integrated.yaml) |
| Advisory scope | [qualification-summary.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/9eeb5a8d094abd170de74890fe73d5c1f56541ad/benchmarks/synthetic/assembly/qualification-summary.json) |
| Execution and limited diagnostics | [summary.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/2124910db2261cd7464c3a0b7471689a4ce1c824/benchmarks/synthetic/execution/summary.json), [frozen-v1-execution.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/2124910db2261cd7464c3a0b7471689a4ce1c824/docs/frozen-v1-execution.md) |
| Information roles | [registry.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/d483738f65b170aa8ac30934ab1db5ab5fd8549c/review/requirements/registry.json), [candidate-information-requirements.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/d483738f65b170aa8ac30934ab1db5ab5fd8549c/docs/candidate-information-requirements.md) |
| Fixture anchors | [registry-links.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/fa21263255215af5ec9f0ad767031b2dd5ee5897/benchmarks/analytical-fixtures/registry-links.yaml) |
| Controlled withdrawals | [results.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/387c0e5b9e6ce055f72cd699ae778194caf18be5/benchmarks/ablation/results.json), [information-ablation.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/387c0e5b9e6ce055f72cd699ae778194caf18be5/docs/information-ablation.md) |
| PI figure protocol and analysis | [companion-figure-protocol.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/24d606ea02c34318ac7be28e4617db046eb61cae/docs/companion-figure-protocol.md), [analyze_companion_figures.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/24d606ea02c34318ac7be28e4617db046eb61cae/scripts/analyze_companion_figures.py), [plot_companion_figures.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/24d606ea02c34318ac7be28e4617db046eb61cae/scripts/plot_companion_figures.py) |
| Scoring, sensitivity and elbows | [methodology-assessment.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/332720693de2450685a3bad5b23041ee6e307ecb/review/miaybe-proposal/methodology-assessment.json), [assess_miaybe_methodology.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/332720693de2450685a3bad5b23041ee6e307ecb/scripts/assess_miaybe_methodology.py) |
| Provisional specification | [provisional-specification.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/2db297c482d02e741b361c14cdc6a263b386927f/review/miaybe-proposal/provisional-specification.json), [reporting-interface.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/2db297c482d02e741b361c14cdc6a263b386927f/review/miaybe-proposal/reporting-interface.json), [assessment.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/2db297c482d02e741b361c14cdc6a263b386927f/review/miaybe-proposal/assessment.json), [legacy-review.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/2db297c482d02e741b361c14cdc6a263b386927f/review/miaybe-proposal/legacy-review.json) |
| Executable model and preservation | [core-contract.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/0da8dccb66098724014f8b0345c24ec0b95a33ed/review/terroir/core-contract.json), [final-assessment.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/0da8dccb66098724014f8b0345c24ec0b95a33ed/review/terroir/final-assessment.json), [integrated-results.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/0da8dccb66098724014f8b0345c24ec0b95a33ed/review/terroir/integrated-results.json), [integrated-feedback.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/0da8dccb66098724014f8b0345c24ec0b95a33ed/review/terroir/integrated-feedback.json) |
| Source layouts | [source-mappings.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/bcec942049663a51118d2d654ad092999f1d90a4/synthetic/miaybe-demo/source-mappings.json), [run_miaybe_demo.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/bcec942049663a51118d2d654ad092999f1d90a4/scripts/run_miaybe_demo.py) |
| Capture interface | [explorer_miaybe.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/3e4a7c25d44206be11dbe9d84683a6bb9ee2c8c2/scripts/explorer_miaybe.py), [miaybe.js](https://github.com/lewiscelllabs/bioprocess-sq/blob/3e4a7c25d44206be11dbe9d84683a6bb9ee2c8c2/explorer/miaybe.js) |
| Compositions | [use-cases.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/65b063ca9979b820f8493dfff053b0fa16409035/review/compositions/use-cases.json), [composition-demonstrator.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/65b063ca9979b820f8493dfff053b0fa16409035/docs/composition-demonstrator.md) |
| Selected portfolio | [miaybe-portfolio-bindings.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/review/terroir/miaybe-portfolio-bindings.json), [miaybe-portfolio-evidence.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/review/terroir/miaybe-portfolio-evidence.json), [run_miaybe_portfolio.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/scripts/run_miaybe_portfolio.py) |
| Integrated handoff | [reuse-assessment.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/review/terroir/reuse-assessment.json), [scientific-reuse-handoff.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/docs/scientific-reuse-handoff.md), [explorer_reuse.py](https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/scripts/explorer_reuse.py) |
| Prototype figure | [feed-trajectories.svg](https://github.com/lewiscelllabs/bioprocess-sq/blob/f0b277fb2224ad7082e83deb0730fbf74efa598f/benchmarks/synthetic/prototype/plots/feed-trajectories.svg) |
| Integrated inventory | [freeze-explorer-summary.json](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/benchmarks/synthetic/assembly/freeze-explorer-summary.json) |
| Analytical alternatives | [README.md](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/benchmarks/analytical-fixtures/README.md) |
| Fixture qualifications | [qualifications.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/benchmarks/qualifications.yaml) |
| Catalog and signature snapshot | [questions.yaml](https://github.com/lewiscelllabs/bioprocess-sq/blob/8b98bfab110e31e664c00c290953e72defa4cb25/catalog/questions.yaml) |

## S8. Catalog and simulator views

![Cumulative distribution and two incidence matrices of candidate requirements.](figures/candidate-incidence.png)

**Figure S1. Distribution and incidence.** A shows the empirical cumulative fraction of parents whose smallest candidate role count is at most the horizontal value. B and C use the parent order of Figure 1, with all instances of each parent grouped in C. Green marks incidence in at least one candidate route. The columns are the 16 proxies in Figure 2, a subset of the 66 roles used in A. Neither presence nor absence measures experimental feasibility. The [instance index](../docs/instance_index.tsv) gives question texts, primary objectives, overlapping domains and design statuses.

| Primary objective | Distinct SQs | SQIs |
| --- | ---: | ---: |
| Association | 43 | 50 |
| Characterization | 34 | 40 |
| Comparison | 18 | 22 |
| Diagnosis | 16 | 32 |
| Explanation | 29 | 34 |
| Forecasting | 14 | 25 |
| Optimization | 35 | 43 |
| Prediction | 14 | 17 |
| State estimation | 8 | 11 |
| Transfer | 10 | 12 |

![Earlier synthetic process trajectories by feed arm, including lactate over time.](../benchmarks/synthetic/prototype/plots/feed-trajectories.svg)

**Figure S2. Historical simulator prototype.** The existing analyst-view display follows the early and late feed arms through time. It illustrates the dependence of a trajectory comparison on the sampling clock and assigned arm. This prototype precedes the integrated freeze. It contributes no observations to the four matched biological instance counts. The [integrated inventory](../benchmarks/synthetic/assembly/freeze-explorer-summary.json) records the later cohort sizes and modality dimensions, and the [assembly guide](../docs/corpus-assembly.md#scientific-and-release-boundaries) describes their dependence and visibility.
