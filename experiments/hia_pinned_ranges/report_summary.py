"""Verify private qualification reports and emit their non-sensitive results."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve(strict=True)
tree = "80d7bf5978e4659852f58171da1e43c898c8d92e"
head = "699955c2a13b02a10aa0e8e15a3593f5abede054"
pin = "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e"


def require(value, message):
    if not value:
        raise ValueError(message)


def read_report(folder):
    data = (root / folder / "report.json").read_bytes()
    obj = json.loads(data)
    checkout = obj.get("source_checkout", obj.get("source_before"))
    require(checkout["head"] == head and checkout["tree"] == tree and
            checkout["file_inventory_sha256"] == "c0672bf7883ef2e7e92ee21894deecc25bea80227fac0680315ce22695a21d16",
            "source checkout identity changed")
    require(obj["machine_encoding"]["manifest_sha256"] == pin, "wrong encoder")
    return obj, sha256(data).hexdigest()


loaded, digest = read_report("loaded")
require(loaded["ok"] and loaded["status"] == "passed" and len(loaded["cases"]) == 2,
        "loaded profile did not complete")
require(loaded["source_before"] == loaded["source_after"] and loaded["source_before"]["status"] == ""
        and not loaded["default_release_changed"],
        "qualification changed source or default release")
out = {"head": head, "tree": tree, "pinned_encoder": loaded["machine_encoding"],
       "loaded_report_sha256": digest, "loaded": [], "release_worker": []}
for case in loaded["cases"]:
    require(case["status"] == "passed" and case["resources_closed"], "loaded check incomplete")
    before, after = case["loaded_before"], case["loaded_after"]
    require(before["loaded_binding"] == after["loaded_binding"], "loaded bytes changed")
    checks = [case["preload_validation"], before["semantic_validation"], after["semantic_validation"]]
    require(all(c["subject"] == checks[0]["subject"] and c["complete"] and
                [x["result"] for x in c["obligations"]] == ["sat"] + ["unsat"]*4 for c in checks),
            "incomplete semantic observations")
    out["loaded"].append({"case": case["case"], "status": case["status"], "unchanged_binding": True,
                          "queries": sum(len(c["obligations"]) for c in checks)})
for case in ("repeated", "depth4"):
    report, digest = read_report("agent-" + case)
    require(report["machine_encoding"] == loaded["machine_encoding"], "unequal selected encoder")
    require(report["case"] == case and report["complete"] and report["transport"] == "worker",
            "worker result incomplete")
    require(report["acceptance_profile"]["id"] == "hia-checked-release-v1" and
            report["actual_owned_children"] == 3 and report["retained_query_sets"] == 9 and
            report["released_lease_rejected"] == "E_HIA_LEASE" and report["durable_lease_reopened"] and
            report["repeated_emit_proof_evaluate_adopt_replayed"], "checked release scope changed")
    row = {k:report[k] for k in ("case", "transport", "acceptance_profile", "actual_owned_children",
           "complete", "retained_query_sets", "repeated_emit_proof_evaluate_adopt_replayed",
           "durable_lease_reopened", "released_lease_rejected", "runtime_mcp_qualified")}
    runs = sorted((root / ("agent-" + case)).glob("worker-*/process.json"))
    require(len(runs) == 23, "incomplete worker transcript")
    for path in runs:
        process = json.loads(path.read_bytes())
        require(process["returncode"] == 0 and not process["timed_out"], "worker process failure")
    row["worker_calls"] = len(runs)
    row["report_sha256"] = digest
    row["outcome"] = report["evaluation"]["outcome"]
    require(row["outcome"] == "unchanged", "unexpected release decision")
    out["release_worker"].append(row)
print(json.dumps(out, indent=2, sort_keys=True))
