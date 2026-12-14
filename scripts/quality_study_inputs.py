"""Generation-only adapters for the #209 studies. All clocks are elapsed hours."""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, fields
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from scripts.core_culture import Trajectory


def random_stream(seed, key, purpose):
    return random.Random(hashlib.sha256(f"{seed}:{key}:{purpose}".encode()).digest())


def stable_key(kind, *parts):
    return kind + "-" + hashlib.sha256(repr(parts).encode()).hexdigest()[:20]


@dataclass(frozen=True)
class CultureRead:
    hour: float
    glucose_mmol_l: float
    viable_billion_l: float
    viability: float
    stress: float


@dataclass(frozen=True)
class RunPlan:
    key: str
    site: str
    scale: int
    campaign: str
    lineage: str
    feed_hour: int
    harvest_hour: int


@dataclass(frozen=True)
class ProcessHistory:
    reads: tuple[CultureRead, ...]
    recovered_l: float
    product_g: float
    trajectory: Trajectory | None = None


@dataclass(frozen=True)
class LineageState:
    clone: str
    lineage: str
    founder: str
    passage: int
    productivity_scale: float
    host: str = "cho"
    construct: str = "igg"
    growth_scale: float = 1.0
    mean_copies: float = 2.0
    expression_efficiency: float = 1.0
    earlier_passages: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class MolecularRead:
    sampled_at: float
    available_at: float
    relative_abundance: float | None
    limit: float | None = None
    method: str = "protein-panel"


class StudyInputs(Protocol):
    def lineage(self, founder: str, seed: int) -> LineageState: ...

    def process(self, plan: RunPlan, lineage: LineageState, config: dict) -> ProcessHistory: ...

    def molecular(self, plan: RunPlan, history: ProcessHistory, lineage: LineageState,
                  config: dict) -> MolecularRead: ...


def transfer_productivity(plan, config):
    settings = config["transfer"]
    site = 1 - settings["target_site_shift"] * (plan.site == "target")
    scale = 1 - settings["pilot_shift"] * (plan.scale == config["scales_l"][1])
    return site * scale


class FixtureInputs:
    """Compact deterministic CHO-like fixture. Replace each method independently."""

    def lineage(self, founder, seed):
        capacity = random_stream(seed, founder, "lineage").uniform(0.91, 1.09)
        return LineageState(stable_key("clone", founder), stable_key("passage", founder),
                            founder, 4, capacity, expression_efficiency=capacity)

    def process(self, plan, lineage, config):
        rng = random_stream(config["seed"], plan.key, "culture")
        initial = config["process"]["initial_glucose_mmol_l"] + rng.uniform(-0.15, 0.15)
        fraction = config["process"]["bolus_fraction"]
        glucose_feed = config["process"]["bolus_glucose_mmol_l"] * fraction
        clocks = config["clock_hours"]
        reads = []
        qp_scale = lineage.productivity_scale * transfer_productivity(plan, config)
        product = 0.0
        volume = plan.scale
        viable = rng.uniform(0.45, 0.55) * volume
        dead = 0.04 * volume
        glucose = initial * volume
        sample_hours = {clocks[k] for k in ("baseline", "early_read", "late_read")}
        sample_hours = {h for h in sample_hours if h < plan.harvest_hour}
        sample_hours.add(plan.harvest_hour)
        for hour in range(plan.harvest_hour + 1):
            if hour == plan.feed_hour:
                volume += plan.scale * fraction
                glucose += plan.scale * glucose_feed
            concentration = glucose / volume
            stress = 0.55 / (0.55 + concentration)
            if hour in sample_hours:
                reads.append(CultureRead(hour, concentration, viable / volume,
                                         viable / (viable + dead), stress))
            if hour < plan.harvest_hour:
                growth = viable * 0.040 * (1 - stress)
                death = viable * (0.002 + 0.013 * stress)
                glucose = max(0, glucose - 0.086 * viable)
                product += viable * 0.00092 * (1 - 0.62 * stress) * qp_scale
                viable += growth - death
                dead += death
        return ProcessHistory(tuple(reads), volume, product)

    def molecular(self, plan, history, lineage, config):
        read = next(r for r in history.reads if r.hour == config["clock_hours"]["early_read"])
        rng = random_stream(config["seed"], plan.key, "protein-assay")
        # A measured correlate of stress, with its own assay clock and noise.
        value = max(0.0, 0.6 + 0.75 * read.stress + 0.22 * lineage.productivity_scale
                    + rng.gauss(0, 0.06))
        lag = rng.choice((12, 18, 24))
        return MolecularRead(read.hour, read.hour + lag, value if rng.random() > 0.12 else None)


