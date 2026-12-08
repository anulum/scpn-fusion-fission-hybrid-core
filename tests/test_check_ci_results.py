# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — required CI result contracts

"""Consume real-format GitHub needs JSON through the declared gate API and CLI."""

from __future__ import annotations

import json
import os
import runpy
import shutil
from pathlib import Path

import pytest

from check_ci_results import INVENTORY, load_inventory, main, require_success

REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    """Copy the actual versioned producer inventory, not a reduced gate schema."""
    (tmp_path / ".github").mkdir()
    shutil.copyfile(REPOSITORY / INVENTORY, tmp_path / INVENTORY)
    return tmp_path


@pytest.fixture
def needs() -> dict[str, dict[str, object]]:
    """Use the actual required roster and GitHub's result/outputs context shape."""
    return {
        name: {"result": "success", "outputs": {}}
        for name in load_inventory(REPOSITORY).required_jobs
    }


def test_complete_results_accept_without_consulting_outputs(
    candidate: Path, needs: dict[str, dict[str, object]]
) -> None:
    """All exact required successes pass even if outputs contain ordinary strings."""
    needs["static-policy"]["outputs"] = {"build_id": "documented-context-example"}
    require_success(json.dumps(needs), candidate)
    assert load_inventory(candidate).required_jobs == (
        "static-policy",
        "tests",
        "hooks",
        "docs",
        "audit",
        "codeql",
        "inventory",
    )


@pytest.mark.parametrize(
    "job", ["static-policy", "tests", "hooks", "docs", "audit", "codeql", "inventory"]
)
@pytest.mark.parametrize(
    "result", ["failure", "cancelled", "skipped", "unknown", "", None, True]
)
def test_each_non_success_result_refuses(
    candidate: Path, needs: dict[str, dict[str, object]], job: str, result: object
) -> None:
    """Every required category independently blocks failed or unqualified results."""
    needs[job] = {"result": result, "outputs": {"result": "success"}}
    with pytest.raises(ValueError, match="did not succeed"):
        require_success(json.dumps(needs), candidate)


@pytest.mark.parametrize("operation", ["missing", "extra", "nonobject", "no-result"])
def test_exact_result_membership_and_native_shape_are_required(
    candidate: Path, needs: dict[str, dict[str, object]], operation: str
) -> None:
    """A missing lane, unknown lane or malformed job cannot become green."""
    if operation == "missing":
        del needs["audit"]
    elif operation == "extra":
        needs["unowned"] = {"result": "success"}
    elif operation == "nonobject":
        payload = json.dumps(needs).replace(
            '"static-policy": {"result": "success", "outputs": {}}',
            '"static-policy": "success"',
        )
        with pytest.raises(ValueError, match="did not succeed"):
            require_success(payload, candidate)
        return
    else:
        del needs["static-policy"]["result"]
    with pytest.raises(ValueError, match=r"roster|did not succeed"):
        require_success(json.dumps(needs), candidate)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ("", "Expecting value"),
        ("not JSON", "Expecting value"),
        ("[]", "must be an object"),
        ("null", "must be an object"),
        ("NaN", "non-finite JSON"),
        ("Infinity", "non-finite JSON"),
        ("-Infinity", "non-finite JSON"),
        ('{"same":1,"same":2}', "duplicate CI metadata key"),
    ],
)
def test_invalid_or_ambiguous_results_refuse(
    candidate: Path, payload: str, message: str
) -> None:
    """Strict JSON refuses syntax, nonfinite values, nonobjects and duplicates."""
    with pytest.raises(ValueError, match=message):
        require_success(payload, candidate)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("schema", "unknown", "unsupported CI inventory schema"),
        ("schema_version", True, "unsupported CI inventory schema"),
        ("schema_version", "2.0.0", "unsupported CI inventory schema"),
        ("required_jobs", ["static-policy", "static-policy"], "duplicate required"),
        ("required_jobs", ["bad job"], "invalid required"),
        ("required_jobs", [False], "invalid required"),
    ],
)
def test_invalid_inventory_version_and_job_ids_refuse(
    candidate: Path, field: str, value: object, message: str
) -> None:
    """Inventory changes must preserve versioned unique native job identities."""
    policy = load_inventory(candidate).policy
    policy[field] = value
    (candidate / INVENTORY).write_text(json.dumps(policy))
    with pytest.raises(ValueError, match=message):
        load_inventory(candidate)


