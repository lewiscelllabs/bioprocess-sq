# Search and appraisal record

[Review](README.md) · [Source keys, bibliographic details, reading depth and locators](evidence.md)

**Run on 11 December 2026 (US Eastern)** using English-language ranked web search and direct document retrieval. This was a targeted, adversarial novelty check. No date restriction was imposed. Publisher pages, PubMed and PubMed Central (PMC), institutional archives, JMLR, conference proceedings, arXiv, ISO and DCMI were consulted through web search or direct links. A site filter is a web query, not a native database search. No comprehensive citation index, subscription search, private material or article redistribution was used.

## Selection and traceability

1. Keep all 26 seeds from the [starting bibliography](../MIAYBE_companion_annotated_bibliography.md). Review requirements and guideline design first, then bioprocess sources including Hecht, then empirical methods including Dunn, then the remaining references. Search by title or identifier and retrieve relevant methods, findings, limitations and references where available. Prefer the final record for identity. Record any earlier version used for content.
2. Reuse the [verification record for #198](https://github.com/lewiscelllabs/bioprocess-sq/blob/ba50279980f1a5dfbbe5f9d4f6eb3847f9ccc868/docs/literature/MIAYBE_companion_verification.md) from [PR #218](https://github.com/lewiscelllabs/bioprocess-sq/pull/218) for authorship, dates and import reconciliation. That review checked 24 DOI records in Crossref plus four publisher-only entries. We compared the matrix with that revision, including Hecht (27, H), Dunn (28, D), Tacu’s online and issue dates, PREFER’s final article number and the Singapore Framework creators. The matrix cites the same works independently of merge order. The additional 19 works belong to this appraisal and are outside that import list.
3. Seek direct counterexamples to each proposed contribution and to the combined chain. Include primary research, methodological papers, authoritative specifications and guidance that supply evidence, an alternative decision rule or a material qualification. Retain adjacent domains if they test the same operation with a different endpoint. Follow named references backward and search for later works mentioning the lead title, identifier or method. Confirm an edge in the text or references before describing it as a citation.
4. Screen ranked titles and passages by relevance, retrieve candidates purposively, then consolidate by DOI or by title, authors and version for other records. Examples include the PREFER and Gan preprints and the parallel ARRIVE publications. Exclude product pages, unverified summaries, incidental keyword matches and redundant demonstrations. For example, MIRO in Q03 concerns reporting an ontology, while the crop ontology in Q63 provides another query-scope check. Neither supplied a closer test of information loss than the retained comparators. Q29 returned project discussions, which were excluded as evidence. Stop after checking the closest leads in each area, including deliberate combined searches and full-text retries. No claim of saturation.
5. Extract the decision unit, intervention, endpoint, source-supported observation, competing explanation and citation use. Give direct experimental and reporting precedents priority over analogies. Treat a method description as evidence of precedent only. A blank in available text cannot establish absence. The 47 rows count retained works, not independent studies or all hits. Ranking changes, duplicate hits and selective reading preclude a screening denominator, prevalence estimate or formal systematic-review claim.

## Citation trails that changed the assessment

Arrows run from the citing paper to its source. The final row traces an implementation example. Query numbers below are retrieval aids. Source locations in the matrix identify what to read.

| Checked trail | Evidence and consequence |
| --- | --- |
| B01 → X01 | Rokem’s BIDS citation (Q50, Q58) led to the neuroimaging specification. Open development and a practical exchange format already coexist. |
| H → B03 ← X05 | Hecht reference 25 and Liolios reference 2 (Q47, Q54) lead to MIBBI. Both factor experiments and empirical completeness have already been brought to bear on minimum reporting. They measure different outcomes. |
| B07 → X02 | MNMS Tables 1–2 and the ARRIVE reference (Q49, Q57, Q81) show how a reuse objective changes a consensus minimum. Granularity assumptions warrant an explicit challenge. |
| X09 → B04 | The later retrieval study cites the template paper by DOI (Q45). It measures retrieval against a constructed reference, so describing the template literature as confined to compliance would be misleading. |
| B24 → B12 | The fermentation paper discusses MIAME and lists the microarray paper (Q79). Its extension of ISA also connects experiments, observation units and samples. |
| B05 and MIAME implementation examples | Batista’s comparison of GEO and ArrayExpress, revisited in Q39, led back to B12. This is a standards lineage, without assuming that two repository implementations preserve identical answers. |

Other paths were **conceptual searches**. Competency questions led from B02 through B10–B11 to X03 and X04. Removal methods led from B20 to X10–X12. Testing substitutes led to provenance witnesses and view selection (X13–X14). Comparing costs on selected bundles versus their constituent fields led to X16–X17. Q19–Q20, Q29–Q30 and Q65 did not establish a complete forward citation network for the recent papers. No negative claim rests on those searches.

## Access limits and renewal

- The complete ISO 20691 text was unavailable. Obtain licensed access before making clause-level comparisons. Only abstracts were usable here for X14 and X15 despite Q87–Q89. Verify their detailed constraints before implementing a comparator.
- B02, B09–B11, B25 and X10 draw on workshop, report, extended or preprint versions paired with publication records. The archived text of B02 is labeled 1994. The book chapter is from 1995. Check final versions before citing version-specific details. Indexed extracts (E) sometimes substituted for full documents when PMC challenged direct access or publisher retrieval failed. Recheck complete versions before making exclusion claims, especially for priority papers. Do not infer that an inaccessible copy is paywalled.
- This was one model-assisted screening and synthesis pass. No independent human adjudication, systematic risk-of-bias scoring or closed industry standards survey was performed. Search wording favors English and indexed work. Adjacent literatures may use other terms, including value of information, data acquisition, experimental design and requirements selection.
- Before manuscript freeze, repeat the queries with a new date, search native bibliographic and citation indexes, and check both cited and citing records for the closest papers. Record new editions, additions, exclusions and any counterexample with the same endpoint. Have domain and optimization reviewers independently check the strongest comparisons, the methods claims and unresolved access gaps.

## Query ledger

Queries below are verbatim search strings apart from surrounding whitespace. Direct DOI, title-page and full-document opens are represented by the linked records and locators in the matrix. The table includes unsuccessful combined searches. A dash indicates no additional retained source from that query. A key can indicate a follow-up check of an existing record.

| Run | Search | Matrix link by key |
| --- | --- | --- |
| Q01 | `"minimum information" "empirically" metadata standard factorial MIEO Hecht experimental factors checklist derivation` | H |
| Q02 | `metadata fields utility empirical "metadata" ablation field removal scientific dataset reuse retrieval performance` | X08, X09, X10 |
| Q03 | `"competency questions" metadata application profile scientific data requirements evaluation coverage ontology test Grüninger Fox` | - |
| Q04 | `"minimum metadata" data reuse "use cases" selection prioritization cost burden Moresis fields` | - |
| Q05 | `"minimal" metadata "ablation" scientific questions reporting standards optimization sufficient sets cost bioprocess` | X07 |
| Q06 | `multiple statistically equivalent feature subsets alternative minimal sufficient sets Markov boundaries TIE* SES` | X12 |
| Q07 | `minimal witnesses database queries why provenance alternative derivations Buneman semiring` | X13 |
| Q08 | `cost-sensitive feature acquisition shared cost feature selection group budgets prediction Greedy miser` | X15 |
| Q09 | `budgeted maximum coverage problem weighted elements Khuller Moss Naor 1999` | X16 |
| Q10 | `"set-union knapsack" weighted profits items share elements minimum union doi` | X17 |
| Q11 | `robust optimization observation selection multiple objectives robust submodular saturation krause` | X18 |
| Q12 | `Kneedle finding a kneedle haystack sensitivity parameter knee curves Satopaa DOI` | X19 |
| Q13 | `"metadata coverage index" empirically validate minimum information richness annotation DOI` | X05 |
| Q14 | `"Balancing sufficiency and impact" MSI reporting burden metrics survey doi` | X07 |
| Q15 | `"minimum information" metadata specification empirical validation usefulness data reuse field weights checklist use cases evaluation MIBBI` | X05 |
| Q16 | `"minimal" metadata "competency questions" fermentation metadata reporting standard bioprocess Hecht MIFE PREFER` | X03, X04 |
| Q17 | `"metadata" "competency questions" application profile requirements Dublin Core dataset evaluation SPARQL template CEDAR` | - |
| Q18 | `"A minimal metadata set" Moresis MNMS implementation evaluation 2026 reuse questions` | B07 |
| Q19 | `"Open-source models for development of data and metadata standards" Rokem cited by BIDS specification validation` | B01 |
| Q20 | `"Machine actionable metadata models" Batista "Modeling community standards" CEDAR cited by validation requirements` | B04 |
| Q21 | `"On the Set-Union Knapsack Problem" Goldschmidt DOI` | X17 |
| Q22 | `"Why and Where" characterization data provenance DOI 2001 Buneman` | X13 |
| Q23 | `"competency questions" ontology test coverage validation Gruninger Fox test-driven Wisniewski answerability` | B02 |
| Q24 | `"metadata" minimum information "cost" "optimization" science data reuse experimental design value of information burden selection reporting standards` | B07 |
| Q25 | `"Keywords are not always the key" metadata ablation dataset search authors doi` | X10 |
| Q26 | `"DATS, the data tag suite" use cases competency questions core DOI` | X03 |
| Q27 | `"Community standards for open cell migration data" competency questions MIACME DOI` | X04 |
| Q28 | `"Toward total recall" metadata retrieval Musen CEDAR template citation 10.1038/s41597-022-01815-3` | X09 |
| Q29 | `"MIFE and MIFD" "PREFER" fermentation ontology metadata references Hecht` | - |
| Q30 | `"A minimum information standard for reproducing" metadata standards biomanufacturing data reporting Hecht cite 2025 bioprocess` | H |
| Q31 | `"Moresis" MNMS "ARRIVE" study design metadata derivable criteria working group` | B07 |
| Q32 | `"metadata" "ablation" information value reporting standards minimum requirements reproducibility experimental reuse missing metadata questions answerability dataset` | - |
| Q33 | `"robust" "set-union knapsack" costs scenarios alternative requirements optimization maximal coverage AND OR dependencies projects synergistic portfolio` | - |
| Q34 | `"minimal" "sufficient" feature removal retrain ROAR Hooker benchmark interpretability` | - |
| Q35 | `"PREFER" ontology fermentation Amigó site:arxiv.org 2602.16755` | B25 |
| Q36 | `"Cost-Restricted Feature Selection for Data Acquisition" journal pages 2023 2024` | X15 |
| Q37 | `site:proceedings.neurips.cc Hooker A Benchmark for Interpretability Methods in Deep Neural Networks ROAR` | X11 |
| Q38 | `site:pmc.ncbi.nlm.nih.gov "MNMS" "deduced" calculated metadata items derivable Moresis mandatory size ARRIVE age` | - |
| Q39 | `"MIBBI" "Machine actionable metadata models" Batista MIBBI reporting checklists MIAME references Musen CEDAR` | B05 |
| Q40 | `site:pmc.ncbi.nlm.nih.gov "Designing reproducible" "Rokem" metadata standards challenges neuroscience BIDS governance recommendations` | - |
| Q41 | `database materialized view selection AND OR graph alternative query plans weighted workload storage budget Gupta Mumick multiple views optimization` | X14 |
| Q42 | `"minimum information" reporting standard data checklist empirical "ablation" prioritization metadata utility scientific reuse "cost" bioprocess` | X07 |
| Q43 | `site:pubmed.ncbi.nlm.nih.gov DATS data tag suite Sansone 2017 DOI` | X03 |
| Q44 | `site:pubmed.ncbi.nlm.nih.gov PREFER fermentation ontology "1811" Hecht MIEO site:pubmed.ncbi.nlm.nih.gov` | B25 |
| Q45 | `"10.1038/s41597-022-01815-3" "Toward total recall" Musen reference site:pmc.ncbi.nlm.nih.gov` | X09 |
| Q46 | `"On the Set-Union Knapsack Problem" alternatives "disjunctive" shared costs budget coverage knapsack multiple choice` | - |
| Q47 | `site:pmc.ncbi.nlm.nih.gov "MIBBI" "Hecht" minimum information standard MIEO empirical checklist` | H |
| Q48 | `"Rokem" "open-source models" BIDS NWB standards data governance site:pmc.ncbi.nlm.nih.gov recommendations case studies` | B01 |
| Q49 | `site:pmc.ncbi.nlm.nih.gov "MNMS" "ARRIVE guidelines 2.0" Moresis Percie du Sert references` | B07, X02 |
| Q50 | `site:pmc.ncbi.nlm.nih.gov "open-source models" "The brain imaging data structure" Rokem Gorgolewski 2016 references` | B01, X01 |
| Q51 | `site:pmc.ncbi.nlm.nih.gov MIFE "minimum information about a microarray experiment" Brazma references` | B24 |
| Q52 | `"Explaining by removing" "A benchmark for interpretability methods" Hooker Covert ROAR site:jmlr.org` | - |
| Q53 | `site:pmc.ncbi.nlm.nih.gov "DATS" "competency questions" appendix use cases core elements minimum` | X03 |
| Q54 | `site:pmc.ncbi.nlm.nih.gov "The Metadata Coverage Index" Taylor "MIBBI" references` | X05, B03 |
| Q55 | `"metadata" "completeness" weighted fields use case task metadata quality Bruce Hillmann Ochoa Duval measuring relative completeness` | X06 |
| Q56 | `"The role of competency questions in enterprise engineering" "SPARQL-OWL" Wisniewski reference Gruninger Fox` | - |
| Q57 | `site:pubmed.ncbi.nlm.nih.gov "The ARRIVE guidelines 2.0" Essential 10 reporting 2020 PLOS` | X02 |
| Q58 | `"The brain imaging data structure" Gorgolewski extension validation 2016 DOI` | X01 |
| Q59 | `"Keet" "Test-Driven Development of Ontologies" tddOntoESWC16.pdf TBox query experiment` | B11 |
| Q60 | `site:pubmed.ncbi.nlm.nih.gov Boulesteix 2017 "Towards evidence-based computational statistics" 17 pages` | B22 |
| Q61 | `"Quantifying and measuring metadata completeness" weights requirements task mandatory Margaritopoulos empirical study` | X06 |
| Q62 | `"weighted completeness" Ochoa Duval contextual relative metadata quality metrics automatic evaluation DOI` | X06 |
| Q63 | `"minimal information" "competency questions" metadata schemas coverage domain scientific application profile validation requirements burden cost sufficient queries` | - |
| Q64 | `"guidance for developers" 2025 2026 updated EQUATOR reporting guidelines development Moher Delphi update` | - |
| Q65 | `"Minimum information" reporting guidelines bioprocessing "MIEO" "Hecht" data sharing cell culture fermentation mammalian standards CHO` | H |
| Q66 | `"Quantifying" "metadata" "weighted" "task" metadata utility dataset reuse Ochoa quality empirical quality use data` | - |
| Q67 | `site:pubmed.ncbi.nlm.nih.gov "variable quality of metadata" biological samples Goncalves doi` | X08 |
| Q68 | `"The role of competency questions in enterprise engineering" 1995 1994 10.1007/978-0-387-34847-6_3 year` | B02 |
| Q69 | `site:pmc.ncbi.nlm.nih.gov "Designing reproducible large-language-model-assisted scientific analyses" off data path workflow artifacts Dunn guidance dependencies logging runtime LLM` | D |
| Q70 | `site:pmc.ncbi.nlm.nih.gov "Guidance for developers" reporting guidelines "pilot" "update" Moher "Delphi" EQUATOR 1000217 2010` | B06 |
| Q71 | `"Algorithms for Discovery of Multiple Markov Boundaries" TIE* equivalence dataset limitations assumptions` | X12 |
| Q72 | `"Metadata" "field analysis" Gan "keywords are not always" DOI Springer dataset search ESWC` | X10 |
| Q73 | `"MIFE" "metadata" fermentation ontology "minimum" "Hecht"` | - |
| Q74 | Direct record check | X10 |
| Q75 | `"10.1007/978-3-032-16451-3_26" Gan keywords search site:link.springer.com` | - |
| Q76 | `"Margaritopoulos" metadata completeness 10.1002/asi.21706 2012 profile weights 724 737` | X06 |
| Q77 | `site:pubmed.ncbi.nlm.nih.gov Hecht growth productivity engineered minimum information Munro Filliben Salit` | H |
| Q78 | `site:jmlr.org "Explaining by Removing" 209 2021 Covert 20-1316` | B20 |
| Q79 | `site:pmc.ncbi.nlm.nih.gov "MIFE and MIFD" "MIAME" reporting minimum industrial experiments references "Brazma"` | B24 |
| Q80 | `site:pubmed.ncbi.nlm.nih.gov "Quantifying" "DATS" use cases references data discovery adoption 2018` | - |
| Q81 | `site:pmc.ncbi.nlm.nih.gov PMC7360023 ARRIVE 2.0 Delphi Recommended Sets Table 1 guidelines` | X02 |
| Q82 | Direct record check | B20, B21, X18 |
| Q83 | `site:pmc.ncbi.nlm.nih.gov "Using simulation studies" "Boulesteix" "Weber" benchmarking real data studies 2019 reference guidelines` | B19 |
| Q84 | `"The role of competency questions" Grüninger Fox ontology paper "Enterprise" references evaluation completeness formalization methodology 1995` | B02 |
| Q85 | `"minimum information" data fields ontology model standards coverage "ablation" "sufficient sets" benchmark utility cost-weighted` | - |
| Q86 | `"quantifying and measuring metadata completeness" "weighted" representations selected importance assessment metadata fields site:onlinelibrary.wiley.com` | X06 |
| Q87 | `"Selection of views to materialize in a data warehouse" Gupta Mumick filetype:pdf space AND-OR graphs` | X14 |
| Q88 | `"Cost-Restricted Feature Selection for Data Acquisition" Liu Li Sarkar filetype:pdf regression budget` | X15 |
| Q89 | `"Selection of Views to Materialize in a Data Warehouse" site:cs.stonybrook.edu Mumick Gupta` | - |
| Q90 | `"MIEO" "metadata" "functional requirements" bioprocess data standards empirical coverage competency questions alternative cost` | - |

### Additional seed retrieval strings

| Key | Search |
| --- | --- |
| B01 | `Rokem open-source models development metadata standards recommendations case studies full text 101316` |
| B01 | `site:pmc.ncbi.nlm.nih.gov "Open-source models" Rokem meta-standards software versioning recommendations` |
| B02 | `Gruninger Fox "The Role of Competency Questions in Enterprise Engineering" pdf completeness` |
| B03 | `site:pmc.ncbi.nlm.nih.gov MIBBI foundry checklist modules practitioner overlap Taylor` |
| B04 | `site:pmc.ncbi.nlm.nih.gov Musen modeling community standards FAIRware assessment templates CEDAR` |
| B05 | `site:pmc.ncbi.nlm.nih.gov Batista machine actionable metadata models reporting requirements templates` |
| B06 | `site:pmc.ncbi.nlm.nih.gov Moher guidance developers guidelines pilot consensus 2010` |
| B07 | `site:pmc.ncbi.nlm.nih.gov Moresis MNMS mandatory derived ARRIVE items criteria` |
| B23 | `Tacu shared language bioprocess standards VaxHub 02929 full text` |
| B24 | `MIFE MIFD minimum information fermentation standards use cases consensus giag038` |
| B25 | `PREFER ontology Amigo s41597 precision fermentation competency questions` |
| B25 | `"PREFER" "ontology" fermentation 2602.16755 validation SPARQL datasets` |
| B26 | `ISO 20691:2022 requirements formatting scope ISO` |
| H | `Hecht MIEO minimum information 0220-6 fractional factorial metadata factors 48` |
| B18 | `site:pmc.ncbi.nlm.nih.gov Morris ADEMP Monte Carlo simulation studies statistical methods 8086` |
| B19 | `site:pmc.ncbi.nlm.nih.gov Weber Essential guidelines computational method benchmarking ground truth` |
| D | `Dunn designing reproducible large language model assisted scientific analyses 101644 data path Patterns` |
| D | `site:pmc.ncbi.nlm.nih.gov 13576654 Dunn tutorial data path LLM code` |
| B09 | `Uschold Gruninger ontologies principles methods applications pdf 1996 evaluation` |
| B10 | `Wiśniewski Potoniec competency questions corpus formalizations sparql-owl pdf arxiv` |
| B11 | `test-driven development of ontologies Keet Lawrynowicz 2016 pdf` |
| B12 | `Brazma MIAME 2001 minimum information microarray experiment pdf six` |
| B13 | `site:pmc.ncbi.nlm.nih.gov Lee MIFlowCyt minimum information experiment 2008` |
| B14 | `site:pmc.ncbi.nlm.nih.gov Wilkinson FAIR principles R1 metadata 2016` |
| B15 | `site:pmc.ncbi.nlm.nih.gov FAIRsharing community approach standards policies Sansone` |
| B16 | `site:pmc.ncbi.nlm.nih.gov ISA software suite Rocca-Serra experimental annotation 2010` |
| B17 | `Wang Strong Beyond accuracy data consumers pdf 1996 contextual quality` |
| B22 | `site:pmc.ncbi.nlm.nih.gov Boulesteix evidence-based computational statistics real data benchmarks 2017` |

## Offline consistency check

Run `python -m unittest discover -s tests -p test_companion_review.py` from the repository root. This checks matrix structure, source uniqueness, original DOI coverage, search keys and local links. It does not check external availability or scientific judgments.
