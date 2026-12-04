# Catalog explorer

Download and unzip the `catalog-explorer` artifact from a successful **Catalog validation** GitHub Actions run you can access. Open `index.html` in a browser. To build it from a local checkout, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_explorer.py
```

Open `explorer/index.html` directly. The file bundles the catalog and can be used offline without a server. It includes the catalog content from the checkout it was generated from, so keep it within the same access boundary as the repository. After changing YAML, rebuild it. Do not commit the generated HTML. CI builds it for each run.

Click an objective or scope bar or a coverage cell to set browser filters. Use **Browse by** to switch between the objective and domain groupings. Expand an SQ to inspect its signature, patterns and linked instances. Use the SQ or SQI fragment to share a link to a record within a copy of the explorer. Source YAML links are relative to the local checkout and require that directory structure.

Search uses weighted lexical matching with scientific synonyms, including VCD and viable-cell density. Results are ranked by canonical SQ, with evidence from matching instances shown beneath their parents. Search runs entirely in the browser. The explorer reports lexical search explicitly. Offline embedding-based retrieval is tracked in [issue #8](https://github.com/lewiscelllabs/bioprocess-sq/issues/8).

Try `SQI-0134`, `peak VCD`, or “Can I predict when glucose will run out in a fed-batch culture?” The six targeted cases in [the retrieval test](../tests/catalog_explorer.cjs) achieved mean Recall@5 of 1.00 on the initial catalog snapshot. The hand-selected sample checks expected behavior and does not estimate accuracy on unfamiliar queries. Unlisted paraphrases may fail when they share no normalized terms.

## GitHub Pages release

**Catalog validation** builds the project site on pull requests and tests it at the `/bioprocess-sq/` path. The site contains one self-contained `index.html`. Hosted source links point to the corresponding YAML at the build commit on GitHub. The downloadable `catalog-explorer` artifact retains local source links.

The overview shows the version declared in the catalog YAML. Builds from a Git checkout also show the full checkout SHA and the nearest reachable version tag (names starting with a digit or with `v` followed by a digit). When the tag points to an earlier commit, the explorer labels it as the previous release. Local builds can include uncommitted edits. If a release tag is pushed after the site was built, dispatch a new run on `main` to refresh the displayed tag.

A maintainer or administrator handles these steps when the lab clears the release.

1. Confirm the repository contents and history are cleared for public release. Confirm the formal rights holders, years, attribution to Lewis CellLabs and the University of Georgia in Athens, and wording for copyright and reuse with the lab and the appropriate UGA office. Add the approved plain-text notice in `explorer/rights.txt` for the code, catalog, documentation, and generated explorer as applicable. The generator includes the notice in the footer. Preserve third-party notices and have the authorized maintainer add any approved license. [UGA intellectual property policy](https://research.uga.edu/documents/intellectual-property/)
2. In **Settings → General → Danger Zone → Change repository visibility**, select **Public** and complete GitHub's confirmation. Private Pages is unavailable for this repository. If organization policy blocks the change, ask an organization owner.
3. In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**. If this option is unavailable, ask an organization owner to check **Organization Settings → Member privileges → Pages creation** and the Actions policy. [GitHub Pages publishing settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
4. Once the workflow and rights notice are on `main`, set the repository variable `PUBLISH_EXPLORER` to `true` in **Settings → Secrets and variables → Actions → Variables**. In **Settings → Environments → github-pages**, restrict deployments to `main` if available and configure any required reviewers.
5. In **Actions → Catalog validation → Run workflow**, select `main` and run it. A designated reviewer can approve the `github-pages` deployment if required. The run shows the build commit, and the deployment job exposes the site URL. Catalog changes on `main` deploy automatically after validation passes. If a change requires a generated summary or instance index refresh, merging that refresh triggers validation and deployment again. To recover with the latest catalog, dispatch a fresh run on `main`.
6. In **Settings → Pages → Visit site**, open the explorer signed out and check search, filters, record fragments, and source links. The project site uses the explorer as its entry page. A deployed public URL is accessible and may be indexed. Leave publication disabled until access is approved, then add **Open catalog explorer** to the repository README when the lab clears the announcement.
