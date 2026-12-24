"""HIA authored raw-u64 NEON four-u16 MUL and UQADD with exact FPSR restore."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HNEON401','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='b7e87bc0d52e432cc6c988a9268dd71dc9c819bbb5dbb668224f3762049bf4f8'
SOURCE=r'''
def lower(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 72 or length(o) != 2480 or length(w) != 8 or word(s,0) != MAGIC or word(s,8) != 1 or word(s,16) != 16 or word(s,24) != 4:
        return ABI
    op = word(s,32)
    if op < 1 or op > 2 or digest_ok(s,op) == 0:
        return ABI
    at = 0
    if op == 2:
        emit(o,at,0xd53b4422)
        at = at+4
    emit(o,at,0x9e670000)
    at = at+4
    emit(o,at,0x9e670021)
    at = at+4
    if op == 1:
        emit(o,at,0x0e619c00)
        at = at+4
    else:
        emit(o,at,0x2e610c00)
        at = at+4
        emit(o,at,0xd51b4422)
        at = at+4
        emit(o,at,0xd5033fdf)
        at = at+4
    emit(o,at,0x9e660000)
    at = at+4
    emit(o,at,0xd65f03c0)
    at = at+4
    put(o,0,at,8)
    put(o,8,0,8)
    put(w,0,at+16,8)
    return 0

def digest_ok(s:readbuf,op:u64) -> u64:
    a=word(s,40)
    b=word(s,48)
    c=word(s,56)
    d=word(s,64)
    if op == 1 and a == 15434222008346216490 and b == 4187207935179011073 and c == 15839310541395575642 and d == 1159416852926263322:
        return 1
    if op == 2 and a == 2597799174393300447 and b == 12030198705628395001 and c == 14176440910262220343 and d == 16367046253191920679:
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
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_neon4u16','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
