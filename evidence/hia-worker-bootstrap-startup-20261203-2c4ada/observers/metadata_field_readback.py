from pathlib import Path
import copy,hashlib,json,re,stat,struct,traceback
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-desktop-20261203-2c4ada-v2")
root=base/"actual-bootstrap-smoke-v3";out=base/"metadata-field-readback-v1";out.mkdir(mode=0o700)
roles=(("manifest",None),("resources","schema_registry"),("resources","assembly_grammar"),("resources","core_language"),(None,None),("profile_manifests","backend"),("profile_manifests","lowering"),("profile_manifests","target"),("resources","byte_bootstrap_guide"),("resources","self_hosting_core_guide"),("resources","self_hosting_core_support"),("profile_manifests","validation"),("resources","machine_validation_guide"),("resources","proof_contract_guide"),("resources","buffer_lifecycle_guide"),("resources","examples"),("resources","diagnostics"),("profile_manifests","plan"),("resources","plan_schema"),("resources","machine_plan_guide"),("resources","macro_policy"),("resources","macro_policy_guide"))
profiles={"compiler","target","backend","artifact","validation","lowering","plan"}
resources={"schema_registry","workload_schema","objective_schema","cost_policy_schema","plan_schema","proof_contract","examples","diagnostics","assembly_grammar","core_language","machine_plan_guide","proof_contract_guide","machine_validation_guide","buffer_lifecycle_guide","macro_policy_guide","byte_bootstrap_guide","self_hosting_core_guide","self_hosting_core_support","macro_policy"}
def pin(x):return {"bytes":len(x),"sha256":hashlib.sha256(x).hexdigest()}
def unique(pairs):
 d={}
 for k,v in pairs:
  assert k not in d,"duplicate JSON key";d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda v:(_ for _ in ()).throw(AssertionError("invalid constant")))
