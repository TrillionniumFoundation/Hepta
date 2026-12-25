"""Generate the independent pure HIA typed AST operation plan. No effect execution."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
FAIL=0xfffffffd
SOURCE='''
def plan(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    op=opcode(s)
    if op==0:
        return FAIL
    t=result(s,op)
    post=postcast(op)
    n=load_word(s,24)
    store_word(o,0,MAGIC)
    store_word(o,8,op)
    store_word(o,16,t)
    store_word(o,24,post)
    store_word(o,32,n)
    i=0
    while i<16:
        c=0
        if i<n:
            c=conversion(s,op,i)
        store_word(o,40+8*i,c)
        i=i+1
    store_word(o,168,0)
    store_word(o,176,0)
    return 184
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)!=392 or length(o)<184 or length(o)>256 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC:
        return 0
    n=load_word(s,24)
    present=load_word(s,32)
    sn=load_word(s,40)
    rt=load_word(s,48)
    size=load_word(s,56)
    k=load_word(s,8)
    if n>16 or present>1 or sn>16 or rt>16 or size>64 or k<1 or k>3:
        return 0
    if present==0 and (sn!=0 or rt!=0) or present==1 and rt==0:
        return 0
    if k!=3 and (size!=0 or present!=0):
        return 0
    i=0
    while i<64:
        c=byte(s,72+i)
        if i<size:
            if namebyte(c,i)==0:
                return 0
        else:
            if c!=0:
                return 0
        i=i+1
    i=0
    while i<16:
        a=arg(s,i)
        b=formal(s,i)
        if i<n and (a==0 or a>16) or i>=n and a!=0:
            return 0
        if i<sn and (b==0 or b>16) or i>=sn and b!=0:
            return 0
        i=i+1
    return 1
def namebyte(c:u64,i:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95 or i!=0 and c>=48 and c<=57:
        return 1
    return 0
def arg(s:readbuf,i:u64)->u64:
    return load_word(s,136+8*i)
def formal(s:readbuf,i:u64)->u64:
    return load_word(s,264+8*i)
def integer(t:u64)->u64:
    if t>=1 and t<=4 or t>=10 and t<=15:
        return 1
    return 0
def scalar(t:u64)->u64:
    if integer(t)!=0 or t==5:
        return 1
    return 0
def readable(t:u64)->u64:
    if t==6 or t==7 or t==8:
        return 1
    return 0
def writable(t:u64)->u64:
    if t==7 or t==8:
        return 1
    return 0
def opcode(s:readbuf)->u64:
    k=load_word(s,8)
    oid=load_word(s,16)
    n=load_word(s,24)
    flags=load_word(s,64)
    if k==1:
        if n==2 and flags==0 and oid>=1 and oid<=8 and integer(arg(s,0))!=0 and integer(arg(s,1))!=0:
            if oid>=7 or arg(s,0)==arg(s,1):
                return oid
        return 0
    if k==2:
        if n==2 and flags==1 and oid>=1 and oid<=6 and scalar(arg(s,0))!=0 and arg(s,0)==arg(s,1):
            return 8+oid
        return 0
    if oid!=0 or flags!=0 or load_word(s,56)==0:
        return 0
    return callop(s,n)
def name(s:readbuf,n:u64,a:u64,b:u64)->u64:
    if load_word(s,56)==n and load_word(s,72)==a and load_word(s,80)==b:
        return 1
    return 0
def callop(s:readbuf,n:u64)->u64:
    if name(s,6,LENGTH,0)!=0:
        if n==1 and readable(arg(s,0))!=0:
            return 15
        return 0
    if name(s,4,BYTE,0)!=0:
        if n==2 and readable(arg(s,0))!=0 and integer(arg(s,1))!=0:
            return 16
        return 0
    if name(s,5,STORE,0)!=0:
        if n==3 and writable(arg(s,0))!=0 and integer(arg(s,1))!=0 and integer(arg(s,2))!=0:
            return 17
        return 0
    if name(s,9,LOADWORD,LOADWORDTAIL)!=0:
        if n==2 and readable(arg(s,0))!=0 and integer(arg(s,1))!=0:
            return 18
        return 0
    if name(s,10,STOREWORD,STOREWORDTAIL)!=0:
        if n==3 and writable(arg(s,0))!=0 and integer(arg(s,1))!=0 and integer(arg(s,2))!=0:
            return 19
        return 0
    if name(s,10,FILLRANGE,FILLRANGETAIL)!=0:
        if n==4 and writable(arg(s,0))!=0 and integer(arg(s,1))!=0 and integer(arg(s,2))!=0 and integer(arg(s,3))!=0:
            return 20
        return 0
    if name(s,6,CHOOSE,0)!=0:
        if n==3 and arg(s,0)==5 and scalar(arg(s,1))!=0 and arg(s,1)==arg(s,2):
            return 21
        return 0
    if load_word(s,32)!=1 or load_word(s,40)!=n:
        return 0
    i=0
    while i<n:
        a=arg(s,i)
        b=formal(s,i)
        if a!=b and (integer(a)==0 or integer(b)==0):
            return 0
        i=i+1
    return 22
def result(s:readbuf,op:u64)->u64:
    if op<=8:
        return arg(s,0)
    if op<=14:
        return 5
    if op==15:
        return 2
    if op==16:
        return 4
    if op==18:
        return 1
    if op==21:
        return arg(s,1)
    if op==22:
        return load_word(s,48)
    return 0
def postcast(op:u64)->u64:
    if op==15 or op==16:
        return 1
    return 0
def conversion(s:readbuf,op:u64,i:u64)->u64:
    t=0
    if op==16 or op==17 or op==18 or op==19 or op==20:
        if i==1:
            t=2
        if op==17 and i==2:
            t=4
        if op==19 and i==2:
            t=1
        if op==20 and i==2:
            t=2
        if op==20 and i==3:
            t=4
    if op==22:
        t=formal(s,i)
    if t==arg(s,i):
        return 0
    return t
'''
def generate(root,output):
    R,O=map(lambda x:Path(x).resolve(),(root,output));sys.path.insert(0,str(R))
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_author_expression_plan_frame import MAGIC
    constants={'MAGIC':MAGIC,'FAIL':FAIL}
    for k,n in [('LENGTH','length'),('BYTE','byte'),('STORE','store'),('LOADWORD','load_word'),('STOREWORD','store_word'),('FILLRANGE','fill_range'),('CHOOSE','choose')]:
        b=n.encode();constants[k]=int.from_bytes(b[:8],'little');constants[k+'TAIL']=int.from_bytes(b[8:],'little')
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_author_expression_plan','functions':fs})
    mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks'])
    if mx>16 or any(len(f['params'])>16 for f in doc['functions']):raise ValueError('original block parameter limit exceeded')
    if O.exists():raise FileExistsError(O)
    raw=render_assembly(doc).encode();p=assemble_program(raw);O.write_bytes(raw)
    return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'max_block_params':mx}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
