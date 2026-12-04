# Contributing

Propose questions via issues or pull requests. Include scientific intent, objective, domains, pattern, signature, concrete instance, and evaluation plan. Document overlap with existing questions and disclose relevant sources and permissions. Stable IDs are never recycled. Changes in meaning require a new identifier or explicit versioned supersession. Human scientific approval is required before admission to an approved release. Structural checks and benchmark passes alone do not constitute approval.

## Choose a submission type

- [Propose a scientific question (SQ)](https://github.com/lewiscelllabs/bioprocess-sq/issues/new?template=scientific_question.yml) for a new scientific question for the catalog.
- [Propose a question instance (SQI)](https://github.com/lewiscelllabs/bioprocess-sq/issues/new?template=question_instance.yml) for a concrete case for an existing SQ.
- [Propose a question pattern (SQP)](https://github.com/lewiscelllabs/bioprocess-sq/issues/new?template=question_pattern.yml) for a reusable question structure missing from the catalog.
- [Give catalog feedback](https://github.com/lewiscelllabs/bioprocess-sq/issues/new?template=catalog_feedback.yml) for feedback on domains, objectives, existing patterns, or the catalog overall.

A proposal starts maintainer review and may need revision before admission. See the
[question admission guide](docs/question-admission.md) for preparation and overlap
checks and the [catalog review guide](docs/catalog-review.md) for review and release decisions.

## Add an instance to an existing SQ

Open the [GitHub issue chooser](https://github.com/lewiscelllabs/bioprocess-sq/issues/new/choose)
and select the SQI form. Give the parent SQ ID, concrete bindings, the closest
existing SQI, and the difference that changes the analytical problem or evidence
needed. Include the endpoint and units, relevant comparator, timing or cutoff,
constraints, and an evaluation plan. Repeated observations, additional replicates,
and alternative algorithms belong in the existing design or benchmark.

Maintainers compare the proposal with the parent signature and its sibling SQIs,
flag possible duplicates for adjudication, and record the rationale and decision.
Assign stable SQI and evaluation IDs on admission to the catalog, link them
reciprocally, and record human review status. Protocol-only plans remain planned
until a fixture, oracle, and actual benchmark run exist. Human scientific approval
is required for inclusion in an approved release.
