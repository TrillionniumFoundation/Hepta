"""Author explicit HCFG6401 HIA source; runtime HIA computes every target word."""
import ast,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b"HCFG6401","little");ABI=0xfffffffd
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 288 or length(s) > 2080 or length(o) != 2480 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC or word(s,24) != 0:
        return ABI
    n = word(s,8)
    p = word(s,16)
    if n < 1 or n > 8 or p > 4 or length(s) != 32 + 256 * n:
        return ABI
    if word(s,32) != p:
        return ABI
    b = 0
    while b < n:
        if valid_block(s,b,n) == 0:
            return ABI
        b = b + 1
    size = 32 + n * 256
    at = 0
    while at < size:
        emit(o,at,0xd503201f)
        at = at + 4
    emit(o,0,0xd10103ff)
    i = 0
    while i < p:
        emit(o,4+i*4,str_slot(i,i))
        i = i + 1
    emit(o,20,bword(20,32))
    b = 0
    while b < n:
        emit_block(s,o,b)
        b = b + 1
    put(o,0,size,8)
    put(o,8,64,8)
    put(w,0,size+16,8)
    return 0

def valid_word(slot:u64,limit:u64,mask:u64) -> u64:
    if slot >= limit:
        return 0
    if (mask & (1 << slot)) != 0:
        return 0
    return 1

def valid_cond(slot:u64,limit:u64,mask:u64) -> u64:
    if slot >= limit:
        return 0
    if (mask & (1 << slot)) == 0:
        return 0
    return 1

def valid_edge(s:readbuf,base:u64,target:u64,narg:u64,n:u64,limit:u64,mask:u64) -> u64:
    if target >= n or narg > 4:
        return 0
    if word(s,32+256*target) != narg:
        return 0
    i = 0
    while i < 4:
        slot = word(s,base+i*8)
        if i < narg:
            if valid_word(slot,limit,mask) == 0:
                return 0
        else:
            if slot != 0:
                return 0
        i = i + 1
    return 1

def zero_edge(s:readbuf,base:u64) -> u64:
    i = 0
    while i < 4:
        if word(s,base+8*i) != 0:
            return 0
        i = i + 1
    return 1

def valid_block(s:readbuf,b:u64,n:u64) -> u64:
    base = 32+b*256
    p = word(s,base)
    count = word(s,base+8)
    term = word(s,base+16)
    cond = word(s,base+24)
    t0 = word(s,base+32)
    a0 = word(s,base+40)
    t1 = word(s,base+48)
    a1 = word(s,base+56)
    if p > 4 or count > 4 or term < 1 or term > 3:
        return 0
    i = 0
    mask = 0
    while i < 4:
        rec = base+128+i*32
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        if i < count:
            if op < 1 or op > 7:
                return 0
            if op == 1:
                if x != 0 or y != 0:
                    return 0
            else:
                if imm != 0 or valid_word(x,p+i,mask) == 0 or valid_word(y,p+i,mask) == 0:
                    return 0
                if op >= 5:
                    mask = mask | (1 << (p+i))
        else:
            if op != 0 or x != 0 or y != 0 or imm != 0:
                return 0
        i = i+1
    if term == 1:
        if valid_word(cond,p+count,mask) == 0 or t0 != 0 or a0 != 0 or t1 != 0 or a1 != 0:
            return 0
        if zero_edge(s,base+64) == 0 or zero_edge(s,base+96) == 0:
            return 0
    elif term == 2:
        if cond != 0 or t1 != 0 or a1 != 0:
            return 0
        if valid_edge(s,base+64,t0,a0,n,p+count,mask) == 0 or zero_edge(s,base+96) == 0:
            return 0
    else:
        if valid_cond(cond,p+count,mask) == 0:
            return 0
        if valid_edge(s,base+64,t0,a0,n,p+count,mask) == 0 or valid_edge(s,base+96,t1,a1,n,p+count,mask) == 0:
            return 0
    return 1

def emit_block(s:readbuf,o:mutbuf,b:u64) -> u64:
    inbase = 32+b*256
    outbase = 32+b*256
    p = word(s,inbase)
    count = word(s,inbase+8)
    i = 0
    while i < count:
        rec = inbase+128+i*32
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        at = outbase+i*24
        if op == 1:
            emit(o,at,0xd280000b | ((imm & 65535) << 5))
            emit(o,at+4,0xf2a0000b | (((imm >> 16) & 65535) << 5))
            emit(o,at+8,0xf2c0000b | (((imm >> 32) & 65535) << 5))
            emit(o,at+12,0xf2e0000b | (((imm >> 48) & 65535) << 5))
            emit(o,at+16,str_slot(11,p+i))
        else:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,ldr_slot(10,y))
            if op == 2:
                emit(o,at+8,0x8b0a012b)
            elif op == 3:
                emit(o,at+8,0xcb0a012b)
            elif op == 4:
                emit(o,at+8,0x9b0a7d2b)
            else:
                emit(o,at+8,0xeb0a013f)
                code = 0x9a9f07eb
                if op == 5:
                    code = 0x9a9f17eb
                elif op == 7:
                    code = 0x9a9f27eb
                emit(o,at+12,code)
            emit(o,at+16,str_slot(11,p+i))
        i = i+1
    at = outbase+96
    term = word(s,inbase+16)
    cond = word(s,inbase+24)
    t0 = word(s,inbase+32)
    a0 = word(s,inbase+40)
    t1 = word(s,inbase+48)
    a1 = word(s,inbase+56)
    if term == 1:
        emit(o,at,ldr_slot(0,cond))
        emit(o,at+4,0x910103ff)
        emit(o,at+8,0xd65f03c0)
    elif term == 2:
        emit_edge(s,o,inbase+64,at,t0,a0)
    else:
        emit(o,at,ldr_slot(9,cond))
        emit(o,at+4,0xb40001e9)
        emit_edge(s,o,inbase+64,at+8,t0,a0)
        emit_edge(s,o,inbase+96,at+64,t1,a1)
    return 0

def emit_edge(s:readbuf,o:mutbuf,base:u64,at:u64,target:u64,narg:u64) -> u64:
    i = 0
    while i < narg:
        emit(o,at+i*4,ldr_slot(9+i,word(s,base+i*8)))
        i = i+1
    i = 0
    while i < narg:
        emit(o,at+16+i*4,str_slot(9+i,i))
        i = i+1
    emit(o,at+32,bword(at+32,32+target*256))
    return 0

def bword(at:u64,target:u64) -> u64:
    return 0x14000000 | (((target-at) >> 2) & 0x03ffffff)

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
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_pure_cfg","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
