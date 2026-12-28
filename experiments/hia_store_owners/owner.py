"""Bounded test-only projection of OwnedSlotLeases onto the native Store WAL."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path

from fixture import need
from plans import PLANS

KEY = "@hia/owner-v1"
TOOL = "trial.owner.v1"
DIGEST = sha256(KEY.encode()).hexdigest()
DDL = ("create_owners", "create_leases", "create_calls", "create_index")
OWNERS, LEASES, CALLS = TABLES = ("hia_owned_lease_owners_v1", "hia_owned_leases_v1", "hia_owned_lease_calls_v1")
FIELDS = {
    OWNERS: "owner binding state",
    LEASES: "owner request_id request lease_id lease state release_result acquired_ns released_ns",
    CALLS: "owner request_id acquire_request_id request state result started_ns completed_ns",
}
INSERT = "INSERT INTO leases VALUES (?,?,?,?,1)"
RELEASE = "UPDATE leases SET active=0 WHERE id=?"
LIMIT = 1 << 18


def encode(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    need(len(raw) <= LIMIT, "owner projection capacity")
    return raw


def unique(rows, key):
    index = {key(r): r for r in rows}
    need(len(index) == len(rows), "duplicate owner key")
    return index


def validate(data):
    need(type(data) is dict and set(data) == {*TABLES, "schema", "official"}, "owner shape")
    need(data["schema"] in ([], list(DDL)), "partial schema")
    for table in TABLES:
        rows = data[table]
        need(type(rows) is list and (not rows or data["schema"]), "missing owner schema")
        for r in rows:
            need(type(r) is dict and set(r) == set(FIELDS[table].split()), "owner columns")
            for k, v in r.items():
                allowed_null = k in ("result", "completed_ns", "release_result", "released_ns")
                need(type(v) is str or (v is None and allowed_null), "owner field")
    ids = data["official"]
    need(type(ids) is list and all(type(i) is str for i in ids) and len(set(ids)) == len(ids), "lease index")
    owners = unique(data[OWNERS], lambda r: r["owner"])
    leases = unique(data[LEASES], lambda r: (r["owner"], r["request_id"]))
    unique(data[LEASES], lambda r: r["lease_id"])
    unique(data[CALLS], lambda r: (r["owner"], r["request_id"]))
    for owner in owners.values():
        need(owner["state"] in ("open", "closing", "closed"), "owner state")
    for r in data[LEASES]:
        active = r["state"] == "active"
        need(r["owner"] in owners and r["lease_id"] in ids and r["state"] in ("active", "released"), "orphan lease")
        need(not active or owners[r["owner"]]["state"] != "closed", "closed with active lease")
        need((r["release_result"] is None) == (r["released_ns"] is None) == active, "release receipt")
    pending = set()
    for r in data[CALLS]:
        key = (r["owner"], r["acquire_request_id"])
        waiting = r["state"] == "pending"
        need(key in leases and r["state"] in ("pending", "complete"), "orphan invocation")
        need((r["result"] is None) == (r["completed_ns"] is None) == waiting, "invocation receipt")
        if waiting:
            need(leases[key]["state"] == "active" and key not in pending, "pending invocation")
            pending.add(key)


def managed_store(base, counts, work):
    from original.hia_agent_store_native import _Cursor, _Row, _JOURNAL_RESERVE

    class Connection:
        def __init__(self, raw, fresh):
            self.raw, self.trace = raw, None
            self.clear()
            raw.begin_immediate()
            try:
                if fresh:
                    need(raw.journal_lookup(KEY) is None, "existing owners")
                    data = {k: [] for k in (*TABLES, "schema", "official")}
                    raw._typed_operation(_JOURNAL_RESERVE, (KEY, DIGEST, TOOL, "completed", encode(data), "0"))
                self.read()
                self.check_official()
            except BaseException:
                raw.rollback()
                raise
            else:
                raw.commit()
            finally:
                self.clear()

        def __getattr__(self, attr):
            return getattr(self.raw, attr)

        def clear(self):
            self.data, self.original = None, None

        def set_trace_callback(self, callback):
            self.trace = callback

        def read(self):
            if self.data is None:
                row = self.raw.journal_lookup(KEY)
                need(row is not None and tuple(row[:4]) == (KEY, DIGEST, TOOL, "completed")
                     and row[5] == "0" and type(row[4]) is str and len(row[4]) <= LIMIT, "owner envelope")
                data = json.loads(row[4])
                validate(data)
                need(encode(data) == row[4], "canonical owner projection")
                self.data, self.original = data, row[4]
                counts["reads"] += 1
            return self.data

        def check_official(self):
            data = self.read()
            actual = {}
            for lid in data["official"]:
                r = self.raw.execute("SELECT * FROM leases WHERE id=?", (lid,)).fetchone()
                need(r is not None and r["id"] == lid, "lease index mismatch")
                actual[lid] = r
            for r in data[LEASES]:
                lid = r["lease_id"]
                row = actual[lid]
                need(json.loads(r["lease"]) == {"id": lid, "slot": row["slot"], "generation": row["generation"],
                                              "artifact": json.loads(row["artifact"])}
                     and row["active"] == int(r["state"] == "active"), "lease mismatch")
            for slot in {r["slot"] for r in actual.values()}:
                total = self.raw.execute("SELECT COUNT(*) FROM leases WHERE slot=? AND active=1", (slot,)).fetchone()[0]
                need(total == sum(r["active"] for r in actual.values() if r["slot"] == slot), "active lease count")
            return actual

        def flush(self):
            if self.data is None:
                return
            payload = encode(self.data)
            if payload == self.original:
                return
            need(not self.raw.reading and self.raw.in_transaction, "owner write outside transaction")
            validate(self.data)
            self.check_official()
            self.raw.journal_complete(KEY, payload)
            need(self.raw.journal_lookup(KEY)[4] == payload, "owner readback before commit")
            counts["writes"] += 1
            counts["max_payload"] = max(counts["max_payload"], len(payload))

        def execute(self, sql, values=()):
            with self.raw.lock:
                if sql in ("BEGIN", "BEGIN IMMEDIATE"):
                    result = self.raw.execute(sql, values)
                    self.clear()
                    return result
                if sql == "ROLLBACK":
                    self.clear()
                    return self.raw.execute(sql, values)
                if sql == "COMMIT":
                    try:
                        self.flush()
                        if self.trace:
                            self.trace(sql)
                    except BaseException:
                        if self.raw.in_transaction:
                            self.raw.rollback()
                        raise
                    finally:
                        self.clear()
                    # Propagate an uncertain native commit without retry.
                    return self.raw.execute(sql, values)
                if sql in (INSERT, RELEASE):
                    self.writer()
                    data = self.read()
                    result = self.raw.execute(sql, values)
                    if sql == INSERT:
                        data["official"].append(values[0])
                    return result
                op = PLANS.get(sql)
                if op == "table":
                    need(len(values) == 1, "table lookup")
                if op is None or (op == "table" and values[0] not in TABLES):
                    return self.raw.execute(sql, values)
                need(len(values) == sql.count("?"), "owner bindings")
                counts["plan_" + op] += 1
                if self.raw.in_transaction:
                    return self.dispatch(op, values)
                need(sql.startswith("SELECT "), "owner write without transaction")
                self.raw.execute("BEGIN")
                try:
                    return self.dispatch(op, values)
                finally:
                    self.clear()
                    self.raw.execute("ROLLBACK")

        def writer(self):
            need(self.raw.in_transaction and not self.raw.reading, "write requires an explicit writable transaction")

        def dispatch(self, op, args):
            if op in ("seed_slot", "seed_version"):
                self.writer()
                key = ("qualified-slot", "1")
                if op == "seed_slot":
                    old = self.raw.execute("SELECT * FROM slots WHERE name=?", key[:1]).fetchone()
                    row = ("qualified-slot", "fixture-context", "1", "1", "fixture-abi")
                    if not old:
                        return self.raw.execute("INSERT INTO slots VALUES (?,?,?,?,?)", row)
                    need(tuple(old) == row, "seed slot drift")
                else:
                    old = self.raw.execute("SELECT artifact FROM versions WHERE slot=? AND generation=?", key).fetchone()
                    if not old:
                        return self.raw.execute("INSERT INTO versions VALUES (?,?,?)", key + tuple(args))
                    need(tuple(old) == tuple(args), "seed version drift")
                return _Cursor(rowcount=0)

            data = self.read()
            owners, leases, calls = (data[k] for k in TABLES)
            if op in DDL:
                self.writer()
                schema = data["schema"]
                if op not in schema:
                    need(list(DDL[:len(schema) + 1]) == schema + [op], "schema order")
                    schema.append(op)
                return _Cursor()
            if op == "tables":
                need(tuple(args) == TABLES, "table order")
                return _Cursor([(t,) for t in TABLES] if data["schema"] else [])
            if op == "table":
                return _Cursor([(1,)] if data["schema"] else [])
            if op in ("total", "inflight"):
                actual = self.check_official()
                count = len(actual) if op == "total" else sum(r["active"] for r in actual.values())
                return _Cursor([(count,)])
            need(data["schema"] == list(DDL), "missing owner schema")
            if op == "managed":
                return _Cursor([(1,)] if any(r["lease_id"] == args[0] for r in leases) else [])
            if op == "owned_count":
                return _Cursor([(len(leases),)])
            if op == "pending_count":
                return _Cursor([(sum(r["state"] == "pending" for r in calls),)])

            def select(rows, columns):
                names = columns.split()
                return _Cursor([_Row(tuple(r[k] for k in names), names) for r in rows])

            def owned(rows, owner):
                return sorted((r for r in rows if r["owner"] == owner), key=lambda r: r.get("request_id", ""))

            def by_key(rows, owner, request_id):
                return [r for r in owned(rows, owner) if r["request_id"] == request_id]

            if op in ("owner", "binding"):
                return select(owned(owners, *args), "binding" if op == "binding" else FIELDS[OWNERS])
            if op == "lease":
                return select(by_key(leases, *args), FIELDS[LEASES])
            if op == "call":
                return select(by_key(calls, *args), FIELDS[CALLS])
            if op == "pending":
                return select((r for r in owned(calls, args[0]) if r["acquire_request_id"] == args[1]
                               and r["state"] == "pending"), "request_id")
            if op in ("leases", "plan"):
                return select(owned(leases, *args), FIELDS[LEASES] if op == "leases" else "request_id request lease")
            if op == "calls":
                return select(owned(calls, *args), "request_id acquire_request_id state")
            if op == "active":
                return select((r for r in owned(leases, *args) if r["state"] == "active"), "request_id")

            self.writer()

            def insert(table, *values):
                row = dict(zip(FIELDS[table].split(), values, strict=True))
                data[table].append(row)
                validate(data)

            if op == "add_owner":
                insert(OWNERS, *args, "open")
            elif op == "acquire":
                insert(LEASES, *args[:5], "active", None, args[5], None)
            elif op == "invoke":
                insert(CALLS, *args[:4], "pending", None, args[4], None)
            elif op == "complete":
                row, = by_key(calls, *args[2:])
                need(row["state"] == "pending", "already complete")
                row.update(state="complete", result=args[0], completed_ns=args[1])
            elif op == "release":
                row, = by_key(leases, *args[2:])
                need(row["state"] == "active", "already released")
                row.update(state="released", release_result=args[0], released_ns=args[1])
            elif op in ("closing", "closed"):
                row, = owned(owners, *args)
                if op == "closing" and row["state"] != "open":
                    return _Cursor(rowcount=0)
                row["state"] = op
            else:
                raise ValueError("unknown owner operation")
            return _Cursor(rowcount=1)

    class Store(base):
        def __init__(self, root):
            outer = Path(root).absolute()
            need(outer.is_relative_to(work) and outer != work and outer == outer.resolve(), "owner state root")
            outer.mkdir(mode=0o700, exist_ok=True, parents=True)
            fd = os.open(outer, os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                stat = os.fstat(fd)
                need(stat.st_uid == os.geteuid() and not stat.st_mode & 0o077, "private owner root")
                need(set(os.listdir(fd)) <= {"owner-v1", "native_fixture_calls.jsonl"}, "foreign owner state")
                path = outer / "owner-v1"
                fresh = not os.path.lexists(path)
                super().__init__(path)
                try:
                    self.db = Connection(self.db, fresh)
                except BaseException:
                    self.close()
                    raise
            finally:
                os.close(fd)

    return Store
