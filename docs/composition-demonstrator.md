# Curated scientific question compositions (#291)

**0.1.0 · advisory, not exhaustive · offline capture only.**

The [six-question expressibility probe](../papers/VALIDATION.md) supplies the
original wording, original list of reused canonical IDs, and unadjudicated V2M2
proposals. The [machine-readable composition mapping](../review/compositions/use-cases.json)
is a new, smaller curated set of **39 constituent links to 36 distinct existing
canonical SQs**, with representative existing SQI IDs. This is not a reconstruction
of the original per-probe lists (not recorded in VALIDATION.md) or a claim that 36
SQs are necessary or sufficient. Each scope note describes the actual instance's
estimand and design boundary; some are explicitly only endpoint definitions,
design analogues or partial scientific objectives, not equivalent to the composite.
No new canonical questions, instances, evaluations or model are admitted.

## Use

```sh
python scripts/generate_catalog_explorer.py --lexical-only --miaybe-capture --output /tmp/miaybe.html
```

Open the generated file, select **MIAYBE capture**, expand **High-value scientific
question compositions**, then choose R1–R3 or C1–C3. Each use case shows directed
scientific dependencies, linked unadjudicated proposals (including the pattern
amendment and new-instance proposal, distinct from new SQ proposals), required
composition-level evidence/design, and expandable constituent records. The
existing Explorer's SQ/SQI and EVAL links show their signatures, protocols and
allowlisted inputs/results.

The instance information panel projects core and conditional slots from the
accepted #34 registry, with unknown applicability explicitly distinguished.
It shows the retained #37 MIAYBE role and actual acquisition alternatives when
the registry role maps to the finalized specification by ID; other roles remain
data, design, linkage, deferred or unresolved requirements rather than new
mandatory reporting fields. Explicit registry alternatives are OR routes of
AND dependencies, not a union of mandatory fields. No implication of manual
entry or sufficiency; any actual acquisition requires qualified scope and grain.
Shared-study design status is projected structure only. A browsable dataset is
not proof of complete required information. Missing data, withheld data and
unknown reporting are not equated; no actual reporting occurrence is asserted
without returned validation evidence. Source-level verified, unverified and
failed historical computations are distinct from MIAYBE-first results.

## Machine-readable contract / #287 handoff

`review/compositions/use-cases.json` version 0.1.0 is intentionally declarative:
use-case ID and verbatim probe question; constituent SQ and representative SQI
references and scientific scope notes; directional scientific dependencies
(with rationale, **not** execution order); proposal links, explicit proposal
kinds and dependencies; needed evidence. The existing catalog resolves SQP and
EVAL identifiers; the existing registry resolves information and routes. The
projection in `scripts/explorer_compositions.py` verifies the pinned probe digest,
six exact questions, membership in the documented union, reciprocal SQ/SQI/EVAL
references and proposal/dependency references, then supplies source checksums
and the already-cleared benchmark evidence statuses. It is embedded at
`miaybe_capture.compositions` only in the opt-in offline Explorer. Do not
redistribute the generated artifact without the existing permissions.

At this base #286 is open and no accepted per-SQI MIAYBE-first result artifact
is available. The 39 links include three distinct historical standalone verified
passes (SQI-0212, SQI-0012 and SQI-0009); the existing execution-pilot projection
also includes both pass and fail for SQI-0122, and a verified pass for SQI-0012
and SQI-0009. These refer to their exact existing fixtures, not to a composite
or to MIAYBE-first verification. The accepted #284 demonstration is SQI-0001,
not a selected constituent, so it is not counted here.

When #287 integrates accepted #286 evidence, it may supply
`build_compositions(root, capture, index, results={sqi: [envelope, ...]})` with
the **existing** #284 0.1.0 result envelopes (or adapt future accepted contract
revisions explicitly). The adapter is not a trust boundary: #287 must verify
provenance, exact instance/evaluation and view/eligibility, and apply existing
disclosure requirements before providing results. No user-imported assertions
or fabricated placeholders. Only status, role disposition/claim-state counts,
approved gap classes and an independent-recovery boolean are projected; no
reference answers, raw values, observations, prediction targets or source IDs
are embedded. Recovery requires execution-stage answered, registered EVAL match,
non-null result and matched verification. Validation-only, abstention, rejection,
unverified or absent results do not count. Multiple supplied envelopes remain
separate; their aggregate occurrence display is not a measured burden estimate.
The composition always remains **not established** even if constituents pass.
The integration of trusted evidence belongs to #287; no extra #286 routes
or experimental cases are requested.

## Manuscript handoff (#99)

The original draft documents 78 distinct listed reused SQs plus 11 proposed new
SQs (89 canonical records, 87.6%). The list and proposal table counts can be
checked directly; the original per-question allocations and scientific
equivalence judgments are not reproducible from that document alone. Treat the
draft statistic as an advisory six-question expressibility probe only, not a
measured coverage or answerability result. Do not recompute it from the smaller
curated mapping. The probe was generated without catalog exposure in context,
but it is purposive (n=6), biased towards high-value/unlimited-data questions,
same-assistant self-assessment, overlapping literature provenance, granularity
judgments, and no human scientific adjudication. No population inference, CI,
generalization, catalog completeness or MIAYBE adequacy claim follows. Formal
pattern and proposal review remain V2M2. The useful manuscript illustration is
the chain from broad objectives → scoped existing SQ/SQI/EVAL references →
conditional/acquisition and design requirements → bounded scientific evidence →
unresolved gaps, not a composite answer or an agent evaluation. Use updated
accepted #286 results only after #287's provenance-qualified handoff.

No agent/orchestration, model, experiment, new data, catalog edit, public
release, or main-branch change.
