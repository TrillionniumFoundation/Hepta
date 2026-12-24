"""Exact HCFG6401 pure forward diamond, explicit compact register-direct machine."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HCFG6401','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 1056 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,8) != 4 or word(s,16) != 2 or word(s,24) != 0:
        return ABI
    b = 0
    while b < 4:
        if valid_block(s,b,4) == 0:
            return ABI
        b = b+1
    if word(s,32) != 2 or word(s,40) != 1 or word(s,48) != 3 or word(s,56) != 2 or word(s,64) != 1 or word(s,72) != 2 or word(s,80) != 2 or word(s,88) != 2:
        return ABI
    if word(s,96) != 0 or word(s,104) != 1 or word(s,128) != 0 or word(s,136) != 1 or word(s,160) != 7 or word(s,168) != 0 or word(s,176) != 1:
        return ABI
    if arm_ok(s,1,2) == 0 or arm_ok(s,2,3) == 0:
        return ABI
    end = 32+3*256
    if word(s,end) != 1 or word(s,end+8) != 2 or word(s,end+16) != 1 or word(s,end+24) != 2 or word(s,end+128) != 1 or word(s,end+152) != 281479271809027 or word(s,end+160) != 4 or word(s,end+168) != 0 or word(s,end+176) != 1:
        return ABI
    # Both actual branch paths use untouched x0/x1 and join at x2.
    emit(o,0,0xeb00001f | (word(s,176) << 16) | (word(s,168) << 5))
    emit(o,4,0x54000002 | (((16-4) >> 2) << 5))
    emit(o,8,arm_word(s,1))
    emit(o,12,bword(12,20))
    emit(o,16,arm_word(s,2))
    imm = word(s,end+152)
    i = 0
    while i < 4:
        k = 0xd2800000
        if i != 0:
            k = 0xf2800000
        emit(o,20+i*4,k | (i << 21) | (((imm >> (16*i)) & 65535) << 5) | 3)
        i = i+1
    emit(o,36,0x9b037c40)
    emit(o,40,0xd65f03c0)
    put(o,0,44,8)
    put(o,8,0,8)
    put(w,0,60,8)
    return 0

def arm_ok(s:readbuf,b:u64,op:u64) -> u64:
    base = 32+b*256
    if word(s,base) != 2 or word(s,base+8) != 1 or word(s,base+16) != 2 or word(s,base+32) != 3 or word(s,base+40) != 1 or word(s,base+64) != 2 or word(s,base+128) != op or word(s,base+136) != 0 or word(s,base+144) != 1:
        return 0
    return 1

def arm_word(s:readbuf,b:u64) -> u64:
    rec = 32+b*256+128
    k = 0x8b000000
    if word(s,rec) == 3:
        k = 0xcb000000
    return k | (word(s,rec+16) << 16) | (word(s,rec+8) << 5) | 2
'''
def document():
    spec=importlib.util.spec_from_file_location('original_diamond_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            vals={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(vals[node.id]),node) if node.id in vals else node
    body=ast.parse(SOURCE).body+[n for n in ast.parse(old.SOURCE).body if n.name in {'valid_word','valid_cond','valid_edge','zero_edge','valid_block','bword','emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_compact_diamond','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
