"""Read original normal11 attempt004; preserve outer FAIL and grant no execution qualification."""
from pathlib import Path
import ast, hashlib, json, stat, struct, time, traceback
H=Path(__file__).resolve().parent
O=Path("/tmp/root-current-base-normal11-38b4-attempt004")
S=Path("/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source")
F=Path("/tmp/hepta-native-continuation-38b4/final-source-normal61-001/original/observe_native_prepare.py")
C=Path("/tmp/hepta-native-continuation-38b4/final-source-controls-001/unbound/observe_current1913.py")
HEAD="1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0"
TREE="d505ded60ec6f80c10c2bd14a02e9a897db3c640"
seen={}
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def stamp(s):
 return {k:getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}
def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1,str(p)
 b=p.read_bytes();z=p.lstat();assert stamp(a)==stamp(z) and len(b)==z.st_size,str(p)
 row={**pin(b),"physical":stamp(z)}
 if str(p) in seen:assert seen[str(p)]==row,str(p)
 seen[str(p)]=row
 return b
def obj(p):return json.loads(read(p))
def checkpin(b,e):assert all(pin(b)[k]==v for k,v in e.items()),(pin(b),e)
def lit(t,n):
 a=[x.value for x in ast.parse(t).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n]
 assert len(a)==1,n
 return ast.literal_eval(a[0])
def relmap(d):
 assert not d["errors"]
 return {Path(p).relative_to(S).as_posix():r for p,r in d["files"].items()}
def merkle(rows):
 root={}
 for p,r in rows.items():
  n=root;parts=p.split("/")
  for part in parts[:-1]:n=n.setdefault(part,{})
  mode=stat.S_IMODE(r["physical"]["st_mode"]);assert mode in (0o644,0o755)
  n[parts[-1]]=("100755" if mode==0o755 else "100644",r["git_blob"])
 def walk(n):
  es=[]
  for k,v in n.items():
   m,h=("40000",walk(v)) if isinstance(v,dict) else v
   es.append((k.encode()+(b"/" if m=="40000" else b""),m.encode()+b" "+k.encode()+b"\0"+bytes.fromhex(h)))
  b=b"".join(x[1] for x in sorted(es));return hashlib.sha1(b"tree "+str(len(b)).encode()+b"\0"+b).hexdigest()
 return walk(root)
def owner(p,r,seconds,argv):
 b=read(p);x=json.loads(b);assert {k:r[k] for k in x}==x and pin(b)["sha256"]==r["receipt_sha256"]
 assert r["supervisor_returncode"]==0 and x["returncode"]==0 and x["status"]=="OWNED_PROCESS_COMPLETED"
 assert x["qualification_seconds"]==seconds and x["cleanup_seconds"]==3
 assert not x["timed_out"] and not x["event_overflow"] and x["exit_observed_before_deadline"]
 c=x["cleanup"];assert c["complete"] and c["leader_reaped"] and c["observed_echild"]
 assert not c["deadline_exceeded"] and not c["errors"] and not c["remaining_direct_children"] and c["elapsed_ns"]<=3000000000
 assert x["historical_descendant_inventory_complete"] is False
 q=read(str(p)+".request.json");y=json.loads(q);assert pin(q)["sha256"]==x["request_sha256"]
 if y["command"]!=argv:
  assert p.name=="native-contract-producer.owner.json" and seconds==30
  adapter=read(S/"tools/hia_native_prepare_process.py").decode()
  fn=next(n for n in ast.parse(adapter).body if isinstance(n,ast.FunctionDef) and n.name=="_stdin_command")
  template=next(ast.literal_eval(n.value) for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="code" for t in n.targets))
  ip=p.parent/"native-contract-producer.input";raw=read(ip)
  captured=(str(ip),len(raw),pin(raw)["sha256"],argv,{"PATH":""})
  assert y["command"]==[out["argv"][0],"-I","-S","-B","-c",template.replace("CAPTURE",repr(captured),1)]
 assert y["qualification_seconds"]==seconds and y["cleanup_seconds"]==3
 assert y["deadline_ns"]-y["started_ns"]==seconds*1000000000
 for suffix in (".stdout.log",".stderr.log"):assert read(str(p)+suffix)==b""
 return dict(pin(b),budget_seconds=seconds,cleanup_echild=True)
r=dict(schema="hepta.audit.normal11-attempt004-independent-data-peer.v1",passed=False,product_calls=0,
       project_imports=0,original_outer_passed=False,same_head_combined_qualification=False,whole_cold_qualified=False)
