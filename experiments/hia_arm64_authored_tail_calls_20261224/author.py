"""Explicit nonrecursive pure terminal-tail HIA plan; original HCFG6402 packet unchanged."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HCFG6402','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_calls_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='91dcf41073e81305b0fad1e0e5e7abbd43096383138273cc0410f6735e7c0619'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 448 or length(s) > 1696 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,24) != 0:
        return ABI
    nf = word(s,8)
    if nf < 1 or nf > 4 or word(s,16) != nf or length(s) != 32+nf*416:
        return ABI
    f = 0
    while f < nf:
        base = block_at(nf,f)
        p = word(s,32+f*32+16)
        rank = word(s,32+f*32+24)
        if word(s,32+f*32) != f or word(s,32+f*32+8) != 1 or p > 4 or rank >= nf or word(s,base) != p or word(s,base+16) != 1:
            return ABI
        if valid_block(s,f,nf,f,f+1,rank) == 0:
            return ABI
        n = word(s,base+8)
        i = 0
        while i < n:
            rec = base+128+i*64
            op = word(s,rec)
            if op > 4:
                if op != 8 or n != 1 or word(s,base+24) != p or word(s,rec+40) != p:
                    return ABI
                j = 0
                while j < p:
                    if call_arg(s,rec,j) >= p:
                        return ABI
                    j = j+1
            i = i+1
        f = f+1
    # Every function must be reachable from root through the single tail edge.
    seen = 1
    f = 0
    rounds = 0
    while is_tail(s,nf,f) == 1:
        f = word(s,block_at(nf,f)+160)
        if (seen & (1 << f)) != 0 or rounds >= nf:
            return ABI
        seen = seen | (1 << f)
        rounds = rounds+1
    if seen != (1 << nf)-1:
        return ABI
    size = start_at(s,nf,nf)
    if size == 0 or size > 2464:
        return ABI
    f = 0
    while f < nf:
        emit_function(s,o,nf,f)
        f = f+1
    put(o,0,size,8)
    put(o,8,0,8)
    put(w,0,size+16,8)
    return 0

def is_tail(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    if word(s,b+8) == 1 and word(s,b+128) == 8:
        return 1
    return 0

def words_for(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    p = word(s,b)
    if is_tail(s,nf,f) == 1:
        return 2*p+1
    n = word(s,b+8)
    result = 2
    i = 0
    while i < n:
        if word(s,b+128+i*64) == 1:
            result = result+4
        else:
            result = result+1
        i = i+1
    return result

def start_at(s:readbuf,nf:u64,f:u64) -> u64:
    at = 0
    i = 0
    while i < f:
        at = at+4*words_for(s,nf,i)
        i = i+1
    return at

def reg_for(slot:u64,p:u64) -> u64:
    if slot < p:
        return slot
    return 9+slot-p

def mov(dst:u64,src:u64) -> u64:
    return 0xaa0003e0 | (src << 16) | dst

def emit_function(s:readbuf,o:mutbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    p = word(s,b)
    at = start_at(s,nf,f)
    if is_tail(s,nf,f) == 1:
        rec = b+128
        i = 0
        while i < p:
            emit(o,at,mov(9+i,call_arg(s,rec,i)))
            at = at+4
            i = i+1
        i = 0
        while i < p:
            emit(o,at,mov(i,9+i))
            at = at+4
            i = i+1
        dest = start_at(s,nf,word(s,rec+32))
        emit(o,at,0x14000000 | (((dest-at) >> 2) & 0x03ffffff))
        return 0
    i = 0
    while i < word(s,b+8):
        rec = b+128+i*64
        op = word(s,rec)
        r = reg_for(p+i,p)
        if op == 1:
            j = 0
            while j < 4:
                k = 0xd2800000
                if j != 0:
                    k = 0xf2800000
                emit(o,at,k | (j << 21) | (((word(s,rec+24) >> (16*j)) & 65535) << 5) | r)
                at = at+4
                j = j+1
        else:
            l = reg_for(word(s,rec+8),p)
            m = reg_for(word(s,rec+16),p)
            k = 0x8b000000
            if op == 3:
                k = 0xcb000000
            elif op == 4:
                k = 0x9b007c00
            emit(o,at,k | (m << 16) | (l << 5) | r)
            at = at+4
        i = i+1
    emit(o,at,mov(0,reg_for(word(s,b+24),p)))
    emit(o,at+4,0xd65f03c0)
    return 0
'''
def document():
    spec=importlib.util.spec_from_file_location('original_calls_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            vals={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(vals[node.id]),node) if node.id in vals else node
    body=ast.parse(SOURCE).body+[n for n in ast.parse(old.SOURCE).body if n.name in {'block_at','valid_edge','call_arg','valid_call','valid_block'}]+[n for n in ast.parse(old.old.SOURCE).body if n.name in {'valid_word','valid_cond','zero_edge','emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_tail_calls','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
