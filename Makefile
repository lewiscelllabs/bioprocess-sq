# Local, pre-clearance scientific contract bundle (#298).
PYTHON ?= python
SPEC_BUILD_DIR ?= $(CURDIR)/build/specs
SPEC_TAG ?=
export SPEC_BUILD_DIR SPEC_TAG

.PHONY: export-specs verify-specs
export-specs:
	$(PYTHON) scripts/export_specs.py build

verify-specs:
	$(PYTHON) scripts/export_specs.py verify
