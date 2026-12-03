import ast,copy,ctypes,hashlib,importlib.util,json,os,pathlib,stat,sys,time
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);source=root/"source";build=root/"normal-rebase-v2"
sys.path.insert(0,str(source))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_agent_store import apply_filter
from tests.test_hia_agent_store_loader_sha_inline import invoke as vm,pattern,compression_cases
captured={}
def physical(st):return (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def read(p,sha=None):
 p=pathlib.Path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd);assert stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_uid==os.getuid()and not before.st_mode&0o022
  with os.fdopen(os.dup(fd),"rb")as stream:b=stream.read()
  assert len(b)==before.st_size and physical(os.fstat(fd))==physical(before)==physical(os.stat(p,follow_symlinks=False))
 finally:os.close(fd)
 if sha is not None:assert pin(b)["sha256"]==sha,(str(p),"hash")
 captured[str(p)]=(physical(before),pin(b));return b
oldpath=source/"examples/hia_bootstrap/agent_store/loader.hepta";newpath=root/"candidate-loader.hepta"
old_source=read(oldpath,"948ac24828756c34b02d69e2b2c2f1db4deeecb3945bd6687c845bf8578f126a")
new_source=read(newpath,"f4e17b34f0b04756e05eb3d1a5030f8c26e92b6350ec5d71ffdd14387de1660c")
read(source/"tests/test_hia_agent_store_loader_sha_inline.py","680503004d6da1a4fc03bee93b0e6ed15bb18b299bdd1c178778c19e5c22dcc9")
old=assemble_program(old_source);new=assemble_program(new_source)
v2root=root/"native-full-state-v2";original_native=read(v2root/"cases/NATIVE.json");native=json.loads(original_native);owner=json.loads(read(v2root/"REPORT.json"))
assert native["status"]=="PASS"and owner["status"]=="PASS"and owner["native"]==native
assert native["cases"]==24 and len(native["retained_original_compression_cases"])==50
assert native["limits"]=={"cpu_seconds":10,"address_bytes":256<<20,"each_child_wall_seconds":10,"parent_work_seconds":120,"parent_cleanup_seconds":3}
labels=["old-raw","old-filtered","new-raw","new-filtered"]
records=[];original_false_labels=[]
def audit(row,before,after,expected_name,steps,allow_private_difference):
 assert row["case"]==expected_name and row["before"]==pin(before)
 assert row["steps"]==[[ordinal,list(args)]for ordinal,args in steps]
 assert [r["label"]for r in row["results"]]==labels and set(after)==set(labels)
 refs=[]
 for program in(old,new):
  state=before
  for ordinal,args in steps:
   outcome,state=vm(program,"f"+str(ordinal),state,*args)
   if outcome[0]=="trapped":break
  refs.append((outcome,state))
 assert refs[0]==refs[1]
 ref,state=refs[0]
 assert row["VM"]==json.loads(json.dumps(ref))
 for result in row["results"]:
  label=result["label"];assert result["after"]==pin(after[label])
  observation=result["outcome"];assert observation[0]==ref[0]
  status=result["receipt"]["wait_status"]
  if observation[0]=="returned":
   assert os.WIFEXITED(status)and os.WEXITSTATUS(status)==0 and observation[1]==list(ref[1])
  else:assert observation==["trapped","native-SIGILL"]and os.WIFSIGNALED(status)and os.WTERMSIG(status)==4
 assert after["old-raw"]==after["new-raw"]==state
 assert after["old-filtered"]==after["new-filtered"]
 equal=all(after[label]==state for label in labels)
 if not allow_private_difference:assert equal
 if not equal:assert expected_name in {"partial-leaf-store-"+str(n)for n in range(1,8)}
 return {"case":expected_name,"before":pin(before),"raw_old_new_full_bytes_equal_VM":True,"filtered_old_new_full_bytes_equal":True,"all_four_full_bytes_equal":equal,"original_row_claimed_all_four":row["all_four_actual_images_full_state_equal"],"original_row":pin(json.dumps(row,sort_keys=True,separators=(",",":")).encode())}
