# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — workflow modularity guard tests

"""Exercise every fail-closed branch of the workflow modularity guard."""

from __future__ import annotations

import contextlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from audit_workflows import audit, main

from preflight import run_command_gate

REPO = Path(__file__).resolve().parent.parent
INVENTORY = ".github/workflow-inventory.json"
WORKFLOWS = ".github/workflows"


def _tree(tmp_path: Path) -> Path:
    """Copy the committed workflow surface into a scratch repository root.

    Parameters
    ----------
    tmp_path
        Pytest-provided scratch directory.

    Returns
    -------
    Path
        Root of the copied surface.
    """
    root = tmp_path / "repo"
    (root / ".github").mkdir(parents=True)
    shutil.copytree(REPO / WORKFLOWS, root / WORKFLOWS)
    shutil.copy(REPO / INVENTORY, root / INVENTORY)
    return root


def _mutate_inventory(root: Path, **overrides: Any) -> None:
    """Rewrite top-level inventory fields in place.

    Parameters
    ----------
    root
        Scratch repository root.
    **overrides
        Top-level fields to replace.
    """
    path = root / INVENTORY
    record = json.loads(path.read_text(encoding="utf-8"))
    record.update(overrides)
    path.write_text(json.dumps(record), encoding="utf-8")


def _edit(root: Path, name: str, old: str, new: str) -> None:
    """Apply one exact textual substitution to a workflow file.

    Parameters
    ----------
    root
        Scratch repository root.
    name
        Workflow file name.
    old
        Exact text to replace (must be present).
    new
        Replacement text.
    """
    path = root / WORKFLOWS / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _mutate_entry(root: Path, name: str, **changes: Any) -> None:
    """Change one actual inventoried lane while retaining all other policy fields."""
    path = root / INVENTORY
    data = json.loads(path.read_text(encoding="utf-8"))
    entry = next(row for row in data["workflows"] if row["file"] == name)
    entry.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_committed_tree_is_compliant() -> None:
    """The committed workflow surface passes its own guard."""
    assert audit(REPO) == []


@pytest.mark.parametrize("suffix", [".yml", ".yaml"])
def test_real_commit_hook_rejects_unregistered_workflow(
    tmp_path: Path, suffix: str
) -> None:
    """Both supported YAML suffixes reach the actual configured pre-commit guard."""
    root = _tree(tmp_path)
    shutil.copytree(
        REPO / "tools", root / "tools", ignore=shutil.ignore_patterns("__pycache__")
    )
    shutil.copyfile(REPO / ".pre-commit-config.yaml", root / ".pre-commit-config.yaml")
    (root / ".venv").symlink_to(REPO / ".venv", target_is_directory=True)
    initialised = run_command_gate(
        "candidate-git", ["/usr/bin/git", "init", "--initial-branch=main"], root
    )
    assert initialised.passed, initialised.detail
    filename = WORKFLOWS + "/unexpected" + suffix
    (root / filename).write_text("name: Unregistered\non: push\njobs: {}\n")
    checked = run_command_gate(
        "actual-workflow-hook",
        [
            str(Path(sys.executable).with_name("pre-commit")),
            "run",
            "workflow-modularity",
            "--files",
            filename,
        ],
        root,
    )
    assert not checked.passed, checked.detail
    assert "unexpected" + suffix in checked.detail


def test_main_reports_pass_for_committed_tree(capsys: Any) -> None:
    """The command-line entry point reports PASS for the committed tree."""
    assert main([str(REPO)]) == 0
    assert "workflow-audit: PASS" in capsys.readouterr().out


def test_main_defaults_to_working_directory(capsys: Any) -> None:
    """Without arguments the guard audits the current working directory."""
    with contextlib.chdir(REPO):
        assert main([]) == 0
    capsys.readouterr()


def test_main_fails_closed_without_inventory(tmp_path: Path, capsys: Any) -> None:
    """A missing inventory is a failure, never a pass."""
    assert main([str(tmp_path)]) == 1
    assert "inventory unreadable" in capsys.readouterr().out


def test_wrong_schema_and_version_are_rejected(tmp_path: Path) -> None:
    """Schema identifier and version are pinned."""
    root = _tree(tmp_path)
    _mutate_inventory(root, schema="other", schema_version="9.9.9")
    errors = audit(root)
    assert any("wrong schema identifier" in error for error in errors)
    assert any("wrong schema_version" in error for error in errors)


@pytest.mark.parametrize("filename", ["stray.yml", "stray.yaml"])
def test_undeclared_workflow_file_is_rejected(tmp_path: Path, filename: str) -> None:
    """Every workflow file must be declared exactly once."""
    root = _tree(tmp_path)
    (root / WORKFLOWS / filename).write_text("name: stray\n", encoding="utf-8")
    errors = audit(root)
    assert any("differ from tree" in error for error in errors)


