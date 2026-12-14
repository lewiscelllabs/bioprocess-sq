"""Seeded core culture dynamics for the accepted #55 synthetic V1 design."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, fields, replace
from hashlib import sha256
import json
from math import exp, expm1, isclose, isfinite
from random import Random
from typing import Literal


@dataclass(frozen=True)
class Inventory:
    volume_l: float
    viable_billion: float
    dead_billion: float
    glucose_mmol: float
    lactate_mmol: float
    product_g: float = 0.0


@dataclass(frozen=True)
class StreamEvent:
    event_id: str
    hour: float
    kind: Literal["feed", "sample", "harvest"]
    volume_l: float = 0.0  # Harvest withdraws the entire remaining inventory.
    glucose_mmol_l: float = 0.0
    lactate_mmol_l: float = 0.0


@dataclass(frozen=True)
class Coupling:
    growth_scale: float = 1.0
    qp_scale: float = 1.0
    stress_floor: float = 0.0


@dataclass(frozen=True)
class Point:
    hour: float
    inventory: Inventory
    glucose_availability: float
    stress: float
    growth_per_h: float
    death_per_h: float
    qp_pg_cell_h: float


@dataclass(frozen=True)
class EventResult:
    event: StreamEvent
    # Positive inventory of the stream added or withdrawn.
    transfer: Inventory
    before: Inventory
    after: Inventory


@dataclass(frozen=True)
class Kinetics:
    growth_max: float
    death_base: float
    death_stress: float
    glucose_half_saturation: float
    glucose_use: float
    lactate_yield: float
    lactate_use: float
    flux_switch: float
    qp_ceiling: float


@dataclass(frozen=True)
class Step:
    start_h: float
    end_h: float
    viable_billion_h: float
    births_billion: float
    deaths_billion: float
    glucose_used_mmol: float
    lactate_change_mmol: float
    product_secreted_g: float


@dataclass(frozen=True)
class Trajectory:
    points: tuple[Point, ...]
    events: tuple[EventResult, ...]
    steps: tuple[Step, ...]

    @property
    def harvest(self) -> EventResult:
        return self.events[-1]


def seeded_rng(seed: int, run_id: str, namespace: str) -> Random:
    """Versioned independent streams keyed by stable identities."""
    if type(seed) is not int or seed < 0 or not run_id or not namespace:
        raise ValueError("Require nonnegative integer seed, run ID and namespace")
    material = json.dumps(["core-1", seed, run_id, namespace], separators=(",", ":"))
    return Random(int.from_bytes(sha256(material.encode("utf-8")).digest(), "big"))


def nonnegative(value: float) -> bool:
    return type(value) in (float, int) and isfinite(value) and value >= 0


def validate_nonnegative(record):
    for field in fields(record):
        if not nonnegative(getattr(record, field.name)):
            raise ValueError(f"{field.name} must be finite and nonnegative")


def apply_event(state: Inventory, event: StreamEvent) -> EventResult:
    if event.kind == "feed":
        volume = event.volume_l
        transfer = Inventory(volume, 0, 0, volume * event.glucose_mmol_l,
                             volume * event.lactate_mmol_l)
        after = replace(
            state, volume_l=state.volume_l + volume,
            glucose_mmol=state.glucose_mmol + transfer.glucose_mmol,
            lactate_mmol=state.lactate_mmol + transfer.lactate_mmol,
        )
    elif event.kind == "harvest":
        transfer, after = state, Inventory(0, 0, 0, 0, 0)
    else:
        if event.volume_l >= state.volume_l:
            raise ValueError("A sample must leave positive culture volume")
        share = event.volume_l / state.volume_l
        amounts = [getattr(state, f.name) for f in fields(state)[1:]]
        transfer = Inventory(event.volume_l, *(x * share for x in amounts))
        after = Inventory(state.volume_l - event.volume_l, *(x * (1 - share) for x in amounts))
    validate_nonnegative(after)
    return EventResult(event, transfer, state, after)


def advance(point: Point, end: float, kinetics: Kinetics) -> tuple[Inventory, Step]:
    state = point.inventory
    duration = end - point.hour
    viable_time = state.viable_billion * duration
    glucose = min(state.glucose_mmol, kinetics.glucose_use * point.glucose_availability * viable_time)
    if state.glucose_mmol / state.volume_l >= kinetics.flux_switch:
        lactate = kinetics.lactate_yield * glucose
    else:
        lactate = -min(state.lactate_mmol, kinetics.lactate_use * viable_time)
    births = point.growth_per_h * viable_time
    deaths = -state.viable_billion * expm1(-point.death_per_h * duration)
    product = 0.001 * point.qp_pg_cell_h * viable_time
    after = Inventory(state.volume_l, (state.viable_billion - deaths) + births,
                      state.dead_billion + deaths, state.glucose_mmol - glucose,
                      state.lactate_mmol + lactate, state.product_g + product)
    validate_nonnegative(after)
    return after, Step(point.hour, end, viable_time, births, deaths, glucose, lactate, product)


def simulate(
    initial: Inventory, kinetics: Kinetics, events: Iterable[StreamEvent], *,
    harvest_hour: float, run_id: str, seed: int, step_hours: float = 0.25,
    log_sd: float = 0.0, coupling: Callable[[float, Inventory], Coupling] | None = None,
) -> Trajectory:
    """Advance extensive states between the fixed grid and exact event boundaries."""
    validate_nonnegative(initial)
    validate_nonnegative(kinetics)
    if initial.volume_l <= 0 or kinetics.glucose_half_saturation <= 0 or kinetics.lactate_yield > 2:
        raise ValueError("Require positive culture volume and saturation, and lactate yield <= 2")
    if (not all(nonnegative(x) for x in (harvest_hour, step_hours, log_sd))
            or step_hours <= 0 or harvest_hour <= 0):
        raise ValueError("Invalid step size, harvest time or variation")
    rng = seeded_rng(seed, run_id, "kinetics")
    growth_factor, qp_factor = [exp(rng.gauss(0, log_sd)) for _ in range(2)]
    events_by_hour: dict[float, list[StreamEvent]] = {}
    seen = set()
    precedence = {"feed": 0, "sample": 1, "harvest": 2}
    harvests = 0
    for event in events:
        if (not event.event_id or event.event_id in seen or event.kind not in precedence
                or not all(nonnegative(x) for x in (
                    event.hour, event.volume_l, event.glucose_mmol_l, event.lactate_mmol_l))
                or event.hour > harvest_hour):
            raise ValueError(f"Invalid or duplicate executed event {event}")
        if event.kind != "feed" and (event.glucose_mmol_l or event.lactate_mmol_l):
            raise ValueError("Only feeds may supply nutrients or metabolites")
        if event.kind == "harvest":
            if event.hour != harvest_hour or event.volume_l != 0:
                raise ValueError("Harvest must transfer the remaining volume at the terminal hour")
            harvests += 1
        seen.add(event.event_id)
        events_by_hour.setdefault(event.hour, []).append(event)
    if harvests != 1:
        raise ValueError("Require exactly one terminal harvest")

    # Use recorded clocks rather than the near-identical arithmetic grid node.
    replaced = {round(t / step_hours) for t in events_by_hour
                if isclose(t, round(t / step_hours) * step_hours, rel_tol=0, abs_tol=1e-10)}
    knots = {0.0, *events_by_hour}
    knots.update(index * step_hours for index in range(1, int(harvest_hour / step_hours) + 1)
                 if index not in replaced and index * step_hours < harvest_hour)
    ordered = sorted(knots)
    state = initial
    points, executed, steps = [], [], []
    for index, hour in enumerate(ordered):
        for event in sorted(events_by_hour.get(hour, ()), key=lambda e: (precedence[e.kind], e.event_id)):
            result = apply_event(state, event)
            executed.append(result)
            if event.kind != "harvest":
                state = result.after
        external = coupling(hour, state) if coupling is not None else Coupling()
        validate_nonnegative(external)
        if external.stress_floor > 1:
            raise ValueError("Stress floor must be a fraction")
        glucose = state.glucose_mmol / state.volume_l
        availability = glucose / (kinetics.glucose_half_saturation + glucose)
        stress = max(external.stress_floor, 1 - availability)
        point = Point(
            hour, state, availability, stress,
            kinetics.growth_max * growth_factor * external.growth_scale * availability * (1 - stress),
            kinetics.death_base + kinetics.death_stress * stress,
            kinetics.qp_ceiling * qp_factor * external.qp_scale * (1 - 0.5 * stress),
        )
        points.append(point)
        if index + 1 < len(ordered):
            state, step = advance(point, ordered[index + 1], kinetics)
            steps.append(step)
    return Trajectory(tuple(points), tuple(executed), tuple(steps))
