"""Independent compact, ordinary pure one-block ranked internal-call plan.
Consumes exact existing HCFG6402 packet; old profile is unchanged.
"""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HCFG6402','little');ABI=0xfffffffd
BASE=Path(__file__).resolve().parent.parent/'hia_arm64_authored_calls_cfg_20261224/author.py'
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
            op = word(s,base+128+i*64)
            if op > 4 and op != 8:
                return ABI
            i = i+1
        f = f+1
    # Every function must be reachable from the original root. No ignored
    # malformed or unreachable bodies before output; strict ranked calls.
    reached = 1
    rounds = 0
    while rounds < nf:
        f = 0
        while f < nf:
            if (reached & (1 << f)) != 0:
                base = block_at(nf,f)
                i = 0
                while i < word(s,base+8):
                    rec = base+128+i*64
                    if word(s,rec) == 8:
                        reached = reached | (1 << word(s,rec+32))
                    i = i+1
            f = f+1
        rounds = rounds+1
    if reached != (1 << nf)-1:
        return ABI
    size = start_at(s,nf,nf)
    if size > 2464 or size == 0:
        return ABI
    f = 0
    max_frame = 0
    while f < nf:
        frame = frame_for(s,nf,f)
        if frame > max_frame:
            max_frame = frame
        emit_function(s,o,nf,f)
        f = f+1
    put(o,0,size,8)
    put(o,8,max_frame,8)
    put(w,0,size+16,8)
    return 0

def has_call(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    i = 0
    while i < word(s,b+8):
        if word(s,b+128+i*64) == 8:
            return 1
        i = i+1
    return 0

def frame_for(s:readbuf,nf:u64,f:u64) -> u64:
    if has_call(s,nf,f) == 0:
        return 0
    b = block_at(nf,f)
    return 16*((word(s,b)+word(s,b+8)+2) >> 1)

def words_for(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    p = word(s,b)
    n = word(s,b+8)
    result = 2
    if has_call(s,nf,f) == 1:
        result = 2*(p+n)+p+6
    i = 0
    while i < n:
        rec = b+128+i*64
        op = word(s,rec)
        if op == 1:
            result = result+4
        elif op == 8:
            result = result+word(s,rec+40)+2
        else:
            result = result+1
        i = i+1
    return result

def start_at(s:readbuf,nf:u64,f:u64) -> u64:
    result = 0
    i = 0
    while i < f:
        result = result+4*words_for(s,nf,i)
        i = i+1
    return result

def reg_for(slot:u64,p:u64,call:u64) -> u64:
    if call == 1:
        return 19+slot
    if slot < p:
        return slot
    return 9+slot-p

def mov(dst:u64,src:u64) -> u64:
    return 0xaa0003e0 | (src << 16) | dst

def emit_function(s:readbuf,o:mutbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    p = word(s,b)
    n = word(s,b+8)
    nonleaf = has_call(s,nf,f)
    frame = frame_for(s,nf,f)
    at = start_at(s,nf,f)
    if nonleaf == 1:
        emit(o,at,0xd10003ff | (frame << 10))
        at = at+4
        i = 0
        while i < p+n:
            emit(o,at,str_slot(19+i,i))
            i = i+1
            at = at+4
        emit(o,at,str_slot(30,p+n))
        at = at+4
        i = 0
        while i < p:
            emit(o,at,mov(19+i,i))
            at = at+4
            i = i+1
    i = 0
    while i < n:
        rec = b+128+i*64
        op = word(s,rec)
        r = reg_for(p+i,p,nonleaf)
        if op == 1:
            j = 0
            while j < 4:
                k = 0xd2800000
                if j != 0:
                    k = 0xf2800000
                emit(o,at,k | (j << 21) | (((word(s,rec+24) >> (16*j)) & 65535) << 5) | r)
                at = at+4
                j = j+1
        elif op == 8:
            j = 0
            while j < word(s,rec+40):
                emit(o,at,mov(j,reg_for(call_arg(s,rec,j),p,nonleaf)))
                at = at+4
                j = j+1
            dest = start_at(s,nf,word(s,rec+32))
            emit(o,at,0x94000000 | (((dest-at) >> 2) & 0x03ffffff))
            at = at+4
            emit(o,at,mov(r,0))
            at = at+4
        else:
            l = reg_for(word(s,rec+8),p,nonleaf)
            m = reg_for(word(s,rec+16),p,nonleaf)
            k = 0x8b000000
            if op == 3:
                k = 0xcb000000
            elif op == 4:
                k = 0x9b007c00
            emit(o,at,k | (m << 16) | (l << 5) | r)
            at = at+4
        i = i+1
    emit(o,at,mov(0,reg_for(word(s,b+24),p,nonleaf)))
    at = at+4
    if nonleaf == 1:
        i = 0
        while i < p+n:
            emit(o,at,ldr_slot(19+i,i))
            i = i+1
            at = at+4
        emit(o,at,ldr_slot(30,p+n))
        at = at+4
        emit(o,at,0x910003ff | (frame << 10))
        at = at+4
    emit(o,at,0xd65f03c0)
    return 0
'''
def document():
    spec=importlib.util.spec_from_file_location('original_calls_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    body=ast.parse(SOURCE).body
    body += [n for n in ast.parse(old.SOURCE).body if n.name in {'block_at','valid_edge','call_arg','valid_call','valid_block'}]
    body += [n for n in ast.parse(old.old.SOURCE).body if n.name in {'valid_word','valid_cond','zero_edge','ldr_slot','str_slot','emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_compact_calls','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
