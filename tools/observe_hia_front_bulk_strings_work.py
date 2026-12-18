"""Retain the original 19-case, 76-call, 180+3 second comparison loop.

Only the explicit producer admission and parent/current product identities are
adapted to the separately built canonical-word-copy profile. The complete prior
observer is inverted byte-for-byte; every original target case, argv, limit,
output comparison, alternating order and terminal source check is retained.
"""
from __future__ import annotations
import argparse,ast,copy,hashlib,json,os,resource,subprocess,types
from pathlib import Path
from tools import observe_hia_current_front_inline_work as original
from tools.qualify_hia_front_bulk_strings_native import admit
ROOT=Path(__file__).resolve().parents[1]
RETAINED="tools/observe_hia_current_front_inline_work.py"
RETAINED_PIN=(15993,"8d2c1aff6b27710657fb0c5abf47fb69d094b802a3491b30b06434e8941f2661")

def derive(raw):
    assert (len(raw),hashlib.sha256(raw).hexdigest())==RETAINED_PIN
    text=raw.decode()
    node=next(x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef) and x.name=="observe")
    before=ast.get_source_segment(text,node)
    begin=before.index("        captures.tree(construction)\n")
    end=before.index("        cases = source_bytes(",begin)
    old=before[begin:end]
    fstart=old.index("        def source_bytes(")
    fend=old.index("        for name, wanted in plan[",fstart)
    source_function=old[fstart:fend]
    replacement="""        captures.read(ROOT / "tools/observe_hia_front_bulk_strings_work.py")
        captures.read(ROOT / "tools/qualify_hia_front_bulk_strings_native.py")
        built, plan, _, _ = admit(construction, captures)
        built_raw = captures.read(construction / "CONSTRUCTION.json")
""" + source_function + """        selected_products = {"original": "parent-assembly.elf", "current": "current-assembly.elf"}
        IMAGES = {variant: tuple(built["products"][name][key] for key in ("bytes", "sha256"))
                  for variant, name in selected_products.items()}
        images = {variant: construction / "products" / name for variant, name in selected_products.items()}
        for variant, path in images.items():
            require(pair(captures.read(path)) == IMAGES[variant], "complete comparison image differs")
"""
    after=before[:begin]+replacement+before[end:]
    old_schema='"hepta.hia.current-frontend-work-observation.v1"'
    new_schema='"hepta.hia.canonical-word-copy-work-observation.v1"'
    assert after.count(old_schema)==1;after=after.replace(old_schema,new_schema,1)
    inverse=after.replace(new_schema,old_schema,1)
    assert inverse.count(replacement)==1
    inverse=inverse.replace(replacement,old,1)
    assert inverse==before
    retained_loop=next(x for x in node.body if isinstance(x,ast.Try)).body
    loops=[x for x in retained_loop if isinstance(x,ast.For) and isinstance(x.target,ast.Name) and x.target.id=="round_index"]
    current_node=ast.parse(after).body[0]
    current_loop=[x for x in next(x for x in current_node.body if isinstance(x,ast.Try)).body
                  if isinstance(x,ast.For) and isinstance(x.target,ast.Name) and x.target.id=="round_index"]
    assert len(loops)==len(current_loop)==1
    assert ast.dump(loops[0],include_attributes=False)==ast.dump(current_loop[0],include_attributes=False)
    return after,{"whole_original_function_inverse":True,"original_76_call_loop_ast_unchanged":True,
                  "retained_bytes":len(raw),"retained_sha256":hashlib.sha256(raw).hexdigest(),
                  "derived_function_sha256":hashlib.sha256(after.encode()).hexdigest(),
                  "work_seconds":180,"cleanup_seconds":3,"original_cases":19,"native_calls":76,"rounds":2}

def observe(source,construction,output,expected_head):
    source=Path(source).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(source),*args]).decode().strip()
    assert source==ROOT and git("rev-parse","HEAD")==expected_head
    assert git("status","--porcelain=v1","--untracked-files=all")==""
    raw=(ROOT/RETAINED).read_bytes()
    derived,proof=derive(raw)
    namespace=dict(vars(original));namespace.update(ROOT=ROOT,admit=admit,HEAD=expected_head,
        TREE=git("rev-parse","HEAD^{tree}"),__file__=str(Path(__file__)))
    exec(compile(derived,str(Path(__file__)),"exec"),namespace)
    result=namespace["observe"](source,Path(construction),Path(output))
    # The comparison itself held complete actual sources/products throughout.
    assert (ROOT/RETAINED).read_bytes()==raw
    (Path(output)/"SOURCE_INVERSE.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--construction",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);p.add_argument("--expected-head",required=True)
    a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    r=observe(a.source,a.construction,a.output,a.expected_head)
    print(json.dumps({k:r[k] for k in ("passed","cases","native_calls","elapsed_ns","pre_entry_elapsed_ns","totals","echild","whole_cold_qualified","whole_delivery_qualified")},sort_keys=True),flush=True)

