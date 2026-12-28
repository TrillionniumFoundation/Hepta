"""Validate the exact statement vocabulary, references and retained lifecycle evidence."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "hia_store_current"))
from fixture import need, pin
from owner import encode, validate, DDL, OWNERS, LEASES, CALLS, LIMIT
from plans import PLANS


def vocabulary(path):
    tree = ast.parse(path.read_text())
    constants = {a.targets[0].id: a.value.value for a in tree.body if isinstance(a, ast.Assign)}

    def query(node):
        if isinstance(node, ast.Name):
            return constants[node.id]
        if isinstance(node, ast.Constant):
            return node.value
        need(isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add), "dynamic statement")
        return query(node.left) + query(node.right)

    sql = {query(n.args[0]) for n in ast.walk(tree) if isinstance(n, ast.Call)
           and isinstance(n.func, ast.Attribute) and n.func.attr == "execute"}
    need(len(sql) == 26 and sql - set(PLANS) == {"BEGIN", "COMMIT", "ROLLBACK"}, "statement drift")
    need(len(PLANS) == len(set(PLANS.values())) == 29, "ambiguous statement")


def types():
    data = {"official": ["a"], "schema": list(DDL),
            OWNERS: [{"owner": "o", "binding": "{}", "state": "open"}],
            LEASES: [{"owner": "o", "request_id": "r", "request": "{}", "lease_id": "a", "lease": "{}",
                      "state": "active", "release_result": None, "acquired_ns": "0", "released_ns": None}],
            CALLS: [{"owner": "o", "request_id": "c", "acquire_request_id": "r", "request": "{}",
                     "state": "pending", "result": None, "started_ns": "0", "completed_ns": None}]}
    validate(data)
    wrong = (
        lambda d: d["official"].clear(),
        lambda d: d["schema"].pop(),
        lambda d: d[OWNERS][0].update(state="closed"),
        lambda d: d[OWNERS].append(d[OWNERS][0]),
        lambda d: d[LEASES][0].update(state="released", release_result="{}", released_ns="1"),
        lambda d: d[LEASES][0].update(lease_id="b"),
        lambda d: d[LEASES][0].update(acquired_ns=0),
        lambda d: d[LEASES][0].update(released_ns="9"),
        lambda d: d[CALLS][0].update(state="complete"),
        lambda d: d[CALLS][0].update(completed_ns="2"),
        lambda d: d[CALLS][0].update(acquire_request_id="missing"),
        lambda d: d[CALLS].append(dict(d[CALLS][0], request_id="d")),
        lambda d: d[CALLS][0].update(request="x" * LIMIT),
    )
    for change in wrong:
        altered = deepcopy(data)
        change(altered)
        try:
            validate(altered)
            encode(altered)
        except ValueError:
            continue
        raise AssertionError("changed record accepted")
    data[CALLS][0].update(state="complete", result="{}", completed_ns="2")
    data[LEASES][0].update(state="released", release_result="{}", released_ns="3")
    data[OWNERS][0].update(state="closed")
    validate(data)
    need(len(encode("x" * (LIMIT - 2))) == LIMIT, "capacity boundary")
    return len(wrong)

EXPECTED = {
    "hepta/hia_owned_leases.py": "fd698d6609ec02df5fc2bcd3e6378d04d2bffb00c3e768bf287cbcfe4e7217bc",
    "tests/test_hia_owned_leases.py": "b3b401d5babe8dc75ae486c9e0e31a23ea39e472ac3da2f09add42282c6b0bb2",
}
CONTROLS = """
observe_without_creating precommit_rollback same_key_distinct_owners observer_is_read_only
observe_changed_binding reject_partial_close_plan close_only_bound_owner read_only_refusal capacity
partial_schema missing_parent lease_id_collision dangling_call foreign_lease durable_independent_close
""".split()


def rows(count, pending=0, calls=0, active=None):
    return {"active": count if active is None else active, "official": count, "owned": count,
            "native_fixture_calls": calls, "pending": pending}


def review(record):
    need(record["inputs"] == EXPECTED and record["controls"] == CONTROLS, "pinned tests and controls")
    files = {name: pin(HERE / name) for name in ("owner.py", "plans.py", "test.py")}
    files["fixture.py"] = pin(Path(sys.modules["fixture"].__file__))
    need(record["fixture"] == files, "fixture mismatch")
    need(record["actual_native"] == "test_compile_adopt_invoke_replay_release_and_restart", "native case")
    need(len(record["crash_windows"]) == len(record["concurrent_acquisition"]) == 3, "trials")
    windows = (("before_owner_insert", "official_insert_before_owner_insert"),
               ("before_commit", "both_inserts_before_commit"),
               ("after_commit", "committed_before_caller_return"))
    for case, (window, phase) in zip(record["crash_windows"], windows):
        need(case["window"] == window and case["event"]["phase"] == phase
             and case["exit_code"] == -9 and case["stderr"] == ""
             and case["rows_after_kill"] == rows(int(window == "after_commit")), window)
    for index, case in enumerate(record["concurrent_acquisition"]):
        ids = case["lease_ids"]
        need(case["processes"] == len(ids) == 6 and case["repeat"] == index
             and case["rows"] == rows(1) and len(set(ids)) == 1 and ids[0].startswith("lease-"), "six writers")
    case = record["unknown_invocation"]
    need(case["rows"] == rows(2, 1, 1, 1) and case["kill_event"]["phase"] == "invocation_pending_native_enter"
         and case["close"] == {"active": ["a"], "owner": "runtime-session", "closed": False,
                             "state": "closing", "released": ["safe-b"],
                             "blocked": [{"code": "E_HIA_OWNED_INVOCATION_UNKNOWN", "request_id": "a"}]},
         "unconfirmed invocation was lost")
    need(record["unknown_return_and_exception"] == [
        {"mode": mode, "rows": rows(1, 1, 1)} for mode in ("raise", "unconfirmed")], "uncertain calls")
    need(record["terminal_replay_and_refusals"] == {
        "before_legacy_compatibility_check": rows(1, 0, 1, 0),
        "closed_session_replay_read_only": True, "generation_mismatch_rolled_back": True,
        "threaded_replays": 6}, "terminal replay")
    parent = record["parent"]
    need(parent["opens"] == parent["native_transport"] == 23 and parent["initialized"] == 12
         and 0 < parent["max_payload"] <= LIMIT and parent["reads"] > parent["writes"] > 0
         and parent["sent"] > parent["statements"] > 1000, "native evidence")
    need(all(parent["plan_" + op] > 0 for op in PLANS.values()), "uncovered operation")
    return parent


def inspect(records, root=None):
    if root:
        vocabulary(root / "hepta/hia_owned_leases.py")
        need(all(pin(root / p) == h for p, h in EXPECTED.items()), "current owner/test drift")
    refusals = types()
    results = []
    for name, digest in records.items():
        path = HERE / name
        need(pin(path) == digest, name)
        report = json.loads(path.read_bytes())
        results.append(review(report))
    need(results and all(item == results[0] for item in results), "host ledger counts differ")
    print("Verified", len(results), "WAL trials,", len(PLANS), "statement plans and", refusals, "record refusals")


if __name__ == "__main__":
    inspect({
        "amd.json": "46dd119ed7c5c4869ea4fcaad4243bc56dcabaf095fdd2ac410aa8a5a51bd08c",
        "intel.json": "54e3e2e039ea63689b9f16655a733e9d36fc13f953af483dbfeda6ece8550c2e",
    }, Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None)
