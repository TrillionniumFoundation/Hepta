"""Distinct HCFG6407 signed/unsigned canonical Core packet author."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
BASE=HERE.parent/'hia_arm64_authored_mixed_cfg_20261224/packet_author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="b120171af5a4fc673b1b1979d2dbdc40ac362b4ab20eaad39f86a47bfb9f5a5f"
spec=importlib.util.spec_from_file_location('old_mixed_packet',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
KEYS=old.KEYS;LITERALS=old.LITERALS|{'i8':'i8','i32':'i32','i64':'i64'};NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b'HCFG6407','little')
S=old.S.replace(' or cfg_type(w,pk_child(w,returns)) > 3',' or cfg_type(w,pk_child(w,returns)) == 4').replace('    if pk_text(w,node,L_bool) == 1:\n        return 4\n    return 0','    if pk_text(w,node,L_bool) == 1:\n        return 4\n    if pk_text(w,node,L_i8) == 1:\n        return 5\n    if pk_text(w,node,L_i32) == 1:\n        return 6\n    if pk_text(w,node,L_i64) == 1:\n        return 7\n    return 0').replace('while t <= 3:\n        if cfg_slot(w,b,i,name,t) != NIL:', 'while t <= 7:\n        if t != 4 and cfg_slot(w,b,i,name,t) != NIL:')
start=S.index('    if opcode == 1:\n',S.index('def cfg_operation('));end=S.index('    elif opcode == 8:',start)
S=S[:start]+r'''
    if opcode == 1:
        if pk_count(w,args) != 0 or pk_shape(w,attrs,K_value) != 1:
            return 0
        node = pk_field(w,attrs,K_value)
        if typ <= 3:
            bits = 64
            if typ == 1:
                bits = 8
            elif typ == 2:
                bits = 32
            if pk_uint_ok(s,w,node,bits) != 1:
                return 0
            put(o,base+24,pk_uint(s,w,node))
        else:
            if signed_const_ok(s,w,node,typ) != 1:
                return 0
            put(o,base+24,signed_const_value(s,w,node))
'''+S[end:]
S+=r'''
def signed_const_ok(s:readbuf,w:mutbuf,node:u64,typ:u64) -> u64:
    if pk_kind(w,node) != 3:
        return 0
    start = get(w,64+node*56+24)
    size = pk_count(w,node)
    if size < 1 or size > 20:
        return 0
    i = 0
    negative = 0
    if byte(s,start) == 45:
        i = 1
        if size < 2:
            return 0
        negative = 1
    limit = 9223372036854775807+negative
    if typ == 5:
        limit = 127+negative
    elif typ == 6:
        limit = 2147483647+negative
    value = 0
    while i < size:
        c = byte(s,start+i)
        if c < 48 or c > 57:
            return 0
        digit = c-48
        if value > 922337203685477580:
            return 0
        if value == 922337203685477580 and digit > 8:
            return 0
        value = value*10+digit
        i = i+1
    return choose(value <= limit,1,0)

def signed_const_value(s:readbuf,w:mutbuf,node:u64) -> u64:
    start = get(w,64+node*56+24)
    size = pk_count(w,node)
    i = 0
    negative = 0
    if byte(s,start) == 45:
        i = 1
        negative = 1
    value = 0
    while i < size:
        value = value*10+byte(s,start+i)-48
        i = i+1
    if negative == 1:
        return 0-value
    return value
'''
def source_program():
    constants={'K_'+name:1<<i for i,name in enumerate(KEYS)}|{'NIL':NIL,'REFUSE':REFUSE,'MAGIC':MAGIC};literals={'L_'+name:old.old.packed(v) for name,v in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    inherited={'pk_uint_ok','pk_uint','pk_kind','pk_count','pk_child','pk_next','pk_field','pk_shape','pk_same','pk_text','pk_name','pk_equal_text'};body=ast.parse(S).body+[x for x in ast.parse(old.old.PACKET_SOURCE).body if x.name in inherited];tree=Expand().visit(ast.Module(body=body,type_ignores=[]));key=['def pk_key_id(w:mutbuf, node:u64) -> u64:', '    start = get(w, 64 + node * 56 + 40)','    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):key += [f'    if pk_same(w, start, size, {", ".join(map(str,old.old.packed(name)))}) == 1:',f'        return {1<<i}']
    key += ['    return 0'];return ast.unparse(ast.fix_missing_locations(tree))+'\n'+'\n'.join(key)+'\n'+old.old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_signed_cfg_packet','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
