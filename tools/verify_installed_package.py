# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — isolated installed wheel consumer

"""Consume a specific installed wheel outside its source and environment trees."""

from __future__ import annotations

import argparse
import email
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
import re
import sys
import tomllib
from dataclasses import replace
from pathlib import Path
from typing import Any

from scpn_fusion_fission_hybrid_core import DeviceConfiguration, DeviceGeometry


def _require(*, condition: bool, message: str) -> None:
    """Refuse an actual consumer mismatch without assert-based runtime checks."""
    if not condition:
        raise ValueError(message)


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Decode provenance objects without silently shadowing duplicate fields."""
    value: dict[str, Any] = {}
    for key, item in pairs:
        _require(
            condition=key not in value, message="duplicate provenance field: " + key
        )
        value[key] = item
    return value


def _object(text: str) -> dict[str, Any]:
    """Read one actual metadata object, rejecting malformed/non-object inputs."""
    value = json.loads(text, object_pairs_hook=_unique)
    _require(condition=isinstance(value, dict), message="provenance object required")
    return dict(value)


def _context(source: Path, environment: Path) -> None:
    """Require the real isolated interpreter and an external working directory."""
    _require(
        condition=sys.flags.isolated == 1, message="isolated interpreter (-I) required"
    )
    _require(
        condition=not os.environ.get("PYTHONPATH"), message="PYTHONPATH must be absent"
    )
    _require(
        condition=Path(sys.prefix).resolve() == environment,
        message="interpreter environment differs",
    )
    cwd = Path.cwd().resolve()
    _require(
        condition=not cwd.is_relative_to(source),
        message="consumer cwd is inside source checkout",
    )
    _require(
        condition=not cwd.is_relative_to(environment),
        message="consumer cwd is inside environment",
    )


def _package_files(directory: Path) -> dict[str, bytes]:
    """Read the maintained Python files and typed marker, refusing file aliases."""
    files = {}
    for path in directory.rglob("*"):
        if path.suffix == ".py" or path.name == "py.typed":
            _require(
                condition=not path.is_symlink(),
                message="package resource alias refused",
            )
            files[str(path.relative_to(directory))] = path.read_bytes()
    return files


def _receiver(source: Path, environment: Path, wheel_sha256: str) -> dict[str, object]:
    """Verify the installed receiver's artifact, metadata and actual package bytes."""
    import scpn_fusion_fission_hybrid_core as api

    installed = Path(api.__file__).resolve().parent
    _require(
        condition=installed.is_relative_to(environment),
        message="receiver import outside environment",
    )
    distribution = importlib.metadata.distribution("scpn-fusion-fission-hybrid-core")
    _require(
        condition=distribution.version == api.__version__,
        message="receiver version differs",
    )
    origin = _object(distribution.read_text("direct_url.json") or "{}")
    _require(
        condition=not origin.get("dir_info", {}).get("editable"),
        message="editable receiver refused",
    )
    _require(
        condition=origin.get("archive_info", {}).get("hashes", {}).get("sha256")
        == wheel_sha256,
        message="installed receiver wheel hash differs",
    )
    expected = _package_files(source / "src/scpn_fusion_fission_hybrid_core")
    actual = _package_files(installed)
    _require(condition="py.typed" in actual, message="receiver py.typed missing")
    _require(
        condition=actual == expected,
        message="receiver package resources differ from source",
    )
    readme = (source / "README.md").read_text(encoding="utf-8")
    _require(
        condition=email.message_from_string(
            distribution.read_text("METADATA") or ""
        ).get_payload()
        == readme,
        message="installed README differs",
    )
    return {
        "receiver_path": str(installed),
        "receiver_version": distribution.version,
        "wheel_sha256": wheel_sha256,
        "package_files": {k: hashlib.sha256(v).hexdigest() for k, v in actual.items()},
        "readme_sha256": hashlib.sha256(readme.encode()).hexdigest(),
    }