for name,before,base in compression_cases():
 folder=root/"native-full-state-v1/cases"/name
 row=json.loads(read(folder/"case.json"));assert read(folder/"before.bin")==before
 after={label:read(folder/(label+"-after.bin"))for label in labels}
 records.append(audit(row,before,after,name,[(23,(base,))],False))
for row in native["rows"]:
 name=row["case"];folder=v2root/"cases"/name
 assert json.loads(read(folder/"case.json"))==row
 before=read(folder/"before.bin");after={label:read(folder/(label+"-after.bin"))for label in labels}
 if name.startswith("partial-leaf-store-"):
  size=int(name.rsplit("-",1)[1]);assert size in range(10)and before==b"\xa5"*size
  steps=[(26,(0,0x8877665544332211))]
 else:
  size=int(name.rsplit("-",1)[1]);assert size in (0,1,55,56,63,64,65,119,120,127,128,129,255,511)
  payload=pattern(size,37);raw=bytearray(pattern(8192,0xcb));raw[4096:4096+size]=payload;assert before==raw
  cuts=sorted(set((0,min(7,size),min(64,size),size)))
  steps=[(20,(0,))]+[(27,(0,4096+l,r-l))for l,r in zip(cuts,cuts[1:])]+[(22,(0,))]
  assert all(after[label][2368:2400]==hashlib.sha256(payload).digest()for label in labels)
 result=audit(row,before,after,name,steps,name.startswith("partial-leaf-store-"));records.append(result)
 assert row["raw_VM_vs_filtered_equal"]is result["all_four_full_bytes_equal"]
 if result["original_row_claimed_all_four"]and not result["all_four_full_bytes_equal"]:original_false_labels.append(name)
assert original_false_labels==["partial-leaf-store-"+str(n)for n in range(1,8)]
assert len(records)==74
assert len(native["new_budget_refusal_controls"])==12
for r in native["new_budget_refusal_controls"]:
 assert r["outcome"]==["trapped","native-SIGILL"]and r["unchanged_backing"]is True
 assert os.WIFSIGNALED(r["receipt"]["wait_status"])and os.WTERMSIG(r["receipt"]["wait_status"])==4
