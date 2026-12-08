# Qualified install proposal for Bioprocess SQ

**Status:** Draft for IT review. Qualification is granted per installation after the acceptance checks pass and the evidence is signed off.

## Scope

Install or relocate two repositories and their review workflow. The catalog repository holds catalog source, validation, and the static explorer. The restricted intake repository holds moderator issue forms and the workflow that proposes catalog pull requests. The catalog may be public on GitHub.com or restricted on an internal installation. Keep intake private. See the [maintainer manual](maintainer-manual.md) for routine operations.

## Deployment profiles

| Profile | Intended use | Qualification boundary |
| --- | --- | --- |
| GitHub.com | Deployment or transfer within GitHub.com | Validate the destination repositories, Pages, issue form, Actions, GitHub App installation, and merge rules. Local intake tests have passed. Record a live test result for the destination. |
| GitHub Enterprise Server or another behind-firewall platform | Internal catalog, intake, and explorer | Record the exact platform and release. Qualify Issues and form prefilling, Apps and installation tokens, Actions and runners, and authenticated static publishing. The current workflow contains GitHub.com hosts and repository names. Treat internal deployment as a port until those settings are configurable and the target passes this protocol. |

For GitHub Enterprise Server, verify the target release's Actions, runner, artifact storage, and Pages capabilities. If using GitHub Connect to obtain public actions, verify outbound connectivity from the server and runners. For restricted egress, arrange approved internal copies of actions and dependency sources and qualify them on the intended runner. Document any approved alternate static hosting and verify its access controls. [GitHub Connect requirements](https://docs.github.com/en/enterprise-server@latest/admin/managing-github-actions-for-your-enterprise/managing-access-to-actions-from-githubcom/enabling-automatic-access-to-githubcom-actions-using-github-connect)

## Installation record

Capture these values without recording secret material.

| Record | Values |
| --- | --- |
| Target | Environment name, platform and version, web/API/Git base URLs, site URL and visibility policy |
| Repositories | Catalog and intake owner/name, visibility, default branches, baseline SHAs and release tags |
| Access | Repository administrators, reviewer team and outside collaborator grants, effective intake access, automated review routing, required checks and bypass rules |
| Automation | Runner labels and versions, Git, Python, Node and Chromium versions, action refs, dependency mirrors, artifact storage and retention |
| Integration | App owner and ID, installation ID and target repo, granted permissions, variable/secret **names**, rotation owner |
| Data continuity | Which branches, tags, open PRs, issues, decision audits, artifacts, and issue-to-PR mappings must be retained. Record any known gaps. |
| Execution | Installer, independent verifier, dates, approved change record, evidence location and rollback owner |

Git repository history and platform state need separate migration plans. Inventory issues, PRs, settings, secrets, runner registrations, and App installations explicitly. Use the approved migration tooling for the target and verify its coverage before cutover.

## Install and configure

1. **Stage the repositories.** Create the destination repositories with their approved visibility. Keep incoming intake processing and publishing inactive while staging. Transfer approved refs and release tags, verify baseline SHAs, then import needed issue and PR history under the approved visibility policy. Retain a read-only source or an authorized backup for rollback.
2. **Check destination configuration.** Review the explorer submission URL and template, catalog links, trusted intake validator repository and branch, trusted event repository ID or name, Git/API endpoints, App token target, Pages path, and runner labels. Record every override. Resolve source-specific assumptions before enabling automation. For an internal catalog, verify the validator can read the approved catalog during checkout and application, and verify what the audit and site may disclose.
3. **Configure permissions and merge checks.** Grant approved reviewers Read access to intake and restrict workflow changes and credential management to maintainers. Verify inherited grants and access for any external test reviewer. Require catalog PRs and the catalog validation check on the target default branch. Record the sign-off policy actually enabled and keep the publication App off bypass lists.
The private workflow checks out the catalog’s trusted default branch for its shared validator and logs the resolved commit. Each submission still pins the evidence revision in its payload.

