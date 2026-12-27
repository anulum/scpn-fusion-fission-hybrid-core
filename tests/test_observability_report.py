# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — report diagnostic tests

"""The review report and the ranges it flags.

The report advises; it does not refuse. Each flag names the quantity, the
range it fell outside, and the channel it came from.

All plans in this module are synthetic fixtures; none describes any real
diagnostic, measurement, or facility.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from observability_fixtures import (
    CLOCK_RELATIONS,
    CLOCK_TOPOLOGY,
    REFERENCE_FRAMES,
    REFERENCE_TRANSFORMATIONS,
    channel_neutron_flux,
    channel_oscillator,
    channel_thermal,
    clock_facility,
    clock_shot,
    clock_simulation,
    noncyclic_channel,
    plan_with,
    synthetic_plan,
)
from scpn_fusion_fission_hybrid_core.observability import (
    CATALOGUE_BINDING,
    ClockKind,
    ClockModel,
    DiagnosticChannelPlan,
    DiagnosticPlan,
)


def test_report_flags_fast_sampling_for_blanket_response() -> None:
    """Sampling above 100 kHz on the blanket draws the advisory."""
    channel = noncyclic_channel(sample_rate_hz=1.0e6)
    plan = DiagnosticPlan(
        identifier="hybrid_reference_plan",
        binding=CATALOGUE_BINDING,
        clocks=(clock_facility(), clock_shot(), clock_simulation()),
        frames=REFERENCE_FRAMES,
        clock_relations=CLOCK_RELATIONS,
        frame_transformations=REFERENCE_TRANSFORMATIONS,
        clock_topology=CLOCK_TOPOLOGY,
        channels=(
            channel_thermal(),
            channel,
            channel_oscillator(),
        ),
        deferrals=(),
    )
    findings = plan.consistency_report()
    assert len(findings) == 1
    assert findings[0].field == "channels[ch_neutron_flux_set].sample_rate_hz"
    assert "Bethe" in findings[0].message


def test_report_flags_clock_coarser_than_sampling() -> None:
    """A clock that cannot separate samples draws the advisory."""
    clock = ClockModel(
        identifier="clk_shot",
        kind=ClockKind.SHOT_EVENT_EPOCH,
        epoch="source turn-on t0",
        resolution_s=1.0e-2,
        uncertainty_s=1.0e-6,
    )
    plan = DiagnosticPlan(
        identifier="hybrid_partial_plan",
        binding=CATALOGUE_BINDING,
        clocks=(clock_facility(), clock, clock_simulation()),
        frames=REFERENCE_FRAMES,
        clock_relations=CLOCK_RELATIONS,
        frame_transformations=REFERENCE_TRANSFORMATIONS,
        clock_topology=CLOCK_TOPOLOGY,
        channels=(
            channel_thermal(),
            channel_neutron_flux(),
            channel_oscillator(),
        ),
        deferrals=(),
    )
    findings = plan.consistency_report()
    assert len(findings) == 1
    assert findings[0].field == "channels[ch_neutron_flux_set].sample_rate_hz"
    assert "cannot distinguish" in findings[0].message


def test_report_flags_window_beyond_device_ceiling() -> None:
    """An acquisition window beyond the device scale draws the advisory."""
    channel = noncyclic_channel(acquisition_duration_s=100000.0)
    plan = synthetic_plan()
    plan = DiagnosticPlan(
        identifier=plan.identifier,
        binding=plan.binding,
        clocks=plan.clocks,
        frames=plan.frames,
        clock_relations=plan.clock_relations,
        frame_transformations=REFERENCE_TRANSFORMATIONS,
        clock_topology=CLOCK_TOPOLOGY,
        channels=tuple(
            channel if entry.identifier == channel.identifier else entry
            for entry in plan.channels
        ),
        deferrals=plan.deferrals,
    )
    findings = plan.consistency_report()
    assert len(findings) == 1
    assert findings[0].field == "channels[ch_neutron_flux_set].acquisition_duration_s"
    assert "acquisition window" in findings[0].message


def test_report_flags_array_size_outside_common_range() -> None:
    """A two-element array below the common range draws the advisory."""
    channel = noncyclic_channel(element_count=2)
    plan = synthetic_plan()
    plan = DiagnosticPlan(
        identifier=plan.identifier,
        binding=plan.binding,
        clocks=plan.clocks,
        frames=plan.frames,
        clock_relations=plan.clock_relations,
        frame_transformations=REFERENCE_TRANSFORMATIONS,
        clock_topology=CLOCK_TOPOLOGY,
        channels=tuple(
            channel if entry.identifier == channel.identifier else entry
            for entry in plan.channels
        ),
        deferrals=plan.deferrals,
    )
    findings = plan.consistency_report()
    assert len(findings) == 1
    assert findings[0].field == "channels[ch_neutron_flux_set].element_count"
    assert "array size" in findings[0].message


def report_with(channel: DiagnosticChannelPlan) -> list[str]:
    """Return the fields the report names when one channel takes another's place."""
    channels = tuple(
        channel if entry.identifier == channel.identifier else entry
        for entry in synthetic_plan().channels
    )
    findings = plan_with(channels=channels).consistency_report()
    return [finding.field.rpartition(".")[2] for finding in findings]


@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"sample_rate_hz": 1.0e5}, []),
        ({"sample_rate_hz": 1.01e5}, ["sample_rate_hz"]),
        ({"acquisition_duration_s": 1.0e4}, []),
        ({"acquisition_duration_s": 1.01e4}, ["acquisition_duration_s"]),
        ({"element_count": 1}, []),
        ({"element_count": 2}, ["element_count"]),
        ({"element_count": 3}, ["element_count"]),
        ({"element_count": 4}, []),
        ({"element_count": 256}, []),
        ({"element_count": 257}, ["element_count"]),
    ],
)
def test_the_limits_of_a_range_belong_to_it(
    changes: dict[str, Any], named: list[str]
) -> None:
    """A value at a limit draws no finding, one a little beyond it does."""
    assert report_with(noncyclic_channel(**changes)) == named


@pytest.mark.parametrize(
    ("sampling", "named"), [(1.0e9, []), (1.1e9, ["sample_rate_hz"])]
)
def test_a_clock_resolves_samples_down_to_its_own_resolution(
    sampling: float, named: list[str]
) -> None:
    """The simulation clock has a resolution of one nanosecond."""
    channel = dataclasses.replace(channel_oscillator(), sample_rate_hz=sampling)
    assert report_with(channel) == named
