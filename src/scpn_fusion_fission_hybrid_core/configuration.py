# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — device configuration container

"""Device configuration container bound to the SPO reactor registry.

A :class:`DeviceConfiguration` composes a validated subcritical blanket
and neutron source under the single registry identifier this repository
owns. Strict subcriticality is a hard invariant; a multiplication factor
inside the documented criticality margin is flagged. Serialisation is
canonical (sorted keys, no NaN or infinity accepted anywhere) and the
SHA-256 digest of those bytes identifies the exact parameter set. The
registry binding is a data pin only — this package never imports SCPN
Phase Orchestrator code. Nothing here is a nuclear-safety,
criticality-safety, or licensing statement.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any, Final

from scpn_fusion_fission_hybrid_core.errors import DeviceConfigurationError
from scpn_fusion_fission_hybrid_core.parameters import (
    NeutronSource,
    SubcriticalBlanket,
)

OWNED_CONFIGURATIONS: Final = ("fusion_fission_hybrid",)
CRITICALITY_MARGIN_KEFF: Final = 0.98
HEX_DIGEST: Final = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class RegistryBinding:
    """Pin to one SPO reactor registry release.

    Parameters
    ----------
    version
        Registry release version; non-empty.
    digest_sha256
        Registry digest as 64 lowercase hexadecimal characters.

    Raises
    ------
    DeviceConfigurationError
        If either pin component is malformed.
    """

    version: str
    digest_sha256: str

    def __post_init__(self) -> None:
        """Validate the registry pin.

        Raises
        ------
        DeviceConfigurationError
            If either pin component is malformed.
        """
        if not self.version:
            raise DeviceConfigurationError("registry.version: must be non-empty")
        if HEX_DIGEST.fullmatch(self.digest_sha256) is None:
            raise DeviceConfigurationError(
                "registry.digest_sha256: must be 64 lowercase hexadecimal "
                f"characters, got {self.digest_sha256!r}"
            )


@dataclass(frozen=True, slots=True)
class ConsistencyFinding:
    """One internal-consistency finding on a device configuration.

    Parameters
    ----------
    field
        Dotted field path the finding refers to.
    message
        Human-readable statement of the inconsistency.
    """

    field: str
    message: str


@dataclass(frozen=True, slots=True)
class DeviceConfiguration:
    """Validated fusion-fission-hybrid device configuration.

    Parameters
    ----------
    identifier
        SPO registry configuration identifier; must be
        ``fusion_fission_hybrid``.
    blanket
        Validated subcritical blanket.
    source
        Validated fusion neutron source.
    registry
        Pin to the SPO reactor registry release the identifier belongs
        to.

    Raises
    ------
    DeviceConfigurationError
        If the identifier is not owned by this repository.
    """

    identifier: str
    blanket: SubcriticalBlanket
    source: NeutronSource
    registry: RegistryBinding

    def __post_init__(self) -> None:
        """Validate identifier ownership.

        Raises
        ------
        DeviceConfigurationError
            If the identifier is not owned by this repository.
        """
        if self.identifier not in OWNED_CONFIGURATIONS:
            raise DeviceConfigurationError(
                f"identifier: {self.identifier!r} is not owned by "
                f"SCPN-FUSION-FISSION-HYBRID-CORE; owned: "
                f"{OWNED_CONFIGURATIONS!r}"
            )

    def consistency_report(self) -> tuple[ConsistencyFinding, ...]:
        """Report physics-consistency findings without failing.

        Returns
        -------
        tuple of ConsistencyFinding
            Advisory findings from the documented estimates; empty when
            the multiplication factor keeps the documented margin to
            criticality. Findings are advisory instruments, not machine
            or safety claims.
        """
        findings: list[ConsistencyFinding] = []
        keff = self.blanket.k_effective
        if keff > CRITICALITY_MARGIN_KEFF:
            findings.append(
                ConsistencyFinding(
                    field="blanket.k_effective",
                    message=(
                        f"k_effective {keff:.4f} is inside the documented "
                        f"margin to criticality (> "
                        f"{CRITICALITY_MARGIN_KEFF:.2f})"
                    ),
                )
            )
        return tuple(findings)

    def to_record(self) -> dict[str, Any]:
        """Project the configuration to a JSON-serialisable record.

        Returns
        -------
        dict[str, Any]
            Nested record with every declared parameter.
        """
        return {
            "identifier": self.identifier,
            "blanket": {
                "k_effective": self.blanket.k_effective,
                "fertile_class": self.blanket.fertile_class,
            },
            "source": {
                "source_rate_per_s": self.source.source_rate_per_s,
            },
            "registry": {
                "version": self.registry.version,
                "digest_sha256": self.registry.digest_sha256,
            },
        }

    def canonical_bytes(self) -> bytes:
        """Serialise the configuration canonically.

        Returns
        -------
        bytes
            UTF-8 JSON with sorted keys, minimal separators, and a
            trailing newline; NaN and infinity are never emitted.
        """
        text = json.dumps(
            self.to_record(),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return (text + "\n").encode("utf-8")

    def digest_sha256(self) -> str:
        """Identify the exact parameter set.

        Returns
        -------
        str
            SHA-256 digest of :meth:`canonical_bytes` as lowercase hex.
        """
        return hashlib.sha256(self.canonical_bytes()).hexdigest()


def _require_mapping(
    record: dict[str, Any], field: str, known: frozenset[str]
) -> dict[str, Any]:
    """Return one required mapping field of a record.

    Parameters
    ----------
    record
        Parent mapping under inspection.
    field
        Key that must hold a mapping.
    known
        Exactly the members that the mapping may carry.

    Returns
    -------
    dict[str, Any]
        The nested mapping.

    Raises
    ------
    DeviceConfigurationError
        If the field is missing, is not a mapping or carries an unknown
        member.
    """
    value = record.get(field)
    if not isinstance(value, dict):
        raise DeviceConfigurationError(f"{field}: must be an object")
    unknown = sorted(set(value) - known)
    if unknown:
        raise DeviceConfigurationError(f"{field}: unknown fields {unknown!r}")
    return value


def _number(record: dict[str, Any], field: str) -> float:
    """Return one required real-number field of a record.

    Parameters
    ----------
    record
        Mapping under inspection.
    field
        Key that must hold a real number.

    Returns
    -------
    float
        The numeric value; booleans are rejected.

    Raises
    ------
    DeviceConfigurationError
        If the field is missing, not a real number or beyond the range of double
        precision.
    """
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise DeviceConfigurationError(f"{field}: must be a number, got {value!r}")
    try:
        return float(value)
    except OverflowError as exc:
        raise DeviceConfigurationError(
            f"{field}: must be within the range of double precision"
        ) from exc


def _string(record: dict[str, Any], field: str) -> str:
    """Return one required string field of a record.

    Parameters
    ----------
    record
        Mapping under inspection.
    field
        Key that must hold a string.

    Returns
    -------
    str
        The string value.

    Raises
    ------
    DeviceConfigurationError
        If the field is missing or not a string.
    """
    value = record.get(field)
    if not isinstance(value, str):
        raise DeviceConfigurationError(f"{field}: must be a string, got {value!r}")
    return value


def configuration_from_record(record: Any) -> DeviceConfiguration:
    """Build a validated configuration from a decoded record.

    Parameters
    ----------
    record
        Decoded JSON object in the shape produced by
        :meth:`DeviceConfiguration.to_record`.

    Returns
    -------
    DeviceConfiguration
        The fully validated configuration.

    Raises
    ------
    DeviceConfigurationError
        If the record shape or any value violates the model.
    """
    if not isinstance(record, dict):
        raise DeviceConfigurationError("record: must be an object")
    known = {"identifier", "blanket", "source", "registry"}
    unknown = sorted(set(record) - known)
    if unknown:
        raise DeviceConfigurationError(f"record: unknown fields {unknown!r}")
    blanket = _require_mapping(
        record, "blanket", frozenset({"k_effective", "fertile_class"})
    )
    source = _require_mapping(record, "source", frozenset({"source_rate_per_s"}))
    registry = _require_mapping(
        record, "registry", frozenset({"version", "digest_sha256"})
    )
    return DeviceConfiguration(
        identifier=_string(record, "identifier"),
        blanket=SubcriticalBlanket(
            k_effective=_number(blanket, "k_effective"),
            fertile_class=_string(blanket, "fertile_class"),
        ),
        source=NeutronSource(
            source_rate_per_s=_number(source, "source_rate_per_s"),
        ),
        registry=RegistryBinding(
            version=_string(registry, "version"),
            digest_sha256=_string(registry, "digest_sha256"),
        ),
    )


def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Assemble a JSON object while refusing duplicate members.

    Parameters
    ----------
    pairs
        Key-value pairs in document order.

    Returns
    -------
    dict[str, Any]
        The assembled object.

    Raises
    ------
    DeviceConfigurationError
        If any key occurs more than once.
    """
    record: dict[str, Any] = {}
    for key, value in pairs:
        if key in record:
            raise DeviceConfigurationError(
                f"record: duplicate member {key!r} is rejected"
            )
        record[key] = value
    return record


