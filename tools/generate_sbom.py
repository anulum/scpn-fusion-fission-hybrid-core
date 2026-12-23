# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — complete installed software inventory

"""Generate a validated installed SBOM with a versioned, portable root identity."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import re
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, urlunsplit

from preflight import run_command_gate


def _object(value: object) -> dict[str, object]:
    """Require a JSON/TOML object with string keys before consuming its fields."""
    if not isinstance(value, dict):
        raise ValueError("inventory object required")
    return {str(k): v for k, v in value.items()}


def _text(value: object) -> str:
    """Require a nonempty metadata value instead of inventing an identity."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty inventory identity required")
    return value


def _name(value: object) -> str:
    """Normalise a distribution name according to Python packaging semantics."""
    return re.sub(r"[-_.]+", "-", _text(value)).lower()


def project_metadata(root: Path) -> str:
    """Resolve the root's dynamic version from the actual installed distribution.

    Parameters
    ----------
    root
        Source repository with its PEP 621 project declaration.

    Returns
    -------
    str
        Minimal PEP 621 inventory input, including declared dependency edges.
        Source files and local installation URLs are deliberately unnecessary.
    """
    project = _object(tomllib.loads((root / "pyproject.toml").read_text())["project"])
    name = _text(project["name"])
    installed = importlib.metadata.distribution(name)
    if _name(installed.metadata["Name"]) != _name(name):
        raise ValueError("installed project identity differs")
    fields: dict[str, object] = {
        "name": name,
        "version": installed.version,
        "description": _text(project["description"]),
        "license": _text(project["license"]),
        "requires-python": _text(project["requires-python"]),
    }
    dependencies = project["dependencies"]
    if not isinstance(dependencies, list):
        raise ValueError("project dependencies must be an array")
    fields["dependencies"] = [_text(item) for item in dependencies]
    lines = ["[project]"]
    lines.extend(f"{key} = {json.dumps(value)}" for key, value in fields.items())
    lines.append("[project.optional-dependencies]")
    for key, values in _object(project["optional-dependencies"]).items():
        if not isinstance(values, list):
            raise ValueError("optional dependencies must be arrays")
        lines.append(f"{json.dumps(key)} = {json.dumps([_text(v) for v in values])}")
    return "\n".join(lines) + "\n"


def _portable(value: object) -> None:
    """Refuse filesystem paths anywhere in a public inventory projection."""
    if isinstance(value, dict):
        for child in value.values():
            _portable(child)
    elif isinstance(value, list):
        for child in value:
            _portable(child)
    elif isinstance(value, str) and (
        re.search(r"(?:^|[\s\"'])file:", value, flags=re.IGNORECASE)
        or re.search(r"(?:^|[\s\"'])/(?:home|media|tmp|Users|var|opt)/", value)
        or re.search(r"(?:^|[\s\"'])[A-Za-z]:[\\/]", value)
    ):
        raise ValueError("filesystem path in public software inventory")


def _git_source(package: dict[str, object], component: dict[str, object]) -> None:
    """Require the locked Git origin and commit even when versions are equal."""
    source = _object(package["source"])
    if "git" not in source:
        return
    parsed = urlsplit(_text(source["git"]))
    if re.fullmatch(r"[0-9a-f]{40}", parsed.fragment) is None:
        raise ValueError("inventory Git source must pin an immutable commit")
    expected = urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, "", parsed.fragment)
    )
    references = component.get("externalReferences", [])
    if not isinstance(references, list):
        raise ValueError("inventory Git references must be an array")
    urls = [
        _object(ref).get("url")
        for ref in references
        if _object(ref).get("type") == "vcs"
    ]
    if urls != [expected]:
        raise ValueError("inventory Git origin differs from uv.lock")
    properties = component.get("properties", [])
    if not isinstance(properties, list):
        raise ValueError("inventory Git properties must be an array")
    commits = [
        _object(prop).get("value")
        for prop in properties
        if _object(prop).get("name") == "cdx:python:package:source:vcs:commit_id"
    ]
    if commits != [parsed.fragment]:
        raise ValueError("inventory Git commit differs from uv.lock")


def validate_inventory(root: Path, output: Path) -> None:
    """Require the complete locked roster and installed root version before upload.

    Parameters
    ----------
    root
        Repository that owns the source lock.
    output
        Actual CycloneDX CLI output to check.

    Notes
    -----
    The CLI validates the CycloneDX schema. This additional consumer reconciles
    package identities, versions and immutable Git origins. It does not perform
    an advisory audit or declare dependencies independently qualified.
    """
    value: object = json.loads(output.read_text(encoding="utf-8"))
    _portable(value)
    bom = _object(value)
    main = _object(_object(bom["metadata"])["component"])
    components = bom["components"]
    if not isinstance(components, list):
        raise ValueError("inventory components must be an array")
    actual: dict[str, str] = {}
    by_name: dict[str, dict[str, object]] = {}
    for item in [main, *components]:
        component = _object(item)
        name = _name(component["name"])
        if name in actual:
            raise ValueError("duplicate normalised inventory component")
        actual[name] = _text(component["version"])
        by_name[name] = component
    expected: dict[str, str] = {}
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    for package in lock["package"]:
        name = _name(package["name"])
        expected[name] = _text(
            package.get("version") or importlib.metadata.version(name)
        )
    if actual != expected:
        raise ValueError("inventory package roster or versions differ from uv.lock")
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    if _name(main["name"]) != _name(project["name"]):
        raise ValueError("inventory root component differs from project")
    for package in lock["package"]:
        _git_source(_object(package), by_name[_name(package["name"])])


def generate_inventory(root: Path, output: Path) -> None:
    """Run the real pinned inventory CLI, then consume its validated output.

    Parameters
    ----------
    root
        Owning repository.
    output
        Output artifact. The input metadata is temporary;
        neither the source pyproject nor installed distribution is rewritten.
    """
    metadata = project_metadata(root)
    output = output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="scpn-sbom-") as temporary:
        source = Path(temporary) / "pyproject.toml"
        source.write_text(metadata, encoding="utf-8")
        result = run_command_gate(
            "installed-sbom",
            [
                sys.executable,
                "-m",
                "cyclonedx_py",
                "environment",
                sys.executable,
                "--pyproject",
                str(source),
                "--mc-type",
                "library",
                "--output-reproducible",
                "--validate",
                "--output-file",
                str(output),
            ],
            root,
        )
        if not result.passed:
            raise ValueError("installed SBOM collection failed: " + result.detail)
    validate_inventory(root, output)


def main(argv: list[str] | None = None) -> int:
    """Generate the complete installed inventory through the repository CLI.

    Parameters
    ----------
    argv
        Optional explicit command arguments; otherwise consume sys.argv.

    Returns
    -------
    int
        Zero only after generation, schema validation and inventory readback.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        generate_inventory(args.root, args.output or args.root / "build/sbom.cdx.json")
    except (
        OSError,
        ValueError,
        KeyError,
        importlib.metadata.PackageNotFoundError,
    ) as exc:
        print(f"sbom: {exc}", file=sys.stderr)
        return 1
    print("sbom: complete installed inventory accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
