<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — development profile
-->

# Development environment

The development profile uses Python 3.14.11 and uv 0.14.0. The complete
transitive graph is in `uv.lock`; build dependencies have exact versions and
artifact hashes. `requirements-bootstrap.lock` contains the complete pinned
pip/uv bootstrap graph. `requirements-dev.txt` lists the direct development
requirements for compatibility; it is not the complete dependency lock.

## First setup

If uv 0.14.0 is already available, run `make bootstrap UV=/path/to/uv`.
Otherwise create a separate bootstrap environment. This first-time block stops
before writing if its path already exists or the environment container is an
alias:

```bash
(
  set -eu
  test ! -L .venv
  test ! -e .venv/bootstrap
  test ! -L .venv/bootstrap
  python3 -m venv .venv/bootstrap
  .venv/bootstrap/bin/python -m pip install --only-binary :all: \
    --require-hashes -r requirements-bootstrap.lock
  make bootstrap UV=.venv/bootstrap/bin/uv
)
```

Subsequent `make bootstrap` uses the qualified environment's installed uv.
It checks the runtime before synchronising an existing managed environment.
`make venv` is an alias for this bootstrap; it never recreates the original
`.venv` itself. The managed destination is `.venv/qualified`, with an explicit
sibling profile record. Existing unregistered destinations, different runtime
profiles and path aliases refuse. Keep deliberate original CAD installations
and other environments separate from this managed profile.

Bootstrap selects the exact Python, installs all development/build/CI groups
and the optional CAD dependencies from the lock, builds the owning package
noneditable, verifies the actual runtime/resolver and checks dependencies.
It does not run the test suite or install Git hooks automatically.

For a static-only environment use a separate destination:

```bash
make bootstrap CAD=0 ENVIRONMENT=.venv/static
```

CAD is optional for the runtime package. Static CI and commit-hook jobs use the
locked profile without CAD; the scientific test job includes it. CAD execution
needs the system shared libraries documented by the backend, including GLU on
Linux. No CAD installation or geometric result establishes nuclear validation.

## Local work

```bash
make toolchain
make scope
make lint
make dead-code
make typecheck
.venv/qualified/bin/python -m pytest -q tests/test_configuration.py
make validate
make docs
make links
make changelog
make locks
make build
make installed-consumers
make sbom
```

`make versions VERSION=3.13.18` runs the tests of the package on another
supported interpreter, in an environment of its own. Add `CAD=0` for 3.15.

Run only the relevant test module locally. Full `make test` and full preflight
remain hosted/pre-push qualification commands. Build outputs and lock exports
stay under `build/`; they are local artifacts, not releases or provenance
attestations. `make locks` checks that `uv.lock` is current, including the
immutable Git pin of the kernel library, and exports the complete declared
dependency graph, including optional/build/CI groups, without the kernel
library itself, which is audited in its own repository. An export is not an
advisory-audit result.

`make installed-consumers` builds the current wheel, creates separate owned
`.venv/consumer-base` and `.venv/consumer-cad` environments from the runtime
lock, and installs that exact wheel with the pinned pip and required SHA-256.
It runs the consumer with `python -I` from an external working directory.
Receipts under `build/installed-consumers/` include real import locations,
artifact provenance, resource hashes, public analytic/geometry results and
optional-backend behaviour. These private local receipts are not SBOM uploads.
Existing unmanaged consumer paths refuse rather than being adopted.

The build uses `SOURCE_DATE_EPOCH`, defaulting to the current commit timestamp.
Compare actual output bytes before claiming reproducibility; source archive
member timestamps also affect archive equality.

`make sbom` inventories the full installed profile. Its root version comes from
the installed distribution; declared dependency edges come from the source
metadata. The pinned CycloneDX collector validates the schema, then the upload
consumer requires every locked package and version, the exact immutable Git
origin and commit, and rejects filesystem paths. This inventory does not
constitute a security verdict.

The local hooks invoke `.venv/qualified/bin` tools, preserving the same strict
source/type/coverage contracts. Install normal hooks through the qualified
pre-commit executable when setting up a new clone; do not bypass them.

## Documentation site

`make links` builds the site in strict mode into `build/site` and checks every
internal link and anchor; it needs lychee 0.25.0 on the search path.
`make accessibility` checks every built page against WCAG 2.2 AA and needs
Node.js 22 or newer and Chrome. The site is not deployed.

## Workflow language checker

The native checker profile uses Go 1.27.5 for linux/amd64 and Actionlint 1.7.12.
With that compiler installed:

```bash
make workflow-tools GO=/path/to/go
make workflows
```

The build uses Go module checksums, a local environment cache and a local binary
destination. A different compiler or checker identity refuses. This is CI
language tooling; it introduces no scientific backend or model capability.
