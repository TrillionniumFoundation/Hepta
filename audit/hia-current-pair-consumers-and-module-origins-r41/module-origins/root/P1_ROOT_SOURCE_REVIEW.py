import ast,collections,hashlib,json,time
from pathlib import Path
START=time.monotonic();ROOT=Path(__file__).resolve().parent
P=Path("/tmp/hia-core69-module-interface-diagnostics-r1")
def need(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b,kind=b"blob"):return hashlib.sha1(kind+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key "+k);d[k]=v
 return d
def doc(b):return json.loads(b,object_pairs_hook=unique)
def pin(b):return {"bytes":len(b),"sha256":sha(b),"git_blob":git(b)}
def check(b,p,label):need(all(pin(b)[k]==p[k] for k in ("bytes","sha256","git_blob")),label)
def tree(rows):
 root={}
 for p,r in rows.items():
  d=root;ps=p.split("/")
  for x in ps[:-1]:d=d.setdefault(x,{})
  need(ps[-1] not in d,"duplicate tree path");d[ps[-1]]=(r["mode"],r["git_blob"])
 def build(d):
  rs=[]
  for n,v in d.items():
   mode,oid=("40000",build(v)) if isinstance(v,dict) else v
   rs.append((n+("/" if mode=="40000" else ""),mode,n,oid))
  raw=b"".join(m.encode()+b" "+n.encode()+b"\0"+bytes.fromhex(o) for _,m,n,o in sorted(rs,key=lambda x:x[0].encode()))
  return git(raw,b"tree")
 return build(root)
raw=(P/"FINAL_CANDIDATE.json").read_bytes()
check(raw,{"bytes":4969497,"sha256":"a63a4bab2e6c82399ff8d44d65b047a2791ef86249f0d9766ec68b80183824e1","git_blob":"79001fad72b9ed9d9401e54a45358f191ec1ada2"},"full candidate")
d=doc(raw);rowsraw=(P/"FINAL_SOURCE_ROWS.json").read_bytes();check(rowsraw,d["candidate"]["full_rows"],"whole final rows")
before=doc(Path("/tmp/hia-core69-582306-generation-success-a79e-r1/originals/source-pair-generation/CORE_BEFORE.json").read_bytes())
base={p:{k:r[k] for k in ("bytes","git_blob","mode","sha256")} for p,r in before.items()}
after={r["path"]:{k:r[k] for k in ("bytes","git_blob","mode","sha256")} for r in doc(rowsraw)}
need(len(base)==len(after)==7453 and set(base)==set(after),"whole source path inventory")
need(tree(base)==d["base"]["tree"]=="33398686d46206fbc5cc370a81c83d6d8c8acfc0","original Core69 tree")
need(tree(after)==d["candidate"]["tree"]=="a606becabded947d439e5810221b8aea11cdcfe4","final candidate tree")
need(d["base"]["commit"]==d["candidate"]["sole_parent"]=="69ba20ce81f3145cccdcd785db3cbc18cae9a64c","one exact base")
need(sum(r["bytes"] for r in base.values())==301482624 and sum(r["bytes"] for r in after.values())==301536886,"whole source byte sums")
paths={f["path"] for f in d["files"]};need(len(paths)==14,"14 distinct changed leaves")
need({p for p in base if base[p]!=after[p]}==paths,"only 14 changes")
spans=0;elements=[];summaries=[]
r2=doc((P/"CANDIDATE_R2.json").read_bytes());r3=doc((P/"CANDIDATE_R3.json").read_bytes())
old2={f["path"]:f for f in r2["files"]};old3={f["path"]:f for f in r3["files"]}
prod=0;tests=0;docs=0;preserved_tests=0;guard_details=[]
def test_nodes(s):
 out={}
 def walk(node,prefix=""):
  for n in getattr(node,"body",[]):
   if isinstance(n,ast.ClassDef):walk(n,prefix+n.name+".")
   elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("test_"):out[prefix+n.name]=ast.dump(n,include_attributes=False)
 walk(ast.parse(s));return out
def guards(s,allowed):
 counts=collections.Counter()
 for n in ast.walk(ast.parse(s)):
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in allowed:
   counts[ast.dump(ast.Tuple(elts=n.args,ctx=ast.Load()),include_attributes=False)]+=1
 return counts
for f in d["files"]:
 p=f["path"];b=f["before_utf8"].encode();a=f["after_utf8"].encode()
 check(b,f["before"],"before full "+p);check(a,f["after"],"after full "+p)
 need(base[p]==dict(f["before"],mode=f["mode"]) and after[p]==dict(f["after"],mode=f["mode"]),"exact entire Git leaf row "+p)
 state=b
 for s in f["spans"]:
  check(state,s["stage_before"],"whole stage before "+p)
  o=s["offset"];left=s["before_utf8"].encode();right=s["after_utf8"].encode()
  need(type(o) is int and state[o:o+len(left)]==left,"exact replacement preimage")
  state=state[:o]+right+state[o+len(left):];check(state,s["stage_after"],"whole stage after "+p);spans+=1
 need(state==a,"forward final "+p)
 for s in reversed(f["spans"]):
  o=s["offset"];left=s["before_utf8"].encode();right=s["after_utf8"].encode()
  check(state,s["stage_after"],"inverse whole after");need(state[o:o+len(right)]==right,"inverse postimage")
  state=state[:o]+left+state[o+len(right):];check(state,s["stage_before"],"inverse whole before")
 need(state==b,"inverse original "+p)
 if p.startswith("hepta/"):
  prod+=1;need(a==old2[p]["after_utf8"].encode()==old3[p]["after_utf8"].encode(),"production exactly reviewed and tested R2 "+p)
  if p=="hepta/hia_module_interface.py":
   bg=guards(f["before_utf8"],{"_require"});ag=guards(f["after_utf8"],{"_require","_require_source"})
   need(not (bg-ag),"all old guard condition/message/code AST preserved")
   guard_details.append({"path":p,"old_guard_calls":sum(bg.values()),"all_old_guard_argument_AST_preserved":True})
 elif p.startswith("tests/"):
  tests+=1;need(a==old3[p]["after_utf8"].encode(),"exact additive R3 tests")
  bt=test_nodes(f["before_utf8"]);at=test_nodes(f["after_utf8"]);need(all(at.get(k)==v for k,v in bt.items()),"all old test AST preserved "+p);preserved_tests+=len(bt)
 elif p.startswith("docs/"):docs+=1;need(f["origin"]=="official-author","original derived writer origin")
 else:need(False,"unexpected changed scope")
 elements.append({"path":p,"mode":f["mode"],"type":"blob","sha":f["after"]["git_blob"]})
 summaries.append({"path":p,"before":f["before"],"after":f["after"],"span_count":len(f["spans"])})
need((prod,tests,docs)==(7,3,4) and spans==64,"declared 7+3+4 / 64 exact changes")
packets=[];original_files={}
for name in ("CONTROLS_R1_R2_R3_HANDOFF.json","AUTHOR_ATTEMPTS_HANDOFF.json","FULL_REFRESH_TIMEOUT_HANDOFF.json"):
 b=(P/name).read_bytes();x=doc(b);packets.append({"name":name,**pin(b)})
 for f in x["files"]:
  content=f["utf8"].encode();check(content,f,"full original handoff "+f["path"])
  need(content==(P/f["path"]).read_bytes(),"whole actual retained original "+f["path"])
  original_files[f["path"]]=content
results=[]
for sub,n in (("candidate-controls-r2",79),("candidate-controls-r3",1)):
 q=P/sub;r=doc((q/"REPORT.json").read_bytes());owner=doc((q/"OWNER.json").read_bytes());request=doc((q/"OWNER.json.request.json").read_bytes())
 need(r["status"]=="PASS" and not r["closure_failures"],"actual controls pass "+sub)
 need((r["owner_seconds"],r["cleanup_seconds"],r["outer_seconds"])==(180,3,210) and r["elapsed_seconds"]<210,"original finite budgets")
 need(owner["returncode"]==0 and not owner["timed_out"] and owner["exit_observed_before_deadline"] and owner["cleanup"]["observed_echild"] and owner["cleanup"]["complete"] and not owner["cleanup"]["errors"],"original completed process owner")
 need(owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3 and sha((q/"OWNER.json.request.json").read_bytes())==owner["request_sha256"],"full original request binding")
 need(sha((q/"OWNER.json").read_bytes())==r["owner_return"]["receipt_sha256"],"full original receipt binding")
 for domain in ("candidate","donor","python_base","python_venv"):
  a=(q/(domain+"_BEFORE.json")).read_bytes();b=(q/(domain+"_AFTER.json")).read_bytes()
  need(a==b,"complete raw source/tool bookend "+sub+"/"+domain)
  check(a,r[domain]["before"],"bookend before");check(b,r[domain]["after"],"bookend after")
 test=doc((q/"TEST_REPORT.json").read_bytes());check((q/"TEST_REPORT.json").read_bytes(),r["test_report"],"actual test report")
 need(test==r["tests"] and test["tests_run"]==test["expected"]==n and test["strict31410"] and test["status"]=="PASS" and all(test[k]==[] for k in ("errors","failures","skipped","expected_failures","unexpected_successes")),"actual natural tests "+sub)
 discovery=doc((q/"DISCOVERY.json").read_bytes());events=[doc(v) for v in (q/"TEST_EVENTS.jsonl").read_bytes().splitlines()]
 ids=discovery["ids"];need(len(ids)==len(set(ids))==discovery["count"]==n,"unique discovery")
 for kind in ("started","success","stopped"):need([e["id"] for e in events if e["event"]==kind]==ids,"all exact natural completion events "+kind)
 need(all(e.get("outcome","success")=="success" for e in events),"all actual subtests success")
 results.append({"attempt":sub,"discovered_executed_passed":n,"subtest_events":sum(e["event"]=="subtest" for e in events),"whole_seconds":r["elapsed_seconds"],"whole_bookends":4,"owner_seconds":180,"cleanup_seconds":3,"outer_seconds":210,"no_skips_or_retries":True,"report":pin((q/"REPORT.json").read_bytes())})
q=P/"official-closure-r3";ar=doc((q/"REPORT.json").read_bytes());check((q/"REPORT.json").read_bytes(),d["validation"]["official_authors"]["report"],"exact original author report")
need(ar["status"]=="PASS" and not ar["closure_failures"] and ar["actual_generated_changes"]==sorted(p for p in paths if p.startswith("docs/")),"four actual generated documents")
need(not ar["full_refresh_passed"] and not ar["whole_product_qualified"],"author qualification boundaries")
owner=doc((q/"OWNER.json").read_bytes());need(owner["returncode"]==0 and not owner["timed_out"] and owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3 and owner["cleanup"]["observed_echild"] and not owner["cleanup"]["errors"],"actual author owner")
for domain in ("donor","python_base","python_venv"):
 a=(q/(domain+"_BEFORE.json")).read_bytes();b=(q/(domain+"_AFTER.json")).read_bytes();need(a==b,"whole author immutable domain "+domain)
final=doc((q/"AUTHOR_FINAL.json").read_bytes());need(final["status"]=="PASS" and len(final["records"])==22 and final["finished_ns"]<final["original_deadline_ns"],"22 actual commands under original owner")
author_records=[]
for c in final["records"]:
 need(c["returncode"]==0,"original author command exit")
 for stream in ("stdout","stderr"):check((q/c[stream]["path"]).read_bytes(),c[stream],"full author stream")
 author_records.append({"stage":c["stage"],"mode":c["mode"],"argv":c["argv"],"returncode":c["returncode"],"elapsed_seconds":c["elapsed_seconds"]})
maintenance=[]
for sub in ("official-authors-r1","official-closure-r2"):
 r=doc((P/sub/"REPORT.json").read_bytes());o=doc((P/sub/"OWNER.json").read_bytes())
 need(r["status"]=="FAIL" and o["timed_out"] and not r["closure_failures"],"retained actual maintenance timeout "+sub)
 need(r["actual_generated_changes"]==[],"no output published from failed attempt")
 maintenance.append({"attempt":sub,"status":"TIMEOUT","owner_seconds":r["owner_seconds"],"cleanup_seconds":r["cleanup_seconds"],"whole_seconds":r["elapsed_seconds"],"report":pin((P/sub/"REPORT.json").read_bytes()),"original_Core_CI_deadline_claimed":False})
out={"schema":"hepta.audit.root-module-interface-source-candidate.v1","status":"PASS_SOURCE_CANDIDATE_AND_ORIGINAL_FINITE_GATES","reader_product_executions":0,"reader_subprocesses":0,"source_packet":pin(raw),"full_rows":pin(rowsraw),"parent":d["candidate"]["sole_parent"],"tree":tree(after),"files":7453,"bytes":301536886,"changed":summaries,"unchanged_source_paths":7439,"forward_and_inverse_spans":64,"seven_production_files_exact_R2_tested_bytes":True,"old_test_methods_AST_preserved":preserved_tests,"guard_checks":guard_details,"actual_test_attempts":results,"one_eighty_test_run_claimed":False,"original_author_commands":author_records,"four_derived_documents_verified":True,"retained_maintenance_failures":maintenance,"full_refresh_qualified":False,"new_head_original_CI_qualified":False,"whole_product_qualified":False,"fixed_Core69_Runtime775_pair_changed":False,"native9":"All native identities remain in unchanged original UTF-8 and are compared with Python exact integers.","reader_seconds":time.monotonic()-START}
(ROOT/"P1_ROOT_SOURCE_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
(ROOT/"P1_TREE_ELEMENTS.json").write_text(json.dumps({"base_tree_sha":d["base"]["tree"],"expected_tree":d["candidate"]["tree"],"parent":d["candidate"]["sole_parent"],"elements":elements},sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"tree":out["tree"],"changed":14,"spans":64,"old_test_methods":preserved_tests,"natural_gates":[79,1],"original_author_commands":22,"reader_seconds":out["reader_seconds"]},sort_keys=True))
