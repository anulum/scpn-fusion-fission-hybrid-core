# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — owning Python gate profile

"""Reconcile maintained package, tooling and artwork quality scopes."""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

RUFF_PROFILE_SHA256 = "bba786a2cf9d0f419f0555b3fb030222dc0b2999e311c442a682b805ca302e79"
# The examples in the docstrings of the package and in the tutorials are tests too.
EXAMPLE_ROOTS = (PurePosixPath("src"), PurePosixPath("docs/tutorials"))
PYTEST_OPTIONS = (
    "-q --strict-markers --doctest-modules --doctest-glob=docs/tutorials/*.md"
)
GENERATED_PARTS = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "build",
        "dist",
        "htmlcov",
    }
)


@dataclass(frozen=True, slots=True)
class SourceProfile:
    """Maintained paths and their dedicated test owners.

    Attributes
    ----------
    production_roots
        Recursive directories measured by all production gates.
    test_roots
        Recursive test directories selected by pytest and strict typing.
    owners
        Exact production module paths and their dedicated test paths.
    """

    production_roots: tuple[PurePosixPath, ...]
    test_roots: tuple[PurePosixPath, ...]
    owners: dict[str, tuple[PurePosixPath, ...]]


def _table(value: object, label: str) -> dict[str, object]:
    """Read one named TOML table without accepting a scalar."""
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected a TOML table")
    return dict(value)


def _paths(value: object, label: str) -> tuple[PurePosixPath, ...]:
    """Validate distinct canonical public paths before assigning their roles."""
    if not isinstance(value, list) or not value:
        raise ValueError(f"{label}: nonempty path list required")
    paths: list[PurePosixPath] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"{label}: paths must be strings")
        path = PurePosixPath(item)
        if (
            path.is_absolute()
            or str(path) != item
            or item == "."
            or ".." in path.parts
            or any(c in item for c in "*?[]\\")
            or GENERATED_PARTS.intersection(path.parts)
            or path.parts[:2] == ("docs", "internal")
        ):
            raise ValueError(f"{label}: normalised maintained relative path required")
        paths.append(path)
    if len(set(paths)) != len(paths):
        raise ValueError(f"{label}: duplicate paths")
    return tuple(paths)


def _roots(root: Path, scope: dict[str, object]) -> SourceProfile:
    """Bind actual directories and dedicated tests to production identities."""
    if set(scope) != {"production_roots", "test_roots", "owners"}:
        raise ValueError("source_scope: roots and exact owners required")
    production = _paths(scope["production_roots"], "production_roots")
    tests = _paths(scope["test_roots"], "test_roots")
    roots = production + tests
    for index, path in enumerate(roots):
        if any(
            path.is_relative_to(other) or other.is_relative_to(path)
            for other in roots[index + 1 :]
        ):
            raise ValueError("source_scope: overlapping roots")
        directory = root / path
        if not directory.is_dir() or any(
            p.is_symlink()
            for p in (directory, *directory.parents)
            if p.is_relative_to(root)
        ):
            raise ValueError(f"{path}: real source directory required")
    owners = _table(scope["owners"], "source_scope.owners")
    parsed: dict[str, tuple[PurePosixPath, ...]] = {}
    for name, value in owners.items():
        path = _paths([name], "source owner")[0]
        if path.suffix != ".py" or not (
            name == "conftest.py" or any(path.is_relative_to(p) for p in production)
        ):
            raise ValueError(f"{name}: production owner outside maintained scope")
        paths = _paths(value, name)
        if not all(
            p.name.startswith("test_")
            and p.suffix == ".py"
            and any(p.is_relative_to(t) for t in tests)
            for p in paths
        ):
            raise ValueError(f"{name}: dedicated test paths required")
        parsed[name] = paths
    return SourceProfile(production, tests, parsed)


def _quality(tool: dict[str, object], profile: SourceProfile) -> None:
    """Require the qualified native lint, type, test and coverage scopes."""
    ruff = _table(tool.get("ruff"), "ruff")
    digest = hashlib.sha256(json.dumps(ruff, sort_keys=True).encode()).hexdigest()
    if digest != RUFF_PROFILE_SHA256:
        raise ValueError("ruff: changed qualified owning rule or exclusion profile")
    if tool.get("bandit") != {"skips": ["B404", "B603"]}:
        raise ValueError("bandit: exactly the two reviewed exceptions required")
    report = _table(tool.get("vulture"), "vulture")
    reported = _paths(report.pop("paths", None), "vulture.paths")
    if set(reported) != set(profile.production_roots) or report != {
        "min_confidence": 60
    }:
        raise ValueError("vulture: every production root required")
    mypy = _table(tool.get("mypy"), "mypy")
    files = _paths(mypy.pop("files", None), "mypy.files")
    expected = set(profile.production_roots + profile.test_roots)
    if set(files) != expected | {PurePosixPath("conftest.py")} or mypy != {
        "strict": True,
        "python_version": "3.13",
        "warn_unreachable": True,
        "pretty": True,
        "mypy_path": ["tools", "src", "fuzz"],
    }:
        raise ValueError("mypy: strict complete maintained scope required")
    second = _table(tool.get("basedpyright"), "basedpyright")
    included = _paths(second.pop("include", None), "basedpyright.include")
    if set(included) != set(files) or second != {
        "extraPaths": ["tools", "src", "fuzz"],
        "pythonVersion": "3.13",
        "typeCheckingMode": "standard",
    }:
        raise ValueError("basedpyright: complete maintained scope required")
    pytest = _table(
        _table(tool.get("pytest"), "pytest").get("ini_options"), "pytest.ini_options"
    )
    paths = _paths(pytest.pop("testpaths", None), "pytest.testpaths")
    if set(paths) != {*profile.test_roots, *EXAMPLE_ROOTS} or pytest != {
        "addopts": PYTEST_OPTIONS,
        "filterwarnings": ["error"],
    }:
        raise ValueError("pytest: complete tests, examples and warnings required")
    coverage = _table(tool.get("coverage"), "coverage")
    run = _table(coverage.get("run"), "coverage.run")
    sources = _paths(run.pop("source", None), "coverage.source")
    if (
        set(coverage) != {"run", "report"}
        or set(sources) != (set(profile.production_roots) | {PurePosixPath("conftest")})
        or run
        != {
            "branch": True,
            "patch": ["subprocess"],
            "data_file": "build/coverage/.coverage",
        }
    ):
        raise ValueError("coverage: complete branch and subprocess scope required")
    if _table(coverage.get("report"), "coverage.report") != {
        "fail_under": 100,
        "show_missing": True,
        "exclude_lines": [],
    }:
        raise ValueError("coverage: 100% without exclusions required")


def read_profile(root: Path) -> SourceProfile:
    """Read and qualify the actual owning repository configuration.

    Parameters
    ----------
    root
        Candidate root containing pyproject.toml and maintained directories.

    Returns
    -------
    SourceProfile
        Reconciled production roots, tests and exact ownership declarations.

    Raises
    ------
    ValueError
        A maintained path or native quality scope is invalid or incomplete.
    OSError, UnicodeError
        The configuration cannot be read.
    """
    with (root / "pyproject.toml").open("rb") as stream:
        config = tomllib.load(stream)
    tool = _table(config.get("tool"), "tool")
    profile = _roots(root, _table(tool.get("source_scope"), "source_scope"))
    _quality(tool, profile)
    return profile
