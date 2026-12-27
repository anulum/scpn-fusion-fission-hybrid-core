# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — device configuration container tests

"""Every branch of the device configuration container and its parsers.

All parameter sets in this module are synthetic fixtures; none describes
any real machine.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from typing import Any

import pytest

from scpn_fusion_fission_hybrid_core.configuration import (
    DeviceConfiguration,
    RegistryBinding,
    configuration_from_bytes,
    configuration_from_record,
)
from scpn_fusion_fission_hybrid_core.errors import DeviceConfigurationError
from scpn_fusion_fission_hybrid_core.parameters import (
    NeutronSource,
    SubcriticalBlanket,
)

REGISTRY = RegistryBinding(version="1.0.0", digest_sha256="0" * 64)


def synthetic_configuration(
    identifier: str = "fusion_fission_hybrid",
    k_effective: float = 0.9,
) -> DeviceConfiguration:
    """Build a valid synthetic configuration with optional overrides."""
    return DeviceConfiguration(
        identifier=identifier,
        blanket=SubcriticalBlanket(
            k_effective=k_effective,
            fertile_class="thorium",
        ),
        source=NeutronSource(source_rate_per_s=1.0e18),
        registry=REGISTRY,
    )


def test_registry_binding_rejects_bad_pins() -> None:
    """Malformed registry pins are rejected."""
    with pytest.raises(DeviceConfigurationError, match=r"registry\.version"):
        RegistryBinding(version="", digest_sha256="0" * 64)
    with pytest.raises(DeviceConfigurationError, match=r"registry\.digest_sha256"):
        RegistryBinding(version="1.0.0", digest_sha256="ZZ")


def test_owned_identifier_constructs() -> None:
    """The owned identifier constructs with a margined blanket."""
    assert synthetic_configuration().identifier == "fusion_fission_hybrid"


def test_unowned_identifier_is_rejected() -> None:
    """Identifiers outside this repository's ownership are rejected."""
    with pytest.raises(DeviceConfigurationError, match="not owned"):
        synthetic_configuration("beam_target")


def test_consistency_report_clean_and_finding() -> None:
    """The report is empty with margin and precise inside the margin."""
    assert synthetic_configuration().consistency_report() == ()
    tight = synthetic_configuration(k_effective=0.995)
    findings = tight.consistency_report()
    assert [finding.field for finding in findings] == ["blanket.k_effective"]
    assert findings[0].message == (
        "k_effective 0.9950 is inside the documented margin to criticality (> 0.98)"
    )


@pytest.mark.parametrize(("k_effective", "count"), [(0.98, 0), (0.9801, 1)])
def test_the_limit_of_the_margin_draws_no_finding(
    k_effective: float, count: int
) -> None:
    """Exactly 0.98 keeps the documented margin, 0.9801 does not."""
    configuration = synthetic_configuration(k_effective=k_effective)
    assert len(configuration.consistency_report()) == count


def test_canonical_round_trip_and_digest() -> None:
    """Canonical bytes round-trip losslessly and digest deterministically."""
    configuration = synthetic_configuration()
    data = configuration.canonical_bytes()
    assert data.endswith(b"\n")
    restored = configuration_from_bytes(data)
    assert restored == configuration
    expected = hashlib.sha256(data).hexdigest()
    assert configuration.digest_sha256() == expected


def test_from_record_round_trip() -> None:
    """The owned configuration round-trips through records."""
    configuration = synthetic_configuration()
    assert configuration_from_record(configuration.to_record()) == configuration


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda _: "not-a-dict", "record: must be an object"),
        (lambda r: {**r, "extra": 1}, "unknown fields"),
        (lambda r: {**r, "blanket": None}, "blanket: must be an object"),
        (lambda r: {**r, "source": []}, "source: must be an object"),
        (lambda r: {**r, "registry": 7}, "registry: must be an object"),
        (lambda r: {**r, "identifier": 3}, "identifier: must be a string"),
    ],
)
def test_from_record_shape_violations(mutate: Any, fragment: str) -> None:
    """Each record-shape violation is rejected with a precise message."""
    record = synthetic_configuration().to_record()
    with pytest.raises(DeviceConfigurationError, match=fragment):
        configuration_from_record(mutate(record))


