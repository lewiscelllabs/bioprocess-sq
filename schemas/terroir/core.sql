-- TERROIR local scientific pilot. Contract 0.1.0-pilot.
-- Portable relational definitions; canonical names are not source mappings.
CREATE SCHEMA terroir;
CREATE TABLE terroir.contract_version (
    version VARCHAR PRIMARY KEY,
    core_sha256 VARCHAR NOT NULL,
    views_sha256 VARCHAR NOT NULL,
    manifest_sha256 VARCHAR NOT NULL
);

CREATE TABLE terroir.source_artifact (
    artifact_id VARCHAR PRIMARY KEY,
    source_namespace VARCHAR NOT NULL,
    revision VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    access_class VARCHAR NOT NULL CHECK (access_class IN ('analyst-data','analyst-metadata','contract')),
    UNIQUE (source_namespace, revision, sha256)
);
CREATE TABLE terroir.source_record (
    record_id VARCHAR PRIMARY KEY,
    artifact_id VARCHAR NOT NULL REFERENCES terroir.source_artifact(artifact_id),
    locator VARCHAR NOT NULL,
    UNIQUE (artifact_id, locator)
);
CREATE TABLE terroir.study (
    study_id VARCHAR PRIMARY KEY,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    population_ref VARCHAR
);
CREATE TABLE terroir.experimental_unit (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    unit_id VARCHAR NOT NULL,
    unit_kind VARCHAR NOT NULL,
    definition VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, unit_id)
);
CREATE TABLE terroir.unit_group (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    group_id VARCHAR NOT NULL,
    group_kind VARCHAR NOT NULL CHECK (group_kind IN ('family','block','pair','batch','confirmation','other')),
    definition VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, group_id)
);
CREATE TABLE terroir.group_member (
    study_id VARCHAR NOT NULL,
    group_id VARCHAR NOT NULL,
    unit_id VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, group_id, unit_id),
    FOREIGN KEY (study_id, group_id) REFERENCES terroir.unit_group(study_id, group_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id)
);

