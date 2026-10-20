# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — local gate entry points

VENV := .venv/bin
PYTHON := $(VENV)/python

.PHONY: venv scope lint typecheck test validate docs preflight

venv:
	uv venv --python python3.12 .venv
	uv pip install --link-mode hardlink --python $(PYTHON) -r requirements-dev.txt
	uv pip install --link-mode hardlink --python $(PYTHON) -e .

scope:
	$(PYTHON) tools/validate_source_scope.py

lint: scope
	$(VENV)/ruff check .
	$(VENV)/ruff format --check .

typecheck: scope
	$(VENV)/mypy --strict

test: scope
	$(VENV)/pytest -q --cov --cov-branch --cov-fail-under=100

validate:
	$(PYTHON) tools/validate_reactor_domain.py reactor-domain.json
	$(PYTHON) tools/derive_studio_descriptor.py --check
	$(PYTHON) tools/generate_capability_inventory.py --check

docs:
	$(PYTHON) tools/preflight.py --only docs

preflight:
	$(PYTHON) tools/preflight.py