4. **Provision the publication App.** Use an organization-owned GitHub App on the destination. Install it only on the catalog repository, with Contents and Pull requests Read and write, and Actions Read. The private workflow uses the intake token for replies. Set `CATALOG_REVIEW_APP_ID` as a variable and `CATALOG_REVIEW_APP_PRIVATE_KEY` as a secret in destination intake. Generate destination credentials through the approved process. Record the secret location and owner in the installation record.
5. **Qualify build and publishing.** Verify the runner can reach approved Git, API, action, package, and browser dependency sources. Run catalog validation. Enable the approved publishing configuration and deploy to staging. Confirm the publication serves the pinned review bundle, evidence links, and expected visibility.
6. **Qualify the handoff before cutover.** Run the checks below using a staging target and public-cleared or synthetic examples suitable for that target. Switch the explorer to the destination intake form only after the checks pass. Disable the superseded automated intake route at cutover to prevent duplicate processing.

## GitHub.com explorer deployment variables

In the **public catalog repository**, go to **Settings → Secrets and variables → Actions → Variables**. Set these repository variables before running **Catalog validation** on `main`.

| Variable | Value for Lewis CELL Labs | Effect |
| --- | --- | --- |
| `PUBLISH_EXPLORER` | `true` | Enables the workflow's GitHub Pages deployment from `main`. |
| `REVIEW_INTAKE_REPO` | `lewiscelllabs/bioprocess-sq-review-intake` | Directs **Submit for review** to the configured private repository's **Moderator catalog review** form. Use the destination `owner/repository` for a transfer. An unset value hides hosted submission. Drafting, saving and exporting decisions remain available. |

The catalog workflow must include the private routing support from PR #86 before it can read `REVIEW_INTAKE_REPO`. After setting or changing either variable, run **Catalog validation** on `main` or verify a subsequent deployment from a push to `main`. Reload the deployed explorer and confirm **Submit for review** opens the configured intake repository and the expected form before submitting a review.

## GitHub.com publication App setup and troubleshooting

1. As a `lewiscelllabs` organization owner, open **Organization settings →
   Developer settings → GitHub Apps → New GitHub App**. Use the intake repository
   as the homepage, leave callback details blank, turn off the active webhook, and
   select **Only on this account** for installation.
2. Grant repository **Contents: Read and write**, **Pull requests: Read and
   write**, and **Actions: Read-only**. Leave organization permissions unset.
   The publication job uses Contents and Pull requests to create catalog proposals
   and Pull requests write to create and apply the `scientific-review` label.
   The private intake workflow uses Actions read access to reconcile validation
   results and its local `GITHUB_TOKEN` to update and close private intake issues.
3. **Install the registered App.** In the App settings sidebar, choose **Install
   App**. Click **Install** next to `lewiscelllabs`, choose **Only select
   repositories**, select the public catalog repository `bioprocess-sq`, then
   click **Install** again to confirm. Verify that the installation lists
   `bioprocess-sq`. Registration and key generation alone do not grant the App
   repository access.
4. In the App settings, copy **App ID** and generate a private key. In the
   **private intake repository**, open **Settings → Secrets and variables →
   Actions**. Add repository variable `CATALOG_REVIEW_APP_ID` with the App ID
   and repository secret `CATALOG_REVIEW_APP_PRIVATE_KEY` with the full PEM.
   Store the key through the approved secret-handling process and keep its
   contents out of issues, PRs, logs, and installation evidence.
5. If the issue reply says a maintainer must configure the catalog GitHub App,
   inspect the intake Action. **Check GitHub App configuration** expects both
   values to be nonempty. If **Create public catalog token** was skipped, verify
   both exact names, their variable/secret types, and that they are set in
   the intake repository. If token creation ran and failed, check the matching
   App ID and private key, the installation's target repo, and granted permissions.
6. **Approve permission changes on existing installations.** Saving permissions
   in the App registration starts a separate approval for each existing
   installation. In the destination organization, an owner opens
   **Settings → Third-party Access → GitHub Apps → Configure** for the installed
   App and approves the pending permission request. If it is not visible,
   check the organization owner's GitHub notification. Confirm the installation
   includes the catalog repository and shows **Actions: Read**. For a fresh
   installation, review and grant these permissions at install time.
   If **reconcile** fails to create its token with “The permissions requested
   are not granted to this installation,” check the installed permissions
   before retrying. The reconciliation token requests **Actions: Read** and
   **Pull requests: Read**.
