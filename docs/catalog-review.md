# Scientific review and catalog releases

## Review the current catalog on GitHub Pages

1. Open **Scientific Review** and click **Load catalog**. Check the version and commit above the queue. The status report counts records in the loaded scope by record type and saved review status, including zero counts. Click a count to open its filtered list, or use the **SQs**, **SQIs** and **Review status** controls. Open a record and use **Previous matching record**, **Next matching record** or **Return to filtered list** to move through that list. The context panel shows the prior decision and rationale when available. Enter the proposed status, rationale and evidence reference in **Draft decision**. Objections, exclusions and applicable equivalence decisions are under **More decision fields**.
2. Click **Submit for review**, check the IDs and dispositions, then click **Open GitHub issue**. Sign in to GitHub with repository write access if prompted and click **Create issue**. The issue and its contents are public. If the encoded handoff is too large, select fewer records and try again.
3. Follow the issue for a PR link or validation feedback. For a transient failure, reopen a prefilled issue with the same decisions to recover the same PR. For stale evidence, reload the current catalog and review the new evidence before submitting. Drafts stay in the explorer tab.

For the legacy public route, the Pages build generates `review/manifest.yml` and an audience-cleared chunked bundle from the deployed commit. The queue includes public SQs and SQIs across all five review statuses. The Action checks the GitHub issue author's current write access, reconstructs the public scope from Git, and validates the selected subset with the existing decision preview. The proposal includes the audit, scoped catalog and pair changes, and any required instance index update. The audit records the original submission issue and input digests. A maintainer reviews the PR before merging.

Hosted review uses the manifest’s default Reviewer label for new drafts. GitHub records the submitting issue author, which intake uses as the reviewer of record. Hosted drafts store the UTC date and reviewer label as metadata. Saved progress preserves both values. Legacy hosted drafts with an empty or invalid date receive the current UTC date when imported.

Use **Save progress** for incomplete work. To resume, load the matching catalog or packet and choose **Debug → Import draft JSON**. **Debug** also contains **Open review packet**, **Download draft JSON** and raw catalog source links for the open record. Offline builds show the file controls directly and continue to use the packet's assigned reviewers and editable decision dates.

### Use private moderator intake when configured

Open **Submit for review → Open GitHub issue** and sign in with an account that can access the private intake repo. If GitHub shows a 404, check the signed-in account or ask a maintainer for access. Confirm that the selected decisions, rationale and evidence references are cleared to appear in the public catalog and audit, then check the required **Publication confirmation** box and click **Create issue**. GitHub’s issue form requires the checkbox. If an issue reaches intake without the checked confirmation, the workflow replies privately with a validation error before creating any public PR. Stay on the private issue after submitting. Refresh the page if the workflow reply isn’t visible yet. The reply gives a public PR link or explains what to correct.

Open the linked public PR to complete GitHub review. A maintainer or requested reviewer opens **Files changed** (or **Add your review**) and compares the proposed catalog edits with the decision audit under `review/decisions/`. Check that the intended records changed status, deferrals are recorded in the audit, and unrelated records are untouched. Use **Review changes** to submit **Approve**, **Request changes**, or **Comment** as appropriate. Approval records your review. A maintainer merges separately after required checks and approvals pass.

 The workflow uses the issue author as the verified reviewer. **Save progress** downloads a local file and does not submit an issue.

### Enable legacy public submission

In the repository's **Settings → Actions → General → Workflow permissions**, enable **Allow GitHub Actions to create and approve pull requests**, subject to organization policy. The submission workflow creates a PR with its scoped `GITHUB_TOKEN`. A maintainer may need to approve the PR's workflow runs from the PR page. Maintain the usual branch protection and human review on `main`.

Once the feature is deployed, have a maintainer submit an existing pending SQ and SQI from different chunks. Check the issue for the PR link and inspect the resulting diff, original issue provenance, authenticated reviewer, and digests. Submit the same decisions again to verify both issues point to the same PR. Use the release checklist below to prepare a release from reviewed decisions.

## Review scope and decisions

Before starting, choose a review name and record the declared catalog version, the full source commit SHA, and the exact canonical question (SQ) and instance (SQI) IDs in scope. Use a versioned manifest if the list is large. A lab maintainer names the reviewers and records the approved subset and any exclusions. Preserve existing approvals and explicitly leave unreviewed candidates at `pending`. Review each instance separately, including when the parent is already approved.

