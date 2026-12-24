"""Detached native bounded multi-CALL26 native relocation resolution (HIAA64S1)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64S1','little');ABI=0xfffffffd
SOURCE=r'''
def resolve(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<64 or length(s)>4256 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    n=word(s,16)
    text=word(s,24)
    al=word(s,32)
    pub=word(s,40)
    count=word(s,48)
    objlen=word(s,56)
    if n<2 or n>4 or text<4 or text>2464 or (text&3)!=0 or count<1 or count>8 or objlen<64 or objlen>4096:
        return ABI
    if al!=16 and al!=32 and al!=64:
        return ABI
    if pub>=(1<<n) or (pub&1)!=1 or pub==((1<<n)-1):
        return ABI
    base=64+24*n
    if length(s)!=base+objlen:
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
    rela=(64+text+7)&18446744073709551608
    sym=rela+24*count
    strs=sym+24*(n+3)
    names=strs+strsize
    note=names+60
    headers=(note+7)&18446744073709551608
    if headers+448!=objlen:
        return ABI
    if word(s,base)!=0x00010102464c457f or word(s,base+8)!=0 or word(s,base+16)!=0x0000000100b70001 or word(s,base+24)!=0 or word(s,base+32)!=0 or word(s,base+40)!=headers or word(s,base+48)!=0x0000004000000000 or word(s,base+56)!=0x0005000700400000:
        return ABI
    if zeros(s,base+64+text,rela-64-text)==0 or zeros(s,base+note,headers-note+64)==0:
        return ABI
    if check_section(s,base+headers+64,1,1,6,64,text,0,0,al,0)==0 or check_section(s,base+headers+128,7,4,0,rela,24*count,3,1,8,24)==0 or check_section(s,base+headers+192,18,2,0,sym,24*(n+3),4,3+locals,8,24)==0:
        return ABI
    if check_section(s,base+headers+256,26,3,0,strs,strsize,0,0,1,0)==0 or check_section(s,base+headers+320,34,3,0,names,60,0,0,1,0)==0 or check_section(s,base+headers+384,44,1,0,note,0,0,0,1,0)==0:
        return ABI
    if word(s,base+names)!=0x2e00747865742e00 or word(s,base+names+8)!=0x7865742e616c6572 or word(s,base+names+16)!=0x61746d79732e0074 or word(s,base+names+24)!=0x61747274732e0062 or word(s,base+names+32)!=0x72747368732e0062 or word(s,base+names+40)!=0x746f6e2e00626174 or word(s,base+names+48)!=0x74732d554e472e65 or word4(s,base+names+56)!=0x6b6361:
        return ABI
    if zeros(s,base+sym,24)==0 or check_sym(s,base+sym+24,0,3,0,0,0)==0 or check_sym(s,base+sym+48,1,0,0,0,0)==0 or word4(s,base+strs)!=0x00782400:
        return ABI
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
        if check_sym(s,base+sym+24*si,ns,info,vis,pc,size)==0 or check_name(s,base+strs+ns,name)==0:
            return ABI
        hi=pc+size
        while pc<hi:
            insn=word4(s,base+64+pc)
            if (insn>>26)==37:
                if insn!=2483027968 or ri>=count:
                    return ABI
                rr=base+rela+24*ri
                info=word(s,rr+8)
                if word(s,rr)!=pc or (info&4294967295)!=283 or word(s,rr+16)!=0:
                    return ABI
                if destination(s,n,pub,info>>32,rank)>=text:
                    return ABI
                ri=ri+1
            pc=pc+4
        i=i+1
    if ri!=count:
        return ABI
    out_sym=rela
    out_strs=out_sym+24*(n+3)
    out_names=out_strs+strsize
    out_note=out_names+60
    out_hdr=(out_note+7)&18446744073709551608
    extent=out_hdr+448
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
    field(o,40,out_hdr,8)
    field(o,52,64,2)
    field(o,58,64,2)
    field(o,60,7,2)
    field(o,62,5,2)
    copy(s,o,base+64,64,text)
    copy(s,o,base+sym,out_sym,24*(n+3))
    copy(s,o,base+strs,out_strs,strsize)
    copy(s,o,base+names,out_names,60)
    i=0
    while i<count:
        rr=base+rela+24*i
        pc=word(s,rr)
        at=destination(s,n,pub,word(s,rr+8)>>32,n)
        off=0
        if at>=pc:
            off=(at-pc)>>2
        else:
            off=67108864-((pc-at)>>2)
        field(o,64+pc,2483027968|off,4)
        i=i+1
    section(o,out_hdr+64,1,1,6,64,text,0,0,al,0)
    section(o,out_hdr+128,7,4,0,out_sym,0,3,1,8,24)
    section(o,out_hdr+192,18,2,0,out_sym,24*(n+3),4,3+locals,8,24)
    section(o,out_hdr+256,26,3,0,out_strs,strsize,0,0,1,0)
    section(o,out_hdr+320,34,3,0,out_names,60,0,0,1,0)
    section(o,out_hdr+384,44,1,0,out_note,0,0,0,1,0)
    put(o,0,extent,8)
    put(w,0,extent+8,8)
    return 0
def destination(s:readbuf,n:u64,pub:u64,si:u64,rank:u64)->u64:
    j=0
    at=0
    while j<n:
        if sym_index(s,n,pub,j)==si:
            if word(s,80+24*j)>=rank:
                return 2464
            return at
        at=at+word(s,72+24*j)
        j=j+1
    return 2464
def check_sym(s:readbuf,at:u64,name:u64,info:u64,vis:u64,offset:u64,size:u64)->u64:
    if word(s,at)!=(name|(info<<32)|(vis<<40)|(1<<48)) or word(s,at+8)!=offset or word(s,at+16)!=size:
        return 0
    return 1
def zeros(s:readbuf,at:u64,size:u64)->u64:
    i=0
    while i<size:
        if byte(s,at+i)!=0:
            return 0
        i=i+1
    return 1
def check_name(s:readbuf,at:u64,name:u64)->u64:
    v=0
    if name==1:
        v=0x6168706c61
    elif name==2:
        v=0x61746562
    elif name==3:
        v=0x616d6d6167
    else:
        v=0x6174657a
    i=0
    while i<=name_len(name):
        if byte(s,at+i)!=((v>>(8*i))&255):
            return 0
        i=i+1
    return 1
def check_section(s:readbuf,at:u64,name:u64,kind:u64,flags:u64,offset:u64,size:u64,link:u64,info:u64,alignment:u64,entsize:u64)->u64:
    if word(s,at)!=(name|(kind<<32)) or word(s,at+8)!=flags or word(s,at+16)!=0 or word(s,at+24)!=offset or word(s,at+32)!=size or word(s,at+40)!=(link|(info<<32)) or word(s,at+48)!=alignment or word(s,at+56)!=entsize:
        return 0
    return 1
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_reloc_resolve','functions':func})
if __name__=='__main__':
    (HERE/'arm64_reloc_resolve.hepta').write_text(render_assembly(document()))