-- An elapsed clock has a documented origin; an instant clock has UTC epoch
-- as its normalization origin. Original representations are never lost.
CREATE TABLE terroir.clock (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    clock_id VARCHAR NOT NULL,
    scope_unit_id VARCHAR,
    clock_kind VARCHAR NOT NULL CHECK (clock_kind IN ('elapsed','instant')),
    origin_ref VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, clock_id),
    FOREIGN KEY (study_id, scope_unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id)
);
CREATE TABLE terroir.time_point (
    study_id VARCHAR NOT NULL,
    time_id VARCHAR NOT NULL,
    clock_id VARCHAR NOT NULL,
    time_state VARCHAR NOT NULL CHECK (time_state IN ('provided','unknown','unavailable','withheld','not-applicable')),
    original_value VARCHAR,
    original_scale VARCHAR,
    normalized_us BIGINT CHECK (normalized_us BETWEEN -1000000000000000000 AND 1000000000000000000),
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, time_id),
    FOREIGN KEY (study_id, clock_id) REFERENCES terroir.clock(study_id, clock_id),
    CHECK ((time_state = 'provided' AND original_value IS NOT NULL AND original_scale IS NOT NULL) OR
           (time_state <> 'provided' AND original_value IS NULL AND original_scale IS NULL
            AND normalized_us IS NULL))
);
-- A qualified directed offset is target_us = source_us + offset_us; exact microseconds.
-- Only explicit direct alignment is supported in this pilot; no guessed
-- inverse, chained alignment or equivalence of similarly named clocks.
CREATE TABLE terroir.clock_alignment (
    study_id VARCHAR NOT NULL,
    from_clock_id VARCHAR NOT NULL,
    to_clock_id VARCHAR NOT NULL,
    offset_us BIGINT NOT NULL CHECK (offset_us BETWEEN -1000000000000000000 AND 1000000000000000000),
    transform_revision VARCHAR NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, from_clock_id, to_clock_id),
    FOREIGN KEY (study_id, from_clock_id) REFERENCES terroir.clock(study_id, clock_id),
    FOREIGN KEY (study_id, to_clock_id) REFERENCES terroir.clock(study_id, clock_id),
    CHECK (from_clock_id <> to_clock_id)
);
CREATE TABLE terroir.quantity (
    quantity_id VARCHAR NOT NULL,
    revision VARCHAR NOT NULL,
    property VARCHAR NOT NULL,
    basis VARCHAR NOT NULL,
    value_kind VARCHAR NOT NULL CHECK (value_kind IN ('numeric','text')),
    -- Null means no qualified canonical unit, not dimensionless.
    canonical_unit VARCHAR,
    definition_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (quantity_id, revision),
    CHECK (value_kind = 'numeric' OR canonical_unit IS NULL)
);
CREATE TABLE terroir.unit_conversion (
    conversion_id VARCHAR PRIMARY KEY,
    quantity_id VARCHAR NOT NULL,
    quantity_revision VARCHAR NOT NULL,
    source_unit VARCHAR NOT NULL,
    target_unit VARCHAR NOT NULL,
    multiplier DOUBLE PRECISION NOT NULL CHECK (multiplier <> 0),
    offset_value DOUBLE PRECISION NOT NULL,
    transform_revision VARCHAR NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    FOREIGN KEY (quantity_id, quantity_revision) REFERENCES terroir.quantity(quantity_id, revision)
);
CREATE TABLE terroir.method (
    method_id VARCHAR NOT NULL,
    revision VARCHAR NOT NULL,
    procedure_ref VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (method_id, revision)
);
CREATE TABLE terroir.calibration (
    calibration_id VARCHAR PRIMARY KEY,
    method_id VARCHAR NOT NULL,
    method_revision VARCHAR NOT NULL,
    signal_definition_ref VARCHAR NOT NULL,
    gain DOUBLE PRECISION NOT NULL,
    offset_value DOUBLE PRECISION NOT NULL,
    valid_min DOUBLE PRECISION NOT NULL,
    valid_max DOUBLE PRECISION NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    FOREIGN KEY (method_id, method_revision) REFERENCES terroir.method(method_id, revision),
    CHECK (gain <> 0 AND valid_min <= valid_max)
);
CREATE TABLE terroir.sample (
    study_id VARCHAR NOT NULL,
    sample_id VARCHAR NOT NULL,
    unit_id VARCHAR NOT NULL,
    collection_time_id VARCHAR,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, sample_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id),
    FOREIGN KEY (study_id, collection_time_id) REFERENCES terroir.time_point(study_id, time_id)
);
CREATE TABLE terroir.assay (
    study_id VARCHAR NOT NULL,
    assay_id VARCHAR NOT NULL,
    sample_id VARCHAR NOT NULL,
    method_id VARCHAR,
    method_revision VARCHAR,
    signal_source_id VARCHAR REFERENCES terroir.source_record(record_id),
    calibration_id VARCHAR REFERENCES terroir.calibration(calibration_id),
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, assay_id),
    FOREIGN KEY (study_id, sample_id) REFERENCES terroir.sample(study_id, sample_id),
    FOREIGN KEY (method_id, method_revision) REFERENCES terroir.method(method_id, revision),
    CHECK ((method_id IS NULL AND method_revision IS NULL) OR (method_id IS NOT NULL AND method_revision IS NOT NULL)),
    CHECK (calibration_id IS NULL OR (method_id IS NOT NULL AND signal_source_id IS NOT NULL))
);

