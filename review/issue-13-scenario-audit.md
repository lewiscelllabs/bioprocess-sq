# Issue #13 scenario expansion v0.2

Baseline for this batch is PR #141 at `1cf80aea0b187b60f931b65c6de67a3a3d62c386`. Every baseline parent and its linked instances are indexed below against the existing coverage plan. This ledger records which cases received concrete design and which retain advisory coverage dispositions.

The new cases prioritize upstream RCA, media design, forecasting and cross-modal scenarios. The literature pilot informed SQ-0092 and SQ-0110. All new plans are protocol-only. One agent authored and critiqued the proposals. Human scientific review is pending.

## Candidate designs

| Parent | New SQI | Proposed scenario | Critic check for independent evidence |
| --- | --- | --- | --- |
| SQ-0092 | SQI-0225 | feeding intervention and cell-cycle fraction | Hold entire inoculation blocks together. |
| SQ-0110 | SQI-0226 | concurrent titer between sporadic reference draws | Hold out whole production runs and hide reserved assay values until scoring. |
| SQ-0137 | SQI-0227 | incremental molecular time series for perfusion VCD forecasts | Hold out whole campaigns and fix available inputs before scoring. |
| SQ-0080 | SQI-0228 | host proteomics and aggregate burden | Reserve whole campaigns to check directional replication. |
| SQ-0113 | SQI-0229 | single-cell state composition during a culture transition | Hold out whole runs including all cells and time points. |
| SQ-0100 | SQI-0230 | time-dependent flux explanation of lactate reversal | Reserve independent runs for confirmation of predicted exchange trajectories. |
| SQ-0142 | SQI-0231 | differentiate apparent glucose depletion from inline spectral interference | Reserve entire runs, with adjudication separate from predictor review. |
| SQ-0143 | SQI-0232 | partial delivery during a planned feed event | Keep matched sets and preparation lots in one partition. |
| SQ-0146 | SQI-0233 | diagnose harvest aggregation using preharvest extracellular and process observations | Separate whole campaigns and preserve matched sets. |
| SQ-0151 | SQI-0234 | causal evidence for early bioreactor growth lag | Use independent runs for confirmation and blind the ranker to adjudication. |
| SQ-0163 | SQI-0235 | formulation selection across clone and scale contexts | Reserve entire preparation blocks in each represented context. |
| SQ-0164 | SQI-0236 | formulation tolerance to correlated preparation deviations | Keep all runs from each preparation block together. |
| SQ-0129 | SQI-0237 | charge-variant forecast under assay latency | Hold out full manufacturing campaigns. |
| SQ-0126 | SQI-0238 | short-horizon lactate forecast across feed transitions | Group all forecast origins within each run and hold out campaigns. |
| SQ-0183 | SQI-0239 | sampling allocation under delayed assays | Hold out entire campaigns, keeping all schedule emulations of a run together. |

The [sibling checker output](issue-13-sibling-findings.json) lists 17 candidate-to-existing pairs. All 17 were flagged as insufficient comparisons because the binding keys differ. There are no within-batch sibling pairs. The scientific rationale for keeping the flagged candidates follows.

| Candidate | Existing sibling(s) | Reason to retain pending review |
| --- | --- | --- |
| SQI-0225 | SQI-0099 | Run-level cell-cycle composition replaces harvest titer as the treatment endpoint. |
| SQI-0226 | SQI-0117 | Irregular reference draws and time-local eligibility change what can be estimated from the snapshot setting. |
| SQI-0227 | SQI-0141 | Serial metabolites in perfusion inform future VCD at a different cutoff and endpoint from the RNA/titer case. |
| SQI-0228 | SQI-0088 | The aggregate-fraction endpoint and production-stage host abundance shift the product-quality association. |
| SQI-0229 | SQI-0120 | The transition tests phase-dependent capture and labeling bias across repeated estimates. |
| SQI-0230 | SQI-0107 | The dynamic model tests identifiability through a transition, which a comparison of two conditions cannot resolve. |
| SQI-0231 | SQI-0144, SQI-0218 | Independent glucose assays address matrix interference rather than probe calibration evidence. |
| SQI-0232 | SQI-0145 | Partial delivery requires independent mass evidence within a recorded event, even when the command log reports success. |
| SQI-0233 | SQI-0147 | Aggregation introduces a distinct CQA and tests time-aligned extracellular and process trajectories. |
| SQI-0234 | SQI-0152, SQI-0219 | Early growth lag requires seed-train and independent cell-count evidence, with a different competing explanation and time window. |
| SQI-0235 | SQI-0164 | Clone-by-scale coverage introduces target-population weights and unsupported combinations. |
| SQI-0236 | SQI-0165 | Correlated preparation variation changes the joint distribution used to evaluate performance sensitivity. |
| SQI-0237 | SQI-0009 | Charge-variant forecasts are evaluated against assay latency and campaign transfer separately. |
| SQI-0238 | SQI-0008 | The forecast origin is anchored to a process transition with potentially changing lactate direction. |
| SQI-0239 | SQI-0183 | Unequal allocation across perfusion stages and assay delays change schedule feasibility at the same sample budget. |

