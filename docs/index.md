<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — documentation overview
-->

# SCPN Fusion Fission Hybrid Core

Governed device-family repository for the fusion-fission hybrid
configuration within the SCPN Reactor Systems Research Group. Evidence
maturity computational_prototype: a validated device configuration
model, diagnostic and clock semantics aligned with the SCPN Phase
Orchestrator observability catalogue, level-0 device physics (the
published closed-form figures of merit of a hybrid: the thermal power it
produces for the fusion power it consumes and the fission reactors its
bred fuel supports), and tessellated and B-rep models of the radial
build with a STEP export. All parameter sets are synthetic; no real
machine is described, nothing here is a nuclear-safety,
criticality-safety or licensing statement, and the claim inventory is
empty.

## Documents

- [Architecture](ARCHITECTURE.md)
- [CONTROL adapter specification](CONTROL_ADAPTER_SPECIFICATION.md)
- [Development environment](DEVELOPMENT.md)
- [Device model contract](DEVICE_3D_MODEL_CONTRACT.md)
- [Threat model](THREAT_MODEL.md)
- [ADR 0001 — Repository boundary and ownership](adr/0001-repository-boundary.md)
- [ADR 0002 — Device configuration model and evidence-maturity semantics](adr/0002-device-configuration-model.md)
- [ADR 0003 — Diagnostic and clock semantics aligned with the SPO catalogue](adr/0003-diagnostic-clock-semantics.md)
- [ADR 0004 — Signal inventories, frame transformations, and clock topology](adr/0004-signal-frame-clock-depth.md)
- [ADR 0005 — Level-0 device physics as published figures of merit](adr/0005-level0-device-physics.md)
- [ADR 0006 — Device 3D and CAD models of the radial build](adr/0006-device-3d-and-cad-models.md)

## Status

| Field | State |
| --- | --- |
| Evidence maturity | computational prototype |
| Capabilities | device configuration model, diagnostic clock semantics, level0 device physics, device 3d model, device cad model |
| Claims | none |
| Latest release | 0.1.0 |
| Archive of all releases | [10.5281/zenodo.24977155](https://doi.org/10.5281/zenodo.24977155) |

The source is at <https://github.com/anulum/scpn-fusion-fission-hybrid-core>.
Questions and private security reports go to <protoscience@anulum.li>.