def test_unknown_kind_and_category_are_rejected(tmp_path: Path) -> None:
    """Kind and category vocabulary is closed."""
    root = _tree(tmp_path)
    path = root / INVENTORY
    record = json.loads(path.read_text(encoding="utf-8"))
    record["workflows"][3]["kind"] = "mystery"
    record["workflows"][3]["category"] = 99
    path.write_text(json.dumps(record), encoding="utf-8")
    errors = audit(root)
    assert any("unknown kind" in error for error in errors)
    assert any("outside the taxonomy" in error for error in errors)
    assert any("must partition 1..11" in error for error in errors)


def test_size_ceilings_fail_closed(tmp_path: Path) -> None:
    """Byte and line ceilings bound every workflow file."""
    root = _tree(tmp_path)
    _mutate_inventory(root, size_limits={"max_lines": 1, "max_bytes": 1})
    errors = audit(root)
    assert any("exceeds byte ceiling" in error for error in errors)
    assert any("exceeds line ceiling" in error for error in errors)


def test_yaml_parse_failure_is_reported(tmp_path: Path) -> None:
    """A syntactically broken workflow is a finding, not a crash."""
    root = _tree(tmp_path)
    (root / WORKFLOWS / "docs.yml").write_text("jobs: [::\n", encoding="utf-8")
    errors = audit(root)
    assert any("YAML parse failure" in error for error in errors)


def test_missing_jobs_mapping_is_rejected(tmp_path: Path) -> None:
    """A workflow without a jobs mapping is rejected."""
    root = _tree(tmp_path)
    (root / WORKFLOWS / "docs.yml").write_text("name: Docs\n", encoding="utf-8")
    errors = audit(root)
    assert any("no jobs mapping" in error for error in errors)


def test_job_set_drift_is_rejected(tmp_path: Path) -> None:
    """Declared and real job names must match exactly."""
    root = _tree(tmp_path)
    _edit(root, "docs.yml", "  validate:", "  renamed:")
    errors = audit(root)
    assert any("differ from declared" in error for error in errors)


def test_reusable_must_expose_only_workflow_call(tmp_path: Path) -> None:
    """A reusable workflow must not carry direct triggers."""
    root = _tree(tmp_path)
    _edit(root, "reusable-tests.yml", "on:\n  workflow_call:", "on:\n  push:")
    errors = audit(root)
    assert any("must expose only workflow_call" in error for error in errors)


def test_only_reusables_may_expose_workflow_call(tmp_path: Path) -> None:
    """A standalone workflow must not be callable."""
    root = _tree(tmp_path)
    _edit(root, "scorecard.yml", "on:\n  push:", "on:\n  workflow_call:\n  push:")
    errors = audit(root)
    assert any("only reusable workflows may expose" in error for error in errors)


def test_scalar_trigger_is_normalised(tmp_path: Path) -> None:
    """Normalise a native standalone trigger without changing callable policy."""
    root = _tree(tmp_path)
    path = root / WORKFLOWS / "scorecard.yml"
    source = path.read_text(encoding="utf-8")
    begin = source.index("on:\n")
    finish = source.index("permissions:", begin)
    path.write_text(
        source[:begin] + "on: push" + "\n\n" + source[finish:], encoding="utf-8"
    )
    assert audit(root) == []


def test_quoted_on_key_is_recognised(tmp_path: Path) -> None:
    """Normalise a native standalone trigger without changing callable policy."""
    root = _tree(tmp_path)
    path = root / WORKFLOWS / "scorecard.yml"
    source = path.read_text(encoding="utf-8")
    begin = source.index("on:\n")
    finish = source.index("permissions:", begin)
    path.write_text(
        source[:begin] + '"on":\n  push:' + "\n\n" + source[finish:], encoding="utf-8"
    )
    assert audit(root) == []


def test_cross_category_needs_are_rejected(tmp_path: Path) -> None:
    """Only the coordinator may declare job dependencies."""
    root = _tree(tmp_path)
    _edit(root, "docs.yml", "  validate:\n", "  validate:\n    needs: []\n")
    errors = audit(root)
    assert any("cross-category needs" in error for error in errors)


def test_unpinned_action_is_rejected(tmp_path: Path) -> None:
    """Every third-party action must be pinned to a full commit SHA."""
    root = _tree(tmp_path)
    _edit(
        root,
        "docs.yml",
        "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
        "actions/checkout@v7",
    )
    errors = audit(root)
    assert any("unpinned action reference" in error for error in errors)


