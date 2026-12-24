"""Author native HCFG6401 canonical Core JSON packet representation owner."""
import ast,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_arm64_scalar_packet import PACKET_SOURCE,KEYS as OLD_KEYS,packed
from tools.generate_hia_json_decode import source_program as decoder_source
assert hashlib.sha256((ROOT/"tools/generate_hia_arm64_scalar_packet.py").read_bytes()).hexdigest()=="dabffdaf36fccdc674d8bb5cffb414b6e05df45384c400da314307928262a677"
assert hashlib.sha256((ROOT/"tools/generate_hia_json_decode.py").read_bytes()).hexdigest()=="81ef6bd943b81dcb8e8637fb344a1906e205d81f019b805de58b011b1ea90fe2"
KEYS=OLD_KEYS+("target","cond","then","else")
LITERALS={"schema1":"hepta.hia.program.v1","schema8":"hepta.hia.program.v8","u64":"u64","bool":"bool","ret":"ret","jump":"jump","branch":"branch","const":"const","add":"int.add.wrap","sub":"int.sub.wrap","mul":"int.mul.wrap","eq":"compare.eq","ne":"compare.ne","lt":"compare.lt"}
NIL=(1<<64)-1;REFUSE=0xfffffffb;MAGIC=int.from_bytes(b"HCFG6401","little")
SOURCE=r'''
def cfg_packet(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) < 30432 or length(w) < 128:
        return 4294967293
    put(o,48,262144)
    put(o,56,64)
    status = widen(decode_json(s,w,o))
    if status >= 4294967292:
        return status
    fn = cfg_root(w)
    if fn == NIL:
        return REFUSE
    blocks = pk_field(w,fn,K_blocks)
    count = pk_count(w,blocks)
    size = 32+count*256
    i = 0
    while i < size:
        store(o,i,0)
        i = i+1
    put(o,0,MAGIC)
    put(o,8,count)
    put(o,16,pk_count(w,pk_field(w,fn,K_params)))
    b = pk_child(w,blocks)
    index = 0
    while b != NIL:
        if cfg_block(s,o,w,b,blocks,index) == 0:
            return REFUSE
        b = pk_next(w,b)
        index = index+1
    return size

def cfg_root(w:mutbuf) -> u64:
    fields = K_schema | K_module | K_functions
    exports = pk_field(w,0,K_exports)
    if exports != NIL:
        fields = fields | K_exports
        if pk_kind(w,exports) != 5 or pk_count(w,exports) != 1:
            return NIL
    if pk_shape(w,0,fields) != 1 or pk_name(w,pk_field(w,0,K_module)) != 1:
        return NIL
    schema = pk_field(w,0,K_schema)
    if pk_text(w,schema,L_schema1) != 1 and pk_text(w,schema,L_schema8) != 1:
        return NIL
    functions = pk_field(w,0,K_functions)
    if pk_kind(w,functions) != 5 or pk_count(w,functions) != 1:
        return NIL
    fn = pk_child(w,functions)
    fields = K_name | K_params | K_returns | K_effects | K_entry | K_blocks
    loans = pk_field(w,fn,K_return_loans)
    if loans != NIL:
        fields = fields | K_return_loans
        if pk_kind(w,loans) != 5 or pk_count(w,loans) != 1 or pk_kind(w,pk_child(w,loans)) != 0:
            return NIL
    if pk_shape(w,fn,fields) != 1:
        return NIL
    name = pk_field(w,fn,K_name)
    if pk_name(w,name) != 1:
        return NIL
    if exports != NIL:
        if pk_equal_text(w,name,pk_child(w,exports)) != 1:
            return NIL
    params = pk_field(w,fn,K_params)
    returns = pk_field(w,fn,K_returns)
    effects = pk_field(w,fn,K_effects)
    blocks = pk_field(w,fn,K_blocks)
    if cfg_params(w,params) != 1:
        return NIL
    if pk_kind(w,returns) != 5 or pk_count(w,returns) != 1 or pk_text(w,pk_child(w,returns),L_u64) != 1:
        return NIL
    if pk_kind(w,effects) != 5 or pk_count(w,effects) != 0:
        return NIL
    if pk_kind(w,blocks) != 5 or pk_count(w,blocks) < 1 or pk_count(w,blocks) > 8:
        return NIL
    first = pk_child(w,blocks)
    if pk_name(w,pk_field(w,fn,K_entry)) != 1 or pk_equal_text(w,pk_field(w,fn,K_entry),pk_field(w,first,K_id)) != 1:
        return NIL
    bp = pk_field(w,first,K_params)
    if cfg_params(w,bp) != 1 or pk_count(w,params) != pk_count(w,bp):
        return NIL
    left = pk_child(w,params)
    right = pk_child(w,bp)
    while left != NIL:
        if pk_equal_text(w,pk_field(w,left,K_name),pk_field(w,right,K_name)) != 1:
            return NIL
        left = pk_next(w,left)
        right = pk_next(w,right)
    return fn

def cfg_params(w:mutbuf,p:u64) -> u64:
    if pk_kind(w,p) != 5 or pk_count(w,p) > 4:
        return 0
    item = pk_child(w,p)
    while item != NIL:
        if pk_shape(w,item,K_name | K_type) != 1 or pk_name(w,pk_field(w,item,K_name)) != 1 or pk_text(w,pk_field(w,item,K_type),L_u64) != 1:
            return 0
        prior = pk_child(w,p)
        while prior != item:
            if pk_equal_text(w,pk_field(w,prior,K_name),pk_field(w,item,K_name)) == 1:
                return 0
            prior = pk_next(w,prior)
        item = pk_next(w,item)
    return 1

def cfg_index(w:mutbuf,blocks:u64,name:u64) -> u64:
    i = 0
    b = pk_child(w,blocks)
    while b != NIL:
        if pk_equal_text(w,pk_field(w,b,K_id),name) == 1:
            return i
        b = pk_next(w,b)
        i = i+1
    return NIL

def cfg_at(w:mutbuf,blocks:u64,index:u64) -> u64:
    b = pk_child(w,blocks)
    i = 0
    while i < index:
        b = pk_next(w,b)
        i = i+1
    return b

def cfg_slot(w:mutbuf,b:u64,upto:u64,name:u64,want:u64) -> u64:
    if pk_name(w,name) != 1:
        return NIL
    p = pk_field(w,b,K_params)
    item = pk_child(w,p)
    i = 0
    while item != NIL:
        if pk_equal_text(w,pk_field(w,item,K_name),name) == 1:
            if want == 2:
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
            if want == 1 and pk_text(w,pk_field(w,result,K_type),L_u64) != 1:
                return NIL
            if want == 2 and pk_text(w,pk_field(w,result,K_type),L_bool) != 1:
                return NIL
            return i+j
        item = pk_next(w,item)
        j = j+1
    return NIL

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
    if pk_shape(w,result,K_name | K_type) != 1 or pk_name(w,pk_field(w,result,K_name)) != 1:
        return 0
    if cfg_slot(w,b,i,pk_field(w,result,K_name),0) != NIL:
        return 0
    typ = pk_field(w,result,K_type)
    if opcode >= 5:
        if pk_text(w,typ,L_bool) != 1:
            return 0
    else:
        if pk_text(w,typ,L_u64) != 1:
            return 0
    if opcode == 1:
        if pk_count(w,args) != 0 or pk_shape(w,attrs,K_value) != 1 or pk_uint_ok(s,w,pk_field(w,attrs,K_value),64) != 1:
            return 0
        put(o,base,opcode)
        put(o,base+24,pk_uint(s,w,pk_field(w,attrs,K_value)))
    else:
        if pk_count(w,args) != 2 or pk_shape(w,attrs,0) != 1:
            return 0
        left = pk_child(w,args)
        right = pk_next(w,left)
        x = cfg_slot(w,b,i,left,1)
        y = cfg_slot(w,b,i,right,1)
        if x == NIL or y == NIL:
            return 0
        put(o,base,opcode)
        put(o,base+8,x)
        put(o,base+16,y)
    return 1

def cfg_edge(o:mutbuf,w:mutbuf,b:u64,blocks:u64,count:u64,target:u64,args:u64,head:u64,tail:u64) -> u64:
    index = cfg_index(w,blocks,target)
    if index == NIL or pk_kind(w,args) != 5 or pk_count(w,args) > 4:
        return 0
    dest = cfg_at(w,blocks,index)
    param = pk_field(w,dest,K_params)
    if cfg_params(w,param) != 1 or pk_count(w,param) != pk_count(w,args):
        return 0
    put(o,head,index)
    put(o,head+8,pk_count(w,args))
    item = pk_child(w,args)
    i = 0
    while item != NIL:
        slot = cfg_slot(w,b,count,item,1)
        if slot == NIL:
            return 0
        put(o,tail+i*8,slot)
        i = i+1
        item = pk_next(w,item)
    return 1

def cfg_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,index:u64) -> u64:
    if pk_shape(w,b,K_id | K_params | K_ops | K_term) != 1 or pk_name(w,pk_field(w,b,K_id)) != 1:
        return 0
    if cfg_index(w,blocks,pk_field(w,b,K_id)) != index:
        return 0
    params = pk_field(w,b,K_params)
    ops = pk_field(w,b,K_ops)
    if cfg_params(w,params) != 1 or pk_kind(w,ops) != 5 or pk_count(w,ops) > 4:
        return 0
    count = pk_count(w,ops)
    base = 32+index*256
    put(o,base,pk_count(w,params))
    put(o,base+8,count)
    item = pk_child(w,ops)
    i = 0
    while item != NIL:
        if cfg_operation(s,o,w,b,item,i,base+128+i*32) == 0:
            return 0
        item = pk_next(w,item)
        i = i+1
    term = pk_field(w,b,K_term)
    op = pk_field(w,term,K_op)
    if pk_text(w,op,L_ret) == 1:
        if pk_shape(w,term,K_op | K_values) != 1:
            return 0
        values = pk_field(w,term,K_values)
        if pk_kind(w,values) != 5 or pk_count(w,values) != 1:
            return 0
        slot = cfg_slot(w,b,count,pk_child(w,values),1)
        if slot == NIL:
            return 0
        put(o,base+16,1)
        put(o,base+24,slot)
    elif pk_text(w,op,L_jump) == 1:
        if pk_shape(w,term,K_op | K_target | K_args) != 1:
            return 0
        if cfg_edge(o,w,b,blocks,count,pk_field(w,term,K_target),pk_field(w,term,K_args),base+32,base+64) == 0:
            return 0
        put(o,base+16,2)
    elif pk_text(w,op,L_branch) == 1:
        if pk_shape(w,term,K_op | K_cond | K_then | K_else) != 1:
            return 0
        cond = cfg_slot(w,b,count,pk_field(w,term,K_cond),2)
        if cond == NIL:
            return 0
        yes = pk_field(w,term,K_then)
        no = pk_field(w,term,K_else)
        if pk_shape(w,yes,K_target | K_args) != 1 or pk_shape(w,no,K_target | K_args) != 1:
            return 0
        if cfg_edge(o,w,b,blocks,count,pk_field(w,yes,K_target),pk_field(w,yes,K_args),base+32,base+64) == 0:
            return 0
        if cfg_edge(o,w,b,blocks,count,pk_field(w,no,K_target),pk_field(w,no,K_args),base+48,base+96) == 0:
            return 0
        put(o,base+16,3)
        put(o,base+24,cond)
    else:
        return 0
    return 1
'''
def source_program():
    constants={"K_"+name:1<<i for i,name in enumerate(KEYS)}|{"NIL":NIL,"REFUSE":REFUSE,"MAGIC":MAGIC}
    literals={"L_"+name:packed(value) for name,value in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):
            return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    inherited={"pk_uint_ok","pk_uint","pk_kind","pk_count","pk_child","pk_next","pk_field","pk_shape","pk_same","pk_text","pk_name","pk_equal_text"}
    body=ast.parse(SOURCE).body+[x for x in ast.parse(PACKET_SOURCE).body if x.name in inherited]
    tree=Expand().visit(ast.Module(body=body,type_ignores=[]))
    key=["def pk_key_id(w:mutbuf, node:u64) -> u64:","    start = get(w, 64 + node * 56 + 40)","    size = get(w, 64 + node * 56 + 48)"]
    for i,name in enumerate(KEYS):
        args=", ".join(map(str,packed(name)))
        key += [f"    if pk_same(w, start, size, {args}) == 1:",f"        return {1<<i}"]
    key += ["    return 0"]
    return ast.unparse(ast.fix_missing_locations(tree))+"\n"+"\n".join(key)+"\n"+decoder_source()
def document():
    nodes=ast.parse(source_program()).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_cfg_source_packet","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