-- One logical target and quantity per observation. Source-record-only
-- observations preserve unresolved source grain; they do not denote units.
CREATE TABLE terroir.observation (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    observation_id VARCHAR NOT NULL,
    target_kind VARCHAR NOT NULL CHECK (target_kind IN ('unit','sample','assay','source-record-only')),
    unit_id VARCHAR,
    sample_id VARCHAR,
    assay_id VARCHAR,
    quantity_id VARCHAR NOT NULL,
    quantity_revision VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, observation_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id),
    FOREIGN KEY (study_id, sample_id) REFERENCES terroir.sample(study_id, sample_id),
    FOREIGN KEY (study_id, assay_id) REFERENCES terroir.assay(study_id, assay_id),
    FOREIGN KEY (quantity_id, quantity_revision) REFERENCES terroir.quantity(quantity_id, revision),
    CHECK ((target_kind = 'unit' AND unit_id IS NOT NULL AND sample_id IS NULL AND assay_id IS NULL)
        OR (target_kind = 'sample' AND unit_id IS NULL AND sample_id IS NOT NULL AND assay_id IS NULL)
        OR (target_kind = 'assay' AND unit_id IS NULL AND sample_id IS NULL AND assay_id IS NOT NULL)
        OR (target_kind = 'source-record-only' AND unit_id IS NULL AND sample_id IS NULL AND assay_id IS NULL))
);
CREATE TABLE terroir.observation_version (
    study_id VARCHAR NOT NULL,
    observation_id VARCHAR NOT NULL,
    version_id VARCHAR NOT NULL,
    supersedes_version_id VARCHAR,
    value_state VARCHAR NOT NULL CHECK (value_state IN ('provided','unknown','unavailable','withheld','not-applicable','censored')),
    original_value VARCHAR,
    source_lexeme VARCHAR,
    original_numeric DOUBLE PRECISION,
    original_unit VARCHAR,
    canonical_numeric DOUBLE PRECISION,
    canonical_unit VARCHAR,
    conversion_id VARCHAR REFERENCES terroir.unit_conversion(conversion_id),
    censor_qualifier VARCHAR CHECK (censor_qualifier IN ('<','<=','>','>=')),
    censor_limit DOUBLE PRECISION,
    reason VARCHAR,
    acquisition_time_id VARCHAR,
    release_state VARCHAR NOT NULL DEFAULT 'unknown'
        CHECK (release_state IN ('provided','unknown','unavailable','withheld','not-applicable')),
    release_time_id VARCHAR,
    release_reported BOOLEAN NOT NULL DEFAULT FALSE,
    release_source_id VARCHAR REFERENCES terroir.source_record(record_id),
    release_reason VARCHAR,
    method_id VARCHAR,
    method_revision VARCHAR,
    signal_source_id VARCHAR REFERENCES terroir.source_record(record_id),
    calibration_id VARCHAR REFERENCES terroir.calibration(calibration_id),
    record_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, observation_id, version_id),
    FOREIGN KEY (study_id, observation_id) REFERENCES terroir.observation(study_id, observation_id),
    FOREIGN KEY (study_id, acquisition_time_id) REFERENCES terroir.time_point(study_id, time_id),
    FOREIGN KEY (study_id, release_time_id) REFERENCES terroir.time_point(study_id, time_id),
    FOREIGN KEY (method_id, method_revision) REFERENCES terroir.method(method_id, revision),
    CHECK (supersedes_version_id IS NULL OR supersedes_version_id <> version_id),
    CHECK ((method_id IS NULL AND method_revision IS NULL) OR (method_id IS NOT NULL AND method_revision IS NOT NULL)),
    CHECK ((release_reported AND release_source_id IS NOT NULL AND
                ((release_state = 'provided' AND release_time_id IS NOT NULL AND release_reason IS NULL)
             OR (release_state <> 'provided' AND release_time_id IS NULL AND release_reason IS NOT NULL)))
        OR (NOT release_reported AND release_state='unknown' AND release_time_id IS NULL
            AND release_source_id IS NULL AND release_reason IS NULL)),
    CHECK ((canonical_numeric IS NULL AND canonical_unit IS NULL AND conversion_id IS NULL)
        OR (value_state = 'provided' AND canonical_numeric IS NOT NULL AND canonical_unit IS NOT NULL
            AND original_numeric IS NOT NULL AND original_unit IS NOT NULL)),
    CHECK ((value_state = 'provided' AND original_value IS NOT NULL AND censor_limit IS NULL AND censor_qualifier IS NULL)
        OR (value_state = 'censored' AND original_value IS NULL AND original_numeric IS NULL
            AND censor_limit IS NOT NULL AND censor_qualifier IS NOT NULL AND reason IS NOT NULL)
        OR (value_state NOT IN ('provided','censored') AND original_value IS NULL AND original_numeric IS NULL
            AND censor_limit IS NULL AND censor_qualifier IS NULL AND reason IS NOT NULL))
);
CREATE TABLE terroir.derivation (
    study_id VARCHAR NOT NULL,
    derivation_id VARCHAR NOT NULL,
    result_observation_id VARCHAR NOT NULL,
    result_version_id VARCHAR NOT NULL,
    transform_revision VARCHAR NOT NULL,
    applicability_ref VARCHAR NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, derivation_id),
    UNIQUE (study_id, result_observation_id, result_version_id),
    FOREIGN KEY (study_id, result_observation_id, result_version_id)
        REFERENCES terroir.observation_version(study_id, observation_id, version_id)
);
CREATE TABLE terroir.derivation_input (
    study_id VARCHAR NOT NULL,
    derivation_id VARCHAR NOT NULL,
    observation_id VARCHAR NOT NULL,
    version_id VARCHAR NOT NULL,
    input_role VARCHAR NOT NULL,
    PRIMARY KEY (study_id, derivation_id, observation_id, version_id, input_role),
    FOREIGN KEY (study_id, derivation_id) REFERENCES terroir.derivation(study_id, derivation_id),
    FOREIGN KEY (study_id, observation_id, version_id)
        REFERENCES terroir.observation_version(study_id, observation_id, version_id)
);

