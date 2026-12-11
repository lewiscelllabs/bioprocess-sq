# Catalog expressibility probe: six independently generated bioprocessing questions

Status: draft for maintainer review. Not an approved result. Prepared as supporting
evidence for milestone M4 (issue #99). The proposals arising from it are filed under
milestone V2M2 as issues #180 and #182 through #193, and remain unadjudicated.

## 1. Purpose

This document records a small, independent test of one property of the scientific
question catalog: given a scientifically meaningful question that was **not** derived
from the catalog, can the catalog express it using existing canonical questions (SQs),
and if not, what must be added?

The exercise is deliberately narrow. It tests **expressibility of a probe set**, which
is a necessary but far from sufficient condition for the scientific adequacy of the
catalog. It is not a completeness proof, not a validation of MIAYBE or TERROIR, and not
a measure of whether the underlying questions can actually be answered with available
data. Section 7 states the limits in full.

The resulting proportion is offered as one candidate statistic for the M4 manuscript,
with the denominators defined explicitly so it cannot be quoted without its scope.

## 2. Method

### 2.1 Probe generation, before any catalog exposure

Six questions were generated in response to an open prompt: three of high research value
and three of high commercial value that one might ask of mammalian bioprocessing data
given unlimited access to any data, real or imagined. At the time of generation the
assistant had been given **no** catalog file, no pattern list, no objective or domain
vocabulary, and no description of the project. This ordering is the basis of the
independence claim and is verifiable from the session transcript: the first catalog
artifact (`patterns.yaml`) was supplied only after the six questions had been stated.

The prompt's framing ("high-value", "magically had access to any data") biases the probe
toward ambitious, mechanism-heavy and decision-heavy questions and away from routine
characterization. That bias is material to interpreting the result and is discussed in
Section 7.

### 2.2 Mapping procedure

Mapping proceeded in three passes as catalog artifacts became available.

1. **Pattern pass.** Each probe question was decomposed against `patterns.yaml` (52 SQPs)
   to establish which estimand types it required, independently of whether a canonical
   question existed.
2. **Question pass.** Each required estimand was matched against `questions.yaml`
   (221 canonical SQs). A canonical question was counted as *reused* only where it
   contributes a distinct estimand that the probe question needs. Where an existing SQ
   differed from the need only in slot filler, it was counted as reuse with a new
   binding, not as a gap.
3. **Instance pass.** `instances.yaml` (286 SQIs) and `evaluations.yaml` (286 plans) were
   consulted to determine whether an apparent gap was in fact an instance-level or
   evaluation-level matter rather than a missing canonical question.

An admissibility test was applied throughout: a filled pattern or matched SQ counts only
if it pins down an estimand a statistician could implement without further negotiation.
This test matters because catalog slots are untyped and elastic (`{property}`, `{factor}`,
`{context}`), so almost any question can be made to appear expressible by stretching a
slot filler. Applying the test moved three apparent matches into the gap column.

Source revision for all three passes: commit `987dd205c1fe33d42d6cbc4ff6eda36d029a4c2f`,
catalog version `0.4.0-review`, schema version `0.4.0`, status `human-review-pending`.

The denominators were confirmed independently of the mapping work. `scripts/validate_catalog.py`
run at commit `95b6d11cb7ebdc3f0b9634b53038e535495b6dfe` reports objectives=10, domains=22,
patterns=52, questions=221, instances=286, evaluations=286, 57 pair-review references, and
evaluation plans `{planned: 261, executed-synthetic: 25}`. These match the artifacts the
mapping was performed against. Note that `AGENTS.md` cited a stale snapshot of 214 SQs and
48 patterns at the time of this exercise; that is corrected in a separate pull request, and
no statistic in this document derives from the stale figures.

## 3. The six probe questions

**R1.** What sets the ceiling on cell-specific productivity, and why do clones drift — is
a clone's trajectory already determined by its day-zero integration site and chromatin
state, or does it emerge stochastically under selection pressure?

**R2.** Which step of the secretory pathway is rate-limiting, and is the answer specific
to the product format?

**R3.** Does the micro-environmental exposure history of an individual cell determine the
quality attributes of the product it secretes — and is the effect carried by the
population-average environment or by the tails of the exposure distribution?

**C1.** From sequence alone, what will a molecule's manufacturing performance be?

**C2.** At the point of clone selection, which clones will perform at commercial scale,
and how early is that answer knowable?

**C3.** Which process deviations actually matter, and can final quality attributes be
predicted early enough to intervene?

## 4. Results

### 4.1 Headline proportion

| Quantity | Count |
| --- | ---: |
| Distinct existing canonical SQs reused | 78 |
| New canonical SQs required | 11 |
| Total canonical SQ records needed to express the probe set | 89 |
| **Already present in the catalog** | **78 / 89 = 87.6 %** |
| **Required adding** | **11 / 89 = 12.4 %** |

The 78 reused SQs represent 35.3 % of the 221 canonical questions in the catalog. In
addition to the 11 new SQs, the probe produced one proposed amendment to an existing
pattern (SQP-012) and one new instance of an existing SQ; neither is counted in the
proportion above, which is deliberately restricted to canonical SQ records.

### 4.2 By probe question

| Probe | Reused SQs | New SQs | Comment |
| --- | ---: | ---: | --- |
| R1 productivity ceiling and clonal drift | 19 | 3 | Variance structure and single-cell silencing incidence absent |
| R2 rate-limiting secretory step | 9 | 3 | No mechanistic identification analogue outside metabolism |
| R3 per-cell exposure history and CQAs | 20 | 3 | Cross-level and distributional-tail estimands absent |
| C1 manufacturability from sequence | 10 | 1 | Well covered; selection bias uncovered |
| C2 clone selection and earliest decidability | 14 | 1 | Nearly complete; sequential policy case absent |
| C3 deviation triage and real-time release | 25 | 1 | Best-served question in the catalog |

Per-question counts sum to more than 78 because 19 SQs serve two probe questions each.
No SQ served three or more, which is itself informative: the probe questions draw on
largely disjoint regions of the catalog.

The gradient is the most interpretable finding. The two commercial questions closest to
routine manufacturing practice (C2, C3) were almost fully expressible; the three research
questions concerning mechanism, multi-scale structure and latent state required all nine
of the mechanism-side additions. C3 required a single addition against 25 reused records.

### 4.3 Reused canonical SQs

SQ-0017, SQ-0019, SQ-0020, SQ-0021, SQ-0022, SQ-0023, SQ-0024, SQ-0030, SQ-0032, SQ-0038,
SQ-0043, SQ-0044, SQ-0046, SQ-0047, SQ-0048, SQ-0049, SQ-0068, SQ-0069, SQ-0071, SQ-0076,
SQ-0077, SQ-0078, SQ-0082, SQ-0083, SQ-0084, SQ-0096, SQ-0097, SQ-0100, SQ-0101, SQ-0103,
SQ-0110, SQ-0111, SQ-0113, SQ-0114, SQ-0115, SQ-0116, SQ-0117, SQ-0118, SQ-0121, SQ-0123,
SQ-0129, SQ-0133, SQ-0134, SQ-0135, SQ-0136, SQ-0139, SQ-0140, SQ-0141, SQ-0142, SQ-0144,
SQ-0149, SQ-0150, SQ-0151, SQ-0152, SQ-0153, SQ-0154, SQ-0156, SQ-0157, SQ-0171, SQ-0172,
SQ-0176, SQ-0180, SQ-0181, SQ-0182, SQ-0183, SQ-0185, SQ-0187, SQ-0188, SQ-0189, SQ-0190,
SQ-0191, SQ-0192, SQ-0197, SQ-0203, SQ-0205, SQ-0213, SQ-0217, SQ-0220

### 4.4 Proposed additions

| Issue | Pattern | Estimand the catalog cannot currently express | Probe |
| --- | --- | --- | --- |
| #182 | SQP-042 | Productivity variance partitioned across clonal lineage, passage and run under a hierarchical model; SQ-0150 partitions between-run variance only | R1 |
| #183 | SQP-051 | Cumulative incidence of first entry into a low-expression state with competing events; SQ-0220 covers proliferation state only | R1 |
| #184 | SQP-044 | Dose–response of productivity to graded perturbation of a secretory-pathway step; SQ-0085 is medium-component scoped | R1, R2 |
| #185 | SQP-011 | Identification of the limiting secretory-pathway step under a stated mechanistic model; SQ-0100 is the metabolic-flux analogue | R2 |
| #186 | SQP-022 | Whether the identity of the limiting step transfers across product formats | R2 |
| #187 | SQP-012 (amendment required) | Reconstruction of a cell's exposure history at a specified **past** time | R3 |
| #188 | SQP-008 | Upper-tail exposure features adjusted for the run-mean of the same exposure — the means-versus-tails estimand | R3 |
| #189 | SQP-007 | Individual cell's exposure history against the quality of the product it secreted, with the unit bound to the cell | R3 |
| #190 | SQP-022 | Whether the sequence–manufacturability relationship transfers from candidates with complete records to all candidates entered | C1 |
| #180 | SQP-052 | Terminal performance of the clone selected by a complete sequential advancement policy | C2 |
| #191 | SQP-049 | Equivalence of an inferred quality attribute to its reference assay within a prespecified margin | C3 |

Two further records were filed that are not counted in the proportion above, because
neither is a new canonical SQ: **#193**, catalog feedback proposing the SQP-012
`reference_time` amendment that #187 depends on, and **#192**, an SQI on existing
SQ-0118 carrying the withdrawn predictive-performance question. The dependency chain
#193 → #187 → #189 is recorded in comments on those issues.

## 5. Pattern-level findings

Nine candidate pattern gaps were identified during the pattern pass. On inspection of the
instance and evaluation layers, the position changed materially, and the corrections are
more interesting than the original list.

**Two dissolved.** A proposed *predictive-performance* pattern ("how accurately does a
model predict X") is unnecessary and would be inadmissible. SQ-0138 in `supporting.yaml`
is substantially this question and is explicitly excluded from canonical counts on the
grounds that it evaluates a forecasting method rather than a bioprocess outcome.
SQI-0226 shows the sanctioned route: predictive accuracy is expressed as an instance of
an existing estimation SQ with the scoring carried in the evaluation plan's `metric`,
`oracle`, `split_policy` and `acceptance_criterion` fields. The probe's predictive-performance
candidate was therefore withdrawn as a canonical question and redirected to an SQI on
existing SQ-0118, filed as #192. A proposed *mediation* pattern is also unnecessary:
SQP-011 already absorbs mediation, as SQ-0101 and SQ-0102 demonstrate.

**One amendment.** SQP-012 reads "What is the current `{target}` inferred from
`{observations}`?" All eight of its instances bind a present-time target. `objectives.yaml`
already defines state estimation as inferring "a present **or latent** process state", so
the objective licenses retrospective and latent inference; only the template string is
narrow. Broadening it to "What is the `{target}` at `{reference_time}` inferred from
`{observations}`?" leaves every existing instance valid by binding `reference_time` to the
present, and unblocks #187. Filed as catalog feedback against existing patterns rather
than as a new SQP, since the analytical structure already exists.

**Six were expressible** once the admissibility test was applied, generally by binding an
existing pattern to a new unit or adjustment set (#182, #188, #189, #190) or by
instantiating an under-used pattern (#180 on SQP-052, #191 on SQP-049).

**Observation on pattern utilization.** SQP-049, SQP-050, SQP-051 and SQP-052 each carry
exactly one instance, and all four were admitted in the most recent tranche. Three of the
eleven proposed additions instantiate these patterns. The probe therefore suggests the
recent patterns are under-utilized rather than that the grammar is deficient — the
sequential-decision and equivalence machinery exists and has been exercised once each.

## 6. Provenance

| Stage | Instrument | Detail |
| --- | --- | --- |
| Probe question generation | Claude (Anthropic) | Session-reported model `claude-opus-5-5`. No catalog access at this stage. |
| Pattern, question and instance mapping | Claude (Anthropic) | Session-reported model `claude-opus-5`; the session switched models between stages. |
| Count computation | Python 3, deterministic script | Set union over per-question reuse lists; reproducible, no model call on the data path |
| Human adjudication | Maintainer | Pending at time of writing |

Model designations are session-reported display identifiers, not verified backend
snapshots. Reasoning settings, temperature and seed were not exposed and are recorded as
unavailable. The probe questions and mapping were produced through an interactive session
rather than scripted API calls; the transcript is the primary record. Following the
distinction in Dunn et al. (2026), the model sits **on** the analysis data path for
question generation and mapping, and **off** it for the counts, which a frozen script
reproduces without a model call.

Dunn CW, Schultz DT, Musser JM. *Designing reproducible large-language-model-assisted
scientific analyses.* Patterns 7(9):101644, published online 4 September 2026.
doi:10.1016/j.patter.2026.101644. Verified 2026-12-11. Issue #99 requires this reference
in the methods bibliography, but it is absent from both
`docs/literature/MIAYBE_companion_annotated_bibliography.md` and
`docs/literature/MIAYBE_companion_DOIs.txt`; a follow-up issue records that gap.

Catalog inputs were read at commit `987dd205c1fe33d42d6cbc4ff6eda36d029a4c2f`.

## 7. Limitations

These bound the headline proportion and should travel with it.

1. **n = 6.** Six probe questions cannot estimate catalog coverage with any precision. No
   confidence interval is offered because the probe is not a random sample from any
   defined population of scientific questions.
2. **The probe is not independent of the catalog's sources.** The generating model was
   trained on bioprocessing literature that plausibly overlaps the literature informing
   the catalog. Independence here means only that no catalog artifact was in context at
   generation time; it does not mean the probe is causally independent of the catalog's
   intellectual provenance.
3. **Self-assessment.** The same assistant generated the probe and performed the mapping.
   The mapping was not independently adjudicated at the time of writing, and a reviewer
   applying the admissibility test differently would obtain a different split. The
   admissibility test itself was formulated by the assistant during the exercise, not
   drawn from the catalog's documented review criteria.
4. **Prompt bias.** The "high-value, unlimited data" framing favoured mechanistic and
   decision-theoretic questions. A probe drawn from routine process development would
   very likely reuse more and add less; a probe drawn from emerging modalities would
   likely add more. The 87.6 % figure is a property of this probe, not of the field.
5. **Expressibility only.** Every proposed addition is protocol-only. Nothing here
   establishes that the probe questions can be answered with available data, that
   suitable designs exist, or that the information required is captured by any
   specification. Conflating expressibility with answerability would be the central
   error this document is written to avoid.
6. **Counting convention.** The proportion counts canonical SQ records only. Counting at
   the instance level would inflate the apparent coverage, since the reused SQs carry
   many instances between them while the proposals carry one each. This follows the
   SQ-versus-SQI counting discipline required by issue #99.
7. **Granularity is a judgement.** Whether R1 requires three additions or one broader one
   is a decomposition choice. A coarser decomposition would lower the denominator and
   raise the percentage.

## 8. What this does and does not support

It supports a narrow, useful claim: when six externally generated questions were put to
the catalog, roughly seven in eight of the canonical records needed to express them were
already present, the shortfall concentrated in mechanistic, cross-level and latent-state
estimands rather than in the catalog's grammar, and two of the nine apparent pattern gaps
turned out to be artifacts of reading the SQ layer in isolation from the SQI and
evaluation layers.

It does not support any claim that the catalog is complete, that the specification is
scientifically adequate, or that the methodology generalizes beyond this domain. For the
M4 manuscript the appropriate framing is a worked illustration of how an
expressibility probe is run and what it reveals about layer separation — with the
proportion reported alongside its denominators and the limitations above, and ideally
repeated with a larger probe set generated by human domain experts rather than by the
same instrument that performed the mapping.

### Two kinds of independence

`docs/literature/MIAYBE_companion_annotated_bibliography.md` positions the methodology
against community reporting-guideline development by claiming "independent question-first
derivation", and its proposed narrative opens by defining and reviewing the scientific
questions "independently of any existing metadata specification". This probe is evidence
for a *different* independence, and the manuscript should keep the two apart.

Independence from the specification guards against circularity with MIAYBE: requirements
must not be derived from the specification they are meant to test. Independence from the
catalog guards against a second circularity, internal to the question layer — that the
question universe was shaped by whoever derived it, and so looks complete when examined
by its own authors using its own categories. The first is a property of the derivation
procedure and is argued for in the bibliography's positioning table. The second is an
empirical claim that can only be tested by putting questions to the catalog that it did
not generate, which is what this probe does, at n=6 and with the self-assessment
limitation in Section 7.

Both are weaker than the claim a reader might infer from either alone. Satisfying the
first says nothing about saturation; satisfying the second says nothing about whether
MIAYBE constrained the derivation. The caution in the bibliography's closing section —
that a targeted search is not evidence of absence — has a direct analogue here: a probe
that the catalog largely absorbed is not evidence that the question universe is closed.