## Baseline SQ and SQI ledger

| SQ | Existing SQIs | Pattern | Priority | Advisory disposition | Remaining coverage axis |
| --- | --- | --- | --- | --- | --- |
| SQ-0001 | SQI-0001 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0002 | SQI-0015 | SQP-002 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0003 | SQI-0016 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0004 | SQI-0017 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0005 | SQI-0018 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0006 | SQI-0019 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0007 | SQI-0020 | SQP-024 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0008 | SQI-0003 | SQP-001 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0009 | SQI-0021 | SQP-002 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0010 | SQI-0022 | SQP-002 | deferred | single-provisionally-adequate | sampling and boundary cases |
| SQ-0011 | SQI-0023 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0012 | SQI-0024 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0013 | SQI-0025 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0014 | SQI-0002 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0015 | SQI-0026 | SQP-002 | medium | candidate-needed | culture mode and mass balance |
| SQ-0016 | SQI-0027 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0017 | SQI-0028 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0018 | SQI-0029 | SQP-001 | medium | candidate-needed | culture mode and mass balance |
| SQ-0019 | SQI-0030 | SQP-003 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0020 | SQI-0031 | SQP-023 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0021 | SQI-0032 | SQP-024 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0022 | SQI-0033 | SQP-003 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0023 | SQI-0034 | SQP-001 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0024 | SQI-0035 | SQP-003 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0025 | SQI-0036 | SQP-001 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0026 | SQI-0037 | SQP-004 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0027 | SQI-0038 | SQP-024 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0028 | SQI-0039 | SQP-004 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0029 | SQI-0040 | SQP-001 | deferred | single-provisionally-adequate | measurement and acceptance |
| SQ-0030 | SQI-0041 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0031 | SQI-0042 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0032 | SQI-0043 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0033 | SQI-0044 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0034 | SQI-0045 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0035 | SQI-0046 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0036 | SQI-0047 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0037 | SQI-0048 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0038 | SQI-0049 | SQP-043 | medium | candidate-needed | comparison and matching |
| SQ-0039 | SQI-0050 | SQP-043 | medium | candidate-needed | comparison and matching |
| SQ-0040 | SQI-0051 | SQP-043 | medium | candidate-needed | comparison and matching |
| SQ-0041 | SQI-0005 | SQP-006 | medium | candidate-needed | comparison and matching |
| SQ-0042 | SQI-0052 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0043 | SQI-0053 | SQP-006 | medium | candidate-needed | comparison and matching |
| SQ-0044 | SQI-0054 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0045 | SQI-0055 | SQP-005 | medium | candidate-needed | comparison and matching |
| SQ-0046 | SQI-0056 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0047 | SQI-0057 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0048 | SQI-0058 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0049 | SQI-0059 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0050 | SQI-0060 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0051 | SQI-0061 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0052 | SQI-0062 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0053 | SQI-0063 | SQP-007 | medium | candidate-needed | biological and seed-train context |
| SQ-0054 | SQI-0064 | SQP-008 | high | candidate-needed | exposure design |
| SQ-0055 | SQI-0065 | SQP-041 | high | candidate-needed | exposure design |
| SQ-0056 | SQI-0006 | SQP-009 | high | candidate-needed | exposure design |
| SQ-0057 | SQI-0007 | SQP-007 | high | candidate-needed | exposure design |
| SQ-0058 | SQI-0066 | SQP-007 | high | candidate-needed | exposure design |
| SQ-0059 | SQI-0067 | SQP-007 | high | candidate-needed | exposure design |
| SQ-0060 | SQI-0068 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0061 | SQI-0069 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0062 | SQI-0070 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0063 | SQI-0071 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0064 | SQI-0072 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0065 | SQI-0073 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0066 | SQI-0074 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0067 | SQI-0075 | SQP-007 | medium | candidate-needed | material provenance |
| SQ-0068 | SQI-0076 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0069 | SQI-0077 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0070 | SQI-0078 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0071 | SQI-0079 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0072 | SQI-0080 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0073 | SQI-0081 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0074 | SQI-0082 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0075 | SQI-0083 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0076 | SQI-0084 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0077 | SQI-0085 | SQP-007 | medium | candidate-needed | timing and process context |
| SQ-0078 | SQI-0086 | SQP-007 | medium | candidate-needed | independent context |
| SQ-0079 | SQI-0087 | SQP-007 | medium | candidate-needed | independent context |
| SQ-0080 | SQI-0088 | SQP-007 | medium | concrete candidate in this batch | independent context |
| SQ-0081 | SQI-0089 | SQP-026 | medium | candidate-needed | independent context |
| SQ-0082 | SQI-0090 | SQP-008 | medium | candidate-needed | independent context |
| SQ-0083 | SQI-0091 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0084 | SQI-0092 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0085 | SQI-0004 | SQP-044 | high | candidate-needed | intervention and comparator |
| SQ-0086 | SQI-0093 | SQP-045 | high | candidate-needed | intervention and comparator |
| SQ-0087 | SQI-0094 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0088 | SQI-0095 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0089 | SQI-0096 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0090 | SQI-0097 | SQP-010 | high | candidate-needed | intervention and comparator |
| SQ-0091 | SQI-0098 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0092 | SQI-0099 | SQP-010 | medium | concrete candidate in this batch | causal evidence |
| SQ-0093 | SQI-0100 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0094 | SQI-0101 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0095 | SQI-0102 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0096 | SQI-0103 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0097 | SQI-0104 | SQP-030 | medium | candidate-needed | causal evidence |
| SQ-0098 | SQI-0105 | SQP-029 | medium | candidate-needed | causal evidence |
| SQ-0099 | SQI-0106 | SQP-044 | medium | candidate-needed | causal evidence |
| SQ-0100 | SQI-0107 | SQP-011 | medium | concrete candidate in this batch | causal evidence |
| SQ-0101 | SQI-0108 | SQP-011 | medium | candidate-needed | causal evidence |
| SQ-0102 | SQI-0109 | SQP-011 | medium | candidate-needed | causal evidence |
| SQ-0103 | SQI-0110 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0104 | SQI-0111 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0105 | SQI-0112 | SQP-010 | medium | candidate-needed | causal evidence |
| SQ-0106 | SQI-0113 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0107 | SQI-0114 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0108 | SQI-0115 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0109 | SQI-0116 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0110 | SQI-0117 | SQP-012 | medium | concrete candidate in this batch | input availability |
| SQ-0111 | SQI-0118 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0112 | SQI-0119 | SQP-012 | medium | candidate-needed | input availability |
| SQ-0113 | SQI-0120 | SQP-012 | medium | concrete candidate in this batch | input availability |
| SQ-0114 | SQI-0121 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0115 | SQI-0122 | SQP-031 | medium | candidate-needed | deployment split |
| SQ-0116 | SQI-0123 | SQP-031 | medium | candidate-needed | deployment split |
| SQ-0117 | SQI-0124 | SQP-031 | medium | candidate-needed | deployment split |
| SQ-0118 | SQI-0125 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0119 | SQI-0126 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0120 | SQI-0127 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0121 | SQI-0128 | SQP-031 | medium | candidate-needed | deployment split |
| SQ-0122 | SQI-0129 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0123 | SQI-0130 | SQP-013 | medium | candidate-needed | deployment split |
| SQ-0124 | SQI-0013, SQI-0215, SQI-0216 | SQP-014 | high | tranche-proposed | forecast availability |
| SQ-0125 | SQI-0131 | SQP-014 | high | candidate-needed | forecast origin and horizon |
| SQ-0126 | SQI-0008 | SQP-014 | high | concrete candidate in this batch | forecast origin and horizon |
| SQ-0127 | SQI-0132 | SQP-014 | high | candidate-needed | forecast origin and horizon |
| SQ-0128 | SQI-0133 | SQP-014 | high | candidate-needed | forecast origin and horizon |
| SQ-0129 | SQI-0009 | SQP-014 | high | concrete candidate in this batch | forecast origin and horizon |
| SQ-0130 | SQI-0134, SQI-0217 | SQP-015 | high | tranche-proposed | event observation |
| SQ-0131 | SQI-0135 | SQP-015 | high | candidate-needed | event observation |
| SQ-0132 | SQI-0136 | SQP-015 | high | candidate-needed | event observation |
| SQ-0133 | SQI-0137 | SQP-015 | high | candidate-needed | event observation |
| SQ-0134 | SQI-0138 | SQP-016 | high | candidate-needed | forecast deployment |
| SQ-0135 | SQI-0139 | SQP-016 | high | candidate-needed | forecast deployment |
| SQ-0136 | SQI-0140 | SQP-033 | high | candidate-needed | forecast deployment |
| SQ-0137 | SQI-0141 | SQP-032 | high | concrete candidate in this batch | forecast deployment |
| SQ-0139 | SQI-0014 | SQP-017 | high | candidate-needed | evidence and matched reference |
| SQ-0140 | SQI-0142 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0141 | SQI-0143 | SQP-034 | high | candidate-needed | evidence and matched reference |
| SQ-0142 | SQI-0144, SQI-0218 | SQP-035 | high | concrete candidate in this batch | evidence and matched reference |
| SQ-0143 | SQI-0145 | SQP-018 | high | concrete candidate in this batch | evidence and matched reference |
| SQ-0144 | SQI-0146 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0145 | SQI-0010 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0146 | SQI-0147 | SQP-018 | high | concrete candidate in this batch | evidence and matched reference |
| SQ-0147 | SQI-0148 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0148 | SQI-0149 | SQP-035 | high | candidate-needed | evidence and matched reference |
| SQ-0149 | SQI-0150 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0150 | SQI-0151 | SQP-042 | high | candidate-needed | evidence and matched reference |
| SQ-0151 | SQI-0152, SQI-0219 | SQP-019 | high | concrete candidate in this batch | evidence standard |
| SQ-0152 | SQI-0153 | SQP-036 | high | candidate-needed | evidence and matched reference |
| SQ-0153 | SQI-0154 | SQP-037 | high | candidate-needed | evidence and matched reference |
| SQ-0154 | SQI-0155 | SQP-018 | high | candidate-needed | evidence and matched reference |
| SQ-0155 | SQI-0156 | SQP-025 | high | candidate-needed | evidence and matched reference |
| SQ-0156 | SQI-0157 | SQP-046 | high | candidate-needed | evidence and matched reference |
| SQ-0157 | SQI-0158 | SQP-020 | high | candidate-needed | constraint regime |
| SQ-0158 | SQI-0159 | SQP-020 | high | candidate-needed | constraint regime |
| SQ-0159 | SQI-0160, SQI-0220 | SQP-020 | high | tranche-proposed | feasible set |
| SQ-0160 | SQI-0161 | SQP-020 | high | candidate-needed | constraint regime |
| SQ-0161 | SQI-0162, SQI-0221 | SQP-020 | high | tranche-proposed | constraint regime |
| SQ-0162 | SQI-0163 | SQP-020 | high | candidate-needed | constraint regime |
| SQ-0163 | SQI-0164 | SQP-020 | high | concrete candidate in this batch | constraint regime |
| SQ-0164 | SQI-0165 | SQP-020 | high | concrete candidate in this batch | constraint regime |
| SQ-0165 | SQI-0166 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0166 | SQI-0011 | SQP-039 | medium | candidate-needed | feasible set and endpoint |
| SQ-0167 | SQI-0167 | SQP-039 | medium | candidate-needed | feasible set and endpoint |
| SQ-0168 | SQI-0168 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0169 | SQI-0169 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0170 | SQI-0170 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0171 | SQI-0171 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0172 | SQI-0172 | SQP-039 | medium | candidate-needed | feasible set and endpoint |
| SQ-0173 | SQI-0173 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0174 | SQI-0174 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0175 | SQI-0175 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0176 | SQI-0176 | SQP-038 | medium | candidate-needed | feasible set and endpoint |
| SQ-0177 | SQI-0177 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0178 | SQI-0178 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0179 | SQI-0179 | SQP-020 | medium | candidate-needed | feasible set and endpoint |
| SQ-0180 | SQI-0180 | SQP-021 | medium | candidate-needed | design and evidence |
| SQ-0181 | SQI-0181 | SQP-021 | medium | candidate-needed | design and evidence |
| SQ-0182 | SQI-0182 | SQP-021 | medium | candidate-needed | design and evidence |
| SQ-0183 | SQI-0183 | SQP-021 | medium | concrete candidate in this batch | design and evidence |
| SQ-0184 | SQI-0184 | SQP-027 | medium | candidate-needed | design and evidence |
| SQ-0185 | SQI-0185 | SQP-047 | medium | candidate-needed | transport context |
| SQ-0186 | SQI-0186, SQI-0222 | SQP-022 | medium | tranche-proposed | transport context |
| SQ-0187 | SQI-0187 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0188 | SQI-0012 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0189 | SQI-0188 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0190 | SQI-0189 | SQP-040 | medium | candidate-needed | transport context |
| SQ-0191 | SQI-0190 | SQP-048 | medium | candidate-needed | transport context |
| SQ-0192 | SQI-0191 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0193 | SQI-0192 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0194 | SQI-0193 | SQP-022 | medium | candidate-needed | transport context |
| SQ-0195 | SQI-0194 | SQP-020 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0196 | SQI-0195 | SQP-020 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0197 | SQI-0196 | SQP-013 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0198 | SQI-0197 | SQP-004 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0199 | SQI-0198 | SQP-007 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0200 | SQI-0199 | SQP-020 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0201 | SQI-0200 | SQP-020 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0202 | SQI-0201 | SQP-010 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0203 | SQI-0202 | SQP-013 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0204 | SQI-0203 | SQP-010 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0205 | SQI-0204 | SQP-007 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0206 | SQI-0205 | SQP-038 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0207 | SQI-0206 | SQP-020 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0208 | SQI-0207 | SQP-010 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0209 | SQI-0208 | SQP-013 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0210 | SQI-0209 | SQP-013 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0211 | SQI-0210 | SQP-010 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0212 | SQI-0211 | SQP-007 | deferred | single-provisionally-adequate | scope and evidence |
| SQ-0213 | SQI-0212 | SQP-001 | deferred | single-provisionally-adequate | evidence availability |
| SQ-0214 | SQI-0213 | SQP-007 | deferred | single-provisionally-adequate | evidence availability |
| SQ-0215 | SQI-0214 | SQP-028 | deferred | single-provisionally-adequate | evidence availability |
| SQ-0216 | SQI-0223 | SQP-049 | high | single-provisionally-adequate | transfer across culture contexts |
| SQ-0217 | SQI-0224 | SQP-050 | high | single-provisionally-adequate | transfer across culture contexts |

