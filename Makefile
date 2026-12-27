# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — local gate entry points

ENVIRONMENT ?= .venv/qualified
BIN_DIR := $(ENVIRONMENT)/bin
PYTHON ?= $(BIN_DIR)/python
BOOTSTRAP_PYTHON ?= python3
UV ?= $(if $(wildcard .venv/qualified/bin/uv),.venv/qualified/bin/uv,uv)
PYTHON_VERSION := $(shell cat .python-version)
UV_VERSION := 0.14.0
CAD ?= 1
UV_EXTRAS := $(if $(filter 1,$(CAD)),--all-extras,)
GO ?= go
GO_VERSION := 1.27.5
ACTIONLINT ?= $(BIN_DIR)/actionlint
ACTIONLINT_VERSION := 1.7.12
SOURCE_DATE_EPOCH ?= $(shell git log -1 --format=%ct)
export SOURCE_DATE_EPOCH
GOCACHE ?= $(abspath $(ENVIRONMENT)/cache/go-build)
GOMODCACHE ?= $(abspath $(ENVIRONMENT)/cache/go-mod)
export GOCACHE GOMODCACHE
UV_LINK_MODE := hardlink
export UV_LINK_MODE
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := scope

.PHONY: venv bootstrap toolchain locks scope lint dead-code typecheck test fuzz validate docs site links accessibility changelog build installed-consumers versions sbom preflight workflow-tools workflows

venv: bootstrap

bootstrap:
	@test "$$("$(UV)" --version | awk '{print $$2}')" = "$(UV_VERSION)"
	@test "$(CAD)" = 0 || test "$(CAD)" = 1
	"$(BOOTSTRAP_PYTHON)" tools/check_toolchain.py --prepare --environment "$(abspath $(ENVIRONMENT))"
	@if test -f "$(PYTHON)"; then "$(PYTHON)" tools/check_toolchain.py --runtime --environment "$(abspath $(ENVIRONMENT))"; fi
	UV_PROJECT_ENVIRONMENT="$(abspath $(ENVIRONMENT))" "$(UV)" sync --locked \
	    --python "$(PYTHON_VERSION)" --all-groups $(UV_EXTRAS) --no-editable
	"$(PYTHON)" tools/check_toolchain.py --check --environment "$(abspath $(ENVIRONMENT))"
	"$(UV)" pip check --python "$(PYTHON)"
	# The tests build real child environments offline from this cache. A locked sync caches neither the registry
	# metadata an offline install resolves against nor, when the environment is already complete (for example after
	# the cache was cleared), the wheels; so install the two measurement tools once into a throwaway target.
	rm -rf build/.measurement-tools
	"$(UV)" pip install --no-config --quiet --no-deps --python "$(PYTHON)" --target build/.measurement-tools \
	    "coverage==$$("$(PYTHON)" -c 'import importlib.metadata as m; print(m.version("coverage"))')" "uv==$(UV_VERSION)"
	rm -rf build/.measurement-tools

toolchain:
	"$(PYTHON)" tools/check_toolchain.py --check --environment "$(abspath $(ENVIRONMENT))"

locks:
	"$(UV)" lock --check --python "$(PYTHON_VERSION)"
	"$(UV)" export --locked --python "$(PYTHON_VERSION)" --all-groups --all-extras \
	    --no-emit-project --no-emit-package scpn-reactor-kernels --format pylock.toml --output-file build/locks/pylock.toml

scope:
	"$(PYTHON)" tools/validate_source_scope.py

lint: scope
	"$(PYTHON)" -m ruff check .
	"$(PYTHON)" -m ruff format --check .
	"$(BIN_DIR)"/pydoclint src tools fuzz tests docs/assets conftest.py
	"$(BIN_DIR)"/bandit -q -c pyproject.toml -r src tools docs/assets
	env PYTHONPATH=src "$(BIN_DIR)"/lint-imports --no-cache --no-logo
	"$(BIN_DIR)"/deptry src

# A report for a review, not a gate; status 3 means that it lists findings.
dead-code:
	"$(BIN_DIR)"/vulture || test "$$?" -eq 3

