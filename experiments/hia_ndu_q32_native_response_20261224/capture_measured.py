"""Capture actual measured-fixture native response bytes, no reconstructed output."""
from pathlib import Path
import argparse,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_buffers import PROFILE
MANIFEST=(("native_response",1<<20),)
SIGS={"native_response":{"params":["readbuf","readbuf","readbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20}}
def h(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("evidence",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.mkdir(exist_ok=False,parents=True);report=json.loads((a.evidence/"report.json").read_bytes())
    cases=json.loads((a.evidence/"native-response-cases.json").read_bytes())
    original={r["id"]:r for r in json.loads((a.evidence/"original-raw-responses.json").read_bytes())["rows"]}
    data=(a.evidence/"response.so").read_bytes()
    if h(data)!=report["response_identity"]["linked_sha256"]:raise RuntimeError("exact native image changed")
    accepted=[r for r in report["observations"] if "native_response_bytes" in r]
    measured=[]
    for idx,r in enumerate(accepted):
        if not r["id"].startswith("measured_usage_bounded_model_"):continue
        actual=run_native_batch(data,SIGS,[cases[idx]],timeout_ms=60000,memory_bytes=512*1024*1024,foreign_buffer_exports=MANIFEST,capture_buffers=True)
        if actual["status"]!="returned" or not actual["termination_confirmed"]:raise RuntimeError("actual raw capture incomplete")
        raw=next(x for x in actual["captured_buffers"] if x["argument"]==3)["data"][:r["native_response_bytes"]]
        if h(raw)!=r["native_response_sha256"]:raise RuntimeError("actual raw response digest changed")
        native=json.loads(raw);old=original[r["id"]]["response"]
        if {k:v for k,v in native.items() if k not in ("schema","identity")}!={k:v for k,v in old.items() if k not in ("schema","identity")}:
            raise RuntimeError("actual native/original semantic payload differs")
        name=r["id"]+".json";(a.output/name).write_bytes(raw)
        measured.append({"id":r["id"],"actual_raw_native_response_file":name,"actual_raw_native_response_bytes":len(raw),
           "raw_native_response_sha256":h(raw),"original_eval_v2_digest":old["evaluation_digest"],"native_eval_v2_digest":native["evaluation_digest"],
           "disposition":native["disposition"],"advisory_candidate_id":native["advisory_candidate_id"],"pareto_candidate_ids":native["pareto_candidate_ids"],
           "rejected":native["rejected"],"native_experimental_identity":native["identity"]})
    if len(measured)!=6:raise RuntimeError("expected six exact bounded-model raw captures")
    refused=[r for r in report["observations"] if r.get("original_refused")]
    if len(refused)!=6 or not all(r["actual_no_write"] and not r["recommendation_exists"] for r in refused):raise RuntimeError("initial fixture refusals missing")
    summary={"schema":"hepta.hia.experimental.ndu-native-measured-response-observation.v1","authority":"DENY_ALL",
       "original_unmodeled_fixture_sha256":report["measured_fixture_sha256"],"bounded_model_fixture_sha256":report["bounded_model_fixture_sha256"],
       "original_unmodeled_refusals":refused,"bounded_model_raw_native_receipts":measured,
       "model":"separate bounded empirical dispersion ratio mean max-deviation / (baseline median + deviation); exact zero abstain; risk premium modeled, not observed probability",
       "scope":"actual unchanged raw fixtures and measured semantic response; original provider comparison, no recommendation forcing or adoption"}
    (a.output/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps(summary,indent=2,sort_keys=True))
if __name__=="__main__":main()
