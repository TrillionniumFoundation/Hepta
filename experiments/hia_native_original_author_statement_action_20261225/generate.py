"""Pure HIA original-author static statement classification; no runtime condition evaluation."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from schema import MAGIC
FAIL=0xfffffffd
def words(s):
 b=s.encode('ascii');return int.from_bytes(b[:8],'little'),int.from_bytes(b[8:],'little')
CONSTS={'MAGIC':MAGIC,'FAIL':FAIL,'EXMAGIC':int.from_bytes(b'HIAEXP02','little')}
for n,s in [('GUARD','guard_failure'),('FAILNAME','fail'),('BOOL','bool'),('MUT','mutbuf'),('U64','u64')]:CONSTS[n+'LO'],CONSTS[n+'HI']=words(s)
SOURCE='''
def classify(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    p=plan(s)
    if p==0:
        return FAIL
    emit(s,o,p)
    return 128

def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def ta(s:readbuf)->u64:
    return 128+h(s,5)
def ma(s:readbuf)->u64:
    return ta(s)+40*h(s,6)
def sa(s:readbuf)->u64:
    return ma(s)+384*h(s,7)
def ca(s:readbuf)->u64:
    return sa(s)+128*h(s,8)
def ga(s:readbuf)->u64:
    return ca(s)+32*h(s,9)
def fa(s:readbuf)->u64:
    return ga(s)+h(s,10)
def ea(s:readbuf)->u64:
    return fa(s)+h(s,11)
def pa(s:readbuf)->u64:
    return ea(s)+48*h(s,12)
def sr(s:readbuf,i:u64)->u64:
    return sa(s)+128*(i-1)
def sk(s:readbuf,i:u64)->u64:
    if i==0:
        return 0
    return load_word(s,sr(s,i))
def sw(s:readbuf,i:u64,j:u64)->u64:
    return load_word(s,sr(s,i)+8*j)
def token_at(s:readbuf,t:u64)->u64:
    lo=0
    hi=h(s,6)
    while lo<hi:
        mid=(lo+hi)>>1
        p=ta(s)+40*mid
        id=load_word(s,p)
        if id==t:
            return p+8
        if id<t:
            lo=mid+1
        else:
            hi=mid
    return 0
def name_token(s:readbuf,t:u64)->u64:
    p=token_at(s,t)
    if p==0:
        return 0
    if load_word(s,p)!=1:
        return 0
    return p
def literal(s:readbuf,t:u64,n:u64,lo:u64,hi:u64)->u64:
    p=name_token(s,t)
    if p==0:
        return 0
    span=load_word(s,p+8)
    a=span&4294967295
    b=span>>32
    if b-a!=n:
        return 0
    i=0
    while i<n:
        val=lo
        if i>=8:
            val=hi
        if byte(s,128+a+i)!=((val>>(8*(i&7)))&255):
            return 0
        i=i+1
    return 1
def equal_bytes(s:readbuf,a:u64,b:u64,n:u64)->u64:
    i=0
    while i<n:
        if byte(s,a+i)!=byte(s,b+i):
            return 0
        i=i+1
    return 1
def names_equal(s:readbuf,a:u64,b:u64)->u64:
    x=name_token(s,a)
    y=name_token(s,b)
    if x==0 or y==0:
        return 0
    p=load_word(s,x+8)
    q=load_word(s,y+8)
    n=(p>>32)-(p&4294967295)
    if n!=(q>>32)-(q&4294967295):
        return 0
    return equal_bytes(s,128+(p&4294967295),128+(q&4294967295),n)
def env_find(s:readbuf,t:u64)->u64:
    x=name_token(s,t)
    if x==0:
        return 0
    p=load_word(s,x+8)
    n=(p>>32)-(p&4294967295)
    i=0
    while i<h(s,12):
        e=ea(s)+48*i
        if load_word(s,e+8)==n and equal_bytes(s,128+(p&4294967295),pa(s)+load_word(s,e),n)!=0:
            return e
        i=i+1
    return 0
def env_mut(s:readbuf,e:u64)->u64:
    if e==0:
        return 0
    if load_word(s,e+40)!=6:
        return 0
    p=pa(s)+load_word(s,e+32)
    i=0
    while i<6:
        if byte(s,p+i)!=((MUTLO>>(8*i))&255):
            return 0
        i=i+1
    return 1
def graph_cat(s:readbuf,i:u64)->u64:
    lo=0
    hi=h(s,9)
    while lo<hi:
        mid=(lo+hi)>>1
        p=ca(s)+32*mid
        id=load_word(s,p)
        if id==i:
            return p
        if id<i:
            lo=mid+1
        else:
            hi=mid
    return 0
def graph(s:readbuf,i:u64)->u64:
    p=graph_cat(s,i)
    if p==0:
        return 0
    return ga(s)+load_word(s,p+8)
def root(s:readbuf,g:u64)->u64:
    return load_word(s,g+16)
def node(s:readbuf,g:u64,i:u64)->u64:
    return g+64+256*(i-1)
def nw(s:readbuf,g:u64,i:u64,j:u64)->u64:
    return load_word(s,node(s,g,i)+8*j)
def flag_id(s:readbuf,i:u64)->u64:
    p=graph_cat(s,i)
    return load_word(s,p+24)
def flag(s:readbuf,i:u64)->u64:
    if i==0:
        return 0
    id=flag_id(s,i)
    if byte(s,fa(s)+id-1)==1:
        return 1
    return 0
def singleton(s:readbuf,owner:u64,branch:u64)->u64:
    result=0
    i=owner+1
    while i<=h(s,8):
        if sk(s,i)!=6 and sw(s,i,7)==owner and sw(s,i,8)==branch:
            if result!=0:
                return 0
            result=i
        i=i+1
    return result
def has_else(s:readbuf,owner:u64)->u64:
    i=owner+1
    while i<=h(s,8):
        if sk(s,i)==6 and sw(s,i,10)==owner:
            return 1
        i=i+1
    return 0
def next_sibling(s:readbuf,row:u64)->u64:
    i=row+1
    while i<=h(s,8):
        if sk(s,i)!=6 and sw(s,i,7)==sw(s,row,7) and sw(s,i,8)==sw(s,row,8):
            return i
        i=i+1
    return 0
def guard_signature(s:readbuf)->u64:
    current=ma(s)+384*(h(s,2)-1)
    if literal(s,load_word(s,current+8),13,GUARDLO,GUARDHI)!=0:
        return 0
    count=0
    i=0
    while i<h(s,7):
        p=ma(s)+384*i
        if literal(s,load_word(s,p+8),13,GUARDLO,GUARDHI)!=0:
            if load_word(s,p+64)!=3 or literal(s,load_word(s,p+16),3,U64LO,U64HI)==0:
                return 0
            if literal(s,load_word(s,p+136),4,BOOLLO,BOOLHI)==0 or literal(s,load_word(s,p+152),6,MUTLO,MUTHI)==0 or literal(s,load_word(s,p+168),3,U64LO,U64HI)==0:
                return 0
            count=count+1
        i=i+1
    if count==1:
        return 1
    return 0
def guard(s:readbuf,i:u64)->u64:
    if sk(s,i)!=3 or guard_signature(s)==0:
        return 0
    g=graph(s,i)
    r=root(s,g)
    if nw(s,g,r,0)!=6 or nw(s,g,r,5)!=3:
        return 0
    f=nw(s,g,r,6)
    a=nw(s,g,r,7)
    b=nw(s,g,r,8)
    if nw(s,g,f,0)!=1 or literal(s,nw(s,g,f,4),4,FAILNAMELO,FAILNAMEHI)==0 or nw(s,g,a,0)!=1 or nw(s,g,b,0)!=2 or nw(s,g,b,1)==3:
        return 0
    e=env_find(s,nw(s,g,a,4))
    if e==0:
        return 2
    return env_mut(s,e)
def result(a:u64,b:u64,c:u64,q:u64,r:u64)->u64:
    return a+(b<<8)+(c<<18)+(q<<28)+(r<<38)
def plan(s:readbuf)->u64:
    i=h(s,3)
    k=sk(s,i)
    if h(s,1)==2:
        if k!=5:
            return 0
        if h(s,4)==0:
            return result(10,0,0,0,0)
        return result(11,0,0,0,0)
    if h(s,4)!=0:
        return result(1,0,0,0,0)
    if k==1:
        return result(2,0,0,0,0)
    if k==3:
        return result(3,0,0,0,0)
    if k==2:
        return result(4,0,0,0,0)
    if k==5:
        return result(9,0,0,0,0)
    if k!=4:
        return 0
    arm=singleton(s,i,1)
    other=singleton(s,i,2)
    els=has_else(s,i)
    if els==0 and arm!=0:
        gs=guard(s,arm)
        if gs==2:
            return 0
        if gs==1:
            return result(5,arm,0,0,0)
    if sk(s,arm)==1 and env_find(s,sw(s,arm,5))!=0:
        if flag(s,arm)!=0:
            if els==0:
                return result(6,arm,0,arm,0)
            if sk(s,other)==1 and names_equal(s,sw(s,arm,5),sw(s,other,5))!=0:
                if flag(s,other)!=0:
                    return result(6,arm,other,arm,other)
                return result(8,0,0,arm,other)
        return result(8,0,0,arm,0)
    fallback=other
    if els==0:
        fallback=next_sibling(s,i)
    if sk(s,arm)==2 and sk(s,fallback)==2:
        if flag(s,arm)!=0:
            if flag(s,fallback)!=0:
                return result(7,arm,fallback,arm,fallback)
            return result(8,0,0,arm,fallback)
        return result(8,0,0,arm,0)
    return result(8,0,0,0,0)
def emit(s:readbuf,o:mutbuf,p:u64)->u64:
    a=p&255
    arm=(p>>8)&1023
    other=(p>>18)&1023
    q1=(p>>28)&1023
    q2=(p>>38)&1023
    i=h(s,3)
    fill_range(o,0,128,0)
    store_word(o,0,MAGIC)
    store_word(o,8,a)
    store_word(o,16,i)
    store_word(o,24,arm)
    store_word(o,32,other)
    if a==2:
        store_word(o,40,sw(s,i,5))
    if a==6:
        store_word(o,40,sw(s,arm,5))
    if q1!=0:
        store_word(o,48,1)
        store_word(o,56,flag_id(s,q1))
        store_word(o,64,flag(s,q1))
    if q2!=0:
        store_word(o,48,2)
        store_word(o,72,flag_id(s,q2))
        store_word(o,80,flag(s,q2))
    if a==5:
        g=graph(s,arm)
        r=root(s,g)
        store_word(o,88,nw(s,g,r,7))
        store_word(o,96,nw(s,g,r,8))
    return 128
'''
SOURCE+='''
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)<128 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if h(s,0)!=MAGIC or h(s,1)==0 or h(s,1)>2 or h(s,4)>1 or h(s,14)!=0 or h(s,15)!=0:
        return 0
    if h(s,5)==0 or h(s,5)>1048576 or h(s,6)==0 or h(s,6)>32766 or h(s,7)==0 or h(s,7)>128:
        return 0
    if h(s,2)==0 or h(s,2)>h(s,7) or h(s,8)==0 or h(s,8)>512 or h(s,3)==0 or h(s,3)>h(s,8):
        return 0
    if h(s,9)==0 or h(s,9)>h(s,8) or h(s,10)>1048576 or h(s,11)==0 or h(s,11)>24576 or h(s,12)>256 or h(s,13)>98304:
        return 0
    if pa(s)+h(s,13)!=length(s):
        return 0
    if valid_tokens(s)==0 or valid_headers(s)==0 or valid_statements(s)==0 or valid_catalog(s)==0 or valid_flags(s)==0 or valid_env(s)==0:
        return 0
    if sk(s,h(s,3))==6:
        return 0
    return 1
def valid_tokens(s:readbuf)->u64:
    i=0
    prev=0
    while i<h(s,6):
        p=ta(s)+40*i
        t=load_word(s,p)
        k=load_word(s,p+8)&255
        sub=load_word(s,p+8)>>8
        span=load_word(s,p+16)
        if t<=prev or t>32766 or k==0 or k>10 or (span&4294967295)>span>>32 or span>>32>h(s,5):
            return 0
        if k==1 and sub>9 or k==2 and (sub==0 or sub>2) or k==3 and (sub==0 or sub>20) or k>=4 and sub!=0:
            return 0
        if k!=2 and load_word(s,p+32)!=0:
            return 0
        if k==1 and (span&4294967295)==span>>32:
            return 0
        prev=t
        i=i+1
    return 1
def valid_headers(s:readbuf)->u64:
    i=0
    prev=0
    while i<h(s,7):
        p=ma(s)+384*i
        t=load_word(s,p)
        n=load_word(s,p+64)
        if t<=prev or n>16 or load_word(s,p+72)>load_word(s,p+80) or load_word(s,p+80)>h(s,5):
            return 0
        if name_token(s,load_word(s,p+8))==0 or name_token(s,load_word(s,p+16))==0 or load_word(s,p+104)!=0 or load_word(s,p+112)!=0 or load_word(s,p+120)!=0:
            return 0
        j=0
        while j<n:
            if name_token(s,load_word(s,p+128+16*j))==0 or name_token(s,load_word(s,p+136+16*j))==0:
                return 0
            j=j+1
        j=16+2*n
        while j<48:
            if load_word(s,p+8*j)!=0:
                return 0
            j=j+1
        prev=t
        i=i+1
    return 1
def valid_statement(s:readbuf,i:u64)->u64:
    k=sk(s,i)
    a=sw(s,i,1)
    b=sw(s,i,2)
    parent=sw(s,i,7)
    branch=sw(s,i,8)
    x=sw(s,i,3)
    y=sw(s,i,4)
    target=sw(s,i,5)
    attach=sw(s,i,10)
    if k==0 or k>6 or a==0 or a>b or token_at(s,a)==0 or token_at(s,b)==0 or parent>=i or sw(s,i,9)>7 or sw(s,i,15)!=0:
        return 0
    if parent==0:
        if branch!=0:
            return 0
    else:
        pk=sk(s,parent)
        if pk==4:
            if branch<1 or branch>2:
                return 0
        else:
            if pk!=5 or branch!=3:
                return 0
    if k==6:
        if x!=0 or y!=0 or target!=0 or attach==0 or attach>=i or sk(s,attach)!=4 or sw(s,attach,7)!=parent or sw(s,attach,8)!=branch:
            return 0
    else:
        if attach!=0 or x<a or y<x or y>b or token_at(s,x)==0 or token_at(s,y)==0:
            return 0
        if k==1:
            if target<a or target>b or name_token(s,target)==0:
                return 0
        else:
            if target!=0:
                return 0
    return 1
def valid_statements(s:readbuf)->u64:
    i=1
    expressions=0
    while i<=h(s,8):
        if valid_statement(s,i)==0:
            return 0
        if sk(s,i)!=6:
            expressions=expressions+1
        i=i+1
    if expressions!=h(s,9):
        return 0
    return 1
def valid_node_kind(s:readbuf,g:u64,i:u64)->u64:
    k=nw(s,g,i,0)
    op=nw(s,g,i,1)
    a=nw(s,g,i,2)
    b=nw(s,g,i,3)
    leaf=nw(s,g,i,4)
    c=nw(s,g,i,5)
    if k==1:
        if op==0 and c==0 and leaf==a and leaf==b and name_token(s,leaf)!=0:
            return 1
        return 0
    if k==2:
        if c!=0 or leaf!=a or leaf!=b:
            return 0
        t=token_at(s,leaf)
        if t==0:
            return 0
        tok=load_word(s,t)
        if op==3:
            if tok==2049 or tok==2305:
                return 1
            return 0
        if (op==1 or op==2) and tok==2+256*op:
            return 1
        return 0
    if leaf!=0:
        return 0
    if k==3:
        if c==2 and (op>=6 and op<=11 or op==19 or op==20):
            return 1
        return 0
    if k==4:
        if c==2 and (op==12 or op==13 or op>=15 and op<=18):
            return 1
        return 0
    if k==5:
        if c>=2 and c<=16 and (op==6 or op==7):
            return 1
        return 0
    if k==6 and op==0 and c>=1 and c<=17:
        return 1
    return 0
def valid_edges(s:readbuf,g:u64,i:u64,n:u64)->u64:
    a=nw(s,g,i,2)
    b=nw(s,g,i,3)
    c=nw(s,g,i,5)
    j=0
    while j<c:
        v=nw(s,g,i,6+j)
        if v==0 or v>n or v==i:
            return 0
        x=nw(s,g,v,2)
        y=nw(s,g,v,3)
        if x<a or y>b or x==a and y==b:
            return 0
        if nw(s,g,i,0)==6 and j==0 and nw(s,g,v,0)!=1:
            return 0
        z=0
        while z<j:
            if nw(s,g,i,6+z)==v:
                return 0
            z=z+1
        j=j+1
    j=6+c
    while j<32:
        if nw(s,g,i,j)!=0:
            return 0
        j=j+1
    return 1
def valid_bindings(s:readbuf,g:u64,n:u64,rt:u64)->u64:
    i=1
    while i<=n:
        count=0
        j=1
        while j<=n:
            c=nw(s,g,j,5)
            p=0
            while p<c:
                if nw(s,g,j,6+p)==i:
                    count=count+1
                p=p+1
            j=j+1
        if i==rt:
            if count!=0:
                return 0
        else:
            if count!=1:
                return 0
        i=i+1
    return 1
def valid_graph_nodes(s:readbuf,g:u64,n:u64,i:u64)->u64:
    a=sw(s,i,3)
    b=sw(s,i,4)
    j=1
    while j<=n:
        x=nw(s,g,j,2)
        y=nw(s,g,j,3)
        if x<a or y<x or y>b or token_at(s,x)==0 or token_at(s,y)==0 or nw(s,g,j,5)>17:
            return 0
        if valid_node_kind(s,g,j)==0 or valid_edges(s,g,j,n)==0:
            return 0
        j=j+1
    return valid_bindings(s,g,n,root(s,g))
def valid_graph(s:readbuf,g:u64,z:u64,i:u64)->u64:
    if z<64 or load_word(s,g)!=EXMAGIC:
        return 0
    n=load_word(s,g+8)
    rt=root(s,g)
    if n==0 or n>128 or rt==0 or rt>n or z!=64+256*n:
        return 0
    if load_word(s,g+24)!=sw(s,i,4)-sw(s,i,3)+1 or load_word(s,g+32)!=sw(s,i,3) or load_word(s,g+40)!=h(s,5) or load_word(s,g+48)!=256 or load_word(s,g+56)!=0:
        return 0
    return valid_graph_nodes(s,g,n,i)
def valid_catalog(s:readbuf)->u64:
    i=0
    prev=0
    end=0
    while i<h(s,9):
        c=ca(s)+32*i
        r=load_word(s,c)
        off=load_word(s,c+8)
        n=load_word(s,c+16)
        id=load_word(s,c+24)
        if r<=prev or r>h(s,8) or sk(s,r)==6 or off!=end or n>h(s,10)-end or id==0 or id>h(s,11):
            return 0
        if valid_graph(s,ga(s)+off,n,r)==0:
            return 0
        end=end+n
        prev=r
        i=i+1
    if end!=h(s,10):
        return 0
    return 1
def valid_flags(s:readbuf)->u64:
    i=0
    while i<h(s,11):
        f=byte(s,fa(s)+i)
        if f!=0 and f!=1 and f!=2 and f!=4 and f!=8 and f!=16:
            return 0
        i=i+1
    return 1
def env_unique(s:readbuf,i:u64)->u64:
    e=ea(s)+48*i
    n=load_word(s,e+8)
    j=0
    while j<i:
        p=ea(s)+48*j
        if load_word(s,p+8)==n and equal_bytes(s,pa(s)+load_word(s,p),pa(s)+load_word(s,e),n)!=0:
            return 0
        j=j+1
    return 1
def valid_env(s:readbuf)->u64:
    i=0
    end=0
    while i<h(s,12):
        e=ea(s)+48*i
        j=0
        while j<3:
            p=load_word(s,e+16*j)
            n=load_word(s,e+16*j+8)
            if p!=end or n==0 or n>128 or n>h(s,13)-end:
                return 0
            end=end+n
            j=j+1
        if env_unique(s,i)==0:
            return 0
        i=i+1
    if end!=h(s,13):
        return 0
    return 1
'''

def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(CONSTS[n.id]),n) if n.id in CONSTS else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_statement_action','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks']) for f in doc['functions']),'core_operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
