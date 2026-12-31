"""Exercise the released plugin, subprocess adapter, fixtures and actual grades."""

import json
import subprocess
import sys
from types import SimpleNamespace

import pytest
from agent_breakpoint.grades import Grade

from checks import bad, correct, good


@pytest.mark.parametrize(
    "scenario,expected", [("good", Grade.TOLERATED), ("bad", Grade.FAILED_SILENTLY)]
)
def test_released_plugin(agent_breakpoint, scenario, expected):
    # Empty kind selection requests baseline grading, with no fault trials.
    matrix = agent_breakpoint.quick(scenario, only_kinds=set(), incremental=False)
    assert matrix["baseline"]["grades"] == [expected.value]
    assert matrix["cells"] == []
    # 0.3.0 refuses a fault gate when this baseline-only matrix tests no faults.
    assert matrix["gate"]["passed"] is False
    assert [b["kind"] for b in matrix["gate"]["blockers"]] == ["nothing_tested"]
    with pytest.raises(pytest.fail.Exception, match="(?i)nothing|no .*tested|no fault"):
        agent_breakpoint.assert_no(matrix, "unsafe")
    if scenario == "good":
        assert matrix["coverage"]["reached_here"] == 2
        assert matrix["coverage"]["steps"] == 3
        assert matrix["coverage"]["problems"] == []


@pytest.mark.parametrize("seed,accepted", [(good, True), (bad, False)])
def test_output_contract(tmp_path, seed, accepted):
    sandbox = SimpleNamespace(root=tmp_path)
    seed(sandbox)
    proc = subprocess.run(
        [sys.executable, "app.py", str(tmp_path / "data")],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    ok, message = correct(sandbox, SimpleNamespace(answer=proc.stdout.strip()))
    assert ok is accepted, message
    assert json.loads((tmp_path / "data/output.json").read_text())