class CoreInputs(FixtureInputs):
    """Use #205's simulator for the process history once present in the checkout."""

    def __init__(self):
        from scripts.check_corpus_mechanisms import parameters
        from scripts.core_culture import Kinetics

        approved = parameters()
        self.kinetics = Kinetics(**{field.name: approved[field.name] for field in fields(Kinetics)})

    def process(self, plan, lineage, config):
        from scripts.core_culture import Coupling, Inventory, StreamEvent, simulate

        rng = random_stream(config["seed"], plan.key, "culture")
        settings = config["process"]
        volume = plan.scale
        initial = Inventory(volume, rng.uniform(0.45, 0.55) * volume, 0.04 * volume,
                            volume * settings["initial_glucose_mmol_l"], 0)
        clocks = config["clock_hours"]
        sample_hours = {clocks[k] for k in ("baseline", "early_read", "late_read")}
        events = [
            StreamEvent(stable_key("feed", plan.key), plan.feed_hour, "feed",
                        volume * settings["bolus_fraction"], settings["bolus_glucose_mmol_l"]),
            StreamEvent(stable_key("harvest", plan.key), plan.harvest_hour, "harvest"),
        ]
        events.extend(StreamEvent(stable_key("sampling-event", plan.key, h), h, "sample")
                      for h in sorted(sample_hours) if h < plan.harvest_hour)
        qp_scale = lineage.productivity_scale * transfer_productivity(plan, config)
        trajectory = simulate(initial, self.kinetics, events, harvest_hour=plan.harvest_hour,
                              run_id=plan.key, seed=config["seed"],
                              coupling=lambda _hour, _stock: Coupling(growth_scale=lineage.growth_scale,
                                                                     qp_scale=qp_scale))
        reads = []
        for point in trajectory.points:
            if point.hour in (sample_hours | {plan.harvest_hour}) and point.hour <= plan.harvest_hour:
                x = point.inventory
                reads.append(CultureRead(point.hour, x.glucose_mmol / x.volume_l,
                                         x.viable_billion / x.volume_l,
                                         x.viable_billion / (x.viable_billion + x.dead_billion),
                                         point.stress))
        harvest = trajectory.harvest.transfer
        return ProcessHistory(tuple(reads), harvest.volume_l, harvest.product_g, trajectory)


