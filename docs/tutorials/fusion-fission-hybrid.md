<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — tutorial: a fusion–fission hybrid
-->

# Tutorial: a fusion–fission hybrid from declaration to record

This page follows one synthetic design through the package: a validated
configuration, the published ratios of powers for a declared blanket, driver and
fission reactor, and the complete level-0 record with its digest. The numbers
describe no real machine, and nothing here is a nuclear-safety, criticality-safety
or licensing statement. Every example runs in the test suite, so the output shown
is the output of the code.

## Declare the configuration

A configuration names its device class, the subcritical blanket, the rate of the
fusion neutron source, and the registry version that the class identifier comes
from.

```pycon
>>> from scpn_fusion_fission_hybrid_core import (
...     DeviceConfiguration,
...     NeutronSource,
...     RegistryBinding,
...     SubcriticalBlanket,
... )
>>> registry = RegistryBinding(
...     version="1.0.0",
...     digest_sha256="786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090",
... )
>>> configuration = DeviceConfiguration(
...     identifier="fusion_fission_hybrid",
...     blanket=SubcriticalBlanket(k_effective=0.9, fertile_class="depleted_uranium"),
...     source=NeutronSource(source_rate_per_s=1.0e19),
...     registry=registry,
... )
>>> configuration.digest_sha256()
'ffe1b5b1928720236073bc6524d0b584fe338d7465a7ab8c3dbe998b4dd2a589'

```

A blanket is driven by its source and never reaches criticality. A multiplication
factor of one is refused, and the message names the field:

```pycon
>>> SubcriticalBlanket(k_effective=1.0, fertile_class="thorium")
Traceback (most recent call last):
    ...
scpn_fusion_fission_hybrid_core.errors.DeviceConfigurationError: k_effective: must be strictly inside (0, 1) — a driven hybrid blanket never reaches criticality, got 1.0

```

A design that is valid but close to that limit is accepted and reported:

```pycon
>>> from dataclasses import replace
>>> configuration.consistency_report()
()
>>> close = SubcriticalBlanket(k_effective=0.99, fertile_class="depleted_uranium")
>>> for finding in replace(configuration, blanket=close).consistency_report():
...     print(f"{finding.field}: {finding.message}")
blanket.k_effective: k_effective 0.9900 is inside the documented margin to criticality (> 0.98)

```

## Thermal and electrical power

The engineering Q of the driver is its fusion power divided by the power that the
driver consumes. The thermal power of the plant has three parts: that input, the
fusion power itself, and what the blanket adds to the energy of the neutrons. The
electrical efficiency of the hybrid is the efficiency of its turbines less the
share of the thermal power that goes back to the driver.

```pycon
>>> from scpn_fusion_fission_hybrid_core import (
...     hybrid_electrical_efficiency,
...     thermal_power_ratio,
... )
>>> ratio = thermal_power_ratio(
...     engineering_q=2.0, neutron_fraction=0.8, energy_multiplication=2.0
... )
>>> print(f"{ratio:.2f} times the fusion power")
2.30 times the fusion power
>>> efficiency = hybrid_electrical_efficiency(
...     thermal_efficiency=0.4,
...     engineering_q=2.0,
...     neutron_fraction=0.8,
...     energy_multiplication=2.0,
... )
>>> print(f"{efficiency:.3f}")
0.183

```

A driver that consumes more than the plant generates gives a negative efficiency.
That is a result, not an error:

```pycon
>>> weak = hybrid_electrical_efficiency(
...     thermal_efficiency=0.4,
...     engineering_q=0.5,
...     neutron_fraction=0.8,
...     energy_multiplication=2.0,
... )
>>> print(f"{weak:.3f}")
-0.126

```

## The complete level-0 record

`level0_physics` evaluates every closed form on the same configuration. The inputs
that the configuration does not hold are declared beside it. The number of
supported reactors compares one hybrid with fission reactors of the same thermal
power; it is a steady ratio and no plan of a fuel cycle.

```pycon
>>> from scpn_fusion_fission_hybrid_core import HybridInputs, level0_physics
>>> inputs = HybridInputs(
...     breeding_rate=1.0,
...     energy_multiplication=2.0,
...     engineering_q=2.0,
...     conversion_ratio=0.5,
...     capture_fission_ratio=0.25,
...     thermal_efficiency=0.4,
... )
>>> record = level0_physics(configuration, inputs)
>>> point = record.operating_point
>>> point.thermal_power_ratio == ratio, point.hybrid_electrical_efficiency == efficiency
(True, True)
>>> print(f"{point.supported_fission_reactors:.2f} supported fission reactors")
7.91 supported fission reactors
>>> print(
...     f"{point.supported_fraction_of_ultimate:.0%} of the limit for a driver without input"
... )
78% of the limit for a driver without input

```

Two multiplications stand side by side and neither follows from the other. The
energy multiplication of the blanket is one of the declared inputs. Its neutron
multiplication is `1 / (1 - k_eff)` of the configuration:

```pycon
>>> print(f"{inputs.energy_multiplication:.1f}, {point.blanket_neutron_multiplication:.1f}")
2.0, 10.0

```

The record is serialised canonically. Its digest identifies the configuration and
every result together, and the statements on what the record does not claim are
part of it.

```pycon
>>> record.digest_sha256()
'394999049855e7100e4d3c64cb5e2c52932000a27edd31f336bbd82e12d302da'
>>> record.to_record()["non_claims"][5]
'nothing here is a criticality-safety, nuclear-safety, licensing, safeguards or proliferation-resistance statement'

```

## Where to go next

- [Architecture](../ARCHITECTURE.md) places the package among its neighbours.
- [Device model contract](../DEVICE_3D_MODEL_CONTRACT.md) describes the closed 3D
  model of the radial build.
- [ADR 0005](../adr/0005-level0-device-physics.md) names the source of each closed
  form.
