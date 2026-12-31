# Agent Breakpoint developer examples

Run deterministic local applications through the **published Agent Breakpoint 0.3.0** development harness. No API keys, paid model calls or external business services. Each example has its own application, tests, walkthrough, dependencies and lockfile. The root is an index; install only the workflow you choose.

| Workflow | Framework version | Demonstrates | Entry point / limitation |
| --- | --- | --- | --- |
| [Conditional coach](examples/langgraph/stateful_coach) | LangGraph 1.3.6 | Conditional routing, fixture contract, CLI baseline, pytest | `app:run`; no recovery claims |
| [Checkpoint recovery](examples/langgraph/checkpoint_recovery) | LangGraph 1.3.6 | Five-case cross-version semantic correctness | `python demo.py`; advanced custom Python, not native YAML |
| [Local function tool](examples/openai_agents/local_tool) | OpenAI Agents SDK 0.30.0 | Real Runner and local tool with deterministic SDK model | `app:run`; no hosted model |
| [Reservation graph](examples/strands/local_graph) | Strands 1.71.0 | Ordered local graph executors and durable receipt | `app:run`; no model/session demonstration |

## Quickstart

Use Python 3.12 and uv. Select **one** folder:

```sh
cd examples/langgraph/stateful_coach
# Alternatives: examples/openai_agents/local_tool or examples/strands/local_graph
uv sync --locked
uv run --locked agent-breakpoint record --no-matrix -s good
uv run --locked agent-breakpoint record --no-matrix -s bad
uv run --locked python -m pytest -q
```

The leaf README also shows the normal application run and a short terminal walkthrough. The two records are real baseline grades: good is Tolerated, bad is Failed silently. Both record commands exit 0 in release 0.3.0; **pytest assertions gate correctness**. The bad input is a pre-seeded expected-negative fixture, so default CI stays green. These baseline-only examples do not claim fault-tolerance coverage.

## Upgrading to 0.3.0

Reviewed upstream [release commit 745c923](https://github.com/aashishravindran/agent-breakpoint/commit/745c92364383c447a920ceba3ccfcc597a87d5c4) and the [published PyPI release](https://pypi.org/project/agent-breakpoint/0.3.0/). All five dependency sets and lockfiles use 0.3.0; existing framework versions are retained.

The release stops counting untriggered faults as passes and blocks fault gates when nothing was tested. Our introductory examples intentionally select zero fault cells: `record --no-matrix` still exits 0, but `quick` exits 1 with `nothing_tested`, even for the good baseline. Tests explicitly require this blocker and the pytest helper's rejection. CI also verifies the real CLI exit and JSON gate with `--seed 42`; setting a seed does not create fault coverage.

Other upstream additions include 12 faults (60 total), replayable fault seeds, simultaneous faults, an unconfirmed claim, coverage-drop gates, framework startup diagnostics, and optional OpenTelemetry. These examples do not exercise those optional integrations. The custom checkpoint experiment continues to verify durable effects independently.

## The supporting checkpoint lesson

The original advanced demo and all 14 regression cases are preserved in their independent folder. Its five-case output remains:

| Case | State compatibility | Ledger rows | Claimed | Contract |
| --- | --- | ---: | ---: | --- |
| Fresh v1 | PASS | 1 | 1 | PASS |
| Fresh v2 | PASS | 1 | 1 | PASS |
| v1 resumes v1 | PASS | 1 | 1 | PASS |
| Broken v2 resumes v1 | PASS | 2 | 1 | FAIL (expected) |
| Fixed v2 resumes v1 | PASS | 1 | 1 | PASS |

Structural compatibility does not prove business correctness. See the advanced walkthrough for the recorded snapshot and independent durable-effect audit. The legacy root invocation still works: `uv sync --locked && uv run --locked python demo.py`. Root dependencies exist only for that compatibility path; other frameworks are installed solely within their leaf examples.

[CI](.github/workflows/demo.yml) verifies each workflow in a separate job, installs locked PyPI dependencies, runs real CLI commands where applicable, and retains synthetic CLI output and pytest JUnit. A passing job applies only to its listed workflow. Local validation on Python 3.12.13: 26 tests passed (14 advanced plus 4 per introductory example); each introductory suite took about 2–3 seconds after installation. Hosted results are available on the [Actions page](https://github.com/aashishravindran/agent-breakpoint-checkpoint-demo/actions).

Related work: [Agent Breakpoint](https://github.com/aashishravindran/agent-breakpoint), its [framework support and limitations](https://github.com/aashishravindran/agent-breakpoint/blob/main/docs/frameworks.md), and [Attest Refund Desk](https://github.com/attest-framework/refund-desk). These examples make no claim of unique underlying ideas or production validation. Optional Pydantic AI and Claude examples are out of scope and are not presented as implemented.
