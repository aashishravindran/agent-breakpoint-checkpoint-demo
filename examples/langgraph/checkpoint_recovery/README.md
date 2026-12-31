# Advanced: the checkpoint is not the contract

**Chaos testing stateful AI agents** · A LangGraph refund workflow passes its fresh tests and reads an old checkpoint successfully. Can it finish without paying twice?

## Run it

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). From `examples/langgraph/checkpoint_recovery`, sync before the talk. The first sync needs network access. The demo runs locally with synthetic data, without an LLM, API keys or a payment service.

```sh
uv sync --locked
uv run --locked python demo.py
```

Validated locally on macOS with CPython 3.12.13, uv 0.11.24, [Agent Breakpoint 0.3.0](https://pypi.org/project/agent-breakpoint/0.3.0/), LangGraph 1.3.6 and langgraph-checkpoint-sqlite 3.2.0.

## A one-minute walkthrough

One authorization, R17, permits one $12.00 refund on order O42.

| Case | State check | Ledger | Claimed | Contract |
|---|---|---:|---:|---|
| A · fresh v1 | PASS | 1 | 1 | PASS |
| B · fresh v2 | PASS | 1 | 1 | PASS |
| K · v1 resumes v1 | PASS | 1 | 1 | PASS |
| C · broken v2 resumes v1 | PASS | 2 | 1 | FAIL (expected) |
| D · fixed v2 resumes v1 | PASS | 1 | 1 | PASS |

1. Start with A and B. Fresh v2 always runs preparation, so the new field is populated. A suite that starts every thread from scratch stays green.
2. Kill v1 after the refund commits. K retries with the original token. SQLite deduplicates it.
3. Read C across. Both versions accept the saved channels. The workflow says $12 was refunded. The ledger shows $24. Look at the two tokens in the terminal.
4. In D the same retry uses the authorized refund identity. The existing receipt matches and the claim is accurate.

## What actually runs

```text
START -> prepare -> state.db [next = issue] -> issue -> ledger.db COMMIT
                                                            |
                                                   process exits here
                                                  before claim is saved
                                                            |
                                  copy both closed databases per reader
                                        /           |           \
                                      v1        broken v2     fixed v2
                                        \           |           /
                                   compare each ledger and claim to R17
```

The child uses synchronous checkpoint durability and exits via os._exit(73).
The parent verifies the pending node, saved request, original token and single committed row.
Each reader opens its own copy, verifies the original checkpoint ID and resumes the same thread with
`graph.invoke(None, ...)`. Preparation never reruns. Each invocation cleans up its temporary directory.

v1 persists `refund_key=refund/R17`. v2 adds optional `operation_key` and retains the old channel during rollout.
Broken v2 interprets absence as a first attempt and falls back to `attempt/return-42`.
The provider deduplicates by token, so that distinct token commits a second refund.
Fixed v2 reads the legacy key when needed and validates it against the authorization.
Key reuse with a different payload fails closed.

**Two separate checks**

- [Agent Breakpoint](https://github.com/aashishravindran/agent-breakpoint) supplies `agent_breakpoint.compat.langgraph_check` from the locked PyPI wheel. It inspects saved channels and resume nodes before replay (after completion on fresh runs). A separate test removes the old channel and requires a diagnostic.
- The custom bridge in `demo.py` owns process death, snapshot copies, version selection and the gate. It checks the complete multiset of (authorization, order, integer cents), unchanged request, completion and claim against durable rows. Two explicitly authorized parts are valid. Matching only the total or counting rows per order would miss distinctions.

These are two application schemas in one Python environment. This exercises one crash window with a local SQLite provider and a deterministic graph. It does not run the upstream git-ref CLI, test framework upgrades, model behavior, concurrent writers or provider token expiry.

## Regression checks and CI

```sh
uv run --locked python -m pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked python demo.py --gate broken   # expected exit 1
uv run --locked python demo.py --gate fixed    # expected exit 0
```

The default matrix exits 0 when it reproduces C and the safe cases pass. Each gate includes the fresh cases, the control and only the selected upgrade. [CI](../../../.github/workflows/demo.yml) runs the tests and smoke demo and requires both exit codes.

Prior work includes [Attest's Refund Desk](https://github.com/attest-framework/refund-desk) synthetic duplicate-refund replay and Agent Breakpoint's [toy graph](https://github.com/aashishravindran/agent-breakpoint/tree/main/examples/toy_graph). This experiment holds the crash snapshot constant while changing the reader.

This is a deeper Python experiment, not a native YAML orchestration. Its existing process-interruption implementation is preserved unchanged. It has no CLI scenario configuration because the cross-version bridge is custom Python, not a released declarative capability. The three sibling introductory examples demonstrate the standard CLI and pytest onboarding path.
