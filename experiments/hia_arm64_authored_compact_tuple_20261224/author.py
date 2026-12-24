"""Separate compact ordered u64 tuple/void calls on unchanged HCFG6403 packet."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HCFG6403','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_tuple_calls_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='7d8336f39298a3321199729a0c86c56b5542d52d24b4a07c1aa51d402bbfaf5b'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 464 or length(s) > 1760 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,24) != 0:
        return ABI
    nf = word(s,8)
    if nf < 1 or nf > 4 or word(s,16) != nf or length(s) != 32+nf*432:
        return ABI
    f = 0
    while f < nf:
        base = block_at(nf,f)
        p = word(s,32+f*48+16)
        rank = word(s,32+f*48+24)
        rets = word(s,32+f*48+32)
        if word(s,32+f*48) != f or word(s,32+f*48+8) != 1 or p > 4 or rank >= nf or rets > 2 or word(s,32+f*48+40) != 0 or word(s,base) != p or word(s,base+16) != 1:
            return ABI
        if f == 0 and rets != 1:
            return ABI
        if valid_block(s,f,nf,f,f+1,rank,rets) == 0:
            return ABI
        i = 0
        while i < word(s,base+8):
            op = word(s,base+128+i*64)
            if op > 4 and op != 8:
                return ABI
            i = i+1
        f = f+1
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
    if size == 0 or size > 2464:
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

def slots_for(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    slots = word(s,b)
    i = 0
    while i < word(s,b+8):
        rec = b+128+i*64
        if word(s,rec) == 8:
            slots = slots+word(s,rec+24)
        else:
            slots = slots+1
        i = i+1
    return slots

def frame_for(s:readbuf,nf:u64,f:u64) -> u64:
    if has_call(s,nf,f) == 0:
        return 0
    return 16*((slots_for(s,nf,f)+2) >> 1)

def words_for(s:readbuf,nf:u64,f:u64) -> u64:
    b = block_at(nf,f)
    p = word(s,b)
    rets = word(s,32+f*48+32)
    result = 1+rets
    if has_call(s,nf,f) == 1:
        result = 2*slots_for(s,nf,f)+p+5+rets
    elif rets == 2:
        result = 5
    i = 0
    while i < word(s,b+8):
        rec = b+128+i*64
        op = word(s,rec)
        if op == 1:
            result = result+4
        elif op == 8:
            result = result+word(s,rec+40)+1+word(s,rec+24)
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

def reg_for(slot:u64,p:u64,nonleaf:u64) -> u64:
    if nonleaf == 1:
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
    rets = word(s,32+f*48+32)
    slots = slots_for(s,nf,f)
    defined = p
    nonleaf = has_call(s,nf,f)
    frame = frame_for(s,nf,f)
    at = start_at(s,nf,f)
    if nonleaf == 1:
        emit(o,at,0xd10003ff | (frame << 10))
        at = at+4
        i = 0
        while i < slots:
            emit(o,at,str_slot(19+i,i))
            at = at+4
            i = i+1
        emit(o,at,str_slot(30,slots))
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
        if op == 8:
            j = 0
            while j < word(s,rec+40):
                emit(o,at,mov(j,reg_for(call_arg(s,rec,j),p,nonleaf)))
                at = at+4
                j = j+1
            dest = start_at(s,nf,word(s,rec+32))
            emit(o,at,0x94000000 | (((dest-at) >> 2) & 0x03ffffff))
            at = at+4
            j = 0
            while j < word(s,rec+24):
                emit(o,at,mov(reg_for(defined,p,nonleaf),j))
                defined = defined+1
                at = at+4
                j = j+1
        else:
            r = reg_for(defined,p,nonleaf)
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
                l = reg_for(word(s,rec+8),p,nonleaf)
                m = reg_for(word(s,rec+16),p,nonleaf)
                k = 0x8b000000
                if op == 3:
                    k = 0xcb000000
                elif op == 4:
                    k = 0x9b007c00
                emit(o,at,k | (m << 16) | (l << 5) | r)
                at = at+4
            defined = defined+1
        i = i+1
    if rets == 2 and nonleaf == 0:
        emit(o,at,mov(13,reg_for(word(s,b+24),p,nonleaf)))
        emit(o,at+4,mov(14,reg_for(word(s,b+32),p,nonleaf)))
        emit(o,at+8,mov(0,13))
        emit(o,at+12,mov(1,14))
        at = at+16
    else:
        if rets > 0:
            emit(o,at,mov(0,reg_for(word(s,b+24),p,nonleaf)))
            at = at+4
        if rets > 1:
            emit(o,at,mov(1,reg_for(word(s,b+32),p,nonleaf)))
            at = at+4
    if nonleaf == 1:
        i = 0
        while i < slots:
            emit(o,at,ldr_slot(19+i,i))
            at = at+4
            i = i+1
        emit(o,at,ldr_slot(30,slots))
        at = at+4
        emit(o,at,0x910003ff | (frame << 10))
        at = at+4
    emit(o,at,0xd65f03c0)
    return 0
'''
def document():
    spec=importlib.util.spec_from_file_location('original_tuple_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            vals={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(vals[node.id]),node) if node.id in vals else node
    body=ast.parse(SOURCE).body+[n for n in ast.parse(old.SOURCE).body if n.name in {'block_at','valid_edge','call_arg','valid_call','valid_block'}]+[n for n in ast.parse(old.old.old.SOURCE).body if n.name in {'valid_word','valid_cond','zero_edge','ldr_slot','str_slot','emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_compact_tuple','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