def _kernel(source: Path, environment: Path) -> dict[str, object]:
    """Bind real KERNELS imports, typed marker and immutable installed Git origin."""
    import scpn_reactor_kernels

    location = Path(scpn_reactor_kernels.__file__).resolve().parent
    _require(
        condition=location.is_relative_to(environment),
        message="KERNELS import outside environment",
    )
    marker = location / "py.typed"
    _require(
        condition=marker.is_file() and not marker.is_symlink(),
        message="KERNELS py.typed missing",
    )
    pin = _object((source / "reactor-domain.json").read_text())["kernel_library"]
    distribution = importlib.metadata.distribution("scpn-reactor-kernels")
    _require(
        condition=distribution.version == pin["version"],
        message="KERNELS version differs",
    )
    origin = _object(distribution.read_text("direct_url.json") or "{}")
    _require(
        condition=origin.get("vcs_info", {}).get("commit_id") == pin["source_commit"],
        message="KERNELS source commit differs",
    )
    return {"kernel_path": str(location), "kernel_origin": origin}


def _normalised(value: str) -> str:
    """Normalise distribution names using the Python package identity contract."""
    return re.sub(r"[-_.]+", "-", value).lower()


def _versions(source: Path) -> dict[str, str]:
    """Require every installed distribution to retain its declared locked version."""
    lock = tomllib.loads((source / "uv.lock").read_text())
    expected = {_normalised(p["name"]): p.get("version") for p in lock["package"]}
    actual = {}
    for distribution in importlib.metadata.distributions():
        name = _normalised(distribution.metadata["Name"])
        _require(
            condition=name in expected,
            message="unlocked installed distribution: " + name,
        )
        _require(
            condition=expected[name] is None or expected[name] == distribution.version,
            message="installed dependency version differs: " + name,
        )
        actual[name] = distribution.version
    return actual


def _analytic() -> tuple[DeviceConfiguration, DeviceGeometry, dict[str, object]]:
    """Exercise the public analytic/geometry APIs and documented refusal semantics."""
    import scpn_fusion_fission_hybrid_core as api

    configuration = api.DeviceConfiguration(
        identifier="fusion_fission_hybrid",
        blanket=api.SubcriticalBlanket(k_effective=0.9, fertile_class="thorium"),
        source=api.NeutronSource(source_rate_per_s=1e19),
        registry=api.RegistryBinding(version="1.0.0", digest_sha256="0" * 64),
    )
    payload = configuration.canonical_bytes()
    _require(
        condition=api.configuration_from_bytes(payload).canonical_bytes() == payload,
        message="configuration canonical replay differs",
    )
    inputs = api.HybridInputs(1.0, 2.0, 2.0, 0.5, 0.25, 0.4)
    physics = api.level0_physics(configuration, inputs)
    _require(
        condition=physics.configuration_digest_sha256
        == hashlib.sha256(payload).hexdigest(),
        message="physics configuration binding differs",
    )
    _require(
        condition=physics.digest_sha256()
        == hashlib.sha256(physics.canonical_bytes()).hexdigest(),
        message="physics canonical digest differs",
    )
    point = physics.operating_point
    _require(
        condition=math.isclose(point.fissile_production_per_s, 1e19),
        message="breeding rate differs",
    )
    _require(
        condition=not point.supported_fission_reactors.is_integer(),
        message="power ratio was rounded",
    )
    low_q = api.level0_physics(configuration, replace(inputs, engineering_q=0.1))
    _require(
        condition=low_q.operating_point.hybrid_electrical_efficiency < 0,
        message="efficiency clipped",
    )
    refusal = None
    try:
        api.SubcriticalBlanket(k_effective=1.0, fertile_class="thorium")
    except api.DeviceConfigurationError as exc:
        refusal = str(exc)
    _require(
        condition=refusal is not None and "k_effective" in refusal,
        message="invalid blanket accepted",
    )
    geometry = api.DeviceGeometry(
        60.0, 20.0, 2.0, 1.0, 2.0, 30.0, 2.0, 25.0, 2.0, 200.0
    )
    model = api.build_device_model(configuration, geometry, 32)
    _require(
        condition=tuple(m.name for m in model.meshes) == api.BODY_NAMES,
        message="geometry bodies differ",
    )
    _require(
        condition="cadquery" not in sys.modules,
        message="optional backend imported eagerly",
    )
    return (
        configuration,
        geometry,
        {
            "configuration_digest": configuration.digest_sha256(),
            "level0_digest": physics.digest_sha256(),
            "geometry_digest": model.digest_sha256(),
            "geometry_bodies": len(model.meshes),
            "continuous_supported_ratio": point.supported_fission_reactors,
            "negative_efficiency": low_q.operating_point.hybrid_electrical_efficiency,
        },
    )