7. Run a fresh cleared deferral from a reviewer with only intake **Read**
   access after configuring the App. Use a current catalog revision. Verify
   the private reply and public audit attribution, then resubmit identical
   decisions as the same account and confirm both replies link to the same PR.
   Keep the existing submission route active until these checks pass.
8. **Qualify reconciliation separately.** Leave a successful private intake
   issue open, merge its catalog PR, then manually run **Process moderator
   catalog review** from the default branch in the private repository's Actions
   tab. Verify that **reconcile** succeeds, its bot receipt reports the merge,
   and the issue is closed as completed. Record the workflow run and the result
   for the destination installation.

On GitHub.com, the permissions approval was verified on December 6, 2026.
Reconciliation closed private intake issue #8 after the organization approved
the added Actions read permission. Repeat this check for each new installation
or deployment target.

**Baseline checkpoint:** The first live private smoke test reached intake and
received the GitHub App configuration message. **Create public catalog token**
was skipped because the configuration check did not find both credential inputs.
It produced no public PR. An uninstalled App is a separate blocker once token
creation runs.
Private-repo Read access, the public audit, and identical-retry deduplication
still require a successful live run before cutover.

[GitHub App creation guide](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)
and [private key guide](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps).

## GitHub.com catalog sign-off setup and qualification

