# Catalog explorer

Download and unzip the `catalog-explorer` artifact from a successful **Catalog validation** GitHub Actions run you can access. Open `index.html` in a browser. To build it from a local checkout, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python scripts/generate_catalog_explorer.py
```

Open `explorer/index.html` directly. The file bundles the catalog and can be used offline without a server. It includes the catalog content from the checkout it was generated from, so keep it within the same access boundary as the repository. After changing YAML, rebuild it. Do not commit the generated HTML. CI builds it for each run.

Click an objective or scope bar or a coverage cell to set browser filters. Use **Browse by** to switch between the objective and domain groupings. Expand an SQ to inspect its signature, patterns and linked instances. Use the SQ or SQI fragment to share a link to a record within a copy of the explorer. Source YAML links are relative to the local checkout and require that directory structure.

## Offline search

The explorer combines weighted lexical search with a small domain-specific concept embedding model. Exact SQ and SQI lookups and lexical evidence continue to work. The model maps curated phrases to shared concept dimensions and ranks canonical questions and their linked instance text by cosine similarity. It has no external weights, inference dependencies, or network requests. Coverage depends on the curated vocabulary, including for paraphrases that use unfamiliar terminology.

The embedded index records the format version, model license status, SHA-256 model revision, and SHA-256 digest of the indexed question and instance text. The repository model is under the repository's copyright terms, with public licensing pending institutional approval.

To save and reuse an index locally:

```sh
python scripts/generate_catalog_explorer.py --write-semantic-index /tmp/bioprocess-semantic.json
python scripts/generate_catalog_explorer.py --semantic-index /tmp/bioprocess-semantic.json
```

A supplied index with a mismatched input digest, revision, format, or vector integrity check triggers a warning and lexical search. Rebuild without the cache to refresh it. Use `--lexical-only` to generate the lexical explorer directly.

## Retrieval benchmark

Run `node tests/catalog_explorer.cjs` after building the explorer. It reports embedded index size, warmed per-query Node latency, and Recall@5 for the six original lexical fixtures and four curated paraphrases. Two paraphrases share no words with their canonical question. These targeted regression fixtures measure expected behavior on this catalog snapshot. Representative query accuracy still needs independent evaluation.

## GitHub Pages release

**Catalog validation** builds the project site on pull requests and tests it at the `/bioprocess-sq/` path. Both the site and the offline artifact rebuild the semantic search index from the current catalog and embed it in a self-contained `index.html`. Hosted source links point to the corresponding YAML at the build commit on GitHub. The downloadable `catalog-explorer` artifact retains local source links.

The overview shows the version declared in the catalog YAML. Builds from a Git checkout also show the full checkout SHA and the nearest reachable version tag (names starting with a digit or with `v` followed by a digit). When the tag points to an earlier commit, the explorer labels it as the previous release. Local builds can include uncommitted edits. If a release tag is pushed after the site was built, dispatch a new run on `main` to refresh the displayed tag.

A maintainer or administrator handles these steps when the lab clears the release.

1. Confirm the repository contents and history are cleared for public release. Confirm the formal rights holders, years, attribution to Lewis CellLabs and the University of Georgia in Athens, and wording for copyright and reuse with the lab and the appropriate UGA office. Add the approved plain-text notice in `explorer/rights.txt` for the code, catalog, documentation, and generated explorer as applicable. The generator includes the notice in the footer. Preserve third-party notices and have the authorized maintainer add any approved license. [UGA intellectual property policy](https://research.uga.edu/documents/intellectual-property/)
2. In **Settings → General → Danger Zone → Change repository visibility**, select **Public** and complete GitHub's confirmation. Private Pages is unavailable for this repository. If organization policy blocks the change, ask an organization owner.
3. In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**. If this option is unavailable, ask an organization owner to check **Organization Settings → Member privileges → Pages creation** and the Actions policy. [GitHub Pages publishing settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
4. Once the workflow and rights notice are on `main`, set the repository variable `PUBLISH_EXPLORER` to `true` in **Settings → Secrets and variables → Actions → Variables**. In **Settings → Environments → github-pages**, restrict deployments to `main` if available and configure any required reviewers.
5. In **Actions → Catalog validation → Run workflow**, select `main` and run it. A designated reviewer can approve the `github-pages` deployment if required. The run shows the build commit, and the deployment job exposes the site URL. Catalog changes on `main` deploy automatically after validation passes. If a change requires a generated summary or instance index refresh, merging that refresh triggers validation and deployment again. To recover with the latest catalog, dispatch a fresh run on `main`.
6. In **Settings → Pages → Visit site**, open the explorer signed out and check search, filters, record fragments, and source links. The project site uses the explorer as its entry page. A deployed public URL is accessible and may be indexed. Leave publication disabled until access is approved, then add **Open catalog explorer** to the repository README when the lab clears the announcement.
