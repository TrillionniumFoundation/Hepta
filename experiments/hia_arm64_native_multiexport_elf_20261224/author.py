"""Detached native fixed-width dag_ ELF multi-export author (HIAA64M1)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64M1','little');ABI=0xfffffffd
SOURCE=r'''
def arm64_multi(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<64 or length(s)>2784 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    n=word(s,16)
    d=word(s,24)
    al=word(s,32)
    text=word(s,40)
    if n<1 or n>16 or d<1 or d>4 or text<4 or text>2464 or (text&3)!=0:
        return ABI
    if al!=16 and al!=32 and al!=64:
        return ABI
    if word(s,48)!=0 or word(s,56)!=0 or length(s)!=64+16*n+text:
        return ABI
    i=0
    prev=0
    total=0
    while i<n:
        name=word(s,64+16*i)
        size=word(s,72+16*i)
        if name>=p10(d) or (d>1 and name<p10(d-1)) or (i>0 and name<=prev):
            return ABI
        if size<4 or size>text-total or (size&3)!=0:
            return ABI
        prev=name
        total=total+size
        i=i+1
    if total!=text:
        return ABI
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    names=strs+4+n*(5+d)
    note=names+60
    headers=(note+7)&18446744073709551608
    extent=headers+448
    if extent>4096:
        return ABI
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
    copy(s,o,64+16*n,64,text)
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,strs+1,0x7824,2)
    i=0
    total=0
    while i<n:
        name=word(s,64+16*i)
        size=word(s,72+16*i)
        symrow=sym+24*(3+i)
        nameoff=4+i*(5+d)
        field(o,symrow,nameoff,4)
        field(o,symrow+4,18,1)
        field(o,symrow+6,1,2)
        field(o,symrow+8,total,8)
        field(o,symrow+16,size,8)
        name_emit(o,strs+nameoff,name,d)
        total=total+size
        i=i+1
    section_names(o,names)
    section(o,headers+64,1,1,6,64,text,0,0,al,0)
    section(o,headers+128,7,4,0,sym,0,3,1,8,24)
    section(o,headers+192,18,2,0,sym,24*(n+3),4,3,8,24)
    section(o,headers+256,26,3,0,strs,4+n*(5+d),0,0,1,0)
    section(o,headers+320,34,3,0,names,60,0,0,1,0)
    section(o,headers+384,44,1,0,note,0,0,0,1,0)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
def p10(d:u64)->u64:
    v=1
    i=0
    while i<d:
        v=v*10
        i=i+1
    return v
def name_emit(o:mutbuf,at:u64,v:u64,d:u64)->u64:
    field(o,at,0x5f676164,4)
    i=0
    while i<d:
        place=p10(d-1-i)
        digit=0
        while v>=place:
            v=v-place
            digit=digit+1
        field(o,at+4+i,48+digit,1)
        i=i+1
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_multiexport_elf','functions':func})
if __name__=='__main__':
    (HERE/'arm64_multiexport.hepta').write_text(render_assembly(document()))
