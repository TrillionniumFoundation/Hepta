"""Generate finite native author AST predicate and monotone function membership."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
FAIL=0xfffffffd
SOURCE='''
def evaluate(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    if validate(s)==0:
        return FAIL
    n=word(s,8)
    m=word(s,24)
    zero(o,32+n,m+1)
    rounds=fix(s,o,w)
    put(o,0,MAGIC)
    put(o,8,n)
    put(o,16,m)
    put(o,24,rounds)
    return 32+n+m+1
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<64 or length(s)>1048576 or word(s,0)!=MAGIC:
        return 0
    n=word(s,8)
    e=word(s,16)
    m=word(s,24)
    if n==0 or n>24576 or e>24575 or m<23 or m>1024 or word(s,32)!=n:
        return 0
    if word(s,40)!=0 or word(s,48)!=0 or word(s,56)!=0 or length(s)!=64+32*n+8*e:
        return 0
    if length(o)<32+n+m+1 or length(o)>32768 or length(w)<n+m+1 or length(w)>32768:
        return 0
    return 1
def validate(s:readbuf)->u64:
    n=word(s,8)
    e=word(s,16)
    m=word(s,24)
    i=1
    cursor=0
    while i<=n:
        at=row(i)
        k=word(s,at)
        ident=word(s,at+8)
        count=word(s,at+24)
        if k==0 or (k>K_NoneType and k!=255) or ident>m or word(s,at+16)!=cursor or cursor>e or count>e-cursor:
            return 0
        if k==K_Name or k==K_FunctionDef or k==K_AsyncFunctionDef or k==K_arg:
            if ident==0:
                return 0
        else:
            if ident!=0:
                return 0
        if validate_refs(s,i,cursor,count)==0:
            return 0
        cursor=cursor+count
        i=i+1
    if cursor!=e or kind(s,n)!=K_Module:
        return 0
    return top_valid(s,n)
def validate_refs(s:readbuf,i:u64,first:u64,count:u64)->u64:
    j=0
    while j<count:
        r=ref(s,first+j)
        child=r&65535
        role=r>>16
        if child==0 or child>=i or role==0 or (role>R_guard and role!=255):
            return 0
        j=j+1
    return 1
def top_valid(s:readbuf,n:u64)->u64:
    start=word(s,row(n)+16)
    count=word(s,row(n)+24)
    if count>128:
        return 0
    i=0
    while i<count:
        r=ref(s,start+i)
        child=r&65535
        if r>>16!=R_body:
            return 0
        if kind(s,child)==K_FunctionDef:
            ident=word(s,row(child)+8)
            if ident>=17 and ident<=23:
                return 0
            j=0
            while j<i:
                other=ref(s,start+j)&65535
                if kind(s,other)==K_FunctionDef and word(s,row(other)+8)==ident:
                    return 0
                j=j+1
        i=i+1
    return 1
def fix(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    n=word(s,8)
    m=word(s,24)
    limit=word(s,row(n)+24)+1
    rounds=0
    while rounds<limit:
        i=1
        while i<=n:
            store(w,i-1,decision(s,o,w,i))
            i=i+1
        rounds=rounds+1
        if propagate(s,o,w,n,m)==0:
            copy_flags(w,o,n)
            return rounds
    copy_flags(w,o,n)
    return rounds
def propagate(s:readbuf,o:mutbuf,w:mutbuf,n:u64,m:u64)->u64:
    start=word(s,row(n)+16)
    count=word(s,row(n)+24)
    i=0
    while i<=m:
        store(w,n+i,byte(o,32+n+i))
        i=i+1
    i=0
    changed=0
    while i<count:
        child=ref(s,start+i)&65535
        if kind(s,child)==K_FunctionDef and byte(w,child-1)==16:
            ident=word(s,row(child)+8)
            if byte(o,32+n+ident)==0:
                store(w,n+ident,1)
                changed=1
        i=i+1
    i=0
    while i<=m:
        store(o,32+n+i,byte(w,n+i))
        i=i+1
    return changed
def copy_flags(w:mutbuf,o:mutbuf,n:u64)->u64:
    i=0
    while i<n:
        store(o,32+i,byte(w,i))
        i=i+1
    return 0
def decision(s:readbuf,o:mutbuf,w:mutbuf,i:u64)->u64:
    k=kind(s,i)
    if k==K_Name or k==K_Constant:
        return 1
    if k==K_Compare or k==K_BinOp or k==K_BoolOp or k==K_Call:
        return expr(s,o,w,i,k)
    if k==K_Return or k==K_Assign or k==K_If:
        return stmt(s,w,i,k)
    if k==K_arg:
        if scalar_name(s,one(s,i,R_annotation))!=0:
            return 4
    if k==K_arguments:
        if args_ok(s,w,i)!=0:
            return 8
    if k==K_FunctionDef:
        if func_ok(s,w,i)!=0:
            return 16
    return 0
def expr(s:readbuf,o:mutbuf,w:mutbuf,i:u64,k:u64)->u64:
    if k==K_Compare:
        if number(s,i,R_ops)==1 and has(s,w,one(s,i,R_left),1)!=0 and has(s,w,one(s,i,R_comparators),1)!=0:
            return 1
    if k==K_BinOp:
        op=kind(s,one(s,i,R_op))
        if op>=K_Add and op<=K_BitXor and has(s,w,one(s,i,R_left),1)!=0 and has(s,w,one(s,i,R_right),1)!=0:
            return 1
    if k==K_BoolOp:
        return all_flags(s,w,i,R_values,1)
    if k==K_Call:
        f=one(s,i,R_func)
        if kind(s,f)==K_Name and number(s,i,R_keywords)==0:
            ident=word(s,row(f)+8)
            if byte(o,32+word(s,8)+ident)!=0:
                return all_flags(s,w,i,R_args,1)
    return 0
def stmt(s:readbuf,w:mutbuf,i:u64,k:u64)->u64:
    if k==K_Return and has(s,w,one(s,i,R_value),1)!=0:
        return 2
    if k==K_Assign and kind(s,one(s,i,R_targets))==K_Name and has(s,w,one(s,i,R_value),1)!=0:
        return 2
    if k==K_If and has(s,w,one(s,i,R_test),1)!=0 and all_flags(s,w,i,R_body,2)!=0 and all_flags(s,w,i,R_orelse,2)!=0:
        return 2
    return 0
def args_ok(s:readbuf,w:mutbuf,i:u64)->u64:
    if number(s,i,R_defaults)!=0 or number(s,i,R_kw_defaults)!=0 or number(s,i,R_vararg)!=0 or number(s,i,R_kwarg)!=0 or number(s,i,R_kwonlyargs)!=0 or number(s,i,R_posonlyargs)!=0:
        return 0
    return all_flags(s,w,i,R_args,4)
def func_ok(s:readbuf,w:mutbuf,i:u64)->u64:
    if scalar_name(s,one(s,i,R_returns))==0 or number(s,i,R_decorator_list)!=0 or has(s,w,one(s,i,R_args),8)==0:
        return 0
    return all_flags(s,w,i,R_body,2)
def scalar_name(s:readbuf,i:u64)->u64:
    if kind(s,i)!=K_Name:
        return 0
    ident=word(s,row(i)+8)
    if ident>=1 and ident<=5 or ident>=10 and ident<=16:
        return 1
    return 0
def has(s:readbuf,w:mutbuf,i:u64,flag:u64)->u64:
    if i==0:
        return 0
    if byte(w,i-1)==flag:
        return 1
    return 0
def one(s:readbuf,i:u64,role:u64)->u64:
    at=row(i)
    start=word(s,at+16)
    count=word(s,at+24)
    found=0
    j=0
    while j<count:
        r=ref(s,start+j)
        if r>>16==role:
            if found!=0:
                return 0
            found=r&65535
        j=j+1
    return found
def number(s:readbuf,i:u64,role:u64)->u64:
    at=row(i)
    start=word(s,at+16)
    count=word(s,at+24)
    total=0
    j=0
    while j<count:
        if ref(s,start+j)>>16==role:
            total=total+1
        j=j+1
    return total
def all_flags(s:readbuf,w:mutbuf,i:u64,role:u64,flag:u64)->u64:
    at=row(i)
    start=word(s,at+16)
    count=word(s,at+24)
    j=0
    while j<count:
        r=ref(s,start+j)
        if r>>16==role and has(s,w,r&65535,flag)==0:
            return 0
        j=j+1
    return 1
def kind(s:readbuf,i:u64)->u64:
    if i==0:
        return 0
    return word(s,row(i))
def row(i:u64)->u64:
    return 64+32*(i-1)
def ref(s:readbuf,j:u64)->u64:
    return word(s,64+32*word(s,8)+8*j)
def zero(o:mutbuf,start:u64,count:u64)->u64:
    i=0
    while i<count:
        store(o,start+i,0)
        i=i+1
    return 0
def word(s:readbuf,at:u64)->u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(s,at+i)<<(8*i))
        i=i+1
    return v
def put(w:mutbuf,at:u64,v:u64)->u64:
    i=0
    while i<8:
        store(w,at+i,(v>>(8*i))&255)
        i=i+1
    return 0
'''
def generate(root,output):
    R,O=map(lambda x:Path(x).resolve(),(root,output));sys.path.insert(0,str(R))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_author_totality_frame import MAGIC,KINDS,ROLES
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            q={"MAGIC":MAGIC,"FAIL":FAIL,**{"K_"+k:v for k,v in KINDS.items()},**{"R_"+k:v for k,v in ROLES.items()}};return ast.copy_location(ast.Constant(q[n.id]),n) if n.id in q else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
     b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_author_total','functions':fs})
    if not all(len(f['params'])<=16 and all(len(b['params'])<=16 for b in f['blocks']) for f in doc['functions']):raise ValueError('original block parameter limit exceeded')
    if O.exists():raise FileExistsError(O)
    raw=render_assembly(doc).encode();p=assemble_program(raw);O.write_bytes(raw)
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"core_sha256":p.sha256,"max_block_params":max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])}

if __name__=="__main__":
    print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
