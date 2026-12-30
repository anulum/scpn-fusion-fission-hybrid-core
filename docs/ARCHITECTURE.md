<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — Architecture
-->

# Architecture

## Purpose and evidence state

`SCPN-FUSION-FISSION-HYBRID-CORE` is the device-family owner for
fusion–fission hybrid systems in the SCPN Reactor Systems Research Group
portfolio. Its owning manifest declares five implemented capabilities at
`computational_prototype` in `src/scpn_fusion_fission_hybrid_core/`.
The capability inventory contains all five; the claim inventory is empty.
Both are generated from `reactor-domain.json` and drift-checked.

| Capability | Public implementation | Design and evidence |
| --- | --- | --- |
| Device configuration | `DeviceConfiguration`, parameter objects, parsers and canonical records | [ADR 0002](adr/0002-device-configuration-model.md); [configuration evidence](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#device-configuration-model) |
| Diagnostic and clock semantics | Synthetic diagnostic plans, frames, clock relations, signal declarations and `PlanEnvelope` | [ADR 0003](adr/0003-diagnostic-clock-semantics.md), [ADR 0004](adr/0004-signal-frame-clock-depth.md); [diagnostic evidence](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#diagnostic-and-clock-semantics) |
| Level-0 device physics | `HybridInputs`, `level0_physics` and `Level0Physics` | [ADR 0005](adr/0005-level0-device-physics.md); [analytic evidence](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#level-0-device-physics) |
| Device 3D model | `DeviceGeometry`, `build_device_model` and `DeviceModel3D` | [ADR 0006](adr/0006-device-3d-and-cad-models.md); [mesh evidence](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#device-3d-model) |
| Device CAD model | `build_device_cad` and `DeviceModelCAD`, with the optional CAD back-end | [ADR 0006](adr/0006-device-3d-and-cad-models.md); [CAD evidence](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#device-cad-model) |

These are source-declared capabilities with their own evidence scopes, not
new independent scientific or installed-consumer qualification. They do not
implement neutron transport, criticality, burnup, fuel-cycle dynamics or a
coupled thermal/depletion solve. No value validates a real machine.

## Implemented data flow

```mermaid
flowchart LR
    C[Validated device configuration] --> A[Closed-form Level0 record]
    I[Declared blanket and driver inputs] --> A
    D[Synthetic diagnostic plan] --> E[Envelope with manifest and producer pins]
    C --> M[Tessellated model via shared kernels]
    C --> B[Optional B-rep and STEP via shared kernels]
    G[Declared radial geometry] --> M
    G --> B
    A --> R[Canonical records and digests]
    E --> R
    M --> R
    B --> R
```

The configuration carries a declared source rate and subcritical blanket
parameters, not a source spectrum or dimensioned transport model. Level-0
physics evaluates the published ratios on declared breeding, energy
multiplication and driver inputs. Neutron multiplication `1 / (1 - k_eff)`
is reported separately from declared energy multiplication. A supported-reactor
number remains a continuous steady power ratio; net electrical efficiency
may be negative. Neither result is a transport or fuel-cycle calculation.

Geometry has its own inputs and digest because configuration alone carries
no lengths. The radial build derives radii from declared thicknesses;
the axial length is declared, not a sourced dimension. The vacuum gap has
no solid body. Tessellation and optional B-rep construction use the pinned
shared kernels. Material names on bodies do not provide isotope densities,
nuclear data, thermal properties or engineering qualification. STEP
determinism is scoped to its pinned back-end environment.

Diagnostic plans declare their own channels, frames and clocks. Their
envelopes bind the plan digest, producer revision, manifest digest and owned
configuration set; they are not generated from a numerical operating point.

## The five-surface boundary

1. **Governing physics** — the `fusion_fission_hybrid` configuration
   (fusion source with subcritical blanket, `hybrid` registry family):
   the device-defining physics is the **coupling** — fusion neutrons
   driving fission multiplication, breeding, or transmutation in a
   blanket whose effective multiplication stays strictly below unity, so
   the fission system's power follows the fusion source rather than a
   self-sustained chain. Source physics belongs to the designated source
   device core; the coupling contracts (source spectrum and rate to
   blanket response) are this repository's truth.
2. **Primary driver and energy delivery** — the declared fusion neutron
   source class (referencing its owning device core) plus blanket-side
   configuration: multiplication, breeding, and transmutation blanket
   concepts as declared classes, never as implemented capability.
3. **Plant and shot lifecycle** — source-following lifecycle: blanket
   state acceptance, source ramp within declared coupling envelopes,
   sustained coupled operation with continuous subcriticality-margin
   accounting, and source-led shutdown. Device-level hazard semantics
   cover multiplication-margin erosion, blanket thermal excursions, and
   source-blanket misalignment; subcriticality assurance itself is
   nuclear-safety territory that is declared, never implemented.
4. **Diagnostic, reference-frame, and clock model** — source-rate
   channels referenced to the source core's declarations, blanket flux
   and multiplication monitors, energy-multiplication accounting
   channels, and clock identities spanning source and blanket response
   timescales.
5. **Solver, evidence, and control-contract boundary** — versioned seams
   towards `SCPN-FUSION-CORE`, review-only semantics towards
   `SCPN-PHASE-ORCHESTRATOR`, and the device-owned CONTROL adapter
   specification towards `SCPN-CONTROL`.

## Position in the SCPN ecosystem

```text
SCPN-FUSION-FISSION-HYBRID-CORE (coupling truth: source-blanket
                                 contracts, multiplication accounting,
                                 lifecycle, safety envelope, adapter spec)
   │  optional versioned solver seams (none active)
   ├──────────────► SCPN-FUSION-CORE      (solver mathematics, evidence)
   │  source-class reference (never absorbed)
   ├──────────────► designated source device core (tokamak, mirror, …)
   │  typed review-only semantics
   ├──────────────► SCPN-PHASE-ORCHESTRATOR (semantics, comparability)
   │  device-owned adapter (specification only; no implementation)
   ├──────────────► SCPN-CONTROL          (admission; sole ControlAction author)
   │  derived portfolio descriptor (not_federated)
   └──────────────► SCPN-STUDIO           (catalogue, evidence UI, gating)

SCPN-CONTROL ──admitted ControlAction──► independent machine protection
                                          (final veto) ─► plant actuators
```

## Repository layout

| Path | Role |
| --- | --- |
| `reactor-domain.json` | portable source of project identity and contracts |
| `studio/portfolio-descriptor.json` | derived Studio descriptor, `not_federated` |
| `capability-inventory.json` | generated five-capability inventory with empty claims |
| `src/scpn_fusion_fission_hybrid_core/` | configuration, diagnostic, analytic and geometry implementations |
| `docs/CONTROL_ADAPTER_SPECIFICATION.md` | device-owned adapter contract |
| `docs/THREAT_MODEL.md` | assets, trust boundaries, misuse paths |
| `docs/adr/0001-repository-boundary.md` | boundary decision record |
| `tools/` | validators, derivation tools, preflight orchestrator |
| `tools/data/spo-registry-release.json` | canonical record of the registry release that this repository uses |
| `fuzz/` | fuzzer of the public parsers and one valid document for each |
| `tests/` | dedicated package, tooling, fuzzer, root test-support and artwork tests; measured acceptance belongs to each run |
| `.github/workflows/` | read-only CI definitions (no publication) |

`pyproject.toml` enrols `src`, `tools`, `fuzz`, `docs/assets` and root `conftest.py`
in the maintained source/test/type/coverage contracts. Make, the source-admission
hook and both reusable correctness categories use the owning source guard.
The CAD extra is optional; its installed/back-end evidence remains separate
from ordinary Python or documentation checks. See
[the validation boundaries](https://github.com/anulum/scpn-fusion-fission-hybrid-core/blob/main/VALIDATION.md#execution-and-evidence-boundaries)
for focused local checks and exhaustive hosted qualification.

## Contract surfaces and versioning

- `reactor-domain.json` follows schema `scpn.reactor-domain.v1`; unknown
  schemas are rejected by consumers.
- The Studio descriptor is derived deterministically and embeds the
  manifest's SHA-256; manual edits are detected as drift.
- The CONTROL adapter contract is specification-only at `0.1.0-spec`.
- SPO binding is fixed to reactor registry `1.0.0`, digest
  `786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090`.
  `spo_registry.source_path` is the path of the registry in its repository,
  <https://github.com/anulum/scpn-phase-orchestrator>; the digest is the one
  of the canonical registry record, not of the file. The record is
  `tools/data/spo-registry-release.json`. The validator keeps the project, its
  configurations and the release as reviewed constants and refuses every other
  selection, with and without the portfolio map (`VALIDATION.md`).
- The package and manifest retain their exact shared-kernel commit and
  inventory pin. A new library version requires its own consumer evidence;
  this architecture description changes neither dependency nor registry.

## Future computation boundary

A complete driven-blanket calculation requires an explicitly selected
source phase-space distribution, nuclear-data library, isotope densities,
geometry, temperatures, boundary conditions, tally support and independent
reference. Source-supported thermal or nuclide feedback needs its full
initial-state, clock, convergence, uncertainty and conservation contracts.
An analytic ratio, CAD body or source rate cannot fill a missing transport
input or replace a failed calculation.

The system's own coupled solver and any separate predictor require their
own reviewed methods, supported domains and public consumer evidence.
Prediction remains distinct from solved output; unavailable weights do not
authorise training or fallback. Existing analytic APIs, record schemas,
defaults and canonical bytes remain their own contract. Source cores and
shared libraries retain their implementation ownership; no solver seam,
registry migration, CONTROL admission or Studio federation is activated here.

## What would change this architecture

Acceptance of a FUSION solver seam through the family migration gate,
ratification of an SPO `ControlIntent`-class contract, or Studio federation
after a real capability passes producer and consumer gates — each recorded
as a versioned contract change in a new ADR.
