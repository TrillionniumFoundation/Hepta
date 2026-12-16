"""Pure stdlib readback of existing source/Core outputs; no project import."""
from pathlib import Path
import copy,hashlib,json,os,re,stat,time,zipfile
P=Path(__file__).resolve().parent
B=P.parent
O=P/"render-observation-001"
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def capture(p):
 s=p.lstat(); assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 return {"pin":pin(p.read_bytes()),"physical":{k:getattr(s,k) for k in ("st_dev","st_ino","st_nlink","st_size","st_mode","st_mtime_ns","st_ctime_ns")}}
def shape(d):
 rows=[]
 for f in d["functions"]:
  vals=list(f["params"]); edges=[]
  for b in f["blocks"]:
   vals.extend(b["params"])
   for op in b["ops"]: vals.extend(op["out"])
   t=b["term"]
   if t["op"]=="jump": edges.append(t)
   elif t["op"]=="branch": edges.extend((t["then"],t["else"]))
  regs=[int(v["name"][1:]) for v in vals if re.fullmatch(r"v[0-9]+",v["name"])]
  ops=sum(len(b["ops"]) for b in f["blocks"])
  rows.append({"name":f["name"],"blocks":len(f["blocks"]),"ops":ops,"ops_and_terms":ops+len(f["blocks"]),
   "highest_numeric_ssa":max(regs,default=-1),"maximum_edge_arguments":max((len(e["args"]) for e in edges),default=0),
   "calls":sum(x["op"]=="call" for b in f["blocks"] for x in b["ops"])})
 return {"functions":len(rows),"blocks":sum(x["blocks"] for x in rows),"ops":sum(x["ops"] for x in rows),
  "ops_and_terms":sum(x["ops_and_terms"] for x in rows),"highest_numeric_ssa":max(x["highest_numeric_ssa"] for x in rows),
  "maximum_edge_arguments":max(x["maximum_edge_arguments"] for x in rows),"rows":rows}
start=time.monotonic_ns()
raw=(O/"RESULT.json").read_bytes()
assert pin(raw)["git_blob"]=="9dddbddd1bb8742ef2b2a53b0fae0531720a3223" and len(raw)==162348
r=json.loads(raw)
assert r["passed"] and r["native_calls"]==r["vm_calls"]==r["external_assembler_calls"]==0
assert r["source_before"]==r["source_after"] and len(r["source_before"])==85
assert not r["forbidden_process_events"] and not r["unexpected_project_python"]
for path,record in r["source_before"].items(): assert capture(B/path)==record,path
for name,p in r["products"].items(): assert pin((O/name).read_bytes())==p,name
docs={}
for n in ("original","candidate"):
 core=(O/(n+".canonical.core.json")).read_bytes()
 assert (O/(n+".author.core.json")).read_bytes()==core+b"\n"
 docs[n]=json.loads(core)
 assert shape(docs[n])==r["shapes"][n]
 assert all(len(f["blocks"])<=256 for f in docs[n]["functions"])
 m=shape(docs[n]); assert m["functions"]<=128 and m["blocks"]<=1536 and m["ops"]<=8192
assert (O/"original.hepta").read_bytes()==(P/"ORIGINAL_HIA.hepta").read_bytes()
oldnames=json.loads((O/"original.names.json").read_bytes())
newnames=json.loads((O/"candidate.names.json").read_bytes())
assert len(oldnames)==127 and len(newnames)==128 and all(newnames[k]==v for k,v in oldnames.items())
inverse=copy.deepcopy(docs["candidate"])
assert inverse["functions"][-1]["name"]==newnames["private_header_word32"]
inverse["functions"].pop()
redirects=[]; retained=[]
for f in inverse["functions"]:
 for b in f["blocks"]:
  for i,x in enumerate(b["ops"]):
   if x["op"]=="call" and x["attrs"].get("function")==newnames["private_header_word32"]:
    redirects.append({"function":f["name"],"block":b["id"],"op_index":i});x["attrs"]["function"]=oldnames["state_get32"]
   elif x["op"]=="call" and x["attrs"].get("function")==oldnames["state_get32"]:
    retained.append({"function":f["name"],"block":b["id"],"op_index":i})
assert len(redirects)==179 and len(retained)==8 and redirects==r["redirected_calls"] and retained==r["retained_dynamic_names_calls"]
assert inverse==docs["original"]
inv=json.dumps(inverse,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
assert inv==(O/"original.canonical.core.json").read_bytes()==(O/"candidate.inverse.canonical.core.json").read_bytes()
changed=[a["name"] for a,b in zip(docs["original"]["functions"],docs["candidate"]["functions"][:-1],strict=True) if a!=b]
assert changed==r["changed_existing_core_functions"] and len(changed)==55
files={path:B/path for path in r["source_before"]}
for p in O.iterdir():
 assert p.is_file() and not p.is_symlink()
 files[str(p.relative_to(B))]=p
for p in [P/"ORIGINAL_HIA_ORIGIN.json",P/"RENDER_TOOL.json",Path(__file__).resolve(),P/"DOMAIN_READBACK_v2.json",P/"AUTHOR_V2_FULL.diff",P/"AUTHOR_API_REVIEW.json"]:
 files[str(p.relative_to(B))]=p
manifest=[{"path":name,"mode":stat.S_IMODE(p.stat().st_mode),**pin(p.read_bytes())} for name,p in sorted(files.items())]
zp=P/"NORMAL_RENDER_ORIGINALS.zip"
with zipfile.ZipFile(zp,"x",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for row in manifest:
  info=zipfile.ZipInfo(row["path"],(1980,1,1,0,0,0));info.create_system=3
  info.external_attr=(stat.S_IFREG|row["mode"])<<16;info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,files[row["path"]].read_bytes())
with zipfile.ZipFile(zp) as z:
 assert z.testzip() is None and z.namelist()==[x["path"] for x in manifest]
 for row in manifest:
  assert stat.S_IMODE(z.getinfo(row["path"]).external_attr>>16)==row["mode"]
  assert pin(z.read(row["path"]))=={k:row[k] for k in ("bytes","git_blob","sha256")}
for path,record in r["source_before"].items(): assert capture(B/path)==record
report={"schema":"hepta.private-header-normal-render-readback.v1","status":"COMPLETE_DATA_READBACK_PASS",
 "project_imports":0,"product_calls":0,"actual_source_head":r["source_head"],"result":pin(raw),
 "source_count":85,"all_source_physical_and_bytes_retained":True,"products":r["products"],
 "shapes":{k:{a:b for a,b in v.items() if a!="rows"} for k,v in r["shapes"].items()},
 "old_hia_full_bytes_equal":True,"inverse_canonical_full_bytes_equal":True,"changed_existing_functions":55,
 "unchanged_existing_functions":72,"redirects":179,"retained_dynamic_names_calls":8,
 "capsule":pin(zp.read_bytes()),"members":len(manifest),"expanded_bytes":sum(x["bytes"] for x in manifest),
 "default_enabled":False,"native_compiler_semantics_qualified":False,"budget_equivalence_claimed":False,
 "module_contract_127_reused":False,"elapsed_ns":time.monotonic_ns()-start}
(P/"NORMAL_RENDER_MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
(P/"NORMAL_RENDER_READBACK.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
