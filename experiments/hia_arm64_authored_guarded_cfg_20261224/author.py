"""Native HCFG6409 exact guarded unsigned checked shift/div/rem machine owner."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from guard_contract import GUARD
BASE=HERE.parent/'hia_arm64_authored_bits_cfg_20261224/author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='e4cb5c3b125abbf9d8e90aaf4555712cae7906f4caa6565120ec843797de0c02';spec=importlib.util.spec_from_file_location('prior_bits_machine',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MAGIC=int.from_bytes(b'HCFG6409','little');ABI=0xfffffffd
SOURCE=old.SOURCE.replace('length(s) < 352 or length(s) > 2592','length(s) != 992').replace('if word(s,32) != p:', 'if word(s,32) != p or guard_shape(s) == 0:').replace('op < 1 or op > 18','op < 1 or op > 20').replace('elif op >= 17:','elif op >= 17 and op <= 18:');st=SOURCE.index('                if op == 13 or op == 14:');en=SOURCE.index('            types = types |',st);SOURCE=SOURCE[:st]+'''                if op == 13 or op == 14 or op == 19 or op == 20:
                    if allow_shift != 1 or typ > 3:
                        return 0
'''+SOURCE[en:]
S=old.S;st=S.index('        elif op >= 9:');S=S[:st]+r'''
        elif op == 19 or op == 20:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,ldr_slot(10,y))
            if op == 19:
                emit(o,at+8,0x9aca092b)
                emit(o,at+12,normalize(11,typ))
                emit(o,at+16,str_slot(11,p+i))
            else:
                emit(o,at+8,0x9aca092c)
                emit(o,at+12,0x9b0aa58b)
                emit(o,at+16,normalize(11,typ))
                emit(o,at+20,str_slot(11,p+i))
'''+S[st:]
NODES=ast.parse(SOURCE+S+GUARD).body+[n for n in ast.parse(old.old.old.old.SOURCE).body if n.name=='zero_edge']
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(ast.unparse(ast.Module(body=NODES,type_ignores=[]))))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_guarded_cfg','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
