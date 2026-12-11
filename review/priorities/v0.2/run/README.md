# Interim evidence run

The [provisional v0.2.1 study ledger](../ledger-v0.2.1/README.md) resumes this checkpoint and supplies reconciled demand counts for #173.

The [v0.2 protocol](../README.md) was merged at `4945bb661143cc1141a694137804a00ffc85b49a` before the searches. The pinned catalog and the latest eligible date are recorded in the [run manifest](manifest.json). [Candidate identifiers](candidate-ids.jsonl) preserve the retrieved cell pools. The manifest preserves the exact database-native queries, timestamps, hit counts, query translations when available, incomplete cells, and identifiers selected by the registered hash. Selected records were joined on bibliographic identifiers with source and cell provenance retained in the [screening inventory](screening.tsv). The title, publication identifiers and indexing metadata are available there, along with the current screening disposition. PMID evidence links use `https://pubmed.ncbi.nlm.nih.gov/<pmid>/`.

The [catalog scores](../../../../catalog/priorities/v0.2/README.md) reflect two rounds of abstract assessment and targeted full-text checks against the pinned signatures. Of the 362 publication groups from the 16 retrieved cells, 69 have a preliminary inclusion and confirmed parent intent, 58 have preliminary exclusion reasons, 15 need full-text or design confirmation, and 220 need eligibility adjudication. Four Europe PMC cells timed out after repeated requests, including smaller-page and date-partition probes. These gaps are separate from papers found but missing an eligible intent.

The [candidate review queue](sq-candidates.tsv) covers all 221 SQ IDs. Confirmed and ambiguous mappings come from the source-linked assessments. The lexical column retrieves up to five publication identifiers by inverse-frequency weighted title and abstract overlap with the pinned question, target, and comparator, excluding already inspected matches and ambiguous candidates. This automated step identifies papers to inspect. It does not establish eligibility, a catalog match, or an absence of evidence. To replay retrieval after refetching bibliographic titles and abstracts for the frozen, selected IDs into a local JSON record map, run `python scripts/literature_priority_candidates.py METADATA.json --output /tmp/sq-candidates.tsv`.

Campaign-level deduplication, unresolved full-text checks, and final disposition of other records are pending. The current assessment therefore has no study prevalence denominator, final coverage ranking, or production priority weights. The proposer and critic were separate passes within one Codex session. Independent human audits completed: 0.

## Completion under #97

Complete any incomplete database cells, finish the eligibility screen and campaign-level deduplication, and inspect eligible studies for supported intents. Freeze the full provisional outputs before drawing the registered human audit sample. Assess the remaining SQs against the audited evidence, keeping unsupported values blank. Publish coverage and sensitivity analyses, and export reviewable M3/M4 weights according to the protocol.

## Assessment on a local checkout

From an up-to-date checkout of PR #165, use Python 3.9 or newer:

```sh
python -m pip install -r requirements.txt
python scripts/run_literature_priority_assessment.py
```

The runner refetches abstracts for PubMed-indexed publications in the frozen selected inventory, assembles a packet for every pinned SQ, and asks a proposer and critic to apply all five registered rubric dimensions. Give it an OpenAI API key via the environment variable `OPENAI_API_KEY` or the hidden terminal prompt. The default is `gpt-5-mini`; `--model` and `--critic-model` can override the models. The API calls are billed to the key's project. The final run normally makes 90 calls at the default batch size, plus retries. The catalog questions and the selected public bibliographic abstracts are sent to the API.

Use `--limit 5` for a small scoring trial or `--prepare-only` for a no-model evidence-fetch check. Keep the same settings and output directory to resume an interrupted run. Only share `priority-assessment-run/priority-reviews.json`. It contains candidate PMIDs, five assessments per SQ with source references, and the model IDs for the two passes. It excludes the API key and source abstracts. Missing evidence remains null. The runner retries invalid entries with targeted validation feedback. An entry that still fails is flagged as `invalid_model_output` with a null score while valid scores are retained. Review flagged entries separately from genuine literature gaps. The results are model proposals for review and do not update the catalog file, replace full screening, or satisfy the independent human audit.

## Completed local scoring run (provisional)

[`priority-reviews.json`](priority-reviews.json) is the original operator-supplied result from a completed local run of `python scripts/run_literature_priority_assessment.py`. The run resumed from local checkpoints after an interruption. The original file is preserved byte for byte, with SHA-256 `ba8f3ddb842acdd4650e7d0e1ef53fee21197dd596c82be027ef6f8e6d3c02ff`.

- The run used the v0.2 protocol in #164, catalog commit `95eceef96760ae1cebebacabc039ab449a6b1197`, and runner prompt version `0.2-local-1`. Both the proposer and critic reported `gpt-5-mini-2025-08-07`.
- The local run log reported 304 of 304 selected PubMed records with abstracts. Candidate packets contained eight PMIDs per question and 266 distinct PMIDs across the run. PubMed abstracts, checkpoints, and credentials were local inputs and are excluded from this archive.
- The file contains both passes for all 221 pinned questions and all five rubric dimensions. The critic returned 764 numeric scores and 341 unknowns, with zero final invalid-output flags. It replaced 34 of the 35 flagged proposer entries with numeric scores and left one unscored. Each final numeric score cites at least one PMID from that question's packet.

The passes share a model and evidence pool. The scores are provisional and await the independent V2M2 audit in #174. The shared eligibility and deduplication ledger in #167 establishes the study counts and denominators. #173 combines that ledger with this run for the provisional export and sensitivity analyses. Evidence packet counts are retrieval counts.

## SQ-0216 and issue #156

[#156](https://github.com/lewiscelllabs/bioprocess-sq/issues/156) adds a design under the existing SQ-0216. The v0.2 pin already contains the canonical parent. The new scenario does not add an SQ or supply primary evidence, so this run keeps its original pin and denominator. The nearest media studies provide comparative or cross-line data. Neither abstract verifies the prespecified equivalence margin and clone-aware design. SQ-0216 remains unscored with those candidates recorded as ambiguous.
