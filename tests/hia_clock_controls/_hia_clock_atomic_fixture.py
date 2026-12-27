"""Real SQLite plus exact Store v2 transaction methods; no project import.

Only the three transaction/guard methods and their exception class are AST
extracted from the current repository file. AgentStore construction, artifact, renderer,
native admission, budget, slot and protocol code are not imported or executed.
"""
from contextlib import contextmanager
import ast
import importlib.util
from pathlib import Path
import sqlite3
import sys
import threading
import types

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "_hia_clock_atomic_data"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "hepta")]
sys.modules[PACKAGE] = package


def load(name):
    spec = importlib.util.spec_from_file_location(
        PACKAGE + "." + name, ROOT / "hepta" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


clock = load("hia_context_clock")
atomic = load("hia_context_clock_atomic")
STORE_RAW = (ROOT / "hepta/hia_agent_store.py").read_bytes()
store_tree = ast.parse(STORE_RAW)
store_class = next(n for n in store_tree.body if isinstance(n, ast.ClassDef) and n.name == "AgentStore")
METHOD_NAMES = {"_require_transaction_connection", "_invalidate_transaction", "transaction"}
methods = [n for n in store_class.body if isinstance(n, ast.FunctionDef) and n.name in METHOD_NAMES]
assert {n.name for n in methods} == METHOD_NAMES
unknown = next(n for n in store_tree.body if isinstance(n, ast.ClassDef)
               and n.name == "AgentStoreTransactionUnknown")


def reject(code, message, *args):
    raise clock.ContextClockRejected(code, message)


STORE_GLOBALS = {"contextmanager": contextmanager, "reject": reject}
exec(compile(ast.fix_missing_locations(ast.Module([unknown, *methods], [])),
             "<current-store-transaction-methods>", "exec"), STORE_GLOBALS)
AgentStoreTransactionUnknown = STORE_GLOBALS["AgentStoreTransactionUnknown"]


class StoreFixture:
    def __init__(self, connection):
        self.db = connection
        self.lock = threading.RLock()


for name in METHOD_NAMES:
    setattr(StoreFixture, name, STORE_GLOBALS[name])


class FaultConnection:
    """Inject a fault around one actual SQLite transaction boundary."""
    def __init__(self, connection):
        self.raw = connection
        self.reset()

    def reset(self):
        self.counts = {"BEGIN IMMEDIATE": 0, "COMMIT": 0, "ROLLBACK": 0, "CLOSE": 0}
        self.events = []
        self.hooks = {}

    def __getattr__(self, name):
        return getattr(self.raw, name)

    def _hook(self, statement, number, position):
        action = self.hooks.pop((statement, number, position), None)
        if action is not None:
            action()

    def execute(self, sql, parameters=()):
        key = sql.strip().upper()
        self.events.append((key, tuple(parameters)))
        if key not in self.counts:
            return self.raw.execute(sql, parameters)
        self.counts[key] += 1
        n = self.counts[key]
        self._hook(key, n, "before")
        result = self.raw.execute(sql, parameters)
        self._hook(key, n, "after")
        return result

    def close(self):
        self.counts["CLOSE"] += 1
        n = self.counts["CLOSE"]
        self._hook("CLOSE", n, "before")
        self.raw.close()
        self._hook("CLOSE", n, "after")


class DataClock:
    def __init__(self):
        self.ticks = 5_000_000_000
        self.domain = "data-only-boot-and-namespace"
        self.profile = clock.PROFILE
        self.wall = 1_700_000_000_000_000_000
        self.samples = 0
        self.hook = None

    def sample(self):
        self.samples += 1
        if self.hook is not None:
            self.hook(self.samples)
        return clock.ClockSample(self.profile, self.domain, self.ticks, self.wall)


ID = "data-context"
SHA = "ab" * 32
REQUEST_DIGEST = "cd" * 32
MS = 1_000_000
EXACT_WIRE = b'{"status":"completed", "ratio":1.00,"result":{"generation":"2"}}\n'

BASE_SCHEMA = """
CREATE TABLE contexts(id TEXT PRIMARY KEY,sha256 TEXT NOT NULL,artifact TEXT NOT NULL,
 created_ns TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0);
CREATE TABLE execution_budgets(context_id TEXT PRIMARY KEY,used_native_ns TEXT NOT NULL,owner TEXT);
CREATE TABLE requests(key TEXT PRIMARY KEY,digest TEXT NOT NULL,tool TEXT NOT NULL,
 state TEXT NOT NULL,response TEXT,started_ns TEXT NOT NULL);
CREATE TABLE slots(name TEXT PRIMARY KEY,generation INTEGER NOT NULL);
CREATE TABLE ack_data(request_key TEXT PRIMARY KEY);
CREATE TABLE costs(request_key TEXT NOT NULL,details TEXT NOT NULL);
INSERT INTO slots VALUES('own-data-slot',1);
"""


def open_db(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=1, check_same_thread=False)
    assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    db.execute("PRAGMA synchronous=FULL")
    assert db.execute("PRAGMA synchronous").fetchone()[0] == 2
    return db


def opened_fixture(path, source, *, initialize=False):
    raw = open_db(path)
    if initialize:
        raw.executescript(BASE_SCHEMA)
    proxy = FaultConnection(raw)
    store = StoreFixture(proxy)
    journal = clock.ContextClockJournal(proxy, source, lock=store.lock)
    if initialize:
        anchor = clock.ContextAnchor.freeze(ID, SHA, 100, source.sample())
        journal.reserve_pending(anchor, "{}")
        raw.execute("INSERT INTO execution_budgets VALUES(?,'0',NULL)", (ID,))
        journal.make_ready(ID, SHA)
    coordinator = atomic.AtomicClockCoordinator(store, journal)
    proxy.reset()
    source.samples = 0
    return raw, proxy, store, journal, coordinator


def reserve(raw, key="adopt-1", *, ack=False):
    raw.execute("INSERT INTO requests VALUES(?,?,'hia_adopt','running',NULL,'1700000000000000000')",
                (key, REQUEST_DIGEST))
    return atomic.AtomicRequest(key, REQUEST_DIGEST, ID, SHA, inline_ack_required=ack)


def write_effect(raw, scope, *, wire=EXACT_WIRE):
    raw.execute("UPDATE slots SET generation=generation+1 WHERE name='own-data-slot'")
    raw.execute("UPDATE requests SET state='completed',response=? WHERE key=?",
                (wire.decode("utf-8"), scope.request.request_key))
    scope.bind_response(wire)


def inject(error):
    def fail():
        raise error
    return fail
