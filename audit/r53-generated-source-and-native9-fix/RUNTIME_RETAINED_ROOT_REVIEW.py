import base64,hashlib,json,time,zlib
from pathlib import Path
root=Path("/tmp/hia-root-r52-a79e-r1")
inp=json.loads((root/"RUNTIME_RETAINED_ROOT_REVIEW_INPUTS.json").read_bytes())
start=time.monotonic()
def pin(meta,raw):
 assert len(raw)==meta["bytes"]
 assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==meta["git_blob"]
def decode(f):
 if f["encoding"]=="utf-8": return f["content"].encode()
 assert f["encoding"]=="zlib+base64"
 return zlib.decompress(base64.b64decode(f["content"],validate=True))
specs={"six_raw":{"bytes":2955863,"sha256":"befe650727fda47f5ec1dd073723c45da6bc3d5ea9000b90e7e18baaeec185bc","git_blob":"1f7fcac8db1912d798a140aa0c97d166fcc72950"},"module_raw":{"bytes":131355,"sha256":"674c95e02b98dcf38be5453837d035cdabe7bacb69619d3db46971ca7f6615cf","git_blob":"f2180cfd2a40bcb56c7e1cd28376dc12c2069455"}}
packets={}
for key,spec in specs.items():
 raw=inp[key].encode();pin(spec,raw);o=json.loads(raw);files={}
 for f in o["files"]:
  data=decode(f);pin(f,data);assert f["path"] not in files;files[f["path"]]=data
 packets[key]={"raw":o,"files":files}
a=packets["six_raw"];b=packets["module_raw"]
assert a["raw"]["runtime"]["commit"]=="b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b"
assert a["raw"]["core"]["commit"]=="43f93b153cf2342e11b0e041eac1078a9b9d2107"
assert a["raw"]["original_run"]==b["raw"]["original_run"]==53271436414
assert a["raw"]["run_attempt"]==b["raw"]["run_attempt"]==1
assert len(a["files"])==38 and len(b["files"])==5
assert not a["raw"]["private_library_receipts_included"] and not a["raw"]["signed_download_urls_included"]
checks=[]
for path,raw in a["files"].items():
 if path.endswith(".REPORT.json"):
  r=json.loads(raw)
  assert r["status"]=="PASS"
  assert r["before"]==r["after"]
  ix=json.loads(a["files"][r["index"]["filename"]])
  assert hashlib.sha256(a["files"][r["index"]["filename"]]).hexdigest()==r["index"]["sha256"]
  assert len(a["files"][r["index"]["filename"]])==r["index"]["bytes"]
  checks.append({"path":path,"archive_bytes":r["bytes"],"sha256":r["sha256"],"members":r["members"],"expanded_bytes":r["expanded_bytes"]})
assert len(checks)==6
assert b["raw"]["status"]=="PASS_RETAINED_BINDINGS"
assert [(p["kind"],p["checks"],p["calls"],p["protocol_pairs"],p["controller_terminals"]) for p in b["raw"]["profiles"]]==[("module",18,106,656,67),("core",22,109,1224,69),("generation_core",25,109,1117,69),("generation_core_json",29,155,1906,90)]
report={"schema":"hia.root.runtime-b5ef-retained-carrier-review.v1","status":"PASS_BYTES_AND_DECLARED_SCOPE","runtime":"b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b","core":"43f93b153cf2342e11b0e041eac1078a9b9d2107","run":53271436414,"attempt":1,"full_raw_carriers_verified":2,"embedded_files_verified":43,"decoded_bytes":sum(sum(len(x) for x in p["files"].values()) for p in packets.values()),"six_original_archive_receipts":checks,"retained_module_profiles":b["raw"]["profiles"],"scope":"Original embedded bytes/pins and report bindings only. Source agent's full receipt semantic comparison is retained as its own result; root did not execute the original project, checker, objects or proof.","project_executions":0,"new_head_qualification_inherited":False,"unknown_downloads_or_saves_retried":False,"limits":b["raw"]["limits"]+a["raw"]["limits"],"reader_elapsed_seconds":time.monotonic()-start}
(root/"RUNTIME_RETAINED_ROOT_REVIEW.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report))

