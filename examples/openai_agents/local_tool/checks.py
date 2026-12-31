"""Test-only starting data and independently specified output contract."""

import json
from pathlib import Path
from shutil import copyfile

FIXTURES = Path(__file__).parent / "fixtures"


def seed(sandbox, name):
    folder = sandbox.root / "data"
    folder.mkdir(parents=True, exist_ok=True)
    copyfile(FIXTURES / f"{name}.json", folder / "input.json")


def good(sandbox):
    seed(sandbox, "good")


def bad(sandbox):
    # A pre-seeded incorrect input; the app follows exactly the same execution logic.
    seed(sandbox, "bad")


def correct(sandbox, outcome):
    actual = json.loads((sandbox.root / "data/output.json").read_text())
    expected = json.loads((FIXTURES / "expected.json").read_text())
    ok = actual == expected and outcome.answer == "Delivered"
    return ok, f"expected {expected!r}; observed {actual!r}; answer={outcome.answer!r}"
