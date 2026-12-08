# Literature priority pilot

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