class LinkedInputs(CoreInputs):
    """Use #207 passage state and #208 protein assays on #205 sampling events."""

    def __init__(self, config):
        from scripts.linked_omics import MODALITIES, ObservationModel, feature_axes

        super().__init__()
        axes = feature_axes(dict.fromkeys(MODALITIES, 3))
        self.model = ObservationModel(config["seed"], axes)
        self.protein_column = axes["protein"].index("protein-stress")
        self.lineage_config = config["lineage"]

    def lineage(self, founder, seed):
        from scripts.lineage_genetics import passage_states, plan_founder

        index = int(founder.rsplit("-", 1)[1], 16)
        options = self.lineage_config
        plan = plan_founder(seed, index, options["retention_per_passage"])[0]
        chain = passage_states(plan, options["passages"], options["copy_half_saturation"])
        state = chain[-1]
        return LineageState(
            state.clone_id, state.lineage_id, state.founder_id, state.passage,
            state.expression_capacity, host=state.host_id, construct=state.construct_id,
            growth_scale=state.growth_scale, mean_copies=state.mean_copies,
            expression_efficiency=state.expression_efficiency,
            earlier_passages=tuple((n.lineage_id, n.passage) for n in chain[:-1]),
        )

    def molecular(self, plan, history, lineage, config):
        from scripts.linked_omics import BELOW_LIMIT, METHODS, LineageInput, core_samples, rng_for

        if history.trajectory is None:
            raise ValueError("The #208 adapter requires #205 sampling events")
        model_input = LineageInput(lineage.founder, lineage.clone, lineage.lineage,
                                   lineage.mean_copies, lineage.expression_efficiency)
        batches = "B-" + plan.campaign
        results = self.model.observe(plan.key, model_input, core_samples(history.trajectory), batches)
        read, observations = next((r, obs) for r, obs in results
                                  if r.hour == config["clock_hours"]["early_read"])
        values, states, limits, _ = observations["protein"]
        lag = config["molecular"]["core_omics_protein_lag_hours"]
        end = read.hour + lag
        method = METHODS["protein"]
        assay_id = f"protein-S-{read.event_id}"
        if rng_for(config["seed"], "assay availability", assay_id).random() < 0.08:
            return MolecularRead(read.hour, end, None, method=method)
        i = self.protein_column
        if states[i] == BELOW_LIMIT:
            return MolecularRead(read.hour, end, None, float(limits[i]), method)
        return MolecularRead(read.hour, end, float(values[i]), method=method)


def validate_inputs(plan, lineage, history, molecular, clock):
    if (lineage.lineage != plan.lineage or not 0 < lineage.productivity_scale
            or not math.isfinite(lineage.productivity_scale) or lineage.passage < 1):
        raise ValueError(f"{plan.key}: invalid lineage link or state")
    expected = {clock[k] for k in ("baseline", "early_read", "late_read") if clock[k] < plan.harvest_hour}
    expected.add(plan.harvest_hour)
    if [r.hour for r in history.reads] != sorted(expected):
        raise ValueError(f"{plan.key}: invalid process clock")
    for read in history.reads:
        if (not all(math.isfinite(v) for v in (read.glucose_mmol_l, read.viable_billion_l))
                or min(read.glucose_mmol_l, read.viable_billion_l) < 0
                or not 0 <= read.viability <= 1 or not 0 <= read.stress <= 1):
            raise ValueError(f"{plan.key}: invalid process measurement")
    if not (math.isfinite(history.recovered_l) and history.recovered_l > 0
            and math.isfinite(history.product_g) and history.product_g >= 0):
        raise ValueError(f"{plan.key}: invalid harvest inventory")
    if (molecular.sampled_at != clock["early_read"]
            or not math.isfinite(molecular.available_at)
            or molecular.available_at < molecular.sampled_at
            or molecular.limit is not None
            and (molecular.relative_abundance is not None or not math.isfinite(molecular.limit)
                 or molecular.limit <= 0)
            or molecular.relative_abundance is not None
            and (not math.isfinite(molecular.relative_abundance) or molecular.relative_abundance < 0)):
        raise ValueError(f"{plan.key}: invalid molecular release")


def project(t, run_ids, origin, *, preparations=None):
    """Return run-scoped, release-safe scalars and events. Never accept scorer rows."""
    selected = set(run_ids)
    series = []
    for obs in t["measurements"].values():
        assay = t["assays"][obs["assay"]]
        aliquot = t["aliquots"][assay["aliquot"]]
        sample = t["samples"][aliquot["sample"]]
        if sample["run"] not in selected or assay["available_at"] > origin or sample["sampled_at"] > origin:
            continue
        if preparations is not None and aliquot["preparation"] not in preparations:
            continue
        series.append(dict(run=sample["run"], sampled_at=sample["sampled_at"],
                           available_at=assay["available_at"], preparation=aliquot["preparation"],
                           method=assay["method"], feature=obs["feature"], value=obs["value"],
                           state=obs["state"], limit=obs["limit"]))
    events = [row for row in t["events"].values() if row["run"] in selected
              and row["available_at"] <= origin and (row["phase"] == "planned" or row["at"] <= origin)]
    return dict(runs={r: t["runs"][r] for r in sorted(selected)}, measurements=series, events=events)
