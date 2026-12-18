"""Complete canonical frontend with direct checked plain-ASCII scalar paths.

Only decode_string and string_token change from the complete word-copy
predecessor. A checked source byte selects quote termination or the original
plain ASCII domain. Decoder stores preserve the complete original checked
output-then-cursor order; no source bound substitutes for the output bound.
All other bytes run the complete original loop, preserving Unicode, malformed
UTF-8, escape errors and partial writes. The original 32-bit decoded index
normalization is explicit. Whole-assembly disjoint source/output/arena bounds
and all original compilation capacities remain unchanged.
"""
from __future__ import annotations
import ast
import copy
import json
from pathlib import Path
from tools import hia_front_bulk_strings as parent

ROOT = Path(__file__).resolve().parents[1]
PARENT = parent.OUTPUT
PARENT_PIN = (124373, "da00cfd92c4307ef518f267be2eb37d3cc38b490418fadd01815d3f3edf9e28c")
OUTPUT = "examples/hia_bootstrap/seed_front_ascii_scalar/json_canonical.hepta"
PROFILE = "checked-canonical-ascii-scalar-v1"
require, pin = parent.require, parent.pin



def changed_nodes():
    before = parent.changed_nodes()
    after = copy.deepcopy(before)
    nodes = {node.name: node for node in after}
    original = {node.name: node for node in before}
    for name in ("decode_string", "string_token"):
        node = nodes[name]
        loops = [item for item in node.body if isinstance(item, ast.While)]
        require(len(loops) == 1 and ast.unparse(loops[0].test) == "going" and not loops[0].orelse,
                "complete original scanner loop differs")
        loop = loops[0]
        fallback = copy.deepcopy(loop.body)
        prefix = ast.parse("""copied = 0
if index < length(s):
    ch = byte(s, index)
    if ch == 34:
        index = (index + 1) & 4294967295
        going = False
        copied = 1
    elif ch >= 32 and ch < 128 and ch != 92:
        pass
""").body
        selected = prefix[1].body[-1].orelse[0]
        require(isinstance(selected, ast.If) and len(selected.body) == 1
                and isinstance(selected.body[0], ast.Pass), "plain ASCII scalar arm differs")
        if name == "decode_string":
            arm = """position = get(w, 72)
store(o, position, ch)
put(w, 72, position + 1)
index = (index + 1) & 4294967295
copied = 1
"""
        else:
            arm = """hash = (hash ^ ch) * 1099511628211
index = (index + 1) & 4294967295
copied = 1
"""
        selected.body = ast.parse(arm).body
        guard = ast.If(test=ast.Compare(left=ast.Name(id="copied",ctx=ast.Load()),
            ops=[ast.Eq()],comparators=[ast.Constant(0)]), body=fallback, orelse=[])
        loop.body = prefix + [guard]
    restored = copy.deepcopy(after)
    for node in restored:
        if node.name in ("decode_string", "string_token"):
            loop = next(x for x in node.body if isinstance(x, ast.While))
            loop.body = copy.deepcopy(loop.body[-1].body)
    require(ast.dump(ast.Module(body=restored,type_ignores=[]),include_attributes=False)
            == ast.dump(ast.Module(body=before,type_ignores=[]),include_attributes=False),
            "whole predecessor author inverse differs")
    for name in nodes:
        if name not in ("decode_string", "string_token"):
            require(ast.dump(nodes[name],include_attributes=False)==ast.dump(original[name],include_attributes=False),
                    "unrelated complete author function differs")
    return ast.fix_missing_locations(ast.Module(body=after,type_ignores=[])).body


def parent_document(root=ROOT):
    raw = (Path(root)/PARENT).read_bytes()
    require((len(raw),parent.sha256(raw).hexdigest())==PARENT_PIN,"complete predecessor source differs")
    checked = json.loads(parent.assemble_program(raw).canonical_bytes)
    require(checked == parent.compose(root), "whole predecessor author did not reproduce its source")
    return checked

def restore_private_names(old, new):
    require(len(old["blocks"])==len(new["blocks"]),"unrelated complete block count differs")
    mapping={}
    for a,b in zip(old["blocks"],new["blocks"],strict=True):
        require(len(a["ops"])==len(b["ops"]),"unrelated complete operation count differs")
        for x,y in zip(a["ops"],b["ops"],strict=True):
            require(len(x["out"])==len(y["out"]),"unrelated SSA output count differs")
            for left,right in zip(x["out"],y["out"],strict=True):
                if right["name"].startswith("frontend_inline_read_offset_"):
                    require(left["name"].startswith("frontend_inline_read_offset_")
                            and left["type"]==right["type"]=="usize" and x["op"]==y["op"]=="int.cast",
                            "retained private checked-read definition differs")
                    mapping[right["name"]]=left["name"]
    def rename(value):
        if isinstance(value,str):return mapping.get(value,value)
        if isinstance(value,list):return [rename(x) for x in value]
        if isinstance(value,dict):return {k:rename(v) for k,v in value.items()}
        return value
    result=rename(new)
    require(result==old,"complete unrelated function differs")
    return result

def compose(root=ROOT):
    old=parent_document(root)
    new=parent.prior_transforms(parent.compile_nodes(changed_nodes()))
    require(len(old["functions"])==len(new["functions"])==22,"complete function domain differs")
    for index,(a,b) in enumerate(zip(old["functions"],new["functions"],strict=True)):
        if index not in (10,15):new["functions"][index]=restore_private_names(a,b)
    require([i for i,(a,b) in enumerate(zip(old["functions"],new["functions"],strict=True)) if a!=b]==[10,15],
            "only decoder/scanner functions may change")
    for index in (10,15):
        require(all(old["functions"][index][key]==new["functions"][index][key]
                    for key in ("name","params","returns","effects","entry")),
                "complete original function ABI changed")
    raw=parent.render_assembly(new).encode()
    require(json.loads(parent.assemble_program(raw).canonical_bytes)==new,"complete Core verification differs")
    require(len(raw)<=1<<20 and len(new["functions"])<=128
            and sum(len(f["blocks"]) for f in new["functions"])<=1536
            and sum(len(b["ops"]) for f in new["functions"] for b in f["blocks"])<=8192,
            "unchanged single-module capacity exceeded")
    return new

def restore(value,root=ROOT):
    old=parent_document(root);expected=compose(root)
    require(value==expected,"mutated current complete source rejected")
    result=copy.deepcopy(value)
    for index in (10,15):result["functions"][index]=copy.deepcopy(old["functions"][index])
    require(result==old,"complete source inverse differs")
    return result

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();d=compose();raw=parent.render_assembly(d).encode()
    a.output.mkdir(mode=0o700,exist_ok=False);(a.output/"json_canonical.hepta").write_bytes(raw)
    report={"schema":"hepta.hia.canonical-ascii-scalar.source.v1","profile":PROFILE,"parent":pin((ROOT/PARENT).read_bytes()),
            "current":pin(raw),"functions":len(d["functions"]),"blocks":sum(len(f["blocks"]) for f in d["functions"]),
            "operations":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"changed_functions":["f10","f15"],
            "whole_inverse":restore(d)==parent_document(),"native_calls":0,"whole_cold_qualified":False}
    (a.output/"SOURCE.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report,sort_keys=True))
