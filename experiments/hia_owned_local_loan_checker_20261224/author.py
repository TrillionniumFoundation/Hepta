"""Explicit experiment: reuse the matching monolithic native loan/owner helpers.
The new borrowed-byte HIA checker never compiles or executes an owned target.
Its closed wire is independently bound to a restricted exact Core body.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
import argparse
import subprocess

PINNED_COMMIT="804e19ddb20f96d9b4bcc5eac35ea0e561ba8701"
PINNED_TREE="616a1b9363df3b7d2a8a5d613d056f506a82f495"
PINNED_AUTHOR_SHA="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
HEADER=64
STRIDE=2048
MAX_BLOCKS=8
MAX_VALUES=128
MAX_OPS=16
MAX_PARAMS=8
NONE=(1<<64)-1
MAGIC=int.from_bytes(b"HIAOWN01","little")
HELPERS=("loan_live","loan_access","loan_ancestor","loan_operation","loan_produce",
    "loan_borrow","loan_finish","loan_incoming","loan_argument","loan_transfer",
    "owner_free","owner_produce","owner_consume","resource_type","owner_type",
    "define","variable","fail","put","get","state_put32","state_get32")
WRAPPER=r'''
def check(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(w) != 1048576 or length(s) < 64:
        return 1
    if load_word(s,0) != MAGIC or load_word(s,8) != 1:
        return 1
    blocks = load_word(s,16)
    values = load_word(s,24)
    if blocks < 1 or blocks > 8 or values < 3 or values > 128:
        return 1
    if length(s) != 64 + blocks * 2048 or load_word(s,32) != 15:
        return 1
    if load_word(s,40) != 0 or load_word(s,48) != 0 or load_word(s,56) != 0:
        return 1
    fill_range(w,0,1048576,0)
    put(w,480,values)
    i = 0
    while i < blocks:
        if prepare_block(s,w,i,values) != 0:
            return 1
        i = i + 1
    i = 0
    while i < blocks:
        if replay_block(s,w,i,blocks) != 0:
            return 1
        i = i + 1
    i = 0
    while i < values:
        if get(w,VBASE+i*16) == 0:
            return 1
        i = i + 1
    if state_get32(w,40) != 0:
        return 1
    return 0

def word(s:readbuf,b:u64,i:u64)->u64:
    return load_word(s,b+i*8)

def zeros(s:readbuf,base:u64,start:u64,end:u64)->u64:
    i = start
    while i < end:
        if word(s,base,i) != 0:
            return 0
        i = i + 1
    return 1

def scalar(t:u64)->u64:
    return choose(t>=1 and t<=5,1,0)

def prepare_block(s:readbuf,w:mutbuf,bid:u64,values:u64)->u64:
    base=64+bid*2048
    bb=BBASE+bid*BSTRIDE
    count=word(s,base,0)
    ops=word(s,base,1)
    term=word(s,base,2)
    if count<3 or count>8 or ops>16 or term<1 or term>3:
        return 1
    if bid==0 and count!=3:
        return 1
    if zeros(s,base,8+count*2,24)==0 or zeros(s,base,40+ops*8,256)==0:
        return 1
    i=0
    owners=0
    loans=0
    while i<count:
        v=word(s,base,8+i*2)
        t=word(s,base,9+i*2)
        if v>=values or t<1 or t>8:
            return 1
        if i==0 and t!=6:
            return 1
        if (i==1 or i==2) and t!=7:
            return 1
        if i>=3 and t==8:
            owners=owners+1
        if i>=3 and (t==6 or t==7):
            loans=loans+1
        put(w,bb+32+i*16,v)
        put(w,bb+40+i*16,t)
        i=i+1
    if owners>1 or loans>1:
        return 1
    put(w,bb+8,count)
    return 0

def typ(w:mutbuf,v:u64)->u64:
    if v>=get(w,480):
        fail(w,62)
        return 0
    return variable(w,v)

def new_value(w:mutbuf,v:u64,t:u64)->u64:
    if v>=get(w,480):
        return 1
    define(w,v,t)
    return choose(state_get32(w,40)==0,0,1)

def expected_absent(s:readbuf,at:u64,mask:u64)->u64:
    # Bits 1..7 identify exact unused operand/result fields.
    i=1
    while i<8:
        if ((mask>>i)&1)==1 and word(s,at,i)!=NONE:
            return 0
        i=i+1
    return 1

def const_op(s:readbuf,w:mutbuf,at:u64)->u64:
    if expected_absent(s,at,60)==0:
        return 1
    t=word(s,at,6)
    val=word(s,at,7)
    if scalar(t)==0:
        return 1
    if (t==3 and val>4294967295) or (t==4 and val>255) or (t==5 and val>1):
        return 1
    return new_value(w,word(s,at,1),t)

def allocate_op(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at,0)
    if expected_absent(s,at,240)==0 or typ(w,word(s,at,3))!=2 or get(w,352)!=0 or get(w,280)!=0:
        return 1
    out=word(s,at,1)
    ok=word(s,at,2)
    if op==2 and ok!=NONE:
        return 1
    if op==3 and (ok>=get(w,480) or ok==out):
        return 1
    if new_value(w,out,8)!=0:
        return 1
    owner_produce(w,out)
    if state_get32(w,40)!=0:
        return 1
    if op==3:
        return new_value(w,ok,5)
    return 0

def owner_op(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at,0)
    if expected_absent(s,at,244)==0:
        return 1
    a=word(s,at,3)
    out=word(s,at,1)
    if typ(w,a)!=8:
        return 1
    if op==5 and out!=NONE:
        return 1
    if op==4 and out>=get(w,480):
        return 1
    owner_free(w,a)
    if state_get32(w,40)!=0:
        return 1
    owner_consume(w,a)
    if state_get32(w,40)!=0:
        return 1
    if op==4:
        if new_value(w,out,8)!=0:
            return 1
        owner_produce(w,out)
    return choose(state_get32(w,40)==0,0,1)

def view_type(w:mutbuf,v:u64,mutable:u64)->u64:
    t=typ(w,v)
    if t!=6 and t!=7:
        return 0
    if mutable==1 and t!=7:
        return 0
    if get(w,CAPBASE+v*24+8)==0:
        return 0
    root=get(w,CAPBASE+v*24)
    if typ(w,root)!=8 or get(w,CAPBASE+v*24+8)!=root+1:
        return 0
    loan_access(w,v)
    return choose(state_get32(w,40)==0,t,0)

def borrow_op(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at,0)
    if expected_absent(s,at,244)==0:
        return 1
    a=word(s,at,3)
    out=word(s,at,1)
    if op==8:
        t=view_type(w,a,0)
        if out!=NONE or t==0:
            return 1
        loan_operation(w,LOAN_END,1,a,t,0)
        return choose(state_get32(w,40)==0,0,1)
    if typ(w,a)!=8 or out>=get(w,480) or get(w,280)!=0:
        return 1
    t=choose(op==7,7,6)
    token=choose(op==7,BORROW_MUT,BORROW_READ)
    loan_operation(w,token,1,a,8,t)
    if state_get32(w,40)!=0 or new_value(w,out,t)!=0:
        return 1
    loan_produce(w,out,a)
    return choose(state_get32(w,40)==0,0,1)

def memory_op(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at,0)
    a=word(s,at,3)
    b=word(s,at,4)
    out=word(s,at,1)
    c=word(s,at,5)
    if expected_absent(s,at,196)==0 or typ(w,b)!=2:
        return 1
    if op==9:
        if c!=NONE or view_type(w,a,0)==0:
            return 1
        return new_value(w,out,4)
    if out!=NONE or typ(w,c)!=4 or view_type(w,a,1)==0:
        return 1
    return 0

def check_operation(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at,0)
    if op==1:
        return const_op(s,w,at)
    if op==2 or op==3:
        return allocate_op(s,w,at)
    if op==4 or op==5:
        return owner_op(s,w,at)
    if op>=6 and op<=8:
        return borrow_op(s,w,at)
    if op==9 or op==10:
        return memory_op(s,w,at)
    return 1

def edge_arg(s:readbuf,w:mutbuf,base:u64,tbb:u64,i:u64)->u64:
    v=word(s,base,i)
    t=typ(w,v)
    if t==0 or t!=get(w,tbb+40+i*16):
        return 1
    if i<3:
        if byte(w,ORIGINBASE+v)!=i+1 or get(w,CAPBASE+v*24)!=v or get(w,CAPBASE+v*24+8)!=0:
            return 1
    if resource_type(t)==1:
        j=0
        while j<i:
            if get(w,ARGS+j*8)==v:
                return 1
            j=j+1
    put(w,ARGS+i*8,v)
    return 0

def edge_check(s:readbuf,w:mutbuf,bid:u64,blocks:u64,target:u64,count:u64,base:u64)->u64:
    if target<=bid or target>=blocks or count<3 or count>8:
        return 1
    tbb=BBASE+target*BSTRIDE
    if count!=get(w,tbb+8) or zeros(s,base,count,8)==0:
        return 1
    i=0
    while i<count:
        if edge_arg(s,w,base,tbb,i)!=0:
            return 1
        i=i+1
    loan_transfer(w,target,count)
    return choose(state_get32(w,40)==0,0,1)

def end_block(s:readbuf,w:mutbuf,bid:u64,blocks:u64,base:u64)->u64:
    term=word(s,base,2)
    value=word(s,base,3)
    if term==1:
        if zeros(s,base,4,8)==0 or zeros(s,base,24,40)==0 or typ(w,value)!=3:
            return 1
        loan_finish(w)
        return choose(state_get32(w,40)==0,0,1)
    if term==2:
        if value!=NONE or word(s,base,6)!=0 or word(s,base,7)!=0 or zeros(s,base,32,40)==0:
            return 1
    else:
        if typ(w,value)!=5:
            return 1
    if edge_check(s,w,bid,blocks,word(s,base,4),word(s,base,5),base+192)!=0:
        return 1
    if term==3:
        if edge_check(s,w,bid,blocks,word(s,base,6),word(s,base,7),base+256)!=0:
            return 1
    return 0

def replay_block(s:readbuf,w:mutbuf,bid:u64,blocks:u64)->u64:
    base=64+bid*2048
    bb=BBASE+bid*BSTRIDE
    count=word(s,base,0)
    ops=word(s,base,1)
    state_put32(w,88,bid)
    i=0
    while i<count:
        if new_value(w,get(w,bb+32+i*16),get(w,bb+40+i*16))!=0:
            return 1
        i=i+1
    loan_incoming(w,bb,count,bid)
    if state_get32(w,40)!=0 or byte(w,264)!=1 or get(w,352)>1 or get(w,280)>1:
        return 1
    i=3
    while i<count:
        t=get(w,bb+40+i*16)
        if (t==6 or t==7) and view_type(w,get(w,bb+32+i*16),0)==0:
            return 1
        i=i+1
    i=0
    while i<ops:
        if check_operation(s,w,base+320+i*64)!=0 or state_get32(w,40)!=0:
            return 1
        i=i+1
    return end_block(s,w,bid,blocks,base)
'''

def digest(raw): return sha256(raw).hexdigest()

def document(root):
    root=Path(root).resolve(strict=True)
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("isolated Python with no bytecode writes required")
    if any(k.startswith("HEPTA_HIA_") for k in __import__("os").environ):
        raise ValueError("ambient native selectors refused")
    def git(*args):
        return subprocess.run(["git","-C",str(root),*args],capture_output=True,check=True,text=True,timeout=20).stdout.strip()
    if git("rev-parse","HEAD","HEAD^{tree}").splitlines()!=[PINNED_COMMIT,PINNED_TREE] or git("status","--porcelain=v1"):
        raise ValueError("exact clean frozen original compiler source required")
    sys.path.insert(0,str(root))
    from tools import generate_hia_selfhost as original
    from hepta import hia_agent_assembly,hia_program
    if Path(original.__file__).resolve()!=root/"tools/generate_hia_selfhost.py" or digest(Path(original.__file__).read_bytes())!=PINNED_AUTHOR_SHA:
        raise ValueError("exact original native helper author required")
    if Path(hia_agent_assembly.__file__).resolve()!=root/"hepta/hia_agent_assembly.py" or Path(hia_program.__file__).resolve()!=root/"hepta/hia_program.py":
        raise ValueError("exact original verifier/renderer import origins required")
    render_assembly=hia_agent_assembly.render_assembly;verify_program=hia_program.verify_program
    source=original.source_program()
    defs={n.name:ast.get_source_segment(source,n) for n in ast.parse(source).body}
    assert len(defs)==len(ast.parse(source).body)
    wrapper=WRAPPER
    values={"MAGIC":MAGIC,"NONE":NONE,"VBASE":original.VBASE,"BBASE":original.BBASE,"BSTRIDE":original.BSTRIDE,
        "CAPBASE":original.CAPBASE,"ORIGINBASE":original.ORIGINBASE,"ARGS":original.ARGS,
        "LOAN_END":original.W["loan.end"],"BORROW_MUT":original.W["borrow.mut"],"BORROW_READ":original.W["borrow.read"]}
    import re
    for k,v in values.items():wrapper=re.sub(r"\b"+k+r"\b",str(v),wrapper)
    text=wrapper+"\n\n"+"\n\n".join(defs[n] for n in HELPERS)+"\n"
    nodes=ast.parse(text).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    funcs=[]; total=original.total_scalar_functions(nodes)
    for n in nodes:
        b=original.Builder(n,names,signatures,total)
        b.statements(n.body)
        funcs.append({"name":names[n.name],"params":[b.param(p) for p in b.params],"returns":[b.returns],
            "effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    core=original.compact_authoring_cfg({"schema":"hepta.hia.program.v9","module":"owned_local_loan_experiment","functions":funcs})
    checked=verify_program(core)
    raw=render_assembly(checked.as_dict()).encode()
    f=checked.as_dict()["functions"]
    metadata={"schema":"hepta.audit.owned-local-loan-checker-source.v1","source_sha256":digest(raw),
        "original_source_commit":PINNED_COMMIT,"original_source_tree":PINNED_TREE,"original_author_sha256":digest(Path(original.__file__).read_bytes()),"original_helper_sha256":{k:digest(defs[k].encode()) for k in HELPERS},
        "core_sha256":digest(checked.canonical_bytes),"functions":len(f),"blocks":sum(len(x["blocks"]) for x in f),
        "operations":sum(len(b["ops"]) for x in f for b in x["blocks"]),
        "actual_target_owned_emission":False,"ordinary_profile_changed":False}
    return raw,checked,metadata

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    raw,checked,m=document(a.compiler_root);a.output.mkdir(mode=0o700);(a.output/"checker.hepta").write_bytes(raw)
    (a.output/"checker.json").write_text(json.dumps(m,sort_keys=True,indent=2)+"\n")
    print(json.dumps(m,sort_keys=True))
