"""Author separate HCFG6402 HIA machine lowering with bounded acyclic calls."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b"HCFG6402","little");ABI=0xfffffffd
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_pure_cfg_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8"
spec=importlib.util.spec_from_file_location("hia_cfg_v1_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 448 or length(s) > 3232 or length(o) != 2480 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC or word(s,24) != 0:
        return ABI
    nf = word(s,8)
    nb = word(s,16)
    if nf < 1 or nf > 4 or nb < 1 or nb > 8 or length(s) != 32+nf*32+nb*384:
        return ABI
    first = 0
    f = 0
    while f < nf:
        fc = word(s,32+f*32+8)
        arity = word(s,32+f*32+16)
        rank = word(s,32+f*32+24)
        if word(s,32+f*32) != first or fc < 1 or fc > nb-first or arity > 4 or rank >= nf:
            return ABI
        if word(s,block_at(nf,first)) != arity:
            return ABI
        b = first
        while b < first+fc:
            if valid_block(s,b,nf,first,first+fc,rank) == 0:
                return ABI
            b = b+1
        first = first+fc
        f = f+1
    if first != nb:
        return ABI
    size = nf*32+nb*256
    at = 0
    while at < size:
        emit(o,at,0xd503201f)
        at = at+4
    f = 0
    while f < nf:
        at = f*32+word(s,32+f*32)*256
        emit(o,at,0xd10143ff)
        emit(o,at+4,str_slot(30,8))
        i = 0
        arity = word(s,32+f*32+16)
        while i < arity:
            emit(o,at+8+i*4,str_slot(i,i))
            i = i+1
        emit(o,at+24,bword(at+24,code_at(f,word(s,32+f*32))))
        b = word(s,32+f*32)
        end = b+word(s,32+f*32+8)
        while b < end:
            emit_block(s,o,b,nf,f)
            b = b+1
        f = f+1
    put(o,0,size,8)
    put(o,8,80,8)
    put(w,0,size+16,8)
    return 0

def block_at(nf:u64,b:u64) -> u64:
    return 32+nf*32+b*384

def code_at(f:u64,b:u64) -> u64:
    return (f+1)*32+b*256

def valid_edge(s:readbuf,base:u64,target:u64,narg:u64,nf:u64,first:u64,end:u64,limit:u64,mask:u64) -> u64:
    if target < first or target >= end or narg > 4:
        return 0
    if word(s,block_at(nf,target)) != narg:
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
        i = i+1
    return 1

def call_arg(s:readbuf,rec:u64,i:u64) -> u64:
    at = rec+8+i*8
    if i >= 2:
        at = rec+32+i*8
    return word(s,at)

def valid_call(s:readbuf,rec:u64,nf:u64,rank:u64,limit:u64,mask:u64) -> u64:
    target = word(s,rec+32)
    argc = word(s,rec+40)
    if target >= nf or argc > 4 or word(s,rec+24) != 0:
        return 0
    if word(s,32+target*32+24) >= rank or word(s,32+target*32+16) != argc:
        return 0
    i = 0
    while i < 4:
        slot = call_arg(s,rec,i)
        if i < argc:
            if valid_word(slot,limit,mask) == 0:
                return 0
        else:
            if slot != 0:
                return 0
        i = i+1
    return 1

def valid_block(s:readbuf,b:u64,nf:u64,first:u64,end:u64,rank:u64) -> u64:
    base = block_at(nf,b)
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
        rec = base+128+i*64
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        if i < count:
            if op < 1 or op > 8:
                return 0
            if op == 8:
                if valid_call(s,rec,nf,rank,p+i,mask) == 0:
                    return 0
            else:
                if zero_edge(s,rec+32) == 0:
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
            if zero_edge(s,rec) == 0 or zero_edge(s,rec+32) == 0:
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
        if valid_edge(s,base+64,t0,a0,nf,first,end,p+count,mask) == 0 or zero_edge(s,base+96) == 0:
            return 0
    else:
        if valid_cond(cond,p+count,mask) == 0:
            return 0
        if valid_edge(s,base+64,t0,a0,nf,first,end,p+count,mask) == 0 or valid_edge(s,base+96,t1,a1,nf,first,end,p+count,mask) == 0:
            return 0
    return 1

def emit_block(s:readbuf,o:mutbuf,b:u64,nf:u64,f:u64) -> u64:
    inbase = block_at(nf,b)
    outbase = code_at(f,b)
    p = word(s,inbase)
    count = word(s,inbase+8)
    i = 0
    while i < count:
        rec = inbase+128+i*64
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        at = outbase+i*24
        if op == 8:
            emit_call(s,o,rec,at,p+i)
        elif op == 1:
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
        emit(o,at+4,ldr_slot(30,8))
        emit(o,at+8,0x910143ff)
        emit(o,at+12,0xd65f03c0)
    elif term == 2:
        emit_edge(s,o,inbase+64,at,t0,a0,f)
    else:
        emit(o,at,ldr_slot(9,cond))
        emit(o,at+4,0xb40001e9)
        emit_edge(s,o,inbase+64,at+8,t0,a0,f)
        emit_edge(s,o,inbase+96,at+64,t1,a1,f)
    return 0

def emit_call(s:readbuf,o:mutbuf,rec:u64,at:u64,result:u64) -> u64:
    argc = word(s,rec+40)
    target = word(s,rec+32)
    i = 0
    while i < argc:
        emit(o,at+4*i,ldr_slot(i,call_arg(s,rec,i)))
        i = i+1
    emit(o,at+16,0x94000000 | (((target*32+word(s,32+target*32)*256-(at+16)) >> 2) & 0x03ffffff))
    emit(o,at+20,str_slot(0,result))
    return 0

def emit_edge(s:readbuf,o:mutbuf,base:u64,at:u64,target:u64,narg:u64,f:u64) -> u64:
    i = 0
    while i < narg:
        emit(o,at+i*4,ldr_slot(9+i,word(s,base+i*8)))
        i = i+1
    i = 0
    while i < narg:
        emit(o,at+16+i*4,str_slot(9+i,i))
        i = i+1
    emit(o,at+32,bword(at+32,code_at(f,target)))
    return 0
'''
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={"ABI":ABI,"MAGIC":MAGIC}
            return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    body=ast.parse(SOURCE).body
    additions={"valid_word","valid_cond","zero_edge","bword","ldr_slot","str_slot","emit","put","word"}
    body += [n for n in ast.parse(old.SOURCE).body if n.name in additions]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_calls_cfg","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
