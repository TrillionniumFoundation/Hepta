"""Native pure original-author envelope JSON byte fragment generator."""
if not __debug__:raise SystemExit('requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from schema import MAGIC,TYPES
CONST={'MAGIC':MAGIC,'FAIL':0xfffffffd,'LAYOUT':int.from_bytes(b'HIALYO01','little'),'B1':int.from_bytes(b'HIAMOD01','little'),'ACTION':int.from_bytes(b'HIAACT01','little')}
TYPE_NAMES=tuple(TYPES)
LITERALS={
'fun_begin':'{"name":"','fun_params':'","params":[','fun_returns':'],"returns":["','fun_rest':'"],"effects":["read","write","trap"],"entry":"b0","blocks":[',
'block_begin':'{"id":"','block_rest':'],"ops":[',
'param_begin':'{"name":"','param_type':'","type":"','param_end':'"}',
'ret_begin':'],"term":{"op":"ret","values":["','ret_end':'"]}}',
'jump_begin':'],"term":{"op":"jump",','branch_begin':'],"term":{"op":"branch","cond":"','then_begin':'","then":{','else_begin':'},"else":{',
'edge_target':'"target":"','edge_args':'","args":[','array_end':']','close2':'}}','close3':'}}}',
'module_begin':'{"schema":"hepta.hia.program.v9","module":"selfhost","functions":[','list_close':']}','comma':',','quote':'"'}
def lit_fn(n,text):
 a=text.encode('ascii');out=f'def j_{n}(o:mutbuf,m:u64,p:u64)->u64:\n'
 for i in range(0,len(a),8):
  c=a[i:i+8];out+=f'    p=put(o,m,p,{len(c)},{int.from_bytes(c,"little")})\n'
 return out+'    return p\n'
SOURCE='''
def envelope(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if valid(s,o,w)==0:
        return FAIL
    n=emit(s,o,0)
    if n==0 or n>length(o):
        return FAIL
    emit(s,o,1)
    return n
def h(s:readbuf,i:u64)->u64:
    return load_word(s,8*i)
def ha(s:readbuf)->u64:
    return 128+h(s,6)
def ta(s:readbuf)->u64:
    return ha(s)+h(s,7)
def pa(s:readbuf)->u64:
    return ta(s)+40*h(s,8)
def aa(s:readbuf)->u64:
    return pa(s)+80*h(s,9)
def ba(s:readbuf)->u64:
    return aa(s)+h(s,10)
def ra(s:readbuf)->u64:
    return ba(s)+h(s,11)
def token_at(s:readbuf,id:u64)->u64:
    i=0
    while i<h(s,8):
        p=ta(s)+40*i
        if load_word(s,p)==id:
            return p+8
        i=i+1
    return 0
def same_literal(s:readbuf,p:u64,n:u64,extent:u64,value:u64)->u64:
    if n!=extent:
        return 0
    i=0
    while i<n:
        if byte(s,p+i)!=((value>>(8*i))&255):
            return 0
        i=i+1
    return 1
def source_type(s:readbuf,id:u64)->u64:
    p=token_at(s,id)
    if p==0 or load_word(s,p)!=1:
        return 0
    span=load_word(s,p+8)
    return type_code(s,128+(span&4294967295),(span>>32)-(span&4294967295))
def function_row(s:readbuf)->u64:
    return ha(s)+64+384*(h(s,2)-1)
def layout_row(p:u64,i:u64)->u64:
    return p+56+24*i
def slot(s:readbuf,p:u64)->u64:
    return load_word(s,p+8)
def typ(s:readbuf,p:u64)->u64:
    return load_word(s,p+16)
def valid_layout(s:readbuf,p:u64,n:u64,op:u64)->u64:
    if n<56 or load_word(s,p)!=LAYOUT or load_word(s,p+8)!=1 or load_word(s,p+16)!=op:
        return 0
    count=load_word(s,p+40)
    blocks=load_word(s,p+32)
    target=load_word(s,p+48)
    nxt=load_word(s,p+24)
    if count>16 or n!=56+24*count:
        return 0
    if op==2:
        if count!=1 or blocks!=0 or target!=0 or nxt!=0:
            return 0
    else:
        if nxt==0 or nxt>2049 or blocks==0 or blocks>256 or target==0 or target>blocks:
            return 0
        if op==3 and target!=blocks:
            return 0
    i=0
    while i<count:
        row=layout_row(p,i)
        key=load_word(s,row)
        v=slot(s,row)
        t=typ(s,row)
        if v==0 or v>2048 or t==0 or t>16:
            return 0
        if op==2:
            if key!=0:
                return 0
        else:
            if key==0 or key>512 or v>=nxt:
                return 0
        if op==3 and duplicate_slot(s,p,i,v)!=0:
            return 0
        i=i+1
    return 1
def duplicate_slot(s:readbuf,p:u64,count:u64,v:u64)->u64:
    i=0
    while i<count:
        if slot(s,layout_row(p,i))==v:
            return 1
        i=i+1
    return 0
def valid_params(s:readbuf)->u64:
    i=0
    while i<h(s,9):
        p=pa(s)+80*i
        if valid_layout(s,p,80,2)==0:
            return 0
        v=slot(s,layout_row(p,0))
        j=0
        while j<i:
            if slot(s,layout_row(pa(s)+80*j,0))==v:
                return 0
            j=j+1
        i=i+1
    return 1
def valid_tokens(s:readbuf)->u64:
    i=0
    prev=0
    while i<h(s,8):
        p=ta(s)+40*i
        id=load_word(s,p)
        span=load_word(s,p+16)
        a=span&4294967295
        b=span>>32
        if id<=prev or id>32766 or load_word(s,p+8)!=1 or a>=b or b>h(s,6) or load_word(s,p+32)!=0:
            return 0
        prev=id
        i=i+1
    return 1
def valid_function(s:readbuf)->u64:
    if h(s,2)==0 or h(s,2)>128 or h(s,3)!=0 or h(s,4)!=0 or h(s,5)!=0 or h(s,6)==0 or h(s,7)<64 or h(s,8)<2 or h(s,10)!=0 or h(s,11)!=0 or h(s,12)!=0 or h(s,13)!=0:
        return 0
    p=ha(s)
    n=load_word(s,p+8)
    if load_word(s,p)!=B1 or n==0 or n>128 or h(s,2)>n or h(s,7)!=64+384*n or load_word(s,p+16)!=h(s,6) or load_word(s,p+24)>32766 or load_word(s,p+32)!=384 or load_word(s,p+40)!=0 or load_word(s,p+48)!=0 or load_word(s,p+56)!=0:
        return 0
    f=function_row(s)
    count=load_word(s,f+64)
    if count!=h(s,9) or h(s,8)!=2+2*count or load_word(s,f+104)!=0 or load_word(s,f+112)!=0 or load_word(s,f+120)!=0:
        return 0
    if valid_tokens(s)==0 or token_at(s,load_word(s,f+8))==0 or source_type(s,load_word(s,f+16))==0 or valid_params(s)==0:
        return 0
    i=0
    while i<count:
        if token_at(s,load_word(s,f+128+16*i))==0 or source_type(s,load_word(s,f+136+16*i))!=typ(s,layout_row(pa(s)+80*i,0)):
            return 0
        i=i+1
    j=16+2*count
    while j<48:
        if load_word(s,f+8*j)!=0:
            return 0
        j=j+1
    return 1
def no_source(s:readbuf)->u64:
    if h(s,6)==0 and h(s,7)==0 and h(s,8)==0:
        return 1
    return 0
def valid_ret_action(s:readbuf)->u64:
    p=aa(s)
    code=load_word(s,p+8)
    if load_word(s,p)!=ACTION or load_word(s,p+16)!=h(s,13) or h(s,13)==0 or h(s,13)>512:
        return 0
    if load_word(s,p+40)!=0 or load_word(s,p+88)!=0 or load_word(s,p+96)!=0 or load_word(s,p+104)!=0 or load_word(s,p+112)!=0 or load_word(s,p+120)!=0:
        return 0
    if code==4:
        if load_word(s,p+24)!=0 or load_word(s,p+32)!=0 or load_word(s,p+48)!=0 or load_word(s,p+56)!=0 or load_word(s,p+64)!=0 or load_word(s,p+72)!=0 or load_word(s,p+80)!=0:
            return 0
        return 1
    if code==7 and load_word(s,p+24)!=0 and load_word(s,p+32)!=0 and load_word(s,p+48)==2 and load_word(s,p+56)!=0 and load_word(s,p+64)==1 and load_word(s,p+72)!=0 and load_word(s,p+80)==1:
        return 1
    return 0
def valid_payload(s:readbuf,m:u64)->u64:
    if m==1:
        return valid_function(s)
    if no_source(s)==0:
        return 0
    if m>=7:
        if h(s,2)==0 and h(s,3)==0 and h(s,4)==0 and h(s,5)==0 and h(s,9)==0 and h(s,10)==0 and h(s,11)==0 and h(s,12)==0 and h(s,13)==0:
            return 1
        return 0
    if h(s,2)==0 or h(s,2)>128:
        return 0
    if m==2:
        if h(s,3)!=1 or h(s,4)!=0 or h(s,5)!=0 or h(s,10)!=0 or h(s,11)!=0 or h(s,12)!=0 or h(s,13)!=0:
            return 0
        return valid_params(s)
    if h(s,9)!=0:
        return 0
    if m==3:
        if h(s,3)!=0 or h(s,4)!=0 or h(s,5)!=0 or h(s,11)!=0 or h(s,12)!=0 or h(s,13)!=0:
            return 0
        return valid_layout(s,aa(s),h(s,10),3)
    if h(s,3)==0 or h(s,3)>256:
        return 0
    if m==4:
        if h(s,4)==0 or h(s,4)>2048 or h(s,5)==0 or h(s,5)>16 or h(s,10)!=128 or h(s,11)!=0 or h(s,12)==0 or h(s,12)>8:
            return 0
        if type_code(s,ra(s),h(s,12))!=h(s,5):
            return 0
        return valid_ret_action(s)
    if h(s,12)!=0 or h(s,13)!=0:
        return 0
    if m==5:
        if h(s,4)!=0 or h(s,5)!=0 or h(s,11)!=0 or valid_layout(s,aa(s),h(s,10),4)==0:
            return 0
        if h(s,3)>load_word(s,aa(s)+32):
            return 0
        return 1
    if m==6:
        if h(s,4)==0 or h(s,5)!=5 or valid_layout(s,aa(s),h(s,10),4)==0 or valid_layout(s,ba(s),h(s,11),4)==0:
            return 0
        if h(s,4)>=load_word(s,aa(s)+24) or h(s,3)>load_word(s,aa(s)+32) or load_word(s,aa(s)+24)!=load_word(s,ba(s)+24) or load_word(s,aa(s)+32)!=load_word(s,ba(s)+32):
            return 0
        return 1
    return 0
def valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<128 or length(s)>1048576 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    m=h(s,1)
    if h(s,0)!=MAGIC or m==0 or m>10 or h(s,14)!=0 or h(s,15)!=0:
        return 0
    if h(s,6)>1048576 or h(s,7)>49216 or h(s,8)>34 or h(s,9)>16 or h(s,10)>440 or h(s,11)>440 or h(s,12)>128:
        return 0
    if ra(s)+h(s,12)!=length(s):
        return 0
    return valid_payload(s,m)
def put(o:mutbuf,m:u64,p:u64,n:u64,v:u64)->u64:
    if m!=0:
        i=0
        while i<n:
            store(o,p+i,(v>>(8*i))&255)
            i=i+1
    return p+n
def decimal(o:mutbuf,m:u64,p:u64,v:u64)->u64:
    d=1000
    seen=0
    while d>0:
        digit=0
        while v>=d:
            digit=digit+1
            v=v-d
        if digit!=0 or seen!=0 or d==1:
            p=put(o,m,p,1,48+digit)
            seen=1
        if d==1000:
            d=100
        else:
            if d==100:
                d=10
            else:
                if d==10:
                    d=1
                else:
                    d=0
    return p
def label(o:mutbuf,m:u64,p:u64,prefix:u64,v:u64)->u64:
    return decimal(o,m,put(o,m,p,1,prefix),v-1)
def param(s:readbuf,o:mutbuf,m:u64,p:u64,row:u64)->u64:
    p=j_param_begin(o,m,p)
    p=label(o,m,p,118,slot(s,row))
    p=j_param_type(o,m,p)
    p=type_text(o,m,p,typ(s,row))
    return j_param_end(o,m,p)
def params(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    i=0
    while i<h(s,9):
        if i!=0:
            p=j_comma(o,m,p)
        p=param(s,o,m,p,layout_row(pa(s)+80*i,0))
        i=i+1
    return p
def fresh_params(s:readbuf,o:mutbuf,m:u64,p:u64)->u64:
    i=0
    while i<load_word(s,aa(s)+40):
        if i!=0:
            p=j_comma(o,m,p)
        p=param(s,o,m,p,layout_row(aa(s),i))
        i=i+1
    return p
def args(s:readbuf,o:mutbuf,m:u64,p:u64,layout:u64)->u64:
    i=0
    while i<load_word(s,layout+40):
        if i!=0:
            p=j_comma(o,m,p)
        p=j_quote(o,m,p)
        p=label(o,m,p,118,slot(s,layout_row(layout,i)))
        p=j_quote(o,m,p)
        i=i+1
    return p
def edge(s:readbuf,o:mutbuf,m:u64,p:u64,layout:u64)->u64:
    p=j_edge_target(o,m,p)
    p=label(o,m,p,98,load_word(s,layout+48))
    p=j_edge_args(o,m,p)
    p=args(s,o,m,p,layout)
    return j_array_end(o,m,p)
def emit_function(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_fun_begin(o,m,0)
    p=label(o,m,p,102,h(s,2))
    p=j_fun_params(o,m,p)
    p=params(s,o,m,p)
    p=j_fun_returns(o,m,p)
    p=type_text(o,m,p,source_type(s,load_word(s,function_row(s)+16)))
    return j_fun_rest(o,m,p)
def emit_block(s:readbuf,o:mutbuf,m:u64,mode:u64)->u64:
    p=j_block_begin(o,m,0)
    if mode==2:
        p=label(o,m,p,98,1)
        p=j_fun_params(o,m,p)
        p=params(s,o,m,p)
    else:
        p=label(o,m,p,98,load_word(s,aa(s)+48))
        p=j_fun_params(o,m,p)
        p=fresh_params(s,o,m,p)
    return j_block_rest(o,m,p)
def emit_ret(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_ret_begin(o,m,0)
    p=label(o,m,p,118,h(s,4))
    return j_ret_end(o,m,p)
def emit_jump(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_jump_begin(o,m,0)
    p=edge(s,o,m,p,aa(s))
    return j_close2(o,m,p)
def emit_branch(s:readbuf,o:mutbuf,m:u64)->u64:
    p=j_branch_begin(o,m,0)
    p=label(o,m,p,118,h(s,4))
    p=j_then_begin(o,m,p)
    p=edge(s,o,m,p,aa(s))
    p=j_else_begin(o,m,p)
    p=edge(s,o,m,p,ba(s))
    return j_close3(o,m,p)
def emit(s:readbuf,o:mutbuf,m:u64)->u64:
    k=h(s,1)
    if k==1:
        return emit_function(s,o,m)
    if k==2 or k==3:
        return emit_block(s,o,m,k)
    if k==4:
        return emit_ret(s,o,m)
    if k==5:
        return emit_jump(s,o,m)
    if k==6:
        return emit_branch(s,o,m)
    if k==7:
        return j_module_begin(o,m,0)
    if k==8 or k==9:
        return j_list_close(o,m,0)
    return j_comma(o,m,0)
'''
# All fixed ASCII punctuation/type spelling generated as bounded native byte writes.
for name,text in LITERALS.items():SOURCE+='\n'+lit_fn(name,text)
for i,t in enumerate(TYPE_NAMES,1):SOURCE+='\n'+lit_fn('type_'+str(i),t)
SOURCE+='\ndef type_text(o:mutbuf,m:u64,p:u64,t:u64)->u64:\n'
for i,t in enumerate(TYPE_NAMES,1):SOURCE+=f'    if t=={i}:\n        return j_type_{i}(o,m,p)\n'
SOURCE+='    return p\n'
SOURCE+='\ndef type_code(s:readbuf,p:u64,n:u64)->u64:\n'
for i,t in enumerate(TYPE_NAMES,1):SOURCE+=f'    if same_literal(s,p,n,{len(t)},{int.from_bytes(t.encode("ascii"),"little")})!=0:\n        return {i}\n'
SOURCE+='    return 0\n'

def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(CONST[n.id]),n) if n.id in CONST else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_author_envelope_writer','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks']) for f in doc['functions']),'core_operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
