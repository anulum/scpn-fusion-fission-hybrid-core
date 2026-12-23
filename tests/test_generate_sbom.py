# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — installed software inventory acceptance

"""Exercise the real inventory collector and refuse incomplete public artifacts."""

from __future__ import annotations

import copy
import importlib.metadata
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from generate_sbom import main, project_metadata, validate_inventory
from preflight import run_command_gate

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    """Copy the actual declaration and lock; never mutate installed metadata."""
    for name in ("pyproject.toml", "uv.lock"):
        shutil.copyfile(REPO / name, tmp_path / name)
    return tmp_path


def canonical(name: str) -> str:
    """Return a distribution name the way the package index compares names."""
    return re.sub(r"[-_.]+", "-", name).lower()


@pytest.fixture(scope="module")
def inventory(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """Collect the entire real environment once through the maintained CLI."""
    root = tmp_path_factory.mktemp("real-installed-inventory")
    for name in ("pyproject.toml", "uv.lock"):
        shutil.copyfile(REPO / name, root / name)
    assert main(["--root", str(root)]) == 0
    output = root / "build/sbom.cdx.json"
    value: dict[str, Any] = json.loads(output.read_text(encoding="utf-8"))
    assert value["metadata"]["component"]["version"] == importlib.metadata.version(
        "scpn-fusion-fission-hybrid-core"
    )
    installed = {
        canonical(distribution.metadata["Name"])
        for distribution in importlib.metadata.distributions()
    } - {"scpn-fusion-fission-hybrid-core"}
    assert {canonical(row["name"]) for row in value["components"]} == installed
    assert value["metadata"]["component"]["type"] == "library"
    validate_inventory(REPO, output)
    return value


def test_dynamic_project_version_is_resolved_without_changing_source(
    candidate: Path,
) -> None:
    """The generated PEP 621 input preserves dependency edges and the real version."""
    original = (candidate / "pyproject.toml").read_bytes()
    expected = tomllib.loads(original.decode())["project"]
    actual = tomllib.loads(project_metadata(candidate))["project"]
    assert actual["name"] == expected["name"]
    assert actual["version"] == importlib.metadata.version(actual["name"])
    assert actual["dependencies"] == expected["dependencies"]
    assert actual["optional-dependencies"] == expected["optional-dependencies"]
    assert (candidate / "pyproject.toml").read_bytes() == original


@pytest.mark.parametrize(
    ("before", "after", "message"),
    [
        ("dependencies = [\n", 'dependencies = "invalid"\nunused = [\n', "array"),
        ('cad = ["scpn', 'cad = "invalid"\nunused = ["scpn', "arrays"),
        ('description = "Device', 'description = "   "\nunused = "Device', "identity"),
        (
            "[project.optional-dependencies]",
            "[unused.optional-dependencies]",
            "optional-dependencies",
        ),
    ],
)
def test_invalid_root_metadata_refuses(
    candidate: Path, before: str, after: str, message: str
) -> None:
    """Malformed declarations never acquire an invented SBOM identity or edges."""
    path = candidate / "pyproject.toml"
    text = path.read_text(encoding="utf-8")
    assert before in text
    path.write_text(text.replace(before, after, 1), encoding="utf-8")
    with pytest.raises((ValueError, KeyError), match=message):
        project_metadata(candidate)


def test_mismatched_actual_distribution_metadata_refuses(candidate: Path) -> None:
    """A real malformed dist-info artifact cannot impersonate its declared name."""
    name = "scpn-sbom-test-identity"
    distribution = candidate / "scpn_sbom_test_identity-1.0.dist-info"
    distribution.mkdir()
    (distribution / "METADATA").write_text(
        "Metadata-Version: 2.4\nName: another-project\nVersion: 1.0\n",
        encoding="utf-8",
    )
    source = candidate / "pyproject.toml"
    text = source.read_text(encoding="utf-8")
    source.write_text(
        text.replace('name = "scpn-fusion-fission-hybrid-core"', f'name = "{name}"'),
        encoding="utf-8",
    )
    program = (
        "import sys; from pathlib import Path; from generate_sbom import "
        "project_metadata; project_metadata(Path(sys.argv[1]))"
    )
    path = f"PYTHONPATH={candidate}:{REPO / 'tools'}"
    command = ["/usr/bin/env", path, sys.executable, "-c", program, str(candidate)]
    result = run_command_gate("metadata", command, REPO)
    assert not result.passed
    assert "ValueError: installed project identity differs" in result.detail


@pytest.mark.parametrize(
    "fault",
    [
        "file-url",
        "unix-path",
        "windows-path",
        "duplicate",
        "missing",
        "extra",
        "wrong-version",
        "empty-name",
        "empty-version",
        "wrong-root",
        "components-object",
        "metadata-array",
        "component-scalar",
    ],
)
def test_actual_inventory_corruption_refuses(
    inventory: dict[str, Any], tmp_path: Path, fault: str
) -> None:
    """The upload consumer rejects concrete faults in the real collected artifact."""
    value = copy.deepcopy(inventory)
    main_component = value["metadata"]["component"]
    components = value["components"]
    if fault in {"file-url", "unix-path", "windows-path"}:
        paths = {
            "file-url": "file:///private/worktree",
            "unix-path": "source /media/private/worktree",
            "windows-path": r"C:\private\worktree",
        }
        main_component["description"] = paths[fault]
    elif fault == "duplicate":
        components.append(copy.deepcopy(components[0]))
    elif fault == "missing":
        components.pop()
    elif fault == "extra":
        components.append({"name": "unexpected-component", "version": "1.0"})
    elif fault == "wrong-version":
        components[0]["version"] = "0.0.0"
    elif fault == "empty-name":
        main_component["name"] = ""
    elif fault == "empty-version":
        main_component["version"] = None
    elif fault == "wrong-root":
        value["metadata"]["component"], components[0] = components[0], main_component
    elif fault == "components-object":
        value["components"] = {}
    elif fault == "metadata-array":
        value["metadata"] = []
    else:
        components.append(None)
    output = tmp_path / "invalid-sbom.json"
    output.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match=r"inventory|component|identity|filesystem"):
        validate_inventory(REPO, output)


