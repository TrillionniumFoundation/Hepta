"""Normal opt-in author and complete portable Core observation; no native calls."""
from pathlib import Path
import copy, hashlib, importlib.util, json, os, re, sys, time
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
SOURCE=BASE/"render-source"
CANDIDATE=ROOT/"candidate-v2"
OUTPUT=ROOT/"render-observation-001"
SOURCE_HEAD="1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0"
FIXED={
 "candidate-v2/tools/generate_hia_selfhost.py":(96841,"988ad5395fa9bc65e46d7b127afe897dec78a269","6e3c6b5b02b5f22708c381ade8bedca895b4dbdcda1ed96f798106cc4729600b"),
 "candidate-v2/tools/hia_selfhost_private_header_words.py":(2752,"d3e54f0270fc7cc6c53ad94ff1749ffcde6b1581","6cd0821c9b5b92c16eaf07ee8b5dfcb1a41136fb14f906a9b4ee2a95983e0f11"),
 "ORIGINAL_SOURCE.py.txt":(111838,"2262c014646b20267206418d4835a09c8c0da197","6e9a9813269872cf616268930c7501de70caf08f82e13cb85f03f6c24e8b0745"),
 "CANDIDATE_SOURCE.py.txt":(113722,"864dbd9a7c2a477b1e577af9ff16e6fa8f3a0c67","9d101db0ef3521af54126d2938bd9cffa19f55615ff93f754ff03f02685cdc95"),
 "ORIGINAL_HIA.hepta":(477114,"939ff2b759465793faab3d48725ef51a84fb9028","07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f"),
}
def pin(raw):
    return {"bytes":len(raw),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"sha256":hashlib.sha256(raw).hexdigest()}
def snapshot(path):
    st=path.lstat()
    assert path.is_file() and not path.is_symlink(),str(path)
    return {"pin":pin(path.read_bytes()),"physical":{k:getattr(st,k) for k in ("st_dev","st_ino","st_nlink","st_size","st_mode","st_mtime_ns","st_ctime_ns")}}
def shape(document):
    rows=[]
    for f in document["functions"]:
        values=list(f["params"]); edges=[]
        for b in f["blocks"]:
            values.extend(b["params"])
            for op in b["ops"]: values.extend(op["out"])
            term=b["term"]
            edges.extend([term] if term["op"]=="jump" else [term["then"],term["else"]] if term["op"]=="branch" else [])
        regs=[int(v["name"][1:]) for v in values if re.fullmatch(r"v[0-9]+",v["name"])]
        ops=sum(len(b["ops"]) for b in f["blocks"])
        rows.append({"name":f["name"],"blocks":len(f["blocks"]),"ops":ops,"ops_and_terms":ops+len(f["blocks"]),
            "highest_numeric_ssa":max(regs,default=-1),"maximum_edge_arguments":max((len(e["args"]) for e in edges),default=0),
            "calls":sum(op["op"]=="call" for b in f["blocks"] for op in b["ops"])})
    return {"functions":len(rows),"blocks":sum(r["blocks"] for r in rows),"ops":sum(r["ops"] for r in rows),
        "ops_and_terms":sum(r["ops_and_terms"] for r in rows),"highest_numeric_ssa":max(r["highest_numeric_ssa"] for r in rows),
        "maximum_edge_arguments":max(r["maximum_edge_arguments"] for r in rows),"rows":rows}
