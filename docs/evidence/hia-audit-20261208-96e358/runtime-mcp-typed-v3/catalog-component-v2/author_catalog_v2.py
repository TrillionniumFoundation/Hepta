"""Reconstruct the current catalog component from fixed complete source bodies.

This successor is a data/source construction. It never runs Rust or HIA.
The previous executor was reset before its full packet completion was observed.
"""
from pathlib import Path
import argparse, ast, copy, difflib, hashlib, importlib.util, json, shutil, stat, time

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT / "prior"
FOUR = ROOT / "four-source"
OUTPUT = ROOT / "catalog-component-v2"
CATALOG = "src/mcp/hia_tool_catalog.json"
CONTRACT = "deploy/contracts/hepta-hia-agent-native-v1.json"
SERVER = "src/mcp/server.rs"
CONTROLS = "src/mcp/hia_contract_tests.rs"
BUILDER = "scripts/public_nine_build.py"
REGISTRY = "scripts/hia_native_route_registry.py"
HELPER = "scripts/hia_native_typed_catalog_v3.py"
RELATION = "native/hia_typed_workspace_v3_catalog_relation.json"
OLD_NATIVE = "native/config_validation_span_native_jobs_current_catalog_v2.hepta"
OLD_COMPOSITION = "native/config_validation_span_native_jobs_current_catalog_v2_composition.json"
NEW_NATIVE = "native/config_validation_span_native_jobs_current_catalog_v3.hepta"
NEW_COMPOSITION = "native/config_validation_span_native_jobs_current_catalog_v3_composition.json"
SOURCE_FILES = (CATALOG, CONTRACT, SERVER, CONTROLS)
FLAGS = ("current_product_qualified", "historical_pass_relabelled",
         "whole_runtime_replaced", "old_stack_removal_qualified", "production_activated")

def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()

def identity(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def pin(raw):
    return {**identity(raw),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"mode":"100644"}

def edits(before, after):
    left, right = before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True)
    offsets=[0]
    for line in left: offsets.append(offsets[-1]+len(line.encode()))
    rows=[]
    for tag,a,b,c,d in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes():
        if tag!="equal":
            rows.append({"offset":offsets[a],"prior":"".join(left[a:b]),"current":"".join(right[c:d])})
    return {"prior":pin(before),"current":pin(after),"edits":rows}

def check_files(folder, expected):
    for name,wanted in expected.items():
        path=folder/name
        raw=path.read_bytes()
        actual=pin(raw)
        assert all(actual[k]==v for k,v in wanted.items()),name
        s=path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644,name

def put(name, raw):
    path=OUTPUT/"source"/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as out: out.write(raw)
    path.chmod(0o644)

def native_from_previous(prior, current):
    native=(PRIOR/OLD_NATIVE).read_bytes()
    proof=json.loads((PRIOR/OLD_COMPOSITION).read_bytes())
    before=b"o"+identity(prior)["sha256"].encode()+b'{\n  "ho'
    after=b"o"+identity(current)["sha256"].encode()+b'{\n  "ho'
    assert len(before)==len(after)==72
    text=native.decode()
    for i,row in enumerate(proof["catalog_constant_changes"]):
        old=int.from_bytes(before[8*i:8*(i+1)],"little")
        new=int.from_bytes(after[8*i:8*(i+1)],"little")
        assert row["after"]==old and row["function"]=="f57" and row["address"]==24864+8*i
        oldline=row["new_line"]
        assert text.count(oldline)==1 and oldline.count(str(old))==1
        text=text.replace(oldline,oldline.replace(str(old),str(new),1),1)
    raw=text.encode()
    assert pin(raw)=={"bytes":438628,"sha256":"9e757c053d4c7410576b1ea1e025c9bfaa024c26b7afd4f946b6098aae2603be","git_blob":"00725256959574d32fecda9e80b28ea31e3970ff","mode":"100644"}
    return raw

