"""Detached native two-function local/public internal CALL26 ELF author (HIAA64I1)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64I1','little');ABI=0xfffffffd
SOURCE=r'''
def internal_elf(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<80 or length(s)>2800 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    al=word(s,16)
    nl=word(s,24)
    ml=word(s,32)
    ca=word(s,40)
    cb=word(s,48)
    site=word(s,56)
    public=word(s,64)
    if al!=16 and al!=32 and al!=64:
        return ABI
    if nl<1 or nl>128 or ml<1 or ml>128 or ca<4 or ca>2460 or cb<4 or cb>2464-ca or (ca&3)!=0 or (cb&3)!=0:
        return ABI
    if public>1 or word(s,72)!=0 or site>ca-4 or (site&3)!=0:
        return ABI
    start=80+nl+ml
    text=ca+cb
    if length(s)!=start+text:
        return ABI
    if valid(s,80,nl)==0 or valid(s,80+nl,ml)==0:
        return ABI
    order=cmp(s,80,nl,80+nl,ml)
    if order==0:
        return ABI
    if word4(s,start+site)!=2483027968:
        return ABI
    i=0
    while i<text:
        if (word4(s,start+i)>>26)==37 and i!=site:
            return ABI
        i=i+4
    rela=(64+text+7)&18446744073709551608
    sym=rela+24
    strs=sym+120
    strsize=6+nl+ml
    names=strs+strsize
    note=names+60
    headers=(note+7)&18446744073709551608
    extent=headers+448
    if extent>4096:
        return ABI
    npos=4
    mpos=5+nl
    if order==2:
        mpos=4
        npos=5+ml
    nsym=3
    msym=4
    firstglobal=3
    mi=18
    mv=0
    if public==0:
        nsym=4
        msym=3
        firstglobal=4
        mi=2
        mv=2
    elif order==2:
        nsym=4
        msym=3
    i=0
    while i<extent:
        store(o,8+i,0)
        i=i+1
    field(o,0,0x00010102464c457f,8)
    field(o,16,1,2)
    field(o,18,183,2)
    field(o,20,1,4)
    field(o,40,headers,8)
    field(o,52,64,2)
    field(o,58,64,2)
    field(o,60,7,2)
    field(o,62,5,2)
    copy(s,o,start,64,text)
    field(o,rela,site,8)
    field(o,rela+8,(msym<<32)|283,8)
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,strs+1,0x7824,2)
    symrow(o,sym+24*nsym,npos,18,0,0,ca)
    symrow(o,sym+24*msym,mpos,mi,mv,ca,cb)
    copy(s,o,80,strs+npos,nl)
    copy(s,o,80+nl,strs+mpos,ml)
    section_names(o,names)
    section(o,headers+64,1,1,6,64,text,0,0,al,0)
    section(o,headers+128,7,4,0,rela,24,3,1,8,24)
    section(o,headers+192,18,2,0,sym,120,4,firstglobal,8,24)
    section(o,headers+256,26,3,0,strs,strsize,0,0,1,0)
    section(o,headers+320,34,3,0,names,60,0,0,1,0)
    section(o,headers+384,44,1,0,note,0,0,0,1,0)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
def symrow(o:mutbuf,at:u64,name:u64,info:u64,vis:u64,offset:u64,size:u64)->u64:
    field(o,at,name,4)
    field(o,at+4,info,1)
    field(o,at+5,vis,1)
    field(o,at+6,1,2)
    field(o,at+8,offset,8)
    field(o,at+16,size,8)
    return 0
def word4(s:readbuf,at:u64)->u64:
    return byte(s,at)|(byte(s,at+1)<<8)|(byte(s,at+2)<<16)|(byte(s,at+3)<<24)
def valid(s:readbuf,at:u64,n:u64)->u64:
    i=0
    while i<n:
        ch=byte(s,at+i)
        if ch==95 or (ch>=65 and ch<=90) or (ch>=97 and ch<=122) or (i>0 and ch>=48 and ch<=57):
            i=i+1
        else:
            return 0
    return 1
def cmp(s:readbuf,a:u64,an:u64,b:u64,bn:u64)->u64:
    i=0
    while i<an and i<bn:
        x=byte(s,a+i)
        y=byte(s,b+i)
        if x<y:
            return 1
        if x>y:
            return 2
        i=i+1
    if an<bn:
        return 1
    if an>bn:
        return 2
    return 0
'''
def document():
    assert hashlib.sha256((ROOT/'tools/generate_hia_arm64_object_container.py').read_bytes()).hexdigest()==OLD_SHA
    nodes=ast.parse(SOURCE).body+[n for n in ast.parse(OLD).body if n.name in ('section','section_names','copy','field','put','word')]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            q={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(q[node.id]),node) if node.id in q else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=nodes,type_ignores=[]))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);func=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);func.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_internal_reloc_elf','functions':func})
if __name__=='__main__':
    (HERE/'arm64_internal_reloc.hepta').write_text(render_assembly(document()))
