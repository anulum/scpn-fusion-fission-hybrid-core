# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — root test import configuration

"""Exercise the actual root import configuration outside the checkout cwd."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_root_configuration_exposes_the_owning_source_and_tools(tmp_path: Path) -> None:
    """A fresh interpreter resolves both package and tooling from canonical files."""
    repository = Path(__file__).resolve().parents[1]
    script = (
        "import runpy,sys;from pathlib import Path;"
        "root=Path(sys.argv[1]);runpy.run_path(str(root/'conftest.py'));"
        "import manifest_io;import scpn_fusion_fission_hybrid_core as device;"
        "assert Path(manifest_io.__file__).parent==root/'tools';"
        "assert Path(device.__file__).parent=="
        "root/'src/scpn_fusion_fission_hybrid_core';"
        "assert device.OWNED_CONFIGURATIONS==('fusion_fission_hybrid',);"
        "print('owning package and tooling import correctly')"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(repository)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "owning package and tooling import correctly"
