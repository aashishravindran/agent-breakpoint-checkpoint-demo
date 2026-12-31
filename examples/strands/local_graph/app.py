"""Strands Graph with local executors: reserve inventory, then issue a receipt."""

import json
from pathlib import Path

from strands.multiagent import GraphBuilder
from strands.multiagent.base import MultiAgentBase, MultiAgentResult, Status


class Stage(MultiAgentBase):
    def __init__(self, name, folder):
        super().__init__()
        self.id, self.folder = name, folder

    async def invoke_async(self, task, invocation_state=None, **kwargs):
        if self.id == "reserve":
            stock = json.loads((self.folder / "input.json").read_text())
            (self.folder / "reservation.json").write_text(
                json.dumps({"reserved": min(stock["available"], 2)})
            )
        else:
            receipt = json.loads((self.folder / "reservation.json").read_text())
            (self.folder / "output.json").write_text(json.dumps(receipt))
        return MultiAgentResult(status=Status.COMPLETED)


def run(data_dir):
    folder = Path(data_dir)
    builder = GraphBuilder()
    builder.add_node(Stage("reserve", folder), "reserve")
    builder.add_node(Stage("receipt", folder), "receipt")
    builder.add_edge("reserve", "receipt")
    builder.set_entry_point("reserve")
    result = builder.build()("Reserve two synthetic items")
    if result.status != Status.COMPLETED:
        raise RuntimeError("reservation graph failed")
    return str(json.loads((folder / "output.json").read_text())["reserved"])


if __name__ == "__main__":
    import sys

    print(run(sys.argv[1]))
