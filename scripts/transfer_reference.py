"""Scorer only. Reconstruct the balanced scale interaction from raw records."""
from decimal import Decimal


def scale_interaction(rows):
    # Orthogonal projection onto the +/- interaction column of a balanced
    # design. Independent of the method's nested group means and float path.
    counts = {(s, a): 0 for s in ("2", "200") for a in ("0", "1")}
    total = Decimal(0)
    for row in rows:
        cell = (row["scale"], row["supplemented"])
        counts[cell] += 1
        sign = 1 if cell in {("200", "1"), ("2", "0")} else -1
        total += sign * Decimal(row["titer"])
    if set(counts.values()) != {4}:
        raise ValueError("Reference requires four independent runs per cell")
    return float(total / 4)
