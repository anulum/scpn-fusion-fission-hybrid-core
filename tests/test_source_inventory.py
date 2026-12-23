# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — actual Git source admission tests

"""Exercise maintained source, test ownership and actual Git refusal paths."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from source_inventory import validate_inventory
from source_profile import read_profile

pytest_plugins = ["test_source_profile"]


def test_actual_package_and_legitimate_assets_are_enrolled(candidate: Path) -> None:
    """Existing package metadata, empty PEP561 marker and PNG images stay admitted."""
    validate_inventory(candidate, read_profile(candidate))
    assert (
        candidate / "src/scpn_fusion_fission_hybrid_core/py.typed"
    ).read_bytes() == b""
    assert len(list((candidate / "docs/assets").glob("*.png"))) == 5


@pytest.mark.parametrize(
    "name",
    [
        "outside.py",
        "src/untyped_adapter.py",
        "tools/adapter.PY",
        "tools/with-hyphen.py",
        "tools/.hidden/adapter.py",
        "tools/build/adapter.py",
        "src/kernel.rs",
        "src/kernel.cpp",
        "src/kernel.zig",
        "src/module.wasm",
        "Cargo.toml",
        "CMakeLists.txt",
        "go.mod",
        "package.json",
        ".github/web-checks/nested/package.json",
        ".github/web-checks/check.js",
        "docs/assets/stylesheets/another.css",
        "changelog.d/another.md.j2",
        "unknown.png",
        "unknown.lock",
    ],
)
def test_ignore_rules_cannot_hide_unenrolled_source(candidate: Path, name: str) -> None:
    """Native files, manifests and Python candidates remain visible to Git inventory."""
    (candidate / ".gitignore").write_text("*\n", encoding="utf-8")
    path = candidate / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""Unenrolled candidate."""\n', encoding="utf-8")
    with pytest.raises(ValueError, match=":"):
        validate_inventory(candidate, read_profile(candidate))


def test_scripts_missing_tests_and_stale_owners_are_refused(candidate: Path) -> None:
    """Actual script and owner drift each fail against the same maintained inventory."""
    script = candidate / "adapter"
    script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="native profile"):
        validate_inventory(candidate, read_profile(candidate))
    script.unlink()
    test = candidate / "tests/test_generate_header.py"
    saved = test.read_bytes()
    test.unlink()
    with pytest.raises(ValueError, match="dedicated test owner missing"):
        validate_inventory(candidate, read_profile(candidate))
    test.write_bytes(saved)
    (candidate / "tools/source_profile.py").unlink()
    with pytest.raises(ValueError, match="stale="):
        validate_inventory(candidate, read_profile(candidate))


@pytest.mark.parametrize("tree", [".venv", "build", "dist", "docs/internal"])
def test_tracked_generated_source_never_inherits_an_exclusion(
    candidate: Path,
    tree: str,
) -> None:
    """Explicit untracked exclusions do not waive maintained tracked source."""
    path = candidate / tree / "local.py"
    # The candidate's environment alias must never receive fixture writes.
    if tree == ".venv":
        (candidate / ".venv").unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("value = 1\n", encoding="utf-8")
    validate_inventory(candidate, read_profile(candidate))
    ignore = candidate / ".gitignore"
    ignore_bytes = ignore.read_bytes()
    ignore.unlink()
    try:
        subprocess.run(
            ["/usr/bin/git", "add", "--", tree + "/local.py"],
            cwd=candidate,
            check=True,
            capture_output=True,
        )
    finally:
        ignore.write_bytes(ignore_bytes)
    with pytest.raises(ValueError, match=":"):
        validate_inventory(candidate, read_profile(candidate))


def test_alias_syntax_and_missing_tracked_source_are_refused(candidate: Path) -> None:
    """A maintained module has one readable, syntactically valid file identity."""
    path = candidate / "tools/source_profile.py"
    saved = path.read_bytes()
    path.unlink()
    path.symlink_to(candidate / "tools/source_inventory.py")
    with pytest.raises(ValueError, match="aliases"):
        validate_inventory(candidate, read_profile(candidate))
    path.unlink()
    for data in (b"def broken(", b"\xff"):
        path.write_bytes(data)
        with pytest.raises((SyntaxError, UnicodeError)):
            validate_inventory(candidate, read_profile(candidate))
    path.write_bytes(saved)
    subprocess.run(
        ["/usr/bin/git", "add", "--", "tools/source_profile.py"],
        cwd=candidate,
        check=True,
        capture_output=True,
    )
    path.unlink()
    with pytest.raises(FileNotFoundError):
        validate_inventory(candidate, read_profile(candidate))


def test_nested_repository_and_failed_git_inventory_are_refused(
    candidate: Path,
) -> None:
    """A missing or nested Git inventory cannot become an unpacked-tree fallback."""
    nested = candidate / "native"
    nested.mkdir()
    subprocess.run(
        ["/usr/bin/git", "init", "--initial-branch=main"],
        cwd=nested,
        check=True,
        capture_output=True,
    )
    (nested / "kernel.rs").write_text("fn main() {}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="nested repository"):
        validate_inventory(candidate, read_profile(candidate))
    shutil.rmtree(nested)
    shutil.rmtree(candidate / ".git")
    with pytest.raises(subprocess.SubprocessError):
        validate_inventory(candidate, read_profile(candidate))


def test_actual_local_direnv_bootstrap_is_not_a_tracked_script_waiver(
    candidate: Path,
) -> None:
    """Only the untracked local environment bootstrap receives its exclusion."""
    path = candidate / ".envrc"
    path.write_text("layout_auto_venv\n", encoding="utf-8")
    validate_inventory(candidate, read_profile(candidate))
    subprocess.run(
        ["/usr/bin/git", "add", "--", ".envrc"],
        cwd=candidate,
        check=True,
        capture_output=True,
    )
    with pytest.raises(ValueError, match="native profile"):
        validate_inventory(candidate, read_profile(candidate))
