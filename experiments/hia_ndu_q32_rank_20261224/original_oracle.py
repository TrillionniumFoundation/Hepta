"""Use the genuine corrected upstream Rust bridge in its isolated checkout."""
import argparse, hashlib, json, sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    for name in ("oracle-hepta-root","identity","cases","output"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.oracle_hepta_root))
    from hepta.hia_ndu import NduBridge,NduBridgeError
    r=json.loads(a.identity.read_bytes())
    if r["identity"]["source_commit"]!="8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d" or r["source_acquisition_profile"]!="corrected_recursive_exact_git_scope_v1":
        raise RuntimeError("wrong corrected original identity")
    bridge=NduBridge(r["binary"],a.identity,timeout=10)
    rows=[]
    for case in json.loads(a.cases.read_bytes()):
        try:actual=bridge.evaluate(case["request"])
        except NduBridgeError as e:rows.append({"id":case["id"],"status":"refused","error":str(e)})
        else:rows.append({"id":case["id"],"status":"returned","response":actual})
    a.output.write_text(json.dumps({"original_identity":r["identity"],"binary_sha256":r["binary_sha256"],
        "build_receipt_sha256":hashlib.sha256(a.identity.read_bytes()).hexdigest(),"rows":rows},indent=2,sort_keys=True)+"\n")
if __name__=="__main__":main()
