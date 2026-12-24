"""Detached native finite pure process-exit ELF author (HIAA64E1)."""
import ast,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_object_container import SOURCE as OLD
OLD_SHA='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
MAGIC=int.from_bytes(b'HIAA64E1','little');ABI=0xfffffffd
SOURCE=r'''
def exit_elf(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)!=64 or length(o)!=4104 or length(w)!=8:
        return ABI
    if word(s,0)!=MAGIC or word(s,8)!=1:
        return ABI
    op=word(s,16)
    a=word(s,24)
    b=word(s,32)
    if op<1 or op>6 or a>65535 or b>65535 or word(s,40)!=0 or word(s,48)!=0 or word(s,56)!=0:
        return ABI
    insn=0x8b010000
    if op==2:
        insn=0xcb010000
    elif op==3:
        insn=0x9b017c00
    elif op==4:
        insn=0x8a010000
    elif op==5:
        insn=0xaa010000
    elif op==6:
        insn=0xca010000
    i=0
    while i<200:
        store(o,8+i,0)
        i=i+1
    field(o,0,0x00010102464c457f,8)
    field(o,16,2,2)
    field(o,18,183,2)
    field(o,20,1,4)
    field(o,24,0x4000b0,8)
    field(o,32,64,8)
    field(o,52,64,2)
    field(o,54,56,2)
    field(o,56,2,2)
    field(o,64,1,4)
    field(o,68,5,4)
    field(o,80,0x400000,8)
    field(o,88,0x400000,8)
    field(o,96,200,8)
    field(o,104,200,8)
    field(o,112,65536,8)
    field(o,120,0x6474e551,4)
    field(o,124,6,4)
    field(o,168,16,8)
    field(o,176,0xd2800000|(a<<5),4)
    field(o,180,0xd2800001|(b<<5),4)
    field(o,184,insn,4)
    field(o,188,0xd3401c00,4)
    field(o,192,0xd2800008|(93<<5),4)
    field(o,196,0xd4000001,4)
    put(o,0,200,8)
    put(w,0,208,8)
    return 0
'''
def document():
    assert hashlib.sha256((ROOT/'tools/generate_hia_arm64_object_container.py').read_bytes()).hexdigest()==OLD_SHA
    nodes=ast.parse(SOURCE).body+[n for n in ast.parse(OLD).body if n.name in ('field','put','word')]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            q={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(q[node.id]),node) if node.id in q else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=nodes,type_ignores=[]))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);func=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);func.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_native_exit_elf','functions':func})
if __name__=='__main__':
    (HERE/'arm64_exit_elf.hepta').write_text(render_assembly(document()))