def test_coordinator_extra_top_key_is_rejected(tmp_path: Path) -> None:
    """The coordinator carries only policy, calls and the gate."""
    root = _tree(tmp_path)
    _edit(root, "ci.yml", "name: CI\n", "name: CI\nenv:\n  STRAY: value\n")
    errors = audit(root)
    assert any("unexpected top-level keys" in error for error in errors)


def test_coordinator_call_job_must_use_local_reusable(tmp_path: Path) -> None:
    """A coordinator call job must reference a same-repository reusable."""
    root = _tree(tmp_path)
    _edit(
        root,
        "ci.yml",
        "    uses: ./.github/workflows/reusable-tests.yml",
        "    uses: other/repo/.github/workflows/x.yml"
        "@0000000000000000000000000000000000000000",
    )
    errors = audit(root)
    assert any("is not a local reusable call" in error for error in errors)
    assert any(
        "differ from\ndeclared reusables".replace("\n", " ") in error
        for error in errors
    )


def test_coordinator_call_job_must_not_embed_steps(tmp_path: Path) -> None:
    """A coordinator call job must not carry inline steps."""
    root = _tree(tmp_path)
    _edit(
        root,
        "ci.yml",
        "    uses: ./.github/workflows/reusable-tests.yml\n",
        "    uses: ./.github/workflows/reusable-tests.yml\n    steps: []\n",
    )
    errors = audit(root)
    assert any("must not embed steps" in error for error in errors)


def test_gate_must_exist(tmp_path: Path) -> None:
    """The aggregate gate job is mandatory."""
    root = _tree(tmp_path)
    _edit(root, "ci.yml", "  gate:", "  gatex:")
    errors = audit(root)
    assert any("aggregate gate job missing" in error for error in errors)


def test_gate_needs_every_category(tmp_path: Path) -> None:
    """The gate must depend on every category call exactly once."""
    root = _tree(tmp_path)
    _edit(
        root,
        "ci.yml",
        "    needs: [static-policy, tests, hooks, docs, audit, codeql, inventory]",
        "    needs: [tests]",
    )
    errors = audit(root)
    assert any("gate must need every category call" in error for error in errors)


def test_gate_must_run_always(tmp_path: Path) -> None:
    """The gate must run even when a category fails or is cancelled."""
    root = _tree(tmp_path)
    _edit(root, "ci.yml", "    if: always()", "    if: success()")
    errors = audit(root)
    assert any("if: always()" in error for error in errors)


def test_gate_script_must_fail_closed(tmp_path: Path) -> None:
    """The gate script must inspect results and exit non-zero on defect."""
    root = _tree(tmp_path)
    _edit(root, "ci.yml", "run: python tools/check_ci_results.py", "run: true")
    errors = audit(root)
    assert any("exact result consumer once" in error for error in errors)


def test_exactly_one_coordinator_is_required(tmp_path: Path) -> None:
    """Zero or two coordinators are both rejected."""
    root = _tree(tmp_path)
    path = root / INVENTORY
    record = json.loads(path.read_text(encoding="utf-8"))
    record["workflows"][1]["kind"] = "coordinator"
    path.write_text(json.dumps(record), encoding="utf-8")
    errors = audit(root)
    assert any("exactly one coordinator" in error for error in errors)


def test_unparsed_coordinator_skips_contract_check(tmp_path: Path) -> None:
    """A coordinator that fails YAML parsing reports only the parse error."""
    root = _tree(tmp_path)
    (root / WORKFLOWS / "ci.yml").write_text("jobs: [::\n", encoding="utf-8")
    errors = audit(root)
    assert any("YAML parse failure" in error for error in errors)
    assert not any("aggregate gate job missing" in error for error in errors)


def test_actual_command_line_accepts_current_and_refuses_invalid_input(
    tmp_path: Path,
) -> None:
    """Measure the real CLI guard without a coverage exclusion or a mocked tool."""
    import sys

    from preflight import run_command_gate

    root = Path(__file__).resolve().parents[1]
    valid = run_command_gate(
        "owning-cli", [sys.executable, "tools/audit_workflows.py"], root
    )
    assert valid.passed, valid.detail
    invalid = run_command_gate(
        "owning-cli", [sys.executable, "tools/audit_workflows.py", str(tmp_path)], root
    )
    assert not invalid.passed
    assert "FAIL" in invalid.detail


@pytest.mark.parametrize(
    "triggers",
    [
        None,
        "workflow_call",
        [False],
        ["workflow_call", "workflow_call"],
        ["workflow_dispatch"],
        ["workflow_call", "push"],
        ["workflow_call"],
    ],
)
def test_callable_trigger_contract_refuses_drift(
    tmp_path: Path, triggers: object
) -> None:
    """Callable lanes keep their exact manual and scheduled producer surfaces."""
    root = _tree(tmp_path)
    _mutate_entry(root, "docs.yml", triggers=triggers)
    assert any("callable trigger" in error for error in audit(root))


