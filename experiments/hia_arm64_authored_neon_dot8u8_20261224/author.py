"""Native HIA digest-bound widening unsigned packed dot machine words."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HNDOT801','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 72 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,8) != 1 or word(s,16) != 8 or word(s,24) != 8 or word(s,32) != 1:
        return ABI
    if word(s,40) != 2812874384507441436 or word(s,48) != 8418863234143831318 or word(s,56) != 5901829532692202342 or word(s,64) != 13157739951066052835:
        return ABI
    emit(o,0,0x9e670001)
    emit(o,4,0x9e670022)
    emit(o,8,0x4f000400)
    emit(o,12,0x6e829420)
    emit(o,16,0x6eb03800)
    emit(o,20,0x9e660000)
    emit(o,24,0xd65f03c0)
    put(o,0,28,8)
    put(o,8,0,8)
    put(w,0,44,8)
    return 0
'''
def document():
    spec=importlib.util.spec_from_file_location('original_cfg_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            vals={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(vals[node.id]),node) if node.id in vals else node
    body=ast.parse(SOURCE).body+[n for n in ast.parse(old.SOURCE).body if n.name in {'emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_neon_dot8u8','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
