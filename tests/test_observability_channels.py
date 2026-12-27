# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — channels diagnostic tests

"""Diagnostic channel plans: identity, carrier, sampling and evidence.

Sampling is checked against the declared signal frequency, the clock
binding against the declared clock, and the evidence keys against the
binding they name.

All plans in this module are synthetic fixtures; none describes any real
diagnostic, measurement, or facility.
"""

from __future__ import annotations

import dataclasses

import pytest

from observability_fixtures import (
    CLOCK_RELATIONS,
    CLOCK_TOPOLOGY,
    NONCYCLIC_BINDINGS,
    REFERENCE_FRAMES,
    REFERENCE_TRANSFORMATIONS,
    SIGNALS_CH_NEUTRON_FLUX_SET,
    SIGNALS_CH_SYNTHETIC_OSCILLATOR,
    channel_neutron_flux,
    channel_oscillator,
    channel_thermal,
    clock_facility,
    clock_shot,
    clock_simulation,
    noncyclic_channel,
    signal_declaration,
)
from scpn_fusion_fission_hybrid_core.errors import DiagnosticPlanError
from scpn_fusion_fission_hybrid_core.observability import (
    CATALOGUE_BINDING,
    DiagnosticPlan,
    ObservabilityClass,
    SemanticCarrier,
    SignalDeclaration,
    SignalRole,
)


def test_channel_rejects_timing_uncertainty() -> None:
    """No applicable candidate is event-relative, so the member must be None."""
    with pytest.raises(DiagnosticPlanError, match="only event-relative"):
        noncyclic_channel(timing_uncertainty_s=1.0e-5)


def test_channel_rejects_empty_signal_inventory() -> None:
    """A channel must declare at least one signal."""
    with pytest.raises(DiagnosticPlanError, match="at least one signal"):
        noncyclic_channel(signals=())


def test_channel_rejects_unsorted_or_duplicate_signals() -> None:
    """Signal identifiers must be unique and sorted."""
    with pytest.raises(DiagnosticPlanError, match="unique and sorted"):
        noncyclic_channel(signals=tuple(reversed(SIGNALS_CH_NEUTRON_FLUX_SET)))
    with pytest.raises(DiagnosticPlanError, match="unique and sorted"):
        noncyclic_channel(
            signals=(*SIGNALS_CH_NEUTRON_FLUX_SET, SIGNALS_CH_NEUTRON_FLUX_SET[-1])
        )


@pytest.mark.parametrize("count", [0, 2])
def test_channel_requires_exactly_one_carrier_signal(count: int) -> None:
    """Exactly one carrier signal is required."""
    carriers = tuple(
        signal_declaration(
            identifier=f"sig_zz_carrier_{index}", role=SignalRole.CARRIER
        )
        for index in range(count)
    )
    with pytest.raises(DiagnosticPlanError, match="exactly one carrier"):
        noncyclic_channel(signals=(signal_declaration(identifier="sig_aa"), *carriers))


def test_non_event_channel_rejects_timing_marker() -> None:
    """Only event-relative channels declare a timing marker."""
    marker = signal_declaration(
        identifier="sig_zz_marker", unit="s", role=SignalRole.TIMING_MARKER
    )
    with pytest.raises(DiagnosticPlanError, match="only event-relative"):
        noncyclic_channel(signals=(*SIGNALS_CH_NEUTRON_FLUX_SET, marker))


@pytest.mark.parametrize(
    "signals",
    [
        (
            SIGNALS_CH_SYNTHETIC_OSCILLATOR[0],
            signal_declaration(identifier="sig_zz_extra"),
        ),
        (
            signal_declaration(
                identifier="sig_phase",
                quantity="angle",
                unit="rad",
                role=SignalRole.CARRIER,
            ),
        ),
        (
            signal_declaration(
                identifier="sig_phase",
                quantity="phase",
                unit="deg",
                role=SignalRole.CARRIER,
            ),
        ),
    ],
)
def test_numerical_channel_declares_single_phase_carrier(
    signals: tuple[SignalDeclaration, ...],
) -> None:
    """Numerical-only channels declare exactly one phase carrier in radians."""
    with pytest.raises(DiagnosticPlanError, match="numerical-only"):
        dataclasses.replace(channel_oscillator(), signals=signals)


def test_channel_rejects_malformed_identifier() -> None:
    """A malformed channel identifier is rejected."""
    with pytest.raises(DiagnosticPlanError, match=r"channel\.identifier"):
        noncyclic_channel(identifier="Channel!")


def test_channel_rejects_unknown_candidate() -> None:
    """A candidate outside the embedded subset is rejected."""
    with pytest.raises(DiagnosticPlanError, match="not applicable"):
        noncyclic_channel(candidate_id="closed.equilibrium_profiles")


