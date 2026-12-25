"""Pure HIA body statement/control structure plan from exact Stage B1 token ranges."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from schema import MAGIC
FAIL=0xfffffffd
SOURCE='''
def statement_structure(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if ingress(s,o,w)==0:
        return FAIL
    count=scan(s,o,0)
    if count==0 or count>512 or 64+128*count>length(o):
        return FAIL
    scan(s,o,1)
    store_word(o,0,MAGIC)
    store_word(o,8,count)
    store_word(o,16,load_word(s,8))
    store_word(o,24,load_word(s,16))
    store_word(o,32,128)
    store_word(o,40,0)
    store_word(o,48,0)
    store_word(o,56,0)
    return 64+128*count
def at_token(i:u64)->u64:
    return 64+32*i
def kind(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i))&255
def sub(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i))>>8
def start(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i)+8)&4294967295
def end(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i)+8)>>32
def startpos(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i)+16)&4294967295
def endpos(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i)+16)>>32
def ingress(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,32)!=0 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    n=load_word(s,8)
    base=load_word(s,16)
    size=load_word(s,24)
    if n<2 or n>2048 or base==0 or base>32766 or base+n>32766 or size==0 or size>1048576 or length(s)!=64+32*n:
        return 0
    if kind(s,0)!=5 or kind(s,n-1)!=6:
        return 0
    i=0
    prev=0
    while i<n:
        if token_valid(s,i,prev,size)==0:
            return 0
        prev=end(s,i)
        i=i+1
    return 1
def token_valid(s:readbuf,i:u64,prev:u64,size:u64)->u64:
    k=kind(s,i)
    a=sub(s,i)
    b=start(s,i)
    e=end(s,i)
    l=startpos(s,i)
    r=endpos(s,i)
    if k==0 or k>8 or b<prev or e<b or e>size or (l&65535)==0 or (l&65535)!=(r&65535) or (r>>16)<(l>>16) or (r>>16)-(l>>16)!=e-b:
        return 0
    if k==1:
        if a>9 or b==e:
            return 0
    else:
        if k==2:
            if a<1 or a>2 or b==e:
                return 0
        else:
            if k==3:
                if a<1 or a>20 or b==e:
                    return 0
            else:
                if a!=0:
                    return 0
    if k!=2 and load_word(s,at_token(i)+24)!=0:
        return 0
    if k==4 or k==7:
        if e-b!=1:
            return 0
    if k==5:
        if b==e or l>>16!=0:
            return 0
    if k==6 and b!=e:
        return 0
    return 1
def trivia(s:readbuf,i:u64)->u64:
    n=load_word(s,8)
    while i<n and (kind(s,i)==7 or kind(s,i)==8):
        i=i+1
    return i
def match(s:readbuf,i:u64,k:u64,a:u64)->u64:
    if i<load_word(s,8) and kind(s,i)==k and sub(s,i)==a:
        return 1
    return 0
def stack_top(low:u64,high:u64,d:u64)->u64:
    if d==0:
        return 0
    if d<=5:
        return (low>>(12*(d-1)))&4095
    return (high>>(12*(d-6)))&4095
def line_plan(s:readbuf,o:mutbuf,mode:u64,at:u64,i:u64)->u64:
    if kind(s,i)!=1:
        return 0
    subcode=sub(s,i)
    e=trivia(s,i+1)
    target=0
    k=0
    if subcode==2:
        k=2
    else:
        if subcode==3:
            k=4
        else:
            if subcode==5:
                k=5
            else:
                if subcode==4:
                    k=6
                else:
                    if subcode!=0:
                        return 0
                    if match(s,e,3,5)!=0:
                        k=1
                        target=i
                        e=trivia(s,e+1)
                    else:
                        if match(s,e,3,1)==0:
                            return 0
                        k=3
                        e=i
    return finish_line(s,o,mode,at,i,k,e,target)
def finish_line(s:readbuf,o:mutbuf,mode:u64,at:u64,i:u64,k:u64,e:u64,target:u64)->u64:
    n=load_word(s,8)
    j=i
    last=0
    previous=0
    while j<n and kind(s,j)!=4:
        t=kind(s,j)
        if t==5 or t==6:
            return 0
        if t<=3:
            previous=last
            last=j
        j=j+1
    if j>=n or last==0:
        return 0
    expr_end=last
    if k==4 or k==5 or k==6:
        if match(s,last,3,3)==0:
            return 0
        expr_end=previous
    if k==6:
        if previous!=i or e!=last:
            return 0
        e=0
        expr_end=0
    else:
        if e>expr_end or e==0:
            return 0
    if mode!=0:
        write_line_fields(s,o,at,i,k,last,e,expr_end,target,j)
    return j+1+(k<<12)
def write_line_fields(s:readbuf,o:mutbuf,at:u64,i:u64,k:u64,last:u64,e:u64,expr_end:u64,target:u64,j:u64)->u64:
    base=load_word(s,16)
    store_word(o,at,k)
    store_word(o,at+8,base+i)
    store_word(o,at+16,base+last)
    if e!=0:
        store_word(o,at+24,base+e)
        store_word(o,at+32,base+expr_end)
    if target!=0:
        store_word(o,at+40,base+target)
    store_word(o,at+48,base+j)
    store_word(o,at+88,start(s,i))
    store_word(o,at+96,end(s,last))
    store_word(o,at+104,startpos(s,i))
    store_word(o,at+112,endpos(s,last))
    return 1
def scan(s:readbuf,o:mutbuf,mode:u64)->u64:
    n=load_word(s,8)
    i=trivia(s,1)
    depth=0
    low=0
    high=0
    count=0
    pending=0
    eligible=0
    while i<n:
        k=kind(s,i)
        if pending!=0:
            if k!=5 or depth==10:
                return 0
            depth=depth+1
            if depth<=5:
                low=low|(pending<<(12*(depth-1)))
            else:
                high=high|(pending<<(12*(depth-6)))
            pending=0
            eligible=0
            i=trivia(s,i+1)
        else:
            if k==6:
                if depth==0:
                    if i+1==n:
                        return count
                    return 0
                code=stack_top(low,high,depth)
                if depth<=5:
                    low=low^(code<<(12*(depth-1)))
                else:
                    high=high^(code<<(12*(depth-6)))
                depth=depth-1
                eligible=0
                if code&3==1:
                    eligible=code>>2
                i=trivia(s,i+1)
            else:
                if count==512 or k==5:
                    return 0
                at=64+128*count
                if mode!=0:
                    fill_range(o,at,128,0)
                plan=line_plan(s,o,mode,at,i)
                if plan==0:
                    return 0
                statement=plan>>12
                owner=stack_top(low,high,depth)
                if mode!=0:
                    store_word(o,at+56,owner>>2)
                    store_word(o,at+64,owner&3)
                    store_word(o,at+72,depth)
                if statement==6:
                    if eligible==0:
                        return 0
                    pending=eligible*4+2
                    if mode!=0:
                        store_word(o,at+80,eligible)
                else:
                    if statement==4:
                        pending=(count+1)*4+1
                    if statement==5:
                        pending=(count+1)*4+3
                eligible=0
                count=count+1
                i=trivia(s,plan&4095)
    return 0
'''
def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 constants={'MAGIC':MAGIC,'FAIL':FAIL}
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_statement_structure','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs)}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
