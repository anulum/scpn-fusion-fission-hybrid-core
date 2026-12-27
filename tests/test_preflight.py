# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — preflight orchestrator tests

"""Contract tests for the fail-closed preflight orchestrator."""

from __future__ import annotations

import shlex
import shutil
import sys
from pathlib import Path

import pytest
import yaml

from preflight import (
    build_gate_plan,
    check_docs,
    docs_gate,
    iter_markdown_files,
    main,
    monorepo_map_path,
    run_command_gate,
    run_gates,
)

REPO = Path(__file__).resolve().parents[1]
MAP_FILE = Path("shared/configs/scpn_reactor_family_repository_map.json")


def test_run_command_gate_passes_on_zero_exit(tmp_path: Path) -> None:
    """A zero-exit command yields a passing gate result."""
    result = run_command_gate("ok", [sys.executable, "-c", "pass"], tmp_path)
    assert result.passed
    assert result.detail == ""


def test_run_command_gate_captures_failure_output(tmp_path: Path) -> None:
    """A non-zero command fails and carries the tool output."""
    command = [sys.executable, "-c", "print('broken'); raise SystemExit(3)"]
    result = run_command_gate("bad", command, tmp_path)
    assert not result.passed
    assert "broken" in result.detail


def test_run_command_gate_silent_failure_reports_exit_code(tmp_path: Path) -> None:
    """A silent non-zero command still reports its exit status."""
    command = [sys.executable, "-c", "raise SystemExit(4)"]
    result = run_command_gate("silent", command, tmp_path)
    assert not result.passed
    assert result.detail == "exit 4"


def test_run_command_gate_fails_closed_on_missing_tool(tmp_path: Path) -> None:
    """A missing executable is a failed gate, never a pass."""
    result = run_command_gate("absent", [str(tmp_path / "no-such-tool")], tmp_path)
    assert not result.passed
    assert "cannot execute" in result.detail


def test_iter_markdown_files_skips_internal_directories(tmp_path: Path) -> None:
    """Markdown under ``.venv`` and ``.git`` is not documentation."""
    (tmp_path / "README.md").write_text("root", encoding="utf-8")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "vendored.md").write_text("skip", encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "notes.md").write_text("skip", encoding="utf-8")
    found = [path.name for path in iter_markdown_files(tmp_path)]
    assert found == ["README.md"]


def test_check_docs_accepts_valid_links(tmp_path: Path) -> None:
    """External, anchor, and resolvable relative links all pass."""
    (tmp_path / "target.md").write_text("target", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        "[ext](https://example.org) [anchor](#top) [rel](target.md)",
        encoding="utf-8",
    )
    assert check_docs(tmp_path) == []


def test_check_docs_reports_broken_relative_link(tmp_path: Path) -> None:
    """A relative link to a missing file is a finding."""
    (tmp_path / "README.md").write_text("[gone](missing.md)", encoding="utf-8")
    findings = check_docs(tmp_path)
    assert len(findings) == 1
    assert "broken relative link" in findings[0]


def test_check_docs_reports_unreadable_file(tmp_path: Path) -> None:
    """A Markdown file that is not UTF-8 is a finding."""
    (tmp_path / "README.md").write_bytes(b"\xff\xfe broken")
    findings = check_docs(tmp_path)
    assert len(findings) == 1
    assert "unreadable" in findings[0]


def test_docs_gate_wraps_findings(tmp_path: Path) -> None:
    """The documentation gate passes and fails on the same evidence."""
    (tmp_path / "README.md").write_text("clean", encoding="utf-8")
    assert docs_gate(tmp_path).passed
    (tmp_path / "README.md").write_text("[gone](missing.md)", encoding="utf-8")
    assert not docs_gate(tmp_path).passed


def test_repository_documentation_is_link_clean() -> None:
    """Every relative link in this repository's documentation resolves."""
    assert check_docs(REPO) == []


def test_gate_plan_covers_every_validation_surface(tmp_path: Path) -> None:
    """The plan names every gate from VALIDATION.md exactly once."""
    names = [name for name, _ in build_gate_plan(tmp_path)]
    assert names == [
        "toolchain",
        "source-scope",
        "ruff-check",
        "ruff-format",
        "bandit",
        "imports",
        "dependencies",
        "mypy",
        "basedpyright",
        "pydoclint",
        "tests",
        "runtime-types",
        "reactor-domain",
        "studio-descriptor",
        "capability-inventory",
        "reuse",
        "api",
        "actionlint",
        "workflows",
        "docs",
        "site",
        "links",
        "changelog",
    ]


def test_the_import_gate_reads_the_sources_of_the_checkout(tmp_path: Path) -> None:
    """A forbidden import is refused though the installed copy has none."""
    shutil.copytree(REPO / "src", tmp_path / "src")
    shutil.copy2(REPO / "pyproject.toml", tmp_path)
    command = dict(build_gate_plan(REPO))["imports"]
    assert command is not None
    assert run_command_gate("imports", command, tmp_path).passed
    module = tmp_path / "src/scpn_fusion_fission_hybrid_core/configuration.py"
    source = module.read_text(encoding="utf-8")
    changed = source.replace(
        "import hashlib\n", "import hashlib\nimport scpn_control\n"
    )
    module.write_text(changed, encoding="utf-8")
    result = run_command_gate("imports", command, tmp_path)
    assert not result.passed
    assert "Device and CAD isolation BROKEN" in result.detail


