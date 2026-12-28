"""Reopen a private M3 controller and compare all durable Worker replies."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def digest(b):
    return sha256(b).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def check(value, message):
    if not value:
        raise ValueError(message)


def match_rows(calls, workers, profile):
    pin = digest(wire(profile))
    expected = Counter()
    sequence = []
    for call in calls:
        check(call["phase"] == "response" and call["response"]["status"] == "completed",
              "incomplete call")
        request = dict(schema="hia-agent-worker-request-v1", arguments=call["arguments"],
                       tool=call["tool"], profile_sha256=pin, catalog_sha256=profile["catalog_sha256"])
        key = (digest(wire(request)), call["tool"], digest(wire(call["response"])))
        expected[key] += 1
        sequence.append(key)
    # A second Session reads the same manifest and profiles from the original
    # owners. Keep the four repeated responses in order in the public ledger.
    check(Counter(k[1] for k, n in expected.items() if n == 2)
          == Counter({"hia_describe": 1, "hia_read": 3})
          and all(n in (1, 2) for n in expected.values()), "unexpected request reuse")
    reports = {}
    for raw in workers:
        worker = json.loads(raw)
        key = (worker["request_sha256"], worker["tool"], digest(wire(worker["response"])))
        check(worker["schema"] == "hia-agent-worker-report-v1" and worker["complete"] is True
              and worker["profile_sha256"] == pin and key in expected and key not in reports
              and all(worker[k] == profile[k] for k in ("backend_sha256", "catalog_sha256", "worker_sha256")),
              "receipt, request or profile mismatch")
        reports[key] = digest(raw)
    check(set(expected) == set(reports), "missing Worker receipts")
    return [dict(tool=k[1], report_sha256=reports[k]) for k in sequence]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("m3", "core", "json"))
    parser.add_argument("summary_sha256")
    args = parser.parse_args()
    os.umask(0o077)
    root = Path.cwd()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.path.insert(0, str(root / "client/tools"))
    from replay_private import report_for
    from hia_agent_native_transport import MCPStdio

    result = root / ("result4-" + args.stage)
    raw = (result / "summary.json").read_bytes()
    check(digest(raw) == args.summary_sha256, "changed summary")
    trial = json.loads(raw)
    check(trial["stage"] == args.stage and trial["status"] == "PASS" and trial["restart_equal"] == 2
          and trial["production"] is False and trial["object_invocations"] == 0, "invalid scope")
    cfg = result / "config.json"
    binary = root / "fast-target/debug/hepta-runtime"
    check(trial["configuration_sha256"] == digest(cfg.read_bytes())
          and trial["controller_sha256"] == digest(binary.read_bytes()), "changed input")
    config = json.loads(cfg.read_bytes())
    profile = config["hia_worker"]
    check(profile["selfhost_compiler_sha256"] == trial["manifest_sha256"], "changed selection")
    private = root / ("control4-" + args.stage)
    check(config["state_dir"] == str(private), "wrong private controller")
    records = private / "jobs"

    def inventory():
        return {p.name: digest(p.read_bytes()) for p in records.glob("*.json")}

    before = inventory()
    journal = (result / "calls.jsonl").read_bytes()
    rows = [json.loads(line) for line in journal.splitlines()]
    check(len(rows) == 2 * trial["original_calls"] == 2 * (trial["retained_jobs"] + 4)
          and len(before) == trial["retained_jobs"],
          "unexpected original owner count")
    for index, (intent, response) in enumerate(zip(rows[::2], rows[1::2]), 1):
        check(intent["phase"] == "intent" and intent["sequence"] == index
              and all(intent[k] == response[k] for k in ("sequence", "tool", "arguments")), "journal drift")
    owners = [json.loads((records / name).read_bytes()) for name in sorted(before)]
    check(len({o["id"] for o in owners}) == len(before) and all(o["host"] == profile["host"] for o in owners),
          "owner identity")
    evidence = result / "worker-reports"
    evidence.mkdir(mode=0o700)
    mcp = MCPStdio([str(binary), "mcp", "--runtime-config", str(cfg)], cwd=root)
    try:
        for n, owner in enumerate(owners):
            report = report_for(mcp, {"host": owner["host"], "job_id": owner["id"]})
            with (evidence / f"{n:04}.json").open("xb") as stream:
                stream.write(report)
    finally:
        mcp.close()
    check(mcp.process.returncode == 0 and inventory() == before, "controller close or inventory drift")
    retained = [p.read_bytes() for p in sorted(evidence.glob("*.json"))]
    ordered = match_rows(rows[1::2], retained, profile)
    report = dict(stage=args.stage, trial_sha256=args.summary_sha256, journal_sha256=digest(journal),
                  retained_jobs=len(before), unchanged_inventory=True, original_reports=ordered,
                  calls=dict(Counter(r["tool"] for r in ordered)), status="PASS")
    with (result / "receipts.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(args.stage, "PASS", len(before), digest((result / "receipts.json").read_bytes()))


if __name__ == "__main__":
    main()
