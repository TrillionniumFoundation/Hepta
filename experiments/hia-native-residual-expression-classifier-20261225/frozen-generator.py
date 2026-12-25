"""Prospective pure HIA residual author action classifier generator."""
import ast,argparse,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAREX01','little')
OUT=int.from_bytes(b'HIAREO01','little')
SOURCE=r'''
def classify(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<368 or length(s)>1048576 or length(o)>1048576 or length(w)>1048576:
        return 4294967295
    if load_word(s,0)!=IN_MAGIC or load_word(s,8)!=1:
        return 4294967295
    node=load_word(s,16)
    total=load_word(s,24)
    flag=load_word(s,32)
    key=load_word(s,40)
    nxt=load_word(s,48)
    n=load_word(s,56)
    tokens=load_word(s,64)
    rawsize=load_word(s,72)
    if n>256:
        return 4294967294
    if length(s)!=368+24*n:
        return 4294967295
    if node<1 or node>128 or total<1 or total>24576:
        return 4294967295
    if nxt<1 or nxt>2049 or tokens<1 or tokens>32768 or rawsize<1 or rawsize>1048576:
        return 4294967295
    if valid_env(s,n,nxt)==0 or valid_desc(s,node,tokens)==0:
        return 4294967295
    kind=load_word(s,80)
    subtype=load_word(s,88)
    count=load_word(s,120)
    action=0
    value=0
    typ=0
    if kind==1 or kind==2:
        if flag!=2 or valid_token(s,rawsize)==0:
            return 4294967295
        tok=load_word(s,336)
        numeric=load_word(s,360)
        if kind==1:
            if key<1 or key>512 or tok!=1 or numeric!=0:
                return 4294967295
            slot=lookup(s,n,key)
            if slot==0:
                return 4294967295
            at=368+24*(slot-1)
            action=1
            value=load_word(s,at+8)
            typ=load_word(s,at+16)
        else:
            if key!=0:
                return 4294967295
            action=2
            if subtype==3:
                if numeric!=0 or (tok!=2049 and tok!=2305):
                    return 4294967295
                typ=5
                value=choose(tok==2049,1,0)
            else:
                if tok!=2+256*subtype:
                    return 4294967295
                typ=1
                value=numeric
    else:
        if flag>1 or key!=0:
            return 4294967295
        if load_word(s,336)!=0 or load_word(s,344)!=0 or load_word(s,352)!=0 or load_word(s,360)!=0:
            return 4294967295
        action=choose(flag==1,3,4)
        typ=subtype
    if length(o)<64:
        return 4294967294
    store_word(o,0,OUT_MAGIC)
    store_word(o,8,1)
    store_word(o,16,action)
    store_word(o,24,node)
    store_word(o,32,total)
    store_word(o,40,value)
    store_word(o,48,typ)
    store_word(o,56,count)
    return 64

def lookup(s:readbuf,n:u64,key:u64) -> u64:
    i=0
    while i<n:
        if load_word(s,368+24*i)==key:
            return i+1
        i=i+1
    return 0

def valid_env(s:readbuf,n:u64,nxt:u64) -> u64:
    i=0
    while i<n:
        at=368+24*i
        key=load_word(s,at)
        slot=load_word(s,at+8)
        typ=load_word(s,at+16)
        if key<1 or key>512 or slot<1 or slot>=nxt or typ<1 or typ>16:
            return 0
        if lookup(s,i,key)!=0:
            return 0
        i=i+1
    return 1

def prior_child(s:readbuf,n:u64,ch:u64) -> u64:
    i=0
    while i<n:
        if load_word(s,128+8*i)==ch:
            return 1
        i=i+1
    return 0

def valid_desc(s:readbuf,node:u64,tokens:u64) -> u64:
    kind=load_word(s,80)
    subtype=load_word(s,88)
    start=load_word(s,96)
    end=load_word(s,104)
    leaf=load_word(s,112)
    n=load_word(s,120)
    if start>end or end>=tokens or n>16:
        return 0
    if kind==1:
        if subtype!=0 or n!=0 or leaf==0 or leaf!=start or leaf!=end:
            return 0
    elif kind==2:
        if subtype<1 or subtype>3 or n!=0 or leaf==0 or leaf!=start or leaf!=end:
            return 0
    elif kind==5:
        if (subtype!=6 and subtype!=7) or leaf!=0 or n<2:
            return 0
    else:
        return 0
    i=0
    while i<26:
        child=load_word(s,128+8*i)
        if i<n:
            if child<1 or child>=node or prior_child(s,i,child)!=0:
                return 0
        elif child!=0:
            return 0
        i=i+1
    return 1

def valid_token(s:readbuf,rawsize:u64) -> u64:
    span=load_word(s,344)
    start=span&4294967295
    end=span>>32
    if start>=end or end>rawsize:
        return 0
    coord=load_word(s,352)
    line=coord&65535
    col=(coord>>16)&65535
    endline=(coord>>32)&65535
    endcol=coord>>48
    if line==0 or endline!=line or endcol<col:
        return 0
    if endcol-col!=end-start:
        return 0
    return 1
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
        fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],
        'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_residual_expression_action','functions':fs}))
    raw=render_assembly(doc).encode();assemble_program(raw)
    arity=max(len(b['params']) for f in doc['functions'] for b in f['blocks'])
    assert arity<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    return raw,{'source_sha256':hashlib.sha256(raw).hexdigest(),'functions':names,'maximum_block_arity':arity,
       'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
       'native_authority':False,'default_changed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raw,meta=generate(a.root);a.output.write_bytes(raw);print(json.dumps(meta,sort_keys=True))
