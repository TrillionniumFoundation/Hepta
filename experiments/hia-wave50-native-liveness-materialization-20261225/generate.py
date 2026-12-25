"""Source-only native typed materialization of actual original liveness mask.
No liveness fixed-point recomputation; original witness and full verifier remain separate.
"""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIALMR01','little');OUT=int.from_bytes(b'HIALMO01','little')
LIV=int.from_bytes(b'HIA_LIV1','little');LVO=int.from_bytes(b'HIA_LVO1','little')
SOURCE=r'''
def writer(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<184 or length(s)>262144 or length(o)>262144 or length(w)>4096:
        return 4294967295
    if valid(s)==0:
        return 4294967295
    n=emit(s,o,0)
    if n>length(o):
        return 4294967294
    emit(s,o,1)
    return n
def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def rp(s:readbuf)->u64:
    return 80+h(s,7)
def bp(s:readbuf)->u64:
    return rp(s)+h(s,8)
def pp(s:readbuf)->u64:
    return bp(s)+32*h(s,4)
def ep(s:readbuf)->u64:
    return pp(s)+16*h(s,3)
def bget(s:readbuf,b:u64,i:u64)->u64:
    return load_word(s,bp(s)+32*b+8*i)
def pget(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,pp(s)+16*i+8*j)
def keep(s:readbuf,i:u64)->u64:
    return byte(s,rp(s)+32+i)
def kept(s:readbuf,b:u64)->u64:
    first=bget(s,b,1)
    n=bget(s,b,2)
    k=0
    i=0
    while i<n:
        k=k+keep(s,first+i)
        i=i+1
    return k
def valid_head(s:readbuf)->u64:
    n=h(s,3)
    b=h(s,4)
    e=h(s,5)
    f=h(s,7)
    m=h(s,8)
    if h(s,0)!=MAGIC or h(s,1)!=1 or h(s,2)<1 or h(s,2)>126 or n>4096 or b<1 or b>256 or e>512 or h(s,6)>=b or h(s,9)!=0:
        return 0
    if f<40 or f>200000 or m!=32+n or length(s)<80+f+m+32*b+16*n:
        return 0
    if load_word(s,80)!=LIV or load_word(s,88)!=1 or load_word(s,96)!=n:
        return 0
    u=load_word(s,104)
    a=load_word(s,112)
    if u>32768 or a>32768 or f!=40+16*(n+u+a):
        return 0
    if load_word(s,rp(s))!=LVO or load_word(s,rp(s)+8)!=1 or load_word(s,rp(s)+16)!=n or load_word(s,rp(s)+24)>n:
        return 0
    return 1
def valid_mask(s:readbuf)->u64:
    n=h(s,3)
    u=load_word(s,104)
    a=load_word(s,112)
    count=0
    i=0
    while i<n:
        t=load_word(s,120+16*i)
        e=load_word(s,128+16*i)
        k=keep(s,i)
        if t<1 or t>16 or e>1 or k>1:
            return 0
        if (e==1 or (t>=6 and t<=9)) and k!=1:
            return 0
        count=count+k
        i=i+1
    if count!=load_word(s,rp(s)+24):
        return 0
    start=120+16*n
    i=0
    while i<u:
        v=load_word(s,start+16*i)
        k=load_word(s,start+16*i+8)
        if v>=n or k<1 or k>3:
            return 0
        if keep(s,v)!=1:
            return 0
        i=i+1
    start=start+16*u
    i=0
    while i<a:
        v=load_word(s,start+16*i)
        w=load_word(s,start+16*i+8)
        if v>=n or w>=n:
            return 0
        if keep(s,v)==1 and keep(s,w)!=1:
            return 0
        i=i+1
    return 1
def valid_blocks(s:readbuf)->u64:
    b=0
    first=0
    prev=0
    es=0
    while b<h(s,4):
        bid=bget(s,b,0)
        n=bget(s,b,2)
        ne=bget(s,b,3)
        if bid<=prev or bid>256 or bget(s,b,1)!=first or n>16 or first+n>h(s,3) or ne>2:
            return 0
        prev=bid
        es=es+ne
        i=0
        while i<n:
            v=pget(s,first+i,0)
            t=pget(s,first+i,1)
            if v<1 or v>2048 or t!=load_word(s,120+16*(first+i)):
                return 0
            e=load_word(s,128+16*(first+i))
            if (b==h(s,6) and e!=1) or (b!=h(s,6) and e!=0):
                return 0
            j=0
            while j<i:
                if pget(s,first+j,0)==v:
                    return 0
                j=j+1
            i=i+1
        first=first+n
        b=b+1
    if first!=h(s,3) or es!=h(s,5):
        return 0
    return 1
def valid_edges(s:readbuf)->u64:
    at=ep(s)
    b=0
    while b<h(s,4):
        arm=0
        while arm<bget(s,b,3):
            if at+32>length(s):
                return 0
            if load_word(s,at)!=b+1 or load_word(s,at+8)!=arm:
                return 0
            t=load_word(s,at+16)
            n=load_word(s,at+24)
            if t<1 or t>h(s,4) or n>16:
                return 0
            if n!=bget(s,t-1,2) or at+32+16*n>length(s):
                return 0
            first=bget(s,t-1,1)
            i=0
            while i<n:
                v=load_word(s,at+32+16*i)
                typ=load_word(s,at+40+16*i)
                if v<1 or v>2048 or typ!=pget(s,first+i,1):
                    return 0
                i=i+1
            at=at+32+16*n
            arm=arm+1
        b=b+1
    if at!=length(s):
        return 0
    return 1
def valid(s:readbuf)->u64:
    if valid_head(s)==0:
        return 0
    if valid_mask(s)==0 or valid_blocks(s)==0:
        return 0
    return valid_edges(s)
def put(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    if m!=0:
        store_word(o,p,v)
    return p+8
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    p=put(o,m,0,OUT)
    p=put(o,m,p,1)
    p=put(o,m,p,h(s,2))
    p=put(o,m,p,load_word(s,rp(s)+24))
    p=put(o,m,p,h(s,4))
    p=put(o,m,p,h(s,5))
    b=0
    while b<h(s,4):
        first=bget(s,b,1)
        n=bget(s,b,2)
        p=put(o,m,p,bget(s,b,0))
        p=put(o,m,p,kept(s,b))
        i=0
        while i<n:
            if keep(s,first+i)==1:
                p=put(o,m,p,pget(s,first+i,0))
                p=put(o,m,p,pget(s,first+i,1))
            i=i+1
        b=b+1
    at=ep(s)
    b=0
    while b<h(s,4):
        arm=0
        while arm<bget(s,b,3):
            t=load_word(s,at+16)-1
            n=load_word(s,at+24)
            first=bget(s,t,1)
            p=put(o,m,p,bget(s,b,0))
            p=put(o,m,p,arm)
            p=put(o,m,p,bget(s,t,0))
            p=put(o,m,p,kept(s,t))
            i=0
            while i<n:
                if keep(s,first+i)==1:
                    p=put(o,m,p,load_word(s,at+32+16*i))
                    p=put(o,m,p,load_word(s,at+40+16*i))
                i=i+1
            at=at+32+16*n
            arm=arm+1
        b=b+1
    return p
'''
def generate(root,output):
    sys.path.insert(0,str(Path(root).resolve()))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    s=SOURCE
    for a,b in [('MAGIC',MAGIC),('OUT',OUT),('LIV',LIV),('LVO',LVO)]:s=s.replace(a,str(b))
    nodes=ast.parse(s).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_liveness_materialization','functions':fs}))
    mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and len(fs)<=128
    raw=render_assembly(doc).encode();core=assemble_program(raw);Path(output).write_bytes(raw)
    return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'maximum_block_arity':mx,'functions':len(fs),'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),'native_compiled':False,'native_executed':False}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