def _optional(
    configuration: DeviceConfiguration, geometry: DeviceGeometry, profile: str
) -> dict[str, object]:
    """Exercise real optional-backend absence or actual B-rep and STEP production."""
    import scpn_fusion_fission_hybrid_core as api

    if profile == "base":
        _require(
            condition=importlib.util.find_spec("cadquery") is None,
            message="base profile contains CAD",
        )
        _require(
            condition=importlib.util.find_spec("gmsh") is None,
            message="base profile contains Gmsh",
        )
        refusal = None
        try:
            api.build_device_cad(configuration, geometry, 32)
        except api.DeviceGeometryError as exc:
            refusal = str(exc)
        _require(
            condition=refusal is not None and "cad" in refusal.lower(),
            message="absent CAD accepted",
        )
        return {"cad_refusal": refusal}
    cad = api.build_device_cad(configuration, geometry, 32)
    _require(condition=len(cad.bodies) == 8, message="CAD bodies differ")
    _require(
        condition=cad.step_data.startswith(b"ISO-10303-21;"),
        message="STEP format differs",
    )
    _require(
        condition=hashlib.sha256(cad.step_data).hexdigest() == cad.step_sha256,
        message="STEP digest differs",
    )
    return {
        "cad_bodies": len(cad.bodies),
        "backend_versions": cad.backend_versions,
        "step_bytes": len(cad.step_data),
        "step_sha256": cad.step_sha256,
    }


def verify_installation(
    source: Path, environment: Path, wheel_sha256: str, profile: str
) -> dict[str, object]:
    """Verify a real installed artifact and consume its current public surfaces.

    Parameters
    ----------
    source
        Expected source inputs.
    environment
        Actual independent installed environment.
    wheel_sha256
        SHA-256 of the exact wheel installed, not a source-directory origin.
    profile
        Base without optional backends, or CAD with the actual pinned backends.

    Returns
    -------
    dict[str, object]
        Actual provenance, dependency versions and public result identities.
    """
    source, environment = source.resolve(), environment.resolve()
    _context(source, environment)
    _require(
        condition=re.fullmatch(r"[0-9a-f]{64}", wheel_sha256) is not None,
        message="wheel hash invalid",
    )
    _require(condition=profile in {"base", "cad"}, message="consumer profile invalid")
    record = _receiver(source, environment, wheel_sha256)
    record.update(_kernel(source, environment))
    record["installed_versions"] = _versions(source)
    configuration, geometry, analytic = _analytic()
    record.update(analytic)
    record.update(_optional(configuration, geometry, profile))
    record.update(profile=profile, python=sys.version, cwd=str(Path.cwd()))
    return record


def main(argv: list[str] | None = None) -> int:
    """Run the isolated artifact consumer and emit its actual evidence.

    Parameters
    ----------
    argv
        Explicit arguments, or the actual script command arguments.

    Returns
    -------
    int
        Zero only after provenance, resources and public behaviour are exercised.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--wheel-sha256", required=True)
    parser.add_argument("--profile", choices=("base", "cad"), required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        record = verify_installation(
            args.source_root, args.environment, args.wheel_sha256, args.profile
        )
        payload = json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n"
        if args.output is None:
            print(payload, end="")
        else:
            args.output.write_text(payload, encoding="utf-8")
    except (
        OSError,
        ValueError,
        KeyError,
        ImportError,
        importlib.metadata.PackageNotFoundError,
    ) as exc:
        print(f"installed-consumer: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
