-- Public analyst-side query interface, 0.1.0-pilot.
-- Use only after assert_valid; all version identities remain explicit.
CREATE VIEW terroir.v_observed_quantity AS
SELECT o.study_id, o.observation_id, v.version_id, v.supersedes_version_id,
       o.target_kind, COALESCE(o.unit_id, s.unit_id) AS unit_id,
       s.sample_id, o.assay_id, o.quantity_id, o.quantity_revision,
       q.property, q.basis, q.value_kind, q.canonical_unit AS quantity_unit,
       v.value_state, v.original_value, v.source_lexeme, v.original_numeric, v.original_unit,
       v.canonical_numeric, v.canonical_unit, v.conversion_id,
       v.censor_qualifier, v.censor_limit, v.reason,
       s.collection_time_id, v.acquisition_time_id, v.release_state, v.release_time_id, v.release_reported, v.release_source_id, v.release_reason,
       COALESCE(v.method_id, a.method_id) AS method_id,
       COALESCE(v.method_revision, a.method_revision) AS method_revision,
       COALESCE(v.signal_source_id, a.signal_source_id) AS signal_source_id,
       COALESCE(v.calibration_id, a.calibration_id) AS calibration_id, o.source_id, v.record_id
FROM terroir.observation o
JOIN terroir.observation_version v USING (study_id, observation_id)
JOIN terroir.quantity q ON o.quantity_id=q.quantity_id AND o.quantity_revision=q.revision
LEFT JOIN terroir.assay a ON o.study_id=a.study_id AND o.assay_id=a.assay_id
LEFT JOIN terroir.sample s ON o.study_id=s.study_id AND COALESCE(o.sample_id,a.sample_id)=s.sample_id;

-- Candidate only: release state independent; no claim about a particular
-- scientific window, design, endpoint definition, or version choice.
CREATE VIEW terroir.v_retro_observation AS
SELECT * FROM terroir.v_observed_quantity
WHERE value_state='provided' AND unit_id IS NOT NULL AND canonical_numeric IS NOT NULL;

CREATE VIEW terroir.v_time_alignment AS
SELECT t.study_id, t.time_id, t.clock_id AS target_clock_id, t.normalized_us AS aligned_us
FROM terroir.time_point t WHERE t.time_state='provided' AND t.normalized_us IS NOT NULL
UNION ALL
SELECT t.study_id, t.time_id, a.to_clock_id, t.normalized_us+a.offset_us
FROM terroir.time_point t JOIN terroir.clock_alignment a
ON t.study_id=a.study_id AND t.clock_id=a.from_clock_id WHERE t.time_state='provided' AND t.normalized_us IS NOT NULL;

-- The caller must explicitly select exact analyst predictor versions via
-- analysis_observation. Exposes timing-eligible candidates, not a model split,
-- an automatic "latest version", nor an assertion of scientific sufficiency.
CREATE VIEW terroir.v_asof_observation AS
SELECT x.contract_id, v.*, ac.aligned_us AS acquisition_us, rel.aligned_us AS release_us, cut.normalized_us AS cutoff_us
FROM terroir.analysis_observation x
JOIN terroir.analysis_contract c USING (study_id, contract_id)
JOIN terroir.v_observed_quantity v USING (study_id, observation_id, version_id)
JOIN terroir.time_point cut ON c.study_id=cut.study_id AND c.cutoff_time_id=cut.time_id
JOIN terroir.clock cc ON cut.study_id=cc.study_id AND cut.clock_id=cc.clock_id
JOIN terroir.v_time_alignment ac ON v.study_id=ac.study_id AND v.acquisition_time_id=ac.time_id
    AND ac.target_clock_id=cut.clock_id
JOIN terroir.v_time_alignment rel ON v.study_id=rel.study_id AND v.release_time_id=rel.time_id
    AND rel.target_clock_id=cut.clock_id
LEFT JOIN terroir.v_time_alignment col ON v.study_id=col.study_id AND v.collection_time_id=col.time_id
    AND col.target_clock_id=cut.clock_id
WHERE x.usage='predictor' AND v.value_state='provided' AND v.unit_id IS NOT NULL
    AND v.release_state='provided' AND cut.time_state='provided'
    AND (cc.scope_unit_id IS NULL OR cc.scope_unit_id=v.unit_id)
    AND ac.aligned_us <= rel.aligned_us AND rel.aligned_us <= cut.normalized_us
    AND (v.target_kind='unit' OR (col.aligned_us IS NOT NULL AND col.aligned_us<=ac.aligned_us));

CREATE VIEW terroir.v_group_partition AS
SELECT p.study_id,p.contract_id,p.partition_name,p.member_id,p.member_kind,
       COALESCE(p.unit_id,g.unit_id) AS unit_id
FROM terroir.partition_member p LEFT JOIN terroir.group_member g
ON p.study_id=g.study_id AND p.group_id=g.group_id;
CREATE VIEW terroir.v_design_cells AS
SELECT c.*, d.design_kind, d.assignment_mechanism
FROM terroir.stratum_cell c JOIN terroir.design d USING (study_id,design_id);
CREATE VIEW terroir.v_candidate_replicates AS
SELECT r.study_id, r.contract_id, r.candidate_id, r.replicate_id, r.unit_id, r.record_id, c.tested_level,
       v.observation_id, v.version_id, v.quantity_id, v.quantity_revision,
       v.value_state, v.original_numeric, v.original_unit, v.canonical_numeric, v.canonical_unit
FROM terroir.candidate_replicate r JOIN terroir.candidate c USING (study_id,contract_id,candidate_id)
LEFT JOIN (
    SELECT x.contract_id, o.* FROM terroir.analysis_observation x
    JOIN terroir.v_observed_quantity o USING (study_id,observation_id,version_id)
    WHERE x.usage='endpoint'
) v ON r.study_id=v.study_id AND r.contract_id=v.contract_id
  AND ((r.unit_id IS NOT NULL AND r.unit_id=v.unit_id) OR
       (r.unit_id IS NULL AND v.target_kind='source-record-only' AND r.record_id=v.source_id));

-- AND within a route; OR among qualified applicable routes for the same
-- target is an analyst decision. This tests declared evidence only.
CREATE VIEW terroir.v_route_evidence AS
SELECT p.study_id,p.contract_id,p.pathway_id,p.information_target,
       p.applicability_state,p.qualification,
       COUNT(r.requirement_id) AS requirement_count,
       SUM(CASE WHEN r.fulfillment_state='satisfied' THEN 1 ELSE 0 END) AS satisfied_count,
       CASE WHEN p.applicability_state='applicable' AND p.qualification='qualified'
            AND COUNT(r.requirement_id)>0
            AND COUNT(r.requirement_id)=SUM(CASE WHEN r.fulfillment_state='satisfied' THEN 1 ELSE 0 END)
            THEN TRUE ELSE FALSE END AS declared_complete
FROM terroir.pathway p LEFT JOIN terroir.pathway_requirement r USING (study_id,contract_id,pathway_id)
GROUP BY p.study_id,p.contract_id,p.pathway_id,p.information_target,p.applicability_state,p.qualification;
