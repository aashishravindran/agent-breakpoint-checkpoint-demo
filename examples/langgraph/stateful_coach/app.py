"""Deterministic conditional graph; no testing-harness imports."""

import json
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    injured: bool
    plan: str


def run(data_dir):
    profile = json.loads((Path(data_dir) / "input.json").read_text())
    graph = StateGraph(State)
    graph.add_node("triage", lambda state: {})
    graph.add_node("rest", lambda state: {"plan": "Rest"})
    graph.add_node("train", lambda state: {"plan": "Train"})
    graph.add_edge(START, "triage")
    graph.add_conditional_edges(
        "triage",
        lambda state: "rest" if state["injured"] else "train",
        ["rest", "train"],
    )
    graph.add_edge("rest", END)
    graph.add_edge("train", END)
    result = graph.compile().invoke({"injured": profile["injured"], "plan": ""})
    (Path(data_dir) / "output.json").write_text(json.dumps(result))
    return result["plan"]


if __name__ == "__main__":
    import sys

    print(run(sys.argv[1]))
