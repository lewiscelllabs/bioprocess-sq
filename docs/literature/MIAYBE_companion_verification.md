# Companion bibliography verification

Checked December 11, 2026 for [#198](https://github.com/lewiscelllabs/bioprocess-sq/issues/198) against the [starting revision](https://github.com/lewiscelllabs/bioprocess-sq/tree/f5904867e01588643bd6660cebfb30066b66522d/docs/literature).
All 26 original works and both additions were identified. All 22 original identifiers matched. The [import file](MIAYBE_companion_DOIs.txt) now contains 24 distinct DOIs in [bibliography](MIAYBE_companion_annotated_bibliography.md) order.

## What was checked

Each imported DOI was looked up individually in Crossref using `https://api.crossref.org/works/{doi}`. The records were compared with the cited titles, displayed author names and order, publication years, venues, volumes and page ranges or article numbers. For long author lists the bibliography retains abbreviated citations. Use the linked records for full bylines. Issue years take precedence over online dates in print citations.

The table identifies the additional records used to check the annotations. Evidence includes abstracts, relevant article passages, specifications and publisher metadata, including indexed excerpts. PMC denotes PubMed Central. Where an abstract alone was used, the annotation stays within its scope. The broader full-text appraisal and novelty assessment remain with [#105](https://github.com/lewiscelllabs/bioprocess-sq/issues/105).

| Entry | Lead author or body | Source | Evidence and disposition |
|---|---|---|---|
| 1 | Rokem | [PubMed](https://pubmed.ncbi.nlm.nih.gov/40926966/) | PMC recommendations on governance, meta-standards and software. Kept the Git workflow as a proposed application. |
| 2 | Grüninger | [Springer](https://link.springer.com/chapter/10.1007/978-0-387-34847-6_3) | Springer chapter abstract and citation. Sufficiency concerns axioms for competency questions. |
| 3 | Taylor | [PubMed](https://pubmed.ncbi.nlm.nih.gov/18688244/) | PMC checklist coordination and three types of reporting standards. Confirmed 26(8), 889–896. |
| 4 | Musen | [PubMed](https://pubmed.ncbi.nlm.nih.gov/36371407/) | PMC description of the two workbenches. Separated authoring from assessment of adherence. |
| 5 | Batista | [PubMed](https://pubmed.ncbi.nlm.nih.gov/36180441/) | Abstract on composable models and adherence. Removed any implication of testing substitutable information sets. |
| 6 | Moher | [PubMed](https://pubmed.ncbi.nlm.nih.gov/20169112/) | PLOS guidance on evidence gathering and consensus. Scoped to health research reporting. |
| 7 | Moresis | [PubMed](https://pubmed.ncbi.nlm.nih.gov/38438748/) | Abstract and PMC introduction. Identified the proposed set, working group and ARRIVE 2.0 relationship. |
| 8 | Nilsson | [DCMI](https://www.dublincore.org/specifications/dublin-core/singapore-framework/) | DCMI creators, issue date and functional requirements. Credited the three named creators. |
| 9 | Uschold | [Cambridge](https://www.cambridge.org/core/journals/knowledge-engineering-review/article/abs/ontologies-principles-methods-and-applications/2443E0A8E5D81A144D8C611EF20043E6) | Cambridge abstract and issue. Used Gruninger as printed by Cambridge and the 1996 issue year despite online release in 2009. |
| 10 | Wiśniewski | [Elsevier](https://www.sciencedirect.com/science/article/abs/pii/S1570826819300617) | Elsevier abstract. Checked the corpus of 234 questions and the analysis of formalizations. |
| 11 | Keet | [Springer](https://link.springer.com/chapter/10.1007/978-3-319-34129-3_39) | Springer abstract and citation. Restored the proceedings title and distinguished testing axioms from recovering scientific answers. |
| 12 | Brazma | [PubMed](https://pubmed.ncbi.nlm.nih.gov/11726920/) | Abstract. Limited the description to microarray reporting, interpretation and independent verification. |
| 13 | Lee | [PubMed](https://pubmed.ncbi.nlm.nih.gov/18752282/) | Abstract on collaborative development. Added 73A(10), 926–930 using the Crossref volume designation (PubMed indexes 73). |
| 14 | Wilkinson | [PubMed](https://pubmed.ncbi.nlm.nih.gov/26978244/) | Abstract on machine and human reuse. Separated the proposed answerability test from FAIR principles. |
| 15 | Sansone | [PubMed](https://pubmed.ncbi.nlm.nih.gov/30940948/) | The publisher and PubMed list Sansone first. Retain the FAIRsharing Community in the full byline. PMC describes discovery and reuse. |
| 16 | Rocca-Serra | [PubMed](https://pubmed.ncbi.nlm.nih.gov/20679334/) | Abstract on annotation, checklists and submission across technologies. Treated study linkage as a possible application. |
| 17 | Wang | [Taylor & Francis](https://doi.org/10.1080/07421222.1996.11518099) · [JMIS](https://www.jmis-web.org/articles/1002) | Taylor & Francis and Crossref give Richard Y. Wang, correcting RW to RY despite the differing journal archive index. Added 5–33. The journal abstract supports contextual quality. |
| 18 | Morris | [PubMed](https://pubmed.ncbi.nlm.nih.gov/30652356/) | Abstract confirms ADEMP. Added 38(11), 2074–2102. Information removal is our proposed use. |
| 19 | Weber | [PubMed](https://pubmed.ncbi.nlm.nih.gov/31221194/) | Abstract and PMC discussion of comparison criteria and neutrality. Independent answers are a project design choice. |
| 20 | Covert | [JMLR](https://jmlr.org/papers/v22/20-1316.html) | JMLR abstract identifies three dimensions of removal-based explanation. Separated model influence from reporting necessity. |
| 21 | Guyon | [JMLR](https://jmlr.org/papers/v3/guyon03a.html) | JMLR abstract covers ranking, selection and search. Kept the question of minimum reporting sets separate. |
| 22 | Boulesteix | [PubMed](https://pubmed.ncbi.nlm.nih.gov/28888225/) | Abstract on inclusion criteria and bias. Listed all three authors and added 17(1), 138. |
| 23 | Tacu | [PubMed](https://pubmed.ncbi.nlm.nih.gov/41258477/) · [Nature](https://www.nature.com/articles/s41587-025-02929-w) | Nature article header, text and issue citation. Corrected genre and distinguished proposed rollout from adoption. |
| 24 | Georgakilas | [PubMed](https://pubmed.ncbi.nlm.nih.gov/41967014/) · [Oxford](https://academic.oup.com/gigascience/article/doi/10.1093/gigascience/giag038/8650505) | Oxford abstract and model development sections confirm workshops, LinkML and FAIR Data Station. April 9, 2026 is the online date. Crossref lists January 21 under published-print. |
| 25 | Amigó | [PubMed](https://pubmed.ncbi.nlm.nih.gov/43132797/) · [Nature](https://www.nature.com/articles/s41597-026-08099-x) | Scientific Data version of record and abstract. Added 13, 1811 and August 24, 2026. Removed the early-online warning and scoped the claim to an ontology. |
| 26 | ISO | [ISO](https://www.iso.org/standard/68848.html) | ISO catalogue and public scope confirm first edition, November 2022. No assessment of individual clauses. |
| 27 | Hecht | [PubMed](https://pubmed.ncbi.nlm.nih.gov/30534611/) · [Nature](https://www.nature.com/articles/s42003-018-0220-6) | Added. Publisher byline, abstract, discussion and Table 2 confirm author order, study design, draft status and reasons for optional reporting. |
| 28 | Dunn | [PubMed](https://pubmed.ncbi.nlm.nih.gov/42746527/) · [Cell Press](https://www.sciencedirect.com/science/article/pii/S2666389926001534) | Added. Publisher labels this a Tutorial. PubMed indexes it as a Review and distinguishes the September 4 article date from the September 11 collection. |

## Discrepancies and limits

- **Tacu (23).** The [article](https://www.nature.com/articles/s41587-025-02929-w), its published PDF and [Crossref](https://api.crossref.org/works/10.1038/s41587-025-02929-w) agree on November 19, 2025. In the [2025 Correspondence index](https://www.nature.com/nbt/articles?type=correspondence&year=2025), December 2 belongs to preceding articles. PubMed indexes this Correspondence as a Letter in January 2026.
- **Hecht (27).** The publisher and [PubMed](https://pubmed.ncbi.nlm.nih.gov/30534611/) place Filliben before Munro, reversing the proposed middle-author order. Experimental evidence informed a draft that also invites community input. The replicates assess reproducibility over time. The study does not establish the necessity of every reporting item. See the [manuscript implications](MIAYBE_companion_annotated_bibliography.md#implications-for-the-manuscript-and-literature-review) for #99 and #105.
- **Publisher links only (8, 20, 21, 26).** Use the official DCMI and ISO records and the two JMLR articles directly. No DOI was confirmed for import for these four works. For Covert, Crossref returned no work for the candidate identifier `10.5555/3546258.3546467`. For Guyon, [Crossref](https://api.crossref.org/works/10.1162/153244303322753616) lists the historical identifier among deleted DOIs. Neither identifier belongs in the import file. The ISO check covers only publicly accessible material.

## Repeat the consistency check

Run `python -m unittest discover -s tests -p test_companion_bibliography.py` at the repository root. These offline tests match verification rows to citations, compare DOI links and import lines in order, check uniqueness and account for the four publisher-only citations. Recheck the underlying records and annotation evidence separately when changing a citation.
