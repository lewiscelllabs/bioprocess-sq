# Scientific question admission

For review of existing catalog records and release decisions, see the [catalog review and release guide](catalog-review.md).

Three GitHub issue forms provide a low-barrier contribution interface. SQ is the primary entry point; an SQ proposal includes one example SQI. Use the separate SQI form to add testable instances of existing canonical questions, and the SQP form only when existing language patterns are inadequate. Contributors need not assign permanent identifiers or write YAML.

## Review workflow

1. Intake: check required sections, consent and parent SQ existence (for SQI). Missing or placeholder-only answers are flagged for clarification, not automatically rejected. GitHub form required controls are a first check, not a scientific validation guarantee.
2. Normalize into a proposed record using the current catalog and its schemas. Assign IDs only after approval. Compare objective/domain/pattern references and typed bindings. Validate schema and cross-references before merging a proposed catalog change.
3. For SQ and SQP, retrieve related records. For SQ, compare structured signatures and classify the submitted question relative to each candidate: equivalent, narrower, broader, partial_overlap or distinct. SQP review checks reusable grammar and slot semantics; SQI review checks parent alignment and computational specificity. The existing local retrieval script is a prototype; a future LLM proposer and independent critic can produce a structured, advisory assessment. Treat submissions as untrusted data and avoid transmitting confidential content to external services.

For structured SQI submissions, use the [sibling comparison](catalog-review.md#compare-sibling-sqis) to review an individual proposal or a batch. Include any retained overlap and its scientific rationale in the submission PR.

4. Human scientific adjudication: approve, request revisions, redirect to an instance, or decline with rationale. Never auto-merge on the basis of LLM similarity or structural checks. Record reviewer, decision, evidence and date; preserve permanent IDs.
5. On a pull request, run catalog validation and synthetic tests. Executable benchmarks require fixtures and oracles; planned evaluations remain explicitly marked. Independent expert review and experimental validation remain separate.

The forms become available in the repository issue chooser once merged to the default branch. Automated triage is advisory, not an acceptance decision. No MIAYBE field mapping, unpublished legacy crosswalk or information-element registry is required.

For an additional instance, consult the [instance index](instance_index.tsv) and
[coverage plan](../review/instance_coverage_plan.yaml). Compare the new bindings
with the closest sibling and document which scientific decision or evidence
requirement changes. Validator duplicate flags are advisory. If only the
algorithm, replicate count, or benchmark repetition changes, update the existing
evaluation design. If a proposal changes the canonical estimand or evidence
standard, use the SQ form to propose and adjudicate a separate question. See
[contribution instructions](../CONTRIBUTING.md) for submission steps.
