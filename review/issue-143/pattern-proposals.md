# Proposed scientific question patterns

Both proposals are advisory. The names below identify briefs and carry no catalog IDs. Each covers one reusable analytical structure. Add a pattern and its first SQ only after admission. Assign permanent IDs against the catalog revision used by the implementation PR.

## observed-state-transition

**Gap** GAP-142-0113. **Objective** Characterization of a directly referenced longitudinal event.

**Template** What proportion of `{units}` starting in `{from_state}` first enter `{to_state}` within `{window}` before `{competing_event}`?

| Required slot | Meaning |
| --- | --- |
| `units` | Individually linkable units and eligibility at the starting landmark |
| `from_state` | Prespecified entry-state rule that defines the risk set |
| `to_state` | Prespecified direction and target state |
| `window` | Follow-up window relative to the starting landmark |
| `competing_event` | Recorded biological event that precludes the transition for the defined unit, or an explicit absence of one |

**Analytical distinction and closest alternatives.** SQP-004 could put a transition in its generic criterion. The template would leave the directed risk set, follow-up window and competing event implicit. SQP-003 expresses changing values over time. SQP-012 and SQI-0229 estimate occupancy, which can change through switching, differential survival or growth. SQP-044 and SQ-0099 ask which interventions induce a change. A directed first transition within linked units has the same structure for physiological state entry, phenotype conversion or exit from a defined activation state. The reverse direction defines a separate instantiation. A design using inferred rather than independently observed labels would require separate scrutiny of the reference and identifiability.

**Proposed canonical SQ.** Among initially proliferative CHO cells observed at a prespecified culture-phase landmark, what proportion first enter a low-proliferation state within the observation window before death or a division that ends tracking of that individual?

**Exemplar SQI.** Follow the same eligible cells from the growth-to-production landmark in independent cultures. Record the first supported low-proliferation state, last eligible observation, competing events and unresolved tracking separately. Use replicate runs as the independent unit for uncertainty, with cells nested within runs.

**Expected evidence.** Linked longitudinal identities, an independently justified state label, temporally resolved observations, a defined landmark and observation window, and an event record that distinguishes biological competition from technical loss to follow-up. Estimate cumulative incidence with run-aware uncertainty. Interpret observation gaps as interval censoring where supported and bound or flag the result if informative tracking loss cannot be resolved. Cross-sectional fractions are a contextual comparison.

**Compatibility.** Additive pattern and canonical admission. SQ-0113, SQP-004, SQP-003 and SQP-012 retain their current meanings. SQI-0229 and EVAL-0229 provide the nearest occupancy design at the audit pin. No existing bindings need migration or supersession.

## sequential-stop-policy

**Gap** GAP-142-0173. **Objective** Optimization over sequential stopping policies.

**Template** Which feasible `{stop_or_continue_policies}` maximize `{expected_terminal_outcome}` using `{information_available_at_decision}` at `{decision_opportunities}` subject to `{constraints}`?

| Required slot | Meaning |
| --- | --- |
| `stop_or_continue_policies` | Candidate rules mapping eligible histories to stop or continue |
| `expected_terminal_outcome` | Prespecified endpoint and expectation over the target deployment population |
| `information_available_at_decision` | History that can be used, including measurement release times |
| `decision_opportunities` | Ordered eligible decision landmarks, including the terminal deadline |
| `constraints` | Feasible actions, terminal quality criteria and required handling of violations |

**Analytical distinction and closest alternatives.** SQP-020 and SQP-050 can take a policy as a decision binding but leave the ordered stop/wait commitments and information restrictions implicit. SQ-0173 ranks candidate harvest times, and SQ-0171 optimizes one action from the current state. SQP-021 selects a measurement using an information criterion. SQP-033 and SQ-0128 concern outcomes under a specified policy. The reusable structure is constrained stopping under information acquired over time. Other candidate uses include stopping an upstream production phase or ending a purification collection when additional waiting trades yield against quality.

**Proposed canonical SQ.** Which feasible stop-or-wait harvest rule maximizes expected recovered product mass in the intended cultivation population subject to specified harvest quality constraints?

**Exemplar SQI.** Compare a prespecified harvest policy that revisits the stop/wait decision at eligible landmarks with the incumbent fixed-day rule and a prespecified single-decision rule. At each opportunity admit only measurements released by that time. Compare expected recovered mass and compliance with a common quality requirement in independent production runs.

**Expected evidence.** Decision timestamps, input release times, policy assignment and adherence, otherwise comparable run eligibility, and terminal mass and quality measured under the policy actually followed. Prefer prospective policy assignment with independent confirmation. Retrospective evaluation requires defensible identification and support for each evaluated decision in the relevant histories. Document missing counterfactual outcomes, policy violations, uncertainty and the latest allowable harvest. Freeze the rule and quality criterion before confirmation.

**Compatibility.** Additive pattern and canonical admission. SQ-0173/SQI-0173/EVAL-0173 retain the candidate-time design, and SQ-0171/SQI-0171/EVAL-0171 retain the single-action design. SQP-020, SQP-050 and other existing patterns need no slot edits or ID migration.