def test_real_collector_failure_never_reports_success(candidate: Path) -> None:
    """An invalid dependency reaches the real CLI and blocks the owning command."""
    source = candidate / "pyproject.toml"
    text = source.read_text(encoding="utf-8")
    source.write_text(
        text.replace(
            "dependencies = [\n", 'dependencies = ["bad dependency ???",\n', 1
        ),
        encoding="utf-8",
    )
    assert (
        main(["--root", str(candidate), "--output", str(candidate / "bom.json")]) == 1
    )


def test_actual_script_reports_missing_source(tmp_path: Path) -> None:
    """The shipped entry point returns a failure for an actual missing profile."""
    command = [sys.executable, "tools/generate_sbom.py", "--root", str(tmp_path)]
    result = run_command_gate("sbom", command, REPO)
    assert not result.passed
    assert "pyproject.toml" in result.detail


@pytest.mark.parametrize("pin", ["0" * 40, "main"])
def test_equal_version_wrong_git_lock_refuses(
    inventory: dict[str, Any], candidate: Path, pin: str
) -> None:
    """A matching package version cannot conceal a changed or mutable Git source."""
    path = candidate / "uv.lock"
    original = path.read_text()
    packages = tomllib.loads(original)["package"]
    origin = next(p["source"]["git"] for p in packages if "git" in p["source"])
    path.write_text(original.replace(origin, origin.split("#")[0] + "#" + pin))
    output = candidate / "actual-sbom.json"
    output.write_text(json.dumps(inventory))
    with pytest.raises(ValueError, match="inventory Git"):
        validate_inventory(candidate, output)


@pytest.mark.parametrize(
    "fault",
    [
        "vcs-missing",
        "vcs-wrong",
        "vcs-not-list",
        "commit-missing",
        "commit-wrong",
        "properties-not-list",
    ],
)
def test_actual_git_source_metadata_fault_refuses(
    inventory: dict[str, Any], tmp_path: Path, fault: str
) -> None:
    """The full artifact consumer refuses omitted or contradictory Git identities."""
    value = copy.deepcopy(inventory)
    kernel = next(c for c in value["components"] if c["name"] == "scpn-reactor-kernels")
    if fault == "vcs-missing":
        kernel.pop("externalReferences")
    elif fault == "vcs-wrong":
        kernel["externalReferences"][0]["url"] += "-different"
    elif fault == "vcs-not-list":
        kernel["externalReferences"] = {}
    elif fault == "commit-missing":
        kernel["properties"] = [
            p
            for p in kernel["properties"]
            if p["name"] != "cdx:python:package:source:vcs:commit_id"
        ]
    elif fault == "commit-wrong":
        prop = next(
            p
            for p in kernel["properties"]
            if p["name"] == "cdx:python:package:source:vcs:commit_id"
        )
        prop["value"] = "0" * 40
    else:
        kernel["properties"] = {}
    output = tmp_path / "actual-git-source-fault.json"
    output.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="inventory Git"):
        validate_inventory(REPO, output)


def test_real_git_inventory_preserves_other_external_references(
    inventory: dict[str, Any], tmp_path: Path
) -> None:
    """Ordinary documentation references coexist with the exact locked VCS identity."""
    value = copy.deepcopy(inventory)
    kernel = next(c for c in value["components"] if c["name"] == "scpn-reactor-kernels")
    kernel["externalReferences"].append(
        {"type": "website", "url": "https://github.com/anulum/scpn-reactor-kernels"}
    )
    output = tmp_path / "actual-git-source-with-website.json"
    output.write_text(json.dumps(value))
    validate_inventory(REPO, output)
