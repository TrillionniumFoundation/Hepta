"""Count four-way fresh journal and reopen outcomes in an isolated source checkout."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import traceback


BASE = "d92769721a294831243b315194c05d2e5cf61d43"
FIXED = "22b6f2e5acc0b9cdeab02d6b50a56ecad90d6f8e"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and args.hepta.resolve(strict=True) == args.hepta):
        parser.error("use -I -B and a canonical source path")
    os.umask(0o077)

    def git(*arguments):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(args.hepta), *arguments],
                                       timeout=30).strip()

    tree = git("rev-parse", "HEAD^{tree}").decode()
    if tree not in (BASE, FIXED) or git("status", "--porcelain"):
        parser.error("clean tested tree required")
    store = args.hepta / "hepta/hia_agent_store.py"
    if store.read_bytes() != git("show", "HEAD:hepta/hia_agent_store.py") + b"\n":
        parser.error("store file drift")
    sys.path.insert(0, str(args.hepta))
    from hepta.hia_agent_store import AgentStore

    barrier = threading.Barrier(4, timeout=20)

    def open_once(root):
        barrier.wait()
        try:
            with closing(AgentStore(root)) as agent:
                if agent.db.execute("PRAGMA journal_mode").fetchone()[0] != "wal":
                    raise RuntimeError("journal mode downgraded")
                if agent.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] != 0:
                    raise RuntimeError("unexpected request")
        except sqlite3.OperationalError as error:
            line = traceback.extract_tb(error.__traceback__)[-1]
            if (tree != BASE or line.line != 'self.db.execute("PRAGMA journal_mode=WAL")'
                    or error.sqlite_errorcode not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_BUSY_RECOVERY)):
                raise
            return error.sqlite_errorname
        return "wal"

    counters = {"fresh": Counter(), "reopen": Counter()}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in range(500):
            with tempfile.TemporaryDirectory() as directory:
                for counter in counters.values():
                    counter.update(pool.map(open_once, [directory] * 4))
    if git("status", "--porcelain") or git("rev-parse", "HEAD^{tree}").decode() != tree:
        raise RuntimeError("source changed")
    print(json.dumps({"tree": tree, "store_sha256": sha256(store.read_bytes()).hexdigest(),
                      "threads": 4, "directories": 500, "sqlite": sqlite3.sqlite_version,
                      "outcomes": counters}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
