"""Author a native name-preserving complete module lowerer; finite original LP64 profile."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,sys,json,hashlib
from pathlib import Path
from custody import source_guard,owner_guard
R,O=map(Path,sys.argv[1:3]);ident=source_guard(R)
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
MAGIC=int.from_bytes(b'HIAMODL1','little')
SOURCE='''
def module_lower(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<384 or length(s)>244544 or length(o)!=65792 or length(w)!=8:
        return 4294967293
    if word(s,0)!=MAGIC:
        return 4294967293
    count=word(s,8)
    if count<1 or count>8:
        return 4294967293
    h=16
    while h<64:
        if word(s,h)!=0:
            return 4294967293
        h=h+8
    i=0
    pos=64
    while i<count:
        if pos+320>length(s):
            return 4294967293
        pn=word(s,pos)
        on=word(s,pos+8)
        if pn>6 or on>64 or pn+on<1:
            return 4294967293
        end=pos+320+432*(pn+on)
        if end>length(s):
            return 4294967293
        if validate_leaf(s,pos,pn,on)==0:
            return 4294967293
        old=64
        j=0
        while j<i:
            if eqname(s,pos+64,word(s,pos+24),old+64,word(s,old+24))!=0:
                return 4294967293
            old=old+320+432*(word(s,old)+word(s,old+8))
            j=j+1
        pos=end
        i=i+1
    if pos!=length(s):
        return 4294967293
    pos=64
    at=256
    i=0
    while i<count:
        start=at
        pn=word(s,pos)
        on=word(s,pos+8)
        frame=(8*(pn+on)+15)&18446744073709551600
        at=leaf(s,o,pos,pn,on,at)
        put(o,16+i*24,start-256)
        put(o,24+i*24,at-start)
        put(o,32+i*24,frame)
        pos=pos+320+432*(pn+on)
        i=i+1
    put(o,0,count)
    put(o,8,at-256)
    put(w,0,at)
    return 0
def word(s:readbuf,at:u64)->u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(s,at+i)<<(i*8))
        i=i+1
    return value
def put(o:mutbuf,at:u64,value:u64)->u64:
    i=0
    while i<8:
        store(o,at+i,(value>>(i*8))&255)
        i=i+1
    return 0
def width_ok(q:u64)->u64:
    if q==8 or q==32 or q==64 or q==65:
        return 1
    return 0
def name_ok(s:readbuf,at:u64,n:u64)->u64:
    if n<1 or n>128:
        return 0
    i=0
    while i<128:
        ch=byte(s,at+i)
        if i<n:
            if ch==95 or (ch>=65 and ch<=90) or (ch>=97 and ch<=122) or (i>0 and ch>=48 and ch<=57):
                i=i+1
            else:
                return 0
        else:
            if ch!=0:
                return 0
            i=i+1
    return 1
def eqname(s:readbuf,a:u64,an:u64,b:u64,bn:u64)->u64:
    if an!=bn:
        return 0
    i=0
    while i<an:
        if byte(s,a+i)!=byte(s,b+i):
            return 0
        i=i+1
    return 1
def lookup(s:readbuf,pos:u64,upper:u64,at:u64,n:u64)->u64:
    i=0
    while i<upper:
        r=pos+320+i*432
        if eqname(s,r+48,word(s,r+24),at,n)!=0:
            return i+1
        i=i+1
    return 0
def validate_leaf(s:readbuf,pos:u64,pn:u64,on:u64)->u64:
    rw=word(s,pos+16)
    nl=word(s,pos+24)
    rn=word(s,pos+32)
    if width_ok(rw)==0 or name_ok(s,pos+64,nl)==0 or name_ok(s,pos+192,rn)==0:
        return 0
    if reserved(s,pos+64,nl)!=0:
        return 0
    if word(s,pos+40)!=0 or word(s,pos+48)!=0 or word(s,pos+56)!=0:
        return 0
    i=0
    while i<pn+on:
        r=pos+320+i*432
        k=word(s,r)
        width=word(s,r+8)
        v=word(s,r+16)
        dn=word(s,r+24)
        an=word(s,r+32)
        bn=word(s,r+40)
        if width_ok(width)==0 or name_ok(s,r+48,dn)==0 or lookup(s,pos,i,r+48,dn)!=0:
            return 0
        if i<pn:
            if k!=0 or v!=0 or an!=0 or bn!=0:
                return 0
        else:
            if k<1 or k>5:
                return 0
            if k==1:
                if an!=0 or bn!=0:
                    return 0
                if width<64:
                    if v>>width!=0:
                        return 0
            else:
                if v!=0 or name_ok(s,r+176,an)==0:
                    return 0
                a=lookup(s,pos,i,r+176,an)
                if a==0:
                    return 0
                if k==5:
                    if bn!=0:
                        return 0
                else:
                    if name_ok(s,r+304,bn)==0:
                        return 0
                    b=lookup(s,pos,i,r+304,bn)
                    if b==0:
                        return 0
                    if word(s,pos+328+(a-1)*432)!=width or word(s,pos+328+(b-1)*432)!=width:
                        return 0
        if an==0:
            if zero_slot(s,r+176)==0:
                return 0
        if bn==0:
            if zero_slot(s,r+304)==0:
                return 0
        i=i+1
    result=lookup(s,pos,pn+on,pos+192,rn)
    if result==0:
        return 0
    if word(s,pos+328+(result-1)*432)!=rw:
        return 0
    return 1
def reserved(s:readbuf,at:u64,n:u64)->u64:
    if n>=2:
        if byte(s,at)==95 and byte(s,at+1)==95:
            return 1
    word=word(s,at)
    if n==4 and word==1852399981:
        return 1
    if n==5 and word==500135195763:
        return 1
    if n==6 and word==128034610115423:
        return 1
    if n==5 and word==499985049951:
        return 1
    if n==5 and word==452823967327:
        return 1
    if n==5 and word==500136108641:
        return 1
    if n==6 and word==109330211561827:
        return 1
    if n==6 and word==109330211561837:
        return 1
    if n==4 and word==1701147238:
        return 1
    if n==6 and word==133523611411821:
        return 1
    if n==7 and word==28559193597109613:
        return 1
    if n==6 and word==127979077068141:
        return 1
    return 0
def zero_slot(s:readbuf,at:u64)->u64:
    i=0
    while i<128:
        if word(s,at+i)!=0:
            return 0
        i=i+8
    return 1
def emit(o:mutbuf,at:u64,x:u64)->u64:
    store(o,at,x&255)
    store(o,at+1,(x>>8)&255)
    store(o,at+2,(x>>16)&255)
    store(o,at+3,(x>>24)&255)
    return at+4
def normal(o:mutbuf,at:u64,reg:u64,width:u64)->u64:
    if width<64:
        at=emit(o,at,0xd3400000|(width<<16)|((width-1)<<10)|(reg<<5)|reg)
        at=emit(o,at,0xd3400000|((64-width)<<16)|(63<<10)|(reg<<5)|reg)
    return at
def address(o:mutbuf,at:u64,slot:u64)->u64:
    return emit(o,at,0xd1000000|(8*slot<<10)|(29<<5)|16)
def load_slot(o:mutbuf,at:u64,reg:u64,slot:u64)->u64:
    at=address(o,at,slot)
    return emit(o,at,0xf9400000|(16<<5)|reg)
def store_slot(o:mutbuf,at:u64,reg:u64,slot:u64)->u64:
    at=address(o,at,slot)
    return emit(o,at,0xf9000000|(16<<5)|reg)
def constant(o:mutbuf,at:u64,value:u64)->u64:
    at=emit(o,at,0xd2800000|((value&65535)<<5)|9)
    half=1
    while half<4:
        part=(value>>(half*16))&65535
        if part!=0:
            at=emit(o,at,0xf2800000|(half<<21)|(part<<5)|9)
        half=half+1
    return at
def leaf(s:readbuf,o:mutbuf,pos:u64,pn:u64,on:u64,at:u64)->u64:
    frame=(8*(pn+on)+15)&18446744073709551600
    at=emit(o,at,0xa9bf7bfd)
    at=emit(o,at,0x910003fd)
    at=emit(o,at,0xd10003ff|(frame<<10))
    i=0
    while i<pn+on:
        r=pos+320+432*i
        k=word(s,r)
        width=word(s,r+8)
        if i<pn:
            at=emit(o,at,0xaa0003e0|(i<<16)|9)
        else:
            if k==1:
                at=constant(o,at,word(s,r+16))
            else:
                a=lookup(s,pos,i,r+176,word(s,r+32))
                at=load_slot(o,at,9,a)
                if k!=5:
                    b=lookup(s,pos,i,r+304,word(s,r+40))
                    at=load_slot(o,at,10,b)
                    op=0xab000000
                    if k==3:
                        op=0xeb000000
                    if k==4:
                        op=0x9b007c00
                    at=emit(o,at,op|(10<<16)|(9<<5)|9)
        at=normal(o,at,9,width)
        at=store_slot(o,at,9,i+1)
        i=i+1
    ret=lookup(s,pos,pn+on,pos+192,word(s,pos+32))
    at=load_slot(o,at,0,ret)
    at=normal(o,at,0,word(s,pos+16))
    at=emit(o,at,0x910003bf)
    at=emit(o,at,0xa8c17bfd)
    at=emit(o,at,0xd65f03c0)
    return at
'''
class Expand(ast.NodeTransformer):
 def visit_Name(self,n):return ast.copy_location(ast.Constant(MAGIC),n) if n.id=='MAGIC' else n
nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
sig={n.name:([x.annotation.id for x in n.args.args],n.returns.id) for n in nodes}
total=total_scalar_functions(nodes);fs=[]
for node in nodes:
 b=Builder(node,names,sig,total);b.statements(node.body);fs.append({'name':names[node.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
doc=compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_hosted_arm64_scalar_module','functions':fs})
assert not O.exists();raw=render_assembly(doc).encode();O.write_bytes(raw);p=assemble_program(raw);owner_guard();assert source_guard(R)==ident
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'source_identity':ident},sort_keys=True))