def main():
    start=time.monotonic()
    check_files(PRIOR,json.loads((ROOT/"recovered-v1/prior-pins.json").read_bytes()))
    check_files(FOUR,json.loads((ROOT/"recovered-v1/four-pins.json").read_bytes()))
    assert not OUTPUT.exists()
    OUTPUT.mkdir()
    previous={name:(PRIOR/name).read_bytes() for name in SOURCE_FILES}
    current={name:(FOUR/name).read_bytes() for name in SOURCE_FILES}
    left=json.loads(previous[CATALOG]);right=json.loads(current[CATALOG])
    paths=[["tools",0,"description"],["tools",5,"description"],
           ["tools",5,"inputSchema","properties","change","oneOf",0,"properties","format","enum"]]
    semantic=[]
    for path in paths:
        old,new=left,right
        for part in path:old,new=old[part],new[part]
        semantic.append({"path":path,"prior":old,"current":new})
    before_builder=(PRIOR/BUILDER).read_bytes()
    before=b"('validation', 'config_validation_span_native_jobs_current_catalog_v2', 'history.v1')"
    after=b"('validation', 'config_validation_span_native_jobs_current_catalog_v3', 'history.v1')"
    assert before_builder.count(before)==1
    builder=before_builder.replace(before,after,1)
    native=native_from_previous(previous[CATALOG],current[CATALOG])
    relation={
        "schema":"hepta.runtime.typed-workspace-v3-catalog-source-relation.v1",
        "prior_source_commit":"767f97a6d224611545b3e0f41c379ad326c5916a",
        "prior_complete_tuple_also_at_public_commit":"73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1",
        "files":{name:edits(previous[name],current[name]) for name in SOURCE_FILES},
        "builder":edits(before_builder,builder),
        "prior_validator":pin((PRIOR/OLD_NATIVE).read_bytes()),
        "prior_composition":pin((PRIOR/OLD_COMPOSITION).read_bytes()),
        "current_validator":pin(native),
        "catalog_semantic_changes":semantic,
        "historical_admission_only":True,**dict.fromkeys(FLAGS,False)}
    relation_raw=encoded(relation)
    original_helper=(ROOT/"recovered-v1/hia_native_typed_catalog_v3.py").read_bytes()
    assert identity(original_helper)=={"bytes":17200,"sha256":"43b22ce18947aa2452ac7f19992f63758f34ad251467b2ca38b84090a3af4710"}
    old_pin=b"RELATION_PIN = {'bytes': 17968, 'sha256': 'e8cac05ad840419c1a79d99205c4e1ea198bb7dc24ceef13c825d247fcdc3fa9'}"
    new_pin=("RELATION_PIN = "+repr(identity(relation_raw))).encode()
    assert original_helper.count(old_pin)==1
    helper=original_helper.replace(old_pin,new_pin,1)
    old_ast=ast.parse(original_helper);new_ast=ast.parse(helper)
    assert [ast.dump(n) for n in old_ast.body if isinstance(n,ast.FunctionDef)]==[ast.dump(n) for n in new_ast.body if isinstance(n,ast.FunctionDef)]
    for name,raw in current.items():put(name,raw)
    for name in (OLD_NATIVE,OLD_COMPOSITION):put(name,(PRIOR/name).read_bytes())
    for name,raw in ((BUILDER,builder),(HELPER,helper),(RELATION,relation_raw),(NEW_NATIVE,native)):put(name,raw)
    namespace={"__name__":"catalog_source_author","__file__":str(OUTPUT/"source"/HELPER)}
    exec(compile(helper,namespace["__file__"],"exec",dont_inherit=True),namespace)
    generated,proof=namespace["derive_current_validator"](OUTPUT/"source")
    assert generated==native
    put(NEW_COMPOSITION,namespace["encoded"](proof))
    old_registry=(PRIOR/REGISTRY).read_text()
    assert old_registry.count("def derive_current_validator(root):")==old_registry.count("def verify_current_validator(root):")==1
    registry=old_registry.replace("def derive_current_validator(root):","def _derive_current_validator_v2(root):",1).replace("def verify_current_validator(root):","def _verify_current_validator_v2(root):",1)
    oldverify=next(n for n in ast.parse(registry).body if isinstance(n,ast.FunctionDef) and n.name=="_verify_current_validator_v2")
    lines=registry.splitlines(keepends=True)
    body="".join(lines[oldverify.lineno-1:oldverify.end_lineno])
    assert body.count("derive_current_validator(root)")==1
    registry=registry.replace(body,body.replace("derive_current_validator(root)","_derive_current_validator_v2(root)",1),1)
    extension='''
TYPED_CATALOG_HELPER = "scripts/hia_native_typed_catalog_v3.py"
TYPED_CATALOG_HELPER_PIN = %s
TYPED_CATALOG_SOURCE_PIN = %s


def _typed_catalog_module(root):
    raw = read(root, TYPED_CATALOG_HELPER)
    require(identity(raw) == TYPED_CATALOG_HELPER_PIN,
            "complete typed catalog helper source differs")
    path = Path(root) / TYPED_CATALOG_HELPER
    namespace = {"__name__": "hia_typed_catalog_v3", "__file__": str(path)}
    exec(compile(raw, str(path), "exec", dont_inherit=True), namespace)
    return namespace


def derive_current_validator(root):
    if identity(read(root, "src/mcp/hia_tool_catalog.json")) == TYPED_CATALOG_SOURCE_PIN:
        return _typed_catalog_module(root)["derive_current_validator"](root)
    return _derive_current_validator_v2(root)


def verify_current_validator(root):
    if identity(read(root, "src/mcp/hia_tool_catalog.json")) == TYPED_CATALOG_SOURCE_PIN:
        return _typed_catalog_module(root)["verify_current_validator"](root)
    return _verify_current_validator_v2(root)


'''%(repr(identity(helper)),repr(identity(current[CATALOG])))
    assert registry.count("def main():")==1
    registry=registry.replace("def main():",extension+"def main():",1)
    olddefs={n.name:ast.dump(n) for n in ast.parse(old_registry).body if isinstance(n,ast.FunctionDef)}
    newdefs={n.name:ast.dump(n) for n in ast.parse(registry).body if isinstance(n,ast.FunctionDef)}
    for name,node in olddefs.items():
        if name not in ("derive_current_validator","verify_current_validator"):
            assert newdefs[name]==node,name
    put(REGISTRY,registry.encode())
    checked=namespace["verify_current_validator"](OUTPUT/"source")
    files={p.relative_to(OUTPUT/"source").as_posix():pin(p.read_bytes()) for p in sorted((OUTPUT/"source").rglob("*")) if p.is_file()}
    (OUTPUT/"MANIFEST.json").write_bytes(encoded({"schema":"root.runtime.typed-catalog-source-component.v2","files":files,"prior_native_and_composition_retained":True,"product_executed":False}))
    result={"schema":"root.runtime.typed-catalog-source-construction.v2","passed":True,"files":len(files),"helper":pin(helper),"relation":pin(relation_raw),"native":pin(native),"composition":pin(namespace["encoded"](proof)),"old_registry_definitions_unchanged":len(olddefs)-2,"old_catalog_helper_functions_unchanged":True,"current_validator":checked,"product_executed":False,"qualification":dict.fromkeys(FLAGS,False),"elapsed_seconds":time.monotonic()-start}
    (OUTPUT/"RESULT.json").write_bytes(encoded(result))
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
