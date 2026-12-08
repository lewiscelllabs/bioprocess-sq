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
| [Catalog sign-off policy](../.github/workflows/catalog-signoff.yml), `evaluate` | Main-targeted PR, completed review signal, or manual run on main. | Publishes `catalog-moderator-signoff` on GitHub’s PR test merge commit through the dedicated App. | Workflow token reads Contents and Pull requests. App token reads organization Members and writes Commit statuses. |
| [Scientific submission intake](../.github/workflows/submission-intake.yml), `intake` | Issue opened with an SQ, SQP or SQI title prefix. Reads form headings and confirmation. Checks SQI parent IDs against `catalog/questions.yaml`. | Comments with missing fields or basic intake success. Inspect the GitHub Script step and issue comments. Scientific assessment follows the admission guide. | `contents: read`, `issues: write`. Issue workflow. |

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
   to `@lewiscelllabs/bioprocess-sq-moderators` for review. An organization owner verifies team visibility in the team's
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

### Catalog sign-off

The policy evaluates the full PR diff, including both sides of a rename.
Only paths under `catalog/` are governed. A PR outside that directory passes
automatically. For a catalog PR, a current moderator who opens the PR needs no
approval. For any other author, including the private intake publication bot,
a current moderator must use **Review changes → Approve → Submit review** on
the public PR. An eligible human intake submitter can approve the bot's PR.

The workflow checks GitHub's recorded approval against the current head, so a
new commit requires a new approval for a non-moderator's PR. A dismissed approval
or a later request for changes from the same reviewer supersedes their approval.
Membership is checked at evaluation time using the
[GitHub team membership API](https://docs.github.com/en/rest/teams/members#get-team-membership-for-a-user)
and the `CATALOG_SIGNOFF_TEAM` environment variable. After a membership change,
run **Catalog sign-off policy** on `main` for affected open PRs.

The review signal runs without credentials, checkout, or artifacts. Its
completion triggers the privileged policy from trusted `main`. That job reads
the current PR and reviews directly from GitHub and treats PR Git objects as
data. Submit review signal workflow changes separately from catalog changes
when the author isn’t a moderator. This preserves automatic approval
dismissal for PRs that need a moderator review. The App posts its verdict on the PR test merge commit so an approval
decision is evaluated in the context of that PR. GitHub must be able to compute
a test merge commit. Resolve conflicts before retrying.

### Sign-off deployment and ruleset cutover

1. Follow the [qualified install configuration](qualified-install.md#githubcom-catalog-sign-off-setup-and-qualification).
   Keep the dedicated App scoped to organization **Members: Read** and
   repository **Commit statuses: Read and write**. Keep the App credentials and
   the moderator team slug in the `catalog-signoff` environment restricted to
   `main`.
2. Qualify docs-only, moderator-authored, outside-author, and #68 bot PRs.
   Check that stale, unauthorized, dismissed, and superseded approvals cannot
   satisfy the gate. Check catalog deletions and renames across `catalog/`.
   Verify both the automatic PR trigger and the review-triggered reevaluation.
3. In **Protect main**, preserve the PR requirement and `validate`. Require
   `catalog-moderator-signoff` from the dedicated App and enable **Require
   branches to be up to date before merging**. If the earlier `catalog-signoff`
   context was required, replace it in the same ruleset edit. The new status name
   keeps results from the earlier comment-based policy out of the new gate.
   Keep required approvals at **0** and **Require review from Code Owners**
   off. CODEOWNERS routes review requests. Check inherited rules, classic
   protection, and bypass lists.
4. Verify the merge box on the trial PRs, then record the effective rules,
   expected App, date, and trial PR links. If rolling back the gate, first
   restore the approved interim review protection, then remove the status
   requirement. Preserve `validate`, the PR requirement, and unrelated protections.

If a review did not update the status, inspect **Catalog PR review signal**
and the subsequent **Catalog sign-off policy** run. Check fork workflow
approval and Actions event policies when a run is missing. For a missing or
stale status after resolving conflicts or updating from `main`, manually run
**Catalog sign-off policy** on `main` using the public PR number. Use the
PR's merge box and status details to check the verdict.

## Moderator access and private review intake

The [private intake repository](https://github.com/lewiscelllabs/bioprocess-sq-review-intake)
receives hosted moderator submissions.

1. In the **private intake repository**, open **Settings → Collaborators and
   teams**. Grant the approved moderators team **Read** access. Invite
   external reviewers individually with **Read** access and confirm they accept.
   Review inherited and direct grants. Anyone who can open issues in the private
   repo can submit a proposal. Keep workflow editing and secret administration
   with maintainers.
2. Use an organization-owned GitHub App installed on the public catalog repository.
   Configure the App ID and private-key secret in the intake repo as described
   in the [intake setup guide](https://github.com/lewiscelllabs/bioprocess-sq-review-intake#configure-the-github-app).
   Keep the App's repository permissions scoped to the catalog. The intake uses
   the issue author's GitHub identity and needs no organization membership lookup.
3. To smoke-test intake, submit one cleared deferral through the prefilled private form.
   Verify the private reply, public PR, reviewer attribution, and duplicate retry.
   Check that the public PR and audit contain only cleared material.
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

## Pages Scientific Review handoff

Set the public repository Actions variable `REVIEW_INTAKE_REPO` to
`lewiscelllabs/bioprocess-sq-review-intake` and run the Pages build from `main`.
Verify **Submit for review** opens the private moderator form. With the variable
unset, hosted review still supports drafting, saving and exporting decisions.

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
