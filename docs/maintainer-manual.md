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
| [Catalog sign-off policy](../.github/workflows/catalog-signoff.yml), `evaluate` | Main-targeted PR, PR comment, or manual run on main. | Publishes `catalog-signoff` on the exact PR head through the dedicated App. | Workflow token reads Contents and Pull requests. App token reads organization Members and writes Commit statuses. |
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

The policy governs every path under `catalog/`, including both paths of a
rename. This is the authoritative source directory. Schemas, scripts, review
audits, and generated documentation outside it are outside the sign-off scope.
The check reads Git trees from the repository and evaluates the full diff.
The workflow and script run from trusted `main` code.

In the public PR, inspect **Files changed**, copy the full SHA of the last
commit, and post a standalone PR conversation comment:

```text
/catalog-signoff <full-40-character-head-sha>
```

GitHub identifies the commenter. The check queries the
[team membership endpoint](https://docs.github.com/en/rest/teams/members#get-team-membership-for-a-user)
for the team named by `CATALOG_SIGNOFF_TEAM` and requires active membership.
The configured team for this deployment is `lewiscelllabs/bioprocess-sq-moderators`. This
includes any child teams covered by GitHub's endpoint. An eligible PR author
can sign off, including the human submitter of a private intake review after
the publication work creates the PR. Repository Write access and an ordinary
GitHub approval do not confer sign-off. A new head requires a new comment.
The status is commit-scoped and records membership at evaluation time. A
comment edit or deletion triggers reevaluation. After a membership change,
manually run **Catalog sign-off policy** on `main` with the PR number to
reevaluate an open PR.

### Sign-off deployment and ruleset cutover

1. Have an organization owner create a dedicated GitHub App with organization
   **Members: Read** and repository **Commit statuses: Read and write**.
   Install it on this repository only. Keep this App separate from the #68
   publication App. Create the `catalog-signoff` Actions environment with
   deployment restricted to the branch `main`. Put
   `CATALOG_SIGNOFF_APP_ID` and `CATALOG_SIGNOFF_TEAM` in its variables and
   `CATALOG_SIGNOFF_APP_PRIVATE_KEY` in its secrets. Restrict access to the key.
   Set `CATALOG_SIGNOFF_TEAM` to the team slug `bioprocess-sq-moderators`.
   Confirm the team is visible to the installation. Catalog changes cannot pass
   if the team variable is missing or invalid.
2. After the workflow lands on `main`, run it against open docs-only and catalog
   trial PRs. Verify the docs-only status succeeds and the catalog status fails
   without a command. Verify member self-sign-off, an external PR author, an
   ineligible commenter, a new head, catalog deletion and renames across
   `catalog/`, and a PR produced through #68 private intake. Exercise a failed
   membership lookup and confirm it cannot produce success. Use trial PRs
   without merging their test changes.
3. In **Protect main**, keep the pull request requirement and `validate`.
   Add `catalog-signoff` with the dedicated App as its expected source. Enable
   **Require branches to be up to date before merging**. The status is bound
   to the head SHA and the check evaluates the diff from the PR merge base.
   Requiring an up-to-date branch prevents reuse of a successful result
   computed against an earlier base. Check inherited rules and classic
   protection, branch deletion and force-push protections, and bypass lists.
4. In the GitHub merge box, confirm a catalog PR is blocked before sign-off
   and after an unsigned new head. Confirm an eligible comment unblocks the
   signed head once the other protections pass. Check a docs-only PR and a #68
   bot PR in the same way. Keep approving reviews at **0** and **Require review
   from Code Owners** off once verified. CODEOWNERS still routes review requests.
   Record the effective rules, expected App, date, and trial PR links here after
   verification. Live enforcement is pending deployment.
5. If the gate needs rollback, first restore an interim required lab review
   through branch protection, then remove the new status requirement. Preserve
   `validate`, the PR requirement and other protections. Change the sign-off
   workflow or credential only after adjusting the required status so PRs can
   continue to report checks during recovery.

For a missing status, inspect the Actions run and the environment's deployment
branch rule. Check App installation, token permissions, and the expected status
source. For a failure after main advanced, update the PR branch and sign its
new head. For a membership error, verify the team and commenter using the
App's membership endpoint, then dispatch the workflow on `main`. For a bot PR
without a run, dispatch the policy for that PR and check the publication App's
event delivery.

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
