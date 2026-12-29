"""Reduce two trusted, private local qualification reports to a reproducible comparison."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

def require(test):
    if not test:
        raise ValueError("local observation differs")

def project(data):
    r = json.loads(data)
    require(r["status"] == "passed" and r["mode"] == "in_process_domain_service")
    require(len(r["calls"]) == r["tool_call_count"] == 42)
    sequence = [x["tool"] for x in r["calls"]]
    require(len(set(sequence)) == 12 and sorted(set(sequence)) == r["tool_names_observed"])
    s = r["scenario"]
    e, m = s["evaluation"], s["measurements"]
    a, b, c = s["adoption"], s["rollback"], s["slot_status"]
    require(e["report_complete"] and e["termination_confirmed"] and e["planned_workload_complete"])
    require(m["planned_workload_complete"] and m["metric"] == "artifact_bytes" and int(m["planned_cases"]) == 256)
    require(a["active_artifact"] == e["candidate_artifact"] == m["candidate_artifact"])
    require(b["active_artifact"] == e["baseline_artifact"] == m["baseline_artifact"] == c["active_artifact"])
    require(a["current"] == b["previous"] and b["current"] == c["current"])
    require(c["present"] and c["snapshot_is_adoption_authority"] is False)
    require(s["stale_adoption"]["error"]["code"] == "E_HIA_GENERATION_STALE")
    require(c["catalog_sha256"] == r["catalog_sha256"])
    return dict(tool_calls=Counter(sequence), mode=r["mode"], catalog_sha256=r["catalog_sha256"],
                source_format=s["source_format"], stale=s["stale_adoption"]["error"]["code"],
                states=[a["previous"],a["current"],b["current"]], metric=m["metric"],
                bytes=[int(m[k+"_value"]) for k in ("baseline","candidate")],
                images=[m[k+"_artifact"]["sha256"] for k in ("baseline","candidate")],
                cases=int(m["planned_cases"]), claims=r["claims"],
                client_source_sha256=r["client_source_sha256"],
                formal_endpoint_qualified=r["formal_endpoint_qualified"],
                current_agent_tool_discovery_established=r["current_agent_tool_discovery_established"])

if __name__ == "__main__":
    first, replay = [Path(p).read_bytes() for p in sys.argv[1:]]
    a, b = project(first), project(replay)
    require(a == b)
    print(json.dumps(dict(local_result=a, private_report_sha256=[sha256(x).hexdigest()
                           for x in (first, replay)]), sort_keys=True, indent=2))