CREATE TABLE terroir.design (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    design_id VARCHAR NOT NULL,
    design_kind VARCHAR NOT NULL CHECK (design_kind IN ('randomized','observational','other','unknown')),
    assignment_mechanism VARCHAR,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, design_id)
);
CREATE TABLE terroir.factor (
    study_id VARCHAR NOT NULL,
    design_id VARCHAR NOT NULL,
    factor_id VARCHAR NOT NULL,
    definition VARCHAR NOT NULL,
    quantity_id VARCHAR,
    quantity_revision VARCHAR,
    PRIMARY KEY (study_id, design_id, factor_id),
    FOREIGN KEY (study_id, design_id) REFERENCES terroir.design(study_id, design_id),
    FOREIGN KEY (quantity_id, quantity_revision) REFERENCES terroir.quantity(quantity_id, revision),
    CHECK ((quantity_id IS NULL AND quantity_revision IS NULL) OR
           (quantity_id IS NOT NULL AND quantity_revision IS NOT NULL))
);
CREATE TABLE terroir.assignment (
    study_id VARCHAR NOT NULL,
    design_id VARCHAR NOT NULL,
    unit_id VARCHAR NOT NULL,
    factor_id VARCHAR NOT NULL,
    assigned_level VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, design_id, unit_id, factor_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id),
    FOREIGN KEY (study_id, design_id, factor_id) REFERENCES terroir.factor(study_id, design_id, factor_id)
);
CREATE TABLE terroir.exposure (
    study_id VARCHAR NOT NULL,
    exposure_id VARCHAR NOT NULL,
    design_id VARCHAR NOT NULL,
    unit_id VARCHAR NOT NULL,
    factor_id VARCHAR NOT NULL,
    delivered_level VARCHAR NOT NULL,
    time_id VARCHAR,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, exposure_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id),
    FOREIGN KEY (study_id, design_id, factor_id) REFERENCES terroir.factor(study_id, design_id, factor_id),
    FOREIGN KEY (study_id, time_id) REFERENCES terroir.time_point(study_id, time_id)
);
-- Counts at their declared aggregate grain (no fictitious per-unit rows).
CREATE TABLE terroir.stratum_cell (
    study_id VARCHAR NOT NULL,
    cell_id VARCHAR NOT NULL,
    design_id VARCHAR NOT NULL,
    stratum_key VARCHAR NOT NULL,
    arm VARCHAR NOT NULL,
    observed_count BIGINT NOT NULL CHECK (observed_count >= 0),
    outcome_value DOUBLE PRECISION,
    outcome_quantity_id VARCHAR,
    outcome_quantity_revision VARCHAR,
    record_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, cell_id),
    FOREIGN KEY (study_id, design_id) REFERENCES terroir.design(study_id, design_id),
    FOREIGN KEY (outcome_quantity_id, outcome_quantity_revision) REFERENCES terroir.quantity(quantity_id, revision),
    CHECK ((outcome_quantity_id IS NULL AND outcome_quantity_revision IS NULL) OR
           (outcome_quantity_id IS NOT NULL AND outcome_quantity_revision IS NOT NULL))
);
CREATE TABLE terroir.stratum_member (
    study_id VARCHAR NOT NULL,
    cell_id VARCHAR NOT NULL,
    variable_id VARCHAR NOT NULL,
    level_value VARCHAR NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, cell_id, variable_id),
    FOREIGN KEY (study_id, cell_id) REFERENCES terroir.stratum_cell(study_id, cell_id)
);
CREATE TABLE terroir.analysis_contract (
    study_id VARCHAR NOT NULL REFERENCES terroir.study(study_id),
    contract_id VARCHAR NOT NULL,
    revision VARCHAR NOT NULL,
    sqi_ref VARCHAR NOT NULL,
    estimand_ref VARCHAR NOT NULL,
    cutoff_time_id VARCHAR,
    window_ref VARCHAR,
    endpoint_rule_ref VARCHAR,
    split_policy_ref VARCHAR,
    split_group_kind VARCHAR CHECK (split_group_kind IN ('family','block','pair','batch','confirmation','other')),
    design_id VARCHAR,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id),
    FOREIGN KEY (study_id, cutoff_time_id) REFERENCES terroir.time_point(study_id, time_id),
    FOREIGN KEY (study_id, design_id) REFERENCES terroir.design(study_id, design_id)
);
CREATE TABLE terroir.partition_member (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    member_id VARCHAR NOT NULL,
    member_kind VARCHAR NOT NULL CHECK (member_kind IN ('unit','group')),
    unit_id VARCHAR,
    group_id VARCHAR,
    partition_name VARCHAR NOT NULL,
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, member_kind, member_id),
    FOREIGN KEY (study_id, contract_id) REFERENCES terroir.analysis_contract(study_id, contract_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id),
    FOREIGN KEY (study_id, group_id) REFERENCES terroir.unit_group(study_id, group_id),
    CHECK ((member_kind = 'unit' AND unit_id IS NOT NULL AND member_id = unit_id AND group_id IS NULL)
        OR (member_kind = 'group' AND group_id IS NOT NULL AND member_id = group_id AND unit_id IS NULL))
);
-- Explicit analyst-side applicability. No expected reference result is stored.
CREATE TABLE terroir.analysis_observation (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    observation_id VARCHAR NOT NULL,
    version_id VARCHAR NOT NULL,
    usage VARCHAR NOT NULL CHECK (usage IN ('predictor','endpoint','reference-measurement','other')),
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, observation_id, version_id),
    FOREIGN KEY (study_id, contract_id) REFERENCES terroir.analysis_contract(study_id, contract_id),
    FOREIGN KEY (study_id, observation_id, version_id)
        REFERENCES terroir.observation_version(study_id, observation_id, version_id)
);
CREATE TABLE terroir.candidate (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    candidate_id VARCHAR NOT NULL,
    design_id VARCHAR NOT NULL,
    factor_id VARCHAR NOT NULL,
    tested_level VARCHAR NOT NULL,
    record_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, candidate_id),
    FOREIGN KEY (study_id, contract_id) REFERENCES terroir.analysis_contract(study_id, contract_id),
    FOREIGN KEY (study_id, design_id, factor_id) REFERENCES terroir.factor(study_id, design_id, factor_id)
);
CREATE TABLE terroir.criterion (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    criterion_id VARCHAR NOT NULL,
    quantity_id VARCHAR NOT NULL,
    quantity_revision VARCHAR NOT NULL,
    comparator VARCHAR NOT NULL CHECK (comparator IN ('<','<=','=','>=','>')),
    bound DOUBLE PRECISION NOT NULL,
    bound_unit VARCHAR,
    aggregation_rule VARCHAR NOT NULL,
    source_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, criterion_id),
    FOREIGN KEY (study_id, contract_id) REFERENCES terroir.analysis_contract(study_id, contract_id),
    FOREIGN KEY (quantity_id, quantity_revision) REFERENCES terroir.quantity(quantity_id, revision)
);
CREATE TABLE terroir.candidate_replicate (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    candidate_id VARCHAR NOT NULL,
    replicate_id VARCHAR NOT NULL,
    unit_id VARCHAR,
    record_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, candidate_id, replicate_id),
    UNIQUE (study_id, contract_id, candidate_id, unit_id),
    FOREIGN KEY (study_id, contract_id, candidate_id) REFERENCES terroir.candidate(study_id, contract_id, candidate_id),
    FOREIGN KEY (study_id, unit_id) REFERENCES terroir.experimental_unit(study_id, unit_id)
);

