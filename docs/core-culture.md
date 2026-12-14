# Core culture simulator

[#205](https://github.com/lewiscelllabs/bioprocess-sq/issues/205) implements the core process layer of the [accepted #55 design v0.6.0](https://github.com/lewiscelllabs/bioprocess-sq/blob/e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40/docs/design-review-v1/manifest.yaml). The maintained paths follow #238. Use the [entity dictionary](../benchmarks/synthetic/entity-design/dictionary.yaml), [mechanism design](corpus-biological-mechanisms.md) and [corpus interfaces](corpus-interfaces.md) when joining or exporting study data.

## Coupling interface 0.1.0

Import the types and simulation entry point from `scripts.core_culture` when running from the repository root.

```python
simulate(initial, kinetics, events, *, harvest_hour, run_id, seed,
         step_hours=0.25, log_sd=0.0, coupling=None) -> Trajectory
```

- `initial` is an immutable `Inventory`. The extensive state uses L, billion cells, mmol glucose and lactate, and g product. Dividing by positive volume yields concentrations. A billion cells/L equals one million cells/mL.
- `kinetics` is a `Kinetics` object with the #202 parameter names for growth, death, glucose uptake and saturation, signed lactate exchange and the specific productivity ceiling. `seed` is a nonnegative integer and `run_id` is a stable opaque run identity. The core uses a namespaced seed stream for run-to-run variation. Additional modules can use `seeded_rng(seed, run_id, namespace)` with their own namespaces.
- `events` contains executed `StreamEvent` records. Map planned versus executed and reported-at fields through the existing entity contract. Feed changes volume and glucose/lactate amounts. A sample withdraws a well-mixed aliquot, which may have zero process volume for a non-destructive read. Provide one terminal harvest event whose hour equals `harvest_hour`. Its volume argument is zero because the simulator transfers the remaining inventory. Hours are elapsed from inoculation and may be off-grid. Same-hour feeds precede samples, then harvest, with ordering within each kind by event ID. The post-feed state at the sample boundary is the assay source, with `EventResult.before` giving the sampling inventory. The final trajectory point uses the pre-harvest state.
- Optional `coupling(hour, inventory) -> Coupling` is a deterministic input at the start of a step. It supplies nonnegative growth and productivity multipliers and a stress floor in [0, 1]. The inventory is immutable. A later-time callback can read earlier module state generated on the shared clock. Precompute lineage signals or update them from prior knots. Same-step feedback through RNA/protein and core rates would form a cycle.
- `Trajectory.points` carries ordered core knots including feed/sample boundaries, `Trajectory.events` carries stream transfers, and `Trajectory.steps` carries interval amount changes and integrated viable cells. `Trajectory.harvest` is the terminal transfer. Keep clean states, steps, coupling values and seed provenance on controlled generation/scoring paths. Analyst measurements must be materialized separately with source and availability clocks.

| Consumer | Integration |
| --- | --- |
| #206 | Pass actual bolus feed streams and withdrawals. Continuous feeds require a declared discretization or an extension to the shared contract. Keep formulation and preparation IDs on the existing study spine. |
| #207 | Supply initial cell inventory and lineage-driven `Coupling` values. Keep host/clone/lineage/passage identity on the run. |
| #208 | Join sample event and run IDs through sample → aliquot → assay. Use the sampling inventory and preceding knots as generation inputs, with independently seeded assay noise and explicit result availability. |
| #209 | Use ordered state/rate histories and the terminal harvest transfer for product outcomes, quality and RCA modules. Treat simulator states as controlled inputs. |
| #210 | Assemble through the current typed entity, reference and partition contracts. Generate complete views before applying variants. Keep variant cuts and the integrated freeze under #210. |

The coupling layer describes in-memory generator inputs and outputs. It introduces no additional corpus table contract.

## Generate and inspect the fixture

```sh
python scripts/generate_core_culture.py --output /tmp/core-culture-fixture
python scripts/generate_core_culture.py --profile expanded --output /tmp/core-culture-expanded
python scripts/generate_catalog_explorer.py --lexical-only \
  --core-culture-review /tmp/core-culture-fixture/analyst/entities.json \
  --output /tmp/core-culture-review.html
python -m unittest tests.test_core_culture
```

Open the review build at `#benchmark-core-culture`. It draws daily measured medians and displays counts, ranges and harvest titer quartiles by arm. The view reads only the analyst entity file and displays its checksum. It requires four or more independent vessels per arm, with a complete daily grid. It is enabled only on an explicit offline build.

The default [configuration](../benchmarks/synthetic/core-culture/config.yaml) produces 12 independent vessels with four vessels per arm, randomized within replicate groups over two seed blocks. The expanded profile exercises 96 vessels over four seed blocks. These counts exercise joins, variation and controls. Precision and power for a particular comparison belong to its later study binding. Different seeds alter stochastic rates and assay draws without moving identity keys. The expanded profile preserves the original run identities where it extends a replicate group. Reproduce exact bytes with the same source revision, configuration and runtime listed in the generation manifest.

| Output | Contents |
| --- | --- |
| `analyst/entities.json` | Typed #201 study, cohort, arm, run, event, sample, aliquot, assay, measurement and harvest records. Process reads are available at sampling, metabolites two hours later and titer six hours after harvest. The analysis bundle is restricted to the analyst directory. |
| `oracle/trajectories.json` | Clean inventories and coupling rates, executed transfers and interval ledgers. |
| `oracle/observed-estimands.json`, `oracle/references.json` | Independent readback of observed estimands by run and the existing #203 reference contract. |
| `oracle/checks.json` | Extensive balance residuals, glucose budget, interval qP readback, step sensitivity, paired schedule controls and withholding evidence. |
| `manifest.json` | Controlled provenance with code revision, input and output SHA-256, counts, catalog pin, seed profile, regime and support limitations. |

The fixture uses the #202 illustrative kinetic parameters and a constant lineage capacity for qP. The explicit amount update consumes glucose subject to availability, permits signed lactate exchange, transfers dead cells from the viable pool and secretes product proportional to viable-cell time. An exponential death update bounds deaths within the available viable population. Well-mixed withdrawals remove the corresponding volume and material fractions. Full harvest takes the remaining broth. Product degradation, dead-cell lysis, oxygen, evaporation and multi-nutrient kinetics are outside this core. The diagnostic's dynamic RNA, protein and aggregate state is delegated to the relevant later modules. Step halving assesses integration sensitivity in this fixture. The #202 register's literature anchors are contextual, with quantitative calibration deferred to V2M3.

## Reference evidence and scope

| Candidate | Observed reference |
| --- | --- |
| SQI-0001 / EVAL-0001 | Maximum recorded VCD over the declared daily grid, in millions of cells per mL. |
| SQI-0002 / EVAL-0002 | Recorded titer in the uniquely linked day-5 harvest. |
| SQI-0003 / EVAL-0003 | Recorded viability in the same harvest, expressed as percent. |
| SQI-0017 / EVAL-0017 | Daily trapezoidal VCD integral in million cell-days per mL. |

The readback joins serialized observations with a Decimal calculation independent of both the simulator and the eventual evaluated method. This identifies each recorded-profile estimand under a complete grid and unique harvest. Assay error remains if the scientific target is latent. A closed-form constant-cell secretion control independently checks the product accumulation identity. The numerical balance audit is an accounting check on the stated reaction and stream ledger.

The CI fixture's paired early-versus-late schedule control keeps feed amount fixed and reuses the same simulated vessel parameters for both potential outcomes. The early-versus-sham comparison changes the arm label while keeping the executed input fixed and has exact zero paired effect. Observed sham and early arm means may differ because their vessels are independent. The measured product-assay cut is tested on two simulated worlds with identical complete permitted bundles and different harvest titer values. A predictor of those bundles must produce the same answer in both worlds. Restoring the linked assay recovers the recorded titer in each world. This is a generator-level withholding demonstration for #210.

The manifest lists gaps for nearby pinned SQIs. These include ammonia and quality assays, the day-10 VCD timing window, a constant-volume exponential growth cohort, matched RCA legs and evaluation-specific forecast partitions. The CI feed intervention has four vessels per arm, below the eight required by SQI-0099. These four characterization candidates need explicit generated-corpus bindings through #210 and qualification/execution in M3.2.

### Maintainer inspection before integration

Review the early, late and same-schedule groups in the offline Explorer. Follow one vessel from its executed feed through sampled and available times to its linked harvest outcome. Compare the measured curves with the controlled amount and rate history. Check the glucose-limited regime label alongside the terminal viability and growth phase, the paired controls, the product-assay cut and the independent unit counts. The [independent replay evidence](https://github.com/lewiscelllabs/bioprocess-sq/pull/250#issuecomment-7689219515) records day-five viability of 33.3–38.3% in the CI profile. Glucose was exhausted by hour 96 and the stress term reached its ceiling throughout the final 24 hours. The fixture extends the accepted design's 72-hour glucose budget to a 120-hour observation window, and dead cells accumulate without lysis or clearance. Restrict use of the day-five endpoints to observed-trajectory characterization under starvation, synthetic control checks, and interface verification. Production CHO endpoints, process optimization, and physiological extrapolation require the work deferred to #229.

The controlled Decimal readback is computationally separate from the method under evaluation. Its arithmetic and join checks are consistency evidence on the same recorded values. The manifest records partially supported reference correctness and distinct public basis and controlled evidence. The analytic secretion check targets the solver on a different, constant-cell control and provides no independent determination of the four observed-profile estimands. The review checkpoint precedes the authoritative freeze.
