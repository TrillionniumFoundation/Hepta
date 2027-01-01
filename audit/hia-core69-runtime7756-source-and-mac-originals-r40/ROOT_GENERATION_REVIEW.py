import hashlib,io,json,re,stat,zipfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ORIG=Path("/tmp/hia-core69-582306-generation-success-a79e-r1")
START=time.monotonic()
def need(v,m):
 if not v: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def git(kind,b): return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key");d[k]=v
 return d
def doc(b): return json.loads(b,object_pairs_hook=unique)
def tree(rows):
 root={}
 for path,v in rows.items():
  bits=path.split("/");d=root
  for part in bits[:-1]:
   need(part not in d or isinstance(d[part],dict),"tree collision");d=d.setdefault(part,{})
  need(bits[-1] not in d,"duplicate tree entry");d[bits[-1]]=(v["mode"],v["actual_git_blob"])
 def digest(d):
  entries=[]
  for n,v in d.items():
   isdir=isinstance(v,dict);mode,h=("40000",digest(v)) if isdir else v
   entries.append(((n+("/" if isdir else "")).encode(),mode.encode()+b" "+n.encode()+b"\0"+bytes.fromhex(h)))
  return git("tree",b"".join(v for _,v in sorted(entries)))
 return digest(root)
zraw=(ORIG/"ORIGINALS.zip").read_bytes()
need(len(zraw)==8707066 and sha(zraw)=="48c9ab3189ca2eec205de324c415252eab73289b1828e6619091c72aeb9cd8e8","whole original GitHub artifact")
members=doc((ORIG/"MEMBERS.json").read_bytes());need(len(members)==122,"original122 members")
data={}
with zipfile.ZipFile(io.BytesIO(zraw)) as z:
 infos=z.infolist();need(len(infos)==122 and len({x.filename for x in infos})==122,"unique ZIP inventory")
 expected={x["path"]:x for x in members};need(set(expected)=={x.filename for x in infos},"complete original membership")
 for info in infos:
  n=info.filename;row=expected[n];b=z.read(info)
  need(not info.is_dir() and not n.startswith("/") and ".." not in n.split("/"),"safe regular member")
  need(len(b)==row["bytes"] and sha(b)==row["sha256"] and info.CRC==row["crc32"] and stat.S_ISREG(info.external_attr>>16) and stat.S_IMODE(info.external_attr>>16)==row["zip_mode"],"whole original bytes/CRC/mode "+n)
  data[n]=b
P="source-pair-generation/"
def raw(n): return data[P+n]
def d(n): return doc(raw(n))
r=d("REPORT.json");p=d("PUBLICATION.json")
need(r["status"]=="PASS_PROSPECTIVE_PUBLIC_SOURCE_GENERATION" and r["closure"]==[] and r["error"] is None,"source generation terminal")
need(r["input_runtime"]==p["generation_parent"]=="58230646810409baaad107788fabd91f45f61633","exact generation parent")
need(r["core_commit"]==p["core_commit"]=="69ba20ce81f3145cccdcd785db3cbc18cae9a64c" and r["core_tree"]==p["core_tree"]=="33398686d46206fbc5cc370a81c83d6d8c8acfc0","exact frozen Core")
need(r["base_runtime"]==p["runtime_base"]=="c03b732a53d848624c876f683880f835b10931d2","retained Runtime base")
need(r["owner_seconds"]==180 and r["cleanup_seconds"]==3 and r["whole_seconds"]==570 and r["elapsed_seconds"]<570,"original budgets")
need(r["final_tuple"] is None and p["final_tuple"] is None and p["source_generation_only"] and not r["native_or_mcp_qualified"],"prospective source-only scope")
need(raw("CORE_BEFORE.json")==raw("CORE_AFTER.json"),"whole Core exact native9/bytes bookend")
cb=d("CORE_BEFORE.json");rb=d("RUNTIME_BEFORE.json");rg=d("RUNTIME_GENERATED.json");ra=d("RUNTIME_AFTER.json")
need(len(cb)==7453 and sum(x["bytes"] for x in cb.values())==301482624 and tree(cb)==r["core_tree"],"whole Core Git tree7453")
need(len(rb)==12530 and sum(x["bytes"] for x in rb.values())==496449777 and tree(rb)=="f4cbc60cfac3d5aeec74e9043d38dcb6099e3164","whole Runtime parent Git tree")
need(raw("RUNTIME_GENERATED.json")==raw("RUNTIME_AFTER.json"),"whole generated Runtime exact final bookend")
need(set(rb)==set(rg)==set(ra),"unchanged source domain")
for rows in (cb,rb):
 need(all(x["git_blob"]==x["actual_git_blob"] for x in rows.values()),"all original bytes equal original Git blobs")
