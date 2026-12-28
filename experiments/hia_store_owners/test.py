"""Run the pinned service tests with the private WAL fixture instead of SQLite."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hia_store_current"))
from fixture import prepare, guarded, need, pin
from owner import managed_store


def controls(suite, work, counts):
    from hepta.hia_owned_leases import OwnedSlotLeases as API
    from owner import KEY, encode, LIMIT, OWNERS, LEASES, CALLS
    state = work / "controls"
    result = []
    service = suite.FixtureService(state)
    try:
        snapshot = API.observe(service, "unregistered", suite.BINDING)
        need(not snapshot["exists"] and not snapshot["closed"] and snapshot["read_only"], "unregistered owner")
        need(not json.loads(service.store.db.journal_lookup(KEY)[4])["schema"], "observation modified schema")
        result.append("observe_without_creating")
    finally:
        service.close()

    service, first = suite.setup(state)
    try:
        db = service.store.db
        def snapshot():
            return db.journal_lookup(KEY)[4]

        def rejected(label, operation, expected):
            before = snapshot()
            try:
                operation()
            except ValueError as error:
                need(str(error) == expected, str(error))
            else:
                raise AssertionError(label)
            need(not db.in_transaction and before == snapshot(), label + " rollback")
            result.append(label)

        def abort():
            # Run after both writes were issued, before the native COMMIT.
            def trace(sql):
                need(sql == "COMMIT", "commit point")
                need(db.journal_lookup(KEY)[4] != db.original, "intent absent before commit")
                raise ValueError("injected rollback")
            db.set_trace_callback(trace)
            try:
                suite.acquire(first)
            finally:
                db.set_trace_callback(None)

        rejected("precommit_rollback", abort, "injected rollback")
        need(suite.count(service)["active"] == 0, "rollback retained lease")
        one = suite.acquire(first)
        second = service.owned_slot_leases("different-owner", suite.BINDING)
        two = suite.acquire(second)
        need(one["id"] != two["id"], "owner identity")
        result.append("same_key_distinct_owners")
        first.invoke("a", "known", "fixture", [])
        before = snapshot()
        writes = counts["writes"]
        view = API.observe(service, first.owner, suite.BINDING)
        need(view["read_only"] and view["completed_invocations"] == 1
             and view["leases"][0]["lease"] == one and snapshot() == before
             and counts["writes"] == writes, "observation")
        result.append("observer_is_read_only")
        suite.rejected("E_HIA_OWNED_LEASE_BINDING", lambda: API.observe(service, first.owner, {"other": True}))
        result.append("observe_changed_binding")
        suite.rejected("E_HIA_OWNED_LEASE_BINDING",
                       lambda: API.close_existing(service, first.owner, suite.BINDING, expected_acquisitions={}))
        need(snapshot() == before, "plan rollback")
        result.append("reject_partial_close_plan")
        plan = {"a": view["leases"][0]["request"]}
        done = API.close_existing(service, first.owner, suite.BINDING, expected_acquisitions=plan)
        need(done["closed"] and done["released"] == ["a"]
             and suite.count(service)["active"] == 1, "scoped release")
        result.append("close_only_bound_owner")

        def write_in_read():
            db.execute("BEGIN")
            try:
                db.execute("UPDATE hia_owned_lease_owners_v1 SET state='closed' WHERE owner=?", (second.owner,))
            finally:
                db.execute("ROLLBACK")
        rejected("read_only_refusal", write_in_read, "write requires an explicit writable transaction")

        def edit(effect):
            with service.store.transaction():
                effect(db.read())
        rejected("capacity", lambda: edit(lambda d: d[OWNERS][0].update(binding="a" * LIMIT)), "owner projection capacity")
        rejected("partial_schema", lambda: edit(lambda d: d["schema"].pop()), "partial schema")
        rejected("missing_parent", lambda: edit(lambda d: d[OWNERS].pop()), "orphan lease")
        rejected("lease_id_collision", lambda: edit(lambda d: d[LEASES][1].update(lease_id=one["id"])), "duplicate owner key")
        rejected("dangling_call", lambda: edit(lambda d: d[CALLS][0].update(acquire_request_id="invalid")), "orphan invocation")
        rejected("foreign_lease", lambda: edit(lambda d: d[LEASES][1].update(lease=encode(one))), "lease mismatch")
        need(second.close()["closed"], "remaining owner")
    finally:
        service.close()
    service = suite.FixtureService(state)
    try:
        for owner in (first, second):
            view = API.observe(service, owner.owner, suite.BINDING)
            need(view["closed"] and not view["pending_invocations"], "durable close")
        result.append("durable_independent_close")
    finally:
        service.close()
    return result


def run(args):
    sys.addaudithook(guarded)
    current, old, build, codec, work = map(Path, args[:5])
    if len(args) == 5:
        work.mkdir(mode=0o700)
    need(work.is_absolute() and work.resolve() == work and work.stat().st_uid == os.geteuid()
         and not work.stat().st_mode & 0o077, "private trial")
    tempfile.tempdir = str(work)
    service, base, counts = prepare(current, old, build, codec, work)
    from original.hia_agent_store_transport_native import SELECTOR
    from tests import test_hia_owned_leases as suite
    need(suite.NATIVE_LEDGER_MANIFEST is None, "reference ledger")
    trial = managed_store(base, counts, work)

    class Store(trial):
        def __init__(self, root):
            # The upstream unittest clears every HEPTA_* variable in setUp.
            with patch.dict(os.environ, {SELECTOR: str(codec / "manifest.json")}):
                super().__init__(root)

    def spawn(mode, state, **kwargs):
        # Each child independently pins the two checkouts, release and codec.
        command = [sys.executable, "-IB", str(HERE / "test.py"), *args[:5], mode, str(state)]
        env = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_")}
        child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 env=env, **kwargs)
        suite._CHILDREN.append(child)
        return child

    results = {}
    with patch.object(service, "AgentStore", Store), patch.object(suite, "AgentStore", Store), patch.object(suite, "spawn", spawn):
        if len(args) == 7:
            suite.child_lifecycle(args[5], Path(args[6]))
            return
        need(len(args) == 5, "arguments")
        case = suite.ActualNativeOwnedSlotLeaseTests("test_compile_adopt_invoke_replay_release_and_restart")
        case.debug()
        results["actual_native"] = case._testMethodName
        print("actual-native", counts["opens"], counts["writes"], flush=True)
        for name in ("terminal_replay_and_refusals", "unknown_return_and_exception", "crash_windows",
                     "unknown_invocation", "concurrent_acquisition"):
            try:
                results[name] = getattr(suite, "test_" + name)(work / name)
                print(name, "PASS", flush=True)
            except BaseException:
                for child in suite._CHILDREN:
                    if child.poll() is not None and not child.stderr.closed:
                        print(child.stderr.read().decode()[-1000:], file=sys.stderr)
                raise
            finally:
                suite.OwnedSlotLeaseTestBase._close_children()
        results["controls"] = controls(suite, work, counts)
    results["parent"] = dict(counts)
    results["fixture"] = {p: pin(HERE / p) for p in ("test.py", "plans.py", "owner.py")}
    results["fixture"]["fixture.py"] = pin(Path(sys.modules["fixture"].__file__))
    results["inputs"] = {str(p): pin(current / p) for p in ("hepta/hia_owned_leases.py", "tests/test_hia_owned_leases.py")}
    print("parent", counts)
    with open("result.json", "x") as stream:
        json.dump(results, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    run(sys.argv[1:])
