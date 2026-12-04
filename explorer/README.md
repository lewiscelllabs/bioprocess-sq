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
