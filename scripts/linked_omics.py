"""Linked bulk omics observation model for synthetic benchmark studies."""

from dataclasses import dataclass
from hashlib import sha256
import math

import numpy as np


MODALITIES = ("rna", "protein", "metabolite")
METHODS = {"rna": "sequencing", "protein": "mass-spectrometry", "metabolite": "analyzer"}
UNITS = {"rna": "count", "protein": "relative_abundance", "metabolite": "relative_abundance"}
OBSERVED, BELOW_LIMIT, NOT_MEASURED = range(3)


def rng_for(seed, *identity):
    key = sha256(repr((seed, *identity)).encode()).digest()
    return np.random.default_rng(int.from_bytes(key[:16], "big"))


@dataclass(frozen=True)
class LineageInput:
    """Controlled passaged-clone state at inoculation, with opaque entity keys."""

    founder: str
    clone: str
    lineage: str
    copy_number: float
    expression_efficiency: float
    expression_capacity: float | None = None

    @classmethod
    def from_state(cls, state):
        return cls(state.founder_id, state.clone_id, state.lineage_id, state.mean_copies,
                   state.expression_efficiency, state.expression_capacity)


@dataclass(frozen=True)
class SampleInput:
    event_id: str
    hour: float
    glucose_mmol_l: float
    lactate_mmol_l: float
    stress: float


def core_samples(trajectory):
    """Read the pre-withdrawal inventory and the post-feed rate context."""
    points = {point.hour: point for point in trajectory.points}
    return tuple(
        SampleInput(result.event.event_id, result.event.hour,
                    result.before.glucose_mmol / result.before.volume_l,
                    result.before.lactate_mmol / result.before.volume_l,
                    points[result.event.hour].stress)
        for result in trajectory.events if result.event.kind == "sample"
    )


def feature_axes(sizes):
    prefixes = {"rna": ("rna-hc", "rna-stress", "rna-null"),
                "protein": ("protein-hc", "protein-stress", "protein-null"),
                "metabolite": ("lactate", "glucose", "metabolite-null")}
    return {name: list(prefixes[name]) + [f"{name}-{i:05}" for i in range(3, size)]
            for name, size in sizes.items()}


class ObservationModel:
    """Generate assay readouts from shared pathways and an earlier RNA state."""

    def __init__(self, seed, axes):
        self.seed = seed
        self.axes = axes
        self.parameters = {}
        for modality, axis in axes.items():
            rng = rng_for(seed, "axis", modality)
            size = len(axis)
            baseline = rng.normal(0, 0.7, size)
            weights = rng.normal(0, 0.37, (3, size))
            weights[:, :3] = [[1.3, 0, 0], [0, 1.6, 0], [0, 0, 0]]
            baseline[:3] = (0.7, 0.4, 0.2)
            self.parameters[modality] = baseline, weights

    def observe(self, run_id, lineage, samples, batch):
        if not samples or any(a.hour >= b.hour for a, b in zip(samples, samples[1:])):
            raise ValueError("Expected ordered, unique sampling times")
        if (not math.isfinite(lineage.copy_number) or not math.isfinite(lineage.expression_efficiency)
                or lineage.copy_number < 0 or lineage.expression_efficiency <= 0):
            raise ValueError("Invalid lineage dosage or expression efficiency")
        clone_shift = rng_for(self.seed, "clone", lineage.clone).normal(0, 0.18)
        dosage = lineage.copy_number / (2 + lineage.copy_number)
        capacity = lineage.expression_capacity
        if capacity is None:
            capacity = dosage * lineage.expression_efficiency
        if not math.isfinite(capacity) or capacity < 0:
            raise ValueError("Invalid population expression capacity")
        expression = math.log1p(2 * capacity) + clone_shift
        previous_rna = np.array([expression, 0.0, 0.0])
        protein = previous_rna.copy()
        previous_hour = 0
        previous_stress = 0.0
        for sample in samples:
            hours = sample.hour - previous_hour
            if (not all(math.isfinite(value) for value in (
                    sample.hour, sample.stress, sample.glucose_mmol_l, sample.lactate_mmol_l))
                    or sample.hour < 0 or not 0 <= sample.stress <= 1
                    or min(sample.glucose_mmol_l, sample.lactate_mmol_l) < 0):
                raise ValueError("Invalid process snapshot")
            extracellular = math.log1p(sample.lactate_mmol_l) - math.log1p(sample.glucose_mmol_l)
            target = np.array([expression - 0.20 * sample.stress, sample.stress, extracellular])
            protein += math.exp(-previous_stress / 4) * -math.expm1(-hours / 16) * (previous_rna - protein)
            current_rna = previous_rna + -math.expm1(-hours / 8) * (target - previous_rna)
            previous_rna, previous_hour, previous_stress = current_rna, sample.hour, sample.stress
            prep = rng_for(self.seed, "sample handling", run_id, sample.event_id).normal(0, 0.04)
            pathways = {"rna": current_rna, "protein": protein, "metabolite": target}
            observed = {name: self._measure(name, run_id, sample, batch, prep, pathways[name])
                        for name in MODALITIES}
            yield sample, observed

    def _measure(self, name, run_id, sample, batch, prep, pathway):
        rng = rng_for(self.seed, "assay", run_id, sample.event_id, name)
        baseline, weights = self.parameters[name]
        # Batch and sample effects enter separately from the feature-specific noise.
        batch_shift = rng_for(self.seed, "batch", batch, name).normal(0, 0.07, len(baseline))
        means = np.exp(baseline + pathway @ weights + batch_shift + prep)
        if name == "rna":
            # Expected depth per feature is held comparable as panel size grows.
            # An independent spike-in offset anchors the synthetic library exposure.
            depth = float(rng.lognormal(0, 0.18))
            # Dispersion Var = mean + mean^2 / 22.
            average = 160 * depth * means
            values = rng.negative_binomial(22, 22 / (22 + average)).astype("<i4")
            return values, np.zeros(len(values), "u1"), np.zeros(len(values), "<f4"), depth
        if name == "metabolite":
            means[:2] = [sample.lactate_mmol_l, sample.glucose_mmol_l]
        values = (means * rng.lognormal(prep if name == "metabolite" else 0, 0.13, len(means))).astype("<f4")
        limits = np.full(len(values), 0.65 if name == "protein" else 0.45, "<f4")
        below = values < limits
        values[below] = 0
        limits[~below] = 0
        return values, below.astype("u1"), limits, None