start=time.monotonic_ns()
try:
 out=obj(O/"RESULT.json");before=relmap(obj(O/"SOURCE_BEFORE.json"));after=relmap(obj(O/"SOURCE_AFTER.json"))
 assert len(before)==len(after)==11353 and set(before)==set(after)
 assert out["passed"] is False and not out["source_read_errors"]
 assert out["source_head"]=="ae7d172e194509b1a5e2dfe5dc20de14db4c236d"
 ib=read(O/"INPUTS_BEFORE.json");assert ib==read(O/"INPUTS_AFTER.json")
 ins=json.loads(ib);assert not ins["errors"]
 p=O/"preparation";ib=read(p/"report.json");inner=json.loads(ib);checkpin(ib,out["preparation_report"])
 assert inner["passed"] and inner["base_commit"]==out["source_head"] and len(inner["calls"])==11
 f=read(F);assert pin(f)["git_blob"]=="f665e5917a66792980fd34953da0cb08631f77ba";t=f.decode()
 assert tuple(x["label"] for x in inner["calls"])==lit(t,"EXPECTED_CALL_LABELS")
 a=[x.value.right for x in ast.walk(ast.parse(t)) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="allowed" for y in x.targets) and isinstance(x.value,ast.BinOp) and isinstance(x.value.op,ast.BitOr)]
 assert len(a)==1;dev=ast.literal_eval(a[0])
 ab=read(S/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json");auth=obj(S/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json")["paths"]
 assert len(auth)==len(set(auth))==1914;checkpin(ab,inner["source_authority"])
 changes=sorted(p for p in before if any(before[p][k]!=after[p][k] for k in ("bytes","sha256","git_blob")))
 phys=sorted(p for p in before if before[p]["physical"]!=after[p]["physical"])
 reported=sorted(set(inner["changed_sources"])|set(inner["changed_development_artifacts"]))
 assert changes==out["actual_changed_sources"] and len(changes)==14 and len(reported)==13
 assert set(reported)<set(changes) and sorted(set(changes)-set(reported))==["examples/hia_bootstrap/cold_report_admit.hepta"]
 assert set(changes)<=set(auth)|dev and phys==out["physically_changed_sources"]
 for pth in set(phys)-set(changes):
  assert {k:v for k,v in before[pth]["physical"].items() if k not in ("st_mtime_ns","st_ctime_ns")}=={k:v for k,v in after[pth]["physical"].items() if k not in ("st_mtime_ns","st_ctime_ns")},pth
 owners=[owner(O/"OWNER.json",out["owner"],180,out["argv"])]
 for call in inner["calls"]:
  label=call["label"];assert call["returncode"]==0
  for kind in ("stdout","stderr"):checkpin(read(p/(label+"."+kind)),call[kind])
  if "input" in call:checkpin(read(p/(label+".input")),call["input"])
  owners.append(owner(p/(label+".owner.json"),call["process_ownership"],30 if label=="native-contract-producer" else 120,call["argv"]))
 for kind in ("stdout","stderr"):checkpin(read(O/kind),out[kind])
 for path,row in ins["files"].items():
  read(path);assert seen[path]==row,("immutable input",path)
 for path,row in after.items():
  read(S/path);assert seen[str(S/path)]==row,("after source",path)
 bt=merkle(before);ft=merkle(after)
 assert bt==out["source_tree"]=="360c2b139b4aee811c7c70a15998734065d72410" and ft==TREE
 assert sum(x["bytes"] for x in after.values())==722521819
 cb=read(S/"docs/HIA_SELFHOST_CORE_SUPPORT.json");checkpin(cb,inner["native_contract"])
 assert cb==read(p/"native-contract-producer.stdout");native=json.loads(cb)["source_identity"]["files"]
 assert len(native)==1913 and set(native)==set(auth)-{"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
 assert all(after[k]["sha256"]==v for k,v in native.items())
 manifest=obj(p/"source-manifest.json");assert len(manifest)==1914 and set(manifest)==set(auth)
 packet=b"HIASXM01"+struct.pack("<3Q",len(manifest),1,0)
 for name,digest in sorted(manifest.items()):
  assert digest==after[name]["sha256"]
  b=name.encode();packet+=struct.pack("<2Q",len(b),after[name]["bytes"])+bytes.fromhex(digest)+b
 assert packet==read(p/"source-manifest.hiasxm");checkpin(packet,inner["source_manifest"])
 assert sum(after[k]["bytes"] for k in manifest)==inner["source_bytes"]==351026485
 checkpin(read(S/"docs/HIA_NATIVE_SELFHOST_METADATA.json"),inner["metadata"])
 for key,path in (("pre_recipe","examples/hia_bootstrap/cold_build_recipe.hiadat"),("post_recipe","examples/hia_bootstrap/cold_source_bootstrap_recipe.hiadat")):
  b=read(S/path);assert pin(b)["bytes"]==inner[key]["recipe_bytes"] and pin(b)["sha256"]==inner[key]["recipe_sha256"]
 cat=obj(S/"docs/HIA_COLD_PLAN_CATALOG.json");assert len(cat)==inner["phase_count"]==60 and sum(x["node_count"] for x in cat)==inner["qualification_nodes"]==479890
 plan=obj(S/"examples/hia_bootstrap/cold_build_plans/build-plan.json");assert len(plan["stages"])==7 and sum(x["nodes"] for x in plan["stages"])==plan["total_nodes"]==4955
 for stage in plan["stages"]:
  b=read(S/stage["plan"]);assert pin(b)["bytes"]==stage["plan_bytes"] and pin(b)["sha256"]==stage["plan_sha256"]
 methods=[]
 for sel in lit(read(C).decode(),"INPUT")["test_selectors"]:
  parts=sel.split(".");path="/".join(parts[:2])+".py";b=read(S/path);txt=b.decode();found=[]
  for cls in ast.parse(txt).body:
   if not isinstance(cls,ast.ClassDef):continue
   for n in cls.body:
    if isinstance(n,ast.FunctionDef) and n.name.startswith("test_"):
     full=".".join(parts[:2]+[cls.name,n.name])
     if len(parts)==2 or full==sel:found.append(dict(name=full,decorators=[ast.get_source_segment(txt,x) for x in n.decorator_list],class_decorators=[ast.get_source_segment(txt,x) for x in cls.decorator_list]))
  assert found,sel;methods.append(dict(selector=sel,path=path,pin=pin(b),count=len(found),methods=found))
 total=sum(x["count"] for x in methods);assert total==72,total
 seeds=lit(t,"EXPECTED_SEED_SOURCES");assert len(seeds)==16;seed_rows=[]
 for path,e in sorted(seeds.items()):
  b=read(S/path);checkpin(b,e);seed_rows.append(dict(path=path,**pin(b)))
 inv=dict(source_head=HEAD,source_tree=TREE,source_count=len(after),source_bytes=722521819,method_count=total,selectors=methods,seed_sources=seed_rows,native_authority=pin(ab),native_contract=pin(cb),native_input_count=len(native),changed_native_contract_inputs=[])
 (H/"BINDING_INVENTORY.json").write_text(json.dumps(inv,indent=2,sort_keys=True)+"\n")
 members=[]
 for path in sorted(O.rglob("*")):
  if path.is_file():members.append(dict(path=path.relative_to(O).as_posix(),**pin(read(path))))
 for path,row in seen.items():assert stamp(Path(path).lstat())==row["physical"],("read interval changed",path)
 r.update(passed=True,status="ORIGINAL_INNER_PASS_OUTER_FAIL_ACTUAL_OUTPUTS_ADMITTED_FOR_SOURCE_FREEZE",
  original_inner_passed=True,source_head=HEAD,before_tree=bt,after_tree=ft,source_files=len(after),source_bytes=722521819,
  actual_changes=changes,reported_changes=reported,omitted_actual_change="examples/hia_bootstrap/cold_report_admit.hepta",
  original_f665=pin(f),original_development_domain=sorted(dev),timestamp_only_retained_changes=len(set(phys)-set(changes)),
  immutable_input_files=len(ins["files"]),all_current_source_and_inputs_full_bytes_physical_match=True,
  source_manifest_reconstructed=True,native_contract_all_1913_inputs_match=True,authority_count=len(auth),
  construction_stages=7,construction_nodes=4955,construction_total_publications=len(plan["publications"]),
  construction_installed_products=sum(x["flags"]==1 for x in plan["publications"]),
  phase_count=60,qualification_nodes=479890,method_count=total,seed_source_count=16,
  owners=owners,original_members=members,binding_inventory=pin((H/"BINDING_INVENTORY.json").read_bytes()),
  scope="Observed direct/adopted children terminal with ECHILD; no complete historical descendant inventory.")
except BaseException as e:
 r.update(status="DATA_PEER_FAIL",error=type(e).__name__+": "+str(e),traceback=traceback.format_exc())
finally:
 r.update(elapsed_ns=time.monotonic_ns()-start,checker=pin(Path(__file__).read_bytes()))
 (H/"READBACK.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:v for k,v in r.items() if k not in ("original_members","owners")},sort_keys=True))
raise SystemExit(0 if r["passed"] else 1)