def configuration_from_bytes(data: bytes) -> DeviceConfiguration:
    """Build a validated configuration from canonical JSON bytes.

    Parameters
    ----------
    data
        UTF-8 JSON document exactly as
        :meth:`DeviceConfiguration.canonical_bytes` emits it. NaN and
        infinity literals, whole numbers beyond the range of double
        precision and duplicate members are rejected, and so is any
        document whose bytes differ from the canonical serialisation of
        the object it describes.

    Returns
    -------
    DeviceConfiguration
        The fully validated configuration.

    Raises
    ------
    DeviceConfigurationError
        If the document is not valid strict JSON, nests deeper than the
        decoder can follow, carries a duplicate member, violates the
        model, or is not canonical.
    """

    def _reject_constant(literal: str) -> float:
        raise DeviceConfigurationError(
            f"record: non-finite JSON literal {literal!r} is rejected"
        )

    def _whole_number(literal: str) -> int:
        if math.isinf(float(literal)):
            raise DeviceConfigurationError(
                "record: a whole number beyond double precision is rejected"
            )
        return int(literal)

    try:
        record = json.loads(
            data.decode("utf-8"),
            parse_constant=_reject_constant,
            parse_int=_whole_number,
            object_pairs_hook=_reject_duplicates,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeviceConfigurationError(f"record: invalid JSON document: {exc}") from exc
    except RecursionError as exc:
        raise DeviceConfigurationError("record: JSON nesting is too deep") from exc
    parsed = configuration_from_record(record)
    if parsed.canonical_bytes() != data:
        raise DeviceConfigurationError("record: non-canonical document is rejected")
    return parsed
