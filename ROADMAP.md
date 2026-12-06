# Scientific development roadmap

This roadmap describes planned scientific release cycles for the Bioprocess SQ project and its evidence-driven contributions to MIAYBE (minimum information specification) and TERROIR (the common data model for the ARBOR warehouse). GitHub [milestones](https://github.com/lewiscelllabs/bioprocess-sq/milestones) and issues remain the authoritative execution plan. This document is strategic, not a duplicate task tracker. Future cycles are provisional and should be refined in light of evidence and maintainer/community review.

## V1 — Establish the methodology under controlled synthetic conditions

| Milestone | Scientific and engineering purpose |
| --- | --- |
| M1 | Establish catalog, reviewable explorers and supporting infrastructure. |
| M2 | Expand scientifically meaningful SQ/SQI coverage and establish human scientific review. |
| M3 / M3.1 | Design, generate, qualify and evaluate a multimodal synthetic benchmark corpus with controlled ground truth. Published experimental findings may inform biological assumptions and calibration; acquisition and curation of real experimental benchmark datasets are deferred to V2. |
| M4 | Derive independent candidate information elements, test alternative sufficient sets and minimality through ablation, propose evidence-based MIAYBE reporting requirements and assess TERROIR representational adequacy using synthetic benchmarks. |

**Intended outcome:** A reproducible proof of methodology, a frozen catalog and synthetic benchmark suite, conditional sufficiency and coverage evidence, and review-ready initial MIAYBE and TERROIR recommendations. Synthetic results do not establish experimental or real-world validity, universal sufficiency, community approval, or complete scientific coverage. Official specification and CDM releases require their respective maintainers' approval.

## V2 — Expand coverage and assess experimental generalizability

| Milestone | Scientific and engineering purpose |
| --- | --- |
| V2M1 | Refine infrastructure based on V1 experience and new review and data needs. |
| V2M2 | Expand scientific questions and concrete scenarios, prioritizing V1 gaps and community contributions. |
| V2M3 | Expand synthetic benchmarks; acquire and curate representative authorized experimental datasets ([#31](https://github.com/lewiscelllabs/bioprocess-sq/issues/31)), qualify their suitability and evaluate against independent reference evidence where available. Preserve raw context and limitations; do not select only V1-conforming datasets. |
| V2M4 | Reassess information sufficiency and TERROIR adequacy on the expanded evidence, evaluate generalizability, and propose revised specifications with regression and migration evidence. |

**Intended outcome:** Evidence about where the V1 conclusions generalize or fail in practice; experimental validation only for the scopes actually tested; review-ready revisions and migration guidance.

## V3 and beyond — Continuing scientific and community validation

Repeat the cycle using V3M1–V3M4, and analogous names for later versions: infrastructure refinement, question expansion, benchmark expansion and validation, then evidence-driven revision of MIAYBE and TERROIR. Prioritize independent replication, diverse experimental contexts and community contributions, guided by results from preceding cycles. Do not commit to particular future scientific claims or release dates before the evidence exists.

## Cross-cycle principles and release practice

- The recurring scientific-question-driven workflow is a methodological contribution of the companion paper: independently define what scientists seek to learn, establish answerability, test information sufficiency and burden, then derive reporting and representational requirements. MIAYBE describes what to report; TERROIR describes how the ARBOR warehouse represents and exposes information.
- Preserve independent derivation before comparison with MIAYBE or TERROIR to avoid circular validation. Separate experimental measurements, contextual annotation and provenance/linkage.
- Freeze and version evidence; regression-test prior questions and benchmark cases alongside newly admitted cases. Report coverage, unresolved gaps, uncertainty and reporting burden. Document intentional changes to previous support and migration/compatibility implications.
- Distinguish structural validation, synthetic evaluation, human scientific approval and experimental validation. Qualification and approval remain scope- and evidence-specific.
- Use the [catalog review and release guide](docs/catalog-review.md) for actual releases. Create Git tags and GitHub releases only when reviewed deliverables and authorizations are ready. Release notes should link exact versions or commits of the catalog, benchmark corpus, evaluation/ablation evidence, MIAYBE and TERROIR (or proposed revisions where official releases are not available). Component versions remain independently governed; V1/V2/V3 here identify scientific development cycles, not forced synchronized component version numbers.
- Follow [AGENTS.md](AGENTS.md) for milestone sequencing. Add intermediate milestones (e.g., M3.1 or V2M3.1) when major dependencies require them. Do not create a separate execution tracker or speculative future release tags.
