# Bioprocess SQ maintainer manual

Maintain the catalog through pull requests to `main`. Use the
[contribution guide](../CONTRIBUTING.md) for submission conventions, the
[question admission guide](question-admission.md) for scientific fit and equivalence,
and the [catalog review guide](catalog-review.md) for recording decisions. The
[release checklist](catalog-review.md#release-checklist) covers scoped publication.
The [v0.4 release notes](release-v0.4.md) describe the imported review candidate.

## Repository and publication map

| Location | Role |
| --- | --- |
| [`catalog/`](../catalog/) and [`schemas/`](../schemas/) | Authoritative YAML for objectives, domains, patterns (SQP), canonical questions (SQ), instances (SQI), and evaluations. JSON Schemas define the record contracts. |
| [`review/`](../review/) | Review scope and evidence inputs, pair assessments, and decision audit records. |
| [Catalog summary](../catalog/README.md) and [instance index](instance_index.tsv) | Generated from catalog YAML by `python scripts/generate_catalog_summary.py`. Commit both when regeneration changes them. |
| [`synthetic/generated/`](../synthetic/generated/) and [`benchmarks/`](../benchmarks/) | Synthetic fixtures and benchmark results. CI runs benchmarks in a separate worktree. |
| [Issue forms](../.github/ISSUE_TEMPLATE/) | SQ, SQP and SQI proposals receive automated intake feedback. Catalog feedback is for maintainer triage. Scientific Review accepts the structured Pages handoff. |
| [`explorer/`](../explorer/) and [GitHub Pages](https://lewiscelllabs.github.io/bioprocess-sq/) | Static explorer assets and configuration. CI builds the site and, when public review scope is available, includes the manifest and chunked review bundle under `review/`. The build pins catalog source links to the deployed SHA. |

## GitHub Actions

Open the [Actions tab](https://github.com/lewiscelllabs/bioprocess-sq/actions), select the
workflow and event, and expand the job and failing step. Match the run's SHA to the PR
or deployment you are investigating.

| Workflow and job | Trigger and inputs | Outputs and failure investigation | Token permissions and role |
| --- | --- | --- | --- |
| [Catalog validation](../.github/workflows/catalog-validation.yml), `validate` | Every PR, manual dispatch, and pushes matching the YAML path filters. Reads the checked-out catalog, schemas, fixtures, scripts and explorer assets. | Runs the catalog validator, generated-summary drift check, Python tests, both benchmark runners, and Node/Chromium explorer and review tests. Uploads `catalog-explorer` and available `scoped-release-inspection-demo` files. Open the first failing step. A summary drift error calls for regenerating the summary and index on the PR branch. | `contents: read`. Recommended required PR check. Select the exact check name GitHub shows for this job on a recent PR. |
| [Catalog validation](../.github/workflows/catalog-validation.yml), `deploy-pages` | Successful `validate` on a push or manual dispatch at `main`, with `PUBLISH_EXPLORER=true`. Consumes the Pages artifact that `validate` uploads after checking `explorer/rights.txt`. | Deploys to the `github-pages` environment and reports the site URL. Inspect the artifact upload, deployment job and environment rules. | `pages: write`, `id-token: write`. Deployment only. |
| [Refresh catalog summary](../.github/workflows/catalog-summary-refresh.yml), `refresh` | Push changing `catalog/**` on `main` or manual dispatch. The job runs only on the default branch and regenerates from its catalog YAML. | If there is drift, pushes the summary and index to `automation/catalog-summary` and opens a PR if one is absent. Inspect **Publish summary for review** for branch or PR permission failures. | `contents: write`, `pull-requests: write`. Maintenance workflow. |
| [Scientific submission intake](../.github/workflows/submission-intake.yml), `intake` | Issue opened with an SQ, SQP or SQI title prefix. Reads form headings and confirmation. Checks SQI parent IDs against `catalog/questions.yaml`. | Comments with missing fields or basic intake success. Inspect the GitHub Script step and issue comments. Scientific assessment follows the admission guide. | `contents: read`, `issues: write`. Issue workflow. |
| [Apply scientific review submission](../.github/workflows/scientific-review-intake.yml), `submit` | Issue opened by a user with the `[Scientific review] ` title prefix. Checks out `main` and reads the issue event and encoded handoff. | Comments with a review PR link or validation feedback. Inspect the issue comment and the `scripts/intake_review_issue.py` step. | Workflow default `contents: read`. Job grants `contents: write`, `issues: write`, `pull-requests: write`. Issue workflow. |

## Access and protection for main

**Verified December 6, 2026.** GitHub's effective rules for `main` list the
active **Protect main** ruleset, a pull request requirement, and the required
`validate` check. Required approving reviews are set to **0** and **Require review
from Code Owners** is off. This is the interim policy while the
[catalog-only sign-off check](https://github.com/lewiscelllabs/bioprocess-sq/issues/84)
is being implemented.
An administrator still needs to verify team visibility and access, bypass settings,
and enforcement on a test PR. Organization Actions policy and repository Actions
and Pages settings require verification by the appropriate owners described below.

### Configuration and verification

1. The [CODEOWNERS rule](../.github/CODEOWNERS) routes changes under `catalog/`
   to `@lewiscelllabs/active-lab-members` for review. An organization owner verifies team visibility in the team's
   settings. A repository administrator verifies that the team has **Write** access
   or higher under **Settings → Collaborators and teams**. If needed, grant access
   on this repository. Once the file is on `main`, check GitHub's
   [CODEOWNERS errors endpoint](https://api.github.com/repos/lewiscelllabs/bioprocess-sq/codeowners/errors?ref=main)
   for an empty errors list. Then open a ready-for-review PR against `main` with
   a small catalog change and confirm GitHub requests review from the team. A
   docs-only PR should be outside that routing scope.
   [GitHub CODEOWNERS documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
2. Onboard reviewers through team membership and verify their effective repository
   access in **Settings → Collaborators and teams**. For offboarding, remove them
   from the team and audit direct collaborator grants, outside collaborator access,
   other teams, and organization base permissions. Remove any independent grants
   that still confer write access. Recheck effective access because the Scientific
   Review issue handler accepts any author with effective Write or higher.
3. A repository admin opens **Settings → Rules → Rulesets** and **Settings →
   Branches**. Check that an active rule (including inherited organization rules) or
   classic protection targets `main`. Confirm the pull request requirement and
   require the `validate` status check from GitHub Actions. Compare
   the rule's check name and source with the PR's latest Checks tab. A successful
   Actions run alone does not establish a merge requirement.
4. Inspect ruleset bypass lists and classic protection exceptions, including roles,
   users, teams and GitHub Apps. Keep automation off the bypass lists for `main`.
   For classic protection, enforce the rule for administrators and other roles with
   bypass privileges. On a small PR to `main`, confirm the merge box blocks merging
   until the latest required check has passed. After the catalog-only sign-off
   check is deployed, confirm it also blocks catalog PRs without valid sign-off.
   [GitHub rulesets documentation](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)
5. The organization owner checks **Organization Settings → Actions → General** for
   allowed Actions and the PR creation policy. A repository admin checks the
   corresponding repository page and can verify Pages source, repository Actions
   variables and environment rules. Keep read-only defaults and use the job-level
   grants in the workflow table. Enable **Allow GitHub Actions to create and approve
   pull requests** only where the bot PR workflow needs it and higher-level policy
   permits it. The setting permits both operations. The catalog workflows use it
   for PR creation. Maintainers inspect the proposed decisions before merging.
   [GitHub organization Actions policy](https://docs.github.com/en/organizations/managing-organization-settings/disabling-or-limiting-github-actions-for-your-organization)

## Moderator access and private review intake

The [private intake repository](https://github.com/lewiscelllabs/bioprocess-sq-review-intake)
is the planned destination for moderator submissions. The public explorer still
uses the legacy public form until the private workflow passes its live test and
[#85](https://github.com/lewiscelllabs/bioprocess-sq/issues/85) switches the link.

1. In the **private intake repository**, open **Settings → Collaborators and
   teams**. Grant `lewiscelllabs/active-lab-members` **Read** access. Invite
   external reviewers individually with **Read** access and confirm they accept.
   Review inherited and direct grants. Anyone who can open issues in the private
   repo can submit a proposal. Keep workflow editing and secret administration
   with maintainers.
2. Use an organization-owned GitHub App installed on the public catalog repository.
   Configure the App ID and private-key secret in the intake repo as described
   in the [intake setup guide](https://github.com/lewiscelllabs/bioprocess-sq-review-intake#configure-the-github-app).
   Keep the App's repository permissions scoped to the catalog. The intake uses
   the issue author's GitHub identity and needs no organization membership lookup.
3. To verify before cutover, copy the draft JSON from the explorer's prefilled
   form into **Moderator catalog review** in the private repo without posting
   the public form. Confirm publication clearance and submit one deferral.
   Verify the private reply, public PR, reviewer attribution, and duplicate retry.
   Check that the public PR and audit contain only cleared material. The private
   issue URL stays in the intake repo. A maintainer decides whether to merge.
4. To revoke access, remove the team membership or direct collaborator grant and
   check other grants that could still let the reviewer open issues. Public
   `CODEOWNERS` continues to route catalog PRs independently of private intake.

### Scientific Review PR queues

Bookmark these catalog pull request filters for routine triage.

| Queue | Filter |
| --- | --- |
| [Scientific Review](https://github.com/lewiscelllabs/bioprocess-sq/pulls?q=is%3Apr+is%3Aopen+label%3Ascientific-review) | `is:pr is:open label:scientific-review` |
| [Other pull requests](https://github.com/lewiscelllabs/bioprocess-sq/pulls?q=is%3Apr+is%3Aopen+-label%3Ascientific-review) | `is:pr is:open -label:scientific-review` |

Intake applies the label to new PRs and verified retries. Apply it manually to
older intake PRs if they should appear in the queue. Keep development milestones
for development work. Review the outcome counts and validation findings in the
PR, then open the full audit and inspect the diff before deciding whether to
merge. Audit-only rows record the decision without changing the catalog status
or a pair assessment. The existing branch protections and required reviews apply.

### Future public crowdsourcing

Public crowdsourcing is an option. Before making intake public, decide whether
external contributions are advisory submissions or can request a catalog PR.
Replace the current private-repository gate with a reviewed public intake policy
before changing visibility. For example, allow public suggestions and trigger
PR creation only after an authorized moderator records an explicit approval.
Plan for moderation, spam, and rate limits. Use a fresh public intake repository
unless the existing repo's issues, comments, logs, and history have been cleared
for public release. Until this policy and workflow are in place, keep intake
private. The current workflow rejects events from a public intake repo.

## Pages Scientific Review handoff (legacy public route)


### Private moderator intake rollout

1. Enable Issues and Actions in the private intake repository. Grant `active-lab-members` and invited outside reviewers **Read** access. Check inherited access as well as direct grants. Anyone who can open an intake issue can propose a review. Limit workflow editing and secret administration to maintainers.
2. Install the organization-owned catalog review GitHub App on the public catalog repository with **Contents** and **Pull requests** read/write access. In the private repo's Actions settings, set the `CATALOG_REVIEW_APP_ID` variable and `CATALOG_REVIEW_APP_PRIVATE_KEY` secret.
3. For a test build, add `--hosted-review --review-intake-repo lewiscelllabs/bioprocess-sq-review-intake` when generating the explorer and serve it with the matching hosted review bundle. Test a cleared deferral from the prefilled form using a team reviewer and confirm an invited outside reviewer can use the form with Read access. Confirm the private reply, the issue author's login in the public audit, and the absence of the private issue URL in the public PR and audit. Resubmit the same payload as the same issue author and check that both replies point to one PR. Close the smoke-test PR after inspection.
4. After these checks pass, set the public repository Actions variable `REVIEW_INTAKE_REPO` to `lewiscelllabs/bioprocess-sq-review-intake` and run the Pages build from `main`. Verify the deployed form, then retire the legacy public issue template and intake workflow in the same rollout. With the variable unset, the explorer still uses the legacy route.

### Legacy public intake

The hosted editor uses the manifest’s Reviewer label for new drafts and accepts reviewer values from existing saved progress files. Intake overwrites the draft Reviewer with the authorized issue author's login before building the PR and audit.


1. A reviewer loads the current catalog on Pages, inspects the pinned evidence and
   submits the decisions through the prefilled public GitHub issue. Issue content is
   public, including encoded data. Use only public evidence and rationale.
2. Intake checks the issue author's current repository permission. The submission
   code rebuilds the public scope from Git, checks the pinned evidence for drift
   against current `main`, validates the selected SQ/SQI dispositions using the
   decision preview, and validates the resulting catalog.
3. The job uses its scoped `GITHUB_TOKEN` to push a
   `scientific-review/<digest>` branch, open or recover a PR, and comment on the
   issue. The PR includes the scoped changes, any generated updates, and a decision
   audit with authenticated reviewer, issue provenance and digests.
4. A maintainer compares the PR diff and audit with the submission, verifies
   scientific decisions and check results, then decides whether to approve and
   merge. **Approve workflows to run** allows CI to execute. GitHub can require this
   for external fork PRs under the fork approval policy and separately for PRs
   opened with `GITHUB_TOKEN`, including bot PRs from this repository. PR review
   approval is recorded separately under **Files changed → Review changes**.
   [GitHub token and workflow triggers](https://docs.github.com/en/actions/concepts/security/github_token)

After deployment, run the [maintainer smoke test](catalog-review.md#enable-hosted-submission)
with one pending SQ and one pending SQI from different chunks. Confirm the issue
links to the bot PR and inspect the scope, authenticated reviewer, original issue
and digests. Resubmit identical decisions as the same reviewer to confirm both
issues link to the same PR. Leave the proposal open for human review.

## Troubleshooting

| Symptom | Where to look |
| --- | --- |
| PR creation setting is grayed out | Confirm repository admin access. Ask the organization owner to check the organization policy and any inherited enterprise restrictions. A repository admin cannot override a higher-level restriction. Also check the intake run for PR creation denial. |
| Required check is blocked or missing | Open the PR merge box and Checks tab. If workflow approval is pending, inspect the PR before allowing the run. If validation failed, inspect its job logs and rerun after correcting the cause. If the run passed but GitHub still expects a check, compare the exact name and source in the rule with the current PR job. |
| Stale submission | Reload the current catalog, review the new evidence and submit a fresh issue. Intake triggers on issue creation. For a transient failure with unchanged evidence, submit the same decisions again as the same reviewer to recover the original PR. |
| Pages is missing or stale | Verify **Settings → Pages → Source** uses GitHub Actions, the repository Actions variable `PUBLISH_EXPLORER` is `true`, and the `github-pages` environment allows deployment from `main`. Check that the push matched the workflow filters, validation and the rights check passed, and the upload and deployment succeeded. If the change missed the push filters, dispatch **Catalog validation** on `main`. Compare the deployed build SHA with the expected commit. |

When changing workflows, issue forms, publishing gates, or repository access rules,
update this manual in the same PR or settings review. Check job names, permissions,
triggers and outputs against the YAML and label live settings with the date verified.
