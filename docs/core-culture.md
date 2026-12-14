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
