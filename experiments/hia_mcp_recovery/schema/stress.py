"""Stress real simultaneous AgentStore opens in separate threads and processes."""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_store import AgentStore


def init(barrier):
    global gate
    gate = barrier


def run(root):
    gate.wait(timeout=35)
    t = time.monotonic_ns()
    try:
        a = AgentStore(root)
    except sqlite3.Error as exc:
        print("FAIL", type(exc).__name__, exc.sqlite_errorname, exc.sqlite_errorcode,
              time.monotonic_ns()-t, flush=True)
        raise
    with closing(a) as store:
        tables = {row[0] for row in store.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        state = (store.database_identity, store.db.execute("PRAGMA journal_mode").fetchone()[0],
                 store.db.execute("PRAGMA busy_timeout").fetchone()[0], len(tables),
                 tuple(tuple(r) for r in store.db.execute("SELECT * FROM requests ORDER BY key")))
    return (os.getpid(), threading.get_ident()), state, time.monotonic_ns() - t


def main(n, width):
    if not sys.flags.isolated or not sys.dont_write_bytecode or width < 4:
        raise ValueError("isolated test")
    record = {"sqlite": sqlite3.sqlite_version, "width": width, "rounds_per_pool": n,
              "script": sha256(Path(__file__).read_bytes()).hexdigest(),
              "store": sha256((ROOT/"hepta/hia_agent_store.py").read_bytes()).hexdigest()}
    os.umask(0o077)
    ctx = mp.get_context("spawn")
    for mode in ("thread", "process"):
        if mode == "thread":
            pool = ThreadPoolExecutor(max_workers=width, initializer=init,
                                      initargs=(threading.Barrier(width),))
        else:
            pool = ProcessPoolExecutor(max_workers=width, initializer=init,
                                       initargs=(ctx.Barrier(width),), mp_context=ctx)
        latency = []
        steps = ["fresh", "writer", "partial"]
        with pool as group:
            for i in range(n):
                with tempfile.TemporaryDirectory() as d:
                    def verify(expected, identity=None):
                        items = [group.submit(run, d) for _ in range(width)]
                        try:
                            rows = [k.result(timeout=45) for k in items]
                        except BaseException:
                            print("failed at", mode, i, steps[len(latency)%3], flush=True)
                            raise
                        if len({key for key, _, _ in rows}) != width:
                            raise ValueError("missing workers")
                        identity = identity or rows[0][1][0]
                        if any(v != (identity, "wal", 10000, 11, expected) for _, v, _ in rows):
                            raise ValueError("journal or request mismatch")
                        latency.append(max(t for _, _, t in rows))
                        return identity
                    identity = verify(())
                    row = ("k", "digest", "tool", "intent", None, "1")
                    with closing(AgentStore(d)) as a:
                        a.db.execute("INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?)", row)
                        a.db.execute("BEGIN IMMEDIATE")
                        a.db.execute("UPDATE requests SET state='pending'")
                        verify((row,), identity)
                        a.db.rollback()
                        a.db.execute("DROP TABLE execution_budgets")
                        a.db.execute("DROP TABLE profiles")
                    verify((row,), identity)
                    with closing(sqlite3.connect(Path(d)/"state.sqlite3")) as a:
                        if a.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                            raise ValueError("journal integrity")
                if i%100 == 99:
                    print(mode, i+1, flush=True)
        record[mode] = {name: {"runs": n, "opens": n*width, "maximum_ns": max(latency[j::3])}
                        for j, name in enumerate(steps)}
    print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
