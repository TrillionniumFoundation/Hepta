"""Exact complete Core-admission reuse of the checked ASCII scalar functions.

The full six-function original closure is matched before changing only f30
and f35. All other 94 full functions, diagnostics and arena layouts stay equal.
This explicit development source grants no whole-cold qualification.
"""
from __future__ import annotations
import copy,json
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import hia_front_ascii_scalar as scalar
ROOT=Path(__file__).resolve().parents[1]
PARENT="examples/hia_bootstrap/seed_front_inline_reads/core_admission.hepta"
OUTPUT="examples/hia_bootstrap/seed_front_ascii_scalar/core_admission.hepta"
PARENT_PIN={"bytes":479861,"sha256":"de638324ab3c82c237d2b5318ff18df5c35e3760fb11aa7efa53cfd79006f49e"}
BEFORE_PIN={"bytes":124373,"sha256":"da00cfd92c4307ef518f267be2eb37d3cc38b490418fadd01815d3f3edf9e28c"}
AFTER_PIN={"bytes":128557,"sha256":"1b0a936ba279b04781140afd9bf8434670da81688c2b9bea45bd3052cb8f46b9"}
MAPPING={"f10":"f30","f11":"f31","f15":"f35","f18":"f38","f19":"f39","f21":"f41"}
CHANGED=(30,35)
require,pin=scalar.require,scalar.pin

def mapped(function):
    result=copy.deepcopy(function);result["name"]=MAPPING[result["name"]]
    for block in result["blocks"]:
        for op in block["ops"]:
            if op["op"]=="call":op["attrs"]["function"]=MAPPING[op["attrs"]["function"]]
    return result

def checked_source(raw,expected):
    require(type(raw) is bytes and pin(raw)==expected,"complete selected HIA source identity differs")
    value=json.loads(assemble_program(raw).canonical_bytes)
    require(render_assembly(value).encode()==raw,"complete selected canonical HIA text differs")
    return value

def parent_document(root=ROOT):
    return checked_source((Path(root)/PARENT).read_bytes(),PARENT_PIN)

def compose_from_pair(raw,before,after):
    old=checked_source(raw,PARENT_PIN)
    for value,wanted in ((before,BEFORE_PIN),(after,AFTER_PIN)):
        text=render_assembly(value).encode()
        require(checked_source(text,wanted)==value,"complete admitted canonical function source differs")
    closure=set();todo=["f10","f15"]
    while todo:
        name=todo.pop()
        if name in closure:continue
        closure.add(name);function=before["functions"][int(name[1:])]
        todo.extend(op["attrs"]["function"] for block in function["blocks"] for op in block["ops"] if op["op"]=="call")
    require(closure==set(MAPPING),"complete shared scanner/decoder closure differs")
    for source,target in MAPPING.items():
        scalar.restore_private_names(old["functions"][int(target[1:])],mapped(before["functions"][int(source[1:])]))
    current=copy.deepcopy(old)
    for source in ("f10","f15"):
        target=int(MAPPING[source][1:]);replacement=mapped(after["functions"][int(source[1:])])
        require(all(replacement[key]==old["functions"][target][key]
                    for key in ("name","params","returns","effects","entry")),"full Core function ABI differs")
        current["functions"][target]=replacement
    require(len(current["functions"])==96 and
            [i for i,(a,b) in enumerate(zip(old["functions"],current["functions"],strict=True)) if a!=b]==list(CHANGED),
            "two selected full Core functions required")
    text=render_assembly(current).encode()
    require(len(text)<=1<<20 and len(current["functions"])<=128 and
            sum(len(f["blocks"]) for f in current["functions"])<=1536 and
            sum(len(b["ops"]) for f in current["functions"] for b in f["blocks"])<=8192,
            "original complete Core capacities exceeded")
    require(json.loads(assemble_program(text).canonical_bytes)==current,"complete Core verification differs")
    return current

def pair(root=ROOT):
    before=scalar.parent_document(root);after=scalar.compose(root)
    require(render_assembly(after).encode()==(Path(root)/scalar.OUTPUT).read_bytes(),
            "complete selected scalar source is not its current author output")
    return before,after

def compose(root=ROOT):
    before,after=pair(root)
    return compose_from_pair((Path(root)/PARENT).read_bytes(),before,after)

def restore_from_pair(current,raw,before,after):
    old=checked_source(raw,PARENT_PIN)
    require(current==compose_from_pair(raw,before,after),"mutated complete Core candidate refused")
    restored=copy.deepcopy(current)
    for index in CHANGED:restored["functions"][index]=copy.deepcopy(old["functions"][index])
    require(restored==old,"whole original Core inverse differs")
    return restored

def restore(current,root=ROOT):
    before,after=pair(root)
    return restore_from_pair(current,(Path(root)/PARENT).read_bytes(),before,after)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    value=compose();raw=render_assembly(value).encode()
    a.output.mkdir(mode=0o700,exist_ok=False);(a.output/"core_admission.hepta").write_bytes(raw)
    report={"schema":"hepta.hia.core-ascii-scalar.source.v1","parent":PARENT_PIN,"current":pin(raw),
            "functions":len(value["functions"]),"blocks":sum(len(f["blocks"]) for f in value["functions"]),
            "operations":sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"]),
            "changed_functions":["f30","f35"],"complete_shared_closure":MAPPING,
            "whole_inverse":restore(value)==parent_document(),"native_calls":0,"whole_cold_qualified":False}
    (a.output/"SOURCE.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report,sort_keys=True))
