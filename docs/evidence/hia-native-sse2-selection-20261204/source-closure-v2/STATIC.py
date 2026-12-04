"""Static exact-delta validation for the second selector source candidate."""
from pathlib import Path
from hashlib import sha256, sha1
import ast, ctypes, difflib, json, re, resource, sys, textwrap, time
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
resource.setrlimit(resource.RLIMIT_AS,(512 << 20,512 << 20))
resource.setrlimit(resource.RLIMIT_CPU,(30,30))
sys.path.insert(0,str(ROOT))
start=time.monotonic_ns()
events=[]
def reject(event,args):
    if event in {"subprocess.Popen","os.system","os.exec","os.posix_spawn","os.fork",
                 "ctypes.dlopen","socket.connect","socket.getaddrinfo"}:
        events.append(event);raise RuntimeError("static closure check forbids target/child/network")
sys.addaudithook(reject)
def pin(path):
    b=path.read_bytes()
    return {"path":str(path.relative_to(ROOT)),"bytes":len(b),"sha256":sha256(b).hexdigest(),
            "git_blob":sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
m=json.loads((ROOT/"docs/evidence/hia-native-sse2-selection-20261204/SOURCE-PINS.json").read_bytes())
p=json.loads((ROOT/"docs/evidence/hia-native-sse2-selection-20261204/IDENTITY-AUTHORING-PROFILE.json").read_bytes())
before=[pin(ROOT/x["path"]) for x in m["files"]]
assert len(before)==len(m["files"])==28 and len({x["path"] for x in before})==28
for a,b in zip(before,m["files"],strict=True):
    assert a=={k:b[k] for k in a},a["path"]
assert m["current_candidate_ci_registration"]["expected_tests"]==26
assert m["first_candidate_ci"]["result"]["tests"]==23
assert m["original_final_local_episode"]["status"]=="UNKNOWN"
assert len(p["native_source_delta"])==13 and len({x["path"] for x in p["native_source_delta"]})==13
assert p["candidate_parent_commit"]=="5c093756fd7a58daa368824e480ba89fe2356101"
for row in p["native_source_delta"]:
    actual=pin(ROOT/row["path"])
    assert all(actual[k]==row[k] for k in ("bytes","sha256","git_blob"))
w=(ROOT/".github/workflows/hia-sse2-native-source-authoring.yml").read_text()
blocks=[]
rows=w.splitlines()
i=0
while i<len(rows):
    if rows[i].strip()=="python -I -B - <<'PY'":
        j=i+1
        while rows[j].strip()!="PY":j+=1
        code=textwrap.dedent("\n".join(rows[i+1:j]))+"\n";blocks.append(code);ast.parse(code);i=j
    i+=1
assert len(blocks)==4
prep=next(x for x in blocks if "native_patch =" in x)
tree=ast.parse(prep)
assign={n.targets[0].id:n.value for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
patch=ast.literal_eval(assign["native_patch"]);old=ast.literal_eval(assign["original_inputs"])
assert patch=={r["path"]:{k:r[k] for k in ("bytes","sha256")} for r in p["native_source_delta"]}
assert old=={r["path"]:r["old_sha256"] for r in p["native_source_delta"]}
assert "len(profile['native_source_delta']) == len(native_patch) == 13" in prep
assert "['/usr/bin/git', 'cat-file', 'commit', 'HEAD']" in prep
assert "candidate_parents == [profile['candidate_parent_commit']]" in prep
assert "assert expected == after, 'native contract metadata or original acceptance changed'" in prep
assert "native_contract_timeout_seconds" in json.dumps(p) and p["fixed_original_construction"]["native_contract_timeout_seconds"]==30
assert p["fixed_original_construction"]["preseed_calls"]==53 and p["fixed_original_construction"]["preseed_sources"]==14
assert p["fixed_original_construction"]["whole_cold_work_seconds"]==180 and p["fixed_original_construction"]["whole_cold_cleanup_seconds"]==3
assert "timeout-minutes: 20" in w
h=ast.parse((ROOT/"tools/check_hia_native_simd_selector_source.py").read_bytes())
counts={n.targets[0].id:ast.literal_eval(n.value) for n in h.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="EXPECTED_TESTS"}
assert counts=={"EXPECTED_TESTS":26}
tests=ast.parse((ROOT/"tests/test_hia_native_simd_selector.py").read_bytes())
assert sum(isinstance(x,ast.FunctionDef) and x.name.startswith("test_") for x in ast.walk(tests))==26
policy=(ROOT/"examples/hia_bootstrap/source_core_edit_link.hepta").read_text()
start_at=policy.index("fn pin_0(");end_at=policy.index("\nfn ",start_at+1);block=policy[start_at:end_at]
for name in ("v28","v34","v41","v48","v79","v85","v92","v99"):
    block,n=re.subn(r"("+name+r':u64 = const\(\) \{"value":)\d+(\})',lambda m:m[1]+"0"+m[2],block)
    assert n==1
assert sha256((policy[:start_at]+block+policy[end_at:]).encode()).hexdigest()=="f9a8565b240e9afd9bad55cdf952893d4a6372fc5c506a4f0972786a2594d830"
from hepta.hia_agent_assembly import assemble_program
limits=[]
for path in ("examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta","examples/hia_bootstrap/source_core_edit_link.hepta"):
    functions=assemble_program((ROOT/path).read_bytes()).as_dict()["functions"]
    row={"path":path,"functions":len(functions),"blocks":sum(len(f["blocks"]) for f in functions),
         "instructions":sum(len(b["ops"]) for f in functions for b in f["blocks"])}
    assert row["functions"]<=128 and row["blocks"]<=1536 and row["instructions"]<=8192
    limits.append(row)
after=[pin(ROOT/x["path"]) for x in m["files"]];assert before==after and not events
end=time.monotonic_ns()
report={"schema":"hepta.hia.selector-source-closure-static.v1","source_files":28,"native_inputs":13,"registered_controls":26,
        "workflow_python_blocks_parsed":len(blocks),"limits":limits,"sources_before":before,"sources_after":after,
        "all_source_pins_equal":True,"start_ns":start,"end_ns":end,"wall_ns":end-start,"blocked_operations":events,
        "target_native_calls":0,"provider_calls":0,"whole_qualified":False,"complete_economic_cost":None}
with (OUT/"STATIC.json").open("x") as f:f.write(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:v for k,v in report.items() if k not in ("sources_before","sources_after")}))
