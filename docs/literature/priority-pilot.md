# Literature priority pilot

The follow-up protocol is [v0.2](../../review/priorities/v0.2/README.md).

Protocol 0.1 freezes the catalog commit, discovery queries, sample cap,
and weighting scenarios before retrieval. This repository commit records
the protocol before pilot searches. Stakeholder weights are provisional.

Search the three queries separately without using catalog identifiers.
Inspect the first three PubMed records returned per query in retrieval order,
recording exclusions and inaccessible abstracts. Include primary studies
from 2015–2026 that investigate mammalian cell bioproduction. Inventory reviews,
perspectives, and method descriptions without a relevant research question
separately. Deduplicate by DOI or PMID and cluster multiple reports of the
same experimental campaign when evidence supports it. Record uncertain links.

Extract research intent from aims and comparisons. Record target, process or
host context, timing, comparator and evidence standard where supported.
Compare plausible catalog signatures and instance bindings. Assign matched,
ambiguous, unmatched, or no relevant question. Record provenance and rationale.
An applicable instance must fit the concrete design as well as its parent.
Have the initial extraction and a separate critic pass recorded as advisory.
A human audit should sample matches, ambiguous and unmatched cases and scores
across the range when available. Report actual audit size and disagreements.

Count unique included studies per objective, SQ and SQI. Use all included
studies as the prevalence denominator. Count each study once per category.
Keep demand prevalence distinct from value scoring. A discovery sample cannot
establish a zero demand score for an unobserved SQ.

## Scoring anchors

| Score | Demand | Actionability | Generalizability | Unmet need | Economic value |
| --- | --- | --- | --- | --- | --- |
| 0 | Evidence supports negligible activity | No meaningful decision | No supported application beyond original observation | Need already met | Negligible incremental benefit |
| 1 | Limited isolated activity | Indirect input to a local decision | Narrow configuration | Minor unresolved detail | Marginal benefit within one operation |
| 2 | Modest activity in a niche | Refines a specific local choice | Several comparable configurations | Defined gap with an adequate workaround | Modest recurring local benefit |
| 3 | Recurring independent activity | Changes a substantive process or study decision | Demonstrated across materially different contexts | Consequential gap with partial solutions | Material benefit for a process or development program |
| 4 | Substantial independent activity across contexts | Improves several consequential decisions | Demonstrated across diverse platforms or sites | Major limitation with few adequate solutions | Substantial recurring benefit across runs or programs |
| 5 | Exceptional sustained activity across settings | Enables a critical decision with broad consequences | Robust applicability across major settings and scales | Critical unresolved bottleneck | Exceptional benefit at manufacturing or portfolio scale |

Document evidence and confidence for every assigned score. Economic evidence
must identify the beneficiary, baseline, enabled decision, adoption assumptions,
benefit mechanism, and plausible scope. Record prospective and demonstrated
benefits separately. Keep feasibility as an independent profile. Unknown
dimensions remain null and widen the possible score interval over 0–5.
No economic extrapolation from publication counts.

Report complete point scores on a 0–100 scale and normalize them into weights
when the full catalog is scored. For incomplete evidence, report a bounded
score and explicit low/mid/high imputation sensitivity. Include a uniform SQ
control. Distribute each SQ share equally over its current eligible instances
unless evidence supports an alternative within-parent allocation. Compare
any-instance coverage to all-instance coverage separately from weighting.

## Run and inspect the pilot

From a full checkout containing the frozen commit:

```sh
python scripts/literature_priorities.py > /tmp/bioprocess-priorities.json
python -m unittest discover -s tests -p test_literature_priorities.py
```

The JSON includes the versioned evidence inventory and provenance, mappings,
unique-study counts for every objective/SQ/SQI, objective-by-domain coverage
matrix, score bounds, uniform weights and weight sensitivity. Each PMID
resolves under `https://pubmed.ncbi.nlm.nih.gov/<PMID>/`. The prevalence
denominator is the corresponding included-study count. The inclusive
ambiguity analysis credits every plausible parent for a study and gives
an intentionally permissive upper sensitivity. It does not credit unmatched
intents. Imputation is for sensitivity only and is inappropriate for portfolio
allocation at this stage.

### Pilot results and handoff (#13 and #55)

On December 8, 2026, the ranked web retrieval sampled nine PubMed-indexed
records. Five primary studies met scope, two fell outside the issue-year
window, one was a review and one a perspective. No duplicate records were
observed. Publisher full text and an institutional abstract supplemented
incomplete PubMed retrieval for two records. Each included record contributes
one primary intent for this pilot. GPT-6 Codex extracted intents and
performed a second critique pass using the same model. Human audit size is
zero. The five dispositions comprise two matches, one ambiguous case and
two unmatched cases, with zero confident SQI matches.

| Prevalence scenario | Objectives with positive support and study counts |
| --- | --- |
| Full pilot, strict | Explanation 1, state estimation 1 |
| 2022–2026, strict | None |
| Full pilot, all ambiguous candidates credited | Explanation 2, comparison 1, state estimation 1 |

Consider two provisional scenarios for the coverage audit and later benchmark
design. A feeding schedule contrast with a cell-cycle outcome extends
SQ-0092 beyond the existing harvest-titer instance. Continuous tracking
between observations extends SQ-0110 beyond the existing day-5 snapshot.
Preserve the distinction between contemporary state estimation and future
forecasting. Give the basal-by-feed interaction and parental-host multi-omics
cases a broader signature search and scientific adjudication before proposing
canonical admissions. These candidates are recorded for review and carry no
admission decision. No forecasting or diagnostic RCA conclusion follows from
this sample.

The corpus is CHO-heavy, small, English-language and ranked by a web index.
A later search can return a different order. It has no reliable denominator
for research demand outside the screened corpus. The two illustrative
actionability scores leave the other dimensions unknown. The pilot produces
no complete value scores and no production weights. No DTU ELN access or
permitted use was confirmed. No ELN data was used.

Completion of #97 still requires broader structured retrieval with
database-native queries and documented strata, additional extraction and
full-text checks, a human audit including disagreement estimates and scoped
admission decisions, source-grounded value and feasibility assessments, and
stakeholder review of score sensitivity before sending production weights
to M3/M4. Refresh against the frozen expanded catalog before allocation.
