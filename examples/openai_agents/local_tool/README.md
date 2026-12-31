# OpenAI Agents local function tool

A local implementation of the SDK Model interface emits a function call, the real Runner executes lookup, and the model returns the observed tool output. Tracing is disabled. This tests the SDK execution path, not a hosted model.

Tested with Agent Breakpoint **0.3.0**, framework **0.30.0**, Python 3.12.13. Dependencies come from PyPI, pinned transitively in this folder's own `uv.lock`. No sibling example is imported. Install requires network access; runtime needs no credentials or business service.

## Install and observe a normal run

From this folder, using Python 3.12 and uv:

```sh
uv sync --locked
mkdir -p .local-demo
cp fixtures/good.json .local-demo/input.json
uv run --locked python app.py .local-demo
```

Actual answer: `Delivered`. The normal app reads `input.json` and writes `output.json`; it has no Agent Breakpoint imports. `.local-demo` is disposable and ignored.

## A 60–90 second walkthrough

1. Open `app.py` and run the normal command above.
2. Open `agent-breakpoint.yaml`: `entrypoint` names the normal function; `args` sends it an isolated `{sandbox}/data` folder. A scenario combines the task, test-only starting data (`seed`) and named correctness check (`invariants`). `expect.visits` checks actual adapter-observed execution, independently of the answer.
3. Run the released CLI:

```sh
uv run --locked agent-breakpoint record --no-matrix -s good
uv run --locked agent-breakpoint record --no-matrix -s bad
uv run --locked python -m pytest -q --junitxml=reports/pytest.xml
```

Actual console excerpts:

```text
Baseline: Tolerated — Delivered
Baseline: Failed silently — Lost
4 passed
```

Both `record --no-matrix` commands exit **0** in 0.3.0. These are baseline observations, not fault matrices or CI gates. The known-bad fixture is deliberately inconsistent with the independently specified business expectation; the unchanged app processes it normally. `checks.correct` compares persisted output against `fixtures/expected.json` and checks the observed answer. It does not trust a success claim alone.

4. Inspect `.agent-breakpoint/` for real harness traces, outcomes and coverage. On a clean good run, 2 of 2 steps are reached. Coverage accumulates across scenarios; both scenarios reach the same steps.
5. The public `agent_breakpoint` pytest fixture runs real subprocess baselines using `quick(..., only_kinds=set())`. The configured tier has one run and zero fault cells. Tests assert the actual baseline grade and framework coverage, and independently test the output contract. The bad grade is an expected-negative regression. A wrong good grade fails pytest and CI. `assert_no` now rejects this empty matrix with a `nothing_tested` blocker. Tests require that rejection and a failed fault gate, alongside explicit baseline-grade assertions. A correct baseline remains Tolerated; it provides no fault-tolerance evidence.

## Adopt this pattern

Keep your application independent. Point `entrypoint` at its normal callable, pass disposable storage through `args`, define synthetic starting data in a seed, and specify expected durable outcomes outside the app. Run baseline assertions alongside ordinary pytest tests in any CI system. GitHub Actions runs this folder as a separate matrix job and retains CLI text and JUnit reports.

This example intentionally demonstrates **baseline grading only**. It does not establish fault tolerance, recovery, real-model quality, production safety or universal adapter compatibility. No custom fault machinery is added. Pydantic AI and Claude examples are not claimed. Package interface references: [Agent Breakpoint README](https://github.com/aashishravindran/agent-breakpoint/blob/main/README.md), [framework limitations](https://github.com/aashishravindran/agent-breakpoint/blob/main/docs/frameworks.md). See the repository CI for hosted verification of this commit.