def save(name,raw):
    fd=os.open(OUTPUT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream: stream.write(raw)
    return pin(raw)
def main():
    begin=time.monotonic_ns()
    OUTPUT.mkdir(mode=0o700)
    metadata=BASE/"RENDER_DEPENDENCIES.json"
    raw=metadata.read_bytes()
    assert pin(raw)=={"bytes":14744,"git_blob":"a443485bb8c2deb29c5c90809efc7b6c0fbbd16a","sha256":"8f0ae75ae018c8a61925070cd005ddbcc20c7d22b9b151218d6635377f834594"}
    expected=json.loads(raw)
    assert expected["source_head"]==SOURCE_HEAD and len(expected["files"])==78
    paths=[SOURCE/x["path"] for x in expected["files"]]+[ROOT/x for x in FIXED]+[metadata,Path(__file__).resolve()]
    before={str(p.relative_to(BASE)):snapshot(p) for p in paths}
    for x in expected["files"]:
        assert before[str((SOURCE/x["path"]).relative_to(BASE))]["pin"]=={k:x[k] for k in ("bytes","git_blob","sha256")}
    for name,values in FIXED.items():
        assert before[str((ROOT/name).relative_to(BASE))]["pin"]==dict(zip(("bytes","git_blob","sha256"),values))
    assert not any(k.startswith("HEPTA_HIA_") for k in os.environ)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(SOURCE))
    events=[]
    def prohibit_process(event,args):
        if event in {"subprocess.Popen","os.system","os.exec","os.posix_spawn"}:
            events.append(event)
            raise RuntimeError("source-only observation forbids process execution")
    sys.addaudithook(prohibit_process)
    result={"schema":"hepta.private-header-word-normal-render.v1","passed":False,
        "scope":"normal author, complete portable Core validation and fixed native source capacity only",
        "source_head":SOURCE_HEAD,"native_calls":0,"vm_calls":0,"external_assembler_calls":0,
        "budget_equivalence_claimed":False,"performance_claimed":False,"default_private_header_words":False,
        "original_127_function_module_contract_reused":False}
    original_error=None
    try:
        from hepta.hia_program import verify_program
        from hepta.hia_agent_assembly import assemble_program
        from hepta import hia_default_native_pin,hia_native_helpers
        from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
        assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
        assert (MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS)==(128,1536,8192)
        spec=importlib.util.spec_from_file_location("private_header_candidate_author",CANDIDATE/"tools/generate_hia_selfhost.py")
        author=importlib.util.module_from_spec(spec); spec.loader.exec_module(author)
        assert author.source_program().encode()==(ROOT/"ORIGINAL_SOURCE.py.txt").read_bytes()
        assert author.source_program(private_header_words=True).encode()==(ROOT/"CANDIDATE_SOURCE.py.txt").read_bytes()
        products={}; documents=[]; names=[]
        for name,enabled in (("original",False),("candidate",True)):
            doc,identifiers=author.document(private_header_words=enabled)
            checked=verify_program(doc)
            hia=author.render_assembly(doc).encode()
            assert assemble_program(hia).canonical_bytes==checked.canonical_bytes
            author_json=(json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode()
            for suffix,raw in (("hepta",hia),("author.core.json",author_json),("canonical.core.json",checked.canonical_bytes)):
                products[name+"."+suffix]=save(name+"."+suffix,raw)
            products[name+".names.json"]=save(name+".names.json",(json.dumps(identifiers,indent=2,sort_keys=True)+"\n").encode())
            if not enabled: assert hia==(ROOT/"ORIGINAL_HIA.hepta").read_bytes()
            documents.append(doc); names.append(identifiers)
        assert len(names[0])==127 and len(names[1])==128
        assert all(names[1][k]==v for k,v in names[0].items())
        added=names[1]["private_header_word32"]; generic=names[0]["state_get32"]
        inverse=copy.deepcopy(documents[1])
        assert inverse["functions"][-1]["name"]==added
        inverse["functions"].pop()
        redirects=[]; retained=[]
        for f in inverse["functions"]:
            for b in f["blocks"]:
                for i,op in enumerate(b["ops"]):
                    if op["op"]=="call" and op["attrs"].get("function")==added:
                        redirects.append({"function":f["name"],"block":b["id"],"op_index":i})
                        op["attrs"]["function"]=generic
                    elif op["op"]=="call" and op["attrs"].get("function")==generic:
                        retained.append({"function":f["name"],"block":b["id"],"op_index":i})
        assert len(redirects)==179 and len(retained)==8
        assert inverse==documents[0]
        inverse_raw=verify_program(inverse).canonical_bytes
        assert inverse_raw==(OUTPUT/"original.canonical.core.json").read_bytes()
        products["candidate.inverse.canonical.core.json"]=save("candidate.inverse.canonical.core.json",inverse_raw)
        changed=[f["name"] for f,g in zip(documents[0]["functions"],documents[1]["functions"][:127],strict=True) if f!=g]
        shapes={name:shape(doc) for name,doc in zip(("original","candidate"),documents,strict=True)}
        assert (shapes["original"]["functions"],shapes["original"]["blocks"],shapes["original"]["ops"])==(127,1526,8183)
        for metrics in shapes.values():
            # instruction() counts nonterminal operations. parse_block() handles
            # return/trap/jump/branch after its instruction loop.
            assert metrics["functions"]<=MAX_FUNCTIONS and metrics["blocks"]<=MAX_BLOCKS and metrics["ops"]<=MAX_INSTRUCTIONS
            assert metrics["maximum_edge_arguments"]<=16
        result.update({"passed":True,"default_complete_source_unchanged":True,"original_hia_full_bytes_reproduced":True,
            "complete_portable_core_roundtrip":True,"core_inverse_full_bytes_equal":True,
            "redirected_calls":redirects,"retained_dynamic_names_calls":retained,
            "changed_existing_core_functions":changed,"unchanged_existing_core_functions":127-len(changed),
            "added_helper":added,"native_fixed_source_limits":{"functions":128,"blocks":1536,"ordinary_operations":8192},
            "products":products,"shapes":shapes})
    except BaseException as exc:
        original_error=exc; result["error"]=type(exc).__name__+": "+str(exc)
    finally:
        try:
            after={str(p.relative_to(BASE)):snapshot(p) for p in paths}
            project_files=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values())
                if getattr(m,"__file__",None) and (str(Path(m.__file__).resolve()).startswith(str(SOURCE)+"/")
                or str(Path(m.__file__).resolve()).startswith(str(CANDIDATE)+"/"))})
            allowed={str(SOURCE/x["path"]) for x in expected["files"]}|{
                str(CANDIDATE/"tools/generate_hia_selfhost.py"),str(CANDIDATE/"tools/hia_selfhost_private_header_words.py")}
            result.update({"observed_project_python":project_files,"unexpected_project_python":sorted(set(project_files)-allowed),
                "source_before":before,"source_after":after,"all_explicit_source_physical_and_bytes_unchanged":before==after,
                "forbidden_process_events":events,"python_version":sys.version,"elapsed_ns":time.monotonic_ns()-begin})
            if before!=after or events or result["unexpected_project_python"]:
                result["passed"]=False; result["custody_error"]="source mutation, process event or unbound Python source"
        except BaseException as exc:
            result["passed"]=False; result["final_readback_error"]=type(exc).__name__+": "+str(exc)
            if original_error is None: original_error=exc
        save("RESULT.json",(json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
        print(json.dumps({k:v for k,v in result.items() if k not in ("source_before","source_after","observed_project_python",
            "redirected_calls","retained_dynamic_names_calls","shapes")},sort_keys=True))
    if original_error is not None: raise original_error
    assert result["passed"]
if __name__=="__main__": main()
