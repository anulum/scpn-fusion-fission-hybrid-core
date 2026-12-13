# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — managed environment lifecycle tests

"""Exercise real profile files, protected paths and actual interpreter boundaries."""

from __future__ import annotations

import importlib.metadata
import runpy
import shutil
import sys
from pathlib import Path

import pytest

from check_toolchain import (
    check_environment,
    load_profile,
    main,
    prepare_environment,
    validate_runtime,
)
from preflight import run_command_gate

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    """Copy the actual declared profile before making individual invalid inputs."""
    for name in ("pyproject.toml", ".python-version"):
        shutil.copyfile(REPO / name, tmp_path / name)
    return tmp_path


def _environment(root: Path, *, install_uv: bool = True) -> Path:
    """Create a real owned child interpreter with the same measurement tools."""
    environment = root / ".venv/qualified"
    prepare_environment(root, environment)
    uv = str(Path(sys.executable).with_name("uv"))
    created = run_command_gate(
        "real-environment",
        [uv, "--no-config", "venv", "--python", sys.executable, str(environment)],
        REPO,
    )
    assert created.passed, created.detail
    requirements = ["coverage==" + importlib.metadata.version("coverage")]
    if install_uv:
        requirements.append("uv==" + load_profile(REPO).uv_version)
    installed = run_command_gate(
        "measurement-tools",
        [
            uv,
            "--no-config",
            "pip",
            "install",
            "--offline",
            "--no-deps",
            "--python",
            str(environment / "bin/python"),
            *requirements,
        ],
        REPO,
    )
    assert installed.passed, installed.detail
    return environment


def _runtime(root: Path, environment: Path, mode: str) -> tuple[bool, str]:
    """Execute the actual shipped checker in the selected real child environment."""
    result = run_command_gate(
        "actual-runtime",
        [
            str(environment / "bin/python"),
            "-m",
            "coverage",
            "run",
            "--branch",
            "--source=tools",
            str(REPO / "tools/check_toolchain.py"),
            "--root",
            str(root),
            "--environment",
            str(environment),
            "--" + mode,
        ],
        REPO,
    )
    return result.passed, result.detail


def test_actual_qualified_runtime_matches_all_declared_identities() -> None:
    """The real interpreter and installed resolver satisfy the source profile."""
    profile = validate_runtime(REPO, Path(sys.prefix))
    assert profile == load_profile(REPO)
    check_environment(REPO, Path(sys.prefix))
    assert main(["--check"]) == 0
    assert main(["--runtime"]) == 0


def test_reservation_is_idempotent_and_does_not_create_an_environment(
    candidate: Path,
) -> None:
    """Only a new sibling owner record appears before the actual uv operation."""
    environment = candidate / ".venv/qualified"
    prepare_environment(candidate, environment)
    record = environment.with_name("qualified.owner.json")
    before = record.read_bytes()
    assert not environment.exists()
    prepare_environment(candidate, environment)
    assert record.read_bytes() == before
    assert main(["--root", str(candidate), "--prepare"]) == 0


@pytest.mark.parametrize("location", [".venv", "outside", ".venv/../outside"])
def test_original_and_external_paths_are_never_reserved(
    candidate: Path, location: str
) -> None:
    """Bootstrap preserves the original environment and its parent namespace."""
    with pytest.raises(ValueError, match=r"child of \.venv"):
        prepare_environment(candidate, candidate / location)
    assert not (candidate / ".venv").exists()


def test_unmanaged_existing_content_is_preserved(candidate: Path) -> None:
    """A directory name does not authorize synchronization of unknown contents."""
    environment = candidate / ".venv/qualified"
    environment.mkdir(parents=True)
    payload = environment / "owner-material"
    payload.write_bytes(b"retained pre-existing bytes")
    with pytest.raises(ValueError, match="existing unmanaged"):
        prepare_environment(candidate, environment)
    assert payload.read_bytes() == b"retained pre-existing bytes"
    assert not environment.with_name("qualified.owner.json").exists()


@pytest.mark.parametrize("alias", ["container", "environment", "record"])
def test_path_and_owner_aliases_refuse_before_writes(
    candidate: Path, alias: str
) -> None:
    """A redirected target or owner record never receives bootstrap writes."""
    foreign = candidate / "foreign"
    foreign.mkdir()
    environment = candidate / ".venv/qualified"
    if alias == "container":
        environment.parent.symlink_to(foreign, target_is_directory=True)
    else:
        environment.parent.mkdir()
        if alias == "environment":
            environment.symlink_to(foreign, target_is_directory=True)
        else:
            environment.with_name("qualified.owner.json").symlink_to(foreign)
    with pytest.raises(ValueError, match=r"alias|aliases"):
        prepare_environment(candidate, environment)
    assert list(foreign.iterdir()) == []


