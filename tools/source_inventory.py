# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — Git candidate source ownership

"""Inspect maintained Git candidates without trusting ignore rules."""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path, PurePosixPath

from source_profile import GENERATED_PARTS, SourceProfile

_DATA_SUFFIXES = frozenset(
    {".md", ".toml", ".json", ".license", ".yml", ".yaml", ".cff", ".txt"}
)
_METADATA_FILES = frozenset(
    {
        ".editorconfig",
        ".python-version",
        "uv.lock",
        "requirements-bootstrap.lock",
        ".gitattributes",
        ".gitignore",
        ".github/CODEOWNERS",
        "Makefile",
        "LICENSE",
        "NOTICE",
        "src/scpn_fusion_fission_hybrid_core/py.typed",
        "docs/assets/repo_header.png",
        "docs/assets/repo_header.xmp",
        "docs/assets/anulum_logo.png",
        "docs/assets/brand/PROTOSCIENCE.svg",
        "docs/assets/brand/PROTOSCIENCE_transparent.png",
        "docs/assets/brand/SCPN-RS_emblem_color.svg",
        "docs/assets/brand/SCPN-RS_emblem_color_2048.png",
        "docs/assets/brand/SCPN-RS_emblem_white.svg",
        "docs/assets/brand/SCPN-RS_emblem_white_2048.png",
        "docs/assets/brand/SCPN-RS_logo_color.svg",
        "docs/assets/brand/SCPN-RS_logo_color_2048.png",
        "docs/assets/brand/SCPN-RS_logo_white.svg",
        "docs/assets/brand/SCPN-RS_logo_white_2048.png",
        "docs/assets/brand/anulum_aaa.svg",
        "docs/assets/brand/anulum_aaa_transparent.png",
        "docs/assets/fortis_studio_logo.jpg",
        "docs/assets/protoscience_logo.png",
        "docs/assets/repo_header_keff_interval.png",
        "docs/assets/repo_header_neutron_economy.png",
        ".vale.ini",
        "docs/assets/stylesheets/accessibility.css",
        "changelog.d/changes.md.j2",
    }
)
_NATIVE_MANIFESTS = frozenset(
    {"Cargo.toml", "CMakeLists.txt", "go.mod", "package.json"}
)
# The accessibility checker has a manifest and an integrity-locked lock file but
# no source of its own: a script beside it is still an unenrolled format.
_TOOL_MANIFESTS = frozenset({".github/web-checks/package.json"})
_UNTRACKED_EXCLUDES = (
    "/.envrc",
    "/.venv",
    "/__pycache__/",
    "/.pytest_cache/",
    "/.hypothesis/",
    "/.mypy_cache/",
    "/.ruff_cache/",
    "/docs/internal/",
    "/build/",
    "/dist/",
    "**/__pycache__/",
    "*.egg-info/",
    "/htmlcov/",
    "/coverage.xml",
    "/.coverage",
)


def _candidates(root: Path) -> set[str]:
    """Read tracked and maintained untracked paths from actual Git."""
    inventories = (
        ["--cached"],
        ["--others", *("--exclude=" + x for x in _UNTRACKED_EXCLUDES)],
    )
    names: set[str] = set()
    for flags in inventories:
        result = subprocess.run(
            ["/usr/bin/git", "ls-files", "-z", *flags],
            cwd=root,
            check=True,
            capture_output=True,
            timeout=300,
        )
        names.update(x.decode("utf-8") for x in result.stdout.split(b"\0") if x)
    return names


def _python(root: Path, path: PurePosixPath, profile: SourceProfile) -> bool:
    """Validate one Python identity and distinguish production from tests."""
    name = str(path)
    if path.suffix != ".py" or not all(
        p.isidentifier() for p in path.with_suffix("").parts
    ):
        raise ValueError(f"{name}: canonical Python module path required")
    if GENERATED_PARTS.intersection(path.parts) or path.parts[:2] == (
        "docs",
        "internal",
    ):
        raise ValueError(f"{name}: maintained source is private/generated")
    source = root / path
    if any(p.is_symlink() for p in (source, *source.parents) if p.is_relative_to(root)):
        raise ValueError(f"{name}: source aliases are unsupported")
    ast.parse(source.read_text(encoding="utf-8"), filename=name)
    if any(path.is_relative_to(t) for t in profile.test_roots):
        return False
    if name != "conftest.py" and not any(
        path.is_relative_to(p) for p in profile.production_roots
    ):
        raise ValueError(f"{name}: source outside declared roots")
    return True


def validate_inventory(root: Path, profile: SourceProfile) -> None:
    """Reconcile actual Git source candidates with exact test ownership.

    Parameters
    ----------
    root
        Actual Git working tree, including maintained untracked candidates.
    profile
        Qualified owning profile returned by source_profile.read_profile.

    Raises
    ------
    ValueError
        Source, format, language or dedicated test ownership is unenrolled.
    OSError, UnicodeError, SyntaxError, subprocess.SubprocessError
        A complete source inventory or its inputs cannot be read.

    Notes
    -----
    Test ownership is a responsibility binding. Native tests and coverage
    must independently demonstrate execution and productive assertions.
    """
    names = _candidates(root)
    production: set[str] = set()
    for name in sorted(names):
        path = PurePosixPath(name)
        source = root / path
        if source.is_dir():
            raise ValueError(f"{name}: nested repository needs its own profile")
        if path.name in _NATIVE_MANIFESTS and name not in _TOOL_MANIFESTS:
            raise ValueError(f"{name}: native language profile required")
        if path.suffix.lower() == ".py":
            if _python(root, path, profile):
                production.add(name)
        else:
            with source.open("rb") as stream:
                script = stream.read(2) == b"#!"
            if script or (
                path.suffix.lower() not in _DATA_SUFFIXES
                and name not in _METADATA_FILES
            ):
                raise ValueError(f"{name}: format requires maintained native profile")
    if production != set(profile.owners):
        missing = sorted(production - set(profile.owners))
        stale = sorted(set(profile.owners) - production)
        raise ValueError(f"source owners: missing={missing}, stale={stale}")
    for name, owners in profile.owners.items():
        if any(str(p) not in names for p in owners):
            raise ValueError(f"{name}: dedicated test owner missing from candidates")
