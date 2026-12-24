"""Native HIA mixed-width HCFG6406 machine lowering, independently selected."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8'
spec=importlib.util.spec_from_file_location('old_cfg_lower',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MAGIC=int.from_bytes(b'HCFG6406','little');ABI=0xfffffffd
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 352 or length(s) > 2592 or length(o) != 2480 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC:
        return ABI
    n = word(s,8)
    p = word(s,16)
    ret = word(s,24)
    if n < 1 or n > 8 or p > 4 or ret < 1 or ret > 3 or length(s) != 32+n*320:
        return ABI
    if word(s,32) != p:
        return ABI
    i = 0
    while i < p:
        if word(s,160+i*8) < 1 or word(s,160+i*8) > 3:
            return ABI
        i = i+1
    b = 0
    while b < n:
        if valid_block(s,b,n,ret) == 0:
            return ABI
        b = b+1
    size = 48+n*256
    at = 0
    while at < size:
        emit(o,at,0xd503201f)
        at = at+4
    emit(o,0,0xd10103ff)
    i = 0
    while i < p:
        typ = word(s,160+i*8)
        emit(o,4+i*8,normalize(i,typ))
        emit(o,8+i*8,str_slot(i,i))
        i = i+1
    emit(o,36,bword(36,48))
    b = 0
    while b < n:
        emit_block(s,o,b)
        b = b+1
    put(o,0,size,8)
    put(o,8,64,8)
    put(w,0,size+16,8)
    return 0

def slot_type(types:u64,slot:u64,limit:u64) -> u64:
    if slot >= limit:
        return 0
    return (types >> (slot*3)) & 7

def valid_edge(s:readbuf,base:u64,target:u64,count:u64,n:u64,limit:u64,types:u64) -> u64:
    if target >= n or count > 4 or word(s,32+target*320) != count:
        return 0
    i = 0
    while i < 4:
        v = word(s,base+i*8)
        if i < count:
            typ = slot_type(types,v,limit)
            if typ == 0 or typ != word(s,32+target*320+128+i*8):
                return 0
        elif v != 0:
            return 0
        i = i+1
    return 1

def valid_block(s:readbuf,b:u64,n:u64,ret:u64) -> u64:
    base = 32+b*320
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
    types = 0
    i = 0
    while i < 4:
        typ = word(s,base+128+i*8)
        if i < p:
            if typ < 1 or typ > 4:
                return 0
            types = types | (typ << (i*3))
        elif typ != 0:
            return 0
        i = i+1
    i = 0
    while i < 4:
        rec = base+160+i*40
        op = word(s,rec)
        x = word(s,rec+8)
        y = word(s,rec+16)
        imm = word(s,rec+24)
        typ = word(s,rec+32)
        if i < count:
            if op < 1 or op > 8 or typ < 1 or typ > 4:
                return 0
            if op == 1:
                if typ == 4 or x != 0 or y != 0 or (typ == 1 and imm > 255) or (typ == 2 and imm > 4294967295):
                    return 0
            elif op == 8:
                t = slot_type(types,x,p+i)
                if typ == 4 or t < 1 or t > 3 or imm != 0 or y != 0:
                    return 0
            else:
                t = slot_type(types,x,p+i)
                if t < 1 or t > 3 or t != slot_type(types,y,p+i) or imm != 0:
                    return 0
                if op >= 5:
                    if typ != 4:
                        return 0
                elif typ != t:
                    return 0
            types = types | (typ << ((p+i)*3))
        elif op != 0 or x != 0 or y != 0 or imm != 0 or typ != 0:
            return 0
        i = i+1
    if term == 1:
        if slot_type(types,cond,p+count) != ret or t0 != 0 or a0 != 0 or t1 != 0 or a1 != 0 or zero_edge(s,base+64) == 0 or zero_edge(s,base+96) == 0:
            return 0
    elif term == 2:
        if cond != 0 or t1 != 0 or a1 != 0 or valid_edge(s,base+64,t0,a0,n,p+count,types) == 0 or zero_edge(s,base+96) == 0:
            return 0
    elif slot_type(types,cond,p+count) != 4 or valid_edge(s,base+64,t0,a0,n,p+count,types) == 0 or valid_edge(s,base+96,t1,a1,n,p+count,types) == 0:
        return 0
    return 1

def normalize(reg:u64,typ:u64) -> u64:
    if typ == 1:
        return 0xd3401c00 | (reg << 5) | reg
    if typ == 2:
        return 0xd3407c00 | (reg << 5) | reg
    return 0xd503201f
'''
S=old.SOURCE[old.SOURCE.index('def emit_block('):].replace('inbase = 32+b*256','inbase = 32+b*320').replace('outbase = 32+b*256','outbase = 48+b*256').replace('rec = inbase+128+i*32','rec = inbase+160+i*40').replace('imm = word(s,rec+24)','imm = word(s,rec+24)\n        typ = word(s,rec+32)').replace('        else:\n            emit(o,at,ldr_slot(9,x))','        elif op == 8:\n            emit(o,at,ldr_slot(11,x))\n            emit(o,at+4,normalize(11,typ))\n            emit(o,at+16,str_slot(11,p+i))\n        else:\n            emit(o,at,ldr_slot(9,x))').replace('            emit(o,at+16,str_slot(11,p+i))\n        i = i+1','            if op <= 4:\n                emit(o,at+12,normalize(11,typ))\n            emit(o,at+16,str_slot(11,p+i))\n        i = i+1').replace('bword(at+32,32+target*256)','bword(at+32,48+target*256)')
NODES=ast.parse(SOURCE+S).body+[n for n in ast.parse(old.SOURCE).body if n.name=='zero_edge']
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(ast.unparse(ast.Module(body=NODES,type_ignores=[]))))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_mixed_cfg','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
