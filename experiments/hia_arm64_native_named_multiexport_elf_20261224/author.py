"""Detached native unsorted ordinary ASCII ELF multi-export author (HIAA64M2)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64M2','little');ABI=0xfffffffd
SOURCE=r'''
def arm64_named(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<64 or length(s)>4832 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    n=word(s,16)
    al=word(s,24)
    text=word(s,32)
    namebytes=word(s,40)
    if n<1 or n>16 or namebytes<n or namebytes>128*n or text<4 or text>2464 or (text&3)!=0:
        return ABI
    if al!=16 and al!=32 and al!=64:
        return ABI
    if word(s,48)!=0 or word(s,56)!=0 or length(s)!=64+16*n+namebytes+text:
        return ABI
    start=64+16*n
    i=0
    nt=0
    total=0
    while i<n:
        nl=word(s,64+16*i)
        size=word(s,72+16*i)
        if nl<1 or nl>128 or nl>namebytes-nt or size<4 or size>text-total or (size&3)!=0:
            return ABI
        if valid(s,start+nt,nl)==0:
            return ABI
        nt=nt+nl
        total=total+size
        i=i+1
    if total!=text or nt!=namebytes:
        return ABI
    i=0
    np=start
    while i<n:
        nl=word(s,64+16*i)
        j=i+1
        other=np+nl
        while j<n:
            ml=word(s,64+16*j)
            if cmp(s,np,nl,other,ml)==0:
                return ABI
            other=other+ml
            j=j+1
        np=np+nl
        i=i+1
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    strsize=4+namebytes+n
    names=strs+strsize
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
    copy(s,o,start+namebytes,64,text)
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,strs+1,0x7824,2)
    i=0
    np=start
    total=0
    while i<n:
        nl=word(s,64+16*i)
        size=word(s,72+16*i)
        rank=0
        nameoff=4
        other=start
        j=0
        while j<n:
            ml=word(s,64+16*j)
            if cmp(s,other,ml,np,nl)==1:
                rank=rank+1
                nameoff=nameoff+ml+1
            other=other+ml
            j=j+1
        symrow=sym+24*(3+rank)
        field(o,symrow,nameoff,4)
        field(o,symrow+4,18,1)
        field(o,symrow+6,1,2)
        field(o,symrow+8,total,8)
        field(o,symrow+16,size,8)
        copy(s,o,np,strs+nameoff,nl)
        np=np+nl
        total=total+size
        i=i+1
    section_names(o,names)
    section(o,headers+64,1,1,6,64,text,0,0,al,0)
    section(o,headers+128,7,4,0,sym,0,3,1,8,24)
    section(o,headers+192,18,2,0,sym,24*(n+3),4,3,8,24)
    section(o,headers+256,26,3,0,strs,strsize,0,0,1,0)
    section(o,headers+320,34,3,0,names,60,0,0,1,0)
    section(o,headers+384,44,1,0,note,0,0,0,1,0)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_named_multiexport_elf','functions':func})
if __name__=='__main__':
    (HERE/'arm64_named_multiexport.hepta').write_text(render_assembly(document()))
