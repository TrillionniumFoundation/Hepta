"""Prospective HIALAY01 source-only generator, no native execution."""
from pathlib import Path
import argparse,ast,hashlib,json,sys
MAGIC=int.from_bytes(b'HIALAY01','little')
OUT=int.from_bytes(b'HIALYO01','little')
SOURCE=r'''
def layout(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<64 or length(s)>1048576 or length(o)>1048576 or length(w)>1048576:
        return 4294967295
    if load_word(s,0)!=IN_MAGIC or load_word(s,8)!=1:
        return 4294967295
    op=load_word(s,16)
    nxt=load_word(s,24)
    blocks=load_word(s,32)
    target=load_word(s,40)
    n=load_word(s,48)
    q=load_word(s,56)
    if op<1 or op>4:
        return 4294967295
    if n>256 or q>256:
        return 4294967294
    if length(s)!=64+24*n+8*q:
        return 4294967295
    if op==1 or op==2:
        return single(s,o,op,nxt,blocks,target,n,q)
    if nxt<1 or nxt>2049 or blocks>256:
        return 4294967295
    if valid_env(s,n,nxt)==0:
        return 4294967295
    if op==3:
        if target!=0 or q!=0:
            return 4294967295
        if blocks==256 or nxt+n>2049:
            return 4294967294
        if length(o)<56+24*n:
            return 4294967294
        header(o,op,nxt+n,blocks+1,n,blocks+1)
        i=0
        while i<n:
            at=64+24*i
            row(o,i,load_word(s,at),nxt+i,load_word(s,at+16))
            i=i+1
        return 56+24*n
    if target<1 or target>blocks:
        return 4294967295
    if valid_keys(s,n,q)==0:
        return 4294967295
    if length(o)<56+24*q:
        return 4294967294
    header(o,op,nxt,blocks,q,target)
    emit_keys(s,o,n,q)
    return 56+24*q

def single(s:readbuf,o:mutbuf,op:u64,nxt:u64,blocks:u64,target:u64,n:u64,q:u64) -> u32:
    if n!=1 or q!=0 or blocks!=0 or target!=0:
        return 4294967295
    if load_word(s,64)!=0:
        return 4294967295
    slot=load_word(s,72)
    typ=load_word(s,80)
    if typ<1 or typ>16:
        return 4294967295
    if op==1:
        if slot!=0 or nxt<1 or nxt>2049:
            return 4294967295
        if nxt==2049:
            return 4294967294
        slot=nxt
        nxt=nxt+1
    else:
        if nxt!=0 or slot<1 or slot>2048:
            return 4294967295
    if length(o)<80:
        return 4294967294
    header(o,op,nxt,0,1,0)
    row(o,0,0,slot,typ)
    return 80

def lookup(s:readbuf,n:u64,key:u64) -> u64:
    i=0
    while i<n:
        if load_word(s,64+24*i)==key:
            return i+1
        i=i+1
    return 0

def valid_env(s:readbuf,n:u64,nxt:u64) -> u64:
    i=0
    while i<n:
        at=64+24*i
        key=load_word(s,at)
        slot=load_word(s,at+8)
        typ=load_word(s,at+16)
        if key<1 or key>512 or slot<1 or slot>=nxt or typ<1 or typ>16:
            return 0
        if lookup(s,i,key)!=0:
            return 0
        i=i+1
    return 1

def valid_keys(s:readbuf,n:u64,q:u64) -> u64:
    i=0
    while i<q:
        key=load_word(s,64+24*n+8*i)
        if key<1 or key>512 or lookup(s,n,key)==0:
            return 0
        i=i+1
    return 1

def emit_keys(s:readbuf,o:mutbuf,n:u64,q:u64) -> u64:
    i=0
    while i<q:
        key=load_word(s,64+24*n+8*i)
        at=64+24*(lookup(s,n,key)-1)
        row(o,i,key,load_word(s,at+8),load_word(s,at+16))
        i=i+1
    return 0

def header(o:mutbuf,op:u64,nxt:u64,blocks:u64,n:u64,target:u64) -> u64:
    store_word(o,0,OUT_MAGIC)
    store_word(o,8,1)
    store_word(o,16,op)
    store_word(o,24,nxt)
    store_word(o,32,blocks)
    store_word(o,40,n)
    store_word(o,48,target)
    return 0

def row(o:mutbuf,i:u64,key:u64,slot:u64,typ:u64) -> u64:
    at=56+24*i
    store_word(o,at,key)
    store_word(o,at+8,slot)
    store_word(o,at+16,typ)
    return 0
'''
def generate(root):
    sys.path.insert(0,str(root.resolve()))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes)
    fs=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body)
        fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],
            'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_numeric_layout','functions':fs}))
    raw=render_assembly(doc).encode();assemble_program(raw)
    arity=max(len(b['params']) for f in doc['functions'] for b in f['blocks'])
    assert arity<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    return raw,{'source_sha256':hashlib.sha256(raw).hexdigest(),'functions':names,'maximum_block_arity':arity,
        'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'native_authority':False,'default_changed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw,meta=generate(a.root);a.output.write_bytes(raw);print(json.dumps(meta,sort_keys=True))
