"""Pure-data draft; no project imports or product execution."""
import ast,difflib,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent.parent
B=H/"cold"
s=(B/"original/observe_native_cold_post.py").read_text()
wf=(B/"original/authority-entry.yml").read_text()
a=json.loads((H/"normal/ACTUAL_BINDINGS.json").read_bytes())
o=json.loads((H/"normal/original/RESULT.json").read_bytes())
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
assert pin(s.encode())["git_blob"]=="3959cf39a03a0539d031ef8bc41ea45f842f5f24"
def seg(t,n):return "".join(t.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
def assignments(t):return {n.targets[0].id:n for n in ast.parse(t).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
aa=assignments(s)
new=s;changes=[]
def rep(x,y,n=1,kind="actual_scope"):
 global new
 assert x!=y and new.count(x)==n,(kind,x[:100],new.count(x),n)
 changes.append(dict(before=x,after=y,count=n,kind=kind));new=new.replace(x,y)
values=dict(HEAD=a["source_head"],TREE=a["source_tree"],COUNT=a["source_files"],SOURCE_BYTES=a["source_bytes"],
 AUTHORITY_SHA256=o["authority_before"]["sha256"],RUNNER_BRANCH="audit/hia-current-base-final-full-cold-post-38b4-v1",
 ORIGINAL_RUN=None,ORIGINAL_JOB=None,ORIGINAL_RUNNER=None,ARTIFACT_ID=None,ARTIFACT_PIN=None,ARCHIVE_MEMBERS=None,
 ARCHIVE_BYTES=None,CUSTODY_COMMIT=None,CUSTODY_PREFIX=None,MANIFEST_PIN=None,ORIGINAL_PINS=None,ORIGINAL_SUPPLIER=None,
 NATIVE_SOURCE_BYTES=a["native_source_bytes"])
for k,v in values.items():
 x="\n"+seg(s,aa[k]);y="\n"+k+" = "+repr(v)+"\n"
 if x!=y:rep(x,y,kind="input:"+k)
rep("current-composition-ndu-v1","current-base-ndu-v1")
rep("    assert preparation['qualification_factory_profile'] == 'current-word-factory-v1'\n",
 "    assert preparation['qualification_factory_profile'] == 'current-word-factory-v1'\n    assert preparation['reference_vm_profile'] == 'current-guarded-word-v1'\n")
for x,y,n in [(" == 1913"," == 1914",4),(" == 1915"," == 1916",1),(" == 114992"," == 115076",1),(" == 4751"," == 4955",1),(" == 48\n"," == 50\n",1),("native_paths=1913","native_paths=1914",1),("installed_images=48","installed_images=50",1)]:rep(x,y,n)
back=new
for x in reversed(changes):
 assert back.count(x["after"])==x["count"],x["kind"]
 back=back.replace(x["after"],x["before"])
assert back==s
compile(new,"observe_native_cold_post.py","exec")
def functions(t):return {n.name:seg(t,n) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
fo,fn=functions(s),functions(new);assert fo.keys()==fn.keys()
changed=[k for k in fo if fo[k]!=fn[k]];assert changed==["admit_original_inputs"]
def execution(t):
 begin=t.index("    sys.path.insert(0, str(SOURCE))\n")
 return t[begin:t.index("\nexcept BaseException:\n    report",begin)]
oldblock,newblock=execution(s),execution(new)
assert newblock.count(" == 1914")==1 and newblock.replace(" == 1914"," == 1913")==oldblock
def tail(t):return t[t.index("\nexcept BaseException:\n    report",t.index("    sys.path.insert(0, str(SOURCE))\n")):]
assert tail(s)==tail(new)
for key in ("CHAIN_PIN","CHAIN_MAIN_PIN","EXPECTED_PHASES","EXPECTED_NODES","AGGREGATE_OBSERVER_SECONDS","STAGES"):assert seg(s,aa[key])==seg(new,assignments(new)[key])
assert sum(x is None for x in values.values())==12
wc=[("audit/hia-final-common-full-cold-post-actions-38b4-v1",values["RUNNER_BRANCH"]),
 ("group: hia-final-common-full-cold-post-actions-38b4-v1","group: "+values["RUNNER_BRANCH"].removeprefix("audit/")),
 ("ref: 27cf72205df9af0c740f13c1f54acc078ee2b0df","ref: "+a["source_head"])]
nw=wf
for x,y in wc:
 assert nw.count(x)==1,(x,nw.count(x))
 nw=nw.replace(x,y)
rw=nw
for x,y in reversed(wc):rw=rw.replace(y,x)
assert rw==wf
D=B/"unbound";D.mkdir(mode=0o700)
(D/"observe_native_cold_post.py").write_text(new)
(D/"authority-entry.yml").write_text(nw)
for name,x,y in [("SOURCE.diff",s,new),("SOURCE.reverse.diff",new,s),("WORKFLOW.diff",wf,nw)]:(B/name).write_text("".join(difflib.unified_diff(x.splitlines(keepends=True),y.splitlines(keepends=True),fromfile="original",tofile="unbound")))
(B/"REPLACEMENTS.json").write_text(json.dumps(changes,sort_keys=True,indent=2)+"\n")
R=dict(schema="hepta.audit.current-cold-post-unbound.v1",status="STATIC_ONLY_ACTUAL_CONSTRUCT_INPUTS_UNBOUND",
 product_executions=0,project_imports=0,original=pin(s.encode()),draft=pin(new.encode()),workflow=pin(nw.encode()),
 actual_source_head=a["source_head"],actual_source_tree=a["source_tree"],unbound_actual_construct_slots=[k for k,v in values.items() if v is None],
 top_level_functions=len(fo),changed_functions=changed,unchanged_functions=[k for k in fo if k not in changed],
 full_forward_inverse_exact=True,original_execution=pin(oldblock.encode()),draft_execution=pin(newblock.encode()),
 execution_change="Only the final source-count assertion follows 1914; command, capture ownership and all six budgets unchanged.",
 full_exception_finally_tail_equal=True,tail=pin(tail(s).encode()),chain_pin_and_main_and_stages_unchanged=True,
 source_scope=dict(authority_bytes=115076,native_paths=1914,preparation_source_pins=1916,construct_nodes=4955,installed_images=50,native_source_bytes=a["native_source_bytes"]),
 expected_phases=60,expected_phase_nodes=479890,aggregate_seconds=5400,original_native_seconds=180,original_native_cleanup_seconds=3,
 whole_cold_qualified=False,extra_installed_fixture_added=False,
 actual_construct_binding_rule="Bind only after complete original construct/export readback; never copy prior run pins or qualification.")
(B/"UNBOUND_REVIEW.json").write_text(json.dumps(R,sort_keys=True,indent=2)+"\n")
print(json.dumps(R,sort_keys=True))
