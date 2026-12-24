"""Explicit v9 f23-only qword emission candidate. Default authors are untouched."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

SOURCE_PIN="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
GENERATOR_PIN="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
OLD="""def emit8(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit_bytes(o, w, x, 8)
"""
NEW="""def emit8(o:mutbuf, w:mutbuf, x:u64) -> u64:
    phase = byte(w, 48)
    if phase == 0:
        return 0
    pos = state_get32(w, 56)
    if phase == 1:
        state_put32(w, 56, pos + 8)
        return 0
    if pos <= length(o) and 8 <= length(o) - pos:
        if phase == 2:
            store_word(o, pos, x)
        state_put32(w, 56, pos + 8)
        return 0
    return emit_bytes(o, w, x, 8)
"""

def require(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return sha256(b).hexdigest()
def create(p,b):
    with p.open("xb") as f:f.write(b)
def assemble_fixture(raw):
    from hepta.hia_agent_assembly import assemble_program
    # Preserve the actual authored f23/f45 Core bodies; only standalone wrapper function
    # numbering differs. f45 and its actual transitive helper closure are used.
    m={"f23":"f1","f45":"f2","f25":"f3","f38":"f4","f39":"f5"}
    blocks=[]
    for old,new in m.items():
        match=re.search(r"(?m)^fn "+old+r"\(.*?^end\n",raw.decode(),re.S|re.M)
        require(match is not None,"exact authored helper "+old)
        b=match.group(0).replace("fn "+old+"(","fn "+new+"(",1)
        b=re.sub(r'"function":"(f\d+)"',lambda x:'"function":"'+m[x.group(1)]+'"',b)
        blocks.append(b)
    wrapper="""hia-asm.v1 hepta.hia.program.v9 selfhost
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:usize = const() {"value":8}
  v5:u64 = buffer.load.u64.le(v0,v3)
  v6:u64 = buffer.load.u64.le(v0,v4)
  v7:u64 = const() {"value":8}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v1,v2,v5) b2(v1,v2,v5,v6)
block b1(v9:mutbuf,v10:mutbuf,v11:u64)
  v12:u64 = call(v9,v10,v11) {"function":"f1"}
  v13:u32 = int.cast(v12) {"mode":"wrap"}
  ret(v13)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v18:u64 = call(v14,v15,v16,v17) {"function":"f2"}
  v19:u32 = int.cast(v18) {"mode":"wrap"}
  ret(v19)
end
"""
    result=(wrapper+"".join(blocks)).encode()
    assemble_program(result)
    return result

def generate(root,out):
    sys.path.insert(0,str(root))
    import tools.generate_hia_selfhost as base
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    require(sha((root/"tools/generate_hia_selfhost.py").read_bytes())==GENERATOR_PIN,
           "exact original source author only")
    original=(root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(sha(original)==SOURCE_PIN,"exact original compiler source only")
    old_document,names=base.document()
    require(render_assembly(old_document).encode()==original,"independent default author reproduces original exact bytes")
    text=base.source_program()
    require(text.count(OLD)==1 and names["emit8"]=="f23","exact candidate source anchor")
    new_text=text.replace(OLD,NEW,1)
    old_nodes=ast.parse(text).body;new_nodes=ast.parse(new_text).body
    require([x.name for x in old_nodes]==[x.name for x in new_nodes],"author order unchanged")
    differences=[n.name for p,n in zip(old_nodes,new_nodes) if ast.dump(p)!=ast.dump(n)]
    require(differences==["emit8"],"only exact authored f23 change")
    node=next(n for n in new_nodes if n.name=="emit8")
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in new_nodes}
    b=base.Builder(node,names,sigs,base.total_scalar_functions(new_nodes))
    b.statements(node.body)
    new_fn={"name":names[node.name],"params":[b.param(x) for x in b.params],
            "returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks}
    raw,n2=base.document(compact=False);require(n2==names,"exact source-order identity")
    raw["functions"][23]=new_fn
    candidate=base.fold_authoring_constants(base.compact_authoring_cfg(raw))
    require(len(candidate["functions"])==len(old_document["functions"])==126 and
            [n["name"] for p,n in zip(old_document["functions"],candidate["functions"]) if p!=n]==["f23"],
            "only actual generated f23 change")
    hia=render_assembly(candidate).encode();assemble_program(hia)
    require(render_assembly(base.document()[0]).encode()==original,
            "default author unaffected after isolated candidate")
    out.mkdir(mode=0o700)
    for name,data in (("selfhost_emit8_specialized_f23.hepta",hia),("old_fixture.hepta",assemble_fixture(original)),
                      ("new_fixture.hepta",assemble_fixture(hia))):
        create(out/name,data)
    create(out/"generation.json",(json.dumps({
        "original_source_sha256":sha(original),"generator_sha256":GENERATOR_PIN,
        "explicit_candidate_source_sha256":sha(hia),"source_functions":126,
        "only_changed_function":"f23","default_author_unchanged":True,
        "original_body_blocks":len(old_document["functions"][23]["blocks"]),
        "candidate_body_blocks":len(candidate["functions"][23]["blocks"]),
        "old_fixture_sha256":sha((out/"old_fixture.hepta").read_bytes()),
        "new_fixture_sha256":sha((out/"new_fixture.hepta").read_bytes())
    },indent=2,sort_keys=True)+"\n").encode())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--explicit-f23-word-store",action="store_true",required=True)
    a=p.parse_args();generate(a.root.resolve(),a.output.resolve())
