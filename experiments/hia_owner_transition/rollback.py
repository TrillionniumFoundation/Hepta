"""Exercise transition refusals with both writes inside a real isolated HIA WAL."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fixture import guarded, need, prepare
from gate import guarded_store
from owner import OWNERS, CALLS, LEASES, KEY, RELEASE


def main(current, old, build, codec, work):
    work.mkdir(mode=0o700)
    tempfile.tempdir = str(work)
    sys.addaudithook(guarded)
    _, base, counts = prepare(current, old, build, codec, work)
    from tests import test_hia_owned_leases as suite
    source = guarded_store(base, counts, work)
    state = work / "state"
    labels = []
    with patch.object(suite, "AgentStore", source):
        service, owner = suite.setup(state)
        try:
            db = service.store.db
            lease = suite.acquire(owner)
            reply = owner.invoke("a", "known", "fixture", [7])
            saved = db.journal_lookup(KEY)[4]

            def refuse(label, change):
                try:
                    with service.store.transaction():
                        change(db.read())
                except ValueError as error:
                    need(str(error) == "HIA refused owner transition", str(error))
                else:
                    raise AssertionError(label)
                need(not db.in_transaction and db.journal_lookup(KEY)[4] == saved, "projection changed")
                need(service._lease(lease) == lease and suite.count(service)["active"] == 1, "physical lease changed")
                labels.append(label)

            def identity(data):
                data[OWNERS][0].update(binding="{}", state="closing")

            def receipt(data):
                data[CALLS][0]["result"] = "{}"
                data[OWNERS][0]["state"] = "closing"

            def compound(data):
                db.execute(RELEASE, (lease["id"],))
                need(db.raw.execute("SELECT * FROM leases WHERE id=?", (lease["id"],)).fetchone()["active"] == 0,
                     "ordinary lease not written")
                data[LEASES][0].update(state="released", released_ns="1", release_result='{"released":true}')
                data[OWNERS][0]["state"] = "closed"

            refuse("replaced binding", identity)
            refuse("replaced terminal receipt", receipt)
            refuse("two state changes with ordinary release", compound)
            refuse("removed terminal call", lambda d: d[CALLS].clear())
            refuse("backward invocation", lambda d: d[CALLS][0].update(state="pending", result=None, completed_ns=None))
        finally:
            service.close()

        service, owner = suite.setup(state)
        try:
            need(service.store.db.journal_lookup(KEY)[4] == saved, "post-restart projection")
            need(service._lease(lease) == lease and owner.invoke("a", "known", "fixture", [7]) == reply,
                 "lost confirmed result")
            need(suite.count(service)["native_fixture_calls"] == 1, "duplicate call")
            need(owner.close()["closed"] and suite.count(service)["active"] == 0, "ordinary close failed")
        finally:
            service.close()
    print(json.dumps({"refusals": labels, "reopened": True, "calls": 1, "active_after_close": 0,
                      "native_opens": counts["native_transport"], "statements": counts["statements"]},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
