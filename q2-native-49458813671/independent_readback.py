"""Data-only full byte readback of original Q2 run; executes no HIA."""
import ast, hashlib, json, pathlib, struct, zipfile
R=pathlib.Path(__file__).resolve().parent
P="hia-q2-observation-49458813671-1/"
SOURCE="b8ed2f03b2b6a58de95e874f7b901176457bafa6"
TREE="396ce9f75aee5578bf363004753321dc8da22006"
HEAD="a0e5858b2f9ee4f3909fcb3feead86ba9656a721"
DIGEST="bb4ab494ebf01375ca8cc5f3a47b1d64f4787d54ec31066e6e8f417e51b65791"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def doc(b):
 def pairs(items):
  out={}
  for k,v in items:
   if k in out:raise ValueError("duplicate JSON key")
   out[k]=v
  return out
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
frozen=(R/"FROZEN_OBSERVER.py").read_bytes()
assert pin(frozen)=={"bytes":33187,"sha256":"83f6618b7dc3166be606ce0694408b2e04d143839b936eea78a444c1434d8503"}
names={"SOURCES","ASSETS","PRODUCTS","QUERY_MAGIC","REPLY_MAGIC","FALSE_CLAIMS","OWNER_PIN","ARTIFACT"}
c={}
for n in ast.parse(frozen).body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in names:c[n.targets[0].id]=ast.literal_eval(n.value)
assert set(c)==names
run=doc((R/"ORIGINAL_RUN.json").read_bytes())
assert (run["id"],run["run_attempt"],run["head_sha"],run["head_branch"],run["event"],run["status"],run["conclusion"])==(49458813671,1,HEAD,"audit/hia-current-q2-native-semantics-38b4-v2","push","completed","success")
meta=doc((R/"ORIGINAL_ARTIFACT_METADATA.json").read_bytes())["artifacts"]
assert len(meta)==1 and meta[0]["id"]==16843563231 and meta[0]["size_in_bytes"]==534505 and meta[0]["digest"]=="sha256:"+DIGEST and meta[0]["expired"] is False and meta[0]["workflow_run"]["id"]==49458813671 and meta[0]["workflow_run"]["head_sha"]==HEAD
archive=(R/"original-artifact-16843563231.zip").read_bytes()
assert pin(archive)=={"bytes":534505,"sha256":DIGEST}
data={}
with zipfile.ZipFile(R/"original-artifact-16843563231.zip") as z:
 info=z.infolist()
 assert len(info)==len({x.filename for x in info})==74 and sum(x.file_size for x in info)==2518504
 for x in info:
  path=pathlib.PurePosixPath(x.filename)
  assert not path.is_absolute() and ".." not in path.parts and path.as_posix()==x.filename and not x.is_dir() and not x.flag_bits&1
  b=z.read(x);assert len(b)==x.file_size;data[x.filename]=b
def raw(n):return data[P+n]
def j(n):return doc(raw(n))
outer,native,owner,returned,owner_request=j("RESULT.json"),j("native/RESULT.json"),j("OWNER.json"),j("OWNER_RETURNED.json"),j("OWNER.json.request.json")
request,before,calls=j("NATIVE_REQUEST.json"),j("INPUTS_BEFORE.json"),j("native/native-calls.json")
assert outer["schema"]=="hepta.hia.current-q2-observation.v1" and native["schema"]=="hepta.hia.current-q2-native-observation.v1" and outer["scope"]=="TWO_CATALOGS_EIGHT_BUILD_CALLS_TEN_QUERIES"
assert outer["passed"] is True and outer["native_semantics_passed"] is True and native["passed"] is True and native["semantics_passed"] is True
for result in (outer,native):
 assert (result["native_seconds"],result["call_seconds"],result["cleanup_seconds"])==(180,120,3)
 assert all(result[k] is False for k in c["FALSE_CLAIMS"])
 assert result["complete_registered_inputs_unchanged"] is True and result["source_head"]==SOURCE
 assert result["guards"]["rlimit_core"]==[0,0] and result["guards"]["observer_dumpable"]==0 and result["guards"]["native_exec_dumpability_claimed"] is False
