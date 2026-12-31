import subprocess
import sys
from typing import TypedDict

import pytest
from agent_breakpoint.compat import langgraph_check
from langgraph.graph import END, START, StateGraph

from demo import (
    APPROVED,
    THREAD,
    Effect,
    audit,
    cases,
    checkpoint,
    commit,
    crash_fixture,
    ledger,
)


@pytest.fixture(scope="module")
def matrix(tmp_path_factory):
    return {name[0]: r for name, r in cases(tmp_path_factory.mktemp("matrix"))}


def test_state_channels_compatible(matrix):
    assert all(r.state_errors == [] for r in matrix.values())


def test_state_checker_detects_removed_channel(tmp_path):
    class Removed(TypedDict, total=False):
        request: dict

    root = tmp_path / "old"
    crash_fixture(root)
    with checkpoint(root) as saver:
        builder = StateGraph(Removed)
        builder.add_node("issue", lambda state: {})
        builder.add_edge(START, "issue")
        builder.add_edge("issue", END)
        errors = langgraph_check(builder.compile(checkpointer=saver), THREAD)
        assert any("refund_key" in e for e in errors)


@pytest.mark.parametrize("code", "ABKD")
def test_exact_refund(matrix, code):
    result = matrix[code]
    assert result.rows == {"refund/R17": APPROVED}
    assert result.claim == [APPROVED]
    assert result.errors == []


def test_upgrade_duplicates_and_underreports(matrix):
    result = matrix["C"]
    assert result.rows == {"refund/R17": APPROVED, "attempt/return-42": APPROVED}
    assert result.claim == [APPROVED]
    assert result.errors == [
        "ledger differs from authorization",
        "incomplete or inaccurate claim",
    ]


def test_authorized_split():
    parts = [Effect("P1", "O42", 500), Effect("P2", "O42", 700)]
    assert audit(parts, parts[::-1], parts, True) == []
    assert audit(parts, [APPROVED], [APPROVED], True)
    assert audit(parts, parts, parts, False)
    assert audit(parts, parts, [], True)


@pytest.mark.parametrize(
    "wrong",
    [Effect("R17", "O43", 1200), Effect("X", "O42", 1200), Effect("R17", "O42", 1300)],
)
def test_unauthorized_change(tmp_path, wrong):
    assert audit([APPROVED], [wrong], [wrong], True)
    commit(tmp_path / "ledger.db", "key", APPROVED)
    with pytest.raises(ValueError):
        commit(tmp_path / "ledger.db", "key", wrong)
    assert ledger(tmp_path) == {"key": APPROVED}


@pytest.mark.parametrize(
    "args,status", [([], 0), (["--gate", "broken"], 1), (["--gate", "fixed"], 0)]
)
def test_cli(args, status):
    proc = subprocess.run(
        [sys.executable, "demo.py", *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == status, proc.stderr
    assert ("ledger differs" in proc.stdout) == ("fixed" not in args)
    assert ("(expected)" in proc.stdout) == (not args)
