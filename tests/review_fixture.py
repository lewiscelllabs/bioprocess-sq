"""Shared historical source for scientific-review regression scenarios."""

from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

# The example review's original evidence includes pending records, executed
# and planned evaluations, and the forecast overlap used by preflight tests.
SOURCE_SHA = "8707f3da1c16b40dd6fcb59828c3884ec3ce2dbf"


if __name__ == "__main__":
    if sys.argv[1:] == ["--source"]:
        print(SOURCE_SHA)
    else:
        from generate_catalog_explorer import main

        # Hosted loading requires the page and review bundle to declare the
        # same source. Exercise the current UI against the historical bundle.
        with patch("generate_catalog_explorer.build_provenance", return_value={
            "sha": SOURCE_SHA, "release_tag": None, "at_release": False,
        }):
            main()