def test_from_record_field_type_violations() -> None:
    """Nested field-type violations name the offending field."""
    record = synthetic_configuration().to_record()
    record["blanket"]["k_effective"] = "high"
    with pytest.raises(DeviceConfigurationError, match="k_effective: must be"):
        configuration_from_record(record)
    record = synthetic_configuration().to_record()
    record["blanket"]["k_effective"] = True
    with pytest.raises(DeviceConfigurationError, match="k_effective: must be"):
        configuration_from_record(record)
    record = synthetic_configuration().to_record()
    record["blanket"]["fertile_class"] = 5
    with pytest.raises(
        DeviceConfigurationError, match="fertile_class: must be a string"
    ):
        configuration_from_record(record)
    record = synthetic_configuration().to_record()
    record["registry"]["version"] = None
    with pytest.raises(DeviceConfigurationError, match="version: must be a string"):
        configuration_from_record(record)


def test_from_bytes_rejects_invalid_documents() -> None:
    """Invalid UTF-8, invalid JSON, and non-finite literals are rejected."""
    with pytest.raises(DeviceConfigurationError, match="invalid JSON document"):
        configuration_from_bytes(b"\xff\xfe")
    with pytest.raises(DeviceConfigurationError, match="invalid JSON document"):
        configuration_from_bytes(b"{not json")
    record = synthetic_configuration().to_record()
    text = json.dumps(record).replace("0.9", "NaN", 1)
    with pytest.raises(DeviceConfigurationError, match="non-finite JSON literal"):
        configuration_from_bytes(text.encode("utf-8"))


def test_integer_accepted_where_number_expected() -> None:
    """Integral JSON numbers are accepted for real-valued fields."""
    record = synthetic_configuration().to_record()
    record["source"]["source_rate_per_s"] = 10**18
    restored = configuration_from_record(record)
    assert restored.source.source_rate_per_s == 1.0e18


def test_configuration_from_bytes_rejects_duplicate_members() -> None:
    """A repeated member is refused, not resolved by last-wins."""
    data = synthetic_configuration().canonical_bytes()
    first = b'"identifier":"fusion_fission_hybrid",'
    assert data.count(first) == 1
    with pytest.raises(DeviceConfigurationError, match="duplicate member"):
        configuration_from_bytes(data.replace(first, first + first))


def test_configuration_from_bytes_rejects_nested_or_second_duplicates() -> None:
    """The duplicate refusal holds for every member position."""
    data = synthetic_configuration().canonical_bytes()
    nested = b'"registry":{'
    assert data.count(nested) == 1
    with pytest.raises(DeviceConfigurationError, match="duplicate member"):
        configuration_from_bytes(data.replace(nested, nested + b'"version":"9.9.9",'))


@pytest.mark.parametrize(
    "transform",
    [
        lambda record: json.dumps(record, indent=2, sort_keys=True) + "\n",
        lambda record: json.dumps(record, separators=(",", ":")) + "\n",
        lambda record: json.dumps(record, sort_keys=True, separators=(",", ":")),
    ],
    ids=["indented", "unsorted", "no-trailing-newline"],
)
def test_configuration_from_bytes_rejects_non_canonical_documents(
    transform: Callable[[dict[str, Any]], str],
) -> None:
    """A valid document in any non-canonical byte form is refused."""
    record = dict(reversed(synthetic_configuration().to_record().items()))
    data = transform(record).encode("utf-8")
    assert configuration_from_record(json.loads(data)) == synthetic_configuration()
    with pytest.raises(DeviceConfigurationError, match="non-canonical document"):
        configuration_from_bytes(data)


def test_configuration_from_bytes_rejects_another_spelling_of_a_real_field() -> None:
    """Bytes must carry the canonical real spelling."""
    data = synthetic_configuration().canonical_bytes()
    canonical = b'"k_effective":0.9'
    assert data.count(canonical) == 1
    with pytest.raises(DeviceConfigurationError, match="non-canonical document"):
        configuration_from_bytes(data.replace(canonical, canonical + b"0"))


def test_a_nested_object_names_its_unknown_member() -> None:
    """The refusal says which object carries the member and what it is called."""
    record = synthetic_configuration().to_record()
    record["registry"]["zz"] = 1
    with pytest.raises(DeviceConfigurationError) as refusal:
        configuration_from_record(record)
    assert str(refusal.value) == "registry: unknown fields ['zz']"
