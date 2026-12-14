"""Blocked MEDIA and FEED designs for a synthetic mock-product benchmark."""
from dataclasses import dataclass
from itertools import product
from math import isclose

DESIGN_SHA = "e240132fb1ff9dd7eaad03a8b2c8ac8fad6bbd40"
HARVEST = 72
SAMPLE_HOURS = (0, 12, 24, 36, 48, 60, HARVEST)
MIXTURE_TOTAL = 4.0  # mmol/L of abstract amino-acid components
VIABILITY_FLOOR = 0.60  # illustrative optimization constraint
STUDIES = {
    "factorial": "MEDIA",
    "dose": "MEDIA",
    "mixture": "MEDIA",
    "schedule": "FEED",
    "sham": "FEED",
    "dilution": "FEED",
}
FEATURES = {
    "volume": "L",
    "vcd": "10^9 cells/L",
    "viability": "fraction",
    "glucose": "mmol/L",
    "lactate": "mmol/L",
    "titer": "g/L",
}


@dataclass(frozen=True)
class Recipe:
    glucose: float
    lactate: float = 0.0
    amino_acids: tuple[float, ...] = ()


@dataclass(frozen=True)
class Arm:
    name: str
    basal: str
    feed: str = "standard"
    hours: tuple[int, ...] = (18, 42)
    volume_l: float = 0.075
    dose: float = 0.0
    mixture: tuple[float, ...] = ()


def feasible_mixture(amounts):
    return (len(amounts) == 3 and all(0.5 <= value <= 2.5 for value in amounts)
            and isclose(sum(amounts), MIXTURE_TOTAL, abs_tol=1e-9, rel_tol=0))


def make_design():
    recipes = {
        "basal-a": Recipe(8, amino_acids=(1, 1.5, 1.5)),
        "basal-b": Recipe(10, amino_acids=(1.5, 1, 1.5)),
        "standard": Recipe(30),
        "alternate": Recipe(38, 1),
        "carrier": Recipe(0),
        "lactate-background": Recipe(8, 2),
    }
    factorial = tuple(Arm(f"{base}{feed}", f"basal-{base}",
                         "standard" if feed == "x" else "alternate")
                      for base, feed in product("ab", "xy"))
    doses = (0, 1, 2, 3, 4)
    for dose in doses:
        recipes[f"dose-{dose}"] = Recipe(8, amino_acids=(dose, 1.5, 1.5))
    mixture = []
    # The half-unit simplex grid also defines the search space. Entries outside the
    # box or at a different total never become treatment arms.
    for a, b in product(range(1, 6), repeat=2):
        amounts = (a / 2, b / 2, MIXTURE_TOTAL - (a + b) / 2)
        if feasible_mixture(amounts):
            key = f"mix-{a}-{b}"
            recipes[key] = Recipe(8, amino_acids=amounts)
            mixture.append(Arm(key, key, mixture=amounts))
    return recipes, {
        "factorial": factorial,
        "dose": tuple(Arm(f"dose-{x}", f"dose-{x}", dose=x) for x in doses),
        "mixture": tuple(mixture),
        "schedule": (Arm("early", "basal-a", hours=(6, 18)),
                     Arm("late", "basal-a", hours=(30, 54))),
        "sham": (Arm("sham-a", "basal-a"), Arm("sham-b", "basal-a")),
        "dilution": (Arm("carrier-only", "lactate-background", "carrier", (30,), 0.15),),
    }


def recipe_coupling(core, cohort, arm, block_scale):
    """Encode only the declared synthetic dose/mixture response on qP."""
    modifier, stress = 1.0, 0.0
    if cohort == "factorial" and arm.name == "by":
        modifier = 1.23
    if cohort == "dose":
        modifier += 0.16 * arm.dose - 0.04 * arm.dose ** 2
    if cohort == "mixture":
        a, b, c = arm.mixture
        modifier += 0.16 * a + 0.14 * b * c
        stress = 0.35 * (c - 0.5)
    return lambda hour, _: core.Coupling(
        qp_scale=block_scale * (modifier if hour >= 24 else 1.0),
        stress_floor=stress if hour >= 24 else 0.0,
    )