def test_channel_rejects_inadmissible_carrier() -> None:
    """A carrier outside the class table is rejected."""
    with pytest.raises(DiagnosticPlanError, match="not admissible"):
        noncyclic_channel(carrier=SemanticCarrier.NUMERICAL_PHASE)


def test_channel_rejects_malformed_clock_identifier() -> None:
    """A malformed clock reference is rejected."""
    with pytest.raises(DiagnosticPlanError, match="clock_identifier"):
        noncyclic_channel(clock_identifier="Clock!")


@pytest.mark.parametrize("rate", [0.0, -1.0, float("nan")])
def test_channel_rejects_bad_sample_rate(rate: float) -> None:
    """Non-positive or non-finite sampling rates are rejected."""
    with pytest.raises(DiagnosticPlanError, match="sample_rate_hz"):
        noncyclic_channel(sample_rate_hz=rate)


@pytest.mark.parametrize("frequency", [-1.0, float("inf")])
def test_channel_rejects_bad_signal_frequency(frequency: float) -> None:
    """Negative or non-finite signal frequencies are rejected."""
    with pytest.raises(DiagnosticPlanError, match="max_signal_frequency_hz"):
        noncyclic_channel(max_signal_frequency_hz=frequency)


def test_channel_rejects_evidence_key_mismatch() -> None:
    """Missing and extra evidence slots are both rejected."""
    bindings = dict(NONCYCLIC_BINDINGS)
    del bindings["coordinate_frame"]
    bindings["surprise"] = "x"
    with pytest.raises(
        DiagnosticPlanError,
        match=r"missing=\['coordinate_frame'\].*extra=\['surprise'\]",
    ):
        noncyclic_channel(evidence_bindings=bindings)


def test_channel_rejects_empty_evidence_statement() -> None:
    """An empty evidence statement is rejected."""
    bindings = dict(NONCYCLIC_BINDINGS)
    bindings["quality"] = ""
    with pytest.raises(DiagnosticPlanError, match="quality"):
        noncyclic_channel(evidence_bindings=bindings)


def test_channel_rejects_clock_binding_mismatch() -> None:
    """The clock evidence slot must reference the bound clock."""
    bindings = dict(NONCYCLIC_BINDINGS)
    bindings["clock_epoch"] = "clk_other"
    with pytest.raises(DiagnosticPlanError, match="must reference the bound clock"):
        noncyclic_channel(evidence_bindings=bindings)


def test_channel_rejects_non_synthetic() -> None:
    """No channel in this repository may claim to be real."""
    with pytest.raises(DiagnosticPlanError, match="synthetic"):
        noncyclic_channel(synthetic=False)


def test_channel_exposes_observability_class() -> None:
    """The class property resolves through the embedded catalogue."""
    assert channel_thermal().observability_class is (
        ObservabilityClass.NONCYCLIC_FEATURE
    )


def test_plan_rejects_unsorted_channels() -> None:
    """Channels must be unique and sorted by identifier."""
    with pytest.raises(DiagnosticPlanError, match=r"plan\.channels"):
        DiagnosticPlan(
            identifier="hybrid_reference_plan",
            binding=CATALOGUE_BINDING,
            clocks=(clock_facility(), clock_shot(), clock_simulation()),
            frames=REFERENCE_FRAMES,
            clock_relations=CLOCK_RELATIONS,
            frame_transformations=REFERENCE_TRANSFORMATIONS,
            clock_topology=CLOCK_TOPOLOGY,
            channels=(
                channel_neutron_flux(),
                channel_thermal(),
                channel_oscillator(),
            ),
            deferrals=(),
        )


@pytest.mark.parametrize("start", [float("nan"), float("inf")])
def test_channel_rejects_bad_acquisition_start(start: float) -> None:
    """A non-finite acquisition start is rejected."""
    with pytest.raises(DiagnosticPlanError, match="acquisition_start_s"):
        noncyclic_channel(acquisition_start_s=start)


@pytest.mark.parametrize("duration", [0.0, -1.0, float("nan")])
def test_channel_rejects_bad_acquisition_duration(duration: float) -> None:
    """A non-positive acquisition duration is rejected."""
    with pytest.raises(DiagnosticPlanError, match="acquisition_duration_s"):
        noncyclic_channel(acquisition_duration_s=duration)


@pytest.mark.parametrize("count", [0, -3, True])
def test_channel_rejects_bad_element_count(count: object) -> None:
    """A non-integer or sub-unit element count is rejected."""
    with pytest.raises(DiagnosticPlanError, match="element_count"):
        noncyclic_channel(element_count=count)