assert outer["observer"]==pin(frozen) and outer["native_result"]==pin(raw("native/RESULT.json"))
assert outer["original_110_calls_reexecuted"] is False and outer["artifact_id"]==16835665859 and outer["artifact"]==c["ARTIFACT"]
assert outer["source_before"]==outer["source_after"]=={"head":SOURCE,"tree":TREE,"status":""} and outer["source_tree"]==TREE and outer["source_unchanged"] is True
public=doc((R/"PUBLIC_SOURCE_PINS.json").read_bytes())
assert len(public)==11 and outer["selected_source_inputs"]==public
for name,row in public.items():
 b=(R/"public-source"/name).read_bytes()
 assert {**pin(b),"git_blob":git(b)}==row
assert len(before)==len(outer["inputs_after"])==25
for old,new in zip(before,outer["inputs_after"]):
 assert set(new)=={"path","after","unchanged"} and new["path"]==old["path"] and new["unchanged"] is True and new["after"]==old
 assert old["stamp"]["st_size"]==old["bytes"] and old["stamp"]["st_nlink"]==1
bypath={x["path"]:x for x in before}
assert len(native["inputs_after"])==9
native_request_path=owner_request["command"][7]
owner_request_path=owner_request["receipt_path"]+".request.json"
expected_native_paths={native_request_path,owner_request_path}
expected_native_paths.update(owner_request["receipt_path"].rsplit("/",1)[0]+"/inputs/"+n+".bin" for n in {**c["SOURCES"],**c["ASSETS"]})
assert {row["path"] for row in native["inputs_after"]}==expected_native_paths
for row in native["inputs_after"]:
 assert row["unchanged"] is True
 if row["path"]==owner_request_path:
  terminal_request=outer["terminal_observations"]["OWNER.json.request.json"]
  assert row["after"]["limit"]==4194304
  assert {k:v for k,v in row["after"].items() if k!="limit"}=={k:v for k,v in terminal_request.items() if k!="limit"}
  assert {k:row["after"][k] for k in ("bytes","sha256")}==pin(raw("OWNER.json.request.json"))
 else:assert row["after"]==bypath[row["path"]]
for path,row in bypath.items():
 prefix="/home/runner/work/Hepta/Hepta/product/"
 if path.startswith(prefix):
  expected=public[path[len(prefix):]]
  assert {k:row[k] for k in ("bytes","sha256")}=={k:expected[k] for k in ("bytes","sha256")}
assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["qualification_started"] is True
assert owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True and owner["subreaper_enabled"] is True and owner["event_overflow"] is False and owner["interrupted_signals"]==[]
cleanup=owner["cleanup"]
assert cleanup["complete"] is True and cleanup["leader_reaped"] is True and cleanup["observed_echild"] is True and cleanup["deadline_exceeded"] is False and cleanup["errors"]==[] and cleanup["remaining_direct_children"]==[] and cleanup["elapsed_ns"]<=3000000000
assert owner["qualification_seconds"]==owner_request["qualification_seconds"]==180 and owner["cleanup_seconds"]==owner_request["cleanup_seconds"]==3 and owner_request["deadline_ns"]-owner_request["started_ns"]==180000000000
assert owner["implementation_sha256"]==owner_request["implementation_sha256"]==c["OWNER_PIN"]["sha256"] and owner["request_sha256"]==pin(raw("OWNER.json.request.json"))["sha256"]
assert returned==outer["owner"] and all(returned[k]==v for k,v in owner.items())
assert {k:v for k,v in returned.items() if k not in owner}=={"receipt_sha256":pin(raw("OWNER.json"))["sha256"],"supervisor_returncode":0}
assert owner_request["env"]=={"LANG":"C","LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONDONTWRITEBYTECODE":"1"}
assert owner_request["command"][1:4]==["-I","-S","-B"] and owner_request["command"][4:7]==["/home/runner/work/Hepta/Hepta/audit/observe_q2.py","native","--request"]
assert owner_request["command"][8:10]==["--request-sha256",pin(raw("NATIVE_REQUEST.json"))["sha256"]]
assert request["source_head"]==SOURCE and request["observer"]["sha256"]==pin(frozen)["sha256"]
terminal={"OWNER.json","OWNER.json.request.json","OWNER.json.stdout.log","OWNER.json.stderr.log","native.stdout","native.stderr","native/RESULT.json","native/native-calls.json"}
assert set(outer["terminal_observations"])==terminal
for name,row in outer["terminal_observations"].items():
 assert pin(raw(name))=={k:row[k] for k in ("bytes","sha256")} and row["stamp"]["st_size"]==len(raw(name))