readback={"status":"PASS","scope":"independent read-only finite full-state domains; no new native executions in this readback","original_native":pin(original_native),"original_v1_aggregate_status":"HOLD","original_v2_native_runtime_status":"PASS","original_v2_seven_incorrect_all_four_labels_preserved":original_false_labels,"universal_raw_filtered_equivalence":False,"records":records,"new_native_executions":0}
(out/"state-readback.json").write_text(json.dumps(readback,sort_keys=True,indent=2)+"\n")
qualifier_path=source/"tools/qualify_hia_store_loader_custody.py"
qualifier_source=read(qualifier_path,"a4fb9889663b9e7213ddf216c073dd3e2ee47efa71449090c08921235307c80b")
module=ast.parse(qualifier_source)
function=next(n for n in module.body if isinstance(n,ast.FunctionDef)and n.name=="qualify")
start=next(i for i,n in enumerate(function.body)if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Attribute)and isinstance(n.value.func.value,ast.Name)and n.value.func.value.id=="output"and n.value.func.attr=="mkdir")
suffix=function.body[start:];assert len(suffix)>15
fresh=copy.deepcopy(function);fresh.name="qualify_component";fresh.args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=s)for s in("image","manifest","output","source","raw","filtered")],vararg=None,kwonlyargs=[],kw_defaults=[],kwarg=None,defaults=[]);fresh.body=copy.deepcopy(suffix);fresh.decorator_list=[]
assert ast.dump(ast.Module(body=fresh.body,type_ignores=[]),include_attributes=False)==ast.dump(ast.Module(body=suffix,type_ignores=[]),include_attributes=False)
spec=importlib.util.spec_from_file_location("original_store_custody",qualifier_path);original=importlib.util.module_from_spec(spec);sys.modules[spec.name]=original;spec.loader.exec_module(original)
namespace=dict(original.__dict__);tree=ast.fix_missing_locations(ast.Module(body=[fresh],type_ignores=[]));exec(compile(tree,str(qualifier_path)+"#unchanged-public-cases","exec"),namespace)
(out/"original-public-cases-adapter.py").write_text(ast.unparse(tree)+"\n")
oldplan=json.loads(read(source/"examples/hia_bootstrap/agent_store/build-plan.json"));newplan=json.loads(read(build/"build-plan.json","31948dd9619691ff958d1fd090bace07146bca9ec6bccf798e273ba0c0dcf12f"))
manifest=read(build/"modules.bin","a00f1884a8359a71faf8adc2e85f0319076bbb1ca9338649562516d34c04e020")
assert oldplan["modules"]==newplan["modules"]and oldplan["expected_manifest_sha256"]==newplan["expected_manifest_sha256"]==pin(manifest)["sha256"]
oldraw=read(build/"old-loader.image.bin","d9a9c42b1d10ff9d967247637a644a36f4f7f461ec13aa01d54ac377c0d48a08");newraw=read(build/"new-loader.image.bin","9097b6e6a4b6ecc2f1da380c86b9948e502d9b916f3fd2b852b1a47c9896a9d4")
oldfilter=read(build/"old-word-filter.image.bin");newfilter=read(build/"new-word-filter.image.bin")
filtered=[]
for raw,filt,plan in((oldraw,oldfilter,oldplan),(newraw,newfilter,newplan)):
 image,_=apply_filter(NativeHiaJsonImage(filt,pin(filt)["sha256"]),raw,plan["units"]["loader"]);filtered.append(image)
assert filtered[0]==read(root/"native-full-state-v2/cases/old-loader.filtered.bin","86f3683b5bd618fd272ccf24bb08913e434227ebf73439c0306f9ca08d872ffd")
assert filtered[1]==read(build/"loader.filtered.bin","c3745015278999e7dbde28da33bcdcc9217cc658c36cfebef7f73765ad66baeb")
answers=[];started=time.monotonic()
for label,raw,data,src in zip(("old","new"),(oldraw,newraw),filtered,(oldpath,newpath)):
 image=NativeHiaJsonImage(data,pin(data)["sha256"])
 result=namespace["qualify_component"](image,manifest,out/(label+"-public-custody"),src,raw,data)
 assert bytes(image._mapping)==data and result["case_count"]==39 and len(result["cases"])==39
 answers.append(result)
assert answers[0]["cases"]==answers[1]["cases"]
for p,(physical_before,expected)in captured.items():
 st=os.stat(p,follow_symlinks=False);assert physical(st)==physical_before and pin(pathlib.Path(p).read_bytes())==expected
summary={"status":"PASS","scope":"actual old/new filtered loader f0 with all original 39 supplied kernel-observation cases; independent component, no cold/report substitution","source":{str(oldpath):pin(old_source),str(newpath):pin(new_source)},"full_state_readback":pin((out/"state-readback.json").read_bytes()),"original_qualifier":pin(qualifier_source),"original_case_body_AST_unchanged":True,"cases_each":39,"total_public_cases":78,"all_case_observations_and_commands_equal":True,"all_inputs_physical_identity_and_bytes_unchanged":True,"captured_inputs":len(captured),"full_raw_filtered_equivalence":False,"whole_installation_qualified":False,"state_namespace_qualified":False,"performance_claim":False,"elapsed_public_seconds":time.monotonic()-started}
(out/"QUALIFICATION.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
print(json.dumps(summary,sort_keys=True),flush=True)
