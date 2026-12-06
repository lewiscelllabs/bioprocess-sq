# Tests

Regression tests for schemas, identifiers, cross-references, pattern bindings, benchmark oracles, and equivalence classification. Add tests with each implementation change.

Scientific-review scenarios use the historical catalog commit in
`review_fixture.py` when they require specific statuses, evidence, or preflight
findings. The uploaded-packet browser test uses the example review manifest's
pinned evidence. Run the Python suite with `python -m unittest discover -s tests`
from a checkout containing that Git history. The current-catalog smoke test
compares the public queue to records at the tested commit and checks that
enabling preflight preserves the review packets. The Pages build also uses the
tested commit.