for name in ("native.stdout","native.stderr","OWNER.json.stdout.log","OWNER.json.stderr.log"):assert raw(name)==b""
inputs={name:raw("inputs/"+name+".bin") for name in {**c["SOURCES"],**c["ASSETS"]}}
for name,expected in {**c["SOURCES"],**c["ASSETS"]}.items():assert pin(inputs[name])==expected
for kind,name in (("proof","background_rank_proof_depot_catalog.hepta"),("constructor","native_runtime_depot_resource_catalog.hepta")):
 assert inputs["current-"+kind]==(R/"public-source/examples/hia_bootstrap"/name).read_bytes()
tags=("previous-proof","previous-constructor","current-proof","current-constructor")
labels=[tag+"-"+op for tag in tags for op in ("compile","build")]
queries=[("previous","proof",1)]+[("previous","constructor",i) for i in range(1,5)]+[("current","proof",1)]+[("current","constructor",i) for i in range(1,5)]
labels += [f"{g}-{k}-query-{i}" for g,k,i in queries]
assert native["native_calls"]==len(calls)==len(labels)==18
actual=[]
for i,(row,label) in enumerate(zip(calls,labels)):
 assert row["ordinal"]==i and row["label"]==label and row["returncode"]==0 and row["status"]=="returned" and row["streams_complete"] is True and row["call_timeout_seconds"]==120 and 0<=row["seconds"]<120
 stem=f"native/call-{i:02d}-{label}/"
 streams={k:raw(stem+n) for k,n in (("input","request.bin"),("stdout","stdout.bin"),("stderr","stderr.bin"))}
 assert all(pin(b)==row[k] for k,b in streams.items()) and streams["stderr"]==b""
 actual.append(streams)
built={}
for pair,tag in enumerate(tags):
 i=2*pair;flat=actual[i]["stdout"]
 assert calls[i]["operation"]=="compile" and calls[i]["program"]==c["ASSETS"]["builder"] and actual[i]["input"]==inputs[tag]
 assert calls[i+1]["operation"]=="build" and calls[i+1]["program"]==c["ASSETS"]["small-kit"] and actual[i+1]["input"]==b"HIANPF01"+struct.pack("<QQ",1,len(flat))+flat
 elf=actual[i+1]["stdout"]
 assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==62
 built[tag]=elf
replies={}
for i,(g,k,rid) in enumerate(queries,8):
 assert calls[i]["operation"] is None and calls[i]["program"]==pin(built[g+"-"+k])
 assert actual[i]["input"]==struct.pack("<16Q",c["QUERY_MAGIC"][k],rid,*([0]*14))
 b=actual[i]["stdout"];assert len(b)>=128
 w=struct.unpack_from("<8Q",b)
 assert w[0]==c["REPLY_MAGIC"][k] and w[1]==w[5]==rid and w[3]==w[6]==len(b)-128 and w[4]==w[7]==0 and b[96:128]==bytes(32)
 replies[(g,k,rid)]={"raw":b,"name":b[128:].decode("ascii"),"product_bytes":w[2],"product_sha256":b[64:96].hex(),**pin(b)}