def test_wrong_or_stale_owner_record_is_not_adopted(candidate: Path) -> None:
    """Reservation and runtime verification both bind the exact owning profile."""
    environment = candidate / ".venv/qualified"
    prepare_environment(candidate, environment)
    record = environment.with_name("qualified.owner.json")
    record.write_text("unrelated owner record", encoding="utf-8")
    with pytest.raises(ValueError, match="profile differs"):
        prepare_environment(candidate, environment)
    with pytest.raises(ValueError, match="profile differs"):
        validate_runtime(candidate, environment)


@pytest.mark.parametrize("kind", ["directory", "file", "configuration-alias"])
def test_incomplete_managed_paths_refuse(candidate: Path, kind: str) -> None:
    """An owner record does not turn arbitrary content into a usable interpreter."""
    environment = candidate / ".venv/qualified"
    prepare_environment(candidate, environment)
    if kind == "file":
        environment.write_text("preserve", encoding="utf-8")
    else:
        environment.mkdir()
        if kind == "configuration-alias":
            (environment / "pyvenv.cfg").symlink_to(candidate / "pyproject.toml")
    with pytest.raises(ValueError, match="not a virtual environment"):
        prepare_environment(candidate, environment)


@pytest.mark.parametrize(
    ("file", "text", "message"),
    [
        (".python-version", "3.12", "three-component"),
        ("pyproject.toml", "[tool]\nuv = 1\n", "tool.uv table"),
        ("pyproject.toml", "[other]\nx = 1\n", "tool.uv table"),
        ("pyproject.toml", "[tool.uv]\nrequired-version = 1\n", "exact uv"),
        ("pyproject.toml", '[tool.uv]\nrequired-version = ">=0.13"\n', "exact uv"),
    ],
)
def test_ambiguous_profile_declarations_refuse(
    candidate: Path, file: str, text: str, message: str
) -> None:
    """Actual source declarations require exact parseable runtime identities."""
    (candidate / file).write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_profile(candidate)


def test_actual_runtime_accepts_an_owned_child_and_refuses_external_python(
    candidate: Path,
) -> None:
    """Preparation is repeatable, while another interpreter cannot impersonate it."""
    environment = _environment(candidate)
    prepare_environment(candidate, environment)
    with pytest.raises(ValueError, match="outside the managed"):
        validate_runtime(candidate, environment)
    passed, detail = _runtime(candidate, environment, "check")
    assert passed, detail


def test_real_interpreter_mismatch_is_detected(candidate: Path) -> None:
    """A declared patch version is checked against the actual running interpreter."""
    (candidate / ".python-version").write_text("3.12.13\n", encoding="utf-8")
    environment = _environment(candidate)
    passed, detail = _runtime(candidate, environment, "runtime")
    assert not passed
    assert "executing Python does not match" in detail


@pytest.mark.parametrize("installed", [True, False])
def test_real_resolver_mismatch_or_absence_is_detected(
    candidate: Path, *, installed: bool
) -> None:
    """Installed distribution metadata must match the declared exact uv version."""
    path = candidate / "pyproject.toml"
    path.write_text(
        path.read_text().replace(
            'required-version = "==0.13.13"', 'required-version = "==0.13.3"'
        )
    )
    environment = _environment(candidate, install_uv=installed)
    passed, detail = _runtime(candidate, environment, "check")
    assert not passed
    assert (
        "installed uv does not match" if installed else "metadata was found"
    ) in detail


def test_actual_script_entrypoint_uses_the_qualified_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The shipped command entry runs its real check with normal argument parsing."""
    monkeypatch.setattr(sys, "argv", ["check_toolchain.py", "--check"])
    with pytest.raises(SystemExit) as result:
        runpy.run_path(str(REPO / "tools/check_toolchain.py"), run_name="__main__")
    assert result.value.code == 0


def test_cli_refuses_missing_profile_without_creating_paths(tmp_path: Path) -> None:
    """Missing inputs produce a failure rather than an empty accepted environment."""
    assert main(["--root", str(tmp_path), "--prepare"]) == 1
    assert not (tmp_path / ".venv").exists()
