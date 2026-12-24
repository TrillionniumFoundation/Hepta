"""Invoke exact verified corrected original provider with literal raw bytes."""
import argparse,hashlib,json,sys
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    for n in ("oracle-hepta-root","identity","cases","output"):p.add_argument("--"+n,required=True,type=Path)
    a=p.parse_args();sys.path.insert(0,str(a.oracle_hepta_root))
    from hepta.hia_ndu import NduBridge,NduBridgeError
    r=json.loads(a.identity.read_bytes())
    if r["identity"]["source_commit"]!="8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d" or r["source_acquisition_profile"]!="corrected_recursive_exact_git_scope_v1":raise RuntimeError("wrong exact original")
    b=NduBridge(r["binary"],a.identity,timeout=10)
    rows=[]
    for c in json.loads(a.cases.read_bytes()):
        raw=bytes.fromhex(c["wire_hex"]);b._verify_binary()
        try:original=b._invoke([],raw)
        except NduBridgeError as error:rows.append({"id":c["id"],"status":"refused","error":str(error)})
        else:
            if original["request_digest"]!=hashlib.sha256(raw).hexdigest():raise RuntimeError("original raw-wire digest mismatch")
            rows.append({"id":c["id"],"status":"returned","response":original})
    a.output.write_text(json.dumps({"original_identity":r["identity"],"binary_sha256":r["binary_sha256"],
        "build_receipt_sha256":hashlib.sha256(a.identity.read_bytes()).hexdigest(),"rows":rows},indent=2,sort_keys=True)+"\n")
if __name__=="__main__":main()
