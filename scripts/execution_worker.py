"""Fresh interpreter for reviewed, built-in methods only. No plugin loader."""
import json
import sys
from dataclasses import asdict
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from evaluation_contract import AnalystBundle
    from evaluation_templates import IMPLEMENTATIONS

    method, projection = json.load(sys.stdin)
    result = IMPLEMENTATIONS[method](AnalystBundle(**projection))
    print(json.dumps(asdict(result), allow_nan=False))
