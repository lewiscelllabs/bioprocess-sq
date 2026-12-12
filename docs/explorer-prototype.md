# Prototype evidence in the Explorers

Open **Benchmark Explorer → Prototype v1** (`#benchmark-prototype`) in the [standalone build](../explorer/README.md). Follow a context to its SQ, SQI or EVAL and back. The catalog still calls EVAL-0099 and EVAL-0152 planned. The separate synthetic walkthroughs test calculations and abstention. **No prototype context qualifies for M4.** Human review remains pending under #196. Maintainer design acceptance is separate.

## Publication after the forecast correction

The [#230 merge](https://github.com/lewiscelllabs/bioprocess-sq/commit/491a01c171bdf00689bd2088fc4e6aa82b85779e) moved the two scored RCA contexts to separate fixtures. The prototype panel now reports **two FEED contexts**, retaining four measurement plots. The four-context screenshot and audit below describe earlier builds. The two FEED contexts have no matching qualification citation.

Open [EVAL-0008](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark-EVAL-0008) to inspect the observed abstention. The historical counterexample applies only to the censored binding on dataset SHA-256 `b446116111d15af2820ae191f3922cd3ef78c0f7ce00e899f4671e3aac92ff52`. Its replacement (`3e248186e13a34dacb717715c3ad3960737d948b0ac589d4ab5852989fcf54b0`) remains **provisionally unqualified** pending #226. The recorded pass assumes an isolated method without repository or seed access. The finite attack suite cannot establish general non-identifiability. QUAL-0008-FIXTURE does not transfer.

The Explorer treats registered evaluation and execution controls as aggregate-only before reading any rows for display. A browsable metadata card can link to a verified execution by dataset checksum. It contributes no unit totals, previews, group or column statistics, charts or qualification diagnostics. Restricted registry entries still take precedence. The public source CSV remains accessible independently of the Explorer. For FEED numerical uncertainty only magnitude and units pass through. Relative uncertainty could reveal the hidden effect in combination with the magnitude.

Run `python -m unittest discover -s tests -p 'test_explorer_publication.py'` to exercise adversarial CSV values, aliases and extra uncertainty fields. The browser regression scans every file in the hosted directory and the offline HTML for the held-out measurements. After deployment compare the page, review manifest and index to the deployed commit, repeat the disclosure scan and verify the forecast warning, limitations, citations, failures and return links.

## Historical preview

![Chromium preview of the four smoke checks and the measured FEED and MEDIA series](images/prototype-explorer.png)

## Evidence audit on 12 December 2026

The deployed [Pages site](https://lewiscelllabs.github.io/bioprocess-sq/) and review index both reported [fc88f6f](https://github.com/lewiscelllabs/bioprocess-sq/commit/fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d). Chromium opened the interface example, EVAL-0122, SQI-0099, the legacy SQI-0004 fixture and the hosted SQI-0099 review chunk. The downloaded HTML contained the #224 pilot and 29 current qualification records. It lacked the four #204 results. The [V1 pin](https://github.com/lewiscelllabs/bioprocess-sq/tree/95b6d11cb7ebdc3f0b9634b53038e535495b6dfe/catalog) remains 221 SQs, 286 SQIs, 286 evaluations and 52 patterns.

| Evidence at that revision | Scope and interpretation |
| --- | --- |
| Catalog and original fixtures | 25 verified public synthetic passes, 261 planned. #213 shows three proposed interface bindings over two SQIs. Its zero linked executions remain accurate for that example. |
| #224 report and locked inputs | 15 contexts on 12 SQIs, with 12 successful answers, one expected abstention, one interval miss on SQI-0005 and one scorer rejection on SQI-0122. The latter two remain visible. No prototype bindings occur in the report. |
| Template pilot | 13 contexts. Nine overlap #224. The four below add two SQs and two SQIs. The distinct union of fixtures, execution pilot and prototype reaches 28/221 SQs and 28/286 SQIs with some computational evidence, including failures. This count says nothing about eligibility. |
| [Scoped qualification records](../benchmarks/qualifications.yaml) | 29 assessments across 27 SQs and 27 SQIs. Five qualified for a stated scope, 20 limited, three unsuitable and one pending. All human reviews pending. None covers a prototype CSV digest. An assessment of a dataset never upgrades a binding. |

### Context inspection

Fragments work from either generated HTML file. The last column records limitations on using the walkthrough for the frozen question. [#226](https://github.com/lewiscelllabs/bioprocess-sq/issues/226) owns independent scientific review and [#228](https://github.com/lewiscelllabs/bioprocess-sq/issues/228) owns design closeout.

| SQI / EVAL and fragment | Analyst dataset and observed outcome | Limits |
| --- | --- | --- |
| 0099 · `#benchmark-prototype-07036c73a784f5e8` | FEED · 16 randomized runs. Early minus late HPLC titer 0.004624 g/L, nominal 95% Welch interval 0.002385–0.006864 g/L | Limited to this short glucose-limited regime and realized comparison. No independent mechanistic corroboration. |
| 0099 · `#benchmark-prototype-783e2217a9abe231` | FEED_OBS · eight observational runs. Method abstained. | Tests refusal on declared assignment. It cannot support causal recovery or transport of the randomized effect. |
| 0152 · `#benchmark-prototype-fd57dbf5000fcc38` | MEDIA · eight runs with both lactate routes. Recorded rubric result matched. | Unsupported for the frozen event. The scenario, temporal order and randomized corrective trial do not meet the design. Keep #203 and #209 open. |
| 0152 · `#benchmark-prototype-7c8a66c70e7a913b` | Same eight runs with one route withheld. Method abstained. | Titer route and decision rule also change. This comparison cannot isolate loss of evidence. |

**Other contexts.** QUAL-0008-FIXTURE names neither forecast context. The [#226 counterexample](https://github.com/lewiscelllabs/bioprocess-sq/blob/156cba7c17772090c1b89413c35d1412c7ff02d4/docs/scientific-review-226-v1.md) disputes the insufficiency claim for the censored origin. Keep the computational abstention, exclude it from scientific use and withhold its disputed rationale. SQI-0004 measures association only. Its fixture remains unsuitable for intervention. Main flags a unit conflict on the historical SQI-0005 context. [#230](https://github.com/lewiscelllabs/bioprocess-sq/pull/230) aligns the declared unit with the SQI. The distinct sampling failure persists.

## Reference and revision policy

[The adapter](../scripts/explorer_prototype.py) verifies an ordered digest of the reviewed manifest, protocol, bindings, references, pilot output and implementation inputs, then checks each manifest file by hash. It compares frozen intent and reciprocal plans against the build and checks registry restrictions. A missing or changed input withholds the combined view. A template pilot rewrite, even for rounding, requires explicit review before accepting a new digest. The submitted source SVGs are never browser inputs.

| Reviewed inputs | Behavior |
| --- | --- |
| Main `fc88f6f` · digest `6ad4fd6426d0…` | Display measurements and smoke outcomes. Withhold the disputed original prototype property claims. |
| Correction [9fb87d5](https://github.com/lewiscelllabs/bioprocess-sq/commit/9fb87d52cddf4d6daa447af3f8a7104561116acc) · digest `c88fabe4effb…` | Read the corrected property statuses and public basis from the joint contract. Show numerical uncertainty separately from the method interval. The correction preview below is a local compatibility test. |

![Local Chromium preview with the proposed corrected reference and cross-dataset warning](images/prototype-correction.png)

Resolve each result by binding, context, version, SQI, EVAL, dataset and reference before projecting. The report hash and source checks protect the separate execution pilot. Its copied properties must agree with the joint reference where applicable. The reference manifest owns the three property judgments. The qualification rubric owns its advisory decision within its own scope. A property citation only links to a unique current assessment on the corresponding SQI and EVAL, with versioned navigation and a digest comparison. No decision propagates.

Seven corrected citations point to matching legacy fixture bytes. Both FEED citations point to the four-run `stub-FEED`. QUAL-0099-FEED is unsuitable. QUAL-0099-CONFOUNDED supports an argument for abstention and is more permissive on correctness than the corrected numerical reference. The validator warning remains visible. Neither citation qualifies any prototype run. MEDIA has no citation. Do not infer an association by shared SQI, row order or a similar study name.

## Plot and disclosure inspection

- The original FEED trajectories connect both lactate assays at identical times. The public plot uses the probe alone. Only the early arm has 24 h observations. Lines connect measured points and retain near-zero negative readings. [#232](https://github.com/lewiscelllabs/bioprocess-sq/issues/232) tracks upstream issues.
- The original titer legend conflates route with arm color. The new scatter uses HPLC alone and consistent arm colors. The MEDIA source marks candidate membership. The browser shows block and measured titer only. The original availability plot and row clocks agree on HPLC sampling at 72 h and release at 96 h.
- Never serialize the entire reference or prototype summary. Free text in uncertainty, controls and context rationales can reveal withheld answers. Exclude raw IDs, partitions, label columns, scorer settings, derivations and agreement text. The new projection emits no categorical prediction or scalar error paired with its estimate. Existing [public fixture clearances](explorer-compatibility.md) are unchanged.
- Review output never feeds the evaluated method. Tests inject excluded columns and inspect actual analyst bundles. Declared candidates and a method decision rule are analyst inputs. Scoring criteria and answer keys are separate. Context names and the sampling grid can still cue a method. Treat these as trusted built-in demonstrations with no adversarial isolation claim.

## Verification and deployment

Use the [reproduction commands](explorer-compatibility.md#repeat-locally). Run the following additional checks from the repository root. Run writers and the full suite in a disposable checkout because historical tests rewrite local fixtures or SVG formatting.

```sh
python scripts/generate_portfolio_pin.py --check
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/run_evaluations.py --check
python scripts/execution_coverage.py | diff -u benchmarks/execution/coverage.csv -
python scripts/run_template_pilot.py
python scripts/run_benchmarks.py
python scripts/run_characterization_benchmarks.py
```

The [tested code revision](https://github.com/lewiscelllabs/bioprocess-sq/commit/3514e78ed5d8c5ab399c534c69763f1ed7b39944) has tree `136203bc87b4a07af839f0ac3af66dfedc9b6565`. Applying the same code to #230 at `9fb87d5` gave local tree `40a825fa41b26dd39819063617a5ffadb100fc00`.

Local Python 3.12.16, NumPy 2.3.5, Playwright 1.58.2 and Chromium 143. Main reproduced the locked execution report exactly, preserved both failures and passed 13/13 template expectations, 14/14 acceptance and 11/11 characterization checks. All four prototype results were identical. Replaying the older fixtures changed floating-point text on legacy forecasts and five characterization instance fingerprints. No historical outputs were replaced. Both input revisions passed catalog, summary, pin, interface, evaluation, prototype and execution coverage checks. The correction still reports the qualification warning and context ambiguity above.

The [browser regression](../tests/corpus_browser.cjs) captures the overview and interval beside the existing pilot screenshot. Offline and local Pages builds exercised all four return paths, a missing fragment, qualification links, review scope, the disputed control and disclosure across 511 files per revision. Widths were 320, 390 and 1280 px. The hosted private form test intercepts handoff without submitting. Review tests also exercise a historical packet and large chunks.

**Historical recheck.** [The #237 deployment passed](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7656679435). For that revision, record the Actions run and compare the deployed header and review SHA to that commit. Verify the public queue against its manifest, revisit the four fragments and the two unsuccessful executions, inspect which reference revision is active, then repeat the legacy fixture and private handoff checks without submitting. This inspection does not authorize #55 acceptance, corpus generation or M4 use.
