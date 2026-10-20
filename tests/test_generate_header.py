# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — headless artwork entry point tests

"""Render and decode all original header images through the real CLI."""

from __future__ import annotations

import hashlib
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from test_source_profile import REPOSITORY

pytest_plugins = ["test_source_profile"]


def test_explicit_and_default_output_render_all_original_images(
    candidate: Path,
    tmp_path: Path,
) -> None:
    """Both real CLI routes produce identical distinct nonempty 1280x640 scenes."""
    output = tmp_path / "rendered"
    commands = (
        [
            sys.executable,
            str(REPOSITORY / "docs/assets/generate_header.py"),
            "--output-dir",
            str(output),
        ],
        [sys.executable, str(candidate / "docs/assets/generate_header.py")],
    )
    for command in commands:
        result = subprocess.run(
            command,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.count("generated ") == 3
    namespace = runpy.run_path(str(REPOSITORY / "docs/assets/generate_header.py"))
    api_output = tmp_path / "api-rendered"
    assert namespace["main"](["--output-dir", str(api_output)]) == 0
    names = {
        "repo_header.png",
        "repo_header_keff_interval.png",
        "repo_header_neutron_economy.png",
    }
    assert {p.name for p in output.iterdir()} == names
    digests: set[str] = set()
    for name in names:
        data = (output / name).read_bytes()
        assert data == (candidate / "docs/assets" / name).read_bytes()
        assert data == (api_output / name).read_bytes()
        digests.add(hashlib.sha256(data).hexdigest())
        with Image.open(output / name) as image:
            assert image.format == "PNG"
            assert image.size == (1280, 640)
            pixels = np.asarray(image.convert("RGB"))
        assert np.count_nonzero(np.any(pixels != [0, 5, 10], axis=2)) > 10000
        assert np.count_nonzero((pixels[:, :, 2] > 100) & (pixels[:, :, 0] < 100)) > 100
    assert len(digests) == 3
