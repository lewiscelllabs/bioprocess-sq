# Verification and visual inspection

[Review matrix](README.md) · [Findings](findings.md) · [Manifest](manifest.yaml)

## Final merged evidence

On December 12, 2026 (US Eastern), I compared the [#241 merge](https://github.com/lewiscelllabs/bioprocess-sq/commit/6da6531156a6dc0cc10466c5c687445e45a794c8) with [the head reviewed by #226](https://github.com/lewiscelllabs/bioprocess-sq/pull/241#issuecomment-7664460228). Both resolve to tree `7b74d07814f56164da9c22b52f11386568fd7825`. The first parent of the #241 merge is the interim #234 merge. The [manifest](manifest.yaml) pins the interim manifest checksum, the independent review, both revisions, 75 artifact checksums and separate deployment evidence. The results below supersede the historical candidate checks.

| Finding | Evidence at the merged revision | Decision boundary |
| --- | --- | --- |
| Disclosure | The audit passed the free-text and citation challenges. Neither serialized public object paired a magnitude with a relative share in fields or prose. The old MEDIA cue was absent. | Preserve the restricted evidence and aggregate-only forecast view. |
| Forecast | The original targets matched. Reverse and cyclic permutations each changed 40/40 targets at equal day-0 inputs. Adding day 3 broke equality. The reverse pair gives a 0.41947 mM worst-case RMSE bound. | Individual point recovery under the stated observation model with side channels closed. The legacy control still fails the shortcut challenge as intended. |
| RCA | The matched investigation retained four rows, zero trial rows and unchanged assignments and endpoints. The fixed rule abstained after removal. Removing the trial alone still yielded an answer. The independent review confirmed the correction to the public classification. | Three candidates precede timing, two remain afterward. The trial confirms or vetoes. Count one rubric refusal separately from two permitted-data ambiguities. |
| Suitability | The replacement forecast remains pending. Seven of 15 execution contexts have exact data citations. The audit reported no cross-dataset links. Three ambiguous joins and the permissive confounded FEED rating remain visible. | Use the reference record for partial correctness. Do not transfer assessment by SQI. |

**Reproduction.** Use the merged evidence commit for the following commands and the [browser checks](#what-the-browser-showed). Run the updated review tests in the final review PR with full Git history.

```sh
python scripts/validate_catalog.py
python scripts/generate_portfolio_pin.py --check
python scripts/validate_corpus_interfaces.py
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/prototype_contract.py
python scripts/audit_walkthrough_controls.py > /tmp/diagnostic.json
python scripts/certify_non_identifiability.py
python scripts/execution_coverage.py | diff -q benchmarks/execution/coverage.csv -
python scripts/run_evaluations.py --output /tmp/replay.json
PYTHONPATH=tests python -m unittest discover -s tests
```

All validators, coverage comparison and 384 tests on the merged evidence passed. The reference reader emitted its existing unclosed-file warning. The prototype test rendered local SVGs, which were discarded. The review PR passed 15 tests with `python -m unittest tests.test_design_review`, including checks of the reviewed tree, 22 input lock entries, 35 report input hashes and all 15 execution and result fingerprints. The report and prototype digests match #226.

**Replay limitation.** Python 3.12.16 and NumPy 2.3.5 reproduced all 15 manifests and decisions from Python 3.12.3 and NumPy 2.5.5. The maximum absolute numeric difference was below 2.51 × 10⁻¹⁵. The interval miss and scorer rejection remained visible. The replay file differs bytewise. [#231](https://github.com/lewiscelllabs/bioprocess-sq/issues/231) tracks that operational limitation.

**Explorer.** Chromium passed the local offline and hosted checks across 511 files and the offline widths of 320, 390 and 1280 px. I inspected the overview and failure details. The dashboard still displays 27/221 SQs and 27/286 SQIs with results, two mixed outcomes and zero linked production studies. After [deployment](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49063248787), the live entry page and review index both identified the #241 merge. The index matched the local hosted index byte for byte. The public benchmark object matched across all three builds, hashed as SHA-256 of UTF-8 Python JSON with sorted keys, default ASCII escaping and compact separators. The live comparison covered the entry page and index only.

## Interim review history


## Integrated recheck

### Dashboard and scientific disposition

**Verified on December 12, 2026.** [#243](https://github.com/lewiscelllabs/bioprocess-sq/commit/5bff82c1001c94f7b13c328925585ab1ea16ff73) merged with the #242 audit. [Pages deployment](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49050157065) succeeded. The [live dashboard](https://lewiscelllabs.github.io/bioprocess-sq/#benchmark) and [review index](https://lewiscelllabs.github.io/bioprocess-sq/review/index.json) identified the merge. The index matched the local hosted build exactly. The only HTML difference was `built_at`. Recomputing SHA-256 from the sorted compact benchmark JSON reproduced the [manifest](manifest.yaml) digest in the live, hosted and offline builds.

| Population | Distinct SQs | Distinct SQIs | Interpretation |
| --- | ---: | ---: | --- |
| Frozen | 221 | 286 | 52 patterns. The 250 planned, 33 partial and three unsupported assignments partition instances. |
| Historical fixture results | 25 | 25 | An outcome on a fixture belongs to that fixture. |
| Execution pilot | 12 | 12 | 15 contexts, 13 successes including one abstention, two failures, seven exact-data citations. Eleven SQIs also have fixture results. |
| FEED walkthroughs | 1 | 1 | Two additional contexts on one additional instance, zero M4 qualifications. |
| Recorded union | 27 | 27 | 25 + 12 − 11 + 1. No linked production studies. A pass and a failure can coexist. |

I inspected the overview and failure detail. SQI-0005 has a failed interval and a limited assessment on a different dataset. SQI-0122 has a pass and a scorer rejection. The forecast refusal is provisional. The 29 qualification records include five scoped records on four unique SQIs. Neither stub FEED assessment transfers to the prototype. The checks covered keyboard navigation, pinned links, failed and unsupported details, unavailable previews, revision drift and simulated stale evidence. #227 and #232 are closed within their stated boundaries.

**#241 compatibility.** I combined [c04e3b9](https://github.com/lewiscelllabs/bioprocess-sq/tree/c04e3b9f6ef19a5412665a6c94035b7491262b08) with the dashboard in a disposable checkout. Only the changelog conflicted. The two audit changes combined automatically. This local tree has no release or deployment status. The public digest changed with the inputs, while the counts, protection and eligibility above held. The [#226 scientific disposition](https://github.com/lewiscelllabs/bioprocess-sq/pull/241#issuecomment-7663010411) applies to that specific candidate.

- The combined audit reports zero retained trial rows, zero changed assignments or endpoints, fixed-rule refusal and no cross-dataset qualification links. The [separate check](#separate-repair-check) reproduced 36 unchanged cells. #226 independently reports 112 invariant withheld-cell perturbations.
- The two-world test again changed 40/40 targets with a lower bound of 0.41947 mM. The candidate helper still reports equality with day 3 exposed. The helper needs the independent projections already used in the scientific check.
- Both public contract objects still contain relative scale in prose. The Explorer omits it and protects the forecast card. The reduced RCA projection retains the legacy flag and omits the narrower scope. These findings at the interim head were [resolved in the merged revision](#final-merged-evidence).

**Reproduction.** Run in a clean checkout of the #243 merge. For the local comparison only, run the optional block in a separate disposable checkout at that same commit. The tree ID and candidate hashes are in the manifest.

```sh
# Optional compatibility tree only
git merge --no-commit c04e3b9f6ef19a5412665a6c94035b7491262b08
# Only CHANGELOG.md conflicted in this comparison
git restore --source=HEAD --staged --worktree CHANGELOG.md
git write-tree
```

```sh
python scripts/audit_walkthrough_controls.py > /tmp/diagnostic.json
sha256sum /tmp/diagnostic.json
python scripts/prototype_contract.py
python scripts/validate_evaluation_contract.py
python scripts/execution_coverage.py | diff -q benchmarks/execution/coverage.csv -
PYTHONPATH=tests python -m unittest tests.test_walkthrough_audit tests.test_explorer_publication tests.test_explorer_prototype tests.test_explorer_corpus tests.test_control_fixtures tests.test_prototype_contract tests.test_execution tests.test_benchmark_index tests.test_explorer_progress
python scripts/validate_catalog.py
```

The focused runs passed 65 tests on #243 and 81 on the combination. The progress test imports a sibling module and needed the tests directory on the import path. Both coverage files matched. Retain the three ambiguous joins, permissive confounded qualification warning and [#231](https://github.com/lewiscelllabs/bioprocess-sq/issues/231) replay limitation. Neither alters the scoped #226 decision.

I repeated the [browser commands](#what-the-browser-showed) with separate output paths for both trees, including the 511-file check and 320, 390 and 1280 px layouts. The [serialized evidence probe](#publication-and-audit) passed on all four local HTML files and the deployed entry page. I also reran the browser check with the downloaded live HTML and review index over locally built chunks. I did not download all live chunks. Scientific Review passed against the historical demonstration packet in both builds. No submission was sent.

```sh
python scripts/generate_review_packets.py review/example-review-manifest.yaml --preflight --compare-to 8707f3da1c16b40dd6fcb59828c3884ec3ce2dbf > /tmp/review.json
node tests/scientific_review_browser.cjs /tmp/off228.html /tmp/review.json /tmp/reviewcaptures
# In the #234 checkout
python -m unittest tests.test_design_review
git diff --check
```

## Historical checks by revision

These results explain the changes that led to the present decision. The #241 pairing supersedes the earlier timing failure. #240 resolved the Explorer disclosure. The combined audit above supersedes failures from running either earlier audit alone.

### Publication and audit

**Explorer protection verified for the reviewed inputs.** [#240](https://github.com/lewiscelllabs/bioprocess-sq/commit/e7f25239dfaddb6b55214fdda94dbfafa35e4e4e) suppresses the preview, derived statistics and CSV path. The warning now depends on the dataset digest. [#242](https://github.com/lewiscelllabs/bioprocess-sq/commit/5ab3f3af1e9f1a1639eacb8844eac3436ee877fa) requires a protected card and checks relative uncertainty in prose. Each merge matches its final head tree. Neither changes the #233 benchmark tree. The [earlier exposure](#independent-review-merged) remains part of the history.

**Upstream state at #242, before #241.** The revised audit detects a magnitude paired with relative scale in both fields and prose in the contract projection and prototype summary. The latter still has an obsolete MEDIA cue. These observations apply to the upstream objects. I found neither the relative field nor the tested percentage phrase in the serialized Explorer. Remove both channels before reusing the upstream objects. A targeted text check cannot certify arbitrary new prose. Public repository access also remains outside the closed forecast model.

**Deployment.** On December 12, 2026 the [live page](https://lewiscelllabs.github.io/bioprocess-sq/) catalog links and [review index](https://lewiscelllabs.github.io/bioprocess-sq/review/index.json) agreed on [#240](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49020800028). I repeated the checks after [#242 deployment](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49049299997). Both sources advanced to `5ab3f3af1e9f1a1639eacb8844eac3436ee877fa`. Neither live entry page contained any of the 80 held-out day-3 or day-5 tokens or the tested scale phrase. The live #242 HTML and review index matched the local hosted files byte for byte. The [manifest](manifest.yaml) separates deployment pins from the reviewed source. The probe below passed on the live HTML and both local builds. The local browser regression also scanned the hosted review files. Live checks were limited to the entry page and review index.

**Denominators and limits.** The 15 execution records span 12 evaluations, with 13 passes and two failures. Seven citations agree on reference linkage, SQI, EVAL and dataset. The replacement forecast passed by abstaining and has no qualification link. The 25 historical fixtures, the 26 browsable dataset cards (one metadata-only), the execution records and the two FEED contexts count different things. Keep the mapped 221 SQ and 286 SQI denominators. The prototype panel I inspected still shows one SQ, one SQI, zero M4 qualifications, arm-dependent timing and the 72/96 h harvest/release distinction. The typed digest, alternatives and execution coverage were unchanged. Three ambiguous joins and the permissive confounded assessment persist. This check predates #243.

**Historical controls at #242.** The #242 audit reproduced all 40 changed targets at fixed inputs and the 0.41947 mM two-assignment bound. The [trial timing challenge](#trial-timing-challenge) still flips the reduced decision on both source files. The eight trial rows, 12 changed outcomes and four changed allocations disqualified that earlier pair. Keep the earlier execution replay discrepancy open.

At the #242 merge the 63 focused tests below passed. The 13 review tests passed on the draft. I repeated the [build and browser commands](#what-the-browser-showed) with suffix 242. Both passed across 511 files and the 320, 390 and 1280 px offline widths.

```sh
python scripts/audit_walkthrough_controls.py > /tmp/diag242.json
sha256sum /tmp/diag242.json
python scripts/prototype_contract.py
python scripts/validate_evaluation_contract.py
python scripts/execution_coverage.py | diff -q benchmarks/execution/coverage.csv -
python -m unittest tests.test_walkthrough_audit tests.test_explorer_publication tests.test_explorer_prototype tests.test_explorer_corpus tests.test_control_fixtures tests.test_prototype_contract tests.test_execution tests.test_benchmark_index
# From the draft
python -m unittest tests.test_design_review
```

<details>
<summary>Serialized evidence probe for the reviewed revision</summary>

Run from the #242 checkout with the offline, hosted and downloaded live HTML paths as arguments to Python. The checks concern the pinned controls and counts. Reconcile new inputs before relying on them for a later design.

```python
from collections import Counter
import csv, json, re, sys
from pathlib import Path
with open("benchmarks/evaluation/fixtures/censored-forecast/runs.csv") as stream:
    hidden = {r[k] for r in csv.DictReader(stream) if r["split"] == "test"
              for k in ("day3_lactate", "day5_lactate")}
for path in sys.argv[1:]:
    html = Path(path).read_text()
    assert not any(token in html for token in hidden)
    assert not re.search(r"share_of_estimand|\d\s*(?:%|percent)\s+of\s+(?:the\s+)?(?:effect|estimand)\b", html, re.I)
    match = re.search(r'<script id="catalog-data" type="application/json">(.*?)</script>', html, re.S)
    data = json.loads(match[1])["benchmark"]
    card = data["datasets"]["fixture-censored-forecast"]
    assert card["distribution"] == "aggregate-only" and card["available"]
    assert card["columns"] == {} and card["unit_count"] is None
    assert not {"preview", "path", "headers", "groups", "chart_rows", "row_count"} & card.keys()
    groups = data["execution_pilot"]["by_evaluation"]
    runs = [x for g in groups.values() for x in g]
    origin, = [x for x in runs if x["dataset"] == card["sha256"]]
    assert origin["provisional"] and not origin["disputed"] and not origin["related"]
    assert origin["source"] == "method_abstained" and origin["qualification"] == "pending"
    assert len(groups) == 12 and Counter(x["status"] for x in runs) == {"verified-pass": 13, "verified-fail": 2}
    links = [x["related"] for x in runs if x["related"]]
    assert len(links) == 7 and all(link["same_data"] for link in links)
    pilot = data["prototype"]["contexts"]
    assert len(pilot) == 2 and not any(x["related"] for x in pilot)
    rows = data["shared_study_plan"]["mappings"]
    assert len({x["sq_id"] for x in rows}) == 221 and len({x["sqi_id"] for x in rows}) == 286
    assert Counter(x["mapping_status"] for x in rows) == {"planned": 250, "partial": 33, "unsupported": 3}
    print(path, "protected", len(hidden), "tokens checked")
```

</details>

### Separate repair check

[Candidate #241](https://github.com/lewiscelllabs/bioprocess-sq/tree/c04e3b9f6ef19a5412665a6c94035b7491262b08) is outside the merged decision. I reproduced the [independent hold recommendation](https://github.com/lewiscelllabs/bioprocess-sq/issues/228#issuecomment-7663017710) without changing either branch.

- **RCA passes in isolation.** The same file feeds both bindings. The method, endpoint and decision options agree. All 36 retained cells across four investigation rows match, and no trial rows enter the reduced projection. Changing T01 as above left the reduced bundle and abstention unchanged. Only the rubric-specific insufficiency claim is supported.
- **Forecast helper fails its positive control.** The independent reconstruction changes all 40 targets at fixed restricted inputs. In contrast, the candidate helper copies the first comparison input and ignores the second permitted column. It also reports identical inputs when day 3 is available, although the linear predictor then has RMSE below 2 × 10⁻¹⁵ mM. Rebuild both complete inputs and require the helper to detect the exposed predictor or reject the inconsistent request.
- **Separate audit versions before the combined check.** The candidate's own audit reads the removed preview and raises `KeyError`. The unmodified #242 audit run against the candidate omits its required withholding step and raises `ValueError`. I ran the candidate's row-aware checks and called #242's disclosure function separately. The structured share and obsolete cue are gone, but the prose still supplies the relative scale in both objects. Preserve both audit fixes, reconcile reference flags and case descriptions, and rerun against the actual merge.

<details>
<summary>Isolated candidate check</summary>

Run the following Python from the pinned candidate checkout with the #242 checkout alongside it as `../review242`. Also run `python scripts/certify_non_identifiability.py` to compare the day-3 positive control. These diagnostics print findings without refreshing any data.

```python
import json,sys,importlib.util
from copy import deepcopy
from pathlib import Path
from dataclasses import replace
sys.path.insert(0, str(Path.cwd()/'scripts'))
import audit_walkthrough_controls as candidate
import certify_non_identifiability as cert
from run_template_pilot import read_rows, withhold_rows, build_analyst_bundle
from evaluation_templates import rca_evidence_rubric as rule
spec=importlib.util.spec_from_file_location("updated", "../review242/scripts/audit_walkthrough_controls.py")
updated=importlib.util.module_from_spec(spec)
spec.loader.exec_module(updated)
docs=candidate.load_contracts()
t,r=docs["templates.yaml"],docs["references.yaml"]
print(updated.disclosure(t,r))
bindings={x['id']:x for x in t['bindings']}
templates={x['id']:x for x in t['templates']}
forecast=bindings["BIND-0008-censored-origin"]
print(candidate.forecast(forecast,templates[forecast["template"]]))
for cols in [['day0_lactate'],['day0_lactate','day3_lactate']]:
    w=cert.ambiguity_witness('benchmarks/evaluation/fixtures/censored-forecast/runs.csv',cols,'day5_lactate',('day3_lactate',))
    print(cols,w['analyst_input_identical'],w['targets_changed'])
a,b=[bindings["BIND-0152-"+s] for s in ("full-evidence","evidence-removed")]
assert a["dataset_ref"]==b["dataset_ref"]
print(candidate.rca(a,b,templates))
def project(binding,rows):
    return build_analyst_bundle(binding,templates[binding["template"]],withhold_rows(binding,rows)[0])[0]
rows=read_rows(a['dataset_ref'])
x,y=project(a,rows),project(b,rows)
source={row[x.unit_key]:row for row in x.train}
assert all(row.items()<=source[row[x.unit_key]].items() for row in y.train)
print(len(x.train),len(y.train),sum(len(row) for row in y.train))
mutated=deepcopy(rows)
trial=next(row for row in mutated if row['run']=='T01')
trial['feed_deviation_hour']=trial['excursion_onset_hour']
z=project(b,mutated)
assert y==z and rule(y)==rule(z) and rule(y).abstained
print("unchanged")
```

</details>

### Independent review merged

[Merge #233](https://github.com/lewiscelllabs/bioprocess-sq/commit/8931fe050d390140ef8f857915267d92df2c5d41) adds exactly the review and two diagnostic scripts to the #239 tree. All three files match [review 1.2](https://github.com/lewiscelllabs/bioprocess-sq/tree/5367ef45340a34b37df5128892d12207c295a798). The merged diagnostic produced byte-identical JSON to the #239 replay. The [manifest](manifest.yaml) pins its digest. This completes the critique for these inputs. The later #226 disposition supersedes that recommendation for the paired example.

The two compatible forecast assignments imply at least 0.41947 mM RMSE in **one or both** for any common prediction. This bound applies only to the restricted inputs. In RCA, the trial contrast tests the constructed intervention. Shared assay noise, pooled incidents and the retained trial rows prevent attribution of an individual cause or a clean comparison of evidence sets. The pre-specified decision options agree even though the observation options differ. No broader simulation is required to fix this pairing.

**Disclosure extends beyond the preview.** The local hosted and offline builds at #233 and both live revisions (#239 and #233) each embedded 20 complete held-out rows. Both day 3 and day 5 means match the full 120 runs and differ from the 80 training runs alone. Each histogram counts 120 observations. Hiding preview rows alone would still disclose held-out aggregate information. This does not establish recovery of every individual target. The [publication recheck](#publication-and-audit) supersedes this finding for corrected builds. The underlying numerical pair and MEDIA summary need their own checks.

At #233 the 43 focused tests below passed. The execution coverage file matched, the typed digest and alternatives were unchanged and the qualification warnings persisted. I ran the seven historical arithmetic checks only from the #237 checkout, using the merged script. All passed. The eleven draft regression tests passed, including merge identity, checksum and population checks.

```sh
python scripts/audit_walkthrough_controls.py > /tmp/diag233.json
sha256sum /tmp/diag233.json
python scripts/prototype_contract.py
python scripts/validate_evaluation_contract.py
python scripts/execution_coverage.py | diff -q benchmarks/execution/coverage.csv -
python -m unittest tests.test_control_fixtures tests.test_prototype_contract tests.test_explorer_prototype tests.test_explorer_corpus
# With review and original pointing to #233 and #237 checkouts respectively
(cd "$original" && python "$review/scripts/check_walkthrough_references.py")
# From the draft
python -m unittest tests.test_design_review
```

I repeated the [browser commands](#what-the-browser-showed) with output suffix 233. Both passed across 511 files and three offline widths. To check the population behind the published statistics, run the following inside the [preview probe](#correction-candidate) loop after loading each benchmark payload, also testing a separately downloaded live index. These are diagnostics of the historical exposure. A corrected metadata-only card should omit the columns entirely.

```python
    import math, statistics
    with open("benchmarks/evaluation/fixtures/censored-forecast/runs.csv") as source:
        rows = list(csv.DictReader(source))
    for key in ("day3_lactate", "day5_lactate"):
        c = data["datasets"]["fixture-censored-forecast"]["columns"][key]
        all_values = [float(r[key]) for r in rows]
        training = [float(r[key]) for r in rows if r["split"] == "train"]
        assert c["numeric"] == sum(c["bins"]) == len(all_values) == 120
        assert len(training) == 80
        assert math.isclose(c["mean"], statistics.mean(all_values))
        assert not math.isclose(c["mean"], statistics.mean(training))
```

**Deployed revision.** On 12 December 2026 I checked the catalog links and review index before and after [deployment of #233](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49020223534). Both advanced from #239 to the #233 merge. The preview result stayed at 20 and False. The manifest records separate SHA-256 values for the latest live HTML and review index. The unchanged browser results do not clear the preview and summary failures.

### Trial timing challenge

**Changing one corrective-trial timestamp switched the reduced decision from abstention to an answer.** I moved T01’s feed deviation to the excursion time in memory. The four investigation rows and the rule stayed fixed. This happened on both source files under both the full and reduced decision contexts. Those four checks are sensitivity tests on the same construction, not four independent experiments. The masked rows lose their cohort selector and enter the precedence check. One trial observation can therefore disqualify a candidate even though the intervention is supposed to be withheld.

Filtering trial rows before projection produced identical four-row inputs, evidence and abstentions under the same perturbation. The #241 pair shows that invariance. It does not prove that withholding trial evidence alone forces abstention when the second assay remains available. The following assertions reproduce the **historical** defect at the #233 merge only. They should not constrain a corrected implementation to keep it.

```sh
PYTHONPATH=scripts python - <<'PY'
from copy import deepcopy
from dataclasses import replace
from evaluation_contract import load_contracts
from evaluation_templates import rca_evidence_rubric
from run_template_pilot import build_analyst_bundle, read_rows

doc = load_contracts()["templates.yaml"]
bindings = {b["id"]: b for b in doc["bindings"]}
templates = {t["id"]: t for t in doc["templates"]}
full = bindings["BIND-0152-full-evidence"]
reduced = bindings["BIND-0152-evidence-removed"]

def project(binding, rows):
    return build_analyst_bundle(binding, templates[binding["template"]], rows)[0]

for source in (full, reduced):
    rows = read_rows(source["dataset_ref"])
    changed = deepcopy(rows)
    trial = next(r for r in changed if r["run"] == "T01")
    assert trial["cohort"] == "corrective"
    trial["feed_deviation_hour"] = trial["excursion_onset_hour"]
    for context in (full, reduced):
        original = project(context, rows)
        for strict in (False, True):
            def view(data):
                if strict:
                    data = [r for r in data if r["cohort"] == "investigation"]
                masked = project(reduced, data)
                return replace(original, train=masked.train, columns=masked.columns,
                               predictor_columns=masked.predictor_columns)
            a, b = view(rows), view(changed)
            x, y = map(rca_evidence_rubric, (a, b))
            assert x.abstained and x.label is None
            if strict:
                assert len(a.train) == 4 and a == b and x.evidence == y.evidence
                assert y.abstained and y.label is None
            else:
                assert len(a.train) == 12 and x.evidence != y.evidence
                assert not y.abstained and y.label is not None
PY
```

### Prior control and architecture checks

[Merge #230](https://github.com/lewiscelllabs/bioprocess-sq/commit/491a01c171bdf00689bd2088fc4e6aa82b85779e) matches its reviewed head tree. [Merge #239](https://github.com/lewiscelllabs/bioprocess-sq/commit/aba64820b54e6ae3199002fa98867666247618c0) matches its final head and preserves the entire #230 benchmark tree. I repeated the [control probes](#correction-candidate) and [review 1.2 diagnostic](#independent-critique) on both merges. Replaying it adds no independent reviewer.

- All 40 forecast targets can change while the method input stays fixed. The unchanged RCA decision rule abstains under masking on either source but retains all eight trial rows. Strict removal on a single source also abstains. Removing the trial alone does not. The two committed files differ in 12 outcomes and four assignments. Freeze investigation rows and thresholds before attributing the contrast to evidence loss.
- I repeated [both builds and browser checks](#what-the-browser-showed) with output suffixes 230 and 239. Both passed the 511-file check and offline widths. The separate preview probe returned **20 and True** on each #230 build and **20 and False** on each #239 build. #239 removes the percentage from the numerical pair in the adapter. Neither serialized HTML included the percentage key or its original phrase on #239. The underlying public projection and summary still pair magnitude and percentage. The summary retains the MEDIA cue. Restrict downstream reuse. The browser checks miss the generic preview.
- I inspected the #239 plot panel. It shows two FEED contexts (1/221 SQs, 1/286 SQIs, zero M4), the 72/96 h distinction and the missing late-arm 24 h point. MEDIA remains illustrative. Stub comparisons transfer no qualification. Retain three ambiguous qualification joins and the permissive 0099 assessment below. This observation predates the #236 dashboard.
- The [typed example](#architecture-candidate) reproduces the original slice hash on merged #239. Ten assays support four linked outcomes in two vessels. Premature release and damaged joins are rejected. The h24 counts are 8/8 versus 0/8 randomized and 4/4 versus 0/4 observational. Both methods see assignment and use all cohort runs. Two clones span both campaigns. The two supported routes and two exclusions remain unchanged.
- All 15 execution pass flags matched the committed report, including two expected failures. The local replay hash differs from the committed file and matches the earlier local #230 replay. The environment discrepancy remains under #231. Nine overlapping bindings leave 19 distinct bindings across 14 SQIs. The two prototype contexts are already counted.

**Live deployment checked separately on 12 December 2026.** The [Pages site](https://lewiscelllabs.github.io/bioprocess-sq/) catalog links and [review index](https://lewiscelllabs.github.io/bioprocess-sq/review/index.json) both identified [#230 deployment](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49018624756). Running the preview probe on the live HTML returned 20 and True. After [#239 deployment](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49019296046) both sources advanced to `aba64820b54e6ae3199002fa98867666247618c0`. The same live HTML probe returned **20 and False**. The numerical pair disappeared from the adapter while the held-out rows remained public. No worker leakage was established by this public disclosure probe.

At #239 the following validators and **173 focused tests** passed with the existing reference-reader ResourceWarning. Separately, `python -m unittest tests.test_design_review` passed nine review checks on the draft, including historical input hashes, ordered Explorer digest, retained control populations and pilot overlap.

```sh
python scripts/prototype_contract.py
python scripts/validate_prototype.py
python scripts/validate_evaluation_contract.py
python scripts/run_evaluations.py --output /tmp/replay239.json
python -m unittest tests.test_control_fixtures tests.test_explorer_prototype tests.test_explorer_corpus tests.test_execution tests.test_evaluation_contract tests.test_prototype tests.test_prototype_contract
```

### Historical Explorer baseline

The [merged tree](https://github.com/lewiscelllabs/bioprocess-sq/tree/7963867c76169f8416ab9b60a7601b64ed39f470) passed **305 tests** with this review overlaid, including seven review regressions. The tests pin the baseline, compare the unchanged catalog, schema and benchmark trees through #237 and verify the merged file checksums. Use a disposable full checkout. Unmerged heads below are separate observations and are never prerequisites for main's CI.

- At #235 I repeated the catalog, summary, portfolio, interface, entity, mechanism, contract, prototype, qualification, execution and coverage checks below. Legacy and template replays retained 14/14, 11/11 and 13/13 expected decisions with the same sidecar and floating-point qualifications.
- At #237 I repeated catalog validation, the pin check, contract and prototype validation and exact execution replay. Both expected failures remained. The submitted Explorer head and the merge have the same tree. On each, `python -m unittest tests.test_explorer_prototype tests.test_explorer_corpus tests.test_execution` passed 21 tests and the two-build corpus browser check covered 511 files. I also reran the earlier #230 adapter comparison below against the merged adapter.
- The rendered [plot panel](https://github.com/lewiscelllabs/bioprocess-sq/blob/7963867c76169f8416ab9b60a7601b64ed39f470/docs/images/prototype-explorer.png) matched the capture byte for byte. The actual points distinguish the missing late-arm 24 h sample from an interpolated value. The assay clock separates harvest at 72 h from release at 96 h. The probe has its own plot. The evidence destination now exists. Four contexts cover two SQs and two SQIs with zero M4 qualifications. This view still cannot establish a molecular-to-phenotype join.
- [Deployment run](https://github.com/lewiscelllabs/bioprocess-sq/actions/runs/49004671234) succeeded. I fetched the [live index](https://lewiscelllabs.github.io/bioprocess-sq/) and [review index](https://lewiscelllabs.github.io/bioprocess-sq/review/index.json). The embedded `build_provenance.sha` and review `session.source_sha` both equalled the merge commit. The ready prototype digest matched the manifest, with 32 runs and 476 measurements. See [#227 live checks](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7656679435). This verifies only the deployed revision at inspection.

### Correction candidate

I tested [#230 at bd34a0d](https://github.com/lewiscelllabs/bioprocess-sq/tree/bd34a0dbbe4afd4a432b9142a991b0d663f6758e) separately. It includes #237 and supersedes the compatibility results below. The integrated recheck above supersedes the original candidate status.

```sh
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/certify_non_identifiability.py
python -m unittest tests.test_control_fixtures tests.test_explorer_prototype tests.test_explorer_corpus tests.test_execution tests.test_evaluation_contract tests.test_prototype
python scripts/run_evaluations.py --check
python scripts/run_evaluations.py --output /tmp/runner228.json
diff -u benchmarks/execution/execution.json /tmp/runner228.json
```

The validators and 162 focused tests passed. The reference reader still emitted a file-handle warning. QUAL-0099-CONFOUNDED remains more permissive than the reference. Three joins remain ambiguous (QUAL-0008-FIXTURE and both 0099 records). Do not promote a context on that basis. **Exact replay failed** against the submitted report. Local Python 3.12.16 and NumPy 2.3.5 differ from the recorded 3.12.3 and 2.5.5. Fingerprints and some numerical results differ. The 15 decisions, including the interval miss and scorer rejection, agree. Retain the distinct evidence digests and repeat on a matched environment under [#231](https://github.com/lewiscelllabs/bioprocess-sq/issues/231).

**Forecast.** The previous periodic shortcut reproduced the old target. On the replacement the strongest tested day-0 attack had RMSE about 0.406. Adding day 3 gave about 1.8 × 10⁻¹⁵. Finite attacks alone cannot prove non-identifiability. The swap below preserves all projected rows, split, ordering and training labels while varying two valid future trajectories under the fixture's rate model. The hidden answers change beyond tolerance. This supports ambiguity conditional on a method seeing only its allowed observations. The generator seed and published data are outside that assumption. The replacement has no matching qualification.

**RCA.** The assay discrepancy now matters and setting trial outcomes equal vetoes confirmation. Timing excludes the late event. On each source, the full and restricted bindings share endpoint, rubric and thresholds and return a determination and abstention respectively. The intervention confirms a survivor. It need not identify the unique cause on its own. However, the two files differ in outcomes and randomized allocations. Removing the cohort selector still passes T01–T08 and their outcomes to the analyst. These rows become investigation rows, increasing the comparable feed timings from 2 to 10. A visible outcome association remains even in the restricted view. This is evidence for rubric behavior only. [Reported to #203 and #226](https://github.com/lewiscelllabs/bioprocess-sq/pull/230#issuecomment-7658521357).

Run from that candidate checkout. The probe changes in-memory copies only. The printed row counts diagnose the defect. After correction verify that changing withheld trial data cannot change the reduced bundle or its evidence.

```sh
PYTHONPATH=scripts python - <<'PY'
from evaluation_contract import load_contracts
from evaluation_templates import rca_evidence_rubric
from run_template_pilot import build_analyst_bundle, read_rows

doc = load_contracts()["templates.yaml"]
bindings = {b["id"]: b for b in doc["bindings"]}
templates = {t["id"]: t for t in doc["templates"]}

def project(binding, rows):
    return build_analyst_bundle(binding, templates[binding["template"]], rows)

binding = bindings["BIND-0008-censored-origin"]
rows = read_rows(binding["dataset_ref"])
before, truth = project(binding, rows)
a, b = [r for r in rows if r["split"] == "test"][:2]
for key in ("day3_lactate", "day5_lactate"):
    x, y = (float(r[key]) - float(r["day0_lactate"]) for r in (a, b))
    for row, increment in ((a, y), (b, x)):
        row[key] = str(round(float(row["day0_lactate"]) + increment, 6))
after, alternate = project(binding, rows)
assert before == after
assert all(abs(truth[r["run"]] - alternate[r["run"]]) > 1e-6 for r in (a, b))

full = bindings["BIND-0152-full-evidence"]
reduced = bindings["BIND-0152-evidence-removed"]
for source in (full, reduced):
    rows = read_rows(source["dataset_ref"])
    for spec in (full, reduced):
        bundle, _ = project(spec, rows)
        result = rca_evidence_rubric(bundle)
        assert result.abstained == (spec is reduced)
        print(source["id"], spec["id"], len(bundle.train), result.evidence["temporal"])
    for row in rows:
        if row["cohort"] == "corrective":
            row["titer_hplc"] = "3.0"
    assert rca_evidence_rubric(project(full, rows)[0]).abstained
PY
```

**Explorer.** Both [browser commands](#what-the-browser-showed) passed on the candidate, covering 511 files and 320/390/1280 px. I inspected the updated plot panel. It now attributes only the two FEED contexts to the prototype (1/221 SQs, 1/286 SQIs, zero M4). MEDIA plots remain illustrative. Scored RCA has moved to separate fixtures. The two stub qualifications are comparisons only. The execution warning still selects a disputed forecast by binding ID alone in [the adapter](https://github.com/lewiscelllabs/bioprocess-sq/blob/bd34a0dbbe4afd4a432b9142a991b0d663f6758e/scripts/explorer_execution.py#L61-L63), so the old rationale follows changed data.

I reproduced [#227's disclosure finding](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7658505486) outside those passing browser tests. Both serialized builds included **20 of 40** complete test rows and a numerical magnitude with the fraction needed to recover the approximate effect size. The generic preview bypasses the narrower adapter. This is public disclosure, with no demonstrated data flow back to the isolated worker. Recheck previews, charts, prose and derived statistics after correction. The following diagnostic should return zero and False on both corrected builds.

```sh
python - <<'PY'
import csv, json, re
from pathlib import Path

with open("benchmarks/evaluation/fixtures/censored-forecast/runs.csv") as source:
    held = {tuple(row) for row in csv.reader(source) if row[1] == "test"}
for path in ("/tmp/off228.html", "/tmp/site228/index.html"):
    match = re.search(r'<script id="catalog-data" type="application/json">(.*?)</script>',
                      Path(path).read_text(), re.S)
    data = json.loads(match[1])["benchmark"]
    preview = data["datasets"].get("fixture-censored-forecast", {}).get("preview") or []
    print(len(held.intersection(tuple(map(str, row)) for row in preview)),
          "share_of_estimand" in json.dumps(data["prototype"]))
PY
```

### Independent critique

I extracted the [#233 review 1.2 diagnostic](https://github.com/lewiscelllabs/bioprocess-sq/blob/5367ef45340a34b37df5128892d12207c295a798/scripts/audit_walkthrough_controls.py) with `git show 5367ef45340a34b37df5128892d12207c295a798:scripts/audit_walkthrough_controls.py > /tmp/audit_controls228.py` and ran `python /tmp/audit_controls228.py` in the #230 candidate checkout. The wider swap changes 40/40 targets while preserving the analyst bundle. All 40 observed histories are distinct. The ambiguity follows from two compatible sets of hidden observations.

The diagnostic confirms 12 changed outcomes, four changed treatment allocations and eight trial rows retained. Strict removal from the same source still gives abstention. Removing trial rows alone leaves a determination. Limit the claim to confirmation under the declared construction. The reassessment also confirms zero inherited cross-dataset decisions, but flags an obsolete MEDIA answer cue in the prototype summary. Remove that cue and the numerical pair from all public projections. [#226 reports](https://github.com/lewiscelllabs/bioprocess-sq/blob/5367ef45340a34b37df5128892d12207c295a798/docs/walkthrough-scientific-review.md#rechecking-the-revisions) a successful locked replay in its environment. Retain the local environment mismatch above. This is convergence on the candidate defects, with a new comparison required after repair.

### Architecture candidate

I ran `python scripts/prototype_contract.py`, `python scripts/validate_prototype.py` and `python -m unittest discover -s tests -p 'test_*prototype*.py'` at [#239](https://github.com/lewiscelllabs/bioprocess-sq/tree/9e115564627e62708b98ba025f251341f943f654). All 58 tests passed. I compared the complete `prototype_contract.audit()` result to `audit(path)` with the #230 candidate prototype directory. The typed document, register and h24 counts matched. I traced all four outcomes through measurement, assay and aliquot to the correct harvest sample and run. Moving FC1-R01 HPLC availability from 96 h to 72 h in a temporary copy of the #230 rows failed the lag check.

The two selected vessels exercise all 18 tables with six samples, ten digital aliquots, a two-row transcript matrix and two harvests. The VCD alias changes reporting only. Probe and HPLC provide separate measurements sharing a standard, and only the probe is available at harvest. Derived sample keys, scheduled events and assumed full recovery cannot establish specimen tracking, execution deviations or measured mass. The h24 mask separates all 12 early from 12 late runs across randomized and observational cohorts. Exclude the schedule and its proxies from blinded claims. The two current contrasts explicitly use assignment. The campaign split cannot measure clone transfer. Those restrictions are sufficient for a V1 representation example.

The candidate narrows numerical uncertainty to magnitude and units. This does not address the separate generic row preview. A conflict preview with #230 identified adjacent changes in `docs/acceptance-matrix-203-204.md`. Preserve both scientific scope and typed coverage, then recheck the digest, corrected projections and merged documentation. This isolated check preceded the merged recheck above.

## Original audit and reproduction

Use a full Git checkout. The original five review tests read immutable objects at `baseline.commit`. They check the decision boundary, component ancestry, coverage and priorities, overlapping pilot bindings, qualification fingerprints, split and clock findings and local documentation links. They do not require later fixtures to preserve historical defects. PR-specific checks below use separate worktrees. Nothing here regenerates a production dataset.

Linux x86-64, Python 3.12.16, NumPy 2.3.5, Matplotlib 3.10.8, Node 24.24.0, Playwright 1.62.1, headless Chromium 143.0.7499.0. The system Chromium wrapper had no binary. I used the Chromium binary from `@sparticuz/chromium@143.0.4` via `CHROMIUM_PATH`, outside the repository.

```sh
python -m pip install -r requirements.txt
python -m unittest tests.test_design_review
python -m unittest discover -s tests
```

The v0.1.0 review branch passed 297 tests including the five review tests. The existing prototype test renders SVGs in place. Use disposable worktrees to preserve the originals. Local Matplotlib font, text layout and metadata changes were excluded.

### Merged inputs

Run in a detached checkout of `fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d`. Run the legacy and template replays last or in a second disposable checkout because they rewrite evidence.

```sh
python scripts/validate_catalog.py
python scripts/generate_catalog_summary.py --check
python scripts/validate_corpus_interfaces.py
python scripts/generate_portfolio_pin.py --check
python scripts/shared_study_coverage.py > /tmp/sqc228.json
python scripts/validate_multimodal_entities.py
python scripts/check_corpus_mechanisms.py
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/benchmark_qualification.py --summary
python scripts/run_evaluations.py --check
python scripts/execution_coverage.py > /tmp/cov228.csv
diff -u benchmarks/execution/coverage.csv /tmp/cov228.csv
```

All completed successfully. Catalog coverage was 221/221. The separate #201 and #204 checks passed individually. The exact #33 report replay retained both computational failures and the coverage CSV matched. Environment-dependent evidence digests remain a reproducibility constraint tracked in [#231](https://github.com/lewiscelllabs/bioprocess-sq/issues/231).

This additional cross-contract comparison reproduced the #232 gap. The expected diagnostic was `entity tables or version disagree with the data dictionary`. The versions coincide, the sets of tables differ.

```sh
PYTHONPATH=scripts python - <<'PY'
from validate_multimodal_entities import EXAMPLE, load_yaml, validate_entities
prototype = load_yaml(EXAMPLE.parent / "prototype-v1/analyst/entities.yaml")
print(validate_entities(prototype, load_yaml(EXAMPLE / "dictionary.yaml")))
PY
```

```sh
python scripts/run_benchmarks.py
python scripts/run_characterization_benchmarks.py
python scripts/run_template_pilot.py
```

Results were 14/14, 11/11 and 13/13 expected outcomes. The first two are legacy smoke suites. The characterization sidecar changed five instance hashes. The [index verifier](../../scripts/generate_benchmark_index.py) explicitly checks historical review statuses. The template replay changed floating-point residuals at machine precision and associated descriptions. Neither changed the recorded decisions. These scratch changes were excluded.

### Parallel review evidence

I tested #230 first at `20629d75357716b6a7f4657a5ca2572090ea23cc`, including `python scripts/run_template_pilot.py` (13/13 expected). After the update to `9fb87d52cddf4d6daa447af3f8a7104561116acc` only the changelog, literature review and its test differed. The reference blob remained `e96f093e030d3315437d1e98a5c22fcea233a265`. I repeated the following contract, prototype, corroboration and unit checks at that revision and inspected the candidate summary and offline build separately.

```sh
python scripts/validate_evaluation_contract.py
python scripts/validate_prototype.py
python scripts/reference_corroboration.py
python scripts/validate_prototype.py --public-summary > /tmp/summary228.json
python scripts/generate_catalog_explorer.py --output /tmp/candidate228.html
node tests/catalog_explorer_browser.cjs /tmp/candidate228.html
python -m unittest tests.test_execution tests.test_evaluation_contract tests.test_prototype
```

Both revisions passed 131 focused tests, with a file-handle ResourceWarning from `reference_corroboration.py`. Candidate offline browser checks passed. The validator warned about QUAL-0099-CONFOUNDED and the ambiguous QUAL-0008-FIXTURE match. The corroboration diagnostic reports no independent corroboration. Inspect the serialized summary before any release. Identifiability uncertainty discloses the planted magnitude and the MEDIA study prose names the answer. Key removal alone misses this. [Reported on #230](https://github.com/lewiscelllabs/bioprocess-sq/pull/230#issuecomment-7656237604). This is a source-projection risk. I did not observe the candidate summary in the baseline Pages build.

I ran the [interim #226 script](https://github.com/lewiscelllabs/bioprocess-sq/blob/e46c174ad26a0e2d1d530c511e74b4df27ad02cb/scripts/review_walkthroughs_226.py) from the baseline and updated candidate roots. All seven checks passed in each. Crossing both RCA endpoints with both rules selected one candidate under one rule and none under the other for either endpoint. This supports the decision-rule objection independently of the chosen endpoint. Replaying another agent’s checks adds no new independent reviewer.

```sh
git show e46c174ad26a0e2d1d530c511e74b4df27ad02cb:scripts/review_walkthroughs_226.py > /tmp/walk228.py
python /tmp/walk228.py
```

## What the browser showed

I built standalone and locally served project-path artifacts at the baseline SHA. No deployment, intake submission or live-site certification was performed. Use an installed Playwright Chromium or set `CHROMIUM_PATH` to a working executable.

```sh
sha=$(git rev-parse HEAD)
python scripts/generate_catalog_explorer.py --output /tmp/off228.html
python scripts/build_hosted_review.py /tmp/site228/review --source "$sha"
python scripts/generate_catalog_explorer.py --hosted-review \
  --review-intake-repo lewiscelllabs/bioprocess-sq-review-intake \
  --output /tmp/site228/index.html \
  --catalog-source-base "https://github.com/lewiscelllabs/bioprocess-sq/blob/$sha/catalog/"
node tests/corpus_browser.cjs /tmp/off228.html /tmp/site228 /tmp/captures228
node tests/catalog_explorer_browser.cjs /tmp/off228.html
```

Both checks passed. The first inspected 511 files across both builds including hosted review chunks, exercised pinned links and a mismatched review revision, and checked selected disclosure sentinels. The second passed at 320, 390 and 1280 px. These checks cover the existing views and known prohibited fields. They cannot certify future free text.

| View inspected in Chromium | Interpretation |
| --- | --- |
| `#benchmark-corpus` and SQ/SQI links | Three planned contexts for two SQIs in the earlier stub. Sampling and release are distinguished. Its zero linked datasets and frozen 95b6d11 denominators do not describe prototype-v1. |
| `#benchmark-EVAL-0099` | Two qualification labels show unsuitable and qualified for stated scope. The latter concerns abstention on a stub. Display the dataset and purpose alongside the assessment before showing prototype evidence. |
| `#benchmark-EVAL-0005` | Baseline shows the unit warning, numerical pass and separate sampling failure. Candidate browser regression checks the corrected units. Retain the failure. |
| `#benchmark-EVAL-0122` | The RMSE and baseline bars, interval and units are legible. A separate rejection remains visible and the heading states context qualification is pending. |

![EVAL-0122 at fc88f6f shows the test RMSE with uncertainty and the separate scorer rejection](execution-0122.png)

I also opened all four [committed prototype SVGs](https://github.com/lewiscelllabs/bioprocess-sq/tree/fc88f6f676bf9fd407c50fa4d8ac2e12d07a537d/benchmarks/synthetic/prototype-v1/plots) directly in Chromium and checked their series against the [plot code](../../scripts/generate_prototype.py). They are not rendered as integrated prototype evidence by the baseline.

- **FEED trajectories.** Early VCD rises and then declines. Late traces connect across the absent hour-24 observation. Lactate joins two assays at the same clock into one line. Separate methods and mark actual observation times.
- **Titer by arm.** The two assay routes show different scatter. The legend names two methods while colors change across arms. Use consistent method encoding and units.
- **Availability.** RNA sampling at 48 and release at 96 are distinct. Pooled timing marks conceal per-arm completeness. Show counts and missingness alongside release times.
- **MEDIA excursion.** The blocks separate, but markers reveal artifact membership. Keep this diagnostic out of public and method projections. A block contrast cannot supply chronology or a randomized correction.

[Handoff to #227](https://github.com/lewiscelllabs/bioprocess-sq/issues/227#issuecomment-7656175965). Recheck actual linked molecular/phenotype and design views, approved reference summaries, negative and limited cases, revision links, serialized HTML/search/review assets, private intake and legacy navigation at the integrated revision. Record the deployed build SHA after merge or explicitly leave that verification pending.

## Parallel Explorer preview

I repeated the standalone and hosted build commands above at [#227 revision da8161e](https://github.com/lewiscelllabs/bioprocess-sq/tree/da8161e40a8740da5559b5fbfe1768294392d565) using `/tmp/preview228.html`, `/tmp/site228b` and `/tmp/captures228b`. The expanded `node tests/corpus_browser.cjs /tmp/preview228.html /tmp/site228b /tmp/captures228b` check passed across 511 files. All six tests in `python -m unittest tests.test_explorer_prototype` passed. I inspected the resulting `prototype-plots.png` and `prototype-interval.png`.

The new panel distinguishes the four contexts covering two SQs and two SQIs, with zero qualified for M4. FEED points overlap between arms. MEDIA shows four observations per block without marking the rival artifact. Probe lactate has its own traces and observed markers reveal the time-grid difference. The interval panel labels the contrast limited and withholds the disputed reference assessment on the original inputs. These views improve on the source SVGs. The evidence link targets `docs/explorer-prototype.md`, absent at this preview commit. Verify that destination and demonstrate linked molecular timing and completeness at final inspection.

I also loaded the #227 adapter against #230 data and contract code **without combining the branches**. From the 9fb87d5 worktree with da8161e checked out alongside it as `../preview228`, the following check returned four contexts. Both FEED citations resolved to other data. All four correctness assessments were partial. The selected leakage strings were absent from this narrower payload. This does not clear the raw summary above or verify a joint deployment.

```sh
PYTHONPATH=scripts:../preview228/scripts python - <<'PY'
from pathlib import Path
from generate_catalog_explorer import build_index
from generate_benchmark_index import build_benchmark_index
from explorer_prototype import build_prototype
import json
root = Path.cwd()
index = build_index()
index["benchmark"] = build_benchmark_index(root, index["questions"])
view = build_prototype(root, index)
assert view["state"] == "ready" and len(view["contexts"]) == 4
for row in view["contexts"]:
    assert row["reference"]["properties"]["reference_correctness"]["status"] == "partially_supported"
    if row["cohort"].startswith("FEED"):
        assert row["related"]["dataset"] == "stub-FEED" and not row["related"]["same_data"]
for token in ("sensor_artifact", "preparation_deviation", "agreement", "threshold", "BIND-", "REF-"):
    assert token not in json.dumps(view)
PY
```
