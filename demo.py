"""Compatibility entry point; the independent advanced demo lives under examples/."""

import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    folder = Path(__file__).parent / "examples/langgraph/checkpoint_recovery"
    sys.path.insert(0, str(folder))
    runpy.run_path(str(folder / "demo.py"), run_name="__main__")