typecheck: scope
	"$(PYTHON)" -m mypy --strict
	"$(BIN_DIR)"/basedpyright --pythonpath "$(PYTHON)"

test: scope
	"$(PYTHON)" -m pytest -q --cov --cov-branch --cov-fail-under=100
	"$(PYTHON)" -m pytest -q --typeguard-packages=scpn_fusion_fission_hybrid_core --typeguard-collection-check-strategy=ALL_ITEMS

# Changed documents for the public parsers; inputs that reach new code stay in build/fuzz.
SECONDS_TO_RUN ?= 60

fuzz:
	mkdir -p build/fuzz/found
	cd build/fuzz && PYTHONPATH="$(CURDIR)/src" "$(abspath $(PYTHON))" "$(CURDIR)/fuzz/fuzz_documents.py" -max_total_time=$(SECONDS_TO_RUN) -timeout=300 \
	    found "$(CURDIR)/fuzz/seeds" 2>&1 | tee fuzz.log
	# A minute reaches about 570 points, the seeds alone 449. A fuzzer that no longer
	# gets behind the first checks ends without an error as well.
	awk '$$2 == "DONE" && $$4 >= 520 { reached = 1 } END { exit !reached }' build/fuzz/fuzz.log

# The package on another supported interpreter; the tools stay on the exact profile.
versions:
	UV_PROJECT_ENVIRONMENT="$(abspath .venv/versions)" "$(UV)" sync --locked --python "$(VERSION)" --no-default-groups --group test $(UV_EXTRAS) --no-editable
	.venv/versions/bin/python -m pytest -q $(if $(filter 1,$(CAD)),,--deselect tests/test_geometry_cad.py) \
	    tests/test_configuration.py tests/test_geometry_*.py tests/test_observability_*.py tests/test_parameters.py \
	    tests/test_parser_properties.py tests/test_physics_*.py tests/test_plan_envelope.py tests/test_repository_contract.py \
	    src docs/tutorials

validate:
	"$(PYTHON)" tools/validate_reactor_domain.py reactor-domain.json
	"$(PYTHON)" tools/derive_studio_descriptor.py --check
	"$(PYTHON)" tools/generate_capability_inventory.py --check
	"$(PYTHON)" tools/check_api_changes.py

docs:
	"$(PYTHON)" tools/preflight.py --only docs

site:
	"$(BIN_DIR)"/mkdocs build --strict --clean

links: site
	lychee --offline --include-fragments --no-progress --root-dir $(CURDIR)/build/site build/site

# Every built page against WCAG 2.2 AA with axe, served over HTTP as a reader gets it.
WEB := build/web-checks
CHROME ?= $(shell command -v google-chrome chromium 2>/dev/null | head -n 1)
PORT ?= 8137

