"""Pure-data exact binding and AST/text verification; no project imports."""
import ast,difflib,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent.parent
B=H/"construct"
s=(B/"original/observe_native_construct_export.py").read_text()
wf=(B/"original/authority-entry.yml").read_text()
a=json.loads((H/"normal/ACTUAL_BINDINGS.json").read_bytes())
o=json.loads((H/"normal/original/RESULT.json").read_bytes())
p=json.loads((H/"normal/original/preparation/report.json").read_bytes())
seed=json.loads((H/"normal/original/fresh-preseed/report.json").read_bytes())
c=json.loads((B/"BIND_INPUTS.json").read_bytes())
out=B/"bound"
out.mkdir(mode=0o700,exist_ok=True)
assert not any(out.iterdir())
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def assigns(t):
 return {n.targets[0].id:n for n in ast.parse(t).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
def segment(t,n):
 return "".join(t.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
aa=assigns(s)
v=lambda k:ast.literal_eval(aa[k].value)
assert pin(s.encode())["git_blob"]=="c29614ecd7974224a924f35195175255bf5c0419"
assert a["passed"] and a["same_source_freeze_allowed"]
assert a["source_head"]==o["source_head"]==p["base_commit"]==seed["current_root_derivations"]["hia-cold-process-owner"]["helper_source_head"]
assert a["source_tree"]==o["before_source_tree"]==o["prepared_tree"]
assert a["zero_actual_source_delta"] and a["both_inner_changed_lists_empty"]
assert not o["changed_sources"] and o["changed_source_bytes_preserved"]==0
assert not p["changed_sources"] and not p["changed_development_artifacts"]
assert v("EXPECTED_SEED_SOURCES")==seed["sources"]
assert v("EXPECTED_SEED_CALLS")==tuple(x["label"] for x in seed["invocations"])
assert v("EXPECTED_PRODUCTS")==tuple(sorted(seed["products"]))
assert v("ORIGINAL_ROOT_ROWS")==[{k:x[k] for k in ("name","bytes","sha256")} for x in seed["historical_bootstrap_inputs"]]
assert v("DRIVERS")=={k:x["git_blob"] for k,x in c["drivers"].items()}
assert a["source_count"]==o["native_source_count"]==p["source_count"]==1914
assert a["source_pin_count"]==1916 and a["native_input_count"]==1913
for key,value in dict(ndu_construction_profile="current-base-ndu-v1",reference_vm_profile="current-guarded-word-v1",source_phase_recipe_profile="current-source-length-frame-v1",qualification_factory_profile="current-word-factory-v1").items():
 assert o[key]==p[key]==value
assert o["authority_before"]["bytes"]==115076
cu=c["custody"]
public={
 "normal/actions-original.zip":{**a["artifact"],"parts":tuple(dict(commit=cu["commit"],path=cu["prefix"]+"transport/"+x["path"],**{k:x[k] for k in ("bytes","sha256","git_blob")}) for x in a["parts"])},
 "normal/ARTIFACT_MANIFEST.json":dict(commit=cu["commit"],path=cu["prefix"]+"ARTIFACT_MANIFEST.json",**a["artifact_manifest"])}
values=dict(PREPARED_FROM_TREE=a["source_tree"],PREPARED_FROM_BYTES=a["source_bytes"],ORIGINAL_NORMAL_RUN=a["original_run"],
 ORIGINAL_NORMAL_JOB=a["original_job"],ORIGINAL_NORMAL_RUNNER=o["runner_before"]["head"],ORIGINAL_NORMAL_RUNNER_TREE=o["runner_before"]["tree"],
 ORIGINAL_NORMAL_OBSERVER_PIN={k:o["runner_before"]["files"]["observe_native_prepare.py"][k] for k in ("bytes","sha256","git_blob")},
 NORMAL_ARCHIVE_MEMBER_COUNT=a["members"],NORMAL_ARCHIVE_PART_COUNT=len(a["parts"]),NORMAL_ARCHIVE_EXPANDED_BYTES=a["expanded_bytes"],
 NORMAL_OUTER_PIN=a["normal_outer"],HEAD=a["source_head"],TREE=a["source_tree"],PREPARED_FROM=a["source_head"],COUNT=a["source_files"],
 SOURCE_BYTES=a["source_bytes"],AUTHORITY_SHA256=o["authority_before"]["sha256"],PREPARATION_PIN=a["preparation"],PRESEED_PIN=a["preseed"],
 PUBLIC_INPUTS=public,ROOTS=a["roots"],RUNNER_BRANCH=c["runner_branch"])
new=s
changes=[]
def rep(before,after,count=1,category="scope"):
 global new
 assert before!=after and new.count(before)==count,(category,before[:80],new.count(before))
 changes.append(dict(before=before,after=after,count=count,category=category))
 new=new.replace(before,after)
for key,value in values.items():
 before="\n"+segment(s,aa[key]);after="\n"+key+" = "+repr(value)+"\n"
 if before!=after:rep(before,after,category="actual_input:"+key)
rep('"""Observe unchanged public construction/export on the exact prepared source.\n\nAll native budgets and the original capture_chain_command call block remain.\nPreparation and preseed are retained inputs, not re-executed qualifications.\n"""',
 '"""Observe public construction/export on the exact prepared source.\n\nNative commands, capture_chain_command ownership and budgets remain unchanged.\nTwo authority-count postconditions follow the actual current source inventory.\nPreparation and preseed are retained inputs, not re-executed qualifications.\n"""',category="accurate_description")
rep("current-composition-ndu-v1","current-base-ndu-v1",3,"actual_profile")
rep(" == 1913"," == 1914",6,"actual_authority_count")
rep(" == 1915"," == 1916",1,"actual_preparation_pin_count")
rep(" == 114992"," == 115076",1,"actual_authority_bytes")
for subject in ("original","prep"):
 before="    assert "+subject+"['qualification_factory_profile'] == 'current-word-factory-v1'\n"
 rep(before,before+"    assert "+subject+"['reference_vm_profile'] == 'current-guarded-word-v1'\n",category="actual_profile")
rep("        '--qualification-factory-profile', 'current-word-factory-v1']\n",
 "        '--qualification-factory-profile', 'current-word-factory-v1',\n        '--reference-vm-profile', 'current-guarded-word-v1']\n",category="actual_original_normal_argv")
def block(t):
 start=t.index("    sys.path.insert(0, str(SOURCE))\n")
 return t[start:t.index("\nexcept BaseException:\n    report",start)]
oldblock,newblock=block(s),block(new)
assert len(oldblock.encode())==len(newblock.encode())==2353
assert newblock.count(" == 1914")==2 and newblock.replace(" == 1914"," == 1913")==oldblock
oldpin={k:x for k,x in pin(oldblock.encode()).items() if k!="git_blob"}
newpin={k:x for k,x in pin(newblock.encode()).items() if k!="git_blob"}
assert oldpin==dict(bytes=2353,sha256="6275d5fdf86459d264e846be2afa284f1ac91e82406f804a4a47826258a8e35d")
oldline=segment(s,aa["ORIGINAL_EXECUTION_PIN"])
rep(oldline,oldline+"CURRENT_EXECUTION_PIN = "+repr(newpin)+"\n",category="actual_execution_pin")
rep("    assert pin(own_raw[start:end]) == ORIGINAL_EXECUTION_PIN\n","    assert pin(own_raw[start:end]) == CURRENT_EXECUTION_PIN\n",category="actual_execution_pin")
rep("    report['original_execution_block'] = ORIGINAL_EXECUTION_PIN\n","    report['predecessor_execution_block'] = ORIGINAL_EXECUTION_PIN\n    report['current_execution_block'] = CURRENT_EXECUTION_PIN\n",category="accurate_execution_record")
assert block(new)==newblock
restored=new
for x in reversed(changes):
 assert restored.count(x["after"])==x["count"],(x["category"],restored.count(x["after"]),x["count"])
 restored=restored.replace(x["after"],x["before"])
assert restored==s
compile(new,"observe_native_construct_export.py","exec")
def functions(t):
 return {n.name:segment(t,n) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
fo,fn=functions(s),functions(new)
assert fo.keys()==fn.keys() and len(fo)==19
changed=[k for k in fo if fo[k]!=fn[k]]
assert changed==["read_original_archives"]
oldfinally=s[s.rindex("\nfinally:\n")+1:]
newfinally=new[new.rindex("\nfinally:\n")+1:]
assert oldfinally==newfinally
def commands(t):
 n=next(n for n in ast.walk(ast.parse(t)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="commands" for x in n.targets))
 return segment(t,n)
assert commands(s)==commands(new)
capture="        process = capture_chain_command(argv, OUT, BUILD if label == 'construct' else EXPORT,\n            label, row, save, timeout=limit)\n"
assert s.count(capture)==new.count(capture)==1
for key in ("NORMAL_CHANGED_COUNT","NORMAL_CHANGED_PATHS","EXPECTED_SEED_SOURCES","EXPECTED_SEED_CALLS","EXPECTED_PRODUCTS","ORIGINAL_ROOT_ROWS","DRIVERS","EXPECTED_CALL_LABELS"):
 assert segment(s,aa[key])==segment(new,assigns(new)[key])
for check in ("owner['helper_source_head'] == PREPARED_FROM","prep['base_commit'] == PREPARED_FROM","inner['source_head'] == HEAD"):
 assert check in new
assert values["HEAD"]==values["PREPARED_FROM"]
wc=[("audit/hia-final-common-construct-export-actions-38b4-v1",c["runner_branch"]),
 ("group: hia-final-common-construct-export-actions-38b4-v1","group: "+c["runner_branch"].removeprefix("audit/")),
 ("ref: 27cf72205df9af0c740f13c1f54acc078ee2b0df","ref: "+a["source_head"])]
nw=wf
for before,after in wc:
 assert nw.count(before)==1
 nw=nw.replace(before,after)
rw=nw
for before,after in reversed(wc):
 assert rw.count(after)==1
 rw=rw.replace(after,before)
assert rw==wf
for name,before,after in (("SOURCE.diff",s,new),("SOURCE.reverse.diff",new,s),("WORKFLOW.diff",wf,nw)):
 (B/name).write_text("".join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile="before",tofile="after")))
(B/"REPLACEMENTS.json").write_text(json.dumps(changes,sort_keys=True,indent=2)+"\n")
(B/"BINDINGS.json").write_text(json.dumps(values,sort_keys=True,indent=2)+"\n")
(out/"observe_native_construct_export.py").write_text(new)
(out/"authority-entry.yml").write_text(nw)
R=dict(schema="hepta.audit.current-same-source-construct-bound.v1",status="STATIC_BINDING_REVIEW_PASS",execution_performed=False,project_imports=0,
 source_head=a["source_head"],source_tree=a["source_tree"],source_files=a["source_files"],source_bytes=a["source_bytes"],
 actual_input_slots=len(values),changed_input_slots=sum(x["category"].startswith("actual_input:") for x in changes),
 scope=dict(authority_bytes=115076,native_authority_count=1914,preparation_source_pin_count=1916,native_contract_input_count=1913,native_source_bytes=a["native_source_bytes"],graph_context=c["graph_context"]),
 forward_and_inverse_exact=True,top_level_functions=19,unchanged_functions=[k for k in fo if k not in changed],changed_functions=changed,
 commands_full_bytes_equal=True,capture_chain_command_call_full_bytes_equal=True,
 original_execution=pin(oldblock.encode()),current_execution=pin(newblock.encode()),
 execution_change="Exactly two authority-count postconditions, 1913 -> 1914; commands and ownership/budget logic unchanged.",
 finally_full_bytes_equal=True,finally_pin=pin(oldfinally.encode()),commands_pin=pin(commands(s).encode()),
 preserved_assertions=["helper_source_head == PREPARED_FROM","prep.base_commit == PREPARED_FROM","construct.source_head == HEAD","PREPARED_FROM == HEAD","both inner changed lists empty","actual complete source delta empty"],
 limits=dict(construct_outer_seconds=480,export_outer_seconds=180,native_qualification_seconds=180,native_cleanup_seconds=3,
 inner_outer_observer_seconds=360,normal_host_module_seconds=120,normal_contract_producer_seconds=30,fresh_native_call_seconds=30,
 original_preseed_owner_seconds=600,original_preparation_owner_seconds=600,term_wait_seconds=3,kill_wait_seconds=3),
 current_drivers=c["drivers"],retained_original_seed_sources=16,retained_original_seed_calls=61,retained_products=6,retained_historical_roots=7,
 actual_current_roots=len(a["roots"]),workflow_inverse_exact=True,original_source=pin(s.encode()),bound_source=pin(new.encode()),
 original_workflow=pin(wf.encode()),bound_workflow=pin(nw.encode()),source_head_binding_explicit=True,
 input_archive_custody=cu,original_product_gate_reexecuted=False,whole_cold_qualified=False,installed_fixture_added=False)
(B/"BOUND_REVIEW.json").write_text(json.dumps(R,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:R[k] for k in ("status","source_head","bound_source","bound_workflow","original_execution","current_execution","finally_pin","changed_functions","actual_input_slots","changed_input_slots")},sort_keys=True))
