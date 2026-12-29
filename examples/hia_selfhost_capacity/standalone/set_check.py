# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the integrated source-set entry, including a controlled HIA source change."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(Path.cwd())]
from groups import (GROUP_IMAGE, GROUP_TEXT, PINS, digest, native, need,
                    reference, unpack, verify)
from hepta import hia_agent_assembly as assembly, hia_program as core

BUNDLE="5e454d16ae9da2027352f8a4c233d30c88e92184a015f42f3c76a5fcdcdfecf0"
SET="665aae51c272d88747c495147cddd456c3b0d4d3a0ce724d35e3663f8d5bda71"
MATERIAL="cda6ae556bd8c42996221515bb2d8fa00317915201305f8cd4433c2f12f08de2"
SORTED="5a4705522b46d335fbd39f2e7f1fb9f87391f35700598be69ce319e11a3652c4"
PREFIX=b"HIASET01"


def admit(src):
    doc=assembly.assemble_program(src)
    need(core.verify_program(doc.canonical_bytes).canonical_bytes==doc.canonical_bytes,"Core")
    return doc


def run(m,u,tmp):
    bundle=(m/"bundle").read_bytes()
    src=(u/"set.hepta").read_bytes()
    need(digest(bundle)==BUNDLE and digest(src)=="a087721f9d4fa7311e45b9c9e6b1fc9dd41a676d4186c5948105975a3c5897bf",
         "inputs")
    tool=u/"set"
    material=m/"material"
    first=m/"first"
    for path,expected in ((tool,SET),(material,MATERIAL),(m/"seed",PINS["seed"]),
                          (first/"full",PINS["full"]),(first/"reader",PINS["reader"]),
                          (first/"canonical",PINS["canonical"])):
        need(digest(path.read_bytes())==expected,path.name)
    denied={}
    for k,request in {"selector":PREFIX+b"\7"+bundle,"short":PREFIX+b"\0"+bundle[:-1],
                      "empty":PREFIX+b"\0\0"+bundle,"extra":PREFIX+b"\0"+bundle+b"x\0"}.items():
        for program in (material,tool):
            result=subprocess.run([program],input=request,env={"PATH":""},capture_output=True,timeout=45)
            need((result.returncode,result.stdout,result.stderr)==(3,b"",b""),k)
            denied[program.name+"/"+k]=result.returncode
    # Change a real input fragment without changing the request length between alternatives.
    parts=bundle.split(b"\0")
    need(len(parts)==21 and not parts[-1],"source count")
    edits=[]
    for literal in (41,42):
        helper=("fn added_value() -> (u32) effects() entry(start)\nblock start()\n"
                '  value:u32 = const() {"value":'+str(literal)+"}\n  ret(value)\nend\n").encode()
        variant=list(parts)
        variant[7]+=helper
        request=PREFIX+b"\4"+b"\0".join(variant)
        expected=(m/"source/reader.hepta").read_bytes()+helper
        need(native(material,request)==expected,"source change")
        product=native(tool,request)
        need(product==native(m/"seed",expected),"separate edit build")
        edits.append(dict(literal=literal,input_bytes=len(request),source=digest(expected),
                          core=admit(expected).sha256,image=digest(product)))
    need(edits[0]["input_bytes"]==edits[1]["input_bytes"] and
         all(edits[0][k]!=edits[1][k] for k in ("source","core","image")),"edit dependence")
    text=(HERE/"groups.hia.inc").read_bytes()
    need(digest(text)==GROUP_TEXT,"partition program")
    gen=tmp/"partition"
    image=native(first/"full",text)
    need(digest(image)==GROUP_IMAGE,"partition executable")
    gen.write_bytes(image)
    gen.chmod(0o500)
    frames=unpack(native(gen,src))
    need(frames==reference(src),"partition")
    ordered=native(first/"reader",src)
    expected=native(first/"canonical",ordered)
    need(digest(expected)==SORTED,"canonical identity")
    row,rebuilt=verify(src,frames,admit,expected)
    need(native(tool,rebuilt)==tool.read_bytes(),"self-host through public groups")
    return dict(schema="hepta.hia.set-entry.v1",entry=SET,material=MATERIAL,bundle=BUNDLE,
                ordered=digest(ordered),canonical=digest(rebuilt),group_check=row,
                edits=edits,edited_products_executed=False,refusals=denied,
                checker=digest(Path(__file__).read_bytes()))


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        data=run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(tmp))
        print(json.dumps(data,sort_keys=True,indent=2))
