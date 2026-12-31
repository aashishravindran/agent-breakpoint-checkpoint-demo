"""Local SDK model implementation drives a real function-tool execution."""

import json
from pathlib import Path

from agents import Agent, Model, ModelResponse, RunConfig, Runner, function_tool
from agents.usage import Usage
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)


class LocalModel(Model):
    async def get_response(self, system_instructions, input, *args, **kwargs):
        outputs = (
            [
                item
                for item in input
                if isinstance(item, dict) and item.get("type") == "function_call_output"
            ]
            if isinstance(input, list)
            else []
        )
        if outputs:
            output = ResponseOutputMessage(
                id="message",
                role="assistant",
                status="completed",
                type="message",
                content=[
                    ResponseOutputText(
                        type="output_text",
                        text=str(outputs[-1]["output"]),
                        annotations=[],
                    )
                ],
            )
        else:
            output = ResponseFunctionToolCall(
                id="call",
                call_id="lookup-1",
                name="lookup",
                arguments="{}",
                type="function_call",
            )
        return ModelResponse(output=[output], usage=Usage(), response_id=None)

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError("This local example uses non-streaming runs")
        yield


def run(data_dir):
    folder = Path(data_dir)

    @function_tool
    def lookup() -> str:
        """Look up the synthetic parcel status in the local catalog."""
        return json.loads((folder / "input.json").read_text())["status"]

    agent = Agent(name="Parcel", model=LocalModel(), tools=[lookup])
    result = Runner.run_sync(
        agent, "Look up my parcel", run_config=RunConfig(tracing_disabled=True)
    )
    answer = str(result.final_output)
    (folder / "output.json").write_text(json.dumps({"status": answer}))
    return answer


if __name__ == "__main__":
    import sys

    print(run(sys.argv[1]))