-- Independent registry IDs are locked by the loader. Qualification of a
-- pathway and presence of evidence are separate, and not analytical success.
CREATE TABLE terroir.registry_role (
    role_id VARCHAR PRIMARY KEY
);
CREATE TABLE terroir.pathway (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    pathway_id VARCHAR NOT NULL,
    information_target VARCHAR NOT NULL,
    applicability_ref VARCHAR NOT NULL,
    applicability_state VARCHAR NOT NULL CHECK (applicability_state IN ('applicable','not-applicable','unresolved')),
    qualification VARCHAR NOT NULL CHECK (qualification IN ('qualified','proposed','unresolved','rejected')),
    evidence_id VARCHAR NOT NULL REFERENCES terroir.source_record(record_id),
    PRIMARY KEY (study_id, contract_id, pathway_id),
    FOREIGN KEY (study_id, contract_id) REFERENCES terroir.analysis_contract(study_id, contract_id)
);
CREATE TABLE terroir.pathway_requirement (
    study_id VARCHAR NOT NULL,
    contract_id VARCHAR NOT NULL,
    pathway_id VARCHAR NOT NULL,
    role_id VARCHAR NOT NULL REFERENCES terroir.registry_role(role_id),
    requirement_id VARCHAR NOT NULL,
    fulfillment_state VARCHAR NOT NULL CHECK (fulfillment_state IN ('satisfied','unresolved','missing','rejected')),
    evidence_id VARCHAR REFERENCES terroir.source_record(record_id),
    observation_id VARCHAR,
    version_id VARCHAR,
    PRIMARY KEY (study_id, contract_id, pathway_id, requirement_id),
    FOREIGN KEY (study_id, contract_id, pathway_id) REFERENCES terroir.pathway(study_id, contract_id, pathway_id),
    FOREIGN KEY (study_id, observation_id, version_id) REFERENCES terroir.observation_version(study_id, observation_id, version_id),
    CHECK ((observation_id IS NULL AND version_id IS NULL) OR (observation_id IS NOT NULL AND version_id IS NOT NULL)),
    CHECK (fulfillment_state <> 'satisfied' OR evidence_id IS NOT NULL)
);
