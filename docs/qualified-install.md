# Qualified install proposal for Bioprocess SQ

**Status:** Draft for IT review. Qualification is granted per installation after the acceptance checks pass and the evidence is signed off.

## Scope

Install or relocate two repositories and their review workflow. The catalog repository holds catalog source, validation, and the static explorer. The restricted intake repository holds moderator issue forms and the workflow that proposes catalog pull requests. The catalog may be public on GitHub.com or restricted on an internal installation. Keep intake private. See the [review architecture](catalog-review-architecture.md) for the system design and the [maintainer manual](maintainer-manual.md) for routine operations.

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
6. **Approve newly granted permissions on existing installations.** Adding
   permissions in the App registration starts a separate approval for each
   existing installation. Removed permissions take effect immediately. In the destination organization, an owner opens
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

## GitHub.com catalog review setup and qualification

1. **Confirm team access.** Give `bioprocess-sq-moderators` **Write** access to the public catalog repository under **Settings → Collaborators and teams**.
2. **Create and activate Catalog review.** In the public repository, open **Settings → Rules → Rulesets → New branch ruleset**. Name it **Catalog review**, select **Active**, and target `main`. Enable **Require a pull request before merging**. Set the general approval count to **0**. Under **Required reviewers**, add **Bioprocess SQ Moderators**, **1** approval, and file pattern `/catalog/**`. Enable **Dismiss stale pull request approvals when new commits are pushed**. Keep required Code Owner review off. Add only **Bioprocess SQ Moderators** to this ruleset's bypass list and set the mode to **For pull requests only**. Save and verify the rule is active. See [GitHub required reviewers](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#required-reviewers) and [ruleset bypass settings](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository#granting-bypass-permissions).
3. **Cut over Protect main.** After Catalog review is active, remove the required `catalog-moderator-signoff` row, if present, from **Protect main**. Keep the PR requirement, `validate` from GitHub Actions, strict up-to-date checks, and existing unrelated protections. Keep general required approvals at zero and Code Owner approval off. Keep the moderators bypass confined to **Catalog review**. Save before merging the workflow cleanup PR.
4. **Keep the review-routing integration.** The trusted routing workflow still uses the existing App, workflow path `.github/workflows/catalog-signoff.yml`, and `catalog-signoff` environment restricted to `main`. Keep environment variables `CATALOG_SIGNOFF_APP_ID` and `CATALOG_SIGNOFF_TEAM` (set to `bioprocess-sq-moderators`), and secret `CATALOG_SIGNOFF_APP_PRIVATE_KEY`. The App needs organization **Members: Read** and repository **Pull requests: Read and write** and should be installed on the public repository only. Under **Settings → Actions → Policies**, keep the workflow execution policy scoped to its exact file and allow `pull_request_target` and `workflow_dispatch`. After the cleanup PR merges, remove `workflow_run` from that policy, remove any policy created solely for the retired review signal, and remove **Commit statuses** permission from the dedicated routing App. Keep the private intake publication App intact.
5. **Recover PR #123.** Refresh the PR after the ruleset cutover. Check that the native moderator approval counts and `validate` is green. Use **Update branch** if required and reapprove if GitHub dismisses the review. Then use normal **Merge pull request**. A historical custom status can still appear. The merge should succeed without a rerun of that workflow.
6. **Qualify both rulesets.** On a fresh catalog PR from an outside author or the intake bot, confirm the routing job requests the team. From a non-moderator account, confirm an unapproved PR cannot merge after `validate` passes. Have a moderator approve and confirm the ordinary merge path clears. Verify GitHub dismisses that approval if the reviewed diff changes. Separately, use a moderator-authored catalog PR to verify the **Catalog review** bypass is available only through the PR and the merge still waits for `validate`. A docs-only PR should pass without a moderator approval or bypass. Record the effective rules and test PR links on [#84](https://github.com/lewiscelllabs/bioprocess-sq/issues/84).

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
| Merge boundary | Catalog changes require moderator approval or an explicit moderator PR-only review bypass. Docs-only PRs need neither. All PRs require validation. |
| Restore and rollback | A saved review can be restored against its matching snapshot. The operator can restore the previous explorer route and pause destination automation using the documented rollback controls. |

## Cutover and rollback record

Before switching the live link, record the last known-good explorer build, prior intake route, and pending proposals. In case of failure, pause destination intake, restore the last known-good site and approved intake route, and inventory proposals created during the attempted cutover. Reconcile them before retrying so proposals are processed once. Revoke destination credentials if abandoning the installation.

| Sign-off | Name | Date | Result or evidence |
| --- | --- | --- | --- |
| Installer |  |  |  |
| Repository or security administrator |  |  |  |
| Independent workflow verifier |  |  |  |
| Release or service owner |  |  |  |

### Moderator self-approval cutover (#84)

The steps below supersede the native Catalog review cutover above when the
App-backed self-approval check is installed. Keep **Protect main** active and
keep its strict GitHub Actions `validate` requirement throughout.

1. In the existing catalog sign-off GitHub App, restore **Repository
   permissions → Commit statuses → Read and write**. Accept the permission
   update for the existing installation if prompted. Retain **Members: Read**
   and **Pull requests: Read and write**. Keep the existing environment and
   credentials. In the Actions execution policy for
   `.github/workflows/catalog-signoff.yml`, allow `workflow_run` in addition
   to `pull_request_target` and `workflow_dispatch` if the policy filters
   events. The review signal runs with an empty permissions grant.
2. Merge the implementation PR under the current policy. In **Actions → Catalog
   sign-off policy → Run workflow**, select `main` and enter an open PR number.
   Confirm the App publishes `catalog-moderator-signoff` for that PR. The policy
   reads GitHub reviews and active team membership and runs only trusted code
   from `main`.
3. Verify the policy on test PRs before relying on it. A moderator author opens
   **Files changed → Review changes**, enters `/catalog-self-approve` as the
   entire review body, and submits a **Comment** review. The check records
   approval for the review's commit. A new head needs a fresh review. An
   outside author using the same command cannot clear the check. A different
   active moderator uses a native **Approve** review.
4. In **Settings → Rules → Rulesets → Protect main**, add
   `catalog-moderator-signoff` as a required status check, selecting the
   catalog sign-off App as its source. Save and verify both checks are
   required before disabling the separate **Catalog review** ruleset. Disable
   **Catalog review** only after the App check is enforced, so it no longer
   requires a second review on a moderator-authored PR. Verify that neither
   the author nor the App bypasses **Protect main**.
5. Confirm a moderator-authored PR merges through the ordinary merge control
   with both checks green. Confirm that validation still blocks a PR with
   accepted sign-off. Record the live evidence on #84. If GitHub regenerates
   its test merge commit and loses the App status, run **Catalog sign-off
   policy** for that PR again. This re-evaluates the recorded review against
   the current head and merge commit.
