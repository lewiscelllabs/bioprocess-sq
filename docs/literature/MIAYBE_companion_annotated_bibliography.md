# MIAYBE companion paper — annotated research bibliography

**Scope:** General scientific-question-driven methodology for minimum information specification (MIS) and common data model (CDM) development, demonstrated in mammalian cell bioprocessing.

Prepared December 6, 2026. [Verification record](MIAYBE_companion_verification.md) updated December 11, 2026. The [DOI import list](MIAYBE_companion_DOIs.txt) covers 24 of the 28 works. Use the publisher links for entries 8, 20, 21 and 26.

The annotations describe the cited work and suggest how to use it in the companion paper. Priorities and proposed applications are editorial judgments. This targeted check leaves the systematic comparison of methods and assessment of novelty open.

## 1. Closest methodological precedents — read first

1. **Rokem A, Mandava V, Cristea N, Tambay A, Bouchard K, Berys-Gonzalez C, Connolly A. (2025). Open-source models for development of data and metadata standards.** *Patterns*, 6(7), 101316. [DOI](https://doi.org/10.1016/j.patter.2025.101316) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC12416081/)
   - **Priority: Essential.** Cross-disciplinary case studies inform recommendations on open-source governance, meta-standards, versioning and developing software alongside standards. Use these recommendations to examine who can participate in Git-backed review and how revisions are maintained.
2. **Grüninger M, Fox MS. (1995). The Role of Competency Questions in Enterprise Engineering.** In A. Rolstadås (ed.), *Benchmarking — Theory and Practice*, pp. 22–31. Springer. [DOI](https://doi.org/10.1007/978-0-387-34847-6_3)
   - **Priority: Essential.** The authors use competency questions to guide ontology development and ask which axioms are necessary and sufficient to solve them. For the companion paper, specify what additional evidence a scientific inference or prediction requires.
3. **Taylor CF et al. (2008). Promoting coherent minimum reporting guidelines for biological and biomedical investigations: the MIBBI project.** *Nature Biotechnology*, 26(8), 889–896. [DOI](https://doi.org/10.1038/nbt.1411) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC2771753/)
   - **Priority: Essential.** MIBBI coordinates minimum reporting checklists across communities and distinguishes checklist content, exchange formats and controlled vocabularies. Keep these layers separate when evaluating reporting requirements.
4. **Musen MA, O’Connor MJ, Schultes E, Martínez-Romero M, Hardi J, Graybeal J. (2022). Modeling community standards for metadata as templates makes data FAIR.** *Scientific Data*, 9(1), 696. [DOI](https://doi.org/10.1038/s41597-022-01815-3) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC9653497/)
   - **Priority: Essential.** The CEDAR Workbench supports metadata authoring. FAIRware evaluates existing metadata against community templates. A separate test would ask whether a conforming record supports a specified scientific analysis.
5. **Batista D, Gonzalez-Beltran A, Sansone SA, Rocca-Serra P. (2022). Machine actionable metadata models.** *Scientific Data*, 9(1), 592. [DOI](https://doi.org/10.1038/s41597-022-01707-6) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC9525592/)
   - **Priority: Essential.** The authors model reporting guidelines as reusable, composable elements for template construction and assessment of adherence. Whether two combinations of elements support the same inference remains a separate empirical question.
6. **Moher D, Schulz KF, Simera I, Altman DG. (2010). Guidance for Developers of Health Research Reporting Guidelines.** *PLoS Medicine*, 7(2), e1000217. [DOI](https://doi.org/10.1371/journal.pmed.1000217) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC2821895/)
   - **Priority: Essential.** The authors recommend gathering evidence, involving stakeholders, reaching consensus and updating health research reporting guidelines. Use this process to plan human review while accounting for the different demands of dataset reuse.
7. **Moresis A et al. (2024). A minimal metadata set (MNMS) to repurpose nonclinical in vivo data for biomedical research.** *Lab Animal*, 53(3), 67–79. [DOI](https://doi.org/10.1038/s41684-024-01335-0) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC10912024/)
   - **Priority: Essential.** An academic and industry working group proposes MNMS for reuse of nonclinical in vivo data, aligns it with ARRIVE 2.0 and discusses implementation scenarios. Compare how the group selects items with how a benchmark could test alternative sets.
8. **Nilsson M, Baker T, Johnston P. (2008). The Singapore Framework for Dublin Core™ Application Profiles.** Dublin Core Metadata Initiative, issued January 14, 2008. [Specification](https://www.dublincore.org/specifications/dublin-core/singapore-framework/)
   - **Priority: Essential.** The framework distinguishes functional requirements, a domain model and constraints on descriptions. It uses requirements to evaluate the suitability of an application profile for a given use. Cite as a precedent for requirements-first metadata design.

## 2. Scientific questions, formalization and review

9. **Uschold M, Gruninger M. (1996). Ontologies: principles, methods and applications.** *The Knowledge Engineering Review*, 11(2), 93–136. [DOI](https://doi.org/10.1017/S0269888900007797)
   - The authors discuss ontology development and evaluation, including scoping, ambiguity and consensus. Use this account to distinguish ontology engineering from designing reporting requirements and a CDM.
10. **Wiśniewski D, Potoniec J, Ławrynowicz A, Keet CM. (2019). Analysis of Ontology Competency Questions and their formalizations in SPARQL-OWL.** *Journal of Web Semantics*, 59, 100534. [DOI](https://doi.org/10.1016/j.websem.2019.100534)
    - The authors analyze patterns in 234 competency questions and their SPARQL-OWL formalizations. Compare the mapping from language to logical queries with the additional design and evidence decisions needed to analyze measurements.
11. **Keet CM, Ławrynowicz A. (2016). Test-Driven Development of Ontologies.** In *The Semantic Web. Latest Advances and New Domains*, ESWC 2016, LNCS 9678, pp. 642–657. Springer. [DOI](https://doi.org/10.1007/978-3-319-34129-3_39) · [Author manuscript](https://pubs.cs.uct.ac.za/id/eprint/1086/)
    - The authors implement tests for ontology axioms and compare two ways to run them. This provides a precedent for executable requirements. Recovering an independently specified scientific answer requires its own test.

## 3. Minimum information standards, reuse and interoperable data models

12. **Brazma A et al. (2001). Minimum information about a microarray experiment (MIAME)—toward standards for microarray data.** *Nature Genetics*, 29(4), 365–371. [DOI](https://doi.org/10.1038/ng1201-365) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/11726920/)
    - MIAME specifies the information needed to interpret microarray data and independently verify results. It separates content and structure from capture format. Use as an assay-specific reporting precedent.
13. **Lee JA et al. (2008). MIFlowCyt: The minimum information about a flow cytometry experiment.** *Cytometry Part A*, 73A(10), 926–930. [DOI](https://doi.org/10.1002/cyto.a.20623)
    - An international group of researchers, developers and instrument manufacturers developed MIFlowCyt to support unambiguous interpretation of flow cytometry experiments. Use it to illustrate why reporting requirements vary by assay.
14. **Wilkinson MD et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship.** *Scientific Data*, 3, 160018. [DOI / open article](https://doi.org/10.1038/sdata.2016.18)
    - FAIR emphasizes discovery and reuse by people and machines. Test answerability separately for each scientific question, since the principles alone do not specify the design and measurements it requires.
15. **Sansone SA et al. (2019). FAIRsharing as a community approach to standards, repositories and policies.** *Nature Biotechnology*, 37(4), 358–367. [DOI](https://doi.org/10.1038/s41587-019-0080-8)
    - FAIRsharing links standards, repositories and policies and helps communities discover resources to reuse or extend. Use it to compare independently derived requirements with existing standards.
16. **Rocca-Serra P et al. (2010). ISA software suite: supporting standards-compliant experimental annotation and enabling curation at the community level.** *Bioinformatics*, 26(18), 2354–2356. [DOI](https://doi.org/10.1093/bioinformatics/btq415)
    - The ISA suite supports experimental metadata annotation, community checklists and ontologies, and submission to public repositories across technologies. Consider Investigation–Study–Assay as a model for representing relationships in multimodal studies.
17. **Wang RY, Strong DM. (1996). Beyond Accuracy: What Data Quality Means to Data Consumers.** *Journal of Management Information Systems*, 12(4), 5–33. [DOI](https://doi.org/10.1080/07421222.1996.11518099)
    - The authors identify task context as a dimension of data quality through a study of data consumers. This motivates evaluating metadata against a specified scientific use.

## 4. Benchmark methodology, information removal and minimality

18. **Morris TP, White IR, Crowther MJ. (2019). Using simulation studies to evaluate statistical methods.** *Statistics in Medicine*, 38(11), 2074–2102. [DOI](https://doi.org/10.1002/sim.8086) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6492164/)
    - **Priority: Essential before M3.** The tutorial organizes simulation studies around aims, data-generating mechanisms, estimands, methods and performance measures (ADEMP). Apply this structure to the design and reporting of information-removal experiments, including uncertainty.
19. **Weber LM et al. (2019). Essential guidelines for computational method benchmarking.** *Genome Biology*, 20(1), 125. [DOI](https://doi.org/10.1186/s13059-019-1738-8) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6584985/)
    - **Priority: Essential before M3.** The authors discuss how to design and report fair computational comparisons using well-characterized datasets and relevant evaluation criteria. For our benchmarks, specify independent reference answers to reduce circularity.
20. **Covert I, Lundberg S, Lee SI. (2021). Explaining by Removing: A Unified Framework for Model Explanation.** *Journal of Machine Learning Research*, 22(209), 1–90. [Open article](https://jmlr.org/papers/v22/20-1316.html)
    - **Priority: Essential before M4.** The framework distinguishes how features are removed, which model behavior is explained and how influence is summarized. A test of reporting requirements would also need to account for proxies and linked records that preserve the same information.
21. **Guyon I, Elisseeff A. (2003). An Introduction to Variable and Feature Selection.** *Journal of Machine Learning Research*, 3, 1157–1182. [Open article](https://jmlr.org/papers/v3/guyon03a.html)
    - The authors review variable selection for prediction, computational efficiency and understanding, including feature ranking and subset search. A predictive subset alone cannot establish the least costly reporting set across scientific objectives.
22. **Boulesteix AL, Wilson R, Hapfelmeier A. (2017). Towards evidence-based computational statistics: lessons from clinical research on the role and design of real-data benchmark studies.** *BMC Medical Research Methodology*, 17(1), 138. [DOI](https://doi.org/10.1186/s12874-017-0417-2)
    - Drawing an analogy to clinical trials, the authors examine dataset inclusion and bias in real-data comparisons of statistical methods. Use this guidance when planning later experimental evaluation of synthetic findings.

## 5. Direct bioprocessing precedents

23. **Tacu A, Mellor R, Doogan J, Reed J, Micheletti M, Dikicioglu D. (2026). Need for a shared language and minimum information standards for bioprocess development.** *Nature Biotechnology*, 44(1), 19–20. Correspondence, published online November 19, 2025. [DOI](https://doi.org/10.1038/s41587-025-02929-w)
    - **Priority: Essential.** The authors advocate shared terminology and minimum information standards for bioprocess development and describe a proposed launch within VaxHub. Cite for motivation and proposed coordination. The correspondence does not establish the absence of other standards.
24. **Georgakilas GK et al. (2026). MIFE and MIFD: Minimum information for fermentation experiments and devices.** *GigaScience*, 15, giag038. [DOI](https://doi.org/10.1093/gigascience/giag038) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC13184968/)
    - **Priority: Essential.** MIFE and MIFD describe industrial biotechnology fermentation experiments and devices. The authors report consensus workshops, reuse of existing standards, a LinkML representation and integration with FAIR Data Station. Compare how requirements were chosen and which contexts they cover.
25. **Amigó T, Tan SZK, Phanthanourak AL, et al. (2026). PREFER: An Ontology for the PREcision FERmentation Community.** *Scientific Data*, 13, 1811. Published August 24, 2026. [DOI / open article](https://doi.org/10.1038/s41597-026-08099-x)
    - **Priority: High.** PREFER aligns microbial precision fermentation concepts with Basic Formal Ontology (BFO) and other ontologies. Cite for semantic interoperability. A reporting checklist and the TERROIR warehouse CDM serve different purposes.
26. **ISO 20691:2022. Biotechnology — Requirements for data formatting and description in the life sciences.** First edition, November 2022. [ISO record](https://www.iso.org/standard/68848.html)
    - **Priority: High.** ISO specifies requirements for formatting and documenting life-science data and metadata. The public scope supports a general comparison. Assessing conformance would require the normative text.
27. **Hecht A, Filliben J, Munro SA, Salit M. (2018). A minimum information standard for reproducing bench-scale bacterial cell growth and productivity.** *Communications Biology*, 1, 219. Published December 6, 2018. [DOI](https://doi.org/10.1038/s42003-018-0220-6) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283831/)
    - **Priority: Essential.** The authors identified factors from the literature and assessed their effects in fractional factorial experiments with two engineered *E. coli* systems. Those results informed a draft Minimum Information Standard for Engineered Organism Experiments (MIEO). They also assessed reproducibility over time with 48 biological replicates across 12 days over four months. Table 2 presents MIEO v0.1. Some of its nine categories are optional because the information can be derived or may be inapplicable. The authors invite community development. Cite this as an empirical precedent for selecting reporting information. The study does not prove that every item is necessary or that the checklist is globally minimal.

## 6. Methods for reproducible analysis

28. **Dunn CW, Schultz DT, Musser JM. (2026). Designing reproducible large-language-model-assisted scientific analyses.** *Patterns*, 7(9), 101644. Tutorial, published online September 4, 2026, in the September 11 collection. [DOI](https://doi.org/10.1016/j.patter.2026.101644) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC13576654/)
    - **Priority: Essential for Methods.** An LLM is on the analysis data path when results depend on a live model call. It can be off that path when it produces durable artifacts such as code that runs independently. Document this distinction by stage. Rerunning a frozen analysis leaves the reproducibility of earlier model-assisted decisions an open question.

## 7. How to position the proposed contribution

| Established literature | Proposed work to evaluate |
|---|---|
| Competency questions and ontology tests | Reviewed canonical scientific questions and concrete instances with explicit estimands, experimental designs and executable evaluation plans |
| Community reporting guideline development | Independent question-first derivation, structured scientific review and versioned field rationale |
| Empirical selection of factors for reproducibility and conditional reporting in MIEO (27) | Test which information can be withheld or substituted while retaining answerability across a defined question portfolio |
| Metadata templates and FAIRness checks | Test scientific answerability under different information sets, independently of compliance with a pre-existing standard |
| Statistical simulation and computational benchmarks | Shared multimodal synthetic studies with known reference answers, held-out scenarios and explicit limits on inference |
| Feature selection and removal-based explanations | Semantic information ablation across measurement, context and provenance/linkage. Test alternative sufficient sets and quantify coverage vs burden |
| Open-source standards governance | Iterative Git-backed scientific adjudication, regression checks and evidence-driven MIS/CDM revisions |

### Proposed study and paper narrative

1. Define and review the scientific questions independently of any existing metadata specification.
2. Construct reference-complete benchmark data and independently specified answers, then establish baseline answerability.
3. Systematically remove or substitute information, including its semantically redundant representations. Measure conditional answerability and test alternatives.
4. Derive evidence-supported reporting requirements and distinguish measured data, contextual annotations, and provenance/linkage. Quantify cost/coverage trade-offs, uncertainty and unresolved questions.
5. Map the independently derived requirements to MIAYBE, and test faithful representation and access in TERROIR separately. Avoid circularity by not constraining benchmark design to the existing specifications.
6. Use V1 to test the method on synthetic data. Plan experimental evaluation and expanded question coverage for V2, followed by independent replication and community refinement in V3 and later cycles. Retain versioned regression cases and independent component release governance.

### Implications for the manuscript and literature review

For [#99](https://github.com/lewiscelllabs/bioprocess-sq/issues/99), cite Hecht et al. before describing the proposed method. Avoid claiming the first bioprocess MIS, the first empirical derivation of reporting requirements or the first recognition that some information can be derived. MIEO connects experimental factor effects to reproducibility. Our proposed benchmark would test how much information an analyst can lose or substitute while still recovering an independently specified answer.

For [#105](https://github.com/lewiscelllabs/bioprocess-sq/issues/105), compare MIEO and other precedents on the unit of intervention, outcome criterion, handling of substitutes and scope of validation. Investigate whether independent answers, semantic ablation, alternative sufficient sets and burden-constrained selection across questions have been evaluated together. Whether that combination offers a methodological advance remains open. V1 synthetic results alone cannot establish experimental validity or cross-domain generality.

Safety, regulatory, preservation and reproducibility obligations may independently justify reporting items outside the selected question portfolio.
