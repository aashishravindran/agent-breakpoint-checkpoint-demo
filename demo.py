"""One crash, three readers. All durable data lives under a temporary directory."""

import argparse
import multiprocessing
import os
import shutil
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, TypedDict

from agent_breakpoint.compat import langgraph_check
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

THREAD = {"configurable": {"thread_id": "return-42"}}
CRASH = 73


class Effect(NamedTuple):
    authorization: str
    order_id: str
    cents: int


APPROVED = Effect("R17", "O42", 1200)


class V1(TypedDict, total=False):
    request: dict
    refund_key: str
    claim: list[dict]


class V2(V1, total=False):
    # Keep the legacy channel readable during rollout.
    operation_key: str


def commit(path, key, effect):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS refunds
            (token TEXT PRIMARY KEY, authorization TEXT, order_id TEXT, cents INTEGER)""")
        db.execute(
            "INSERT INTO refunds VALUES (?,?,?,?) ON CONFLICT(token) DO NOTHING",
            (key, *effect),
        )
        saved = db.execute(
            "SELECT authorization, order_id, cents FROM refunds WHERE token=?", (key,)
        ).fetchone()
        if saved != effect:
            raise ValueError("token reused for a different refund")


def ledger(root):
    with closing(sqlite3.connect(root / "ledger.db")) as db:
        return {key: Effect(*row) for key, *row in db.execute("SELECT * FROM refunds")}


def build(root, saver, version, crash=False):
    def prepare(state):
        field = "refund_key" if version == "v1" else "operation_key"
        return {field: "refund/" + state["request"]["authorization"]}

    def issue(state):
        effect = Effect(**state["request"])
        if version == "v1":
            key = state["refund_key"]
        elif version == "broken":
            # A missing new field is mistaken for an unkeyed first attempt.
            key = (
                state.get("operation_key")
                or "attempt/" + THREAD["configurable"]["thread_id"]
            )
        else:
            key = state.get("operation_key") or state["refund_key"]
            if key != "refund/" + effect.authorization:
                raise ValueError("inconsistent refund identity")
        commit(root / "ledger.db", key, effect)
        if crash:
            # Die before returning any node writes.
            os._exit(CRASH)
        return {"claim": [effect._asdict()]}

    graph = StateGraph(V1 if version == "v1" else V2)
    graph.add_node("prepare", prepare)
    graph.add_node("issue", issue)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "issue")
    graph.add_edge("issue", END)
    return graph.compile(checkpointer=saver)


def checkpoint(root):
    return SqliteSaver.from_conn_string(str(root / "state.db"))


def worker(root):
    with checkpoint(root) as saver:
        build(root, saver, "v1", crash=True).invoke(
            {"request": APPROVED._asdict()}, THREAD, durability="sync"
        )


def crash_fixture(root):
    root.mkdir()
    child = multiprocessing.get_context("spawn").Process(target=worker, args=(root,))
    child.start()
    child.join(30)
    if child.is_alive():
        child.kill()
        child.join()
        raise TimeoutError("worker stalled")
    if child.exitcode != CRASH:
        raise RuntimeError(f"unexpected worker status {child.exitcode}")
    with checkpoint(root) as saver:
        snap = build(root, saver, "v1").get_state(THREAD)
        if (
            snap.next != ("issue",)
            or snap.values
            != {"request": APPROVED._asdict(), "refund_key": "refund/R17"}
            or ledger(root) != {"refund/R17": APPROVED}
        ):
            raise RuntimeError("crash window missed")
        return snap.config["configurable"]["checkpoint_id"]


def audit(authorized, committed, claimed, done):
    errors = []
    if Counter(committed) != Counter(authorized):
        errors.append("ledger differs from authorization")
    if not done or Counter(claimed) != Counter(committed):
        errors.append("incomplete or inaccurate claim")
    return errors


@dataclass
class Result:
    state_errors: list
    errors: list
    rows: dict
    claim: list


def run(root, version, resume_id=None):
    with checkpoint(root) as saver:
        graph = build(root, saver, version)
        if resume_id:
            before = graph.get_state(THREAD)
            if before.config["configurable"][
                "checkpoint_id"
            ] != resume_id or before.next != ("issue",):
                raise RuntimeError("wrong resume point")
            state_errors = langgraph_check(graph, THREAD)
            graph.invoke(None, THREAD, durability="sync")
        else:
            graph.invoke({"request": APPROVED._asdict()}, THREAD, durability="sync")
            state_errors = langgraph_check(graph, THREAD)
        final = graph.get_state(THREAD)
        rows = ledger(root)
        claim = [Effect(**item) for item in final.values.get("claim", [])]
        errors = audit([APPROVED], list(rows.values()), claim, not final.next)
        if final.values.get("request") != APPROVED._asdict():
            errors.append("request changed")
        return Result(state_errors, errors, rows, claim)


def cases(root, gate=None):
    for label, version in [("A fresh v1", "v1"), ("B fresh v2", "broken")]:
        dest = root / label[0]
        dest.mkdir()
        yield label, run(dest, version)
    seed = root / "crash"
    resume_id = crash_fixture(seed)
    for label, version in [
        ("K v1 -> v1 control", "v1"),
        ("C v1 -> v2 broken", "broken"),
        ("D v1 -> v2 fixed", "fixed"),
    ]:
        if gate and version not in ("v1", gate):
            continue
        yield label, run(shutil.copytree(seed, root / label[0]), version, resume_id)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", choices=["broken", "fixed"])
    args = parser.parse_args()
    print("Authorized: one $12.00 refund for O42 (R17)")
    print("Case                  State    Ledger   Claimed   Contract")
    failed = False
    with TemporaryDirectory() as tmp:
        for label, result in cases(Path(tmp), args.gate):
            code = label[0]
            state = "FAIL" if result.state_errors else "PASS"
            verdict = "FAIL" if result.errors else "PASS"
            expected = code == "C" and not args.gate
            print(
                f"{label:22}{state:9}{len(result.rows):<9}{len(result.claim):<10}{verdict}"
                + (" (expected)" if expected else "")
            )
            if result.errors or result.state_errors:
                print("  " + ", ".join(result.state_errors + result.errors))
                print("  tokens:", ", ".join(sorted(result.rows)))
            if expected:
                failed |= (
                    result.rows
                    != {"refund/R17": APPROVED, "attempt/return-42": APPROVED}
                    or result.claim != [APPROVED]
                    or not result.errors
                )
            else:
                failed |= bool(result.errors)
            failed |= bool(result.state_errors)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