def canonical(v):return json.dumps(v,separators=(",",":"),ensure_ascii=True).encode()
inputs=[]
def ident(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 before=ident(p);assert stat.S_ISREG(before[2]) and before[5]==1;raw=p.read_bytes();assert ident(p)==before
 inputs.append({"path":str(p),"identity":before,**pin(raw)});return raw
def check_ref(value):
 assert type(value) is dict and list(value)==["id","sha256","uri"]
 assert re.fullmatch(r"a-[0-9a-f]{32}",value["id"]) and re.fullmatch(r"[0-9a-f]{64}",value["sha256"]) and re.fullmatch(r"hia://artifacts/[0-9a-f]{32}",value["uri"])
def unpack(data,files):
 assert data[:8]==b"HIADMT01" and len(data)>=224
 lengths=struct.unpack_from("<27Q",data,8);assert lengths[:4]==(100,99,66,0)
 assert all(lengths[i]==(0 if i==9 else 176) for i in range(4,27))
 parts=[];at=224
 for size in lengths:
  assert size<=len(data)-at;parts.append(data[at:at+size]);at+=size
 assert at==len(data)
 values=[parse(v) if v else None for v in parts]
 assert type(values[2]) is str and values[2]=="bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26"
 for i in range(4,27):
  if i==9:assert values[i] is None;continue
  check_ref(values[i]);assert canonical(values[i])==parts[i]
 manifest_ref=values[4];assert values[5]==manifest_ref
 assert manifest_ref["sha256"] in files
 manifest_raw=files[manifest_ref["sha256"]];assert pin(manifest_raw)["sha256"]==manifest_ref["sha256"]
 manifest=parse(manifest_raw)
 expected_keys={"schema","status","catalog_sha256","cold_start","cold_start_learning_or_net_benefit_proved","consumer_api","execution_authority","initial_slot","installation","profile_manifests","profiles","resources","unknown_external_costs"}
 assert set(manifest)==expected_keys and manifest["schema"]=="hepta.hia.agent.manifest.v1"
 assert set(manifest["profile_manifests"])==profiles and set(manifest["profiles"])==profiles and set(manifest["resources"])==resources
 assert manifest["catalog_sha256"]==values[2]
 refs=[manifest_ref]
 for collection in ("profile_manifests","resources"):
  for name,ref in manifest[collection].items():
   check_ref(ref);refs.append(ref)
   assert ref["sha256"] in files and pin(files[ref["sha256"]])["sha256"]==ref["sha256"]
 for name,ref in manifest["profile_manifests"].items():assert manifest["profiles"][name]=={"id":"hia-"+name+"-v1","sha256":ref["sha256"]}
 assert values[0]==manifest["profiles"]["artifact"] and values[1]==manifest["profiles"]["backend"]
 for i,(collection,name) in enumerate(roles,5):
  expected=manifest_ref if collection=="manifest" else None if collection is None else manifest[collection][name]
  assert values[i]==expected,("metadata role mismatch",i,collection,name)
 assert len(refs)==27 and len({r["id"] for r in refs})==27 and len({r["uri"] for r in refs})==27
 assert set(files)=={r["sha256"] for r in refs}
 for name,raw in files.items():assert pin(raw)["sha256"]==name
 return {"raw":data,"parts":parts,"values":values,"manifest":manifest,"manifest_raw":manifest_raw,"manifest_ref":manifest_ref,"refs":refs,"files":files}
def compare(a,b):
 assert a["raw"][:224]==b["raw"][:224]
 for i in (0,1,2,3,9):assert a["parts"][i]==b["parts"][i],("fixed metadata field",i)
 ma=a["manifest"];mb=b["manifest"]
 assert set(ma)==set(mb)
 for key in set(ma)-{"profile_manifests","resources"}:assert ma[key]==mb[key],("fixed manifest field",key)
 translated=a["manifest_raw"];changes=[]
 for collection in ("profile_manifests","resources"):
  assert set(ma[collection])==set(mb[collection])
  for name in sorted(ma[collection]):
   ar=ma[collection][name];br=mb[collection][name]
   assert ar["sha256"]==br["sha256"] and a["files"][ar["sha256"]]==b["files"][br["sha256"]],("payload",collection,name)
   for field in ("id","uri"):
    old=canonical(ar[field]);new=canonical(br[field]);assert translated.count(old)==1
    translated=translated.replace(old,new)
    changes.append({"path":["manifest",collection,name,field],"old":ar[field],"new":br[field]})
 assert translated==b["manifest_raw"],"manifest differs outside exact reference-id/URI tokens"
 assert pin(translated)["sha256"]==b["manifest_ref"]["sha256"]
 for i in range(4,27):
  if i==9:continue
  av=a["values"][i];bv=b["values"][i]
  expected=dict(av);expected["id"]=bv["id"];expected["uri"]=bv["uri"]
  if i in (4,5):expected["sha256"]=b["manifest_ref"]["sha256"]
  assert expected==bv and canonical(expected)==b["parts"][i],("metadata field",i)
  if i not in (4,5):assert av["sha256"]==bv["sha256"]
 return changes
report={"schema":"hepta.bootstrap-root-metadata-independent-fields.v1","scope":"pure-data field and physical artifact readback of two actual successful startup outputs; no WAL/anchor decoder claim; original aggregate FAIL is preserved","passed":False,"negative_controls":[]}
try:
 cases=[]
 for label in ("old-precreated-0700","new-missing-root"):
  folder=root/label;raw=read(folder/"stdout.bin");directory=folder/"private-state/artifacts"
  files={p.name:read(p) for p in sorted(directory.iterdir())};case=unpack(raw,files);cases.append(case)
  report.setdefault("cases",[]).append({"label":label,"metadata":pin(raw),"artifacts":{n:pin(v) for n,v in files.items()},"references":case["refs"],"manifest":case["manifest"]})
 changes=compare(*cases);report["allowed_exact_reference_changes"]=changes
 report["non_manifest_payloads_byte_identical"]=26;report["metadata_fields_checked"]=27;report["fixed_metadata_fields_byte_identical"]=[0,1,2,3,9]
 a,b=cases
 def refuse(label,fn):
  try:fn()
  except (AssertionError,ValueError,KeyError,TypeError,struct.error):report["negative_controls"].append({"name":label,"refused":True});return
  raise AssertionError("reader accepted corrupted control "+label)
 changed=bytearray(b["raw"]);changed[8]^=1;refuse("wrong-field-length",lambda:unpack(bytes(changed),b["files"]))
 refuse("trailing-data",lambda:unpack(b["raw"]+b"x",b["files"]))
 changed=bytearray(b["raw"]);changed[224+30]^=1;refuse("changed-fixed-profile",lambda:compare(a,unpack(bytes(changed),b["files"])))
 changed=bytearray(b["raw"]);at=224+sum(len(x) for x in b["parts"][:6]);changed[at+9]=ord("f") if changed[at+9]!=ord("f") else ord("e")
 refuse("metadata-ref-id-disagrees-with-manifest",lambda:unpack(bytes(changed),b["files"]))
 files=dict(b["files"]);key=b["values"][6]["sha256"];files[key]=files[key]+b"x"
 refuse("physical-payload-corruption",lambda:unpack(b["raw"],files))
 files=dict(b["files"]);files["0"*64]=b"unexpected";refuse("unreferenced-artifact",lambda:unpack(b["raw"],files))
 files=dict(b["files"]);del files[b["values"][6]["sha256"]];refuse("missing-artifact",lambda:unpack(b["raw"],files))
 for row in inputs:
  p=Path(row["path"]);assert ident(p)==row["identity"] and pin(p.read_bytes())=={k:row[k] for k in ("bytes","sha256")}
 report["inputs_unchanged"]=True;report["passed"]=True
except BaseException as e:report["error"]=repr(e);report["traceback"]=traceback.format_exc()
report["inputs"]=inputs;raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"report":str(out/"REPORT.json"),**pin(raw),"passed":report["passed"],"negative_controls":len(report["negative_controls"]),"error":report.get("error")}),flush=True)
raise SystemExit(0 if report["passed"] else 1)
