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
| [Catalog summary](../catalog/README.md) and [instance index](instance_index.tsv) | Generated along with the [root overview](../README.md) from catalog YAML and accepted evidence/specification inputs by `python scripts/generate_catalog_summary.py`. Commit all changed generated outputs. |
| [`synthetic/generated/`](../synthetic/generated/) and [`benchmarks/`](../benchmarks/) | Synthetic fixtures and benchmark results. CI runs benchmarks in a separate worktree. |
| [Issue forms](../.github/ISSUE_TEMPLATE/) | SQ, SQP and SQI proposals receive automated intake feedback. Catalog feedback is for maintainer triage. Scientific Review accepts the structured Pages handoff. |
| [`explorer/`](../explorer/) and [GitHub Pages](https://lewiscelllabs.github.io/bioprocess-sq/) | Static explorer assets and configuration. CI builds the site and, when public review scope is available, includes the manifest and chunked review bundle under `review/`. The build pins catalog source links to the deployed SHA. The MIAYBE section displays only public registered replay and accepted aggregate evidence; [local user-input execution](scientific-reuse-handoff.md) is deliberately excluded from hosted builds. Do not authorize publication before #14 clearance. |

## GitHub Actions

Open the [Actions tab](https://github.com/lewiscelllabs/bioprocess-sq/actions), select the
workflow and event, and expand the job and failing step. Match the run's SHA to the PR
or deployment you are investigating.

| Workflow and job | Trigger and inputs | Outputs and failure investigation | Token permissions and role |
| --- | --- | --- | --- |
| [Catalog validation](../.github/workflows/catalog-validation.yml), `validate` | Every PR, manual dispatch, and pushes to `main` matching the YAML path filters. | Requires both the Python and explorer validation jobs to succeed. Open the failing job for step logs. A summary drift error calls for regenerating the summary and index on the PR branch. | `contents: read`. Required PR check. |
| Catalog validation, `python-validation` and `explorer-validation` | Run in parallel. Both read the same checkout and use the pip download cache. The explorer job also caches Playwright browser downloads and installs Chromium system dependencies on each runner. | Python runs the catalog validator, generated-summary drift check, full unittest suite, and both benchmark runners. Explorer runs Node/Chromium tests and uploads the explorer and review artifacts. | `contents: read`. |
| Catalog validation, `deploy-pages` | Successful `validate` on a push or manual dispatch at `main`, with `PUBLISH_EXPLORER=true`. Consumes the Pages artifact that `explorer-validation` uploads after checking `explorer/rights.txt`. | Deploys to the `github-pages` environment and reports the site URL. Inspect the artifact upload, deployment job and environment rules. | `pages: write`, `id-token: write`. Deployment only. |
| [Refresh catalog summary](../.github/workflows/catalog-summary-refresh.yml), `refresh` | Push changing canonical catalog, specification, evidence or generator inputs on `main`, or manual dispatch. The job runs only on the default branch. | If there is drift, pushes the root/catalog summaries and index to `automation/catalog-summary` and opens a PR if one is absent. Inspect **Publish summary for review** for branch or PR permission failures. | `contents: write`, `pull-requests: write`. Maintenance workflow. |
| [Catalog moderator review routing](../.github/workflows/catalog-signoff.yml), `request-review` | Main-targeted PR event or manual run on main. | Requests moderator review on ready catalog PRs authored outside the moderators team. | Workflow token reads Contents and Pull requests. App token reads organization Members and writes Pull requests. |
| [Scientific submission intake](../.github/workflows/submission-intake.yml), `intake` | Issue opened with an SQ, SQP or SQI title prefix. Reads form headings and confirmation. Checks SQI parent IDs against `catalog/questions.yaml`. | Comments with missing fields or basic intake success. Inspect the GitHub Script step and issue comments. Scientific assessment follows the admission guide. | `contents: read`, `issues: write`. Issue workflow. |

## Access and protection for main

**Protect main** requires a pull request and the GitHub Actions `validate`
check. **Catalog review** applies native team review to paths under
`catalog/`. See the [qualified install guide](qualified-install.md#githubcom-catalog-review-setup-and-qualification)
for setup, cutover and verification. Record the effective rules and live test
results on [#84](https://github.com/lewiscelllabs/bioprocess-sq/issues/84).

### Configuration and verification

1. A repository administrator checks **Settings → Collaborators and teams**
   for **Write** access for the team in `CATALOG_SIGNOFF_TEAM`. Confirm the
   team can be requested for review in the public repo. Open a ready non-moderator
   catalog PR against `main` and verify the workflow requests that team.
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
   until the latest required check has passed. Check that the separate
   Catalog review ruleset blocks an unapproved catalog PR for a non-moderator.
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

### Catalog review and moderator sign-off

GitHub's **Catalog review** ruleset requires one approval from
**Bioprocess SQ Moderators** for changes under `catalog/`. A moderator can
explicitly bypass that review rule when merging a PR, including their own.
That merge is the moderator's sign-off. The bypass applies only to **Catalog
review** and only through a PR. **Protect main** still requires `validate`
and applies its separate protections.

Automatic review routing is independent of enforcement. The routing workflow
requests the configured team for ready catalog PRs from outside that team,
including intake bot PRs. If the request is missing, inspect **Catalog
moderator review routing** in Actions, verify the team's Write access and
the App installation's **Pull requests: Read and write** permission, then
dispatch the routing workflow with the public PR number. A maintainer can
also request the team in GitHub.

If the new ruleset needs rollback, first restore an approved catalog review
gate and verify it is active. Then disable **Catalog review** while keeping
**Protect main** and `validate` active. For a denied merge, inspect the rule
evaluation in **Settings → Rules → Insights** before changing protection.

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
   check other grants that could still let the reviewer open issues. The public
   review routing workflow requests moderators independently of private intake.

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

After a deployment, follow the [three-view checks](explorer-compatibility.md#baseline-and-verification).
The workflow watches the catalog, generated instance index, public decision audits,
pair assessments and benchmark inputs. Inspect **explorer-corpus-preview** for
the provisional study view. The V1 pin stays fixed across site rebuilds.

## Troubleshooting

| Symptom | Where to look |
| --- | --- |
| PR creation setting is grayed out | Confirm repository admin access. Ask the organization owner to check the organization policy and any inherited enterprise restrictions. A repository admin cannot override a higher-level restriction. Also check the intake run for PR creation denial. |
| Required check is blocked or missing | Open the PR merge box and Checks tab. If workflow approval is pending, inspect the PR before allowing the run. If validation failed, inspect its job logs and rerun after correcting the cause. If the run passed but GitHub still expects a check, compare the exact name and source in the rule with the current PR job. |
| Stale submission | Reload the current catalog, review the new evidence and submit a fresh issue. Intake triggers on issue creation. For a transient failure with unchanged evidence, submit the same decisions again as the same reviewer to recover the original PR. |
| Pages is missing or stale | Verify **Settings → Pages → Source** uses GitHub Actions, the repository Actions variable `PUBLISH_EXPLORER` is `true`, and the `github-pages` environment allows deployment from `main`. Check that the push matched the workflow filters, validation and the rights check passed, and the upload and deployment succeeded. If the change missed the push filters, dispatch **Catalog validation** on `main`. Compare the deployed build SHA with the expected commit. |
| `gh issue create` or `gh pr create` fails with `HTTP 403: GitHub GraphQL is not available` | Those subcommands use the GraphQL API, which is unavailable from agent sessions. Use the REST API instead. See **Filing issues and pull requests from an agent session** below. |
| A GitHub connector returns `403 Resource not accessible by integration` on any write | The claude.ai GitHub connector and the Claude GitHub App are separate integrations. The connector's token may be read-only, and granting the App issues or contents write does not change it. Attach the repository to the agent session so that `gh` holds push credentials, then use the REST routes below. Reads succeeding is not evidence that writes will. |

## Filing issues and pull requests from an agent session

Verified 2026-12-11 against `lewiscelllabs/bioprocess-sq`.

Create an issue with the REST API, passing the body from a file so that Markdown
headings and backticks survive shell quoting. The issue forms in
`.github/ISSUE_TEMPLATE/` are not applied by the API, so the body must already
carry the form's `### ` section headings for downstream parsing to work:

```sh
# payload.json: {"title": "...", "body": "...", "milestone": 7}
gh api repos/lewiscelllabs/bioprocess-sq/issues --input payload.json \
  --jq '"\(.number)\t\(.milestone.title)\t\(.html_url)"'
```

`milestone` takes the numeric milestone id, not the title. List the ids with:

```sh
gh api repos/lewiscelllabs/bioprocess-sq/milestones \
  --jq '.[] | "\(.number)\t\(.title)"'
```

Open a pull request by pushing the branch first, then:

```sh
gh api repos/lewiscelllabs/bioprocess-sq/pulls \
  -f title='...' -f head='<branch>' -f base='main' -f body='...'
```

When changing workflows, issue forms, publishing gates, or repository access rules,
update this manual in the same PR or settings review. Check job names, permissions,
triggers and outputs against the YAML and label live settings with the date verified.
