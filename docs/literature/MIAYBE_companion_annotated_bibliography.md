# MIAYBE companion paper — annotated research bibliography

**Scope:** General scientific-question-driven methodology for minimum information specification (MIS) and common data model (CDM) development, demonstrated in mammalian cell bioprocessing.

**Prepared:** December 6, 2026. Targeted literature scan, not a systematic review. DOI links resolve to publisher records; additional public full-text links are included where identified. Annotations are original reading guidance, not quotations or completed full-text critical appraisals. Read the priority papers before finalizing novelty claims.

## 1. Closest methodological precedents — read first

1. **Rokem A, Mandava V, Cristea N, Tambay A, Bouchard K, Berys-Gonzalez C, Connolly A. (2025). Open-source models for development of data and metadata standards.** *Patterns*, 6(7), 101316. [DOI](https://doi.org/10.1016/j.patter.2025.101316) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC12416081/)
   - **Priority: Essential.** Cross-disciplinary case studies and recommendations for open-source standards governance, meta-standards, software co-development and versioning. Particularly relevant to the Git-backed scientific review workflow and iterative releases. The authors explicitly discuss the opportunity for a general standards-development framework. Compare their governance recommendations with our proposed empirical answerability and ablation layer.
2. **Grüninger M, Fox MS. (1995). The Role of Competency Questions in Enterprise Engineering.** In A. Rolstadås (ed.), *Benchmarking — Theory and Practice*, pp. 22–31. Springer. [DOI](https://doi.org/10.1007/978-0-387-34847-6_3)
   - **Priority: Essential.** A foundational precedent for requirements expressed as questions and necessary/sufficient representation. Our use of scientific questions is related, but extends the criterion beyond formal ontology query answering to scientific inference, prediction, design and evaluation with actual benchmark observations.
3. **Taylor CF et al. (2008). Promoting coherent minimum reporting guidelines for biological and biomedical investigations: the MIBBI project.** *Nature Biotechnology*, 26, 889–896. [DOI](https://doi.org/10.1038/nbt.1411) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC2771753/)
   - **Priority: Essential.** The historical foundation for coordinated minimum information checklists, modularity and practitioner consultation. Distinguishes reporting guidelines, syntax and semantics. Explain how a question-driven evidence layer can complement community standard setting, not replace it.
4. **Musen MA, O’Connor MJ, Schultes E, Martínez-Romero M, Hardi J, Graybeal J. (2022). Modeling community standards for metadata as templates makes data FAIR.** *Scientific Data*, 9, 696. [DOI](https://doi.org/10.1038/s41597-022-01815-3) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC9653497/)
   - **Priority: Essential.** CEDAR and FAIRware use machine-actionable metadata templates to author and assess metadata against community-defined standards. Contrast checking adherence to a template with testing whether the template's requirements enable a specific scientific analysis. Cite for declarative metadata and standards tooling.
5. **Batista D, Gonzalez-Beltran A, Sansone SA, Rocca-Serra P. (2022). Machine actionable metadata models.** *Scientific Data*, 9, 592. [DOI](https://doi.org/10.1038/s41597-022-01707-6) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC9525592/)
   - **Priority: Essential.** Composable metadata models and machine-readable reporting requirements. Relevant to candidate information elements, alternative sets and machine-actionable specifications. Do not conflate machine-checkable completeness with scientific sufficiency.
6. **Moher D, Schulz KF, Simera I, Altman DG. (2010). Guidance for Developers of Health Research Reporting Guidelines.** *PLoS Medicine*, 7(2), e1000217. [DOI](https://doi.org/10.1371/journal.pmed.1000217) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC2821895/)
   - **Priority: Essential.** EQUATOR's systematic development process for reporting guidelines: evidence, stakeholder consensus, development, publication and updating. Important precedent for a general methodology and the human scientific review process. Publication reporting guidelines and reusable dataset metadata have related but not identical goals.
7. **Moresis A et al. (2024). A minimal metadata set (MNMS) to repurpose nonclinical in vivo data for biomedical research.** *Lab Animal*, 53, 67–79. [DOI](https://doi.org/10.1038/s41684-024-01335-0) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC10912024/)
   - **Priority: Essential.** A particularly relevant example of defining a cross-subdomain minimum set for data repurposing. Builds on ARRIVE and a multidisciplinary working group. Examine their item-selection criteria, mandatory metadata, completeness and derivable fields; compare to empirically tested alternative sufficient sets.
8. **Dublin Core Metadata Initiative (2008). The Singapore Framework for Dublin Core Application Profiles.** [Specification](https://www.dublincore.org/specifications/dublin-core/singapore-framework/)
   - **Priority: Essential.** Domain-agnostic functional requirements guide application profile development and evaluation. A strong precedent for requirements-first metadata design, especially the distinction between functional requirements, domain models and constraints. Our benchmark-based adequacy tests may operationalize these requirements more quantitatively.

## 2. Scientific questions, formalization and review

9. **Uschold M, Grüninger M. (1996). Ontologies: principles, methods and applications.** *The Knowledge Engineering Review*, 11(2), 93–136. [DOI](https://doi.org/10.1017/S0269888900007797)
   - Foundational ontology engineering: purpose, scoping, definitions, consensus and evaluation. Use to distinguish ontology methodology from reporting requirements and CDM design.
10. **Wiśniewski D, Potoniec J, Ławrynowicz A, Keet CM. (2019). Analysis of Ontology Competency Questions and their formalizations in SPARQL-OWL.** *Journal of Web Semantics*, 59, 100534. [DOI](https://doi.org/10.1016/j.websem.2019.100534)
    - Question patterns and their executable formalizations; relevant to SQP → SQ → SQI, semantic equivalence and evaluation templates. A natural comparator for the distinction between queries over formal representations and scientific analyses of measurements.
11. **Keet CM, Ławrynowicz A. (2016). Test-Driven Development of Ontologies.** In *The Semantic Web: ESWC 2016*, LNCS 9678, 642–657. [DOI](https://doi.org/10.1007/978-3-319-34129-3_39) · [Author manuscript](https://pubs.cs.uct.ac.za/id/eprint/1086/)
    - Executable tests as a driver of ontology engineering. Cite as precedent for requirements expressed as tests, while separating ontology inference tests from benchmark scientific-answer recovery.

## 3. Minimum information standards, reuse and interoperable data models

12. **Brazma A et al. (2001). Minimum information about a microarray experiment (MIAME)—toward standards for microarray data.** *Nature Genetics*, 29, 365–371. [DOI](https://doi.org/10.1038/ng1201-365) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/11726920/)
    - Landmark MIS designed for interpretation and reuse of expression data. Cite for the historical lineage of MIAYBE and multimodal expression metadata.
13. **Lee JA et al. (2008). MIFlowCyt: The minimum information about a flow cytometry experiment.** *Cytometry Part A*. [DOI](https://doi.org/10.1002/cyto.a.20623)
    - Example of technology-specific reporting requirements and broad community vetting. Relevant to single-cell measurements and assay-dependent requirements.
14. **Wilkinson MD et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship.** *Scientific Data*, 3, 160018. [DOI / open article](https://doi.org/10.1038/sdata.2016.18)
    - Foundational motivation for machine-actionable data reuse; FAIR does not prescribe particular fields or establish that a scientifically adequate dataset can be analyzed. Avoid treating FAIRness as equivalent to answerability.
15. **Sansone SA et al. (2019). FAIRsharing as a community approach to standards, repositories and policies.** *Nature Biotechnology*, 37, 358–367. [DOI](https://doi.org/10.1038/s41587-019-0080-8)
    - Use FAIRsharing to discover existing standards and avoid needless duplication. Useful for the independent derivation followed by a standards crosswalk and documented reuse decisions.
16. **Rocca-Serra P et al. (2010). ISA software suite: supporting standards-compliant experimental annotation and enabling curation at the community level.** *Bioinformatics*, 26(18), 2354–2356. [DOI](https://doi.org/10.1093/bioinformatics/btq415)
    - Investigation–Study–Assay model and annotation tooling; useful architecture precedent for multimodal benchmark lineage, run/sample/assay relationships and separate reporting/representation layers.
17. **Wang RW, Strong DM. (1996). Beyond Accuracy: What Data Quality Means to Data Consumers.** *Journal of Management Information Systems*, 12(4). [DOI](https://doi.org/10.1080/07421222.1996.11518099)
    - Task-relative data quality and fitness for use. Useful general theoretical motivation for defining metadata adequacy relative to scientific purpose rather than checklist length.

## 4. Benchmark methodology, information removal and minimality

18. **Morris TP, White IR, Crowther MJ. (2019). Using simulation studies to evaluate statistical methods.** *Statistics in Medicine*. [DOI](https://doi.org/10.1002/sim.8086) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6492164/)
    - **Priority: Essential before M3.** ADEMP (aims, data-generating mechanisms, estimands, methods, performance measures) directly informs synthetic scenario design, known reference answers, multiple seeds, uncertainty and reproducible reporting. Adapt to testing information availability rather than solely comparing methods.
19. **Weber LM et al. (2019). Essential guidelines for computational method benchmarking.** *Genome Biology*, 20, 125. [DOI](https://doi.org/10.1186/s13059-019-1738-8) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6584985/)
    - **Priority: Essential before M3.** Scientific benchmark design, neutrality, representative datasets, reproducibility and appropriate performance criteria. Supports independent reference answers and avoiding circular comparisons.
20. **Covert I, Lundberg S, Lee SI. (2021). Explaining by Removing: A Unified Framework for Model Explanation.** *Journal of Machine Learning Research*, 22(209), 1–90. [Open article](https://jmlr.org/papers/v22/20-1316.html)
    - **Priority: Essential before M4.** Feature removal as a framework for explaining model behavior. Provides conceptual and mathematical tools for masking, conditional removal and redundancy; a model-specific importance score is not proof of a universal reporting requirement. Our intervention unit should be the semantic information element, including proxy and linkage routes.
21. **Guyon I, Elisseeff A. (2003). An Introduction to Variable and Feature Selection.** *Journal of Machine Learning Research*, 3, 1157–1182. [Open article](https://jmlr.org/papers/v3/guyon03a.html)
    - Classical feature selection, subset search, redundant and relevant features. Distinguish predictive variable selection from metadata sufficiency across different objectives and legitimate analysis methods; distinguish inclusion-minimal from globally minimum sets.
22. **Boulesteix AL et al. (2017). Towards evidence-based computational statistics: lessons from clinical research on the role and design of real-data benchmark studies.** *BMC Medical Research Methodology*. [DOI](https://doi.org/10.1186/s12874-017-0417-2)
    - Particularly relevant for V2: prespecified fair comparisons and real-data evaluation. Use to plan experimental generalizability rather than treating synthetic success as real-world validation.

## 5. Direct bioprocessing precedents — read before claiming novelty in the domain

23. **Tacu A, Mellor R, Doogan J, Reed J, Micheletti M, Dikicioglu D. (2026; online November 19, 2025). Need for a shared language and minimum information standards for bioprocess development.** *Nature Biotechnology*, 44, 19–20. [DOI](https://doi.org/10.1038/s41587-025-02929-w)
    - **Priority: Essential.** The VaxHub perspective articulates the need for bioprocess minimum information standards and shared semantics. This is strong direct motivation, not proof that the field has no current standards. Contrast their proposed community framework with our empirical derivation and validation of requirements.
24. **Georgakilas GK et al. (2026). MIFE and MIFD: Minimum information for fermentation experiments and devices.** *GigaScience*, 15, giag038. [DOI](https://doi.org/10.1093/gigascience/giag038) · [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC13184968/)
    - **Priority: Essential.** Directly overlapping industrial biotechnology minimum information models for fermentation experiments and devices, based on consensus workshops and existing standards, with LinkML and FAIR Data Station tooling. Compare scope and field-selection methodology; reuse appropriate terms and design patterns, and document distinctions between microbial/industrial fermentation and mammalian production. Do not claim the first bioprocess MIS.
25. **Amigó T et al. (2026). PREFER: An Ontology for the PREcision FERmentation Community.** *Scientific Data*. [DOI / open article](https://doi.org/10.1038/s41597-026-08099-x)
    - **Priority: High.** A BFO-aligned ontology for microbial precision fermentation; relevant to MCBO and TERROIR interoperability. Check final bibliographic details before manuscript submission (publisher search returned early online version).
26. **ISO 20691:2022. Biotechnology — Requirements for data formatting and description in the life sciences.** [ISO record](https://www.iso.org/obp/ui/#iso:std:iso:20691:ed-1:v1:en)
    - **Priority: High.** Existing cross-domain standards framework for life science data description and formatting; consider it in the related-work and standards-alignment discussion. This is a normative standard rather than a research article; full text may require institutional access.

## 6. How to position the proposed contribution

| Established literature | Proposed extension (to be demonstrated) |
|---|---|
| Competency questions and ontology tests | Reviewed canonical scientific questions and concrete instances with explicit estimands, experimental designs and executable evaluation plans |
| Community reporting guideline development | Independent question-first derivation, structured scientific review and versioned field rationale |
| Metadata templates and FAIRness checks | Test scientific answerability under different information sets, independently of compliance with a pre-existing standard |
| Statistical simulation and computational benchmarks | Shared multimodal synthetic studies with known reference answers, held-out scenarios and explicit limits on inference |
| Feature selection and removal-based explanations | Semantic information ablation across measurement, context and provenance/linkage; test alternative sufficient sets and quantify coverage vs burden |
| Open-source standards governance | Iterative Git-backed scientific adjudication, regression checks and evidence-driven MIS/CDM revisions |

### Proposed study and paper narrative

1. Define and review the scientific questions independently of any existing metadata specification.
2. Construct reference-complete benchmark data and independently specified answers, then establish baseline answerability.
3. Systematically remove or substitute information, including its semantically redundant representations; measure conditional answerability and test alternatives.
4. Derive evidence-supported reporting requirements and distinguish measured data, contextual annotations, and provenance/linkage. Quantify cost/coverage trade-offs, uncertainty and unresolved questions.
5. Map the independently derived requirements to MIAYBE, and test faithful representation and access in TERROIR separately. Avoid circularity by not constraining benchmark design to the existing specifications.
6. Iterate: V1 controlled synthetic proof of methodology; V2 experimental generalizability and expanded question coverage; V3 onward broader independent replication and community refinement. Retain versioned regression cases and independent component release governance.

### Caution on claims of novelty

The components have clear prior art. The strongest candidate contribution is their integration into an empirical, question-driven standards-development methodology, specifically the use of controlled information removal to test scientific adequacy and inform the specification itself. A targeted search is not evidence of absence. Before claiming novelty, conduct a reproducible review of database/ontology engineering, reporting guidelines, fitness-for-use, empirical metadata utility, information sufficiency, feature acquisition and cost-sensitive subset selection; follow forward/backward citations from Rokem, Grüninger & Fox, Taylor, Musen, Batista, Moresis and the recent fermentation papers. Distinguish conditional synthetic findings from empirical validation and a proposed general methodology from demonstrated generalization across domains. Reporting requirements for safety, regulatory compliance, preservation and reproducibility can be justified independently of the selected scientific question population.

**Citation management:** The accompanying DOI list is intended for identifier import into Zotero or another reference manager (resolve the exact author lists and publication details there). The few entries without DOIs are linked above. This bibliography does not bundle article PDFs or claim a systematic review.
