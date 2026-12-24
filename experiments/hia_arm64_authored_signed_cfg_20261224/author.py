"""Distinct signed HCFG6407 native AArch64 lowering; sign-normalized slots."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=HERE.parent/'hia_arm64_authored_mixed_cfg_20261224/author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='dfd823e39fdc13c436b4bddc5ca8b5732d513094bc1f4200bf6f522617391953'
spec=importlib.util.spec_from_file_location('old_mixed_machine',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MAGIC=int.from_bytes(b'HCFG6407','little');ABI=0xfffffffd
SOURCE=old.SOURCE.replace('ret < 1 or ret > 3','ret < 1 or ret == 4 or ret > 7').replace('word(s,160+i*8) > 3','word(s,160+i*8) == 4 or word(s,160+i*8) > 7').replace('typ < 1 or typ > 4','typ < 1 or typ > 7').replace('t < 1 or t > 3','t < 1 or t == 4 or t > 7').replace('(typ == 2 and imm > 4294967295):','(typ == 2 and imm > 4294967295) or (typ == 5 and imm > 127 and imm < 18446744073709551488) or (typ == 6 and imm > 2147483647 and imm < 18446744071562067968):').replace('    return 0xd503201f\n','    if typ == 5:\n        return 0x93401c00 | (reg << 5) | reg\n    if typ == 6:\n        return 0x93407c00 | (reg << 5) | reg\n    return 0xd503201f\n')
S=old.S.replace('                elif op == 7:\n                    code = 0x9a9f27eb','                elif op == 7:\n                    code = 0x9a9f27eb\n                    if input_type(s,inbase,p,x) >= 5:\n                        code = 0x9a9fa7eb')+r'''
def input_type(s:readbuf,base:u64,p:u64,slot:u64) -> u64:
    if slot < p:
        return word(s,base+128+slot*8)
    return word(s,base+160+(slot-p)*40+32)
'''
NODES=ast.parse(SOURCE+S).body+[n for n in ast.parse(old.old.SOURCE).body if n.name=='zero_edge']
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(ast.unparse(ast.Module(body=NODES,type_ignores=[]))))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_signed_cfg','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