- **Canonical SQ.** Check that it asks a scientifically meaningful question with a single analytical intent or an inherently joint outcome. Compare related signatures for distinctness, including target or estimand, unit of analysis, comparator, timing, constraints, and evidence standard. Check the assigned objective, domains, and pattern against that intent. If the meaning changes materially, follow the [admission guide](question-admission.md) for IDs and supersession.
- **Concrete SQI.** Confirm that its parent, pattern and bindings align. Check required inputs, endpoints and units, eligibility, comparator, timing, and assumptions. Inspect the linked evaluation for the analysis, split policy, expected output, and acceptance criteria. Ask whether the design and available inputs can answer the bound question at the stated evidence standard. Check timing and grouping for leakage when applicable.
- **Equivalence.** When reviewers adjudicate a pair or revise a relation because of a signature change, update [pair assessments](../review/pair_assessments.yaml). Record the human decision alongside the rationale and link the decision record. Preliminary proposer or critic assessments remain advisory. Record unresolved pairs as deferred.

SQs and SQIs share the five statuses listed below. Each record has its own status in [questions.yaml](../catalog/questions.yaml) or [instances.yaml](../catalog/instances.yaml). An SQ also uses `review_note` to point to its latest status change audit.

Create one Markdown decision record per named review under `review/decisions/`, for example `review/decisions/characterization-subset.md`. Include review name, reviewer name or GitHub handle, date, source version and commit, in-scope IDs, decisions, rationale, evidence links, and deferred or disputed items. Commit the record with the YAML updates and link it from the release notes. Use only evidence cleared for the repository audience and summarize any restricted rationale in publishable terms.

## Generate a review queue and evidence packets

Use the [v1 manifest schema](../schemas/review-manifest.schema.json) and the [inspection manifest](../review/example-review-manifest.yaml). Replace the sample reviewer with the assigned reviewer's name or handle and choose exact IDs from the pinned catalog. Include a rationale for each included or explicitly excluded record. IDs absent from the inclusion list have no queue row. An SQ and its SQIs are independently selectable. A packet may show linked SQIs, the parent SQ, and related SQs as context. Explicit exclusions suppress those records from context. An excluded parent can still supply classification to its independently selected SQI.

Record a prior decision only for an included ID, with the earlier reviewer's name, decision, and rationale. Supply the latest applicable prior decision per ID and retain complete history in the original decision records. The preview reports prior decisions separately from catalog statuses and uses neither to apply scientific changes.

From a checkout with the pinned commit available locally, run:

```sh
python -m pip install -r requirements.txt
python scripts/generate_review_packets.py review/example-review-manifest.yaml --format markdown > /tmp/scientific-review.md
python scripts/generate_review_packets.py review/example-review-manifest.yaml --kind SQI --objective forecasting --domain productivity --review-status pending > /tmp/scientific-review.json
```

The sample shows `SQ-0001` and `SQI-0001` with a verified synthetic pass, `SQ-0127` and `SQI-0132` with a planned evaluation, and the preliminary `SQ-0127` / `SQ-0128` overlap assessment. Inspect the signature, related signatures, bindings, evaluation plan, and the recorded synthetic result with its runner provenance. Copy the sample, edit the included and excluded IDs and their rationales, and rerun the commands to inspect a different subset. Ask for adjustments in the pull request before the static reviewer interface consumes the contract.

### Preview contract

