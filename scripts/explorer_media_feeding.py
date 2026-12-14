"""Bounded public projection of #206 development plots."""
import json
from math import isfinite

PATH = "benchmarks/synthetic/media-feeding/explorer-summary.json"
SIZES = {"factorial": 4, "dose": 5, "mixture": 18}
MAX_BYTES = 8192


def build_media_feeding(root):
    path = root / PATH
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        return None
    data = json.loads(path.read_bytes())
    if set(data) != {"version", "schedule", *SIZES} or data["version"] != 1:
        raise ValueError("Unexpected media/feeding plot fields or revision")

    def points(rows, limit):
        if (not isinstance(rows, list) or not 1 <= len(rows) <= limit
                or any(not isinstance(point, list) or len(point) != 2
                       or any(type(v) not in (int, float) or not isfinite(v) or v < 0
                              for v in point) for point in rows)):
            raise ValueError("Unexpected media/feeding plot point")
        return rows

    schedule = data["schedule"]
    if not isinstance(schedule, list) or len(schedule) != 2:
        raise ValueError("Expected two matched schedule series")
    return {"version": 1, **{key: points(data[key], limit) for key, limit in SIZES.items()},
            "schedule": [points(arm, 7) for arm in schedule]}