files=p["files"];need(len(files)==r["publication_file_count"]==21 and len({x["path"] for x in files})==21,"exact21 changed files")
changed={n for n in rb if rb[n]!=ra[n]}
need(changed=={x["path"] for x in files} and changed<=set(r["allowed_output_paths"]),"all and only declared generated paths")
git_changed={n for n in rb if (rb[n]["actual_git_blob"],rb[n]["mode"])!=(ra[n]["actual_git_blob"],ra[n]["mode"])}
need(len(git_changed)==20 and changed-git_changed=={"hia/native/README.md"},"21 materialized outputs with20 Git leaf changes and exact README no-op")
for name,key in (("RUNTIME_BEFORE.json","before_rows"),("RUNTIME_AFTER.json","after_rows")):
 need(len(raw(name))==p[key]["bytes"] and sha(raw(name))==p[key]["sha256"],"whole publication rows "+key)
payload=raw("PUBLICATION_PAYLOAD.zip")
need(len(payload)==r["publication_payload"]["bytes"]==1177661 and sha(payload)==r["publication_payload"]["sha256"]=="e6b430c5fd9f7cc234fe5500acaf6a8816245220c6e5a9a007ccccdf24dcc7ce","whole generated payload")
with zipfile.ZipFile(io.BytesIO(payload)) as z:
 need(len(z.infolist())==22 and set(z.namelist())=={"PUBLICATION.json"}|{"payload/"+n for n in changed},"exact payload paths")
 need(z.read("PUBLICATION.json")==raw("PUBLICATION.json"),"exact inner publication manifest")
 for x in files:
  n=x["path"];b=z.read("payload/"+n)
  need((len(b),sha(b),git("blob",b))==(x["after"]["bytes"],x["after"]["sha256"],x["after"]["git_blob"]),"actual generated bytes "+n)
  for label,rows in (("before",rb),("after",ra)):
   v=rows[n];need((v["bytes"],v["sha256"],v["actual_git_blob"])==(x[label]["bytes"],x[label]["sha256"],x[label]["git_blob"]) and v["mode"]==x["mode"],"exact before/after row "+n)
owners=[]
need(len(r["owners"])==3,"original three owners")
for idx,e in enumerate(r["owners"],1):
 need(e["index"]==idx and e["returncode"]==0 and not e["interrupted"] and e["error"] is None and not e["group_remaining"] and e["leader_reaped"] and e["observed_echild"] and 0<e["elapsed_seconds"]<180,"original owner terminal")
 refs=e["owner"];need(refs["supervisor_returncode"]==0,"supervisor terminal")
 for n,pin in (("receipt","receipt_pin"),("request","request_pin")):
  b=raw(refs[n]);need(len(b)==refs[pin]["bytes"] and sha(b)==refs[pin]["sha256"],"whole owner "+n)
 o=doc(raw(refs["receipt"]));q=doc(raw(refs["request"]));script=raw(e["script"])
 need(o["status"]=="OWNED_FORMAL_STEP_COMPLETED" and o["returncode"]==0 and not o["timed_out"] and o["owner_error"] is None and o["exit_observed_before_deadline"] and o["subreaper_enabled"],"actual owner receipt")
 need(o["request_sha256"]==sha(raw(refs["request"])) and o["cleanup_seconds"]==q["cleanup_seconds"]==3 and 0<q["deadline_ns"]-q["started_ns"]<=180*10**9,"owner request deadline")
 need(o["script"]==q["script"] and o["script"]["bytes"]==len(script) and o["script"]["sha256"]==sha(script),"actual owner script")
 cl=o["cleanup"];need(cl["complete"] and not cl["deadline_exceeded"] and cl["errors"]==[] and cl["leader_reaped"] and cl["observed_echild"] and cl["remaining_direct_children"]==[],"original cleanup and ECHILD")
 owners.append({"index":idx,"elapsed_seconds":e["elapsed_seconds"],"deadline_budget_seconds":(q["deadline_ns"]-q["started_ns"])/1e9,"whole_owner_receipt_sha256":sha(raw(refs["receipt"])),"cleanup_complete":True,"historical_descendant_inventory_complete":o["historical_descendant_inventory_complete"]})
