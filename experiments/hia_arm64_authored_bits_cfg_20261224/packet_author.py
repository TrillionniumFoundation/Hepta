"""Explicit HCFG6408 native Core source author: bitwise/select and literal-proved checked shifts."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=HERE.parent/'hia_arm64_authored_signed_cfg_20261224/packet_author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="3c08722371611ac24bd78ad8a433e34d42e14a50db1bfb2aaf215a4deadc4e5e";spec=importlib.util.spec_from_file_location('prior_signed_packet',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS;LITERALS=old.LITERALS|{'band':'bit.and','bor':'bit.or','bxor':'bit.xor','bnot':'bit.not','shl':'int.shl.checked','shr':'int.shr.checked','select':'select','bool_not':'bool.not','bool_and':'bool.and','bool_or':'bool.or','trap':'trap'};NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b'HCFG6408','little')
S=old.S.replace('put(o,24,result)','allow_shift = pk_count(w,pk_field(w,fn,K_effects))\n    put(o,24,result+16*allow_shift)').replace('cfg_block(s,o,w,b,blocks,index,result)','cfg_block(s,o,w,b,blocks,index,result,allow_shift)').replace('if pk_kind(w,effects) != 5 or pk_count(w,effects) != 0:', 'if pk_kind(w,effects) != 5 or pk_count(w,effects) > 1 or (pk_count(w,effects) == 1 and pk_text(w,pk_child(w,effects),L_trap) != 1):').replace('    return 8\n    return 0\n\ndef cfg_slot','    return 8\n    if pk_text(w,node,L_band) == 1:\n        return 9\n    if pk_text(w,node,L_bor) == 1:\n        return 10\n    if pk_text(w,node,L_bxor) == 1:\n        return 11\n    if pk_text(w,node,L_bnot) == 1:\n        return 12\n    if pk_text(w,node,L_shl) == 1:\n        return 13\n    if pk_text(w,node,L_shr) == 1:\n        return 14\n    if pk_text(w,node,L_select) == 1:\n        return 15\n    if pk_text(w,node,L_bool_not) == 1:\n        return 16\n    if pk_text(w,node,L_bool_and) == 1:\n        return 17\n    if pk_text(w,node,L_bool_or) == 1:\n        return 18\n    return 0\n\ndef cfg_slot')
S=S.replace('def cfg_operation(s:readbuf,o:mutbuf,w:mutbuf,b:u64,item:u64,i:u64,base:u64)', 'def cfg_operation(s:readbuf,o:mutbuf,w:mutbuf,b:u64,item:u64,i:u64,base:u64,allow_shift:u64)').replace('    elif typ == 4:\n        return 0\n    put(o,base,opcode)', '    elif opcode >= 16:\n        if typ != 4:\n            return 0\n    elif opcode != 15 and typ == 4:\n        return 0\n    put(o,base,opcode)')
entry='''    elif opcode == 12 or opcode == 16:
        if pk_count(w,args) != 1 or pk_shape(w,attrs,0) != 1:
            return 0
        x = cfg_slot(w,b,i,pk_child(w,args),typ)
        if x == NIL:
            return 0
        put(o,base+8,x)
    elif opcode == 15:
        if pk_count(w,args) != 3 or pk_shape(w,attrs,0) != 1:
            return 0
        cond = pk_child(w,args)
        left = pk_next(w,cond)
        right = pk_next(w,left)
        x = cfg_slot(w,b,i,cond,4)
        y = cfg_slot(w,b,i,left,typ)
        z = cfg_slot(w,b,i,right,typ)
        if x == NIL or y == NIL or z == NIL:
            return 0
        put(o,base+8,x)
        put(o,base+16,y)
        put(o,base+24,z)
'''
S=S.replace('    else:\n        if pk_count(w,args) != 2 or pk_shape(w,attrs,0) != 1:',entry+'    else:\n        if pk_count(w,args) != 2 or pk_shape(w,attrs,0) != 1:').replace('        if typ == 4:\n            t = integer_type(w,b,i,left)','        if opcode >= 5 and opcode <= 7:\n            t = integer_type(w,b,i,left)').replace('        put(o,base+8,x)\n        put(o,base+16,y)\n    return 1','        if opcode == 13 or opcode == 14:\n            if allow_shift != 1 or fixed_count(s,w,b,i,right,typ) != 1:\n                return 0\n        put(o,base+8,x)\n        put(o,base+16,y)\n    return 1')
S=S.replace('def cfg_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,index:u64,ret_type:u64)','def cfg_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,index:u64,ret_type:u64,allow_shift:u64)').replace('cfg_operation(s,o,w,b,item,i,base+160+i*40)','cfg_operation(s,o,w,b,item,i,base+160+i*40,allow_shift)')
S+=r'''
def fixed_count(s:readbuf,w:mutbuf,b:u64,upto:u64,name:u64,typ:u64) -> u64:
    item = pk_child(w,pk_field(w,b,K_ops))
    i = 0
    while i < upto:
        result = pk_child(w,pk_field(w,item,K_out))
        if pk_equal_text(w,pk_field(w,result,K_name),name) == 1:
            if cfg_type(w,pk_field(w,result,K_type)) != typ or pk_text(w,pk_field(w,item,K_op),L_const) != 1:
                return 0
            node = pk_field(w,pk_field(w,item,K_attrs),K_value)
            if pk_uint_ok(s,w,node,64) != 1:
                return 0
            limit = 64
            if typ == 1 or typ == 5:
                limit = 8
            elif typ == 2 or typ == 6:
                limit = 32
            return choose(pk_uint(s,w,node) < limit,1,0)
        item = pk_next(w,item)
        i = i+1
    return 0
'''
def source_program():
    constants={'K_'+name:1<<i for i,name in enumerate(KEYS)}|{'NIL':NIL,'REFUSE':REFUSE,'MAGIC':MAGIC};literals={'L_'+name:old.old.old.packed(v) for name,v in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    inherited={'pk_uint_ok','pk_uint','pk_kind','pk_count','pk_child','pk_next','pk_field','pk_shape','pk_same','pk_text','pk_name','pk_equal_text'};body=ast.parse(S).body+[x for x in ast.parse(old.old.old.PACKET_SOURCE).body if x.name in inherited];tree=Expand().visit(ast.Module(body=body,type_ignores=[]));key=['def pk_key_id(w:mutbuf, node:u64) -> u64:', '    start = get(w, 64 + node * 56 + 40)','    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):key += [f'    if pk_same(w, start, size, {", ".join(map(str,old.old.old.packed(name)))}) == 1:',f'        return {1<<i}']
    key += ['    return 0'];return ast.unparse(ast.fix_missing_locations(tree))+'\n'+'\n'.join(key)+'\n'+old.old.old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_bits_cfg_packet','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
