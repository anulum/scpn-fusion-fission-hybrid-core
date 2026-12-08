# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — required CI result consumer

"""Require every inventoried CI dependency to report an actual successful result."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

INVENTORY = Path(".github/workflow-inventory.json")


@dataclass(frozen=True)
class Inventory:
    """Versioned required-job identities and their parsed workflow policy.

    Parameters
    ----------
    required_jobs : tuple of str
        Nonempty unique GitHub job identifiers, in declared order.
    policy : dict of str to object
        Parsed inventory; complete graph qualification is a separate check.
    """

    required_jobs: tuple[str, ...]
    policy: dict[str, object]


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Construct a CI JSON object without accepting repeated member names."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate CI metadata key")
        result[key] = value
    return result


def _constant(_value: str) -> None:
    """Refuse nonfinite JSON constants before interpreting workflow metadata."""
    raise ValueError("non-finite JSON is not CI metadata")


def _object(payload: str) -> dict[str, object]:
    """Parse object-shaped CI JSON with unique members and finite numbers."""
    value: object = json.loads(
        payload, object_pairs_hook=_unique, parse_constant=_constant
    )
    if not isinstance(value, dict):
        raise ValueError("CI metadata must be an object")
    return dict(value)


def load_inventory(root: Path) -> Inventory:
    """Read strict JSON and the versioned nonempty required-job contract.

    Parameters
    ----------
    root : Path
        Repository containing ``.github/workflow-inventory.json``.

    Returns
    -------
    Inventory
        Required identities and parsed policy, without executing workflows.

    Raises
    ------
    OSError, UnicodeError
        The owned inventory cannot be read as UTF-8.
    ValueError
        JSON, schema version or required identities are invalid or duplicated.
    """
    path = root / INVENTORY
    if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("CI inventory must be an owned regular file")
    policy = _object(path.read_text(encoding="utf-8"))
    version = policy.get("schema_version")
    if policy.get("schema") != "scpn.workflow-inventory.v1" or version != "1.1.0":
        raise ValueError("unsupported CI inventory schema")
    jobs = policy.get("required_jobs")
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("required CI jobs must be a nonempty list")
    names: list[str] = []
    for job in jobs:
        if not isinstance(job, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_-]*", job
        ):
            raise ValueError("invalid required CI job identity")
        names.append(job)
    if len(set(names)) != len(names):
        raise ValueError("duplicate required CI job identity")
    return Inventory(tuple(names), policy)


def require_success(payload: str, root: Path) -> None:
    """Accept only a complete exact set of successful GitHub needs results.

    Parameters
    ----------
    payload : str
        JSON from GitHub's ``toJSON(needs)`` context, passed as environment data.
    root : Path
        Repository owning the versioned required-job roster.

    Raises
    ------
    OSError, UnicodeError, ValueError
        Inventory/results cannot be read, do not match exactly, or contain a
        failed, cancelled, skipped, missing, malformed or unknown result.

    Notes
    -----
    Success strings in outputs cannot substitute for the job's ``result``.
    This consumer verifies supplied outcomes; it does not run or approve jobs.
    """
    inventory = load_inventory(root)
    results = _object(payload)
    if set(results) != set(inventory.required_jobs):
        raise ValueError("CI results do not match the required job roster")
    for name in inventory.required_jobs:
        result = results[name]
        if not isinstance(result, dict) or result.get("result") != "success":
            raise ValueError(f"required CI job did not succeed: {name}")


def main(root: Path) -> int:
    """Consume NEEDS_JSON without logging untrusted results or job outputs.

    Parameters
    ----------
    root : Path
        Repository root supplied by the shipped script entry point.

    Returns
    -------
    int
        Zero only for every required job's success; otherwise one with a fixed
        diagnostic. No secret-bearing outputs or raw context are printed.
    """
    try:
        require_success(os.environ.get("NEEDS_JSON", ""), root)
    except (OSError, UnicodeError, ValueError):
        print(
            "CI gate refused: incomplete or unsuccessful required checks.",
            file=sys.stderr,
        )
        return 1
    print("All required CI jobs succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parents[1]))