## Multimodal coverage and next candidates

| Modality | Baseline SQs and analytical roles | Proposed coverage and gap |
| --- | --- | --- |
| Genomics, construct and lineage | SQ-0024 passage characterization, SQ-0046–0048 genetic or construct association, SQ-0083–0084 controlled effects, SQ-0117 stability prediction | Distinguish emergence of a genetically distinct subpopulation across passages from shifts in mean copy number. For transfer, consider a lineage-disjoint stability prediction scenario. |
| Bulk and single-cell expression | SQ-0038–0040 differential features or pathways, SQ-0078–0080 associations, SQ-0113 current state, SQ-0121 preproduction prediction, SQ-0137 forecasting | SQI-0229 adds a time-varying cell-state fraction with orthogonal labels. A distinct prospective bulk-expression case would compare signals at prespecified physiological phases rather than matching only elapsed time. |
| Proteomics and product quality | SQ-0078–0080 molecular associations and SQ-0102 mediation | SQI-0228 links production-phase host protein profiles to aggregates. Controlled mediation and held-out product transfer remain separate candidates. |
| Metabolomics and flux | SQ-0100 mechanistic evidence and SQ-0137 forecast increment | SQI-0230 adds identifiability during a transition. SQI-0227 tests cutoff-available serial metabolite profiles. SQI-0233 joins extracellular measurements to a harvest CQA in a diagnostic comparison. |
| Cross-modal causal evidence | SQ-0101–0102 pathway or mechanism mediation and SQ-0151 cause ranking | SQI-0234 integrates independent counts with chronology and corrective evidence. Perturbational mediation with distinct mediator measurements and explicit identification assumptions remains open. |

## MIAYBE completeness check

Consulted the project copy labeled v0.16-b after designing the batch. Its internal cover identifies the submission specification as draft v0.1. The sample guidance prompted a follow-up candidate for SQ-0142: distinguish an apparent extracellular metabolite excursion from a sample-handling artifact using paired split samples and independently timestamped process evidence. Sample handling can bias the reference itself, which differs from the new inline spectral-interference scenario. This advisory candidate still needs a concrete parent-fit and sibling comparison.

## M3 handoff

The v0.2 priority subset for #55 is SQI-0225 (feed and cell-cycle outcome), SQI-0226 (current-state estimation), SQI-0227 (incremental forecasts), SQI-0230 (dynamic flux explanation), SQI-0234 (RCA), and SQI-0235 (media selection across contexts). All six need independent reference evidence. The subset is provisional pending scientific review and refreshed #97 priorities.
