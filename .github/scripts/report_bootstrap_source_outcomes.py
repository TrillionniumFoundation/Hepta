"""Publish exact completed original source-gate outcomes and full retained streams."""
import hashlib,json,os,pathlib
base=pathlib.Path(os.environ["RUNNER_TEMP"])
domains={
 "original393":"hia-retained-original393-source",
 "caller-qualifier":"hia-caller-qualifier-gate",
 "core-original-inventory":"hia-core-original-inventory",
 "core-caller-inventory":"hia-core-caller-inventory",
 "core-delivery-source":"hia-core-delivery-source",
 "evaluation-worker":"hia-evaluation-worker-source"}
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def pairs(items):
 result={}
 for k,v in items:
  if k in result:raise ValueError("duplicate original outcome field")
  result[k]=v
 return result
for domain,directory in domains.items():
 root=base/directory;path=root/"result.json"
 if not path.is_file():
  print("ORIGINAL_GATE_OUTCOME "+json.dumps({"domain":domain,"result_present":False,"qualification_inferred":False}),flush=True)
  continue
 raw=path.read_bytes();result=json.loads(raw,object_pairs_hook=pairs)
 if result["domain"]!=domain:raise ValueError("original outcome domain differs")
 omitted={"source_preparation","original_test_modules","physical_test_modules","original_selectors","consumption"}
 row={"domain":domain,"result_present":True,"result_file":pin(raw),
      "summary":{k:v for k,v in result.items() if k not in omitted},"streams":{}}
 review=result.get("source_preparation",{})
 row["retained_source_reviews"]={k:review.get(k) for k in
   ("retained_bootstrap_source_history","retained_proof_caller_source_history",
    "retained_release_install_source_history")}
 for name in ("stdout","stderr"):
  stream=root/("tests."+name)
  if stream.is_file():
   data=stream.read_bytes()
   if name in result and result[name]!=pin(data):raise ValueError("original full stream differs")
   row["streams"][name]={**pin(data),"text":data.decode("utf-8",errors="strict")}
  else:row["streams"][name]=None
 if "consumption" in result:
  consumption=(root/"consumption.json").read_bytes()
  parsed=json.loads(consumption,object_pairs_hook=pairs)
  if parsed!=result["consumption"]:raise ValueError("original caller receipt differs")
  row["consumption"]={**pin(consumption),"value":parsed}
 print("ORIGINAL_GATE_OUTCOME "+json.dumps(row,sort_keys=True),flush=True)