- `session` holds the manifest metadata, including exact scope and prior decisions. `queue` has one row per included ID with kind, parent SQ ID, objective, domain IDs, pattern IDs, and catalog review status. CLI filters narrow the queue and corresponding packets and findings by intersection while retaining the complete session scope.
- `packets` is keyed by queue ID. Each packet contains catalog records, applicable prior decision metadata, and commit-pinned source links. Related records include the recorded assessment status and any recorded human decision. Preliminary relations remain advisory. Links resolve only for audiences authorized to access the repository.
- `execution.status` distinguishes `planned`, `missing` (no matching usable result inputs or recorded result), `unverified` (a result exists but its provenance fails verification), `verified-pass`, `verified-fail`, and `withheld`. Verification checks the stored result batch and its input digests against the pinned snapshot. Synthetic verification measures computational recovery under fixture assumptions. `advisory_findings` separately surfaces execution gaps, failures, redaction, and revision drift.
- `revision.status` is `current`, `different-commit-same-evidence`, or `evidence-drift`. The CLI compares the pinned catalog, pair assessments, decision records, benchmark metadata, runners, results, and pinned public fixtures against committed `HEAD` by default. Use `--compare-to origin/main` or a proposed commit to inspect another revision. Commit any proposed evidence edits before comparing. The CLI ignores worktree edits, rejects an unavailable source SHA or catalog version mismatch, and keeps packets pinned when the comparison detects drift.
- Keep the manifest and previews within the authorized catalog audience. Write scope rationales, prior decisions, and free-text records in terms cleared for that audience. The CLI withholds instance and evaluation details tied to restricted or unregistered datasets and omits their manifest rationales and prior decisions. It omits shared instance and evaluation links when those files include a withheld row. The preview includes verified result summaries and their checksums. Raw fixture rows, aggregate result files, sidecars, and dataset access details stay outside the export. Keep this local preview out of Pages distribution pending the repository's publication clearance.

### Run scientific preflight

Use the same manifest to generate an offline, read-only preflight preview.

```sh
python scripts/generate_review_packets.py review/example-review-manifest.yaml --preflight --format markdown > /tmp/scientific-preflight.md
python scripts/generate_review_packets.py review/example-review-manifest.yaml --preflight > /tmp/scientific-preflight.json
```

The preview adds an optional `preflight` object with `version`, `source_sha`, `revision_status`, and `findings`. It uses the same scope, redaction and queue filters as the review packets. A finding has a queue `id` and a subject `record_id`. A linked SQI can appear under its own queue row and its parent's row. `rule`, `category`, `severity`, `evidence`, `uncertainty`, `suggested_action`, and `tool` give consumers enough information to group findings and trace them to packet fields and commit-pinned sources. Consumers should render all imported text as plain text.

| Category | Severity | Evidence used |
| --- | --- | --- |
| Structural | Error | Catalog JSON Schema and pinned classification, binding, or execution-status fields |
| Scientific | Review | Signature fields, existing pair assessments, local admission retrieval, and protocol or binding fields |
| Execution | Warning | Fixture and oracle declarations and the existing benchmark result and provenance verifier |

Run `python scripts/validate_catalog.py` for repository-wide structural checks. Invalid parent or evaluation references can prevent packet assembly and are reported by the packet generator. Preflight reports selected-record issues after assembly and does not edit the catalog or run benchmarks. A missing, stale, or failing execution has no bearing on the recorded human decision, and a planned evaluation stays planned.

The scientific rules are deliberately conservative. Lexical retrieval proposes at most three extra candidates per question with high normalized similarity, or moderate similarity and a matching target. Read both signatures before interpreting the relation. Leakage checks recognize some grouped split and cutoff wording and flag some explicit conflicts, such as row-level random splits or post-origin features. Inspect actual partitions and feature timestamps to adjudicate these prompts. Older bindings often embed endpoints, units, comparators, and timing in prose. Review the eligibility and analysis text where a field is absent, and inspect known false positives such as deterministic descriptive fixtures, unitless or categorical outputs, and legitimate comparators documented only in a protocol.

For the maintainer checkpoint, inspect `SQ-0001` and `SQI-0001` alongside `SQ-0127` and `SQI-0132` in the Markdown report. The first pair has no preflight findings and a verified synthetic pass. `SQ-0127` has `recorded-overlap` with `SQ-0128` because a fixed future time can coincide with harvest. `SQI-0132` has a planned run and declares a grouped split and information cutoff. The regression test `test_preflight_reports_structural_changes_and_possible_leakage` uses a disposable copy of these records with a signature mismatch, missing oracle/result, and row-level split and post-origin inputs. Inspect the example and propose changes to rule priorities or wording in the pull request before the static Scientific Review Explorer consumes this export.

### Compare sibling SQIs

Run the local comparison from the repository root. The first command scans
existing siblings. The second checks a candidate batch against the baseline
catalog and compares candidates within that batch.

```sh
python scripts/check_sqi_siblings.py
python scripts/check_sqi_siblings.py --batch-dir /path/to/candidate-batch
```

