"""Generate bounded pure native author CFG forwarding plan."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAFWD01','little');FAIL=0xfffffffd
SOURCE='''
def forward(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    if validate(s)==0:
        return FAIL
    initialize(s,o)
    removed=prune(s,o,w)
    n=word(s,8)
    e=word(s,16)
    put(o,0,MAGIC)
    put(o,8,n)
    put(o,16,e)
    put(o,24,removed)
    return 32+8*n+152*e
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<64 or length(s)>90176:
        return 0
    if word(s,0)!=MAGIC or word(s,32)!=0 or word(s,40)!=0 or word(s,48)!=0 or word(s,56)!=0:
        return 0
    n=word(s,8)
    e=word(s,16)
    entry=word(s,24)
    if n==0 or n>256 or e>512 or entry>=n:
        return 0
    if length(s)!=64+48*n+152*e:
        return 0
    if length(o)<32+8*n+152*e or length(o)>80000 or length(w)<128 or length(w)>256:
        return 0
    return 1
def validate(s:readbuf)->u64:
    n=word(s,8)
    e=word(s,16)
    i=0
    cursor=0
    while i<n:
        at=64+48*i
        if block_valid(s,at,cursor,e)==0:
            return 0
        count=word(s,at+40)
        j=0
        while j<count:
            if edge_valid(s,i,cursor+j)==0:
                return 0
            j=j+1
        cursor=cursor+count
        i=i+1
    if cursor!=e:
        return 0
    return 1
def block_valid(s:readbuf,at:u64,cursor:u64,e:u64)->u64:
    p=word(s,at)
    slots=word(s,at+8)
    ops=word(s,at+16)
    kind=word(s,at+24)
    first=word(s,at+32)
    count=word(s,at+40)
    if p>16 or slots>2048 or slots<p or ops>8192 or kind>2 or first!=cursor or cursor>e or count>e-cursor or count!=kind:
        return 0
    if ops==0 and slots!=p:
        return 0
    return 1
def edge_valid(s:readbuf,i:u64,j:u64)->u64:
    n=word(s,8)
    at=64+48*n+152*j
    source=word(s,at)
    target=word(s,at+8)
    argc=word(s,at+16)
    if source!=i or target>=n or argc>16:
        return 0
    if argc!=word(s,64+48*target):
        return 0
    slots=word(s,64+48*source+8)
    k=0
    while k<16:
        v=word(s,at+24+8*k)
        if k<argc:
            if v==0 or v>slots:
                return 0
        else:
            if v!=0:
                return 0
        k=k+1
    return 1
def initialize(s:readbuf,o:mutbuf)->u64:
    n=word(s,8)
    e=word(s,16)
    i=0
    while i<n:
        put(o,32+8*i,1)
        i=i+1
    i=0
    while i<19*e:
        put(o,32+8*n+8*i,word(s,64+48*n+8*i))
        i=i+1
    return 0
def pick(s:readbuf,o:mutbuf)->u64:
    n=word(s,8)
    i=0
    while i<n:
        if candidate(s,o,i)!=0:
            if leads_out(s,o,i)!=0:
                return i
        i=i+1
    return n
def candidate(s:readbuf,o:mutbuf,i:u64)->u64:
    if get(o,32+8*i)==0 or i==word(s,24):
        return 0
    at=64+48*i
    if word(s,at+16)!=0 or word(s,at+24)!=1:
        return 0
    edge=out_edge(s,word(s,at+32))
    if get(o,edge+8)==i:
        return 0
    return 1
def leads_out(s:readbuf,o:mutbuf,i:u64)->u64:
    n=word(s,8)
    target=get(o,out_edge(s,word(s,64+48*i+32))+8)
    step=0
    while step<n:
        if candidate(s,o,target)==0:
            return 1
        target=get(o,out_edge(s,word(s,64+48*target+32))+8)
        step=step+1
    return 0
def prune(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    n=word(s,8)
    count=0
    while count<n:
        i=pick(s,o)
        if i==n:
            return count
        replace_edges(s,o,w,i)
        put(o,32+8*i,0)
        count=count+1
    return count
def replace_edges(s:readbuf,o:mutbuf,w:mutbuf,i:u64)->u64:
    e=word(s,16)
    selected=out_edge(s,word(s,64+48*i+32))
    j=0
    while j<e:
        at=out_edge(s,j)
        source=get(o,at)
        if get(o,32+8*source)!=0 and get(o,at+8)==i:
            substitute(o,w,at,selected)
        j=j+1
    return 0
def substitute(o:mutbuf,w:mutbuf,at:u64,selected:u64)->u64:
    target=get(o,selected+8)
    argc=get(o,selected+16)
    k=0
    while k<16:
        v=0
        if k<argc:
            j=get(o,selected+24+8*k)
            v=get(o,at+24+8*(j-1))
        put(w,k*8,v)
        k=k+1
    put(o,at+8,target)
    put(o,at+16,argc)
    k=0
    while k<16:
        put(o,at+24+8*k,get(w,k*8))
        k=k+1
    return 0
def out_edge(s:readbuf,j:u64)->u64:
    return 32+8*word(s,8)+152*j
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
  q={'MAGIC':MAGIC,'FAIL':FAIL};return ast.copy_location(ast.Constant(q[n.id]),n) if n.id in q else n
def generate(root,output):
    R,O=map(lambda x:Path(x).resolve(),(root,output));sys.path.insert(0,str(R))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
     b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_author_forward','functions':fs})
    if not all(len(f['params'])<=16 and all(len(b['params'])<=16 for b in f['blocks']) for f in doc['functions']):raise ValueError("original block parameter limit exceeded")
    if O.exists():raise FileExistsError(O)
    raw=render_assembly(doc).encode();p=assemble_program(raw);O.write_bytes(raw)
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"core_sha256":p.sha256,"max_block_params":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}

if __name__=="__main__":
    print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
