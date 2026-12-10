# SQI and evaluation pilot

This standalone preview uses a small set of illustrative draft records to test
one instance form with composable design sections. The host identifier and
lineage are separate. Yeast and bacterial examples have pilot-only IDs. The
manifest pins the source catalog SHA, format version, and case IDs.

From the repository root, run `python -m http.server 8000 --directory explorer`
and open `http://localhost:8000/pilot/`. The separate SQI/EVAL pilot preview workflow produces an
`sqi-eval-pilot-preview` artifact for pilot pull requests. Extract it and serve its parent directory
over HTTP to open its `/pilot/` path.

Each example opens the applicable sections. Enable more sections to try a
combined design. Use Save and Reopen to keep a draft in your browser, or
Download JSON to inspect its normalized values. The evaluation pane shows
the source example. It retains its source identifier when the inquiry is edited.
Pilot draft exports are versioned working records for inspection.

The Pareto example uses five synthetic candidates. It applies its feasibility
threshold, keeps equal nondominated candidates, and compares unordered exact
membership against an independent, manually tabulated reference. The
measurement list explains what the evaluation uses. It is an illustrative
input trace for #55 and #99.

When merged, the existing Pages workflow packages the standalone directory at
`/pilot/` alongside the regular explorer. Its anchor, scripts, draft storage key
and source manifest are independent of catalog and Scientific Review application
state. Remove the packaging step from the Pages build and redeploy to retire
the public route.

## Scientific question form and field guide

Choose **Scientific question (SQ)** to draft the reusable research intent,
domain tags and optional context. Capture a short rationale, related SQ IDs,
and reference links. Record an experimental-unit type or constraint only
when it applies across instances. Linked patterns show their slot names
as guidance for the SQI. Earlier saved drafts keep their original notes in
a separate disclosure and carry them through export. The objective,
domain, and optional pattern choices use the same pinned catalog as the
worked examples. Link one or more shared patterns with the same objective.
Choosing a pattern suggests an objective when blank. Draft a new template
with named slots, a second canonical example, and the gap it addresses.
The pilot exports the full draft or opens the public SQ issue form with
prefilled values after the contributor confirms permission. GitHub still
asks the contributor to review and submit the proposal.
**Open question instance** switches to the linked example without carrying
canonical edits into that instance. SQ and SQI drafts export separately.

The field guide follows the active form and its enabled sections. For
example, **Window start** appears when **Observation window** is enabled.

## Candidate information requirements

The four pinned catalog examples have a review trace in the evaluation pane
and a typed record in `manifest.json`. Each differentiates measurements or
derived values, study context, and provenance/linkage. The intervention
lists two candidate linkage paths to test. Reference data for scoring are
described separately. The records are candidate requirements for later
sufficiency and representational testing.
