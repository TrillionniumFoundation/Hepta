"""Generate pure bounded native module/function structural ingress from exact lexer records."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from schema import LEX_MAGIC,MAGIC
FAIL=0xfffffffd
SOURCE='''
def module_plan(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid_ledger(s,o,w)==0:
        return FAIL
    count=scan_module(s,o,0)
    if count==0 or count>128 or 64+384*count>length(o):
        return FAIL
    scan_module(s,o,1)
    store_word(o,0,MAGIC)
    store_word(o,8,count)
    store_word(o,16,load_word(s,16))
    store_word(o,24,load_word(s,8))
    store_word(o,32,384)
    store_word(o,40,0)
    store_word(o,48,0)
    store_word(o,56,0)
    return 64+384*count
def token_at(i:u64)->u64:
    return 64+32*i
def kind(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i))&255
def sub(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i))>>8
def begin(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i)+8)&4294967295
def finish(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i)+8)>>32
def start_position(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i)+16)&4294967295
def end_position(s:readbuf,i:u64)->u64:
    return load_word(s,token_at(i)+16)>>32
def valid_ledger(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=LEX_MAGIC or load_word(s,24)!=32:
        return 0
    n=load_word(s,8)
    size=load_word(s,16)
    if n<2 or n>32766 or length(s)!=64+32*n or size==0 or size>1048576:
        return 0
    if load_word(s,32)!=0 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    if kind(s,0)!=10 or sub(s,0)!=0 or begin(s,0)!=0 or finish(s,0)!=0 or start_position(s,0)!=0 or end_position(s,0)!=0 or load_word(s,token_at(0)+24)!=0:
        return 0
    if kind(s,n-1)!=9 or begin(s,n-1)!=size or finish(s,n-1)!=size:
        return 0
    i=1
    prev=0
    while i<n:
        if valid_token(s,i,prev,size,n)==0:
            return 0
        prev=finish(s,i)
        i=i+1
    return 1
def valid_token(s:readbuf,i:u64,prev:u64,size:u64,n:u64)->u64:
    k=kind(s,i)
    a=sub(s,i)
    b=begin(s,i)
    e=finish(s,i)
    l=start_position(s,i)
    r=end_position(s,i)
    col=l>>16
    endcol=r>>16
    if k==0 or k>9 or b<prev or e<b or e>size or (l&65535)==0 or (l&65535)!=(r&65535) or endcol<col or endcol-col!=e-b:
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
    if k!=2 and load_word(s,token_at(i)+24)!=0:
        return 0
    if k==4 or k==7:
        if e-b!=1:
            return 0
    if k==5:
        if b==e or col!=0:
            return 0
    if k==6 or k==9:
        if b!=e:
            return 0
    if k==9 and i+1!=n or k!=9 and i+1==n:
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
def next(s:readbuf,i:u64,k:u64,a:u64)->u64:
    if match(s,i,k,a)==0:
        return 0
    return trivia(s,i+1)
def header_plan(s:readbuf,o:mutbuf,mode:u64,at:u64,start:u64)->u64:
    i=next(s,start,1,1)
    if i==0 or match(s,i,1,0)==0:
        return 0
    if mode!=0:
        store_word(o,at+8,i)
    i=trivia(s,i+1)
    i=next(s,i,3,1)
    if i==0:
        return 0
    count=0
    if match(s,i,3,2)==0:
        while i!=0:
            if count==16 or match(s,i,1,0)==0:
                return 0
            arg=i
            i=trivia(s,i+1)
            i=next(s,i,3,3)
            if i==0 or match(s,i,1,0)==0:
                return 0
            if mode!=0:
                store_word(o,at+128+16*count,arg)
                store_word(o,at+136+16*count,i)
            count=count+1
            i=trivia(s,i+1)
            if match(s,i,3,4)!=0:
                i=trivia(s,i+1)
            else:
                if match(s,i,3,2)==0:
                    return 0
                i=i+1
                return header_finish(s,o,mode,at,trivia(s,i),count)
        return 0
    return header_finish(s,o,mode,at,trivia(s,i+1),count)
def header_finish(s:readbuf,o:mutbuf,mode:u64,at:u64,i:u64,count:u64)->u64:
    i=next(s,i,3,14)
    if i==0 or match(s,i,1,0)==0:
        return 0
    if mode!=0:
        store_word(o,at+16,i)
        store_word(o,at+64,count)
    i=trivia(s,i+1)
    if match(s,i,3,3)==0:
        return 0
    if mode!=0:
        store_word(o,at+24,i)
    i=trivia(s,i+1)
    if match(s,i,4,0)==0:
        return 0
    i=trivia(s,i+1)
    if match(s,i,5,0)==0:
        return 0
    if mode!=0:
        store_word(o,at+32,i)
    return i+1
def body_plan(s:readbuf,o:mutbuf,mode:u64,at:u64,i:u64)->u64:
    n=load_word(s,8)
    depth=1
    first=0
    last=0
    while i<n:
        k=kind(s,i)
        if k==5:
            depth=depth+1
            if depth>128:
                return 0
        else:
            if k==6:
                depth=depth-1
                if depth==0:
                    if first==0:
                        return 0
                    if mode!=0:
                        store_word(o,at+40,i)
                        store_word(o,at+48,first)
                        store_word(o,at+56,last)
                        store_word(o,at+80,finish(s,last))
                        store_word(o,at+96,end_position(s,last))
                    return i+1
            else:
                if k==9 or k==1 and sub(s,i)==1:
                    return 0
                if k==1 or k==2 or k==3:
                    if first==0:
                        first=i
                    last=i
        i=i+1
    return 0
def scan_module(s:readbuf,o:mutbuf,mode:u64)->u64:
    i=trivia(s,1)
    count=0
    n=load_word(s,8)
    while i<n:
        if match(s,i,9,0)!=0:
            if i+1==n:
                return count
            return 0
        if count==128 or match(s,i,1,1)==0:
            return 0
        at=64+384*count
        if mode!=0:
            fill_range(o,at,384,0)
            store_word(o,at,i)
            store_word(o,at+72,begin(s,i))
            store_word(o,at+88,start_position(s,i))
        next_body=header_plan(s,o,mode,at,i)
        if next_body==0:
            return 0
        next_function=body_plan(s,o,mode,at,next_body)
        if next_function==0:
            return 0
        i=trivia(s,next_function)
        count=count+1
    return 0
'''
def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 constants={'LEX_MAGIC':LEX_MAGIC,'MAGIC':MAGIC,'FAIL':FAIL}
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_module_structure','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs)}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
