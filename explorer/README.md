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
