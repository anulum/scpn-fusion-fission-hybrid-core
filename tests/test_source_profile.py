# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — owning quality profile tests

"""Exercise actual maintained configuration and rejected scope reductions."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from source_profile import read_profile

REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    """Copy actual maintained source into an isolated candidate Git tree."""
    for name in ("src", "tools", "fuzz", "tests", "docs/assets", "docs/tutorials"):
        shutil.copytree(
            REPOSITORY / name,
            tmp_path / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"),
        )
    for name in (
        "pyproject.toml",
        ".python-version",
        "uv.lock",
        "requirements-bootstrap.lock",
        "requirements-bootstrap.txt",
        "Makefile",
        ".pre-commit-config.yaml",
        ".gitignore",
        "conftest.py",
    ):
        shutil.copyfile(REPOSITORY / name, tmp_path / name)
    for command in (
        ["/usr/bin/git", "init", "--initial-branch=main"],
        ["/usr/bin/git", "config", "core.excludesFile", "/dev/null"],
    ):
        subprocess.run(command, cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / ".venv").symlink_to(REPOSITORY / ".venv", target_is_directory=True)
    return tmp_path


def replace_profile(root: Path, old: str, new: str) -> None:
    """Apply one deliberate configuration mutation to a real candidate.

    Parameters
    ----------
    root
        Candidate repository root.
    old
        Exact existing configuration fragment.
    new
        Its replacement.
    """
    path = root / "pyproject.toml"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_existing_package_keeps_its_own_source_and_test_layout(candidate: Path) -> None:
    """Package, tooling, fuzzer, root support and artwork have real test owners."""
    profile = read_profile(candidate)
    assert {str(p) for p in profile.production_roots} == {
        "src",
        "tools",
        "fuzz",
        "docs/assets",
    }
    assert tuple(str(p) for p in profile.test_roots) == ("tests",)
    assert "conftest.py" in profile.owners
    assert "docs/assets/generate_header.py" in profile.owners
    assert (
        len(profile.owners["src/scpn_fusion_fission_hybrid_core/observability.py"]) == 9
    )
    assert all(
        (candidate / p).is_file() for paths in profile.owners.values() for p in paths
    )


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("[tool.source_scope]", "[other]"),
        (
            'production_roots = ["src", "tools", "fuzz", "docs/assets"]',
            "production_roots = []",
        ),
        ('test_roots = ["tests"]', 'test_roots = "tests"'),
        ('test_roots = ["tests"]', "test_roots = [1]"),
        ('test_roots = ["tests"]', 'test_roots = ["tests", "tests"]'),
        ('test_roots = ["tests"]', 'test_roots = ["tools"]'),
        ('test_roots = ["tests"]', 'test_roots = ["tools/nested"]'),
        ('test_roots = ["tests"]', 'test_roots = ["absent"]'),
        ('test_roots = ["tests"]', 'unknown = ["tests"]'),
        ("[tool.source_scope.owners]", "[other.owners]"),
        (
            '"conftest.py" = ["tests/test_conftest.py"]',
            '"outside.py" = ["tests/test_conftest.py"]',
        ),
        (
            '"conftest.py" = ["tests/test_conftest.py"]',
            '"tools/data.txt" = ["tests/test_conftest.py"]',
        ),
        ('"conftest.py" = ["tests/test_conftest.py"]', '"conftest.py" = []'),
        (
            '"conftest.py" = ["tests/test_conftest.py"]',
            '"conftest.py" = ["tools/test_owner.py"]',
        ),
        (
            '"conftest.py" = ["tests/test_conftest.py"]',
            '"conftest.py" = ["tests/owner.py"]',
        ),
        (
            '"conftest.py" = ["tests/test_conftest.py"]',
            '"conftest.py" = ["tests/test_owner.txt"]',
        ),
        ("respect-gitignore = false", "respect-gitignore = true"),
        ('"C90",', '"F",'),
        ("max-complexity = 22", "max-complexity = 23"),
        ('"tests/*" = ["S101"]', '"tests/*" = ["S101", "D"]'),
        ("[tool.bandit]", "[other.bandit]"),
        ('skips = ["B404", "B603"]', 'skips = ["B404", "B603", "B607"]'),
        ("[tool.vulture]", "[other.vulture]"),
        ('\npaths = ["src", "tools", "fuzz", "docs/assets"]', '\npaths = ["src"]'),
        ("min_confidence = 60", "min_confidence = 100"),
        ("[tool.mypy]", "[other.mypy]"),
        ("strict = true", "strict = false"),
        ("warn_unreachable = true", "warn_unreachable = false"),
        ('"tests", "conftest.py", "docs/assets"]', '"tests"]'),
        ("[tool.basedpyright]", "[other.basedpyright]"),
        ('typeCheckingMode = "standard"', 'typeCheckingMode = "off"'),
        (
            'include = ["src", "tools", "fuzz", "tests", "docs/assets", "conftest.py"]',
            'include = ["src"]',
        ),
        ("[tool.pytest.ini_options]", "[other.pytest.ini_options]"),
        ('filterwarnings = ["error"]', "filterwarnings = []"),
        ('testpaths = ["tests", "src", "docs/tutorials"]', 'testpaths = ["src"]'),
        ('testpaths = ["tests", "src", "docs/tutorials"]', 'testpaths = ["tests"]'),
        ('addopts = "-q --strict-markers', 'addopts = "-q --ignore=tests'),
        (" --doctest-modules", ""),
        (" --doctest-glob=docs/tutorials/*.md", ""),
        ("[tool.coverage.run]", "[other.coverage.run]"),
        (
            'source = ["src", "tools", "fuzz", "docs/assets", "conftest"]',
            'source = ["tools"]',
        ),
        ("branch = true", "branch = false"),
        ('patch = ["subprocess"]', "patch = []"),
        ("[tool.coverage.report]", "[other.coverage.report]"),
        ("fail_under = 100", "fail_under = 99"),
        ("exclude_lines = []", 'exclude_lines = [".*"]'),
        ("exclude_lines = []", 'exclude_lines = []\nexclude_also = ["if __name__"]'),
    ],
)
def test_native_profile_refuses_missing_or_weakened_scopes(
    candidate: Path,
    old: str,
    new: str,
) -> None:
    """Real TOML scope reductions cannot pass the owning configuration reader."""
    replace_profile(candidate, old, new)
    with pytest.raises(ValueError, match=":"):
        read_profile(candidate)


@pytest.mark.parametrize(
    "name",
    [
        "/tests",
        ".",
        "../tests",
        "./tests",
        "tests/",
        "tests//nested",
        "tests/*",
        "build",
        "docs/internal",
    ],
)
def test_roots_retain_one_public_relative_identity(candidate: Path, name: str) -> None:
    """Private, generated, escaping and aliased roots are refused."""
    replace_profile(candidate, 'test_roots = ["tests"]', f'test_roots = ["{name}"]')
    with pytest.raises(ValueError, match=":"):
        read_profile(candidate)


def test_root_alias_and_configuration_read_failures(candidate: Path) -> None:
    """Actual filesystem failures cannot be accepted as an empty profile."""
    alias = candidate / "alias"
    alias.symlink_to(candidate / "tests", target_is_directory=True)
    replace_profile(candidate, 'test_roots = ["tests"]', 'test_roots = ["alias"]')
    with pytest.raises(ValueError, match="real source directory"):
        read_profile(candidate)
    config = candidate / "pyproject.toml"
    for data in (b"[tool", b"\xff"):
        config.write_bytes(data)
        with pytest.raises((ValueError, UnicodeError)):
            read_profile(candidate)
    config.unlink()
    with pytest.raises(FileNotFoundError):
        read_profile(candidate)
