<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — README
-->

<div align="center">
  <img src="docs/assets/repo_header.png"
       alt="Two concentric system regions mark the interface in a fusion–fission hybrid.">
</div>

# SCPN Fusion Fission Hybrid Core

[![CI](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/ci.yml)
[![CodeQL](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/codeql.yml)
[![Pre-commit](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/pre-commit.yml/badge.svg?branch=main)](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/pre-commit.yml)
[![Security audit](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/security-audit.yml/badge.svg?branch=main)](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/security-audit.yml)
[![Docs](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/anulum/scpn-fusion-fission-hybrid-core/actions/workflows/docs.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/anulum/scpn-fusion-fission-hybrid-core/badge)](https://scorecard.dev/viewer/?uri=github.com/anulum/scpn-fusion-fission-hybrid-core)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24977155.svg)](https://doi.org/10.5281/zenodo.24977155)
[![License: AGPL-3.0-or-later](https://img.shields.io/badge/License-AGPL--3.0--or--later-blue.svg)](LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-success.svg)](mailto:protoscience@anulum.li?subject=SCPN%20Fusion%20Fission%20Hybrid%20Core%20Commercial%20License)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/anulum)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-anulum-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/anulum)

Governed device-family repository for fusion–fission hybrid systems within
the SCPN Reactor Systems Research Group. This repository is the designated
owner of device-level truth for the `fusion_fission_hybrid` configuration
of the SCPN Phase Orchestrator reactor registry (fusion source with
subcritical blanket).

**Evidence maturity: `computational_prototype`** (per-capability; ADR 0002).
Five capabilities are implemented: the device configuration model —
validated parameter objects with documented consistency estimates,
canonical serialisation, and a data-only SPO registry pin
(evidence: `VALIDATION.md#device-configuration-model`); the
diagnostic and clock semantics model — synthetic channel and clock
declarations aligned fail-closed with the pinned SPO observability
catalogue (ADR 0003, evidence:
`VALIDATION.md#diagnostic-and-clock-semantics`); and level-0 device
physics — the published closed-form figures of merit of a hybrid, the
thermal power it produces for the fusion power it consumes and the
fission reactors the bred fuel supports, evaluated on a declared
blanket, driver and fission-reactor pairing and anchored on values a
filed source prints (ADR 0005, evidence:
`VALIDATION.md#level-0-device-physics`); and the two geometry tiers —
the tessellated and B-rep models of the radial build, whose zone
thicknesses are declared so that every outer radius the filed source
prints is recovered rather than restated (ADR 0006, evidence:
`VALIDATION.md#device-3d-model` and `VALIDATION.md#device-cad-model`).
No parameter set or
channel describes any real machine or diagnostic; the claim inventory
is empty and verified by the domain validator.

## Scope

This repository owns, for the fusion–fission hybrid family:

- the device boundary: plant and experiment truth, lifecycle, and
  configuration policy for the **coupling** of a fusion neutron source to
  a subcritical fission blanket — source-to-blanket neutronics coupling
  declarations, blanket multiplication accounting (effective
  multiplication strictly below unity as a declared boundary),
  energy-multiplication and fuel-conversion bookkeeping contracts, and
  source-class declarations that reference the designated source device
  core without absorbing it;
- diagnostic semantics, reference frames, and clock identity declarations
  for the coupled system (source-rate channels, blanket flux and
  multiplication monitors);
- actuator-response model boundaries and the declared safety envelope;
- the device-owned CONTROL adapter specification;
- the binding to the SCPN Phase Orchestrator reactor registry
  (version `1.0.0`, digest
  `786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090`);
- the machine-readable domain manifest `reactor-domain.json` and the derived
  Studio portfolio descriptor (integration state `not_federated`).

## Explicit exclusions

- **Fusion source device physics**: the designated source device core per
  configuration (tokamak, mirror, MIF, or other family) — this repository
  couples to a declared source; it never owns the source's physics.
- **Ordinary blanket and balance-of-plant utilities**: out-of-scope plant
  engineering; only the coupling contracts live here.
- **Solver mathematics and validation evidence**: `SCPN-FUSION-CORE` until
  an exact surface passes the reactor family migration gate; no solver code
  exists in, or was copied into, this repository.
- **Typed signal semantics and comparability**: `SCPN-PHASE-ORCHESTRATOR`
  (review-only output; never actuation).
- **Control admission and action formation**: `SCPN-CONTROL` is the sole
  software authority that forms an admitted `ControlAction`.
- **Machine protection and nuclear safety**: independent systems retain
  the final veto; subcriticality assurance is nuclear-safety territory
  that this repository only declares and never implements.
- **Portfolio presentation, identity, entitlement, and execution gating**:
  `SCPN-STUDIO`.

## Non-claims

This repository is not machine-ready, not safety-certified, and not
reactor-ready. It contains no implemented solver, no controller, no
benchmark result, no experimental correlation, no dataset, and no published
artefact, and no parameter set describes or validates any real machine.
It makes **no nuclear-safety, criticality-safety, or licensing claim of
any kind**. Source-class,
blanket-concept, and fuel-cycle choices are configuration facets, not
separate claims. No capability has reached any
evidence-maturity state beyond `computational_prototype`.

## Installation

The package needs Python 3.13 or later. It is installed from this
repository; it is not on PyPI yet.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "scpn-fusion-fission-hybrid-core @ git+https://github.com/anulum/scpn-fusion-fission-hybrid-core.git@v0.1.0"
```

The optional CAD back-end (B-rep geometry and STEP export) is the `cad`
extra; it also needs the host's OpenGL utility library (`libglu1-mesa` on
Debian and Ubuntu):

```bash
python -m pip install "scpn-fusion-fission-hybrid-core[cad] @ git+https://github.com/anulum/scpn-fusion-fission-hybrid-core.git@v0.1.0"
```

For an environment whose every download is checked against a hash, install
from a checkout of the release tag with the repository's own locks: the
bootstrap lock installs pip and uv by hash, and uv then installs the package
and every dependency from `uv.lock`, whose entries carry their hashes, into
`.venv` (add `--extra cad` for the CAD back-end):

```bash
git clone --branch v0.1.0 https://github.com/anulum/scpn-fusion-fission-hybrid-core.git
cd scpn-fusion-fission-hybrid-core
python3 -m venv .venv-bootstrap
.venv-bootstrap/bin/python -m pip install --only-binary :all: --require-hashes -r requirements-bootstrap.lock
.venv-bootstrap/bin/uv sync --locked --no-default-groups --no-editable
```

## Quick start

Validate a synthetic fusion–fission hybrid configuration (a subcritical
depleted-uranium blanket with k_eff 0.9 driven by 10^19 neutrons per
second) and compose its level-0 physics record for a declared blanket,
driver and reactor pairing at an engineering Q' of 2: the hybrid's overall
electrical efficiency and the number of fission reactors of equal thermal
power that one hybrid supports. The parameter set describes no real
machine; the registry pin is the one this repository binds to.

```python
from scpn_fusion_fission_hybrid_core import (
    HybridInputs,
    configuration_from_record,
    level0_physics,
)

record = {
    "identifier": "fusion_fission_hybrid",
    "blanket": {"k_effective": 0.9, "fertile_class": "depleted_uranium"},
    "source": {"source_rate_per_s": 1.0e19},
    "registry": {
        "version": "1.0.0",
        "digest_sha256": "786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090",
    },
}
configuration = configuration_from_record(record)
print(configuration.digest_sha256())
inputs = HybridInputs(
    breeding_rate=1.0,
    energy_multiplication=2.0,
    engineering_q=2.0,
    conversion_ratio=0.5,
    capture_fission_ratio=0.25,
    thermal_efficiency=0.4,
)
point = level0_physics(configuration, inputs).operating_point
print(
    f"electrical efficiency {point.hybrid_electrical_efficiency:.3f}, "
    f"supported fission reactors {point.supported_fission_reactors:.2f}"
)
```

It prints the configuration digest and the two figures:

```text
ffe1b5b1928720236073bc6524d0b584fe338d7465a7ab8c3dbe998b4dd2a589
electrical efficiency 0.183, supported fission reactors 7.91
```

`tests/test_readme_quick_start.py` runs this example and compares its output
with the text above. The tutorial
[`docs/tutorials/fusion-fission-hybrid.md`](docs/tutorials/fusion-fission-hybrid.md)
goes through the same design step by step.

## Architecture

The five-surface boundary and the position of this repository in the SCPN
ecosystem are defined in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and
fixed by
[`docs/adr/0001-repository-boundary.md`](docs/adr/0001-repository-boundary.md).
The threat model is in [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md); the
CONTROL adapter contract is in
[`docs/CONTROL_ADAPTER_SPECIFICATION.md`](docs/CONTROL_ADAPTER_SPECIFICATION.md).

## Validation

Bootstrap the pinned development profile as described in
[development setup](docs/DEVELOPMENT.md). It uses `.venv/qualified` and preserves
the original environment.

Every gate currently active in this repository is listed in
[`VALIDATION.md`](VALIDATION.md). The complete qualification entry points are:

```bash
make scope       # actual maintained source and native gate enrolment
make lint        # ruff, pydoclint, bandit, import contracts, declared dependencies
make typecheck   # mypy --strict and basedpyright on every maintained module
make test        # complete production and CLI branch coverage, then runtime type checks
make validate    # domain manifest, descriptor, inventory and public API checks
make links       # strict documentation site and its internal links
make changelog   # change fragments render
make preflight   # the full fail-closed gate sequence
```

Use focused, serial tests of changed modules locally. The exhaustive test and
preflight entry points are for hosted CI or an authorised push/resource milestone.
CI requires all seven inventoried categories to succeed; its final gate rejects
missing, malformed, cancelled or skipped results. See the
[workflow contract](VALIDATION.md#workflow-gates) for manual and scheduled runs.

## Security

See [`SECURITY.md`](SECURITY.md) for the supported states and the private
reporting route (<protoscience@anulum.li>).

## Licensing

AGPL-3.0-or-later for the public repository, with a commercial licence
available (see [`NOTICE.md`](NOTICE.md)). Licence texts are under
[`LICENSES/`](LICENSES/); machine-readable licensing metadata follows
REUSE 3.x (`REUSE.toml`).

## Citation

Citation metadata is provided in [`CITATION.cff`](CITATION.cff). Every release
is archived on Zenodo under the concept DOI
[10.5281/zenodo.24977155](https://doi.org/10.5281/zenodo.24977155), which always
resolves to the latest version. The source archive of version 0.1.0 has the
version DOI [10.5281/zenodo.24977156](https://doi.org/10.5281/zenodo.24977156).

<p align="center">
  <a href="https://www.anulum.li">
    <img src="docs/assets/protoscience_logo.png" height="44" alt="PROTOSCIENCE">
  </a>
  <br><br>
  <a href="https://www.anulum.li">
    <img src="docs/assets/anulum_logo.png" height="70" alt="ANULUM">
  </a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.anulum.li">
    <img src="docs/assets/fortis_studio_logo.jpg" height="70" alt="Fortis Studio">
  </a>
  <br>
  <em>Developed by <a href="https://www.anulum.li">ANULUM</a> / Fortis Studio under PROTOSCIENCE</em>
</p>

## Text and data mining reservation

The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-10-19. Requests for permission: contact the
rightsholder through the contact listed in this repository.
