# Scientific review decision record

Use the associated GitHub pull request to verify reviewer identity and authorization.

```json
{
  "advisory_findings": [],
  "assessments_sha256": null,
  "comparison_sha": "480c5ee479dd75a28d808148160d771ef3d5d7c0",
  "decision_schema_version": 1,
  "decisions": [
    {
      "date": "2026-12-06",
      "decision": "reviewed",
      "equivalence": [],
      "evidence": "SQ's 1, 15, 51 were inspected for uniqueness, SQI 15 for appropriateness\n",
      "exclusions": "",
      "objections": "",
      "proposed_status": "reviewed",
      "rationale": "Similar SQs don't overlap, extant SQI makes this SQ concrete. approval awaits validation\n",
      "record_id": "SQ-0002",
      "record_type": "SQ",
      "reviewer": "krobasky",
      "status_before": "pending"
    },
    {
      "date": "2026-12-06",
      "decision": "reviewed",
      "equivalence": [],
      "evidence": "SQ2",
      "exclusions": "",
      "objections": "",
      "proposed_status": "reviewed",
      "rationale": "Only 1 SQI for this SQ, approval awaits validation on fixture (not reviewed)\n",
      "record_id": "SQI-0015",
      "record_type": "SQI",
      "reviewer": "krobasky",
      "status_before": "pending"
    }
  ],
  "export_sha256": "58c78a38f956d4a5120f7bb878485937d86fca8b385def9e6a5e2a090032038f",
  "manifest_sha256": "bed59677edbfaf75e5b46ad23e4ca4f5e151067ad15960dcf878cdf8bb04f408",
  "no_decision_submitted": [],
  "preflight": {
    "findings": [],
    "revision_status": "different-commit-same-evidence",
    "source_sha": "0e199c2a9aed336ed1a5f7c1573cd757a6671e9a",
    "version": 1
  },
  "prior_decisions": [],
  "review_name": "Hosted review bd2cf4bea57ef39779de2f3f5a708392a119ac49bc3d552f2b0025cd13ae8bcf",
  "scope": {
    "exclude": [],
    "include": [
      {
        "id": "SQ-0002",
        "rationale": "Record in the public catalog."
      },
      {
        "id": "SQI-0015",
        "rationale": "Record in the public catalog."
      }
    ]
  },
  "source_sha": "0e199c2a9aed336ed1a5f7c1573cd757a6671e9a",
  "source_version": "0.4.0-review",
  "status_policy_version": 2
}
```
