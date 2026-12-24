"""HCFG6409 native canonical source packet with exact dynamically guarded checked pure branch."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from guard_contract import GUARD
BASE=HERE.parent/'hia_arm64_authored_bits_cfg_20261224/packet_author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='c07cb3dc3672cdff1b8ab9c0e230174c3df02ae6b25361e96ff6d559a4b749e8';spec=importlib.util.spec_from_file_location('prior_bits_packet',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS;LITERALS=old.LITERALS|{'div':'int.div.checked','rem':'int.rem.checked'};NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b'HCFG6409','little')
S=old.S.replace('    return size\n\ndef cfg_root','    if size != 992 or guard_shape(o) == 0:\n        return REFUSE\n    return size\n\ndef cfg_root').replace('    if pk_text(w,node,L_bool_or) == 1:\n        return 18\n    return 0','    if pk_text(w,node,L_bool_or) == 1:\n        return 18\n    if pk_text(w,node,L_div) == 1:\n        return 19\n    if pk_text(w,node,L_rem) == 1:\n        return 20\n    return 0').replace('    elif opcode >= 16:\n        if typ != 4:', '    elif opcode >= 16 and opcode <= 18:\n        if typ != 4:').replace('        if opcode == 13 or opcode == 14:\n            if allow_shift != 1 or fixed_count(s,w,b,i,right,typ) != 1:', '        if opcode == 13 or opcode == 14 or opcode == 19 or opcode == 20:\n            if allow_shift != 1 or typ > 3:')
# Drop unused old literal-specific helper only in new program. Source packet
# independently validates every typed op/edge, then validates complete native
# computed wire with the guard shape before returning the packet.
S=S[:S.index('def fixed_count(')]+GUARD.replace('guard_shape(s:readbuf)','guard_shape(s:mutbuf)').replace('word(s,','get(s,')
def source_program():
    constants={'K_'+name:1<<i for i,name in enumerate(KEYS)}|{'NIL':NIL,'REFUSE':REFUSE,'MAGIC':MAGIC};literals={'L_'+name:old.old.old.old.packed(v) for name,v in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    inherited={'pk_uint_ok','pk_uint','pk_kind','pk_count','pk_child','pk_next','pk_field','pk_shape','pk_same','pk_text','pk_name','pk_equal_text'};body=ast.parse(S).body+[x for x in ast.parse(old.old.old.old.PACKET_SOURCE).body if x.name in inherited];tree=Expand().visit(ast.Module(body=body,type_ignores=[]));key=['def pk_key_id(w:mutbuf, node:u64) -> u64:', '    start = get(w, 64 + node * 56 + 40)','    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):key += [f'    if pk_same(w, start, size, {", ".join(map(str,old.old.old.old.packed(name)))}) == 1:',f'        return {1<<i}']
    key += ['    return 0'];return ast.unparse(ast.fix_missing_locations(tree))+'\n'+'\n'.join(key)+'\n'+old.old.old.old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_guarded_cfg_packet','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