def test_callable_direct_push_is_not_a_duplicate_head_run(tmp_path: Path) -> None:
    """The coordinator owns push/PR work; a second direct invocation is rejected."""
    root = _tree(tmp_path)
    _edit(root, "docs.yml", "  workflow_call:", "  workflow_call:\n  push:")
    assert any("callable trigger policy differs" in error for error in audit(root))


@pytest.mark.parametrize("category", [True, [], {}, "8", 0, 12])
def test_category_is_an_ordinal_not_boolean_or_container(
    tmp_path: Path, category: object
) -> None:
    """Malformed category identity cannot hide inside a valid taxonomy partition."""
    root = _tree(tmp_path)
    _mutate_entry(root, "docs.yml", category=category)
    assert any("category outside the taxonomy" in error for error in audit(root))


@pytest.mark.parametrize(
    ("before", "after", "message"),
    [
        (
            "run: python tools/check_ci_results.py",
            "run: python tools/check_ci_results.py || true",
            "exact result consumer",
        ),
        (
            "          NEEDS_JSON: ${{ toJSON(needs) }}",
            "          NEEDS_JSON: success",
            "fail closed",
        ),
        (
            "        env:\n          NEEDS_JSON:",
            "        env:\n          UNOWNED_CONTEXT:",
            "fail closed",
        ),
        (
            "        run: python tools/check_ci_results.py",
            "        if: success()\n        run: python tools/check_ci_results.py",
            "fail closed",
        ),
        (
            "        run: python tools/check_ci_results.py",
            (
                "        continue-on-error: true\n"
                "        run: python tools/check_ci_results.py"
            ),
            "fail closed",
        ),
        ("  gate:\n", "  gate:\n    continue-on-error: true\n", "fail closed"),
    ],
)
def test_gate_actual_consumer_binding_refuses_bypass(
    tmp_path: Path, before: str, after: str, message: str
) -> None:
    """The exact executable consumes all needs and propagates its failure."""
    root = _tree(tmp_path)
    _edit(root, "ci.yml", before, after)
    assert any(message in error for error in audit(root))


def test_duplicate_result_consumer_is_not_accepted(tmp_path: Path) -> None:
    """A second result interpreter cannot substitute for the single gate contract."""
    root = _tree(tmp_path)
    block = (
        "      - name: Require every inventoried category result\n"
        "        env:\n"
        "          NEEDS_JSON: ${{ toJSON(needs) }}\n"
        "        run: python tools/check_ci_results.py\n"
    )
    _edit(root, "ci.yml", block, block + block)
    assert any("exact result consumer once" in error for error in audit(root))


@pytest.mark.parametrize("environment", [None, [], "NEEDS_JSON"])
def test_result_context_requires_a_mapping(tmp_path: Path, environment: object) -> None:
    """Malformed environment metadata refuses before interpreting job results."""
    root = _tree(tmp_path)
    old = "        env:\n          NEEDS_JSON: ${{ toJSON(needs) }}"
    replacement = "        env: " + json.dumps(environment)
    _edit(root, "ci.yml", old, replacement)
    assert any("fail closed" in error for error in audit(root))


@pytest.mark.parametrize(
    "needs",
    [
        "tests",
        None,
        [["tests"]],
        [
            "static-policy",
            "tests",
            "hooks",
            "docs",
            "audit",
            "codeql",
            "inventory",
            "tests",
        ],
    ],
)
def test_gate_needs_is_the_unique_complete_roster(
    tmp_path: Path, needs: object
) -> None:
    """Require unique dependencies with the native list shape."""
    root = _tree(tmp_path)
    old = "    needs: [static-policy, tests, hooks, docs, audit, codeql, inventory]"
    _edit(root, "ci.yml", old, "    needs: " + json.dumps(needs))
    assert any("gate must need every category" in error for error in audit(root))


@pytest.mark.parametrize("roster", [[], ["tests"], ["tests", "tests"]])
def test_inventory_and_call_job_rosters_cannot_diverge(
    tmp_path: Path, roster: list[str]
) -> None:
    """Changing the consumer policy cannot remove a required producer silently."""
    root = _tree(tmp_path)
    _mutate_inventory(root, required_jobs=roster)
    assert any("required job roster" in error for error in audit(root))


@pytest.mark.parametrize("payload", ["[]", "null", "not-json"])
def test_inventory_nonobject_or_invalid_json_is_a_refusal(
    tmp_path: Path, payload: str
) -> None:
    """Unparseable or nonobject policy never reaches an assumed graph shape."""
    root = _tree(tmp_path)
    (root / INVENTORY).write_text(payload, encoding="utf-8")
    assert audit(root)
