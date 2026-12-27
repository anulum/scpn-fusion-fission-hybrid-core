# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — real source admission entry points

"""Exercise the CLI, Make and downstream native gates on actual candidates."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from test_source_profile import REPOSITORY, replace_profile

from validate_source_scope import main

pytest_plugins = ["test_source_profile"]


def test_actual_cli_accepts_and_refuses_candidate_source(candidate: Path) -> None:
    """Default and explicit CLI paths enforce the actual maintained inventory."""
    assert main([]) == 0
    assert main(["--root", str(candidate)]) == 0
    result = subprocess.run(
        [sys.executable, "tools/validate_source_scope.py"],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0
    assert "source scope valid" in result.stdout
    (candidate / "src/untyped_adapter.py").write_text(
        "def adapt(value):\n    return value\n", encoding="utf-8"
    )
    for target in ("scope", "lint", "typecheck", "test"):
        result = subprocess.run(
            ["/usr/bin/make", target],
            cwd=candidate,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        assert result.returncode != 0
        assert "source scope refused" in result.stderr
        assert "untyped_adapter.py" in result.stderr
    result = subprocess.run(
        [
            sys.executable,
            str(REPOSITORY / "tools/validate_source_scope.py"),
            "--root",
            str(candidate),
        ],
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 1
    assert main(["--root", str(candidate / "absent")]) == 1


def test_complete_new_root_reaches_the_actual_strict_type_checker(
    candidate: Path,
) -> None:
    """Admission requires every scope; full admission still cannot waive MyPy."""
    extra = candidate / "extra"
    extra.mkdir()
    (extra / "adapter.py").write_text(
        "def adapt(value):\n    return value\n", encoding="utf-8"
    )
    assert main(["--root", str(candidate)]) == 1
    replace_profile(
        candidate,
        'production_roots = ["src", "tools", "fuzz", "docs/assets"]',
        'production_roots = ["src", "tools", "fuzz", "docs/assets", "extra"]',
    )
    assert main(["--root", str(candidate)]) == 1
    replace_profile(
        candidate,
        'files = ["src", "tools", "fuzz", "tests", "conftest.py", "docs/assets"]',
        'files = ["src", "tools", "fuzz", "tests", "conftest.py", "docs/assets", '
        '"extra"]',
    )
    assert main(["--root", str(candidate)]) == 1
    replace_profile(
        candidate,
        'include = ["src", "tools", "fuzz", "tests", "docs/assets", "conftest.py"]',
        'include = ["src", "tools", "fuzz", "tests", "docs/assets", "conftest.py", '
        '"extra"]',
    )
    assert main(["--root", str(candidate)]) == 1
    replace_profile(
        candidate,
        'source = ["src", "tools", "fuzz", "docs/assets", "conftest"]',
        'source = ["src", "tools", "fuzz", "docs/assets", "conftest", "extra"]',
    )
    assert main(["--root", str(candidate)]) == 1
    replace_profile(
        candidate,
        '\npaths = ["src", "tools", "fuzz", "docs/assets"]',
        '\npaths = ["src", "tools", "fuzz", "docs/assets", "extra"]',
    )
    replace_profile(
        candidate,
        "[tool.source_scope.owners]",
        "[tool.source_scope.owners]\n"
        '"extra/adapter.py" = ["tests/test_extra_adapter.py"]',
    )
    assert main(["--root", str(candidate)]) == 1
    (candidate / "tests/test_extra_adapter.py").write_text(
        '"""Dedicated extra adapter fixture owner."""\n', encoding="utf-8"
    )
    assert main(["--root", str(candidate)]) == 0
    result = subprocess.run(
        ["/usr/bin/make", "typecheck"],
        cwd=candidate,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode != 0
    assert "extra/adapter.py" in result.stdout
    assert "no-untyped-def" in result.stdout


def test_ignored_enrolled_source_still_reaches_ruff(candidate: Path) -> None:
    """Admission and Gitignore cannot waive native public documentation checks."""
    (candidate / ".gitignore").write_text("tools/adapter.py\n", encoding="utf-8")
    (candidate / "tools/adapter.py").write_text(
        '"""Enrolled candidate."""\ndef adapt(value: int) -> int:\n    return value\n',
        encoding="utf-8",
    )
    (candidate / "tests/test_adapter.py").write_text(
        '"""Dedicated adapter owner."""\n', encoding="utf-8"
    )
    replace_profile(
        candidate,
        "[tool.source_scope.owners]",
        '[tool.source_scope.owners]\n"tools/adapter.py" = ["tests/test_adapter.py"]',
    )
    assert main(["--root", str(candidate)]) == 0
    result = subprocess.run(
        ["/usr/bin/make", "lint"],
        cwd=candidate,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode != 0
    assert "tools/adapter.py" in result.stdout
    assert "D103" in result.stdout


def test_make_coverage_measures_enrolled_package_branches(candidate: Path) -> None:
    """The actual Make test command refuses uncovered src lines and branches."""
    (candidate / "src/adapter.py").write_text(
        '"""Coverage candidate."""\ndef adapt(value: int) -> int:\n'
        "    if value > 0:\n        return value\n    return 0\n",
        encoding="utf-8",
    )
    (candidate / "tests/test_adapter.py").write_text(
        '"""Exercise the positive adapter branch."""\n'
        "from adapter import adapt\n\ndef test_positive() -> None:\n"
        "    assert adapt(3) == 3\n",
        encoding="utf-8",
    )
    replace_profile(
        candidate,
        "[tool.source_scope.owners]",
        '[tool.source_scope.owners]\n"src/adapter.py" = ["tests/test_adapter.py"]',
    )
    assert main(["--root", str(candidate)]) == 0
    env = os.environ.copy()
    env["COVERAGE_FILE"] = str(candidate / "build/coverage/.coverage")
    env["COVERAGE_RCFILE"] = str(candidate / "pyproject.toml")
    env["PYTEST_ADDOPTS"] = (
        "tests/test_adapter.py -rA --cov-report=json:build/coverage/adapter.json"
    )
    result = subprocess.run(
        ["/usr/bin/make", "test"],
        cwd=candidate,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode != 0
    assert "PASSED tests/test_adapter.py::test_positive" in result.stdout
    report = json.loads((candidate / "build/coverage/adapter.json").read_text())
    adapter = report["files"]["src/adapter.py"]
    assert adapter["missing_lines"]
    assert adapter["missing_branches"]
