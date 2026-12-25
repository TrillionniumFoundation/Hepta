"""Generate bounded stateless native author memoization decision owner."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
FAIL=0xfffffffd
SOURCE='''
def decide(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    if validate(s)==0:
        return FAIL
    count=load_word(s,8)
    at=row(count-1)
    typ=load_word(s,at+24)
    chosen=0
    reused=0
    if typ!=0:
        chosen=load_word(s,16)
        if eligible(s,at)!=0:
            prior=first(s,at,count-1)
            if prior!=0:
                chosen=prior
                reused=1
    store_word(o,0,MAGIC)
    store_word(o,8,reused)
    store_word(o,16,chosen)
    store_word(o,24,count)
    return 32
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<400 or length(s)>1048576 or load_word(s,0)!=MAGIC:
        return 0
    count=load_word(s,8)
    next=load_word(s,16)
    if count==0 or count>2048 or next==0 or next>2048 or length(s)!=64+336*count:
        return 0
    if load_word(s,24)!=0 or load_word(s,32)!=0 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    if length(o)<32 or length(o)>64 or length(w)<16 or length(w)>64:
        return 0
    return 1
def validate(s:readbuf)->u64:
    count=load_word(s,8)
    next=load_word(s,16)
    i=0
    while i<count:
        at=row(i)
        if valid_header(s,at,next,i+1==count)==0:
            return 0
        if valid_args(s,at,next)==0 or valid_attrs(s,at)==0:
            return 0
        i=i+1
    return 1
def valid_header(s:readbuf,at:u64,next:u64,current:bool)->u64:
    kind=load_word(s,at)
    block=load_word(s,at+8)
    op=load_word(s,at+16)
    typ=load_word(s,at+24)
    argc=load_word(s,at+32)
    ac=load_word(s,at+40)
    ck=load_word(s,at+48)
    sign=load_word(s,at+56)
    val=load_word(s,at+64)
    result=load_word(s,at+72)
    if kind>1 or block==0 or block>256 or op==0 or op>54 or typ>16 or argc>16 or ac>4:
        return 0
    if current or typ==0:
        if result!=0:
            return 0
    else:
        if result==0 or result>=next:
            return 0
    if kind==1:
        if op!=CONST or argc!=0 or ac!=0 or scalar(typ)==0 or valid_num(ck,sign,val)==0:
            return 0
    else:
        if ck!=0 or sign!=0 or val!=0:
            return 0
    return 1
def valid_num(k:u64,sign:u64,v:u64)->u64:
    if k==1:
        if sign<=1 and (sign==0 or v!=0):
            return 1
    if k==2 and sign==0 and v<=1:
        return 1
    return 0
def valid_args(s:readbuf,at:u64,next:u64)->u64:
    argc=load_word(s,at+32)
    i=0
    while i<16:
        arg=load_word(s,at+80+8*i)
        if i<argc:
            typ=arg&255
            ident=arg>>8
            if typ==0 or typ>16 or ident==0 or ident>=next:
                return 0
        else:
            if arg!=0:
                return 0
        i=i+1
    return 1
def valid_attrs(s:readbuf,at:u64)->u64:
    ac=load_word(s,at+40)
    i=0
    while i<4:
        p=at+208+32*i
        key=load_word(s,p)
        kind=load_word(s,p+8)
        sign=load_word(s,p+16)
        val=load_word(s,p+24)
        if i<ac:
            if key==0 or key>1024 or valid_attr(kind,sign,val)==0:
                return 0
            j=0
            while j<i:
                if load_word(s,at+208+32*j)==key:
                    return 0
                j=j+1
        else:
            if key!=0 or kind!=0 or sign!=0 or val!=0:
                return 0
        i=i+1
    return 1
def valid_attr(k:u64,sign:u64,val:u64)->u64:
    if k==3 and sign==0 and val>0 and val<=2048:
        return 1
    if k==4 and sign==0 and val==0:
        return 1
    return valid_num(k,sign,val)
def scalar(t:u64)->u64:
    if t>=1 and t<=5 or t>=10 and t<=16:
        return 1
    return 0
def eligible(s:readbuf,at:u64)->u64:
    t=load_word(s,at+24)
    if scalar(t)==0:
        return 0
    if load_word(s,at)==1:
        return 1
    op=load_word(s,at+16)
    if op==ADD or op==SUB or op==MUL or op==AND or op==OR or op==XOR or op==NOT or op==BAND or op==BOR or op==BNOT or op==EQ or op==NE or op==LT or op==LE or op==GT or op==GE or op==SELECT:
        return 1
    if op==CAST and load_word(s,at+40)==1 and load_word(s,at+208)==1 and load_word(s,at+216)==3 and load_word(s,at+224)==0 and load_word(s,at+232)==1:
        return 1
    return 0
def first(s:readbuf,at:u64,count:u64)->u64:
    i=0
    while i<count:
        p=row(i)
        if eligible(s,p)!=0 and same(s,p,at)!=0:
            return load_word(s,p+72)
        i=i+1
    return 0
def same(s:readbuf,a:u64,b:u64)->u64:
    i=0
    while i<9:
        if load_word(s,a+8*i)!=load_word(s,b+8*i):
            return 0
        i=i+1
    i=0
    while i<load_word(s,a+32):
        if load_word(s,a+80+8*i)!=load_word(s,b+80+8*i):
            return 0
        i=i+1
    i=0
    while i<load_word(s,a+40):
        if same_attr(s,a+208+32*i,b+208+32*i)==0:
            return 0
        i=i+1
    return 1
def same_attr(s:readbuf,a:u64,b:u64)->u64:
    if load_word(s,a)!=load_word(s,b) or load_word(s,a+16)!=load_word(s,b+16) or load_word(s,a+24)!=load_word(s,b+24):
        return 0
    ka=load_word(s,a+8)
    kb=load_word(s,b+8)
    if ka==kb or (ka<=2 and kb<=2):
        return 1
    return 0
def row(i:u64)->u64:
    return 64+336*i
'''
def generate(root,output):
    R,O=map(lambda x:Path(x).resolve(),(root,output));sys.path.insert(0,str(R))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_author_cache_frame import MAGIC,OPS
    class Expand(ast.NodeTransformer):
     def visit_Name(self,n):
      names={'CONST':'const','ADD':'int.add.wrap','SUB':'int.sub.wrap','MUL':'int.mul.wrap','AND':'bit.and','OR':'bit.or','XOR':'bit.xor','NOT':'bit.not','BAND':'bool.and','BOR':'bool.or','BNOT':'bool.not','EQ':'compare.eq','NE':'compare.ne','LT':'compare.lt','LE':'compare.le','GT':'compare.gt','GE':'compare.ge','SELECT':'select','CAST':'int.cast'};q={'MAGIC':MAGIC,'FAIL':FAIL,**{k:OPS[v] for k,v in names.items()}};return ast.copy_location(ast.Constant(q[n.id]),n) if n.id in q else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
     b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_author_cache','functions':fs})
    if not all(len(f['params'])<=16 and all(len(b['params'])<=16 for b in f['blocks']) for f in doc['functions']):raise ValueError('original block parameter limit exceeded')
    if O.exists():raise FileExistsError(O)
    raw=render_assembly(doc).encode();p=assemble_program(raw);O.write_bytes(raw)
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"core_sha256":p.sha256,"max_block_params":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}

if __name__=="__main__":
    print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
