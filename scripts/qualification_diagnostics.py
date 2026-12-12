"""Descriptive checks on analyst observations and declared design constraints."""
from collections import Counter, defaultdict
from itertools import combinations
import math


def numeric(value):
    try:
        candidate = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return candidate if math.isfinite(candidate) else None


def diagnose(rows, policy):
    """Return observed counts and flag codes. Policy is the declared study design."""
    unit_key = policy.get("unit_key")
    sample_key = policy.get("sample_key")
    time_key = policy.get("time_key")
    arm_keys = policy.get("arm_keys", [])
    required = policy.get("required", [])
    flags = {}
    if not rows:
        flags["no-observations"] = 1

    def tally(code, count):
        if count:
            flags[code] = count

    def distinct(key):
        return len({row.get(key) for row in rows if row.get(key) not in (None, "")})

    def blanks(key):
        return sum(row.get(key) in (None, "") for row in rows)

    units = distinct(unit_key) if unit_key else None
    samples = distinct(sample_key) if sample_key else None
    if unit_key:
        tally("missing-unit", blanks(unit_key))
    if sample_key:
        tally("missing-sample", blanks(sample_key))
    missing = {key: blanks(key) for key in required}
    tally("missing-required", sum(missing.values()))

    groups = defaultdict(set)
    unit_arms = defaultdict(set)
    invalid_arms = 0
    for row in rows:
        if not arm_keys:
            break
        arm = tuple(row.get(key) for key in arm_keys)
        if any(value in (None, "") for value in arm):
            invalid_arms += 1
            continue
        unit = row.get(unit_key)
        if unit not in (None, ""):
            groups[arm].add(unit)
            unit_arms[unit].add(arm)
        else:
            groups[arm]
    tally("missing-arm", invalid_arms)
    if policy.get("between_unit_arms"):
        tally("unit-in-multiple-arms", sum(len(arms) > 1 for arms in unit_arms.values()))
    if "min_arms" in policy:
        tally("too-few-arms", max(0, policy["min_arms"] - len(groups)))
    if "min_units_per_arm" in policy:
        tally("sparse-arms", sum(len(members) < policy["min_units_per_arm"] for members in groups.values()))

    block_key = policy.get("block_key")
    if block_key and groups:
        blocks = defaultdict(set)
        for row in rows:
            block = row.get(block_key)
            if block not in (None, ""):
                blocks[block].add(tuple(row.get(key) for key in arm_keys))
        tally("missing-block", blanks(block_key))
        tally("arm-pairs-without-shared-block", sum(
            not any(left in arms and right in arms for arms in blocks.values())
            for left, right in combinations(groups, 2)
        ))

    times = defaultdict(Counter)
    bad_times = 0
    if time_key:
        for row in rows:
            time = numeric(row.get(time_key))
            if time is None:
                bad_times += 1
            else:
                times[row.get(unit_key) if unit_key else None][time] += 1
        tally("invalid-sampling-time", bad_times)
        if policy.get("unique_unit_times"):
            tally("repeated-unit-time", sum(
                count - 1 for schedule in times.values() for count in schedule.values()
            ))
        expected = set(policy.get("required_times", []))
        tally("missing-scheduled-times", sum(len(expected - schedule.keys()) for schedule in times.values()))

    split_key = policy.get("split_key")
    partition_counts = None
    if split_key:
        group_key = policy["split_group_key"]
        partitions = defaultdict(set)
        missing_groups = missing_partitions = 0
        for row in rows:
            group, partition = row.get(group_key), row.get(split_key)
            if group in (None, "") or partition in (None, ""):
                missing_groups += group in (None, "")
                missing_partitions += partition in (None, "")
                continue
            partitions[partition].add(group)
        tally("missing-split-group", missing_groups)
        tally("missing-partition", missing_partitions)
        tally("too-few-partitions", max(0, 2 - len(partitions)))
        tally("partition-overlap", sum(
            count > 1 for count in Counter(group for groups in partitions.values() for group in groups).values()
        ))
        partition_counts = sorted(len(members) for members in partitions.values())

    if "forecast_origin" in policy:
        origin = policy["forecast_origin"]
        late = unknown = impossible = 0
        for feature, timing in policy["features"].items():
            for row in rows:
                if row.get(feature) in (None, ""):
                    continue
                sampled, available = (numeric(row.get(value) if isinstance(value, str) else value)
                                      for value in (timing["sampled_at"], timing["available_at"]))
                if sampled is None or available is None:
                    unknown += 1
                    continue
                impossible += available < sampled
                late += sampled > origin or available > origin
        tally("unknown-feature-timing", unknown)
        tally("availability-before-sampling", impossible)
        tally("feature-after-cutoff", late)

    forbidden = set(policy.get("forbidden_features", []))
    tally("forbidden-feature", len(forbidden & policy.get("features", {}).keys()))
    for key, constraint in policy.get("ranges", {}).items():
        lower, upper = constraint["min"], constraint["max"]
        if lower > upper:
            raise ValueError(f"Inverted declared range: {key}")
        values = [numeric(row.get(key)) for row in rows if row.get(key) not in (None, "")]
        tally(f"invalid-numeric:{key}", values.count(None))
        tally(f"outside-declared-range:{key}", sum(value is not None and not lower <= value <= upper
                                                 for value in values))

    observed_times = [time for schedule in times.values() for time in schedule]
    arm_sizes = sorted(map(len, groups.values()))
    return {
        "rows": len(rows), "distinct_units": units, "distinct_samples": samples,
        "missing_required": missing, "arm_count": len(groups) if arm_keys else None,
        "units_per_arm_range": [arm_sizes[0], arm_sizes[-1]] if arm_sizes else None,
        "partition_group_counts": partition_counts,
        "sampling_time_range": [min(observed_times), max(observed_times)] if observed_times else None,
        "distinct_sampling_times": len(set(observed_times)) if time_key else None,
        "flags": flags,
    }
