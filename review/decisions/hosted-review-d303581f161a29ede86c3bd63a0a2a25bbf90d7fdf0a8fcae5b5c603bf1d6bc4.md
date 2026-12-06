# Scientific review decision record

Use the associated GitHub pull request to verify reviewer identity and authorization.

```json
{
  "advisory_findings": [],
  "assessments_sha256": null,
  "comparison_sha": "2daab5803b030e061732d2353fd9b43fc757c507",
  "decision_schema_version": 1,
  "decisions": [
    {
      "date": "2026-12-06",
      "decision": "reviewed",
      "equivalence": [],
      "evidence": "SQ's 2, 31, 213 were inspecited for uniqueness, SQI 1 for appropriateness\n",
      "exclusions": "",
      "objections": "",
      "proposed_status": "reviewed",
      "rationale": "Similar SQs don't overlap, extant SQI makes this SQ concrete. approval awaits validation\n",
      "record_id": "SQ-0001",
      "record_type": "SQ",
      "reviewer": "krobasky",
      "status_before": "pending"
    },
    {
      "date": "2026-12-06",
      "decision": "deferred",
      "equivalence": [],
      "evidence": "SQ1",
      "exclusions": "",
      "objections": "",
      "proposed_status": "pending",
      "rationale": "Only 1 SQI for this SQ, approval awaits validation on fixture (not reviewed)",
      "record_id": "SQI-0001",
      "record_type": "SQI",
      "reviewer": "krobasky",
      "status_before": "pending"
    }
  ],
  "export_sha256": "111be925dfd24ee31e589b4ec06f24779aea76af93480578769821f24a93c27c",
  "manifest_sha256": "50ec896f6ea6889899c20ea5f3a9fc33a3f7b9b2a8d039581106563d20d43d9a",
  "no_decision_submitted": [],
  "preflight": {
    "findings": [],
    "revision_status": "different-commit-same-evidence",
    "source_sha": "5718299a60bd64226b95bcb2a3be80f243ed35d3",
    "version": 1
  },
  "prior_decisions": [],
  "review_name": "Hosted review d303581f161a29ede86c3bd63a0a2a25bbf90d7fdf0a8fcae5b5c603bf1d6bc4",
  "scope": {
    "exclude": [],
    "include": [
      {
        "id": "SQ-0001",
        "rationale": "Pending record in the public catalog."
      },
      {
        "id": "SQI-0001",
        "rationale": "Pending record in the public catalog."
      }
    ]
  },
  "source_sha": "5718299a60bd64226b95bcb2a3be80f243ed35d3",
  "source_version": "0.4.0-review"
}
```
