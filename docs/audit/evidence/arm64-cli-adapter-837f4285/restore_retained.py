"""Verify and optionally restore the retained public evidence; never run target code."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("host",choices=("linux","mac"))
ap.add_argument("--output",type=Path)
args=ap.parse_args()
base=Path(__file__).resolve().parent
meta=json.loads((base/"ARCHIVES.json").read_text())[args.host]
encoded=(base/(args.host+"-retained.json.gz.base64")).read_bytes()
assert len(encoded)==meta["encoded_bytes"]
assert hashlib.sha256(encoded).hexdigest()==meta["encoded_sha256"]
compressed=base64.b64decode(encoded.strip(),validate=True)
assert len(compressed)==meta["gzip_bytes"]
assert hashlib.sha256(compressed).hexdigest()==meta["gzip_sha256"]
raw=gzip.decompress(compressed)
assert len(raw)==meta["original_bundle_bytes"]
assert hashlib.sha256(raw).hexdigest()==meta["original_bundle_sha256"]
payload=json.loads(raw);assert set(payload)=={"files"}
files=payload["files"];assert len(files)==meta["members"]
index=json.loads(files["RETAINED_PROOF_FILES.json"])
assert set(files)=={r["path"] for r in index["files"]}|{"RETAINED_PROOF_FILES.json"}
for row in index["files"]:
 data=files[row["path"]].encode()
 assert len(data)==row["published_bytes"]
 assert hashlib.sha256(data).hexdigest()==row["published_sha256"]
source=json.loads((base/"SOURCE_SHA256.json").read_text())
owners=[]
for number,proof in enumerate(index["proofs"],1):
 path="adapter/proof-"+str(number).zfill(2)+"-"+proof["case"]+"/evidence.json"
 evidence=json.loads(files[path])
 item={"case":proof["case"],"target":proof["target"],"evidence_original_sha256":proof["evidence_original_sha256"],"evidence_public_path":path,"terminal_accepted":proof["owner_terminal_accepted"],"query_count":proof["query_count"],"owner_roles":proof["owner_roles"],"platform_helper":proof["platform_helper"]}
 if proof["owner_terminal_accepted"]:
  roles={"tool","process_capture","validation_owner_helpers"}
  if args.host=="mac":roles.add("platform_process_capture")
  owner=evidence["source_identity"]["owner"];assert set(owner)==roles
  for role,path in (("tool","tools/check_hia_arm64_scalar_object.py"),("process_capture","hepta/clang_capture.py"),("validation_owner_helpers","hepta/hia_arm64_object_validation.py")):
   assert owner[role]["sha256"]==source[path]
  assert evidence["source_identity"]["adapter"]["sha256"]==source["hepta/hia_arm64_object_proof.py"]
  if args.host=="mac":
   assert owner["platform_process_capture"]["file"]=="darwin_capture.py"
   assert owner["platform_process_capture"]["sha256"]==source["hepta/darwin_capture.py"]
  attempt=json.loads(files[next(r["public_path"] for r in proof["raw_artifacts"] if r["name"]=="owner/attempt.json")])
  assert attempt["owner_before"]==attempt["owner_after"]==owner
  assert attempt["timeout_ms"]==evidence["owner"]["internal_timeout_ms"]<=15000
  assert attempt["process"]["leader_reaped"] is True and attempt["process"]["cleanup_confirmed"] is True
  assert attempt["elapsed_seconds"]<attempt["timeout_ms"]/1000
  obligations=attempt["validation"]["obligations"]
  assert [q["result"] for q in obligations]==["sat","unsat","unsat","unsat","unsat"]
  queries=[]
  for q in evidence["queries"]:
   stored=next(r for r in proof["raw_artifacts"] if r["name"]=="owner/queries/"+q["name"])
   text=files[stored["public_path"]].encode()
   assert len(text)==q["bytes"] and hashlib.sha256(text).hexdigest()==q["sha256"]
   queries.append({"name":q["name"],"bytes":len(text),"sha256":q["sha256"]})
  assert len(queries)==5
  item.update(original_timeout_ms=attempt["timeout_ms"],cleanup_confirmed=True,leader_reaped=True,queries=queries)
 owners.append(item)
result={"schema":"hepta.hia.arm64-retained-public-integrity.v1","host":args.host,"status":"PASS","source_files":len(source),"members":len(files),"index_sha256":hashlib.sha256(files["RETAINED_PROOF_FILES.json"].encode()).hexdigest(),"proof_evidence_count":len(owners),"accepted_original_owners":sum(r["terminal_accepted"] for r in owners),"proofs":owners,"new_native_execution_or_reproof":False}
if args.output:
 args.output.mkdir(parents=False,exist_ok=False)
 for name,content in files.items():
  relative=Path(name)
  assert not relative.is_absolute() and ".." not in relative.parts
  path=args.output/relative
  path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
print(json.dumps(result,sort_keys=True))