The batch directory contains `instances.yaml` and `evaluations.yaml` with
the usual catalog headers and schema-valid collections containing only the new
records. Use unique instance and evaluation IDs, existing parent SQ IDs and
reciprocal evaluation links. Use an empty `evaluations` list if the plans are
still missing. Keep the baseline separate from the candidate records. Use
`--catalog-dir` to point to a clean baseline checkout's `catalog/` directory
if the working catalog already contains the proposed additions.

The JSON report names both SQIs, their parent and evaluation IDs, and the
matching, differing and unresolved field paths. It compares the declared
bindings, including any endpoint, comparator, timing or evidence-standard
bindings, alongside eligibility, analysis plan, expected output, metric,
acceptance criterion and split policy. It ignores classification-only bindings,
question wording, binding notes and execution metadata such as fixture and oracle
values. Mapping order and whitespace are normalized. Case, units and list order
are preserved, and the check does not infer aliases or convert units.

- `sqi-structured-match` means all compared fields agree.
- `sqi-potential-overlap` means the bindings agree and the evaluation protocol differs.
- `sqi-insufficient-comparison` identifies missing or unresolved values, differing
  binding keys, incompatible value shapes or missing reciprocal plans. Review
  any known matches and differences alongside the unresolved fields.
- `binding_differences` lists comparable pairs with differing bindings for
  reviewers who want to inspect the scientific rationale for separate designs.

Review preflight shows the first three findings on parent SQ packets when both
siblings are visible in that packet. Excluded or withheld records do not
participate in packet comparisons. The standalone command reads the local files,
so share its findings only with an audience cleared for those records. Both
paths are advisory and leave records and statuses untouched.

