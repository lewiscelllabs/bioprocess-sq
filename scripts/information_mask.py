"""Shared information withdrawal primitives for #35 and #36."""


def drop_closure(dropped, *, fields, mode, equivalents=(), requires=None):
    """Close a cut over unavailable dependencies and, for semantic cuts, aliases.

    Each requires entry is a conjunction of prerequisites for a dependent field.
    A semantic group includes every representation declared to carry the target
    or to act as a disallowed proxy under that particular intervention.
    """
    if mode not in {"reporting-field", "semantic-information"}:
        raise ValueError(f"Unknown withdrawal mode: {mode}")
    fields = set(fields)
    cut = set(dropped)
    requires = requires or {}
    dependency_fields = set(requires).union(*(set(values) for values in requires.values()))
    if not (cut | dependency_fields | set().union(*equivalents)) <= fields:
        raise ValueError("Unknown field in withdrawal or dependency declaration")

    while True:
        previous = cut.copy()
        if mode == "semantic-information":
            for group in equivalents:
                if cut.intersection(group):
                    cut.update(group)
        cut.update(field for field, prerequisites in requires.items() if cut.intersection(prerequisites))
        if cut == previous:
            return cut


def project_rows(rows, dropped):
    """Remove fields while preserving every row and its order."""
    return [{key: value for key, value in row.items() if key not in dropped} for row in rows]
