"""Seeded core culture dynamics for the accepted #55 synthetic V1 design."""

from __future__ import annotations

from dataclasses import dataclass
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
