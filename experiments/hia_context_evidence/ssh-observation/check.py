"""Check the public aggregates without a Runtime, network or object execution."""
from pathlib import Path
from hashlib import sha256
import json
import sys

def require(value,why):
    if not value:
        raise ValueError(why)

def pinned(path,digest):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==digest,"summary changed")
    return json.loads(data)

root=Path(__file__).resolve().parent
receipt=pinned(root/"observed.json","c92e518cb7c058e3faff2b9bc5128de210d72d05a6232dc8a1480955b23cc46d")
base=pinned(root.parent/"capacity-m3/host-a.json","6d74dc776d18cf46a2d92b60b05bca3d7999484a2a212d660f20220e894eee1a")
for key in ("hepta","hepta_tree","worker_sha256","source_pair_record_sha256"):
    require(receipt[key]==base[key],key)
require(receipt["runtime"]=="6a03cb4030f40aad6bacecc6c8a67f4a0cc66356" and receipt["runtime_tree"]=="4fa97a54dfe00d8c91760b070656ccfd76ab246e","runtime")
require(receipt["runtime_binary_sha256"]=="adcf1bd1d8adb58ef614fbdc943c7a0342a7dd01836a29af979c71fa4c3a74c9","binary")
require(len(receipt["cohorts"])==3,"cohorts")
seen=set()
totals=[0]*4
for i,group in enumerate(receipt["cohorts"],1):
    require(set(group)==set(("direct","core","json_core")[:i]),"profile")
    for profile,row in group.items():
        prev=base["transport"][profile]
        for k in ("manifest_sha256","profile","checks_passed","calls","read_calls","transport_sessions",
                  "generation_cli_refusals","final_owned_jobs"):
            require(row[k]==prev[k],k)
        require(row["status"]=="PASS" and row["cleanup_errors"]==row["generated_object_invocations"]==0
                and row["all_checks_passed"] and row["terminal_jobs_confirmed"]
                and row["runtime_binary_sha256"]==receipt["runtime_binary_sha256"],"terminal evidence")
        require(int(row["elapsed_ns"])>0 and row["report_sha256"] not in seen,"report reused")
        seen.add(row["report_sha256"])
        for j,k in enumerate(("calls","checks_passed","final_owned_jobs","generation_cli_refusals")):
            totals[j]+=row[k]
require(totals==[691,145,179,62],"totals")
print("6 reports, 691 calls, 145 checks, 179 terminal jobs and 62 CLI refusals")
