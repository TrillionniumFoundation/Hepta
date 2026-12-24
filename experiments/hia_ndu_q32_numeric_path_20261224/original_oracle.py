"""Actual separate corrected Rust recursive oracle, no HIA emulation."""
import argparse,hashlib,json,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--oracle-hepta-root",required=True,type=Path)
    p.add_argument("--identity",required=True,type=Path)
    p.add_argument("--cases",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.oracle_hepta_root))
    from hepta.hia_ndu import NduBridge,NduBridgeError
    r=json.loads(a.identity.read_bytes())
    assert r["identity"]["source_commit"]=="8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d"
    assert r["source_acquisition_profile"]=="corrected_recursive_exact_git_scope_v1"
    bridge=NduBridge(r["binary"],a.identity,timeout=10)
    rows=[]
    for case in json.loads(a.cases.read_bytes()):
        try:
            actual=bridge.evaluate(case["request"])
        except NduBridgeError as error:
            rows.append({"id":case["id"],"status":"refused","error":str(error)})
        else:
            path=next(x for x in actual["paths"] if x["id"]=="candidate")
            rows.append({"id":case["id"],"status":"returned","values":path["values_q32"],
                         "projection_count":path["projection_count"],"native_evaluation_digest":actual["evaluation_digest"],
                         "path_evidence_digest":path["recursive_evidence_digest"],"advisory_candidate_id":actual["advisory_candidate_id"],
                         "authority":actual["authority"],"safety_certificate":actual["safety_certificate"]})
    a.output.write_text(json.dumps({"original_identity":r["identity"],"binary_sha256":r["binary_sha256"],
        "build_receipt_sha256":hashlib.sha256(a.identity.read_bytes()).hexdigest(),"rows":rows},indent=2,sort_keys=True)+"\n")
if __name__=="__main__":main()
