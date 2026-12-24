"""Author native bounded block-local literal fold decisions only."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b"HIAFOLD1","little")
FAIL=0xfffffffd
SOURCE='''
def fold(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    if validate(s)==0:
        return FAIL
    n=word(s,24)
    rows=word(s,16)
    initialize(w,n)
    process(s,o,w)
    finalize(s,o,w)
    put(o,0,MAGIC)
    put(o,8,rows)
    put(o,16,n)
    put(o,24,word(s,40))
    return 32+16*rows+8*(n+1)
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<64 or length(s)>131136:
        return 0
    if word(s,0)!=MAGIC or word(s,48)!=0 or word(s,56)!=0:
        return 0
    p=word(s,8)
    rows=word(s,16)
    n=word(s,24)
    refs=word(s,32)
    term=word(s,40)
    if p>16 or rows>1024 or n>1024 or n<p or refs>8192 or term>64 or term>refs:
        return 0
    if length(s)!=64+8*n+56*rows+8*refs:
        return 0
    if length(o)<32+16*rows+8*(n+1) or length(o)>32768 or length(w)<32*(n+1) or length(w)>65536:
        return 0
    return 1
def validate(s:readbuf)->u64:
    n=word(s,24)
    i=1
    while i<=n:
        if typ(s,i)>10:
            return 0
        i=i+1
    return validate_rows(s)
def validate_rows(s:readbuf)->u64:
    p=word(s,8)
    rows=word(s,16)
    n=word(s,24)
    refs=word(s,32)
    term=word(s,40)
    base=64+8*n
    rb=base+56*rows
    next=p+1
    cursor=0
    i=0
    while i<rows:
        at=base+56*i
        if valid_row(s,at,next,cursor,rb,refs-term)==0:
            return 0
        next=next+word(s,at+24)
        cursor=cursor+word(s,at+48)
        if next>n+1:
            return 0
        i=i+1
    if next!=n+1 or cursor!=refs-term:
        return 0
    if valid_refs(s,rb,cursor,term,next)==0:
        return 0
    return 1
def valid_row(s:readbuf,at:u64,next:u64,cursor:u64,rb:u64,limit:u64)->u64:
    k=word(s,at)
    t=word(s,at+8)
    first=word(s,at+16)
    count=word(s,at+24)
    value=word(s,at+32)
    ri=word(s,at+40)
    rn=word(s,at+48)
    if k>5 or t>10 or count>16 or rn>16 or ri!=cursor or rn>limit-cursor:
        return 0
    if count==0:
        if first!=0 or t!=0:
            return 0
    else:
        if first!=next or count>word(s,24)+1-next:
            return 0
        if count==1:
            if typ(s,first)!=t:
                return 0
        else:
            if t!=0:
                return 0
    if valid_refs(s,rb,ri,rn,next)==0:
        return 0
    return valid_kind(s,at,rb+8*ri,k,t,rn,count,value)
def valid_kind(s:readbuf,at:u64,refat:u64,k:u64,t:u64,rn:u64,count:u64,value:u64)->u64:
    if k==0:
        if value!=0:
            return 0
        return 1
    if t<1 or count!=1:
        return 0
    if k==1:
        if rn!=0 or norm(value,t)!=value:
            return 0
        return 1
    if value!=0:
        return 0
    if k==2:
        if rn!=1:
            return 0
        if typ(s,word(s,refat))==0:
            return 0
        return 1
    if rn!=2:
        return 0
    if typ(s,word(s,refat))!=t or typ(s,word(s,refat+8))!=t:
        return 0
    return 1
def valid_refs(s:readbuf,rb:u64,ri:u64,rn:u64,next:u64)->u64:
    i=0
    while i<rn:
        v=word(s,rb+8*(ri+i))
        if v<1 or v>=next:
            return 0
        i=i+1
    return 1
def typ(s:readbuf,v:u64)->u64:
    return word(s,64+8*(v-1))
def norm(v:u64,t:u64)->u64:
    x=t
    if x>5:
        x=x-5
    width=64
    if x==1:
        width=8
    if x==2:
        width=16
    if x==3:
        width=32
    if width==64:
        return v
    mask=(1<<width)-1
    v=v&mask
    if t>5:
        if v>>(width-1)!=0:
            v=v|(18446744073709551615^mask)
    return v
def initialize(w:mutbuf,n:u64)->u64:
    i=0
    while i<=n:
        put(w,32*i,i)
        put(w,32*i+8,0)
        put(w,32*i+16,0)
        put(w,32*i+24,0)
        i=i+1
    return 0
def process(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    n=word(s,24)
    rows=word(s,16)
    base=64+8*n
    rb=base+56*rows
    i=0
    while i<rows:
        process_row(s,o,w,base+56*i,rb,i)
        i=i+1
    return 0
def process_row(s:readbuf,o:mutbuf,w:mutbuf,at:u64,rb:u64,i:u64)->u64:
    k=word(s,at)
    t=word(s,at+8)
    first=word(s,at+16)
    ri=word(s,at+40)
    rn=word(s,at+48)
    where=32+16*i
    if k==1:
        literal(o,w,first,t,word(s,at+32),where)
    else:
        if k>1:
            if foldable(s,w,rb,ri,k)!=0:
                literal(o,w,first,t,fold_value(s,w,rb,ri,k,t),where)
                return 0
        mark(s,w,rb,ri,rn)
        put(o,where,0)
        put(o,where+8,0)
    return 0
def foldable(s:readbuf,w:mutbuf,rb:u64,ri:u64,k:u64)->u64:
    a=get(w,32*word(s,rb+8*ri))
    if (get(w,32*a+24)&1)==0:
        return 0
    if k==2:
        return 1
    b=get(w,32*word(s,rb+8*(ri+1)))
    if (get(w,32*b+24)&1)==0:
        return 0
    return 1
def fold_value(s:readbuf,w:mutbuf,rb:u64,ri:u64,k:u64,t:u64)->u64:
    a=get(w,32*word(s,rb+8*ri))
    av=get(w,32*a+16)
    if k==2:
        return norm(av,t)
    b=get(w,32*word(s,rb+8*(ri+1)))
    bv=get(w,32*b+16)
    if k==3:
        return norm(av+bv,t)
    if k==4:
        return norm(av-bv,t)
    return norm(av*bv,t)
def literal(o:mutbuf,w:mutbuf,first:u64,t:u64,value:u64,where:u64)->u64:
    canon=canonical(w,first,t,value)
    put(w,32*first,canon)
    put(w,32*first+8,t)
    put(w,32*first+16,value)
    put(w,32*first+24,1)
    action=1
    if canon!=first:
        action=2
    put(o,where,action)
    put(o,where+8,value)
    return 0
def canonical(w:mutbuf,first:u64,t:u64,value:u64)->u64:
    i=1
    while i<first:
        if get(w,32*i)==i and (get(w,32*i+24)&1)!=0:
            if get(w,32*i+8)==t and get(w,32*i+16)==value:
                return i
        i=i+1
    return first
def mark(s:readbuf,w:mutbuf,rb:u64,ri:u64,rn:u64)->u64:
    i=0
    while i<rn:
        v=get(w,32*word(s,rb+8*(ri+i)))
        put(w,32*v+24,get(w,32*v+24)|2)
        i=i+1
    return 0
def finalize(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    n=word(s,24)
    rows=word(s,16)
    base=64+8*n
    rb=base+56*rows
    term=word(s,40)
    refs=word(s,32)
    mark(s,w,rb,refs-term,term)
    i=0
    while i<rows:
        where=32+16*i
        if get(o,where)==1:
            first=word(s,base+56*i+16)
            if (get(w,32*first+24)&2)==0:
                put(o,where,3)
        i=i+1
    i=0
    while i<=n:
        put(o,32+16*rows+8*i,get(w,32*i))
        i=i+1
    return 0
def word(s:readbuf,at:u64)->u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(s,at+i)<<(8*i))
        i=i+1
    return v
def get(w:mutbuf,at:u64)->u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(w,at+i)<<(8*i))
        i=i+1
    return v
def put(w:mutbuf,at:u64,v:u64)->u64:
    i=0
    while i<8:
        store(w,at+i,(v>>(8*i))&255)
        i=i+1
    return 0
'''
class Expand(ast.NodeTransformer):
 def visit_Name(self,n):
  q={"MAGIC":MAGIC,"FAIL":FAIL};return ast.copy_location(ast.Constant(q[n.id]),n) if n.id in q else n
def generate(root,output):
    R,O=map(lambda x:Path(x).resolve(),(root,output));sys.path.insert(0,str(R))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
     b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_author_fold','functions':fs})
    if not all(len(f['params'])<=16 and all(len(b['params'])<=16 for b in f['blocks']) for f in doc['functions']):raise ValueError("original block parameter limit exceeded")
    if O.exists():raise FileExistsError(O)
    raw=render_assembly(doc).encode();p=assemble_program(raw);O.write_bytes(raw)
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"core_sha256":p.sha256,"max_block_params":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}

if __name__=="__main__":
    print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
