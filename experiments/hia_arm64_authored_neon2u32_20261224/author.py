"""HIA-authored explicit raw u64 two-u32-lane NEON machine word emitter."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HNEON201','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 72 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,8) != 1 or word(s,16) != 32 or word(s,24) != 2:
        return ABI
    op = word(s,32)
    if op < 1 or op > 4 or digest_ok(s,op) == 0:
        return ABI
    emit(o,0,0x9e670000)
    emit(o,4,0x9e670021)
    code = 0x0ea18400
    if op == 2:
        code = 0x2ea18400
    elif op == 3:
        code = 0x0e211c00
    elif op == 4:
        code = 0x2e211c00
    emit(o,8,code)
    emit(o,12,0x9e660000)
    emit(o,16,0xd65f03c0)
    put(o,0,20,8)
    put(o,8,0,8)
    put(w,0,36,8)
    return 0

def digest_ok(s:readbuf,op:u64) -> u64:
    a=word(s,40)
    b=word(s,48)
    c=word(s,56)
    d=word(s,64)
    if op == 1 and a == 14990517046775123474 and b == 4373104027503544198 and c == 12163085345396725753 and d == 5896697910608891428:
        return 1
    if op == 2 and a == 10755069127216965576 and b == 17479195418731923468 and c == 5230117990269309083 and d == 4724000133726718846:
        return 1
    if op == 3 and a == 9561407530921057414 and b == 13039543445628996319 and c == 17298861607099405528 and d == 8477988953629343436:
        return 1
    if op == 4 and a == 12616453952225769773 and b == 4882310903679729105 and c == 7648713237540927104 and d == 6826171076834580842:
        return 1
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_neon2u32','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
