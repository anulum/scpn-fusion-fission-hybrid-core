# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — source admission command

"""Refuse source outside the owning package's complete quality scope."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from source_inventory import validate_inventory
from source_profile import read_profile


def main(argv: list[str] | None = None) -> int:
    """Validate actual source admission through the repository CLI.

    Parameters
    ----------
    argv
        CLI arguments; --root selects an actual candidate Git working tree.

    Returns
    -------
    int
        Zero for an enrolled inventory, one for invalid or unreadable inputs.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve()
        validate_inventory(root, read_profile(root))
    except (
        OSError,
        ValueError,
        UnicodeError,
        SyntaxError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"source scope refused: {exc}", file=sys.stderr)
        return 1
    print("source scope valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