accessibility: site
	mkdir -p $(WEB)
	cp .github/web-checks/*.json $(WEB)/
	PUPPETEER_SKIP_DOWNLOAD=1 npm ci --ignore-scripts --no-audit --no-fund --prefix $(WEB)
	set -eu; \
	"$(PYTHON)" -m http.server $(PORT) --bind 127.0.0.1 --directory build/site >/dev/null 2>&1 & \
	server=$$!; trap 'kill $$server' EXIT; \
	curl --fail --silent --retry 20 --retry-connrefused --retry-delay 1 --output /dev/null http://127.0.0.1:$(PORT)/index.html; \
	for page in $$(cd build/site && find . -name '*.html' | sort); do \
	  PUPPETEER_EXECUTABLE_PATH="$(CHROME)" $(WEB)/node_modules/.bin/pa11y --config $(WEB)/pa11y.json "http://127.0.0.1:$(PORT)/$${page#./}" || exit 1; \
	done

changelog:
	"$(BIN_DIR)"/towncrier build --draft --version check

build: toolchain
	# Only this build's archives: a stale wheel or sdist from another version would be installed or audited too.
	rm -rf build/distributions
	"$(UV)" build --python "$(PYTHON_VERSION)" --sdist --wheel --out-dir build/distributions

installed-consumers: build
	@mkdir -p build/installed-consumers
	@task_version="$$("$(PYTHON)" -c 'from scpn_fusion_fission_hybrid_core import __version__; print(__version__)')"; \
	    task_wheel="$(abspath build/distributions)/scpn_fusion_fission_hybrid_core-$$task_version-py3-none-any.whl"; \
	    task_hash="$$("$(PYTHON)" -c 'import hashlib,sys; from pathlib import Path; print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())' "$$task_wheel")"; \
	    task_uri="$$("$(PYTHON)" -c 'import sys; from pathlib import Path; print(Path(sys.argv[1]).as_uri())' "$$task_wheel")"; \
	    task_external="$$(mktemp -d "$${TMPDIR:-/tmp}/scpn-installed-consumer.XXXXXXXX")"; \
	    for task_profile in base cad; do \
	        task_environment="$(abspath .venv)/consumer-$$task_profile"; \
	        "$(BOOTSTRAP_PYTHON)" tools/check_toolchain.py --prepare --environment "$$task_environment"; \
	        if test -f "$$task_environment/bin/python"; then \
	            "$$task_environment/bin/python" tools/check_toolchain.py --runtime --environment "$$task_environment"; \
	        fi; \
	        task_extras=(); \
	        if [[ "$$task_profile" = cad ]]; then task_extras=(--extra cad); fi; \
	        UV_PROJECT_ENVIRONMENT="$$task_environment" "$(UV)" sync --locked \
	            --python "$(PYTHON_VERSION)" --no-default-groups --no-editable "$${task_extras[@]}"; \
	        "$(PYTHON)" -m pip --python "$$task_environment/bin/python" install \
	            --no-index --no-deps --force-reinstall --require-hashes \
	            "scpn-fusion-fission-hybrid-core @ $$task_uri#sha256=$$task_hash"; \
	        "$(UV)" pip check --python "$$task_environment/bin/python"; \
	        (cd "$$task_external" && \
	            env -u PYTHONPATH -u PYTHONHOME OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
	                MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 VTK_SMP_MAX_THREADS=1 \
	                "$$task_environment/bin/python" -I "$(abspath tools/verify_installed_package.py)" \
	                --source-root "$(CURDIR)" --environment "$$task_environment" \
	                --wheel-sha256 "$$task_hash" --profile "$$task_profile" \
	                --output "$(abspath build/installed-consumers)/$$task_profile.json"); \
	    done

sbom: toolchain
	"$(PYTHON)" tools/generate_sbom.py

workflow-tools: toolchain
	@task_go_version="$$(GOTOOLCHAIN=local "$(GO)" version)"; \
	if [[ "$$task_go_version" != "go version go$(GO_VERSION) linux/amd64" ]]; then \
	    printf 'Native workflow compiler must be go%s for linux/amd64\n' "$(GO_VERSION)" >&2; exit 1; \
	fi
	CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=https://proxy.golang.org \
	    GOSUMDB=sum.golang.org GOBIN="$(abspath $(BIN_DIR))" \
	    "$(GO)" install -trimpath -ldflags="-s -w" \
	    github.com/rhysd/actionlint/cmd/actionlint@v$(ACTIONLINT_VERSION)

workflows:
	@test -d .github && test ! -L .github && \
	    test -d .github/workflows && test ! -L .github/workflows
	@task_identity="$$("$(ACTIONLINT)" -version)"; \
	IFS=$$'\n' read -r task_release <<< "$$task_identity"; \
	test "$${task_release#v}" = "$(ACTIONLINT_VERSION)"; \
	test "$${task_identity##*$$'\n'}" = "built with go$(GO_VERSION) compiler for linux/amd64"
	@shopt -s nullglob; \
	    task_workflows=(.github/workflows/*.yml .github/workflows/*.yaml); \
	    test "$${#task_workflows[@]}" -gt 0; \
	    for task_workflow in "$${task_workflows[@]}"; do \
	        if [[ ! -f "$$task_workflow" || -L "$$task_workflow" ]]; then \
	            printf 'Workflow input must be an owned regular file\n' >&2; exit 1; \
	        fi; \
	    done; \
	    "$(ACTIONLINT)" "$${task_workflows[@]}"
	"$(PYTHON)" tools/audit_workflows.py

preflight:
	"$(PYTHON)" tools/preflight.py
