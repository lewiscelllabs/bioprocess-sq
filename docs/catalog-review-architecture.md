# Catalog review architecture

The public catalog publishes the explorer and owns the authoritative catalog, decision audits, validation and merge rules. The private intake repository owns access to the moderator form, original submissions and processing receipts. A private submission proposes a public change. GitHub review and merge apply that change to the catalog.

| Repository | Responsibilities |
| --- | --- |
| [Public catalog](https://github.com/lewiscelllabs/bioprocess-sq) | Catalog YAML, explorer and Pages deployment, public proposal PRs, validation and moderator review |
| [Private review intake](https://github.com/lewiscelllabs/bioprocess-sq-review-intake) | Access-controlled form, issue processing, private receipts and reconciliation |

## Submission and merge

1. The explorer opens the configured private moderator form with the pinned catalog revision and review decisions. The reviewer confirms publication before submitting. The private issue author supplies reviewer attribution.
2. The intake workflow validates the payload using code from trusted public `main`. It uses the pinned revision for evidence. The publication App opens or reuses a public proposal PR containing the cleared decisions and a commit-pinned audit link. The private issue gets the public PR link. The public PR carries no private issue link.
3. The public [review routing workflow](../.github/workflows/catalog-signoff.yml) checks ready catalog PRs and requests the moderator team for outside-authored PRs, including bot proposals. It runs trusted code and uses its own App. Ordinary GitHub review supplies approval. GitHub applies the two rulesets below when a merge is attempted.
4. The private reconciliation job runs on its configured schedule or by manual dispatch. It reads public PR and validation state and updates the private receipt. A merged PR is reconciled back to its intake issue for closure.

## Merge enforcement

| Ruleset on public `main` | Enforcement |
| --- | --- |
| Protect main | Requires a PR and up-to-date GitHub Actions `validate`. Protects against deletion and force pushes. The bypass list is empty. |
| Catalog review | Requires one Bioprocess SQ Moderators approval for `/catalog/**`, with zero blanket approvals and stale-approval dismissal. The team has pull-request-only bypass on this ruleset. |

A bot or outside-authored catalog proposal normally gets approval and merges through GitHub. A moderator merging their own catalog PR can explicitly bypass **Catalog review** through the PR. The bypass applies to the person merging, so moderators should use the ordinary approval path for bot and outside-authored proposals. **Protect main** still requires validation. A PR without catalog changes needs no catalog approval. Optional per-PR auto-merge waits for applicable requirements. Intake issue closure comes from reconciliation.

## Automation credentials

| Identity | Permissions and scope |
| --- | --- |
| Intake publication App | Installed on the public catalog. Contents and pull requests write for proposals, Actions and pull requests read for reconciliation. Credentials are configured in private intake. |
| Catalog review routing App | Installed on the public catalog. Organization Members read and repository Pull requests write. Credentials are held in the public repository's `catalog-signoff` environment restricted to `main`. |
| Private intake workflow token | Writes private issue receipts and closes reconciled issues. |

The retained `catalog-signoff.yml` filename is the target of the workflow execution policy. The workflow responds to `pull_request_target` and `workflow_dispatch`. Native rulesets enforce review without a custom commit status or CODEOWNERS.

See the [catalog review guide](catalog-review.md) for reviewers, the [maintainer manual](maintainer-manual.md) for operations, and the [qualified-install protocol](qualified-install.md) for exact setup, credentials, migration, and acceptance checks.