def test_make_and_the_hooks_run_the_commands_of_the_plan() -> None:
    """A gate cannot differ between the preflight, Make, the hooks and CI."""
    folder = f"{REPO}/.venv/qualified/bin/"
    plan = {
        shlex.join(command).replace(folder, "")
        for _, command in build_gate_plan(REPO)
        if command is not None
    }
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    recipes: list[str] = []
    for target in ("lint", "typecheck", "test"):
        recipe = makefile.split(f"\n{target}: scope\n")[1].split("\n\n")[0]
        for line in recipe.splitlines():
            plain = line.strip().replace('"$(BIN_DIR)"/', "")
            recipes.append(
                plain.replace('"$(PYTHON)" -m ', "").replace('"$(PYTHON)"', "python")
            )
    assert len(recipes) == 10
    assert set(recipes) <= plan
    tests = REPO / ".github" / "workflows" / "reusable-tests.yml"
    steps = yaml.safe_load(tests.read_text(encoding="utf-8"))["jobs"]["run"]["steps"]
    hosted = {
        step["run"].removeprefix(".venv/qualified/bin/python -m ")
        for step in steps
        if " -m pytest " in step.get("run", "")
    }
    assert len(hosted) == 2
    assert hosted <= plan
    text = (REPO / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    entries = {
        hook["id"]: hook["entry"].replace(".venv/qualified/bin/", "")
        for source in yaml.safe_load(text)["repos"]
        for hook in source["hooks"]
        if source["repo"] == "local"
    }
    names = ("bandit", "import-contracts", "declared-dependencies", "mypy-strict")
    assert {entries[name] for name in names} <= plan


def test_gate_plan_adds_map_cross_check_when_map_present() -> None:
    """In the canonical checkout the validator gate carries ``--map``."""
    plan = dict(build_gate_plan(REPO))
    command = plan["reactor-domain"]
    assert command is not None
    map_flag_present = "--map" in command
    expected = monorepo_map_path(REPO) is not None
    assert map_flag_present == expected


def test_monorepo_map_path_finds_the_map_in_an_ancestor(tmp_path: Path) -> None:
    """An ancestor carrying the machine map is found from any depth."""
    monorepo = tmp_path / "monorepo"
    map_file = monorepo / MAP_FILE
    map_file.parent.mkdir(parents=True)
    map_file.write_text("{}", encoding="utf-8")
    repository = monorepo / "03_CODE" / "GROUP" / "REPO"
    repository.mkdir(parents=True)
    assert monorepo_map_path(repository) == map_file


def test_monorepo_map_path_is_none_without_ancestor_context(tmp_path: Path) -> None:
    """A filesystem root has no ancestor context to invent as a monorepo."""
    assert monorepo_map_path(Path(tmp_path.anchor)) is None


def test_gate_plan_carries_map_flag_when_an_ancestor_map_exists(
    tmp_path: Path,
) -> None:
    """The validator gate gains ``--map`` when the map is reachable."""
    monorepo = tmp_path / "monorepo"
    map_file = monorepo / MAP_FILE
    map_file.parent.mkdir(parents=True)
    map_file.write_text("{}", encoding="utf-8")
    repository = monorepo / "REPO"
    repository.mkdir(parents=True)
    command = dict(build_gate_plan(repository))["reactor-domain"]
    assert command is not None
    assert "--map" in command
    assert str(map_file) in command


def test_gate_plan_omits_map_flag_without_ancestor_context(tmp_path: Path) -> None:
    """A root without ancestor context produces no fabricated map argument."""
    command = dict(build_gate_plan(Path(tmp_path.anchor)))["reactor-domain"]
    assert command is not None
    assert "--map" not in command


def test_run_gates_only_docs_pass_and_fail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Running a single gate reports PASS with 0 and FAIL with 1."""
    (tmp_path / "README.md").write_text("clean", encoding="utf-8")
    assert run_gates(tmp_path, "docs") == 0
    assert "preflight: PASS gates=1" in capsys.readouterr().out
    (tmp_path / "README.md").write_text("[gone](missing.md)", encoding="utf-8")
    assert run_gates(tmp_path, "docs") == 1
    output = capsys.readouterr().out
    assert "preflight: FAIL gates_failed=1" in output
    assert "broken relative link" in output


def test_run_gates_rejects_unknown_gate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An unknown gate name is a usage error, not a silent pass."""
    assert run_gates(tmp_path, "no-such-gate") == 2
    assert "unknown gate" in capsys.readouterr().out


def test_run_gates_full_plan_fails_closed_without_toolchain(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A root without its pinned toolchain fails every command gate."""
    (tmp_path / "README.md").write_text("clean", encoding="utf-8")
    assert run_gates(tmp_path, None) == 1
    output = capsys.readouterr().out
    assert "FAIL ruff-check" in output
    assert "PASS docs" in output


def test_main_runs_selected_gate(capsys: pytest.CaptureFixture[str]) -> None:
    """The command-line interface wires ``--root`` and ``--only``."""
    assert main(["--root", str(REPO), "--only", "docs"]) == 0
    assert "preflight: PASS gates=1" in capsys.readouterr().out


def test_actual_preflight_cli_selects_the_source_admission_gate() -> None:
    """Run the real orchestration CLI while executing only its admission gate."""
    result = run_command_gate(
        "source-cli",
        [sys.executable, "tools/preflight.py", "--only", "source-scope"],
        REPO,
    )
    assert result.passed, result.detail


def test_private_operational_markdown_is_not_public_documentation(
    tmp_path: Path,
) -> None:
    """Internal ignored records cannot enter the public documentation gate."""
    (tmp_path / "docs/internal").mkdir(parents=True)
    (tmp_path / "docs/internal/private.md").write_text(
        "[internal custody](absent-private-evidence.md)", encoding="utf-8"
    )
    public = tmp_path / "docs/public.md"
    public.write_text("Public documentation.", encoding="utf-8")
    assert list(iter_markdown_files(tmp_path)) == [public]
    assert check_docs(tmp_path) == []
