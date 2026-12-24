"""Explicit native HIA register-direct leaf plan, consuming original HIALOW01 name packet."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HIALOW01','little');ABI=0xfffffffd;NIL=(1<<64)-1
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 624 or length(s) > 7968 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC:
        return ABI
    p = word(s,8)
    n = word(s,16)
    width = word(s,24)
    r = word(s,32)
    if p > 6 or n > 12 or p+n < 1 or length(s) != 192+(p+n)*432 or (width != 8 and width != 32 and width != 64):
        return ABI
    if word(s,40) != 0 or word(s,48) != 0 or word(s,56) != 0 or valid_name(s,64,r,0) == 0:
        return ABI
    i = 0
    while i < p+n:
        base = 192+i*432
        op = word(s,base)
        value = word(s,base+16)
        rn = word(s,base+24)
        ln = word(s,base+32)
        mn = word(s,base+40)
        if word(s,base+8) != width or valid_name(s,base+48,rn,0) == 0 or resolve(s,base+48,rn,i) != NIL:
            return ABI
        if i < p:
            if op != 0 or value != 0 or ln != 0 or mn != 0 or valid_name(s,base+176,ln,1) == 0 or valid_name(s,base+304,mn,1) == 0:
                return ABI
        elif op == 1:
            if ln != 0 or mn != 0 or (width == 8 and value > 255) or (width == 32 and value > 4294967295) or valid_name(s,base+176,ln,1) == 0 or valid_name(s,base+304,mn,1) == 0:
                return ABI
        elif op >= 2 and op <= 4:
            if value != 0 or valid_name(s,base+176,ln,0) == 0 or valid_name(s,base+304,mn,0) == 0 or resolve(s,base+176,ln,i) == NIL or resolve(s,base+304,mn,i) == NIL:
                return ABI
        else:
            return ABI
        i = i+1
    returned = resolve(s,64,r,p+n)
    if returned == NIL:
        return ABI
    # Explicit selected pure backward liveness plan. All dead operations
    # were still validated above; no effects or trapping operations admitted.
    live = 1 << returned
    i = p+n
    while i > p:
        i = i-1
        if (live & (1 << i)) != 0:
            base = 192+i*432
            if word(s,base) >= 2:
                l = resolve(s,base+176,word(s,base+32),i)
                m = resolve(s,base+304,word(s,base+40),i)
                live = live | (1 << l) | (1 << m)
    at = 0
    i = 0
    while i < p:
        if (live & (1 << i)) != 0:
            if width == 8:
                at = emit(o,at,0xd3401c00 | (i << 5) | i)
            elif width == 32:
                at = emit(o,at,0xd3407c00 | (i << 5) | i)
        i = i+1
    i = p
    while i < p+n:
        if (live & (1 << i)) != 0:
            base = 192+i*432
            op = word(s,base)
            dst = target_reg(i,p)
            if op == 1:
                at = constant(o,at,dst,width,word(s,base+16))
            else:
                l = target_reg(resolve(s,base+176,word(s,base+32),i),p)
                m = target_reg(resolve(s,base+304,word(s,base+40),i),p)
                code = 0x0b000000
                if op == 3:
                    code = 0x4b000000
                elif op == 4:
                    code = 0x1b007c00
                if width == 64:
                    code = code | 0x80000000
                at = emit(o,at,code | (m << 16) | (l << 5) | dst)
                if width == 8:
                    at = emit(o,at,0xd3401c00 | (dst << 5) | dst)
        i = i+1
    result = target_reg(returned,p)
    if result != 0:
        at = emit(o,at,0xaa0003e0 | (result << 16))
    at = emit(o,at,0xd65f03c0)
    put(o,0,at,8)
    put(o,8,0,8)
    put(w,0,16+at,8)
    return 0

def target_reg(slot:u64,p:u64) -> u64:
    if slot < p:
        return slot
    return 6+slot-p

def resolve(s:readbuf,name:u64,n:u64,upto:u64) -> u64:
    i = 0
    while i < upto:
        base = 192+i*432
        if word(s,base+24) == n:
            match = 1
            j = 0
            while j < n:
                if byte(s,name+j) != byte(s,base+48+j):
                    match = 0
                j = j+1
            if match == 1:
                return i
        i = i+1
    return NIL

def valid_name(s:readbuf,at:u64,n:u64,allow_empty:u64) -> u64:
    if n > 128 or (n == 0 and allow_empty == 0):
        return 0
    i = 0
    while i < n:
        c = byte(s,at+i)
        if c == 95 or (c >= 65 and c <= 90) or (c >= 97 and c <= 122):
            i = i+1
        elif i != 0 and c >= 48 and c <= 57:
            i = i+1
        else:
            return 0
    while i < 128:
        if byte(s,at+i) != 0:
            return 0
        i = i+1
    return 1

def constant(o:mutbuf,at:u64,dst:u64,width:u64,value:u64) -> u64:
    chunks = 4
    z = 0xd2800000
    neg = 0x92800000
    keep = 0xf2800000
    if width != 64:
        chunks = 2
        z = 0x52800000
        neg = 0x12800000
        keep = 0x72800000
    if width == 8:
        return emit(o,at,z | (value << 5) | dst)
    nz = 0
    nn = 0
    j = 0
    while j < chunks:
        v = (value >> (16*j)) & 65535
        if v != 0:
            nz = nz+1
        if v != 65535:
            nn = nn+1
        j = j+1
    mode = 0
    default = 0
    if nn < nz:
        mode = 1
        default = 65535
    first = 1
    j = 0
    while j < chunks:
        v = (value >> (16*j)) & 65535
        if v != default:
            if first == 1:
                if mode == 1:
                    at = emit(o,at,neg | (j << 21) | ((65535-v) << 5) | dst)
                else:
                    at = emit(o,at,z | (j << 21) | (v << 5) | dst)
                first = 0
            else:
                at = emit(o,at,keep | (j << 21) | (v << 5) | dst)
        j = j+1
    if first == 1:
        if mode == 1:
            at = emit(o,at,neg | dst)
        else:
            at = emit(o,at,z | dst)
    return at

def emit(o:mutbuf,at:u64,value:u64) -> u64:
    put(o,16+at,value,4)
    return at+4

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
            values={'ABI':ABI,'MAGIC':MAGIC,'NIL':NIL};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(SOURCE))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_register_leaf','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