Use this procedure for repositories deploying the [catalog-only sign-off policy](maintainer-manual.md#catalog-sign-off). Keep the existing merge rules in place while qualifying the App and workflow.

1. **Create and install a dedicated App.** In the destination organization's **Settings → Developer settings → GitHub Apps**, create an organization-owned App restricted to **Only on this account**. Disable the webhook. Grant repository **Commit statuses: Read and write** and **Pull requests: Read and write**, and organization **Members: Read-only**. For an existing App, save the added permission and have an organization owner accept it on the installation before deploying the updated workflow. Under **Install App**, select only the catalog repository. Keep this App separate from the publication App. Copy its numeric **App ID** and generate a private key.
2. **Configure the catalog repository environment.** Open **Settings → Environments** and create or edit `catalog-signoff`. Under **Deployment branches and tags**, select **Selected branches and tags** and add a **Branch** rule for `main`. Add the numeric App ID as environment variable `CATALOG_SIGNOFF_APP_ID`. Add the team slug `bioprocess-sq-moderators` as environment variable `CATALOG_SIGNOFF_TEAM`. Under the catalog repository's **Settings → Collaborators and teams**, give this team **Write** access so GitHub can request it for review. The trusted workflow uses the dedicated App token for review requests. The job’s `GITHUB_TOKEN` has read-only access. Add the full PEM, including the BEGIN and END lines, as environment secret `CATALOG_SIGNOFF_APP_PRIVATE_KEY`.
3. **Allow the workflow triggers.** In the public repository, go to **Settings → Actions → Policies**. Edit or create the **Active** policy scoped only to `.github/workflows/catalog-signoff.yml`. Under **Restrict events**, allow `pull_request_target`, `workflow_run`, and `workflow_dispatch`. Replace the earlier `issue_comment` entry if present. Leave **Restrict actors** and **Require lockfile** unchecked for this policy. If another policy controls `.github/workflows/catalog-review-signal.yml`, ensure it allows `pull_request_review`. The signal has no credentials or checkout. The privileged workflow runs trusted `main` code. Keep the `pull_request_target` exception scoped to that workflow. See [GitHub's security guidance](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target).
4. **Qualify automatic evaluation.** After both workflows land on `main`, open or reopen a docs-only PR and a catalog PR authored directly by an active moderator. Confirm a fresh **Catalog sign-off policy** run posts a green `catalog-moderator-signoff` for both, without a review. A manual run can isolate configuration issues. In **Actions → Catalog sign-off policy → Run workflow**, select `main` and enter the public PR number.
5. **Qualify GitHub approval.** Use a non-moderator catalog PR and a catalog PR published by #68 private intake. Confirm the status is red before approval and the configured moderators team appears under **Reviewers** (or a moderator it assigns). Drafts receive the request once ready for review. An active moderator uses **Review changes → Approve → Submit review** on each public PR. Confirm **Catalog PR review signal** completes, then **Catalog sign-off policy** posts green on the PR. Verify a push or dismissal returns the non-moderator PR to red until a fresh approval. Include a fork PR in the trial and satisfy any repository workflow-run approval that GitHub requires for the signal.
6. **Troubleshoot before requiring the check.** A red PR status for a missing approval is expected. An Actions **Startup failure** means GitHub blocked the run. Check the workflow path, its allowed event, and inherited policy. A green Actions run can post a red policy verdict. Check the PR's merge panel for the status. If the review signal is missing, inspect the PR's workflow authorization and the Actions policies. For missing review requests, verify the team slug, team Write access, and the dedicated App installation’s approved **Pull requests: Read and write** permission, then dispatch it again. If the policy cannot get a test merge commit, resolve conflicts or retry after GitHub calculates it.
7. **Enable and verify enforcement.** In **Settings → Rules → Rulesets → Protect main**, keep the PR requirement and `validate`. Require `catalog-moderator-signoff` from the dedicated App and remove the earlier `catalog-signoff` requirement if present. Enable **Require branches to be up to date before merging**. Keep required approvals at zero and Code Owner approval off. Confirm the docs-only and moderator-authored trials clear the gate and the unsigned non-moderator and bot PRs are blocked until approval. Record trial PRs, runs, and effective rules on [#84](https://github.com/lewiscelllabs/bioprocess-sq/issues/84). See the [maintainer rollback procedure](maintainer-manual.md#sign-off-deployment-and-ruleset-cutover).

## Acceptance evidence

Record **Pass**, **Fail**, or **Not applicable** with a rationale, the target SHA, and links to test runs or screenshots. Tests must run against the intended installation.

| Check | Expected result |
| --- | --- |
| Catalog and site | Validation passes. The explorer loads the expected deployed commit and opens a pending SQ and SQI with their evidence. The site's access boundary matches policy. |
| Scientific Review PR queue | A cleared mixed or deferral-only proposal opens one labeled PR with grouped decisions, a commit-pinned audit link and no private issue link. A verified retry returns the same PR and restores the label if the first label request failed. |
| Access boundary | An authorized reviewer can open a private intake issue. An account without a grant cannot access that intake or create an issue there. |
| Submission | The explorer prefills the destination issue form. Submitting a cleared deferral creates one catalog PR and returns its link in a private reply. The audit credits the GitHub issue author. |
| Disclosure | The target PR contains only the cleared decisions and expected generated changes. Private issue URLs, unrelated issue text and credentials do not appear in PRs, artifacts or exposed logs. |
| Idempotency | A repeat of the same decision by the same reviewer links to the same PR. |
| Rejection | A stale or out-of-scope payload returns a useful private error and creates no new proposal. |
| Merge boundary | Docs-only and moderator-authored PRs clear the check automatically. Other catalog PRs, including #68 bot PRs, require a current moderator’s approval on the latest head. |
| Restore and rollback | A saved review can be restored against its matching snapshot. The operator can restore the previous explorer route and pause destination automation using the documented rollback controls. |

## Cutover and rollback record

Before switching the live link, record the last known-good explorer build, prior intake route, and pending proposals. In case of failure, pause destination intake, restore the last known-good site and approved intake route, and inventory proposals created during the attempted cutover. Reconcile them before retrying so proposals are processed once. Revoke destination credentials if abandoning the installation.

| Sign-off | Name | Date | Result or evidence |
| --- | --- | --- | --- |
| Installer |  |  |  |
| Repository or security administrator |  |  |  |
| Independent workflow verifier |  |  |  |
| Release or service owner |  |  |  |
