# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Fusion Fission Hybrid Core — tests of the fuzzer's seeds and changes

"""The fuzzer starts from valid documents and its changes reach every parser.

A fuzzer that stays in front of the first check of a parser ends without an error,
so this module shows without the fuzzer how far the changes get.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_configuration import synthetic_configuration
from test_plan_envelope import fixture_envelope

import fuzz_documents
from documents import PARSERS, SEEDS, canonical, change_document, check_every_parser
from observability_fixtures import synthetic_plan
from scpn_fusion_fission_hybrid_core.configuration import configuration_from_bytes
from scpn_fusion_fission_hybrid_core.errors import DeviceConfigurationError

REPOSITORY = Path(__file__).resolve().parents[1]
CHANGES = 3_000


def drop_the_first_byte(data: bytes, max_size: int) -> bytes:
    """Stand for the byte mutation, which belongs to the fuzzer."""
    return data[1 : max_size + 1]


@pytest.mark.parametrize("name", sorted(PARSERS))
def test_each_seed_belongs_to_one_parser(name: str) -> None:
    """A seed is accepted by the parser it is named after and by no other."""
    assert check_every_parser(SEEDS[name]) == [name]


def test_the_seeds_are_the_documents_of_the_other_tests() -> None:
    """A change of a document format needs a new seed."""
    assert SEEDS["configuration"] == synthetic_configuration().canonical_bytes()
    assert SEEDS["envelope"] == fixture_envelope().canonical_bytes()
    assert SEEDS["plan"] == synthetic_plan().canonical_bytes()


def test_a_parser_that_accepts_a_second_spelling_is_reported() -> None:
    """A reader that corrects the spelling first breaks the contract."""
    parsers = {
        "lenient": (
            lambda data: configuration_from_bytes(canonical(json.loads(data))),
            DeviceConfigurationError,
        )
    }
    seed = SEEDS["configuration"]
    assert check_every_parser(seed, parsers) == ["lenient"]
    with pytest.raises(ValueError, match=r"^lenient: .* second spelling$"):
        check_every_parser(seed.replace(b":", b": "), parsers)


def test_the_changes_reach_every_parser() -> None:
    """Each parser accepts some changes and refuses others for many reasons."""
    seeds = list(SEEDS.values())
    accepted = dict.fromkeys(PARSERS, 0)
    refusals: dict[str, set[str]] = {name: set() for name in PARSERS}
    for number in range(CHANGES):
        data = change_document(
            seeds[number % len(seeds)], 65_536, number, drop_the_first_byte
        )
        for name in check_every_parser(data):
            accepted[name] += data != SEEDS[name]
        for name, (parse, refusal) in PARSERS.items():
            try:
                parse(data)
            except refusal as error:
                refusals[name].add(str(error).partition(":")[0])
    assert min(accepted.values()) > 0, accepted
    assert min(map(len, refusals.values())) >= 10, refusals


def test_a_change_repeats_from_its_seed() -> None:
    """The fuzzer can repeat an input that it reports."""
    for number in range(50):
        first, second = (
            change_document(SEEDS["plan"], 65_536, number, drop_the_first_byte)
            for _ in range(2)
        )
        assert first == second


@pytest.mark.parametrize("data", [b"", b"[]", b"{}", b"\xff", b"[" * 100_000])
def test_an_input_that_is_no_object_is_replaced_by_a_seed(data: bytes) -> None:
    """Bytes without a JSON object lead back to a document or to the byte mutation."""
    results = {
        change_document(data, 65_536, number, drop_the_first_byte)
        for number in range(40)
    }
    assert any(len(result) > 200 for result in results)


def test_a_document_too_deep_to_copy_gives_way_to_the_byte_mutation() -> None:
    """The change of a deeply nested value ends in a result and in no error."""
    data = b'{"a":' + b"[" * 2_000 + b"]" * 2_000 + b"}\n"
    results = [
        change_document(data, 65_536, number, drop_the_first_byte)
        for number in range(60)
    ]
    assert any(result != data[1:] for result in results)
    assert results.count(data[1:]) > 60 / 8 * 2


def test_a_document_may_lose_its_last_member() -> None:
    """An empty object is an input like any other and ends the changes."""
    seed = json.loads(SEEDS["configuration"])
    name = min(seed)
    results = {
        change_document(
            canonical({name: seed[name]}), 65_536, number, drop_the_first_byte
        )
        for number in range(400)
    }
    assert b"{}\n" in results


def test_no_change_exceeds_the_limit() -> None:
    """A document that grows too long gives way to the byte mutation."""
    for number in range(200):
        assert (
            len(change_document(SEEDS["plan"], 300, number, drop_the_first_byte)) <= 300
        )


def test_the_fuzzer_uses_the_changes_and_the_contract() -> None:
    """The two functions that the fuzzer calls are the ones of this module."""
    data = SEEDS["plan"]
    limit = fuzz_documents.MAX_BYTES
    changed = change_document(data, limit, 1, drop_the_first_byte)
    assert changed != data[1:]
    assert fuzz_documents.change(data, limit, 1) == changed
    fuzz_documents.consume(data)
    fuzz_documents.consume(changed)


def test_the_fuzzer_starts_from_the_seeds_and_finds_new_inputs(tmp_path: Path) -> None:
    """A short run of the real fuzzer ends without an error and keeps inputs."""
    found = tmp_path / "found"
    found.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(REPOSITORY / "fuzz/fuzz_documents.py"),
            "-atheris_runs=400",
            "-seed=1",
            str(found),
            str(REPOSITORY / "fuzz/seeds"),
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(REPOSITORY / "src")},
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0, result.stderr[-2_000:]
    assert len(list(found.iterdir())) > 0
    assert not list(tmp_path.glob("crash-*"))
