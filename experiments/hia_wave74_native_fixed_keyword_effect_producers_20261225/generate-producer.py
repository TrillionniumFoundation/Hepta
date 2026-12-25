"""W74 fixed original keyword/effect producer source generation only when explicitly executed after parent clearance."""
import ast,hashlib,json,sys
from pathlib import Path
MAGIC=int.from_bytes(b'HIAEXI01','little');PARSER=int.from_bytes(b'HIAEXP02','little');FAIL=0xfffffffd
DSL=Path(__file__).resolve().parent/'producer.source.dsl'
def source():
    b=DSL.read_bytes();assert hashlib.sha256(b).hexdigest()=='62f41d91c686ebaa9530c538599712b3271413bb4f6ac0d0c3f0cb6913309f2e'
    return b.decode('ascii')
def generate(root,output):
    assert __debug__ and sys.version_info[:3]==(3,12,16)
    R,O=map(lambda p:Path(p).resolve(),(root,output));sys.path.insert(0,str(R));from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    assert hashlib.sha256((R/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()).hexdigest()=="81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380"
    for f in (Builder,compact_authoring_cfg,total_scalar_functions):assert Path(sys.modules[f.__module__].__file__).resolve()==R/"tools/generate_hia_selfhost.py"
    for f in (render_assembly,assemble_program):assert Path(sys.modules[f.__module__].__file__).resolve().is_relative_to(R/"hepta")
    constants={'MAGIC':int.from_bytes(b'HIATXP01','little'),'FAIL':FAIL}
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):return ast.copy_location(ast.Constant(constants[n.id]),n) if n.id in constants else n
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(source()))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'native_original_fixed_keyword_effect_producer','functions':fs});mx=max(len(b['params'])for f in doc['functions']for b in f['blocks']);assert mx<=16 and all(len(f['params'])<=16 for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();core=assemble_program(raw);O.write_bytes(raw);return {'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':core.sha256,'max_block_params':mx,'native_functions':len(fs),'core_blocks':sum(len(f['blocks'])for f in doc['functions'])}
if __name__=='__main__':print(json.dumps(generate(*sys.argv[1:3]),sort_keys=True))
