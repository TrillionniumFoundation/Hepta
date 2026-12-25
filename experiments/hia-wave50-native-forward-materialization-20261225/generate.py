"""Closed forwarding materialization. No forwarding candidate or cycle computation."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAFWM01','little');OUT=int.from_bytes(b'HIAFWO01','little');FWD=int.from_bytes(b'HIAFWD01','little')
TYPES=('u64','usize','u32','u8','bool','readbuf','mutbuf')
SOURCE=r"""
def materialize(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<240 or length(s)>524288 or length(o)>262144 or length(w)>4096:
        return 4294967295
    if shape(s)==0 or valid_blocks(s)==0 or valid_edges(s)==0:
        return 4294967295
    count=emit(s,o,0)
    if count>length(o):
        return 4294967294
    return emit(s,o,1)
def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def f(s:readbuf,i:u64)->u64:
    return load_word(s,64+8*i)
def ro(s:readbuf)->u64:
    return 64+h(s,3)
def rr(s:readbuf)->u64:
    return ro(s)+32+8*h(s,5)
def fo(s:readbuf)->u64:
    return 128+48*h(s,5)
def mo(s:readbuf)->u64:
    return ro(s)+h(s,4)
def so(s:readbuf)->u64:
    return mo(s)+24*h(s,5)
def block(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,128+48*i+8*j)
def old_edge(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,fo(s)+152*i+8*j)
def new_edge(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,rr(s)+152*i+8*j)
def active(s:readbuf,i:u64)->u64:
    return load_word(s,ro(s)+32+8*i)
def meta(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,mo(s)+24*i+8*j)
def slot(s:readbuf,b:u64,i:u64,j:u64)->u64:
    return load_word(s,so(s)+16*(meta(s,b,1)+i-1)+8*j)
def shape(s:readbuf)->u64:
    if h(s,0)!=IN_MAGIC or h(s,1)!=1 or h(s,2)<1 or h(s,2)>126 or h(s,7)!=0:
        return 0
    if h(s,3)<112 or h(s,3)>90176 or h(s,4)<40 or h(s,4)>79904 or h(s,5)<1 or h(s,5)>256 or h(s,6)>8192:
        return 0
    if length(s)!=64+h(s,3)+h(s,4)+24*h(s,5)+16*h(s,6):
        return 0
    if f(s,0)!=FWD_MAGIC or f(s,1)!=h(s,5) or f(s,2)>512 or f(s,3)>=h(s,5) or f(s,4)!=0 or f(s,5)!=0 or f(s,6)!=0 or f(s,7)!=0:
        return 0
    if h(s,3)!=64+48*h(s,5)+152*f(s,2) or h(s,4)!=32+8*h(s,5)+152*f(s,2):
        return 0
    if load_word(s,ro(s))!=FWD_MAGIC or load_word(s,ro(s)+8)!=h(s,5) or load_word(s,ro(s)+16)!=f(s,2):
        return 0
    if load_word(s,ro(s)+24)>h(s,5) or active(s,f(s,3))!=1:
        return 0
    return 1
def prior_block(s:readbuf,i:u64,v:u64)->u64:
    j=0
    while j<i:
        if meta(s,j,0)==v:
            return 1
        j=j+1
    return 0
def prior_slot(s:readbuf,b:u64,i:u64,v:u64)->u64:
    j=1
    while j<i:
        if slot(s,b,j,0)==v:
            return 1
        j=j+1
    return 0
def valid_slots(s:readbuf,b:u64)->u64:
    i=1
    while i<=meta(s,b,2):
        v=slot(s,b,i,0)
        t=slot(s,b,i,1)
        if v<1 or v>2048 or t<1 or t>7 or prior_slot(s,b,i,v)!=0:
            return 0
        i=i+1
    return 1
def valid_blocks(s:readbuf)->u64:
    b=0
    start=0
    estart=0
    removed=0
    while b<h(s,5):
        a=active(s,b)
        n=block(s,b,1)
        k=block(s,b,3)
        v=meta(s,b,0)
        if a>1 or n>2048 or block(s,b,0)>16 or block(s,b,0)>n or block(s,b,2)>8192 or k>2 or block(s,b,5)!=k:
            return 0
        if block(s,b,4)!=estart or estart+k>f(s,2) or meta(s,b,1)!=start or meta(s,b,2)!=n or start+n>h(s,6):
            return 0
        if v<1 or v>256 or prior_block(s,b,v)!=0 or valid_slots(s,b)==0:
            return 0
        if a==0:
            if block(s,b,2)!=0 or k!=1 or old_edge(s,estart,1)==b:
                return 0
            removed=removed+1
        start=start+n
        estart=estart+k
        b=b+1
    if start!=h(s,6) or estart!=f(s,2) or removed!=load_word(s,ro(s)+24):
        return 0
    return 1
def edge_arg(s:readbuf,b:u64,i:u64,j:u64,mode:u64)->u64:
    if mode==0:
        return old_edge(s,i,j)
    return new_edge(s,i,j)
def valid_vector(s:readbuf,b:u64,i:u64,target:u64,argc:u64,mode:u64)->u64:
    j=0
    while j<16:
        v=edge_arg(s,b,i,j+3,mode)
        if j<argc:
            if v<1 or v>meta(s,b,2):
                return 0
            if slot(s,b,v,1)!=slot(s,target,j+1,1):
                return 0
        else:
            if v!=0:
                return 0
        j=j+1
    return 1
def equal_edge(s:readbuf,i:u64)->u64:
    j=0
    while j<19:
        if old_edge(s,i,j)!=new_edge(s,i,j):
            return 0
        j=j+1
    return 1
def valid_old_edge(s:readbuf,b:u64,i:u64)->u64:
    target=old_edge(s,i,1)
    argc=old_edge(s,i,2)
    if old_edge(s,i,0)!=b or target>=h(s,5):
        return 0
    if argc!=block(s,target,0):
        return 0
    return valid_vector(s,b,i,target,argc,0)
def valid_new_edge(s:readbuf,b:u64,i:u64)->u64:
    target=new_edge(s,i,1)
    argc=new_edge(s,i,2)
    if new_edge(s,i,0)!=b or target>=h(s,5):
        return 0
    if active(s,target)!=1 or argc!=block(s,target,0):
        return 0
    if active(s,old_edge(s,i,1))==1 and equal_edge(s,i)==0:
        return 0
    return valid_vector(s,b,i,target,argc,1)
def valid_edges(s:readbuf)->u64:
    b=0
    while b<h(s,5):
        k=0
        while k<block(s,b,3):
            i=block(s,b,4)+k
            if valid_old_edge(s,b,i)==0:
                return 0
            if active(s,b)==1 and valid_new_edge(s,b,i)==0:
                return 0
            k=k+1
        b=b+1
    return 1
def put(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    if m!=0:
        store_word(o,p,v)
    return p+8
def emit_edge(s:readbuf,o:mutbuf,m:u64,p:u64,b:u64,k:u64)->u64:
    i=block(s,b,4)+k
    argc=new_edge(s,i,2)
    p=put(o,m,p,k+1)
    p=put(o,m,p,meta(s,new_edge(s,i,1),0))
    p=put(o,m,p,argc)
    j=0
    while j<argc:
        v=new_edge(s,i,j+3)
        p=put(o,m,p,slot(s,b,v,0))
        p=put(o,m,p,slot(s,b,v,1))
        j=j+1
    return p
def emit_block(s:readbuf,o:mutbuf,m:u64,p:u64,b:u64)->u64:
    p=put(o,m,p,meta(s,b,0))
    p=put(o,m,p,block(s,b,3))
    k=0
    while k<block(s,b,3):
        p=emit_edge(s,o,m,p,b,k)
        k=k+1
    return p
def count_edges(s:readbuf)->u64:
    n=0
    b=0
    while b<h(s,5):
        if active(s,b)==1:
            n=n+block(s,b,3)
        b=b+1
    return n
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    p=put(o,m,0,OUT_MAGIC)
    p=put(o,m,p,1)
    p=put(o,m,p,h(s,2))
    p=put(o,m,p,h(s,5))
    p=put(o,m,p,h(s,5)-load_word(s,ro(s)+24))
    p=put(o,m,p,count_edges(s))
    p=put(o,m,p,meta(s,f(s,3),0))
    p=put(o,m,p,0)
    b=0
    while b<h(s,5):
        if active(s,b)==1:
            p=emit_block(s,o,m,p,b)
        b=b+1
    return p
"""
def main():
 root,output=map(Path,sys.argv[1:3]);sys.path.insert(0,str(root.resolve()))
 from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT)).replace('FWD_MAGIC',str(FWD))).body
 names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sigs,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_forward_materialization','functions':fs}))
 mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions'])
 raw=render_assembly(doc).encode();core=assemble_program(raw);output.write_bytes(raw)
 print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])},sort_keys=True))
if __name__=='__main__':main()
