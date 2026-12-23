# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — managed development environment boundary

"""Prepare a separate managed environment without replacing an existing one."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ToolchainProfile:
    """Exact interpreter and resolver identities declared by this repository.

    Parameters
    ----------
    python_version, uv_version
        Three-component versions required for the managed development profile.
    """

    python_version: str
    uv_version: str


def load_profile(root: Path) -> ToolchainProfile:
    """Read the actual interpreter declaration and exact resolver constraint.

    Parameters
    ----------
    root
        Repository containing .python-version and pyproject.toml.

    Returns
    -------
    ToolchainProfile
        Validated exact versions; missing or ambiguous declarations refuse.
    """
    python = (root / ".python-version").read_text(encoding="utf-8").strip()
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    tool = data.get("tool")
    if not isinstance(tool, dict) or not isinstance(uv := tool.get("uv"), dict):
        raise ValueError("tool.uv table required")
    required = uv.get("required-version")
    if not re.fullmatch(r"\d+\.\d+\.\d+", python):
        raise ValueError("exact three-component Python version required")
    if not isinstance(required, str) or not re.fullmatch(r"==\d+\.\d+\.\d+", required):
        raise ValueError("exact uv required-version constraint required")
    return ToolchainProfile(python, required.removeprefix("=="))


def _paths(root: Path, environment: Path) -> tuple[Path, Path]:
    """Require an ordinary child of .venv, preserving the original environment."""
    root = root.absolute()
    target = environment.absolute()
    container = root / ".venv"
    if (
        ".." in root.parts
        or ".." in target.parts
        or target == container
        or not target.is_relative_to(container)
    ):
        raise ValueError("managed environment must be a child of .venv")
    ancestors = (target, *target.parents)
    for path in ancestors[: ancestors.index(root) + 1]:
        if path.is_symlink():
            raise ValueError("environment path aliases are unsupported")
    owner = target.with_name(target.name + ".owner.json")
    if owner.is_symlink():
        raise ValueError("environment owner record must not be an alias")
    return target, owner


def _owner_text(root: Path, target: Path, profile: ToolchainProfile) -> str:
    """Produce the exact local managed-profile record, not an authority grant."""
    return (
        json.dumps(
            {
                "schema": "scpn.managed-development-environment.v1",
                "root": str(root.absolute()),
                "environment": str(target),
                "python_version": profile.python_version,
                "uv_version": profile.uv_version,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


def prepare_environment(root: Path, environment: Path) -> None:
    """Reserve a new managed path or verify its existing explicit profile.

    Parameters
    ----------
    root
        Owning repository.
    environment
        Environment path nested in the repository.

    Notes
    -----
    The owner record is a sibling so uv can create the initially absent
    environment. Existing unregistered files or environments are never adopted,
    synchronised, renamed or removed by this command.
    """
    profile = load_profile(root)
    target, owner = _paths(root, environment)
    expected = _owner_text(root, target, profile)
    if owner.exists():
        if owner.read_text(encoding="utf-8") != expected:
            raise ValueError("managed environment profile differs")
    elif target.exists():
        raise ValueError("existing unmanaged environment refused")
    else:
        owner.parent.mkdir(parents=True, exist_ok=True)
        with owner.open("x", encoding="utf-8") as stream:
            stream.write(expected)
    if target.exists():
        configuration = target / "pyvenv.cfg"
        if (
            not target.is_dir()
            or configuration.is_symlink()
            or not configuration.is_file()
        ):
            raise ValueError("existing managed path is not a virtual environment")


def validate_runtime(root: Path, environment: Path) -> ToolchainProfile:
    """Verify the executing interpreter before modifying an existing managed graph.

    Parameters
    ----------
    root
        Repository that holds the profile.
    environment
        Its previously reserved environment.

    Returns
    -------
    ToolchainProfile
        Profile matching both the owned path and the actual executing Python.
    """
    profile = load_profile(root)
    target, owner = _paths(root, environment)
    if owner.read_text(encoding="utf-8") != _owner_text(root, target, profile):
        raise ValueError("managed environment profile differs")
    if Path(sys.prefix).resolve() != target.resolve():
        raise ValueError("interpreter is outside the managed environment")
    if platform.python_version() != profile.python_version:
        raise ValueError("executing Python does not match the exact profile")
    return profile


def check_environment(root: Path, environment: Path) -> None:
    """Confirm the actual Python and installed uv after locked installation.

    Parameters
    ----------
    root
        Owning repository.
    environment
        Its managed development environment.
    """
    profile = validate_runtime(root, environment)
    if importlib.metadata.version("uv") != profile.uv_version:
        raise ValueError("installed uv does not match the exact profile")


def main(argv: list[str] | None = None) -> int:
    """Expose preparation and actual runtime checks without implicit environment edits.

    Parameters
    ----------
    argv
        Command arguments; None selects the process argument vector.

    Returns
    -------
    int
        Zero for an accepted operation; one for a refused path or profile.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--environment", type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    for name in ("prepare", "runtime", "check"):
        modes.add_argument("--" + name, action="store_const", const=name, dest="mode")
    args = parser.parse_args(argv)
    environment = args.environment or args.root / ".venv/qualified"
    try:
        if args.mode == "prepare":
            prepare_environment(args.root, environment)
        elif args.mode == "runtime":
            validate_runtime(args.root, environment)
        else:
            check_environment(args.root, environment)
    except (OSError, ValueError, importlib.metadata.PackageNotFoundError) as exc:
        print(f"toolchain: refused: {exc}", file=sys.stderr)
        return 1
    print(f"toolchain: {args.mode} accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
