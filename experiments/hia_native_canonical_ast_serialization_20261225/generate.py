"""Generate bounded pure HIA canonical AST JSON byte serializer."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
from wire import MAGIC
FAIL=0xfffffffd
SOURCE='''
def serialize(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if header(s,o,w)==0:
        return FAIL
    plan=measure(s)
    if plan==0:
        return FAIL
    v=plan-1
    size=v&1048575
    if size+64>length(o):
        return FAIL
    write_body(s,o)
    store_word(o,0,MAGIC)
    store_word(o,8,load_word(s,8))
    store_word(o,16,(v>>20)&1023)
    store_word(o,24,(v>>30)&1)
    store_word(o,32,(v>>31)&3)
    store_word(o,40,load_word(s,40))
    store_word(o,48,load_word(s,48)+1)
    store_word(o,56,size)
    return 64+size
def header(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)<88 or length(s)>65536 or length(o)<64 or length(o)>1048576 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=MAGIC or load_word(s,56)!=0:
        return 0
    n=load_word(s,8)
    d=load_word(s,16)
    top=load_word(s,24)
    root=load_word(s,32)
    final=load_word(s,40)
    seq=load_word(s,48)
    if n==0 or n>2048 or d>512 or top>1 or final>1 or seq>65535:
        return 0
    if seq==0:
        if d!=0 or top!=0 or root!=0:
            return 0
    else:
        if d==0 or root!=1:
            return 0
    return 1
def token_span(s:readbuf,p:u64)->u64:
    if p>length(s) or length(s)-p<24:
        return 0
    tag=load_word(s,p)
    n=load_word(s,p+8)
    a=load_word(s,p+16)
    if tag==1 or tag==2:
        if n==0 and a==0:
            return 24
        return 0
    if tag==3:
        if n<=4096 and a==0 and length(s)-p-24>=n:
            return 24+n
        return 0
    if tag==4:
        if n<=1 and (n==0 or a!=0):
            return 24
        return 0
    if tag==5:
        if n==0 and a<=1:
            return 24
    return 0
def measure(s:readbuf)->u64:
    d=load_word(s,16)
    top=load_word(s,24)
    root=load_word(s,32)
    count=load_word(s,8)
    i=0
    p=64
    size=0
    while i<count:
        span=token_span(s,p)
        if span==0:
            return 0
        tag=load_word(s,p)
        if d==0:
            if root!=0 or tag!=1:
                return 0
            d=1
            root=1
            top=0
            size=size+1
        else:
            if tag==2:
                d=d-1
                size=size+1
                if d==0:
                    root=2
                    top=0
                else:
                    top=1
            else:
                size=size+top
                if tag==1:
                    if d==512:
                        return 0
                    d=d+1
                    top=0
                    size=size+1
                else:
                    n=primitive_size(s,p,tag)
                    if n==0:
                        return 0
                    size=size+n
                    top=1
        if size>1048512:
            return 0
        p=p+span
        i=i+1
    if p!=length(s):
        return 0
    if load_word(s,40)==1:
        if root!=2 or d!=0 or top!=0:
            return 0
    else:
        if root!=1 or d==0:
            return 0
    return size+(d<<20)+(top<<30)+(root<<31)+1
def primitive_size(s:readbuf,p:u64,tag:u64)->u64:
    if tag==3:
        return string_size(s,p+24,load_word(s,p+8))
    if tag==4:
        return 2+load_word(s,p+8)+decimal_digits(load_word(s,p+16))
    if tag==5:
        return 1
    return 0
def continuation(c:u64)->u64:
    if c>=128 and c<=191:
        return 1
    return 0
def utf8(s:readbuf,p:u64,end:u64)->u64:
    if p>=end:
        return 0
    a=byte(s,p)
    if a<128:
        return a*8+1
    if end-p<2 or a<194 or a>244:
        return 0
    b=byte(s,p+1)
    if continuation(b)==0:
        return 0
    if a<=223:
        return (((a&31)<<6)|(b&63))*8+2
    if end-p<3:
        return 0
    c=byte(s,p+2)
    if continuation(c)==0:
        return 0
    if a<=239:
        v=((a&15)<<12)|((b&63)<<6)|(c&63)
        if v<2048 or v>=55296 and v<=57343:
            return 0
        return v*8+3
    if end-p<4:
        return 0
    d=byte(s,p+3)
    if continuation(d)==0:
        return 0
    v=((a&7)<<18)|((b&63)<<12)|((c&63)<<6)|(d&63)
    if v<65536 or v>1114111:
        return 0
    return v*8+4
def short_escape(v:u64)->u64:
    if v==34 or v==92:
        return v
    if v==8:
        return 98
    if v==9:
        return 116
    if v==10:
        return 110
    if v==12:
        return 102
    if v==13:
        return 114
    return 0
def scalar_size(v:u64)->u64:
    if short_escape(v)!=0:
        return 2
    if v>=32 and v<=126:
        return 1
    if v<=65535:
        return 6
    return 12
def string_size(s:readbuf,p:u64,n:u64)->u64:
    end=p+n
    size=2
    while p<end:
        v=utf8(s,p,end)
        if v==0:
            return 0
        size=size+scalar_size(v>>3)
        p=p+(v&7)
    return size
def decimal_digits(v:u64)->u64:
    d=1
    power=10
    while d<20 and v>=power:
        d=d+1
        if d<20:
            power=power*10
    return d
def decimal_place(d:u64)->u64:
    power=1
    i=0
    while i<d:
        power=power*10
        i=i+1
    return power
def hex_digit(v:u64)->u64:
    if v<10:
        return 48+v
    return 87+v
def unicode_escape(o:mutbuf,p:u64,v:u64)->u64:
    store(o,p,92)
    store(o,p+1,117)
    store(o,p+2,hex_digit((v>>12)&15))
    store(o,p+3,hex_digit((v>>8)&15))
    store(o,p+4,hex_digit((v>>4)&15))
    store(o,p+5,hex_digit(v&15))
    return p+6
def write_scalar(o:mutbuf,p:u64,v:u64)->u64:
    escape=short_escape(v)
    if escape!=0:
        store(o,p,92)
        store(o,p+1,escape)
        return p+2
    if v>=32 and v<=126:
        store(o,p,v)
        return p+1
    if v<=65535:
        return unicode_escape(o,p,v)
    q=v-65536
    p=unicode_escape(o,p,55296+(q>>10))
    return unicode_escape(o,p,56320+(q&1023))
def write_string(s:readbuf,o:mutbuf,p:u64,n:u64,q:u64)->u64:
    end=p+n
    store(o,q,34)
    q=q+1
    while p<end:
        v=utf8(s,p,end)
        q=write_scalar(o,q,v>>3)
        p=p+(v&7)
    store(o,q,34)
    return q+1
def write_integer(o:mutbuf,q:u64,sign:u64,v:u64)->u64:
    store(o,q,34)
    q=q+1
    if sign!=0:
        store(o,q,45)
        q=q+1
    d=decimal_digits(v)
    while d>0:
        d=d-1
        place=decimal_place(d)
        digit=0
        while v>=place:
            v=v-place
            digit=digit+1
        store(o,q,48+digit)
        q=q+1
    store(o,q,34)
    return q+1
def write_primitive(s:readbuf,o:mutbuf,p:u64,q:u64,tag:u64)->u64:
    if tag==3:
        return write_string(s,o,p+24,load_word(s,p+8),q)
    if tag==4:
        return write_integer(o,q,load_word(s,p+8),load_word(s,p+16))
    store(o,q,48+load_word(s,p+16))
    return q+1
def write_body(s:readbuf,o:mutbuf)->u64:
    d=load_word(s,16)
    top=load_word(s,24)
    count=load_word(s,8)
    i=0
    p=64
    q=64
    while i<count:
        tag=load_word(s,p)
        if tag==2:
            store(o,q,93)
            q=q+1
            d=d-1
            if d==0:
                top=0
            else:
                top=1
        else:
            if d!=0 and top!=0:
                store(o,q,44)
                q=q+1
            if tag==1:
                store(o,q,91)
                q=q+1
                d=d+1
                top=0
            else:
                q=write_primitive(s,o,p,q,tag)
                top=1
        p=p+token_span(s,p)
        i=i+1
    return q
'''
def generate(root,output):
 R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):
   c={'MAGIC':MAGIC,'FAIL':FAIL};return ast.copy_location(ast.Constant(c[n.id]),n) if n.id in c else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
 doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_canonical_ast_serialization','functions':fs});mx=max(len(b['params']) for f in doc['functions'] for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs)}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
