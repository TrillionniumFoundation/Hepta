"""Check the retained two- and three-argument solver and release records."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(name, expected):
    data = (HERE/name).read_bytes()
    need(sha256(data).hexdigest() == expected, name)
    return data


def check():
    *rows, totals = [json.loads(s) for s in read("matrix.jsonl",
        "83c64d7e405a4df2bf5a1168b813f1e31992c799b5bd71b1aa09b42ff0fb65de").splitlines()]
    need([r["order"] for r in rows] == ["".join(a) for n in (2, 3)
                                        for a in product("rm", repeat=n)], "permission orders")
    need(all(r["result"] == "smt_validated" and r["bswap"] > 0 and
             r["replayed"] == 5 for r in rows), "obligation replay")
    need(totals["executed_candidate"] is False and totals["profiles"] == 12 and
         totals["original_queries"] == totals["fresh_replays"] == 60, "totals")
    release = json.loads(read("release_summary.json",
        "289879fa98796172d6f611fcaf19981e40d3822258cc1a709d150b2ec688d749"))
    need(release["pinned_encoder"] == totals["encoder"] and
         release["head"] == "699955c2a13b02a10aa0e8e15a3593f5abede054", "selected encoder")
    need(len(release["loaded"]) == 2 and all(r["unchanged_binding"] and r["queries"] == 15
         for r in release["loaded"]), "loaded checks")
    need([r["case"] for r in release["release_worker"]] == ["repeated", "depth4"] and
         all(r["complete"] and r["outcome"] == "unchanged" and r["actual_owned_children"] == 3
             and r["worker_calls"] == 23 and r["retained_query_sets"] == 9 and
             r["durable_lease_reopened"] and r["released_lease_rejected"] == "E_HIA_LEASE"
             for r in release["release_worker"]), "Worker replay")
    denial = json.loads(read("denial.json",
        "b5c84623db339d85e1de7853773b064c2d285cd8f615740bf81abc96620c72ad"))
    need(denial["default"] == denial["validation_borrowed_ranges"] == "unsupported"
         and denial["execution_authority_granted"] is False and denial["production_adoption"] is False
         and denial["supplemental_replay_identical"] and denial["worker_calls"] == 25, "compiler")
    print("12 layouts, 60 original and 60 repeated queries, two scalar trials, one compiler refusal")


if __name__ == "__main__":
    check()