commands={}
for name,b in data.items():
 if name.startswith(P+"commands/") and name.endswith("/COMMAND.json"):
  label=name[len(P+"commands/"):-len("/COMMAND.json")];c=doc(b)
  need(label not in commands and c["returncode"]==0 and not c["timed_out"] and 0<c["elapsed_seconds"]<c["maximum_seconds"]<=180,"original command completed "+label)
  for stream in ("stdout","stderr"):
   s=data[P+"commands/"+label+"/"+stream];need(len(s)==c[stream]["bytes"] and sha(s)==c[stream]["sha256"],"full original command stream "+label)
  commands[label]=c
need(len(commands)==27,"all original27 commands")
sc=d("SOURCE_CONTROLS.json");counts={"current-registration-controls":20,"reviewed-source-refusal-controls":18,"arm-source-qualification-controls":105,"arm-exporter-controls":117}
need(sc["status"]=="SELECTED_ORIGINAL_SOURCE_CONTROLS_COMPLETED" and sc["outer_control_counts"]==counts and sc["historical_predecessor_controls"]==16 and set(sc["commands"])==set(counts),"all original source control groups")
controls=[]
for name,count in counts.items():
 c=commands[name];s=data[P+"commands/"+name+"/stderr"].decode()
 summaries=re.findall(r"Ran (\d+) tests? in ([0-9.]+)s",s)
 expected_counts=[16,18] if name=="reviewed-source-refusal-controls" else [count]
 need([int(x[0]) for x in summaries]==expected_counts and s.rstrip().endswith("OK") and not re.search(r"^FAILED|^ERROR:|^FAIL:",s,re.M),"full natural original group "+name)
 need(c["argv"][1:3]==["-I","-B"] and c["maximum_seconds"]==180,"original distinct interpreter")
 controls.append({"label":name,"natural_test_summaries":[{"tests":int(n),"seconds":float(t)} for n,t in summaries],"whole_seconds":c["elapsed_seconds"],"whole_stderr_sha256":sha(s.encode())})
after_tree=tree(ra)
out={"schema":"hepta.audit.root-Core69-Runtime5823-original-generation.v1","status":"PASS_COMPLETE_ORIGINAL_SOURCE_GENERATION","metadata_only":True,"reader_product_executions":0,"original":{"run":53203362373,"job":164755366709,"attempt":1,"artifact":18425774661,"bytes":len(zraw),"sha256":sha(zraw),"members":122,"expanded_bytes":sum(map(len,data.values())),"all_CRC_SHA_size_modes":True},"core":{"head":r["core_commit"],"tree":r["core_tree"],"files":len(cb),"bytes":sum(x["bytes"] for x in cb.values()),"whole_exact_original_before_after":True},"runtime":{"parent":r["input_runtime"],"parent_tree":tree(rb),"generated_tree":after_tree,"files":len(rb),"parent_bytes":sum(x["bytes"] for x in rb.values()),"generated_bytes":sum(x["bytes"] for x in ra.values()),"unchanged_other_paths":len(rb)-21,"all_source_controls_final_bookend_exact":True},"original_owners":owners,"commands":len(commands),"source_controls":controls,"whole_seconds":r["elapsed_seconds"],"whole_budget_seconds":570,"owner_budget_seconds":180,"cleanup_seconds":3,"publication":{"payload_bytes":len(payload),"payload_sha256":sha(payload),"files":files,"all_whole_payload_to_source_rows_to_Git_blobs":True,"only_allowed_paths_changed":True,"ready_for_reviewed_source_child":True},"scope":{"source_generation_only":True,"final_Runtime_child_commit":"not_yet_created","native_or_MCP_qualification_inherited":False,"original_report_final_tuple_null":True,"full_historical_descendant_inventory_claimed":False},"exact_integer_identity":"Python parsed unchanged original UTF-8 including native9; no JavaScript reserialization","reader_seconds":time.monotonic()-START}
out["publication"].update(materialized_output_paths=21,changed_Git_leaf_paths=20,identical_bytes_rewritten_paths=["hia/native/README.md"])
out["runtime"]["unchanged_Git_leaf_paths"]=len(rb)-20
(ROOT/"ROOT_GENERATION_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"members":122,"commands":27,"source_controls":[20,18,105,117],"owners":[x["elapsed_seconds"] for x in owners],"changed_files":21,"generated_tree":after_tree,"reader_seconds":out["reader_seconds"]},sort_keys=True))
