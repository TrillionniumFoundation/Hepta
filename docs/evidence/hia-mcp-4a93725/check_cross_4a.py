"""Check public consistency or re-read the retained private v2 trial and 42 Worker logs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def check(flag, label):
    if not flag:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def encoded(data):
    return json.dumps(data, separators=(",", ":"), sort_keys=True,
                      ensure_ascii=False, allow_nan=False).encode()


def public_checks(cross, receipts):
    check(cross["sources"]["hepta"]["commit"] == "4a937257d1763cead7844c905743bd5203fd2ba9"
          and cross["sources"]["runtime"]["commit"] == "ea03612e3814a02c0121e68dab66cd26e2eca0d1",
          "source pair")
    check(cross["schema"] == "hepta.audit.hia-direct-cross-host-assembly-v2.v1"
          and cross["production"] is False and cross["m3_selected"] is False
          and cross["whole_server_upgrade_qualified"] is False
          and cross["native_helpers_selected"] is False, "scope")
    check(cross["trial_sha256"] == receipts["trial_sha256"]
          and receipts["unchanged_inventory"] is True and receipts["first_five_raw_receipts_match"] is True,
          "replay identity")
    rows = receipts["ordered_reports"]
    check(len(rows) == receipts["terminal_job_count"] == cross["unchanged_owner_count"]
          == cross["scripted_v2_calls"] == 42, "incomplete trial")
    sequence = ("describe read artifact artifact artifact context artifact candidate "
                "artifact artifact artifact context artifact candidate inspect read "
                "verify verify emit emit verify evaluate adopt adopt rollback").split()
    sequence.extend(["read"] * 16 + ["slot_status"])
    check(["hia_" + tool for tool in sequence] == [row["tool"] for row in rows], "call sequence")
    check(len(receipts["tool_counts"]) == cross["scripted_v2_tool_count"] == 12
          and dict(Counter(r["tool"] for r in rows)) == receipts["tool_counts"], "tools")
    check(receipts["status_counts"] == {"completed": 41, "rejected": 1}
          and all(r["status"] == ("rejected" if i == 23 else "completed") for i, r in enumerate(rows)),
          "expected stale rejection")
    check(receipts["initial_adoption"] == {"epoch": "1", "generation": "1"}
          and receipts["rollback"] == {"epoch": "2", "generation": "0"}
          and receipts["restored_baseline"] is True, "slot transitions")
    hashes = {r["report_sha256"] for r in rows}
    check(len(hashes) == 42 and all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes), "report identities")
    check(cross["replayed"] == [dict(tool=rows[i]["tool"], report_sha256=rows[i]["report_sha256"])
                                 for i in (2, 7, 22, 24, 41)], "replay receipts")


def private_checks(root, cross, receipts):
    for name, pin in [("fast-target/debug/hepta-runtime", "controller_sha256"),
                      ("runtime-hosted.json", "config_sha256"), ("trial4.json", "trial_sha256")]:
        check(digest((root / name).read_bytes()) == cross[pin], name)
    trial = json.loads((root / "trial4.json").read_bytes())
    config = json.loads((root / "runtime-hosted.json").read_bytes())
    profile = config["hia_worker"]
    check(digest(encoded(profile)) == receipts["profile_sha256"], "profile")
    check(trial["status"] == "passed" and trial["mode"] == "actual_hepta_runtime_stdio_mcp"
          and trial["catalog_sha256"] == profile["catalog_sha256"] == cross["catalog_sha256"]
          and len(trial["calls"]) == 42, "original trial")
    check(receipts["worker_sha256"] == profile["worker_sha256"]
          and receipts["backend_sha256"] == profile["backend_sha256"], "source pins")
    for r, call in zip(receipts["ordered_reports"], trial["calls"]):
        request = dict(schema="hia-agent-worker-request-v1", tool=call["tool"],
                       arguments=call["arguments"], catalog_sha256=profile["catalog_sha256"],
                       profile_sha256=receipts["profile_sha256"])
        request_sha = digest(encoded(request))
        raw = (root / "original-reports" / (request_sha + ".json")).read_bytes()
        worker = json.loads(raw)
        check(digest(raw) == r["report_sha256"] and worker["schema"] == "hia-agent-worker-report-v1"
              and worker["complete"] is True and worker["request_sha256"] == request_sha
              and worker["tool"] == r["tool"] == call["tool"]
              and worker["response"] == call["response"] and call["response"]["status"] == r["status"]
              and worker["profile_sha256"] == request["profile_sha256"]
              and all(worker[k] == profile[k] for k in ("backend_sha256", "catalog_sha256", "worker_sha256")),
              "Worker receipt")
    scenario = trial["scenario"]
    check(scenario["adoption"]["current"] == receipts["initial_adoption"]
          and scenario["stale_adoption"]["status"] == "rejected"
          and scenario["slot_status"]["current"] == scenario["rollback"]["current"] == receipts["rollback"]
          and scenario["slot_status"]["active_artifact"] == scenario["baseline_build"]["native_artifact"],
          "live slot observation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path)
    args = parser.parse_args()
    cross = json.loads((ROOT / "cross_4a.json").read_bytes())
    receipts = json.loads((ROOT / "cross_4a_receipts.json").read_bytes())
    public_checks(cross, receipts)
    if args.private_root:
        private_checks(args.private_root, cross, receipts)
    print(json.dumps(dict(public_consistency=True, private_logs_checked=args.private_root is not None)))
