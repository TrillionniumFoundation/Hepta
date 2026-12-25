"""Unrolled finite pure HIA recursive-descent author expression AST planner."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from schema import MAGIC
FAIL=0xfffffffd
BASE='''
def expression_plan(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    p=trivia(s,0)
    plan=parse_0_0(s,o,0,p,0)
    if plan==0 or cursor(plan)!=load_word(s,8) or node_count(plan)==0 or node_count(plan)>128 or 64+256*node_count(plan)>length(o):
        return FAIL
    parse_0_0(s,o,1,p,0)
    store_word(o,0,MAGIC)
    store_word(o,8,node_count(plan))
    store_word(o,16,root_node(plan))
    store_word(o,24,load_word(s,8))
    store_word(o,32,load_word(s,16))
    store_word(o,40,load_word(s,24))
    store_word(o,48,256)
    store_word(o,56,0)
    return 64+256*node_count(plan)
def at_token(i:u64)->u64:
    return 64+32*i
def kind(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i))&255
def sub(s:readbuf,i:u64)->u64:
    return load_word(s,at_token(i))>>8
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<96 or length(s)>1048576 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,32)!=0 or load_word(s,40)!=0 or load_word(s,48)!=0 or load_word(s,56)!=0:
        return 0
    n=load_word(s,8)
    base=load_word(s,16)
    size=load_word(s,24)
    if n==0 or n>128 or base==0 or base>32766 or base+n>32766 or size==0 or size>1048576 or length(s)!=64+32*n:
        return 0
    p=0
    prev=0
    while p<n:
        if valid_token(s,p,prev,size)==0:
            return 0
        prev=load_word(s,at_token(p)+8)>>32
        p=p+1
    return 1
def valid_token(s:readbuf,p:u64,prev:u64,size:u64)->u64:
    k=kind(s,p)
    a=sub(s,p)
    b=load_word(s,at_token(p)+8)&4294967295
    e=load_word(s,at_token(p)+8)>>32
    l=load_word(s,at_token(p)+16)&4294967295
    r=load_word(s,at_token(p)+16)>>32
    if (k==0 or k>3 and k!=7 and k!=8) or b<prev or e<=b or e>size or (l&65535)==0 or (l&65535)!=(r&65535) or (r>>16)<(l>>16) or (r>>16)-(l>>16)!=e-b:
        return 0
    if k==1:
        if a!=0 and a<6 or a>9:
            return 0
    else:
        if k==2:
            if a<1 or a>2:
                return 0
        else:
            if k==3:
                if a<1 or a>20 or a==3 or a==5 or a==14:
                    return 0
            else:
                if a!=0:
                    return 0
    if k!=2 and load_word(s,at_token(p)+24)!=0:
        return 0
    return 1
def trivia(s:readbuf,p:u64)->u64:
    n=load_word(s,8)
    while p<n and (kind(s,p)==7 or kind(s,p)==8):
        p=p+1
    return p
def match(s:readbuf,p:u64,k:u64,a:u64)->u64:
    if p<load_word(s,8) and kind(s,p)==k and sub(s,p)==a:
        return 1
    return 0
def cursor(x:u64)->u64:
    return x&255
def node_count(x:u64)->u64:
    return (x>>8)&255
def root_node(x:u64)->u64:
    return (x>>16)&255
def outer_start(x:u64)->u64:
    return (x>>24)&255
def outer_end(x:u64)->u64:
    return (x>>32)&255
def result(p:u64,n:u64,r:u64,a:u64,b:u64)->u64:
    if n==0 or n>128 or r==0 or r>n or p>128 or a>127 or b>127 or b<a:
        return 0
    return p+(n<<8)+(r<<16)+(a<<24)+(b<<32)
def row_at(id:u64)->u64:
    return 64+256*(id-1)
def new_node(s:readbuf,o:mutbuf,mode:u64,id:u64,k:u64,op:u64,first:u64,last:u64,leaf:u64)->u64:
    if mode!=0:
        at=row_at(id)
        base=load_word(s,16)
        fill_range(o,at,256,0)
        store_word(o,at,k)
        store_word(o,at+8,op)
        store_word(o,at+16,base+first)
        store_word(o,at+24,base+last)
        if leaf!=255:
            store_word(o,at+32,base+leaf)
    return id
def child(o:mutbuf,mode:u64,id:u64,i:u64,v:u64)->u64:
    if mode!=0:
        store_word(o,row_at(id)+48+8*i,v)
    return 1
def node_finish(s:readbuf,o:mutbuf,mode:u64,id:u64,end:u64,n:u64)->u64:
    if mode!=0:
        store_word(o,row_at(id)+24,load_word(s,16)+end)
        store_word(o,row_at(id)+40,n)
    return id
def binary(s:readbuf,o:mutbuf,mode:u64,x:u64,y:u64,k:u64,op:u64)->u64:
    if x==0 or y==0:
        return 0
    n=node_count(y)+1
    if n>128:
        return 0
    new_node(s,o,mode,n,k,op,outer_start(x),outer_end(y),255)
    child(o,mode,n,0,root_node(x))
    child(o,mode,n,1,root_node(y))
    node_finish(s,o,mode,n,outer_end(y),2)
    return result(cursor(y),n,n,outer_start(x),outer_end(y))
'''

def body(depth,level):
 name=f'parse_{depth}_{level}';tight=f'parse_{depth}_{level+1}';head=f'def {name}(s:readbuf,o:mutbuf,mode:u64,p:u64,n:u64)->u64:\n'
 if level in (0,1):
  op=7 if level==0 else 6
  return head+f'''    x={tight}(s,o,mode,p,n)
    if x==0:
        return 0
    p=cursor(x)
    if match(s,p,1,{op})==0:
        return x
    parent=node_count(x)+1
    if parent>128:
        return 0
    first=outer_start(x)
    last=outer_end(x)
    new_node(s,o,mode,parent,5,{op},first,last,255)
    child(o,mode,parent,0,root_node(x))
    count=parent
    args=1
    while match(s,p,1,{op})!=0:
        if args==16:
            return 0
        y={tight}(s,o,mode,trivia(s,p+1),count)
        if y==0:
            return 0
        child(o,mode,parent,args,root_node(y))
        args=args+1
        count=node_count(y)
        p=cursor(y)
        last=outer_end(y)
    node_finish(s,o,mode,parent,last,args)
    return result(p,count,parent,first,last)
'''
 if level==2:
  cond=' or '.join(f'match(s,p,3,{k})!=0' for k in (12,13,15,16,17,18))
  return head+f'''    x={tight}(s,o,mode,p,n)
    if x==0:
        return 0
    p=cursor(x)
    if {cond}:
        op=sub(s,p)
        y={tight}(s,o,mode,trivia(s,p+1),node_count(x))
        if y==0:
            return 0
        p=cursor(y)
        if {cond}:
            return 0
        return binary(s,o,mode,x,y,4,op)
    return x
'''
 if level<9:
  codes={3:(10,),4:(11,),5:(9,),6:(19,20),7:(6,7),8:(8,)}[level];cond=' or '.join(f'match(s,p,3,{k})!=0' for k in codes)
  return head+f'''    x={tight}(s,o,mode,p,n)
    if x==0:
        return 0
    p=cursor(x)
    while {cond}:
        op=sub(s,p)
        y={tight}(s,o,mode,trivia(s,p+1),node_count(x))
        if y==0:
            return 0
        x=binary(s,o,mode,x,y,3,op)
        if x==0:
            return 0
        p=cursor(x)
    return x
'''
 # primary: original direct name calls only and bounded deeper grouping.
 deeper=f'parse_{depth+1}_0';call=f'call_{depth}'
 common=head+'''    if p>=load_word(s,8) or n>=128:
        return 0
    k=kind(s,p)
    a=sub(s,p)
    if k==1 and a==0:
        id=n+1
        new_node(s,o,mode,id,1,0,p,p,p)
        q=trivia(s,p+1)
        if match(s,q,3,1)!=0:
'''
 if depth==4:common+='            return 0\n'
 else:common+=f'            return {call}(s,o,mode,p,q,id)\n'
 common+='''        return result(q,id,id,p,p)
    if k==2 or k==1 and (a==8 or a==9):
        id=n+1
        tag=a
        if k==1:
            tag=3
        new_node(s,o,mode,id,2,tag,p,p,p)
        return result(trivia(s,p+1),id,id,p,p)
    if match(s,p,3,1)!=0:
'''
 if depth==4:common+='        return 0\n'
 else:common+=f'''        x={deeper}(s,o,mode,trivia(s,p+1),n)
        if x==0:
            return 0
        close=cursor(x)
        if match(s,close,3,2)==0:
            return 0
        return result(trivia(s,close+1),node_count(x),root_node(x),p,close)
'''
 common+='    return 0\n'
 if depth<4:
  common+=f'''def {call}(s:readbuf,o:mutbuf,mode:u64,first:u64,open:u64,func:u64)->u64:
    id=func+1
    if id>128:
        return 0
    new_node(s,o,mode,id,6,0,first,open,255)
    child(o,mode,id,0,func)
    p=trivia(s,open+1)
    count=id
    args=1
    if match(s,p,3,2)==0:
        while p<load_word(s,8):
            if args==17:
                return 0
            x={deeper}(s,o,mode,p,count)
            if x==0:
                return 0
            child(o,mode,id,args,root_node(x))
            args=args+1
            count=node_count(x)
            p=cursor(x)
            if match(s,p,3,4)!=0:
                p=trivia(s,p+1)
            else:
                if match(s,p,3,2)==0:
                    return 0
                node_finish(s,o,mode,id,p,args)
                return result(trivia(s,p+1),count,id,first,p)
        return 0
    node_finish(s,o,mode,id,p,args)
    return result(trivia(s,p+1),count,id,first,p)
'''
 return common

def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 constants={'MAGIC':MAGIC,'FAIL':FAIL};src=BASE+'\n'+'\n'.join(body(d,p) for d in range(5) for p in range(10))
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(src))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_expression_ast','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks']) for f in doc['functions']),'core_operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
