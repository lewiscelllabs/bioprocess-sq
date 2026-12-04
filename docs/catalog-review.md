# Scientific review and catalog releases

## Review scope and decisions

Before starting, choose a review name and record the declared catalog version, the full source commit SHA, and the exact canonical question (SQ) and instance (SQI) IDs in scope. Use a versioned manifest if the list is large. A lab maintainer names the reviewers and records the approved subset and any exclusions. Preserve existing approvals and explicitly leave unreviewed candidates at `pending`. Review each instance separately, including when the parent is already approved.

- **Canonical SQ.** Check that it asks a scientifically meaningful question with a single analytical intent or an inherently joint outcome. Compare related signatures for distinctness, including target or estimand, unit of analysis, comparator, timing, constraints, and evidence standard. Check the assigned objective, domains, and pattern against that intent. If the meaning changes materially, follow the [admission guide](question-admission.md) for IDs and supersession.
- **Concrete SQI.** Confirm that its parent, pattern and bindings align. Check required inputs, endpoints and units, eligibility, comparator, timing, and assumptions. Inspect the linked evaluation for the analysis, split policy, expected output, and acceptance criteria. Ask whether the design and available inputs can answer the bound question at the stated evidence standard. Check timing and grouping for leakage when applicable.
- **Equivalence.** When reviewers adjudicate a pair or revise a relation because of a signature change, update [pair assessments](../review/pair_assessments.yaml). Record the human decision alongside the rationale and link the decision record. Preliminary proposer or critic assessments remain advisory. Record unresolved pairs as deferred.

For an SQ in [questions.yaml](../catalog/questions.yaml), use `pending` for an unadjudicated question, `reviewed` after a human has assessed it but approval is still withheld, and `approved` after an authorized human reviewer explicitly accepts it within the documented scope. Use `review_note` for a concise rationale and the decision record path. For an SQI in [instances.yaml](../catalog/instances.yaml), use `pending` for a deferred or unreviewed decision, `approved` for an accepted instance design, and `rejected` for a recorded decision to decline it.

Create one Markdown decision record per named review under `review/decisions/`, for example `review/decisions/characterization-subset.md`. Include review name, reviewer name or GitHub handle, date, source version and commit, in-scope IDs, decisions, rationale, evidence links, and deferred or disputed items. Commit the record with the YAML updates and link it from the release notes. Use only evidence cleared for the repository audience and summarize any restricted rationale in publishable terms.

## Worked example

This hypothetical pass uses current catalog IDs. Copy the table into the decision record and replace the example metadata and evidence with the actual review details.

```markdown
# Characterization subset
Reviewer: <name or GitHub handle>
Date: <YYYY-MM-DD>
Source: 0.4.0-review at <full reviewed commit SHA>
Scope: SQ-0001 and SQI-0001
Approved subset: SQ-0001 and SQI-0001
Exclusions: all other candidates, including SQ-0002, remain pending in this pass

| IDs | Decision | Rationale | Evidence |
| --- | --- | --- | --- |
| SQ-0001 | Approved | Peak observed VCD is a run-level descriptive target, distinct from time to peak. | [Reviewed signature](../../catalog/questions.yaml) |
| SQI-0001 | Approved | Run, VCD unit, sampling window and linked evaluation define the observed maximum for this scenario. | [Binding](../../catalog/instances.yaml) and [evaluation](../../catalog/evaluations.yaml) |
| SQ-0002 | Pending, deferred | Time-to-peak handling was outside the selected scope. | [Pending SQ](../../catalog/questions.yaml) |
```

Set `SQ-0001.review_status` to `approved` and point its `review_note` to the decision record. Set `SQI-0001.review_status` to `approved` and leave `SQ-0002.review_status` at `pending`. In a real review, use commit-pinned evidence links where the exact file revision matters and record any objections and their disposition.

## Evaluation status

Scientific approval concerns the question and design. Evaluation execution is recorded separately in [evaluations.yaml](../catalog/evaluations.yaml). Keep `execution_status: planned` for a protocol without a completed synthetic run. Before recording `executed-synthetic`, add the reproducible fixture, an independently specified numeric or categorical oracle, and the applicable tolerance or other pass criterion. Run the benchmark and commit its result under `benchmarks/` with enough provenance to reproduce it. The result measures recovery of the expected answer under the fixture assumptions. Experimental validation requires representative real data.

## Release checklist

1. The responsible release maintainer verifies the signed-off scope and exclusions, the decision records, and any rights or publication authorization needed for the intended audience. Track repository publication rights in [#14](https://github.com/lewiscelllabs/bioprocess-sq/issues/14).
2. On a review branch, apply the record decisions. Update the declared `catalog_version` and shared `status` consistently in all seven catalog collections: objectives, domains, patterns, questions, instances, evaluations, and supporting. Keep `schema_version` unless the structural contract changes. For example, a maintainer may promote `0.4.0-review` to `0.4.0` with a shared status such as `approved-subset`, once scope and authority are recorded. Document the version, catalog-wide status, approved IDs and exclusions in the changelog and release notes. In a mixed-status catalog, consult the individual record and named decision record for approval.
3. From the repository root, regenerate the catalog summary and instance index, verify the committed copies, run validation and benchmarks, and build the explorer.

   ```sh
   python -m pip install -r requirements.txt
   python scripts/generate_catalog_summary.py
   python scripts/generate_catalog_summary.py --check
   python scripts/validate_catalog.py
   python -m unittest discover -s tests
   python scripts/run_benchmarks.py
   python scripts/run_characterization_benchmarks.py
   python scripts/generate_catalog_explorer.py
   node tests/catalog_explorer.cjs
   ```

   Check the generated `catalog/README.md` and `docs/instance_index.tsv` diffs. [Explorer build and deployment](../explorer/README.md) describes the artifacts and Pages workflow.
4. Submit the change for review and merge after maintainer approval and passing checks. From the exact merged commit, create and push the approved annotated version tag, for example `v0.4.0`, and publish the release notes when authorized. The declared version comes from YAML, the Git tag identifies a release commit, and the explorer's build SHA identifies the checkout used to build that page.
5. Where Pages publication is authorized and enabled, verify the deployment on **Actions → Catalog validation**. If the tag was pushed after the build, dispatch a new run on `main`. Check the site's declared version, review status, tag, build SHA, and both help links. Also check both guide links from the downloadable HTML while online.

## Candidate version history

These informal development iterations preceded the repository's formal tagging and release workflow.

| Iteration | Development milestone |
| --- | --- |
| v0.1 | Initial scientific question registry |
| v0.2 | Machine-readable YAML catalog with objectives, domains, and patterns |
| v0.3 | Structured signatures, preliminary equivalence assessments, and 14 benchmark instances |
| v0.4 | At least one SQI and evaluation plan per canonical SQ, with 25 executable synthetic benchmarks |

The `0.x` series reflects pre-release development. The `-review` suffix in the declared version identifies a candidate awaiting scientific approval. A GitHub prerelease would require a separate release action and tag.
