"""Exact semantic preservation split for the one HCL2 >256-block function.

The original final response source remains unchanged. This alternate HCL2
candidate performs a structural split at one closed tail boundary, no
lowering/rewriting of literal comparisons or other functions.
"""
from pathlib import Path
import argparse,copy,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from modules import sha,wire,require
NAME="literal";TAIL="literal_tail_hcl2";CUT="b152";OUT="split_result_hcl2"
def successors(block):
    t=block["term"]
    if t["op"]=="jump":return [t["target"]]
    if t["op"]=="branch":return [t["then"]["target"],t["else"]["target"]]
    return []
def split(source):
    old=assemble_program(source);doc=old.as_dict();functions=doc["functions"]
    original=next(f for f in functions if f["name"]==NAME);by={b["id"]:b for b in original["blocks"]}
    require(len(by)==321 and TAIL not in {f["name"] for f in functions} and CUT in by,"exact intended original literal")
    def reach(start,blocked=frozenset()):
        seen=set();todo=[start]
        while todo:
            v=todo.pop()
            if v in seen or v in blocked:continue
            seen.add(v);todo.extend(successors(by[v]))
        return seen
    front=reach(original["entry"],{CUT});tail=reach(CUT)
    require(len(front)==154 and len(tail)==167 and not front&tail and front|tail==set(by),"disjoint complete exact CFG cut")
    require(all(t in front|{CUT} for b in front for t in successors(by[b])) and all(t in tail for b in tail for t in successors(by[b])),"exact closed tail and single across-boundary")
    require([p["type"] for p in by[CUT]["params"]]==["readbuf","u64","u64","u64"] and original["returns"]==["u64"],"exact borrowed scalar signature")
    require(by[CUT]["ops"][0]["attrs"]=={"value":17},"exact start of code 17 tail")
    incoming=[b for b in front if CUT in successors(by[b])]
    require(len(incoming)==1,"exact unique cross boundary")
    # All old blocks are retained byte-identical. The old outer function gets
    # a new forwarding block at the precise old tail target, with exactly
    # the old tail block parameters. The tail body begins at that old block.
    stub={"id":CUT,"params":copy.deepcopy(by[CUT]["params"]),"ops":[{"op":"call","args":[x["name"] for x in by[CUT]["params"]],
           "out":[{"name":OUT,"type":"u64"}],"attrs":{"function":TAIL}}],"term":{"op":"ret","values":[OUT]}}
    outer={**copy.deepcopy(original),"blocks":[copy.deepcopy(b) if b["id"] in front else stub for b in original["blocks"] if b["id"] in front|{CUT}]}
    helper={**copy.deepcopy(original),"name":TAIL,"params":copy.deepcopy(by[CUT]["params"]),"entry":CUT,"blocks":[copy.deepcopy(b) for b in original["blocks"] if b["id"] in tail]}
    next_functions=[]
    for f in functions:
        if f["name"]==NAME:next_functions.extend((outer,helper))
        else:next_functions.append(f)
    transformed={**doc,"functions":next_functions}
    raw=render_assembly(transformed).encode();new=assemble_program(raw);nd=new.as_dict();idx={f["name"]:f for f in nd["functions"]}
    require(len(idx)==len(functions)+1 and all(len(f["blocks"])<=256 for f in nd["functions"]),"actual per-function HCL2 block bound unchanged")
    require(all(wire(f)==wire(idx[f["name"]]) for f in functions if f["name"]!=NAME),"every other complete source function unchanged")
    require(idx[NAME]==outer and idx[TAIL]==helper,"canonical source exact split")
    old_blocks={b["id"]:wire(b) for b in original["blocks"]}
    new_blocks={b["id"]:wire(b) for b in idx[NAME]["blocks"] if b["id"]!=CUT}
    new_blocks.update({b["id"]:wire(b) for b in idx[TAIL]["blocks"]})
    require(old_blocks==new_blocks,"all original 321 complete basic block bodies retained exactly once")
    proof={"schema":"hepta.hia.experimental.hcl2-literal-tail-split.v1","authority":"DENY_ALL","source_sha256":sha(source),"original_core_sha256":old.sha256,
           "transformed_source_sha256":sha(raw),"transformed_core_sha256":new.sha256,"old_literal_blocks":321,"outer_blocks":len(outer["blocks"]),"tail_blocks":len(helper["blocks"]),
           "cut":CUT,"old_incoming_block":incoming[0],"original_tail_first_literal_code":17,"complete_other_source_bodies_exact":len(functions)-1,
           "all_original_literal_block_bodies_retained_exact_once":True,"disjoint_closed_control_flow":True,"new_call_params":by[CUT]["params"],"original_returns":original["returns"],"original_effects":original["effects"],
           "new_call_return_only":True,"whole_core_verified":True,"native_execution":False,"note":"structural tail split preserving original decisions, branch/effect/return body bytes; additional internal call, not identical execution step count or machine byte claim"}
    return raw,new,proof
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--output",type=Path);ap.add_argument("--check",action="store_true");a=ap.parse_args()
    source=(HERE.parent/"hia_ndu_q32_final_response_owner_20261224/q32_final_response_owner.hepta").read_bytes()
    raw,p,proof=split(source)
    if a.check:
        require((HERE/"q32_final_response_owner_hcl2_split.hepta").read_bytes()==raw,"exact committed split source changed")
    if a.output is not None:
        out=a.output.resolve();out.mkdir(exist_ok=False,parents=True)
        (out/"q32_final_response_owner_hcl2_split.hepta").write_bytes(raw);(out/"split-proof.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
    require(a.check or a.output is not None,"explicit reproducible check or fresh output")
    print(json.dumps(proof,sort_keys=True,indent=2))
if __name__=="__main__":main()
