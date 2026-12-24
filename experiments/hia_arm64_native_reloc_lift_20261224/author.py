"""Detached native bounded compact-call native relocation lifting (HIAA64L1)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64L1','little');ABI=0xfffffffd
SOURCE=r'''
def lift(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<64 or length(s)>2624 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    n=word(s,16)
    text=word(s,24)
    al=word(s,32)
    pub=word(s,40)
    if n<2 or n>4 or text<4 or text>2464 or (text&3)!=0:
        return ABI
    if al!=16 and al!=32 and al!=64:
        return ABI
    if pub>=(1<<n) or (pub&1)!=1 or pub==((1<<n)-1) or word(s,48)!=0 or word(s,56)!=0:
        return ABI
    start=64+24*n
    if length(s)!=start+text:
        return ABI
    i=0
    total=0
    seen=0
    strsize=4
    locals=0
    while i<n:
        name=word(s,64+24*i)
        size=word(s,72+24*i)
        rank=word(s,80+24*i)
        if name<1 or name>4 or (seen&(1<<name))!=0 or size<4 or size>text-total or (size&3)!=0 or rank>=n:
            return ABI
        seen=seen|(1<<name)
        total=total+size
        strsize=strsize+name_len(name)+1
        if ((pub>>i)&1)==0:
            locals=locals+1
        i=i+1
    if total!=text:
        return ABI
    i=0
    pc=0
    count=0
    while i<n:
        size=word(s,72+24*i)
        rank=word(s,80+24*i)
        hi=pc+size
        while pc<hi:
            insn=word4(s,start+pc)
            if (insn>>26)==37:
                to=target(s,n,pc,insn,rank)
                if to>=n:
                    return ABI
                count=count+1
                if count>8:
                    return ABI
            pc=pc+4
        i=i+1
    if count<1:
        return ABI
    rela=(64+text+7)&18446744073709551608
    sym=rela+24*count
    strs=sym+24*(n+3)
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
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,strs+1,0x7824,2)
    i=0
    pc=0
    ri=0
    while i<n:
        name=word(s,64+24*i)
        size=word(s,72+24*i)
        rank=word(s,80+24*i)
        si=sym_index(s,n,pub,i)
        ns=name_off(s,n,name)
        info=2
        vis=2
        if ((pub>>i)&1)==1:
            info=18
            vis=0
        symrow(o,sym+24*si,ns,info,vis,pc,size)
        emit_name(o,strs+ns,name)
        hi=pc+size
        while pc<hi:
            insn=word4(s,start+pc)
            if (insn>>26)==37:
                to=target(s,n,pc,insn,rank)
                ti=sym_index(s,n,pub,to)
                field(o,rela+24*ri,pc,8)
                field(o,rela+24*ri+8,(ti<<32)|283,8)
                field(o,64+pc,2483027968,4)
                ri=ri+1
            else:
                field(o,64+pc,insn,4)
            pc=pc+4
        i=i+1
    section_names(o,names)
    section(o,headers+64,1,1,6,64,text,0,0,al,0)
    section(o,headers+128,7,4,0,rela,24*count,3,1,8,24)
    section(o,headers+192,18,2,0,sym,24*(n+3),4,3+locals,8,24)
    section(o,headers+256,26,3,0,strs,strsize,0,0,1,0)
    section(o,headers+320,34,3,0,names,60,0,0,1,0)
    section(o,headers+384,44,1,0,note,0,0,0,1,0)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
def target(s:readbuf,n:u64,pc:u64,insn:u64,rank:u64)->u64:
    off=(insn&67108863)*4
    dest=0
    if off>=134217728:
        neg=268435456-off
        if pc<neg:
            return 4
        dest=pc-neg
    else:
        dest=pc+off
    j=0
    at=0
    while j<n:
        if at==dest:
            if word(s,80+24*j)>=rank:
                return 4
            return j
        at=at+word(s,72+24*j)
        j=j+1
    return 4
def sym_index(s:readbuf,n:u64,pub:u64,i:u64)->u64:
    name=word(s,64+24*i)
    mine=(pub>>i)&1
    j=0
    r=3
    while j<n:
        other=(pub>>j)&1
        if other<mine or (other==mine and word(s,64+24*j)<name):
            r=r+1
        j=j+1
    return r
def name_off(s:readbuf,n:u64,name:u64)->u64:
    j=0
    at=4
    while j<n:
        other=word(s,64+24*j)
        if other<name:
            at=at+name_len(other)+1
        j=j+1
    return at
def name_len(name:u64)->u64:
    if name==1 or name==3:
        return 5
    return 4
def emit_name(o:mutbuf,at:u64,name:u64)->u64:
    if name==1:
        field(o,at,0x6168706c61,5)
    elif name==2:
        field(o,at,0x61746562,4)
    elif name==3:
        field(o,at,0x616d6d6167,5)
    else:
        field(o,at,0x6174657a,4)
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_reloc_lift','functions':func})
if __name__=='__main__':
    (HERE/'arm64_reloc_lift.hepta').write_text(render_assembly(document()))
