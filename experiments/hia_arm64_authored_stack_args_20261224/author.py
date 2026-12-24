"""HCFG6404 separate bounded single-block pure u64 stack-argument ABI lowerer."""
import ast,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b"HCFG6404","little");ABI=0xfffffffd
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 1088 or length(s) > 4256 or length(o) != 2480 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC or word(s,16) != 0 or word(s,24) != 0:
        return ABI
    nf = word(s,8)
    if nf < 1 or nf > 4 or length(s) != 32+nf*1056:
        return ABI
    f = 0
    while f < nf:
        if valid_function(s,f,nf) == 0:
            return ABI
        f = f+1
    size = nf*544
    at = 0
    while at < size:
        emit(o,at,0xd503201f)
        at = at+4
    f = 0
    while f < nf:
        emit_function(s,o,f)
        f = f+1
    put(o,0,size,8)
    put(o,8,160,8)
    put(w,0,size+16,8)
    return 0

def valid_function(s:readbuf,f:u64,nf:u64) -> u64:
    base = 32+f*1056
    p = word(s,base)
    n = word(s,base+8)
    rank = word(s,base+16)
    r = word(s,base+24)
    if p > 9 or n > 8 or rank >= nf or p+n > 17 or r >= p+n:
        return 0
    i = 0
    while i < 8:
        rec = base+32+i*128
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        target = word(s,rec+32)
        argc = word(s,rec+40)
        if i < n:
            if op < 1 or op > 5 or word(s,rec+120) != 0:
                return 0
            if op == 5:
                if x != 0 or y != 0 or imm != 0 or target >= nf or argc > 9:
                    return 0
                callee = 32+target*1056
                if word(s,callee) != argc or word(s,callee+16) >= rank:
                    return 0
                j = 0
                while j < 9:
                    arg = word(s,rec+48+j*8)
                    if j < argc:
                        if arg >= p+i:
                            return 0
                    else:
                        if arg != 0:
                            return 0
                    j = j+1
            else:
                if target != 0 or argc != 0 or zeros(s,rec+48,9) == 0:
                    return 0
                if op == 1:
                    if x != 0 or y != 0:
                        return 0
                else:
                    if imm != 0 or x >= p+i or y >= p+i:
                        return 0
        else:
            if zeros(s,rec,16) == 0:
                return 0
        i = i+1
    return 1

def zeros(s:readbuf,at:u64,count:u64) -> u64:
    i = 0
    while i < count:
        if word(s,at+8*i) != 0:
            return 0
        i = i+1
    return 1

def emit_function(s:readbuf,o:mutbuf,f:u64) -> u64:
    base = 32+f*1056
    start = f*544
    p = word(s,base)
    n = word(s,base+8)
    r = word(s,base+24)
    emit(o,start,0xd10283ff)
    emit(o,start+4,str_slot(30,19))
    i = 0
    while i < p and i < 8:
        emit(o,start+8+i*4,str_slot(i,i+2))
        i = i+1
    if p == 9:
        emit(o,start+40,ldr_slot(9,20))
        emit(o,start+44,str_slot(9,10))
    emit(o,start+56,0x14000002)
    i = 0
    while i < n:
        rec = base+32+i*128
        at = start+64+i*56
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        if op == 5:
            emit_call(s,o,rec,at,p+i+2)
        elif op == 1:
            emit(o,at,0xd280000b | ((imm & 65535) << 5))
            emit(o,at+4,0xf2a0000b | (((imm >> 16) & 65535) << 5))
            emit(o,at+8,0xf2c0000b | (((imm >> 32) & 65535) << 5))
            emit(o,at+12,0xf2e0000b | (((imm >> 48) & 65535) << 5))
            emit(o,at+16,str_slot(11,p+i+2))
        else:
            emit(o,at,ldr_slot(9,x+2))
            emit(o,at+4,ldr_slot(10,y+2))
            code = 0x8b0a012b
            if op == 3:
                code = 0xcb0a012b
            elif op == 4:
                code = 0x9b0a7d2b
            emit(o,at+8,code)
            emit(o,at+16,str_slot(11,p+i+2))
        i = i+1
    at = start+512
    emit(o,at,ldr_slot(0,r+2))
    emit(o,at+4,ldr_slot(30,19))
    emit(o,at+8,0x910283ff)
    emit(o,at+12,0xd65f03c0)
    return 0

def emit_call(s:readbuf,o:mutbuf,rec:u64,at:u64,result:u64) -> u64:
    target = word(s,rec+32)
    argc = word(s,rec+40)
    i = 0
    while i < argc and i < 8:
        emit(o,at+4*i,ldr_slot(i,word(s,rec+48+i*8)+2))
        i = i+1
    if argc == 9:
        emit(o,at+32,ldr_slot(9,word(s,rec+112)+2))
        emit(o,at+36,str_slot(9,0))
    emit(o,at+40,0x94000000 | (((target*544-(at+40)) >> 2) & 0x03ffffff))
    emit(o,at+44,str_slot(0,result))
    return 0

def ldr_slot(reg:u64,slot:u64) -> u64:
    return 0xf94003e0 | (slot << 10) | reg

def str_slot(reg:u64,slot:u64) -> u64:
    return 0xf90003e0 | (slot << 10) | reg

def emit(o:mutbuf,at:u64,value:u64) -> u64:
    put(o,16+at,value,4)
    return 0

def put(o:mutbuf,at:u64,value:u64,size:u64) -> u64:
    i = 0
    while i < size:
        store(o,at+i,(value >> (i*8)) & 255)
        i = i+1
    return 0

def word(s:readbuf,at:u64) -> u64:
    i = 0
    value = 0
    while i < 8:
        value = value | (byte(s,at+i) << (i*8))
        i = i+1
    return value
'''
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={"ABI":ABI,"MAGIC":MAGIC}
            return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_stack_args","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
