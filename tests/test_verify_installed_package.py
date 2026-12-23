# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — real installed artifact consumer tests

"""Exercise isolated wheel consumers and concrete installed-artifact faults."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import shutil
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from preflight import GateResult, run_command_gate
from verify_installed_package import verify_installation

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools/verify_installed_package.py"
PACKAGE_VERSION = importlib.metadata.version("scpn-fusion-fission-hybrid-core")


@dataclass(frozen=True, slots=True)
class Runtime:
    """One actual independent interpreter, external cwd and installed wheel hash."""

    environment: Path
    external: Path
    wheel_sha256: str


def _site(runtime: Runtime) -> Path:
    """Locate site-packages in the declared Linux CPython environment profile."""
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    return runtime.environment / "lib" / version / "site-packages"


@pytest.fixture(scope="module")
def runtimes(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, Runtime]]:
    """Build current inputs and install measured independent base/CAD profiles."""
    root = tmp_path_factory.mktemp("isolated-wheel-consumers")
    external = root / "external"
    external.mkdir()
    uv = str(Path(sys.executable).with_name("uv"))
    with pytest.MonkeyPatch.context() as controls:
        controls.delenv("PYTHONPATH", raising=False)
        for key in (
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "NUMBA_NUM_THREADS",
            "VTK_SMP_MAX_THREADS",
        ):
            controls.setenv(key, "1")
        built = run_command_gate("current-wheel", ["make", "build", "UV=" + uv], REPO)
        assert built.passed, built.detail
        wheels = list((REPO / "build/distributions").glob("*.whl"))
        assert len(wheels) == 1
        wheel = wheels[0]
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        actual = {}
        for profile in ("base", "cad"):
            environment = root / profile
            command = [
                "/usr/bin/env",
                "UV_PROJECT_ENVIRONMENT=" + str(environment),
                uv,
                "sync",
                "--locked",
                "--no-default-groups",
                "--no-editable",
                "--python",
                sys.executable,
            ]
            if profile == "cad":
                command.extend(["--extra", "cad"])
            synced = run_command_gate("locked-runtime", command, REPO)
            assert synced.passed, synced.detail
            installed = run_command_gate(
                "exact-wheel",
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "--python",
                    str(environment / "bin/python"),
                    "install",
                    "--no-index",
                    "--no-deps",
                    "--force-reinstall",
                    "--require-hashes",
                    "scpn-fusion-fission-hybrid-core @ "
                    + wheel.as_uri()
                    + "#sha256="
                    + digest,
                ],
                REPO,
            )
            assert installed.passed, installed.detail
            measured = run_command_gate(
                "measurement-tool",
                [
                    uv,
                    "--no-config",
                    "pip",
                    "install",
                    "--offline",
                    "--no-deps",
                    "--python",
                    str(environment / "bin/python"),
                    "coverage==" + importlib.metadata.version("coverage"),
                ],
                REPO,
            )
            assert measured.passed, measured.detail
            actual[profile] = Runtime(environment, external, digest)
        yield actual


def _command(
    runtime: Runtime,
    *,
    source: Path = REPO,
    profile: str = "base",
    digest: str | None = None,
    flags: tuple[str, ...] = ("-I",),
    output: Path | None = None,
) -> list[str]:
    """Return the isolated call of the shipped checker with subprocess coverage."""
    command = [
        str(runtime.environment / "bin/python"),
        *flags,
        "-m",
        "coverage",
        "run",
        "--rcfile=" + str(REPO / "pyproject.toml"),
        # The child runs in an external directory: write its data next to the
        # parent's, in parallel mode, so the run is combined into the repository
        # report instead of landing in that directory.
        "--data-file=" + str(REPO / "build/coverage/.coverage"),
        "--parallel-mode",
        "--source=" + str(REPO / "tools"),
        str(SCRIPT),
        "--source-root",
        str(source),
        "--environment",
        str(runtime.environment),
        "--wheel-sha256",
        digest or runtime.wheel_sha256,
        "--profile",
        profile,
    ]
    if output is not None:
        command.extend(["--output", str(output)])
    return command


def _run(runtime: Runtime, *, cwd: Path | None = None, **options: Any) -> GateResult:
    """Execute the shipped checker, outside the repository unless told otherwise."""
    command = _command(runtime, **options)
    return run_command_gate(
        "isolated-installed-consumer", command, cwd or runtime.external
    )


@pytest.fixture
def source(tmp_path: Path) -> Path:
    """Copy expected source inputs before a fault; canonical source stays untouched."""
    for name in ("README.md", "uv.lock", "reactor-domain.json"):
        shutil.copyfile(REPO / name, tmp_path / name)
    shutil.copytree(
        REPO / "src",
        tmp_path / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"),
    )
    return tmp_path


@contextmanager
def _changed(path: Path, payload: bytes | None) -> Iterator[None]:
    """Apply one real fault to a test-owned installed file and restore its bytes."""
    original = path.read_bytes()
    try:
        if payload is None:
            path.unlink()
        else:
            path.write_bytes(payload)
        yield
    finally:
        path.write_bytes(original)


@pytest.mark.parametrize("profile", ["base", "cad"])
def test_actual_installed_public_entry_points(
    runtimes: dict[str, Runtime], tmp_path: Path, profile: str
) -> None:
    """Real wheel imports exercise replay, physics, geometry and optional CAD."""
    output = tmp_path / "evidence.json"
    result = _run(runtimes[profile], profile=profile, output=output)
    assert result.passed, result.detail
    record = json.loads(output.read_text())
    assert record["wheel_sha256"] == runtimes[profile].wheel_sha256
    assert record["geometry_bodies"] == 8
    assert record["negative_efficiency"] < 0
    assert not record["continuous_supported_ratio"].is_integer()
    if profile == "cad":
        assert record["cad_bodies"] == 8
        assert record["step_bytes"] > 0
        assert record["backend_versions"]
    else:
        assert "cad" in record["cad_refusal"].lower()
        assert len(record["installed_versions"]) == 3  # two runtime packages + coverage


def test_stdout_entry_point(runtimes: dict[str, Runtime]) -> None:
    """The ordinary stdout consumer path succeeds without an output file."""
    result = _run(runtimes["base"])
    assert result.passed, result.detail


def test_public_function_refuses_nonisolated_authoring_runtime() -> None:
    """The callable boundary requires isolation before consuming public surfaces."""
    with pytest.raises(ValueError, match="isolated interpreter"):
        verify_installation(REPO, Path(sys.prefix), "0" * 64, "base")


@pytest.mark.parametrize(
    "boundary",
    ["source-cwd", "environment-cwd", "not-isolated", "bad-hash", "bad-profile"],
)
def test_real_context_refusals(runtimes: dict[str, Runtime], boundary: str) -> None:
    """Actual interpreter/cwd/argument boundaries fail before artifact consumption."""
    runtime = runtimes["base"]
    cwd = (
        REPO
        if boundary == "source-cwd"
        else runtime.environment
        if boundary == "environment-cwd"
        else runtime.external
    )
    result = _run(
        runtime,
        cwd=cwd,
        flags=() if boundary == "not-isolated" else ("-I",),
        digest="invalid" if boundary == "bad-hash" else None,
        profile="invalid" if boundary == "bad-profile" else "base",
    )
    assert not result.passed
    assert any(
        s in result.detail
        for s in ("cwd", "isolated", "hash invalid", "invalid choice")
    )


def test_ambient_source_path_is_rejected(runtimes: dict[str, Runtime]) -> None:
    """The clean launch contract refuses PYTHONPATH even with actual isolation."""
    ambient = ["/usr/bin/env", f"PYTHONPATH={REPO / 'src'}"]
    command = [*ambient, *_command(runtimes["base"])]
    result = run_command_gate("ambient-path", command, runtimes["base"].external)
    assert not result.passed
    assert "PYTHONPATH must be absent" in result.detail


@pytest.mark.parametrize(
    "fault",
    [
        "readme",
        "source-file",
        "kernel-version",
        "kernel-commit",
        "manifest-array",
        "duplicate-manifest",
    ],
)
def test_expected_source_or_pin_drift_refuses(
    runtimes: dict[str, Runtime], source: Path, fault: str
) -> None:
    """Changed expected source inputs cannot bless a mismatched installed wheel."""
    if fault in {"readme", "source-file"}:
        path = source / (
            "README.md"
            if fault == "readme"
            else "src/scpn_fusion_fission_hybrid_core/errors.py"
        )
        path.write_bytes(path.read_bytes() + b"\n# actual source drift\n")
    else:
        path = source / "reactor-domain.json"
        value = json.loads(path.read_text())
        if fault == "kernel-version":
            value["kernel_library"]["version"] = "0.0"
        elif fault == "kernel-commit":
            value["kernel_library"]["source_commit"] = "0" * 40
        if fault == "manifest-array":
            path.write_text("[]")
        elif fault == "duplicate-manifest":
            path.write_text('{"kernel_library":{},"kernel_library":{}}')
        else:
            path.write_text(json.dumps(value))
    result = _run(runtimes["base"], source=source)
    assert not result.passed
    assert any(s in result.detail for s in ("differs", "differ", "provenance"))


@pytest.mark.parametrize(
    "fault",
    [
        "receiver-marker",
        "kernel-marker",
        "receiver-version",
        "wheel-origin",
        "editable",
        "coverage-version",
    ],
)
def test_actual_installed_metadata_or_resource_fault_refuses(
    runtimes: dict[str, Runtime], fault: str
) -> None:
    """Concrete installed bytes and provenance faults fail the actual CLI."""
    runtime = runtimes["base"]
    site = _site(runtime)
    own = site / f"scpn_fusion_fission_hybrid_core-{PACKAGE_VERSION}.dist-info"
    if fault in {"receiver-marker", "kernel-marker"}:
        package = (
            "scpn_fusion_fission_hybrid_core"
            if fault == "receiver-marker"
            else "scpn_reactor_kernels"
        )
        path, payload = site / package / "py.typed", None
    elif fault in {"wheel-origin", "editable"}:
        path = own / "direct_url.json"
        value = json.loads(path.read_text())
        if fault == "editable":
            value["dir_info"] = {"editable": True}
        else:
            value["archive_info"]["hashes"]["sha256"] = "0" * 64
        payload = json.dumps(value).encode()
    else:
        path = (
            own / "METADATA"
            if fault == "receiver-version"
            else next(site.glob("coverage-*.dist-info/METADATA"))
        )
        text = path.read_text()
        version = (
            PACKAGE_VERSION
            if fault == "receiver-version"
            else importlib.metadata.version("coverage")
        )
        payload = text.replace("Version: " + version, "Version: 0.0").encode()
    with _changed(path, payload):
        result = _run(runtime)
    assert not result.passed
    assert any(s in result.detail for s in ("missing", "differs", "editable"))


def test_wrong_actual_environment_refuses(
    runtimes: dict[str, Runtime], source: Path
) -> None:
    """The interpreter prefix cannot be replaced by another declared environment."""
    runtime = runtimes["base"]
    mismatched = Runtime(source, runtime.external, runtime.wheel_sha256)
    command = [
        str(runtime.environment / "bin/python"),
        "-I",
        str(SCRIPT),
        "--source-root",
        str(REPO),
        "--environment",
        str(mismatched.environment),
        "--wheel-sha256",
        runtime.wheel_sha256,
        "--profile",
        "base",
    ]
    result = run_command_gate("wrong-environment", command, runtime.external)
    assert not result.passed
    assert "interpreter environment differs" in result.detail


def test_base_profile_refuses_real_cad_installation(
    runtimes: dict[str, Runtime],
) -> None:
    """An actual backend installation cannot masquerade as the no-CAD profile."""
    result = _run(runtimes["cad"])
    assert not result.passed
    assert "base profile contains CAD" in result.detail
