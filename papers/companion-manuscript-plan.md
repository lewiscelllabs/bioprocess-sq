# Companion manuscript review

[Manuscript](companion-manuscript.md) · [Supplement](companion-supplement.md) · [Evidence inventory](companion-evidence.tsv) · [Issue #99](https://github.com/lewiscelllabs/bioprocess-sq/issues/99)

## Evidence and release gates

The [scientific acceptance record](https://github.com/lewiscelllabs/bioprocess-sq/issues/257#issuecomment-7779809178) applies to the historical V1 analysis. The December 16 refinement and accepted reporting and CDM work support the conditional specification and preservation results. The selected-case extension documents 14 matches and 11 abstentions. These are separate decisions from institutional permission to publish.

The [integrated evidence](https://github.com/lewiscelllabs/bioprocess-sq/blob/242803eef1531a1204c9c63f08ef0c9532c262a4/docs/scientific-reuse-handoff.md) from [#287](https://github.com/lewiscelllabs/bioprocess-sq/issues/287) is accepted for **manuscript synthesis only**. It preserves the original budget curves and adds the overlap analysis in Supplement S5.

### Reconciliation with the scientific handoff

The [handoff on #99](https://github.com/lewiscelllabs/bioprocess-sq/issues/99#issuecomment-7808468541) cited `b540e99815a44c6885166140a16a30e9df4775ea`. The maintainer authorized `242803eef1531a1204c9c63f08ef0c9532c262a4` for this manuscript. The subsequent [test correction](https://github.com/lewiscelllabs/bioprocess-sq/commit/bbddc7f57c35f532a2df845453a56bd6a22a9ac5) changed only the corpus disclosure and browser tests. The handoff document, assessment JSON and generating script have identical SHA-256 digests at all three revisions, as listed for the manuscript pin in the inventory. Local replay at the authorized and corrected revisions gave the same counts. These checks establish scientific continuity only. Acceptance of the integrated implementation, hosted deployment and any distribution remain separate decisions.

## Manuscript structure

| Review question | Evidence to inspect |
| --- | --- |
| Does each conclusion follow from its evidence class? | The abstract and methods separate model capacity, tested preservation, projected coverage, synthetic recovery and experimental adequacy. |
| Can the analytical examples be reconciled? | Review the frozen catalog and Tables S1–S3. The 25 historical executions and the 25 MIAYBE attempts use the same identities. The four matched biological identities overlap the 14 analytical matches. |
| What changed after reporting and CDM feedback? | Compare the [conditional requirements](../docs/miaybe-provisional-specification.md) and [original CDM assessment](../docs/terroir-final-assessment.md) with the [source layouts](../docs/miaybe-demonstrator.md) and [portfolio](../docs/miaybe-portfolio.md). One initial biological pair and 12 later pairs refer to different stages. |
| What is still conceptual? | Review six curated compositions separately from the 78/89 expressibility statistic. The future agent and apprenticeship discussion describes hypotheses. No additional experiments or formal adjudication are conditions of this V1 paper. |

## Figures and captions

Use the commands in [Supplement S6](companion-supplement.md#s6-reproduction). Confirm that the ranked count and support plots measure candidate associations and that the coverage figure retains both historical unestimated panels. Check the elbow markers against the uniform-weight knee record. Distinguish the defined eleven-role set from a free eleven-role search. The two supplementary figures display historical inputs only.

Follow S6 to obtain the manuscript evidence commit, then run `python papers/check_companion.py` in a full-history clone to verify accepted pins, citations, probe counts, instance outcomes and overlapping identities. The checker verifies links to frozen records and the citation sequence. Scientific reading still requires the source locators and scope notes in the [evidence matrix](../docs/literature/companion-review/evidence.md).

## Institutional clearance and submission preparation

These actions remain separate from scientific synthesis. No clearance, authorship, license, submission, deployment or external distribution is implied by review of this branch.

- **Rights and permissions.** Resolve [#14](https://github.com/lewiscelllabs/bioprocess-sq/issues/14) with the appropriate institutional office. Confirm ownership, permitted reuse, third-party attribution, copyright notices and terms separately for text, figures, software, catalog and synthetic materials. Keep controlled scoring resources, source crosswalks, private inputs and operator outputs outside any release.
- **Author review.** The PI and contributors should confirm the target venue and article type, word and figure limits, author list and order, affiliations, corresponding author, contribution statements, acknowledgments, funding, competing interests and final approval. These declarations remain unassigned. Check venue requirements for AI disclosure against Table S4 and the actual approved provenance records.
- **Availability and publication.** Confirm the allowed distribution inventory, persistent identifiers, approved access language, archival versions, fees and any preprint or repository policy. The separate dataset effort [#245](https://github.com/lewiscelllabs/bioprocess-sq/issues/245) needs rights clearance and explicit authorization. Obtain authorization before submission, upload, deployment or release.
- **Future research.** [#174](https://github.com/lewiscelllabs/bioprocess-sq/issues/174) concerns priority auditing, [#292](https://github.com/lewiscelllabs/bioprocess-sq/issues/292) pattern and admissibility gaps and [#288](https://github.com/lewiscelllabs/bioprocess-sq/issues/288) adoption and interface discovery. [#125](https://github.com/lewiscelllabs/bioprocess-sq/issues/125) concerns a possible longitudinal apprenticeship feasibility study of expert time, artifact quality and independent transfer. Consult UGA HRPP and obtain the documented determination and any required consent before recruitment, assessment or data collection. Keep employment, voluntary participation, privacy and authorship decisions separate.
