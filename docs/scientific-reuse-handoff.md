# Integrated scientific reuse and manuscript handoff (#287)

**Evidence revision 0.1.0; accepted input commit**
`8b98bfab110e31e664c00c290953e72defa4cb25` (#293, after #294).
MIAYBE 1.0.0-provisional / TERROIR 0.1.0-pilot. This is a scoped
research demonstration, not a release, deployment, real-data validation
or scientific adjudication.

## Reproduce and inspect

Use a full repository checkout and the existing requirements. In the
normal Pages build, select **MIAYBE capture**. The same screen is available
locally via the existing opt-in:

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_explorer.py --lexical-only --miaybe-capture --output /tmp/miaybe.html
python scripts/explorer_reuse.py --check
```

Open the file and choose either registered source mapping. The two approved
public synthetic CSV layouts are one experiment. The hosted build displays
the actual #284 results computed during the build, never a browser simulation.
Inspect original CSV, source mapping/dictionary, actual MIAYBE claim
dispositions and gaps, canonical selected observation versions (including
unit/sample/assay/clock, original/canonical numeric and unit, release state,
source record/hash), observed-grid peak profile and independent comparison.
Both layouts match EVAL-0001 at 8 × 10^6 cells/mL (error zero, tolerance
1e-9); canonical scientific values coincide, provenance differs.

To execute a new **synthetic** submission, choose the registered layout, import
a CSV or enter the six measurements by hand. Explicitly select the qualified
source dictionary or supply the documented local declarations. Browser
checks syntax/shape, identity/grid and missing/invalid numeric values only;
the separate general reporting form remains a #285 draft preview. A new
submission clears the prior verified replay; exact accepted CSV bytes and
metadata can redisplay precomputed evidence. Export **executable synthetic
request** and run the command displayed on the screen:

```sh
python scripts/generate_catalog_explorer.py --lexical-only \
  --miaybe-input /path/to/miaybe-input.json --output /tmp/miaybe-result.html
```

Open the output locally. It contains the actual Python #284 result for that
request, not a user-asserted result or an imported oracle. The backend checks
the same finalized MIAYBE gates, preserves original cell lexemes and
provenance, loads/queries TERROIR, and uses the registered independent
evaluator. Try removing dictionary/context, blanking a measurement, or
changing a measurement: insufficient input abstains, contradictory/invalid
input rejects, and a different eligible profile does not inherit the
accepted reference match. Do not publish or share the local result page
containing submitted rows. The generator rejects local input in hosted mode.
No browser network transmission, arbitrary SQL or result-file import.
The registered interactive route is deliberately SQI-0001 only; other
analytical routes remain executable locally using the existing
[#286 interface](miaybe-portfolio.md) (not a generic new ingestion endpoint).
For all 25 historical attempts, see the linked aggregate evidence and gaps.
No controlled corpus material is loaded into the Explorer; no new numerical
biological targets, oracle payloads or predictions are published. Publication
and deployment remain subject to #14 clearance and maintainer authorization.

## Definitive #99 evidence handoff (subject to PR acceptance)

The [new derived assessment](../review/terroir/reuse-assessment.json) is a
versioned intersection/occurrence analysis of the immutable
[#286 manifest](../review/terroir/miaybe-portfolio-evidence.json),
[#37 conditional projections](../review/miaybe-proposal/assessment.json)
and [methodology/elbow](../review/miaybe-proposal/methodology-assessment.json).
It records SHA-256 pins and the accepted full Git SHA; none of the older
files, settings, curves, figures, specifications, definitions or catalog
identities was overwritten. The build joins all 221 SQs and 286 SQIs by
persistent parent/EVAL IDs, separates the historical structural shared-study
design and public fixture availability from submitted-source qualification,
actual TERROIR query and independent recovery, and shows untested explicitly.
A SQ with one matched child is not necessarily fully answered.

| Evidence level | Result |
| --- | --- |
| Catalog | 221 SQ / 286 SQI; 66 conceptual information roles |
| Historical conditional projection, five-role shortlist | 138 any-instance SQ / 116 all-instance SQ / 150 SQI |
| Historical seven-role candidate elbow | 173 any-instance SQ / 158 all-instance SQ / 214 SQI |
| Historical all eleven defined roles | 208 any-instance SQ / 205 all-instance SQ / 266 SQI |
| Structural TERROIR role capacity (#38) | 23 core, 27 partial, 16 deferred; 24 scoped preservation, 42 untested |
| MIAYBE-first analytical portfolio | 25 distinct SQIs / 25 parent SQs attempted; 14 independently matched, 11 abstained, 261 catalog SQIs untested |
| Demonstrated against full denominator | 14/286 (4.90%) SQI; 14/221 (6.33%) any-instance SQ; 9/221 (4.07%) all-instance SQ |
| Demonstrated against selected denominator | 14/25 (56%) matched; 11/25 (44%) abstained; no forced passes |
| Frozen biological characterization | SQI-0001/0002/0003/0017; 12/12 contextual view pairs (12 vessels each), four overlapping distinct SQIs, not added to 14; matched endpoints unaffected by the two view perturbations |
| Composition examples (#291) | Six advisory use cases; exact constituent SQI/EVAL statuses where available; none is an established composite answer |

The 11 selected abstentions are source-binding/reporting gaps, not
scientific evidence against an SQ or proof that a standard is inadequate:
0004/0012 actual clone/mode and delivered intervention context;
0005 exact procedure/method revision; 0010 linked clone/actual lot/recipe;
0015/0026 qualified native unit; 0016/0018/0022 native unit and actual
culture phase/volume; 0029 actual phase/volume; 0119 native paired
units and actual perfusion phase. Some fixtures historically supported a
formula but not all qualification obligations. The 261 remaining SQIs
are **untested in this pathway**; retain all historical planned, partial,
blocked, verified fixture and corpus statuses independently.

### Reassess reporting necessity, acquisition and the candidate elbow

Across the 25 baseline analytical attempts, satisfied acquisition
occurrences: **897 automatic, 740 existing, 6 derived, 0 external, 0
manual** (1,643 total, including qualified occurrences in abstaining
routes). Four known-manual declaration controls reached validation-ready
with 7, 141, 8 and 61 manual occurrences respectively (217 total); their
qualified-dictionary counterparts required zero manual occurrences.
Removing those dictionaries without documented replacement abstained.
These are repeated, grain-specific occurrences and controls, not
keystrokes, human entry events, time/cost savings or new experiments.
Twenty-seven analytical controls and eight biological controls stay
outside the unique SQI denominator. P001–P004 were used in observed-grid
recovery; P005 and P007 have scoped analytical evidence, particularly
exact partitions and prospective cutoff/release gating. P006/P008–P011
remain context-dependent and underqualified; lack of native measurement
basis blocked six SQIs, executed mode/phase seven, clone linkage three,
method, lot and recipe one each (overlapping gap counts). Manual re-entry
is not necessary for qualified reusable source context; information still
matters even when not manually entered. Missing measurements are not
reporting fields to fabricate.

**Evidence-constrained reassessment:** intersect each unchanged projected
portfolio with the 14 actual matches, and separately count matched cases
whose observed candidate-satisfied role set is contained in that portfolio.
This is not a new portfolio experiment or proof of necessity/minimality.

| Role proxies | Historical projected SQI | Projected ∩ actual matched | Observed used role set contained |
| ---: | ---: | ---: | ---: |
| 0 | 5 | 0 | 0 |
| 5 | 150 | 10 | 11 |
| 6 | 180 | 10 | 11 |
| 7 | 214 | 13 | 14 |
| 8 | 231 | 13 | 14 |
| 9 | 246 | 14 | 14 |
| 10 | 262 | 14 | 14 |
| 11 | 266 | 14 | 14 |

The distinct projections use independent requirement pathways; an observed
role set need not satisfy every projected contextual assumption. At seven
role proxies (nine illustrative burden units), the observed-use set is
contained for all 14 matched cases, but the original model projects just
13 of those cases. This is a useful concordance/discordance signal, not
an empirical elbow or new optimum: selection favors previously executable
fixtures; no systematic role ablation of all 25 or real-world acquisition
cost was performed. Keep the PI-requested historical knee, uniform
canonical weighting, stakeholder score compression/missingness and the
existing sensitivity curves unchanged. Do not select a new reporting
minimum from this selected sample. No MIAYBE or TERROIR standard revision
is warranted: the priority is qualification of source dictionaries,
actual exposure/material/phase/method links and prospective timing; use
qualified alternatives before manual capture. General external semantic
equivalence, physical sample/procedure grain where unreported, true
interventional/forecast transfer and real-data validation remain unresolved.
The scientific manuscript may close its bounded methodology example,
not assert that projected coverage is demonstrated or that untested
instances are unsupported.

## Verification

```sh
python -m unittest discover -s tests -p test_explorer_reuse.py
python -m unittest discover -s tests -p test_portfolio_demonstrator.py
python -m unittest discover -s tests -p test_miaybe_demo.py
python scripts/explorer_reuse.py --check
python scripts/generate_catalog_explorer.py --catalog-source-base \
  https://github.com/lewiscelllabs/bioprocess-sq/blob/$(git rev-parse HEAD)/catalog/ \
  --output /tmp/pages/index.html
node tests/scientific_reuse_browser.cjs /tmp/pages/index.html
```

The normal Pages CI build includes the section without the offline flag.
The existing Playwright workflow exercises hosted navigation and the
new browser smoke tests manual CSV export, actual local build, changed-input
abstention, coverage search, six composition links, responsive display
and no network requests. The operator-only biological rerun requires the
verified #210 bundle; this integration authenticates the accepted #286
aggregate manifest rather than rerunning the controlled bundle.
