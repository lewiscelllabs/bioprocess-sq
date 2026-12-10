# Catalog gap dispositions and Step 3 handoff

This is the advisory decision package for [#143](https://github.com/lewiscelllabs/bioprocess-sq/issues/143), Step 2 of [#13](https://github.com/lewiscelllabs/bioprocess-sq/issues/13). The [disposition matrix](gap-dispositions.csv) accounts for each gap, including the anchor SQ and SQI, competing patterns, route and evidence condition. The [pattern briefs](pattern-proposals.md) describe two proposed additions.

## Pinned inputs and catalog reconciliation

Step 1 [#142](https://github.com/lewiscelllabs/bioprocess-sq/issues/142) delivered its [per-SQ ledger](https://github.com/lewiscelllabs/bioprocess-sq/blob/f6b1105b11e2130a06a3dfd1570d08e8d36e8bca/review/issue-142/sq-adequacy-ledger.csv), [48-gap list](https://github.com/lewiscelllabs/bioprocess-sq/blob/f6b1105b11e2130a06a3dfd1570d08e8d36e8bca/review/issue-142/prioritized-gaps.csv) and [reconciliation summary](https://github.com/lewiscelllabs/bioprocess-sq/blob/f6b1105b11e2130a06a3dfd1570d08e8d36e8bca/review/issue-142/README.md) at audit commit `f6b1105b11e2130a06a3dfd1570d08e8d36e8bca`. The maintainer merged [PR #148](https://github.com/lewiscelllabs/bioprocess-sq/pull/148) and requested Step 2. That was taken as readiness to start. The individual audit and Step 2 dispositions await recorded scientific adjudication.

The [input catalog](https://github.com/lewiscelllabs/bioprocess-sq/tree/85c9370693a47ee827177ceee2d72984b174a439/catalog) is `85c9370693a47ee827177ceee2d72984b174a439`, the same revision used by #142. It includes the proposed [PR #141](https://github.com/lewiscelllabs/bioprocess-sq/pull/141) records. The Step 2 [branch base on main](https://github.com/lewiscelllabs/bioprocess-sq/tree/4c29d37a3047e5249f040b0df658ec33b7c1dec1/catalog) is `4c29d37a3047e5249f040b0df658ec33b7c1dec1`. Its catalog is identical to the pre-#141 audit reference `12e4fa7002d01c7d21dcbd0b9265c6be9e4afb03`. PR #141 was open at submission.

| Collection | Branch-base main | Audited #141 proposal | Record-level delta |
| --- | ---: | ---: | --- |
| Patterns | 48 | 50 | SQP-049 and SQP-050 |
| Canonical SQs | 214 | 216 | SQ-0216 and SQ-0217 |
| Instances | 222 | 239 | SQI-0223 through SQI-0239 |
| Evaluations | 222 | 239 | EVAL-0223 through EVAL-0239, all planned |

All shared records in those four collections match. Objectives, domains and supporting questions also match. The [#141 scenario inventory](https://github.com/lewiscelllabs/bioprocess-sq/blob/85c9370693a47ee827177ceee2d72984b174a439/review/issue-13-scenario-audit.md) and [earlier #140 pilot](https://github.com/lewiscelllabs/bioprocess-sq/pull/140) inform overlap decisions.

- GAP-142-0092 asks for an intervention effect on a trajectory feature. SQI-0225 and the #140 phase-fraction candidate cover fixed-point or phase-aligned fractions. GAP-142-0137 assesses incremental value of serial bulk RNA over a snapshot for the same CQA forecast. SQI-0227 supplies the related serial extracellular-metabolite example.
- GAP-142-0113 requires linked units at risk of a transition. SQI-0229 covers time-varying state occupancy. GAP-142-0010 calculates extracellular net exchange reversal time. SQI-0230 addresses a mechanistic flux explanation around that event.
- GAP-142-0146 moves to SQ-0151 and SQP-019. SQI-0233 and SQI-0228 cover aggregation discrimination and proteomic association, respectively. SQI-0234 already demonstrates competing-cause evaluation for a different failure and comparator.
- GAP-142-0216 depends on the proposed equivalence SQ and pattern in #141. It extends a one-clone contrast to an explicitly weighted clone population. SQI-0235 covers a different question about expected formulation performance. Consolidate GAP-142-0024 and GAP-142-0117 with the directly related #140 proposals before drafting batches.

## Dispositions

The assessment compared parent wording, signature and nearest SQI/EVAL design with each gap's target, unit, comparator, timing and evidence requirement. It compared alternative patterns by objective and required slots and looked for other existing SQ homes where the audit's anchor did not fit. Current links and scientific judgments are checked independently. The [#97 literature pilot](https://github.com/lewiscelllabs/bioprocess-sq/blob/10667b1922ae9ff08842c2235f762c614ed76757/docs/literature/priority-pilot.md) motivates the parental-host profile, basal-by-feed interaction and feed schedule trajectory. The parental-host judgment is limited to the molecular comparison described by the abstract and pilot. Full estimand extraction for integrated physiology remains open. [Parental-host study](https://doi.org/10.1002/bit.27014) · [Factorial media study](https://pubmed.ncbi.nlm.nih.gov/42862297/) · [Feed-schedule study](https://doi.org/10.1002/bit.27124)

| Step 1 provisional route | Reuse for sibling SQI | Admit SQ with existing SQP | Admit SQ with proposed SQP | Defer | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sibling SQI | 40 | 1 | 0 | 1 | 42 |
| Separate canonical admission | 1 | 3 | 2 | 0 | 6 |
| **Total** | **41** | **4** | **2** | **1** | **48** |
| High priority | 22 | 4 | 1 | 0 | 27 |
| Medium priority | 19 | 0 | 1 | 1 | 21 |

GAP-142-0131 moves to separate admission for a horizon-specific probability before terminal intervention. Check if the event definition falls under SQ-0134 before creating a canonical SQ. GAP-142-0146 moves to an existing SQ with independent-evidence requirements. Parent and destination are separate columns so the original audit remains traceable. The six pattern review flags resolve to three new canonical intents with reusable patterns (GAP-142-0038, GAP-142-0086, GAP-142-0136), one reuse of an existing canonical SQ and pattern (GAP-142-0146), and two proposed new patterns (GAP-142-0113, GAP-142-0173). There are no proposed pattern revisions.

## Step 3 implementation queue

1. **Sibling draft batches after sign-off.** Filter `decision=reuse-sibling` and use `destination_sq` as the parent. Forty rows can enter drafting against existing main parents, subject to the row-level design conditions and reconciliation against the catalog available to [#144](https://github.com/lewiscelllabs/bioprocess-sq/issues/144). Start with the 22 high-priority rows. Suggested first batches are RCA (0139, 0144, 0145, 0146, 0147, 0154), media design and cell-cycle response (0054, 0057, 0085, 0092, 0120, 0159, 0162), and forecasting and molecular evidence (0125, 0128, 0134, 0137, then other high-priority rows). The final medium-priority sibling, GAP-142-0216, requires the proposed SQ and pattern from #141 or an approved successor. Every numeric suffix here refers to GAP-142.
2. **Separate SQ admission using existing patterns.** GAP-142-0038 uses SQP-043 for parental-host molecular comparison. GAP-142-0086 uses SQP-045 for whole-formulation factorial interaction. GAP-142-0131 uses SQP-016 for threshold-crossing incidence, subject to the existing-home check. GAP-142-0136 uses SQP-010 for the effect of alternative adaptive feed rules, with causal identification required.
3. **SQP and SQ admission.** Submit GAP-142-0113 and GAP-142-0173 with their proposed canonical questions, exemplar designs and evidence standards from the briefs. Assign IDs only after adjudication.
4. **Deferred.** Resolve whether SQ-0018 means net biological generation or recovered product output and agree on the volume-time normalization before drafting GAP-142-0018. Other design gates are recorded per row. Examples include independent adjudication controls for GAP-142-0146 and observability of actual harvest policy for GAP-142-0128.

Before assigning IDs, pin the implementation catalog and repeat the #141 reconciliation. Bring the selected drafts through the scientific review workflow and [#76 sibling checker](https://github.com/lewiscelllabs/bioprocess-sq/issues/76). The existing #23 review workflow governs human approval. Maintain the distinction between planned EVALs and executed fixtures. [Question admission guide](../../docs/question-admission.md) · [Review workflow #23](https://github.com/lewiscelllabs/bioprocess-sq/issues/23)

Record maintainer approval or exceptions on #143 before passing these decisions to #144. The matrix status denotes the advisory assessment for every row. Record deferred scientific adjudications explicitly and leave #13 open.

## Verification

From the repository root run `python review/issue-143/verify.py`. It reconciles coverage and source references with the pinned #142 artifacts, checks existing IDs and sibling destinations against the two catalog revisions, and checks disposition counts and proposal brief coverage. If the input catalog object is missing, fetch `85c9370693a47ee827177ceee2d72984b174a439` from origin first. These checks establish artifact consistency. Scientific approval remains a maintainer decision.
