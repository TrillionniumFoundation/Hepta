"""Explicit HCFG6406 native mixed-width canonical Core packet author."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=HERE.parent/'hia_arm64_authored_cfg_source_packet_20261224/author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='506eb2da8800bc12e1e096ebaa0bdfbd5dc031cb456a706259478d119432f65a'
spec=importlib.util.spec_from_file_location('old_cfg_packet',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS+('mode',);LITERALS=old.LITERALS|{'u8':'u8','u32':'u32','cast':'int.cast','wrap':'wrap'};NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b'HCFG6406','little')
S=old.SOURCE.replace('pk_text(w,schema,L_schema1) != 1 and pk_text(w,schema,L_schema8) != 1','pk_text(w,schema,L_schema8) != 1').replace('size = 32+count*256','size = 32+count*320').replace('    b = pk_child(w,blocks)\n    index = 0','    result = cfg_type(w,pk_child(w,pk_field(w,fn,K_returns)))\n    put(o,24,result)\n    b = pk_child(w,blocks)\n    index = 0',1).replace('cfg_block(s,o,w,b,blocks,index)','cfg_block(s,o,w,b,blocks,index,result)').replace(' or pk_text(w,pk_child(w,returns),L_u64) != 1',' or cfg_type(w,pk_child(w,returns)) < 1 or cfg_type(w,pk_child(w,returns)) > 3').replace('if pk_equal_text(w,pk_field(w,left,K_name),pk_field(w,right,K_name)) != 1:', 'if pk_equal_text(w,pk_field(w,left,K_name),pk_field(w,right,K_name)) != 1 or cfg_type(w,pk_field(w,left,K_type)) != cfg_type(w,pk_field(w,right,K_type)) or cfg_type(w,pk_field(w,left,K_type)) == 4:').replace(' or pk_text(w,pk_field(w,item,K_type),L_u64) != 1:', ' or cfg_type(w,pk_field(w,item,K_type)) == 0:')
start=S.index('def cfg_slot(');end=S.index('def cfg_edge(',start)
S=S[:start]+r'''
def cfg_type(w:mutbuf,node:u64) -> u64:
    if pk_text(w,node,L_u8) == 1:
        return 1
    if pk_text(w,node,L_u32) == 1:
        return 2
    if pk_text(w,node,L_u64) == 1:
        return 3
    if pk_text(w,node,L_bool) == 1:
        return 4
    return 0

def cfg_opcode(w:mutbuf,node:u64) -> u64:
    if pk_text(w,node,L_const) == 1:
        return 1
    if pk_text(w,node,L_add) == 1:
        return 2
    if pk_text(w,node,L_sub) == 1:
        return 3
    if pk_text(w,node,L_mul) == 1:
        return 4
    if pk_text(w,node,L_eq) == 1:
        return 5
    if pk_text(w,node,L_ne) == 1:
        return 6
    if pk_text(w,node,L_lt) == 1:
        return 7
    if pk_text(w,node,L_cast) == 1:
        return 8
    return 0

def cfg_slot(w:mutbuf,b:u64,upto:u64,name:u64,want:u64) -> u64:
    if pk_name(w,name) != 1:
        return NIL
    p = pk_field(w,b,K_params)
    item = pk_child(w,p)
    i = 0
    while item != NIL:
        if pk_equal_text(w,pk_field(w,item,K_name),name) == 1:
            if want != 0 and cfg_type(w,pk_field(w,item,K_type)) != want:
                return NIL
            return i
        i = i+1
        item = pk_next(w,item)
    ops = pk_field(w,b,K_ops)
    item = pk_child(w,ops)
    j = 0
    while j < upto:
        result = pk_child(w,pk_field(w,item,K_out))
        if pk_equal_text(w,pk_field(w,result,K_name),name) == 1:
            if want != 0 and cfg_type(w,pk_field(w,result,K_type)) != want:
                return NIL
            return i+j
        item = pk_next(w,item)
        j = j+1
    return NIL

def integer_type(w:mutbuf,b:u64,i:u64,name:u64) -> u64:
    t = 1
    while t <= 3:
        if cfg_slot(w,b,i,name,t) != NIL:
            return t
        t = t+1
    return 0

def cfg_operation(s:readbuf,o:mutbuf,w:mutbuf,b:u64,item:u64,i:u64,base:u64) -> u64:
    if pk_shape(w,item,K_op | K_args | K_out | K_attrs) != 1:
        return 0
    opcode = cfg_opcode(w,pk_field(w,item,K_op))
    args = pk_field(w,item,K_args)
    out = pk_field(w,item,K_out)
    attrs = pk_field(w,item,K_attrs)
    if opcode == 0 or pk_kind(w,args) != 5 or pk_kind(w,out) != 5 or pk_count(w,out) != 1:
        return 0
    result = pk_child(w,out)
    name = pk_field(w,result,K_name)
    typ = cfg_type(w,pk_field(w,result,K_type))
    if pk_shape(w,result,K_name | K_type) != 1 or pk_name(w,name) != 1 or cfg_slot(w,b,i,name,0) != NIL or typ == 0:
        return 0
    if opcode >= 5 and opcode <= 7:
        if typ != 4:
            return 0
    elif typ == 4:
        return 0
    put(o,base,opcode)
    put(o,base+32,typ)
    if opcode == 1:
        bits = 64
        if typ == 1:
            bits = 8
        elif typ == 2:
            bits = 32
        if pk_count(w,args) != 0 or pk_shape(w,attrs,K_value) != 1 or pk_uint_ok(s,w,pk_field(w,attrs,K_value),bits) != 1:
            return 0
        put(o,base+24,pk_uint(s,w,pk_field(w,attrs,K_value)))
    elif opcode == 8:
        if pk_count(w,args) != 1 or pk_shape(w,attrs,K_mode) != 1 or pk_text(w,pk_field(w,attrs,K_mode),L_wrap) != 1:
            return 0
        left = pk_child(w,args)
        t = integer_type(w,b,i,left)
        if t == 0:
            return 0
        put(o,base+8,cfg_slot(w,b,i,left,t))
    else:
        if pk_count(w,args) != 2 or pk_shape(w,attrs,0) != 1:
            return 0
        left = pk_child(w,args)
        right = pk_next(w,left)
        t = typ
        if typ == 4:
            t = integer_type(w,b,i,left)
        if t == 0:
            return 0
        x = cfg_slot(w,b,i,left,t)
        y = cfg_slot(w,b,i,right,t)
        if x == NIL or y == NIL:
            return 0
        put(o,base+8,x)
        put(o,base+16,y)
    return 1

'''+S[end:]
S=S.replace('    item = pk_child(w,args)\n    i = 0\n    while item != NIL:\n        slot = cfg_slot(w,b,count,item,1)','    item = pk_child(w,args)\n    target_param = pk_child(w,param)\n    i = 0\n    while item != NIL:\n        slot = cfg_slot(w,b,count,item,cfg_type(w,pk_field(w,target_param,K_type)))').replace('        put(o,tail+i*8,slot)\n        i = i+1','        put(o,tail+i*8,slot)\n        target_param = pk_next(w,target_param)\n        i = i+1').replace('def cfg_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,index:u64)', 'def cfg_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,index:u64,ret_type:u64)').replace('base = 32+index*256','base = 32+index*320').replace('    item = pk_child(w,ops)\n    i = 0\n    while item != NIL:\n        if cfg_operation(s,o,w,b,item,i,base+128+i*32)', '    item = pk_child(w,params)\n    i = 0\n    while item != NIL:\n        put(o,base+128+i*8,cfg_type(w,pk_field(w,item,K_type)))\n        item = pk_next(w,item)\n        i = i+1\n    item = pk_child(w,ops)\n    i = 0\n    while item != NIL:\n        if cfg_operation(s,o,w,b,item,i,base+160+i*40)').replace('cfg_slot(w,b,count,pk_child(w,values),1)','cfg_slot(w,b,count,pk_child(w,values),ret_type)').replace('cfg_slot(w,b,count,pk_field(w,term,K_cond),2)','cfg_slot(w,b,count,pk_field(w,term,K_cond),4)')
def source_program():
    constants={'K_'+name:1<<i for i,name in enumerate(KEYS)}|{'NIL':NIL,'REFUSE':REFUSE,'MAGIC':MAGIC};literals={'L_'+name:old.packed(v) for name,v in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    inherited={'pk_uint_ok','pk_uint','pk_kind','pk_count','pk_child','pk_next','pk_field','pk_shape','pk_same','pk_text','pk_name','pk_equal_text'}
    body=ast.parse(S).body+[x for x in ast.parse(old.PACKET_SOURCE).body if x.name in inherited];tree=Expand().visit(ast.Module(body=body,type_ignores=[]));key=['def pk_key_id(w:mutbuf, node:u64) -> u64:', '    start = get(w, 64 + node * 56 + 40)','    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):key += [f'    if pk_same(w, start, size, {", ".join(map(str,old.packed(name)))}) == 1:',f'        return {1<<i}']
    key += ['    return 0'];return ast.unparse(ast.fix_missing_locations(tree))+'\n'+'\n'.join(key)+'\n'+old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_mixed_cfg_packet','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
