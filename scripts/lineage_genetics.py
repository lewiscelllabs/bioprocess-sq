"""Controlled generation interfaces for the #207 synthetic lineage study."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from random import Random
from typing import Callable, Protocol


def rng_for(seed: int, *keys: str) -> Random:
    material = json.dumps([seed, *keys], separators=(",", ":")).encode()
    return Random(int.from_bytes(sha256(material).digest(), "big"))


@dataclass(frozen=True)
class Genotype:
    feature_id: str
    copies_per_cell: int


@dataclass(frozen=True)
class Component:
    genotype: Genotype
    fraction: float


@dataclass(frozen=True)
class GeneticState:
    """Clean, precomputed state for one banking or passage node."""

    founder_id: str
    clone_id: str
    host_id: str
    construct_id: str
    lineage_id: str
    parent_id: str
    passage: int
    components: tuple[Component, ...]
    expression_efficiency: float
    copy_half_saturation: float
    growth_scale: float

    @property
    def mean_copies(self) -> float:
        return sum(c.fraction * c.genotype.copies_per_cell for c in self.components)

    @property
    def expression_capacity(self) -> float:
        half_saturation = self.copy_half_saturation
        return self.expression_efficiency * sum(
            c.fraction * c.genotype.copies_per_cell / (half_saturation + c.genotype.copies_per_cell)
            for c in self.components
        )


class CouplingFactory(Protocol):
    def __call__(self, *, growth_scale: float, qp_scale: float) -> object: ...


def core_callback(
    state: GeneticState, coupling_factory: CouplingFactory | None = None,
) -> Callable[[float, object], object]:
    """Adapt one inoculum state to #205's coupling callback for an entire vessel run."""
    if coupling_factory is None:
        if __package__:
            from .core_culture import Coupling
        else:
            from core_culture import Coupling
        coupling_factory = Coupling
    coupling = coupling_factory(growth_scale=state.growth_scale, qp_scale=state.expression_capacity)

    def couple(hour: float, inventory: object) -> object:
        return coupling

    return couple


@dataclass(frozen=True)
class ClonePlan:
    founder_id: str
    clone_id: str
    host_id: str
    construct_id: str
    regime: str
    genotypes: tuple[Genotype, ...]
    retention: float
    initial_replacement: float
    efficiency: float
    growth_scale: float


GENOTYPE_FEATURES = ("genotype-ancestral", "genotype-low-dosage", "genotype-high-dosage")
REGIMES = ("stable", "dosage-loss", "masked-mixture", "stable-mixture")


def plan_founder(seed: int, index: int, retention_bounds: list[float]) -> tuple[ClonePlan, ...]:
    founder = f"founder-{index:03d}"
    host = f"host-{index % 2 + 1}"
    construct = f"construct-{(index // 2) % 2 + 1}"
    bank_rng = rng_for(seed, founder, "bank")
    bank_expression = bank_rng.lognormvariate(0, 0.12)
    bank_growth = bank_rng.lognormvariate(0, 0.04)
    baseline_copies = bank_rng.randint(2, 5)
    mixed_fraction = bank_rng.uniform(0.04, 0.18)
    regimes = list(REGIMES)
    rng_for(seed, founder, "assignment").shuffle(regimes)
    plans = []
    for slot, regime in enumerate(regimes, 1):
        clone = f"clone-{index:03d}-{slot}"
        clone_rng = rng_for(seed, clone, "clone")
        copies = min(6, max(2, baseline_copies + clone_rng.choice((-1, 0, 1))))
        if regime == "dosage-loss":
            dosages = (copies, copies - 2)
        elif regime in ("masked-mixture", "stable-mixture"):
            dosages = (2, 0, 4)
        else:
            dosages = (copies,)
        genotypes = tuple(
            Genotype(feature, n) for feature, n in zip(GENOTYPE_FEATURES[:len(dosages)], dosages, strict=True)
        )
        retention = clone_rng.uniform(*retention_bounds) if regime in ("dosage-loss", "masked-mixture") else 1.0
        plans.append(ClonePlan(
            founder, clone, host, construct, regime, genotypes, retention,
            mixed_fraction if len(genotypes) > 1 else 0.0,
            bank_expression * clone_rng.lognormvariate(0, 0.15), bank_growth * clone_rng.lognormvariate(0, 0.03),
        ))
    return tuple(plans)


def passage_states(plan: ClonePlan, passages: list[int], half_saturation: float) -> tuple[GeneticState, ...]:
    """Advance a bank serially. Passage changes occur between vessel runs."""
    previous_passage = passages[0]
    previous_id = plan.founder_id
    descendants = len(plan.genotypes) - 1
    fractions = [1.0 - plan.initial_replacement] + [
        plan.initial_replacement / descendants for _ in range(descendants)
    ]
    result = []
    for passage in passages:
        if len(fractions) > 1:
            transferred = fractions[0] * (1 - plan.retention ** (passage - previous_passage))
            fractions[0] -= transferred
            for index in range(1, len(fractions)):
                fractions[index] += transferred / (len(fractions) - 1)
        state = GeneticState(
            plan.founder_id, plan.clone_id, plan.host_id, plan.construct_id,
            f"lineage-{plan.clone_id}-p{passage}", previous_id, passage,
            tuple(Component(g, f) for g, f in zip(plan.genotypes, fractions, strict=True)),
            plan.efficiency, half_saturation, plan.growth_scale,
        )
        result.append(state)
        previous_passage, previous_id = passage, state.lineage_id
    return tuple(result)