records=[]
names={"proof":"hia-rank-public-proof.bin","constructor":"hia-nominal-constructor","scalar":"hia-native-scalar-proof"}
for kind,rid in (("proof",1),("constructor",1),("constructor",2),("constructor",3),("constructor",4)):
 old,new=replies[("previous",kind,rid)],replies[("current",kind,rid)]
 changed=kind=="proof" or rid in (1,2)
 if changed:
  product="scalar" if kind=="constructor" and rid==2 else kind
  for g,row in (("previous",old),("current",new)):
   assert row["name"]==names[product] and {"bytes":row["product_bytes"],"sha256":row["product_sha256"]}==c["PRODUCTS"][g+"-"+product]
  aa,bb=old["raw"],new["raw"]
  assert aa!=bb and len(aa)==len(bb) and aa[:16]==bb[:16] and aa[24:64]==bb[24:64] and aa[96:]==bb[96:]
 else:assert old["raw"]==new["raw"]
 row={"kind":kind,"record_id":rid,"only_length_and_sha_changed":changed,"complete_bytes_unchanged":not changed}
 for g,v in (("previous",old),("current",new)):
  row[g]={k:v[k] for k in ("bytes","sha256","name","product_bytes","product_sha256")};row[g]["record_id"]=rid
 records.append(row)
assert native["records"]==records
assert outer["complete_current_product_bytes_read"]=={k:c["PRODUCTS"]["current-"+k] for k in ("constructor","proof","scalar")}
assert outer["runtime"]["python_selection"]=="3.14.10" and outer["runtime"]["python_compiler"]=="GCC 13.3.0"
assert outer["runtime"]["image_labels"]=={"ImageOS":"ubuntu24","ImageVersion":"20261129.29.1"} and outer["runtime"]["byte_identical_host_environment_claimed"] is False
expected={P+n for n in ("NATIVE_REQUEST.json","OWNER.json","INPUTS_BEFORE.json","OWNER.json.request.json","OWNER_RETURNED.json","RESULT.json","native/RESULT.json","native/native-calls.json","OWNER.json.stderr.log","OWNER.json.stdout.log","native.stderr","native.stdout")}
expected.add("hia-q2-inputs-49458813671-1/DOWNLOAD.json")
expected.update(P+"inputs/"+n+".bin" for n in inputs)
expected.update(P+f"native/call-{i:02d}-{label}/"+n for i,label in enumerate(labels) for n in ("request.bin","stdout.bin","stderr.bin"))
assert set(data)==expected
download=doc(data["hia-q2-inputs-49458813671-1/DOWNLOAD.json"])
assert download["artifact_id"]==16835665859 and {k:download[k] for k in ("bytes","sha256")}==c["ARTIFACT"]
assert download["authorization_forwarded_to_signed_download"] is False and download["native_executed"] is False
start=next(e["monotonic_ns"] for e in owner["events"] if e["kind"]=="qualification_started")
end=next(e["monotonic_ns"] for e in owner["events"] if e["kind"]=="qualification_exit_observed")
assert 0<end-start<180000000000 and end<owner_request["deadline_ns"]
result={"schema":"hepta.audit.q2-original-native-full-byte-readback.v1","passed":True,
 "run_id":49458813671,"job_id":152250475145,"run_attempt":1,"runner_head":HEAD,"source_head":SOURCE,"source_tree":TREE,
 "artifact_id":16843563231,"artifact":{**pin(archive),"git_blob":git(archive)},"member_count":74,"expanded_bytes":2518504,
 "native_calls":18,"compile_calls":4,"kit_build_calls":4,"queries":10,
 "native_budget_seconds":180,"per_call_seconds":120,"cleanup_seconds":3,
 "owner_native_elapsed_seconds":(end-start)/1e9,"sum_call_seconds":sum(r["seconds"] for r in calls),
 "cleanup_elapsed_seconds":cleanup["elapsed_ns"]/1e9,"cleanup_echild_observed":True,
 "public_source_files":11,"outer_input_observations":25,"native_input_observations":9,"raw_call_streams":54,
 "decoded_reply_pairs":records,"all_complete_byte_checks_passed":True,"native_code_executed_by_reader":False,"native_gate_reexecuted":False,
 "original_results":{n:{**pin(raw(n)),"git_blob":git(raw(n))} for n in ("RESULT.json","native/RESULT.json","OWNER.json","native/native-calls.json")},
 "members":{n:{**pin(b),"git_blob":git(b)} for n,b in data.items()}}
result.update({name:False for name in c["FALSE_CLAIMS"]})
(R/"FULL_BYTE_READBACK.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k not in ("members","decoded_reply_pairs")},sort_keys=True))