For the coverage expansion in [#13](https://github.com/lewiscelllabs/bioprocess-sq/issues/13),
run the batch command before opening each PR. Include the flagged pairs and the
scientific rationale for keeping any flagged overlaps. One batch PR is sufficient
for this check.


#### Optional local proposer and critic input

An authorized reviewer can import local JSON with `--assessments /path/to/assessments.json`. The [schema](../schemas/review-assessments.schema.json) requires the exact source SHA, selected record, proposer or critic role, model identity, uncertainty, limitations, rationale, suggested action, and evidence fields as JSON Pointers into the distributable packet. An optional relation uses the admission vocabulary and must reference a question already linked in the packet's pair context. Roles can use the same model and provide no evidence of independent review. Keep the advisory file and its free text inside the authorized audience boundary.

For example, save this JSON and pass its path with the example manifest above.

```json
{
  "schema_version": 1,
  "source_sha": "8707f3da1c16b40dd6fcb59828c3884ec3ce2dbf",
  "assessments": [{
    "record_id": "SQ-0127",
    "role": "critic",
    "model": "Example model identifier",
    "candidate_id": "SQ-0128",
    "relation": "partial_overlap",
    "evidence_fields": ["/catalog_records/question/signature/temporal_scope", "/catalog_records/related_questions"],
    "rationale": "A fixed target day can coincide with harvest.",
    "uncertainty": "Depends on whether the harvest event is defined by time.",
    "limitations": "Illustrative input based on pinned catalog text.",
    "suggested_action": "Compare target timing and the definition of harvest."
  }]
}
```

The tool makes no external calls. An assessment pinned to a different SHA is rejected. If the comparison revision changes the evidence, the export carries `evidence-drift` and remains pinned to the original SHA.

## Review a large catalog scope

A single-file review import has a 5 MiB limit. Evidence packets include the full linked records, evaluations, and pair context for each selected item. A pending-catalog measurement at `d1b2a5b` covered 436 SQs and SQIs. The single packet with preflight was 3,225,801 bytes. A representative draft with a decision for every record was 183,349 bytes. Evidence drives the limit, and additional records or prior-review notes can push a packet over it.

### Host one logical review

After publication clearance, build the explorer and its bundle from the same clean checkout. Use an unfiltered, audience-cleared manifest whose full source SHA is that checkout's `HEAD`. For a pending-catalog review, include each pending SQ and SQI explicitly. Use the actual reviewer assignments and clear the manifest text, prior decisions, and any optional preflight assessments for the same audience as the explorer.

```sh
python scripts/generate_catalog_explorer.py --hosted-review --output /tmp/review-site/index.html
python scripts/generate_review_packets.py /path/to/review-manifest.yaml \
  --preflight --hosted-bundle /tmp/review-site/review
```

Serve `index.html` and its sibling `review/` directory together over HTTPS. In Scientific Review, choose **Load catalog**. The index contains the pinned SHA, full scope, queue and findings. Selecting a record fetches its evidence file and verifies its digest. Each file is bounded independently at 5 MiB, with structural limits applied during generation and loading. Importing drafts fetches evidence for the imported records as needed. Drafts from different evidence files share one scope and export through the existing v1 decision workflow. For separately scoped bundles, use the offline export and preview workflow below.

### Generate explicitly scoped offline batches

```sh
python scripts/generate_review_packets.py /path/to/review-manifest.yaml \
  --preflight --offline-batches /tmp/review-batches
```

Open each `batch-NNN-packet.json` using **Open review packet** in a local explorer copy. The generator preserves complete evidence per selected record, the original source SHA, and explicit exclusions. Each batch has its own name, included IDs, and matching `batch-NNN-manifest.json`. Import progress into its original batch. When previewing a decision patch, pass the matching manifest and draft to `preview_review_decisions.py`. Adjudicate each batch independently and recheck for evidence drift before applying a patch.

## Fill in the decision form

- **Evidence references** identify the source or packet section you inspected. For an SQ reviewed on its own, enter “SQ-0127 review packet, forecast target and temporal scope.” Cite a related record only if you relied on it. Use commit-pinned references cleared for the review audience.
- **Rationale** explains how that evidence led to the disposition. For example, “The forecast target and horizon are clear enough to review. Approval awaits validation.” For a deferral, identify what needs to be resolved.
- **Exclusions** identify what the decision leaves out and why. For example, “The linked instances await separate review.” This note documents the decision. The manifest controls the scope.
- **Objections** record objections and their resolution in publishable terms.

| Proposed status | Effect on an SQ or SQI after merge |
| --- | --- |
| Pending | Marks the record as awaiting scientific assessment. |
| Reviewed | Records completed scientific assessment while approval is outstanding. |
| Deferred | Pauses review. The required rationale explains what evidence or work would allow review to resume. |
| Approved | Records explicit human acceptance of this record. |
| Rejected | Records the decision to decline this record. |

The regular workflow permits transitions among these statuses until approval. Once approved, a record can retain that status through this workflow. Changing it requires separate human adjudication. The audit records the submitted decision and previous status. Local drafts and open PRs leave deployed counts at their last merged values.

The #101 catalog migration sets SQI-0001 to `deferred` based on the committed decision in PR #91, whose audit recorded the original `pending` status. An untouched Pending record remains Pending. For any other historical audit-only deferral, check the latest merged decision and catalog status before backfilling through a reviewed catalog PR. Hosted packets show the latest structured decision from the pinned first-parent history as context. The pinned catalog YAML supplies the current status, so a later merged status takes precedence over historical rationale. Offline packets use their pinned manifest for prior decision context. Decision and progress JSON retain their v1 shape and original commit checks.

## Submit scoped decisions from an offline export

Load an **unfiltered** packet for the chosen manifest, then use **Download draft JSON** to export validated decisions. You can also author JSON using the [v1 decision schema](../schemas/review-decisions.schema.json) and [example export](../review/example-review-decisions.json). Each submitted row requires an assigned reviewer, calendar date, explicit disposition, rationale, and evidence reference, including for a deferral. An omitted row appears in the audit as having no submitted decision and retains its current status. Review each SQI independently of the parent SQ.

For an equivalence decision, use an existing pair visible in the pinned packet. An included SQ can assess a contextual candidate unless the candidate was explicitly excluded. The decision applies only to the pair. Record `narrower` and `broader` from the perspective of the submitting SQ, which is stored as `subject_id`. Deferred and disputed pairs retain the preliminary assessment and remain open in preflight. A later review of that same pair links to the previous decision record. Refer existing approvals, settled pair revisions, and material edits to scientific meaning, IDs, or supersession to the [question admission process](question-admission.md) for explicit adjudication.

Required fields have a red asterisk. If an edited record is incomplete, the download stops and the explorer lists every affected record and field. Follow a record link to see its inline errors. Untouched queue records require no entries. Your edits remain in the tab. Use **Save progress** to download incomplete work for later and **Import draft JSON** with the same packet to resume it. Use the validated decision export as input to patch preview.

1. **Submit for adjudication.** Use a GitHub PR containing the manifest and export, or attach them to an issue where the audience is authorized to see them. As the assigned reviewer, confirm the submission from your GitHub account and identify the exact export or commit you endorse. Before uploading, replace sensitive rationale with a cleared summary and check the manifest, evidence references, objections, and any proposer or critic input. Keep restricted inputs, patches and audit records within their authorized audience.
2. **Validate the submission.** A maintainer checks the review assignment and confirms the reviewer's GitHub identity and authority for this scope. Check repository access and collaborator permissions in GitHub. Confirm any submitted decisions from other named reviewers with those reviewers' own GitHub accounts. A draft reviewer field, file author, or successful CI check is insufficient evidence of authority. Record the adjudication in the PR against the exact export and source SHA. If scope or evidence changed, regenerate and re-review instead of editing the source SHA on an old draft.
3. **Preview and inspect.** On a clean branch cut from the current target, generate the patch against committed `HEAD`. The CLI prints a unified diff containing only scoped YAML value edits and a new Markdown audit with any applicable advisory findings. Pass the same optional `--assessments` file used for preflight if it was part of the review. Preview reads the pinned snapshot and compares committed evidence. It leaves the index and working tree untouched. Inspect the patch and run `git apply --check` from the same base. Keep the patch outside the repository until authorization is recorded.
4. **Apply and request review.** Once the assigned human reviewers have explicitly authorized the decisions in GitHub and the maintainer has verified the base is current, apply the inspected patch with `git apply /path/to/review.patch`. Regenerate the catalog summary and instance index and run the catalog validator and regression tests. Commit the updates together. Link the adjudication and authorization in the resulting PR. A maintainer inspects the exact diff, scope, audit, objections, deferred items, and source before approving and merging. If the target changes, regenerate the preview and re-check for drift before merging. Follow the release checklist for versioning and release notes.

### Maintainer inspection checkpoint

The example export contains illustrative decisions. Run this preview on the tool branch and inspect it without applying it.

```sh
python scripts/preview_review_decisions.py review/example-review-manifest.yaml review/example-review-decisions.json > /tmp/bioprocess-review.patch
git apply --check /tmp/bioprocess-review.patch
git diff --exit-code
```

The preview proposes `reviewed` for `SQ-0127`, records its dispute with `SQ-0128`, and lists `SQI-0132` as deferred in `review/decisions/existing-catalog-inspection.md`. It proposes a durable instance status of `deferred`. For the actual checkpoint, assign the reviewers in a newly named manifest, pin the current evidence, and inspect a real proposed decision record and YAML diff for a small SQ/SQI subset. Record the outcome in GitHub before applying any scientific approval.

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

### Preview a scoped release

Use a clean checkout of the exact target branch, with Python dependencies and Node.js installed. Fetch the intended remote's tags first. Keep the review manifest, decision export and generated artifacts outside the checkout. Use the same optional `--assessments` JSON provided for adjudication. The release preview validates and applies the approved-looking changes only in a disposable checkout. It never authorizes them.

This example uses **illustrative decisions on existing records**. The output shows withheld approval for `SQ-0127`, deferral for `SQI-0132`, its related disputed SQ pair, and exclusion of `SQ-0002`. It grants no approval. Choose your own unused candidate version and output path for a real review.

```sh
python -m pip install -r requirements.txt
git fetch --tags origin
python scripts/generate_review_packets.py review/example-review-manifest.yaml --preflight > /tmp/scoped-review-packet.json
inspection=$(mktemp -d)
python scripts/prepare_catalog_release.py dry-run \
  review/example-review-manifest.yaml review/example-review-decisions.json \
  --version 0.4.0 --status approved-subset --tag v0.4.0 --output "$inspection/candidate"
git apply --check "$inspection/candidate/release.patch"
git diff --exit-code
```

Open the generated `index.html` offline. For the reviewer walkthrough, load the packet in the original explorer at the base revision, inspect the queue and findings and draft decisions. Download the draft JSON, then pass it as the second input to `dry-run` in a fresh output directory. Use the candidate HTML to inspect the proposed catalog version, shared status and individual decisions. Its header identifies the **base** commit and the patch SHA-256. GitHub source links point to the base. The candidate contents correspond to the patch in the same artifact folder.

- `release.patch` contains the scoped YAML value edits, audit, synchronized collection metadata, changelog and generated files. Check the patch against the reported base. Regenerated benchmark fixtures, results or evidence may change with inputs or the local toolchain. Inspect any such diffs before committing.
- `release-notes.md` gives exact newly and previously approved IDs, exclusions, decision record and evidence links, and workflow component revisions. Resolve the decision link from the repository root after applying the patch. Review deferred and disputed items in the audit.
- `readiness.json` lists check commands by stage, results, artifact hashes and outstanding human gates. A successful exit means technical checks passed. Each run uses a new output directory. When repeating the same inputs at the same base with the same toolchain, compare patch hashes. A stale evidence error requires generating a fresh packet and obtaining decisions against that evidence.
- `index.html` is an offline inspection artifact. Keep all four files within the authorized review audience.

### Record the maintainer pilot for #13

In the PR, record the maintainer's GitHub handle, date, pinned SHA and manifest, exact SQ/SQI IDs inspected, draft export or its digest, release patch digest, screenshots cleared for that audience, and findings and fixes. The maintainer should exercise the queue, findings, decision export and dry-run diff with actual existing records. Capture the maintainer's acceptance or list the remaining blockers. A test fixture, illustrated decision and passing automation do not record that acceptance. Keep #23 open until its acceptance criteria are fulfilled and reviewed PRs are merged. #13 does not require a release or #14 clearance.

### Tag and publish after authorization

An authorized release maintainer records scientific sign-off for the scoped decisions, passing checks, and rights clearance from [#14](https://github.com/lewiscelllabs/bioprocess-sq/issues/14). For a release preparation PR incorporating the scoped changes, inspect the patch, its decision audit and the authorization against the exact inputs. Apply it only from the reported base. Follow the normal review and merge workflow. If another decision PR merged first, evaluate the merged changes and their audited decisions before preparing release metadata. Reusing an already-applied export as new decisions will fail the stale-evidence or duplicate-audit check.

After the release preparation PR merges, identify the approved full merged SHA in GitHub. From a clean checkout of that exact commit, verify the declared version, shared status and release notes. The following commands are a separate maintainer action after authorization. Set `APPROVED_RELEASE_SHA` to the recorded merged SHA and `RELEASE_VERSION` to the approved YAML version.

```sh
git fetch --tags origin
git switch --detach "$APPROVED_RELEASE_SHA"
python scripts/prepare_catalog_release.py verify-tag --before-tag \
  --approved-sha "$APPROVED_RELEASE_SHA" --version "$RELEASE_VERSION" --tag "v$RELEASE_VERSION"
git tag -a "v$RELEASE_VERSION" "$APPROVED_RELEASE_SHA" -m "Bioprocess SQ catalog $RELEASE_VERSION"
python scripts/prepare_catalog_release.py verify-tag \
  --approved-sha "$APPROVED_RELEASE_SHA" --version "$RELEASE_VERSION" --tag "v$RELEASE_VERSION"
git push origin "refs/tags/v$RELEASE_VERSION"
```

After the verifier passes and the tag is visible in GitHub, a maintainer can publish the reviewed release notes against the existing tag in GitHub Releases. Use a commit-pinned GitHub link to the decision audit in the published notes.

Where Pages publication is authorized and enabled, check **Actions → Catalog validation**. Tag pushes do not rebuild Pages. If the tag was pushed after the build, dispatch the workflow on `main` and check the deployed declared version, shared status, scoped record statuses, tag, full build SHA, source links and both review help links. An exact release badge requires building the tagged commit. If `main` has advanced, the site will show its own build SHA and the previous release tag. Verify downloaded HTML against the hosted binary and retain the Actions run URL and artifact digest. The CI project-path test checks hosted rendering and GitHub link targets before deployment.

## Candidate version history

These informal development iterations preceded the repository's formal tagging and release workflow.

| Iteration | Development milestone |
| --- | --- |
| v0.1 | Initial scientific question registry |
| v0.2 | Machine-readable YAML catalog with objectives, domains, and patterns |
| v0.3 | Structured signatures, preliminary equivalence assessments, and 14 benchmark instances |
| v0.4 | At least one SQI and evaluation plan per canonical SQ, with 25 executable synthetic benchmarks |

The `0.x` series reflects pre-release development. The `-review` suffix in the declared version identifies a candidate awaiting scientific approval. A GitHub prerelease would require a separate release action and tag.
