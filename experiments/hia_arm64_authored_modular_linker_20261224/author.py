"""Explicit HIA native A64 two-object relocation linker; never retarget stock x64 linker."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools import generate_hia_arm64_object_container as oc
assert hashlib.sha256(Path(oc.__file__).read_bytes()).hexdigest()=='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
ABI=0xfffffffd;MAGIC=int.from_bytes(b'HIAL64R1','little')
SOURCE=r'''
def link_pair(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 1900 or length(s) > 3000 or length(o) != 4104 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC or word(s,24) != 0:
        return ABI
    a = word(s,8)
    b = word(s,16)
    if a < 1016 or a > 1400 or b < 968 or b > 1160 or length(s) != 32+a+b:
        return ABI
    x = 32
    y = 32+a
    if valid_header(s,x,a) == 0 or valid_header(s,y,b) == 0:
        return ABI
    ah = word(s,x+40)
    bh = word(s,y+40)
    if ah < 568 or bh < 520:
        return ABI
    ast = word(s,x+ah+256+32)
    bst = word(s,y+bh+256+32)
    ix = word(s,x+472) & 0xffffffff
    if ix < 6 or ix > 197 or ast < ix+2 or ast > ix+193 or bst < 6 or bst > 197:
        return ABI
    n = ix-5
    m = ast-ix-1
    if bst != m+5:
        return ABI
    if valid_object(s,x,a,n,m,1) == 0 or valid_object(s,y,b,m,0,0) == 0:
        return ABI
    if equal_bytes(s,x+496+n+5,y+452,m) == 0:
        return ABI
    if n == m and equal_bytes(s,x+500,y+452,m) == 1:
        return ABI
    site = word(s,x+352)
    if site != 48 and site != 72 and site != 96 and site != 120:
        return ABI
    if word(s,x+360) != 17179869467 or word(s,x+368) != 0:
        return ABI
    i = 0
    while i < 288:
        av = inst(s,x+64+i)
        bv = inst(s,y+64+i)
        if i == site:
            if av != 0x94000000:
                return ABI
        elif (av >> 26) == 37:
            return ABI
        if (bv >> 26) == 37:
            return ABI
        i = i+4
    strings_at = 760
    section_names_at = strings_at+n+m+6
    note_at = section_names_at+60
    headers_at = (note_at+7) & 18446744073709551608
    size = headers_at+448
    if size > 4096:
        return ABI
    i = 0
    while i < size:
        store(o,8+i,0)
        i = i+1
    field(o,0,0x00010102464c457f,8)
    field(o,16,1,2)
    field(o,18,183,2)
    field(o,20,1,4)
    field(o,40,headers_at,8)
    field(o,52,64,2)
    field(o,58,64,2)
    field(o,60,7,2)
    field(o,62,5,2)
    copy(s,o,x+64,64,288)
    copy(s,o,y+64,352,288)
    field(o,64+site,0x94000000 | ((288-site) >> 2),4)
    sym = 640
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,sym+72,4,4)
    field(o,sym+76,18,1)
    field(o,sym+78,1,2)
    field(o,sym+88,288,8)
    field(o,sym+96,n+5,4)
    field(o,sym+100,18,1)
    field(o,sym+102,1,2)
    field(o,sym+104,288,8)
    field(o,sym+112,288,8)
    field(o,strings_at+1,0x7824,2)
    copy(s,o,x+500,strings_at+4,n)
    copy(s,o,y+452,strings_at+n+5,m)
    section_names(o,section_names_at)
    section(o,headers_at+64,1,1,6,64,576,0,0,16,0)
    section(o,headers_at+128,7,4,0,sym,0,3,1,8,24)
    section(o,headers_at+192,18,2,0,sym,120,4,3,8,24)
    section(o,headers_at+256,26,3,0,strings_at,n+m+6,0,0,1,0)
    section(o,headers_at+320,34,3,0,section_names_at,60,0,0,1,0)
    section(o,headers_at+384,44,1,0,note_at,0,0,0,1,0)
    put(o,0,size,8)
    put(w,0,size+8,8)
    return 0

def valid_header(s:readbuf,base:u64,size:u64) -> u64:
    h = word(s,base+40)
    if h < 64 or h > size-448 or h+448 != size or (h & 7) != 0:
        return 0
    if word(s,base) != 0x00010102464c457f or word(s,base+8) != 0 or word(s,base+16) != 0x0000000100b70001 or word(s,base+24) != 0 or word(s,base+32) != 0 or word(s,base+48) != 0x0000004000000000 or word(s,base+56) != 0x0005000700400000:
        return 0
    i = 0
    while i < 64:
        if byte(s,base+h+i) != 0:
            return 0
        i = i+1
    return 1

def valid_object(s:readbuf,base:u64,size:u64,n:u64,m:u64,caller:u64) -> u64:
    h = word(s,base+40)
    rel = 352
    rs = 0
    sym = 352
    syms = 96
    strings = 448
    slen = n+5
    if caller == 1:
        rs = 24
        sym = 376
        syms = 120
        strings = 496
        slen = n+m+6
    sn = strings+slen
    note = sn+60
    if h != ((note+7) & 18446744073709551608) or h+448 != size:
        return 0
    if check_section(s,base+h+64,1,1,6,64,288,0,0,16,0) == 0 or check_section(s,base+h+128,7,4,0,rel,rs,3,1,8,24) == 0 or check_section(s,base+h+192,18,2,0,sym,syms,4,3,8,24) == 0:
        return 0
    if check_section(s,base+h+256,26,3,0,strings,slen,0,0,1,0) == 0 or check_section(s,base+h+320,34,3,0,sn,60,0,0,1,0) == 0 or check_section(s,base+h+384,44,1,0,note,0,0,0,1,0) == 0:
        return 0
    t = base+sym
    if word(s,t) != 0 or word(s,t+8) != 0 or word(s,t+16) != 0 or word(s,t+24) != 0x0001000300000000 or word(s,t+32) != 0 or word(s,t+40) != 0 or word(s,t+48) != 0x0001000000000001 or word(s,t+56) != 0 or word(s,t+64) != 0 or word(s,t+72) != 0x0001001200000004 or word(s,t+80) != 0 or word(s,t+88) != 288:
        return 0
    if caller == 1:
        if word(s,t+96) != (n+5 | 0x0000001200000000) or word(s,t+104) != 0 or word(s,t+112) != 0:
            return 0
    t = base+strings
    if byte(s,t) != 0 or byte(s,t+1) != 36 or byte(s,t+2) != 120 or byte(s,t+3) != 0 or byte(s,t+4+n) != 0 or valid_name_at(s,t+4,n) == 0:
        return 0
    if caller == 1:
        if byte(s,t+n+m+5) != 0 or valid_name_at(s,t+n+5,m) == 0:
            return 0
    t = base+sn
    if word(s,t) != 0x2e00747865742e00 or word(s,t+8) != 0x7865742e616c6572 or word(s,t+16) != 0x61746d79732e0074 or word(s,t+24) != 0x61747274732e0062 or word(s,t+32) != 0x72747368732e0062 or word(s,t+40) != 0x746f6e2e00626174 or word(s,t+48) != 0x74732d554e472e65 or inst(s,t+56) != 0x6b6361:
        return 0
    i = note
    while i < h:
        if byte(s,base+i) != 0:
            return 0
        i = i+1
    return 1

def check_section(s:readbuf,at:u64,name:u64,kind:u64,flags:u64,offset:u64,size:u64,link:u64,info:u64,alignment:u64,entsize:u64) -> u64:
    if word(s,at) != (name | (kind << 32)) or word(s,at+8) != flags or word(s,at+16) != 0 or word(s,at+24) != offset or word(s,at+32) != size or word(s,at+40) != (link | (info << 32)) or word(s,at+48) != alignment or word(s,at+56) != entsize:
        return 0
    return 1

def equal_bytes(s:readbuf,a:u64,b:u64,n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s,a+i) != byte(s,b+i):
            return 0
        i = i+1
    return 1

def valid_name_at(s:readbuf,base:u64,size:u64) -> u64:
    i = 0
    while i < size:
        c = byte(s,base+i)
        if c == 95 or (c >= 65 and c <= 90) or (c >= 97 and c <= 122):
            i = i+1
        elif i != 0 and c >= 48 and c <= 57:
            i = i+1
        else:
            return 0
    return 1

def inst(s:readbuf,at:u64) -> u64:
    return byte(s,at) | (byte(s,at+1) << 8) | (byte(s,at+2) << 16) | (byte(s,at+3) << 24)
'''
def document():
    nodes=ast.parse(SOURCE).body+[n for n in ast.parse(oc.SOURCE).body if n.name in {'section','section_names','copy','field','put','word'}]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=nodes,type_ignores=[]))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_modular_linker','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