@pytest.mark.parametrize("jobs", [[], None, "static-policy"])
def test_empty_or_nonlist_inventory_roster_refuses(
    candidate: Path, jobs: object
) -> None:
    """An empty policy cannot manufacture an all-success result."""
    data = load_inventory(candidate).policy
    data["required_jobs"] = jobs
    (candidate / INVENTORY).write_text(json.dumps(data))
    with pytest.raises(ValueError, match="nonempty list"):
        load_inventory(candidate)


def test_symlink_inventory_cannot_redirect_policy(candidate: Path) -> None:
    """The consumer reads the owned regular inventory rather than an alias."""
    path = candidate / INVENTORY
    target = candidate / "other.json"
    path.rename(target)
    path.symlink_to(target)
    with pytest.raises(ValueError, match="owned regular file"):
        load_inventory(candidate)


@pytest.mark.parametrize("kind", ["missing", "directory", "fifo"])
def test_nonregular_inventory_is_refused_before_read(
    candidate: Path, kind: str
) -> None:
    """Missing, directory and FIFO inputs cannot masquerade as versioned policy."""
    path = candidate / INVENTORY
    path.unlink()
    if kind == "directory":
        path.mkdir()
    elif kind == "fifo":
        os.mkfifo(path)
    with pytest.raises(ValueError, match="owned regular file"):
        load_inventory(candidate)


def test_environment_entrypoint_accepts_and_refuses_without_dumping_outputs(
    candidate: Path,
    needs: dict[str, dict[str, object]],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The real environment boundary preserves failure and prints fixed diagnostics."""
    previous = os.environ.get("NEEDS_JSON")
    try:
        os.environ["NEEDS_JSON"] = json.dumps(needs)
        assert main(candidate) == 0
        needs["audit"]["result"] = "failure"
        needs["audit"]["outputs"] = {"opaque": "DO_NOT_LOG_OUTPUT_VALUE"}
        os.environ["NEEDS_JSON"] = json.dumps(needs)
        assert main(candidate) == 1
        del os.environ["NEEDS_JSON"]
        assert main(candidate) == 1
    finally:
        if previous is None:
            os.environ.pop("NEEDS_JSON", None)
        else:
            os.environ["NEEDS_JSON"] = previous
    output = capsys.readouterr()
    assert "All required CI jobs succeeded." in output.out
    assert "CI gate refused" in output.err
    assert "DO_NOT_LOG_OUTPUT_VALUE" not in output.out + output.err


def test_actual_script_entrypoint_consumes_context(
    needs: dict[str, dict[str, object]],
) -> None:
    """The exact script path used by the final job runs its native input contract."""
    previous = os.environ.get("NEEDS_JSON")
    try:
        os.environ["NEEDS_JSON"] = json.dumps(needs)
        with pytest.raises(SystemExit) as outcome:
            runpy.run_path(
                str(REPOSITORY / "tools/check_ci_results.py"), run_name="__main__"
            )
        assert outcome.value.code == 0
    finally:
        if previous is None:
            os.environ.pop("NEEDS_JSON", None)
        else:
            os.environ["NEEDS_JSON"] = previous


def test_real_cli_propagates_missing_results_as_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Actual process execution cannot report a partial GitHub context as success."""
    import sys

    from preflight import run_command_gate

    monkeypatch.setenv("NEEDS_JSON", "{}")
    result = run_command_gate(
        "required-results",
        [sys.executable, "-S", "tools/check_ci_results.py"],
        REPOSITORY,
    )
    assert not result.passed
    assert "CI gate refused" in result.detail


def test_inventory_parent_alias_refuses(candidate: Path) -> None:
    """A redirected metadata directory cannot substitute an owned inventory."""
    original = candidate / ".github"
    target = candidate / "other-github"
    original.rename(target)
    original.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="owned regular file"):
        load_inventory(candidate)
