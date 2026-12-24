"""Authored HCFG6402 native canonical multi-function Core JSON packet."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_cfg_source_packet_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="506eb2da8800bc12e1e096ebaa0bdfbd5dc031cb456a706259478d119432f65a"
spec=importlib.util.spec_from_file_location("native_cfg1_packet_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS+("function",);LITERALS=old.LITERALS|{"call":"call"};NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b"HCFG6402","little")
SOURCE=r'''
def cfg2_packet(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) < 30432 or length(w) < 128:
        return 4294967293
    put(o,48,262144)
    put(o,56,64)
    status = widen(decode_json(s,w,o))
    if status >= 4294967292:
        return status
    functions = cfg2_root(w)
    if functions == NIL:
        return REFUSE
    nf = pk_count(w,functions)
    nb = 0
    fn = pk_child(w,functions)
    fi = 0
    while fn != NIL:
        if cfg2_fn(w,fn) != 1 or cfg2_index(w,functions,pk_field(w,fn,K_name)) != fi:
            return REFUSE
        nb = nb+pk_count(w,pk_field(w,fn,K_blocks))
        if nb > 8:
            return REFUSE
        fi = fi+1
        fn = pk_next(w,fn)
    size = 32+nf*32+nb*384
    i = 0
    while i < size:
        store(o,i,0)
        i = i+1
    put(o,0,MAGIC)
    put(o,8,nf)
    put(o,16,nb)
    fn = pk_child(w,functions)
    first = 0
    fi = 0
    while fn != NIL:
        blocks = pk_field(w,fn,K_blocks)
        count = pk_count(w,blocks)
        table = 32+fi*32
        put(o,table,first)
        put(o,table+8,count)
        put(o,table+16,pk_count(w,pk_field(w,fn,K_params)))
        b = pk_child(w,blocks)
        index = 0
        while b != NIL:
            if cfg2_block(s,o,w,b,blocks,functions,first,index,nf) == 0:
                return REFUSE
            b = pk_next(w,b)
            index = index+1
        first = first+count
        fi = fi+1
        fn = pk_next(w,fn)
    i = 0
    while i < nf:
        if cfg2_rank(o,nf,0) == 0:
            return REFUSE
        i = i+1
    if cfg2_rank(o,nf,1) == 0 or cfg2_reach(o,nf) == 0:
        return REFUSE
    return size

def cfg2_root(w:mutbuf) -> u64:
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
    fs = pk_field(w,0,K_functions)
    if pk_kind(w,fs) != 5 or pk_count(w,fs) < 1 or pk_count(w,fs) > 4:
        return NIL
    if exports == NIL:
        if pk_count(w,fs) != 1:
            return NIL
    else:
        if pk_equal_text(w,pk_child(w,exports),pk_field(w,pk_child(w,fs),K_name)) != 1:
            return NIL
    return fs

def cfg2_fn(w:mutbuf,fn:u64) -> u64:
    fields = K_name | K_params | K_returns | K_effects | K_entry | K_blocks
    loans = pk_field(w,fn,K_return_loans)
    if loans != NIL:
        fields = fields | K_return_loans
        if pk_kind(w,loans) != 5 or pk_count(w,loans) != 1 or pk_kind(w,pk_child(w,loans)) != 0:
            return 0
    if pk_shape(w,fn,fields) != 1 or pk_name(w,pk_field(w,fn,K_name)) != 1:
        return 0
    params = pk_field(w,fn,K_params)
    returns = pk_field(w,fn,K_returns)
    effects = pk_field(w,fn,K_effects)
    blocks = pk_field(w,fn,K_blocks)
    if cfg_params(w,params) != 1:
        return 0
    if pk_kind(w,returns) != 5 or pk_count(w,returns) != 1 or pk_text(w,pk_child(w,returns),L_u64) != 1:
        return 0
    if pk_kind(w,effects) != 5 or pk_count(w,effects) != 0:
        return 0
    if pk_kind(w,blocks) != 5 or pk_count(w,blocks) < 1 or pk_count(w,blocks) > 8:
        return 0
    first = pk_child(w,blocks)
    if pk_name(w,pk_field(w,fn,K_entry)) != 1 or pk_equal_text(w,pk_field(w,fn,K_entry),pk_field(w,first,K_id)) != 1:
        return 0
    bp = pk_field(w,first,K_params)
    if cfg_params(w,bp) != 1 or pk_count(w,params) != pk_count(w,bp):
        return 0
    left = pk_child(w,params)
    right = pk_child(w,bp)
    while left != NIL:
        if pk_equal_text(w,pk_field(w,left,K_name),pk_field(w,right,K_name)) != 1:
            return 0
        left = pk_next(w,left)
        right = pk_next(w,right)
    return 1

def cfg2_index(w:mutbuf,fs:u64,name:u64) -> u64:
    i = 0
    fn = pk_child(w,fs)
    while fn != NIL:
        if pk_equal_text(w,pk_field(w,fn,K_name),name) == 1:
            return i
        i = i+1
        fn = pk_next(w,fn)
    return NIL

def cfg2_at(w:mutbuf,fs:u64,index:u64) -> u64:
    i = 0
    fn = pk_child(w,fs)
    while i < index:
        fn = pk_next(w,fn)
        i = i+1
    return fn

def cfg2_op(s:readbuf,o:mutbuf,w:mutbuf,b:u64,item:u64,i:u64,base:u64,fs:u64) -> u64:
    if pk_shape(w,item,K_op | K_args | K_out | K_attrs) != 1:
        return 0
    node = pk_field(w,item,K_op)
    opcode = cfg_opcode(w,node)
    if pk_text(w,node,L_call) == 1:
        opcode = 8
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
    if opcode >= 5 and opcode <= 7:
        if pk_text(w,typ,L_bool) != 1:
            return 0
    else:
        if pk_text(w,typ,L_u64) != 1:
            return 0
    if opcode == 8:
        if pk_shape(w,attrs,K_function) != 1:
            return 0
        target = cfg2_index(w,fs,pk_field(w,attrs,K_function))
        if target == NIL:
            return 0
        callee = cfg2_at(w,fs,target)
        argc = pk_count(w,args)
        if argc > 4 or argc != pk_count(w,pk_field(w,callee,K_params)):
            return 0
        put(o,base,opcode)
        put(o,base+32,target)
        put(o,base+40,argc)
        j = 0
        a = pk_child(w,args)
        while a != NIL:
            slot = cfg_slot(w,b,i,a,1)
            if slot == NIL:
                return 0
            at = base+8+j*8
            if j >= 2:
                at = base+32+j*8
            put(o,at,slot)
            a = pk_next(w,a)
            j = j+1
    elif opcode == 1:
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

def cfg2_edge(o:mutbuf,w:mutbuf,b:u64,blocks:u64,count:u64,target:u64,args:u64,head:u64,tail:u64,first:u64) -> u64:
    index = cfg_index(w,blocks,target)
    if index == NIL or pk_kind(w,args) != 5 or pk_count(w,args) > 4:
        return 0
    dest = cfg_at(w,blocks,index)
    param = pk_field(w,dest,K_params)
    if cfg_params(w,param) != 1 or pk_count(w,param) != pk_count(w,args):
        return 0
    put(o,head,first+index)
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

def cfg2_block(s:readbuf,o:mutbuf,w:mutbuf,b:u64,blocks:u64,fs:u64,first:u64,index:u64,nf:u64) -> u64:
    if pk_shape(w,b,K_id | K_params | K_ops | K_term) != 1 or pk_name(w,pk_field(w,b,K_id)) != 1:
        return 0
    if cfg_index(w,blocks,pk_field(w,b,K_id)) != index:
        return 0
    params = pk_field(w,b,K_params)
    ops = pk_field(w,b,K_ops)
    if cfg_params(w,params) != 1 or pk_kind(w,ops) != 5 or pk_count(w,ops) > 4:
        return 0
    count = pk_count(w,ops)
    base = 32+nf*32+(first+index)*384
    put(o,base,pk_count(w,params))
    put(o,base+8,count)
    item = pk_child(w,ops)
    i = 0
    while item != NIL:
        if cfg2_op(s,o,w,b,item,i,base+128+i*64,fs) == 0:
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
        if cfg2_edge(o,w,b,blocks,count,pk_field(w,term,K_target),pk_field(w,term,K_args),base+32,base+64,first) == 0:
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
        if cfg2_edge(o,w,b,blocks,count,pk_field(w,yes,K_target),pk_field(w,yes,K_args),base+32,base+64,first) == 0:
            return 0
        if cfg2_edge(o,w,b,blocks,count,pk_field(w,no,K_target),pk_field(w,no,K_args),base+48,base+96,first) == 0:
            return 0
        put(o,base+16,3)
        put(o,base+24,cond)
    else:
        return 0
    return 1

def cfg2_rank(o:mutbuf,nf:u64,check:u64) -> u64:
    f = 0
    while f < nf:
        table = 32+f*32
        first = get(o,table)
        count = get(o,table+8)
        best = 0
        b = first
        while b < first+count:
            base = 32+nf*32+b*384
            i = 0
            while i < get(o,base+8):
                rec = base+128+i*64
                if get(o,rec) == 8:
                    target = get(o,rec+32)
                    rank = get(o,32+target*32+24)+1
                    if rank > best:
                        best = rank
                i = i+1
            b = b+1
        if best >= nf or best < get(o,table+24):
            return 0
        if check == 1:
            if best != get(o,table+24):
                return 0
        else:
            put(o,table+24,best)
        f = f+1
    return 1

def cfg2_reach(o:mutbuf,nf:u64) -> u64:
    mask = 1
    i = 0
    while i < nf:
        f = 0
        while f < nf:
            if (mask & (1 << f)) != 0:
                table = 32+f*32
                first = get(o,table)
                count = get(o,table+8)
                b = first
                while b < first+count:
                    base = 32+nf*32+b*384
                    j = 0
                    while j < get(o,base+8):
                        rec = base+128+j*64
                        if get(o,rec) == 8:
                            mask = mask | (1 << get(o,rec+32))
                        j = j+1
                    b = b+1
            f = f+1
        i = i+1
    return choose(mask == ((1 << nf)-1),1,0)
'''
def source_program():
    constants={"K_"+name:1<<i for i,name in enumerate(KEYS)}|{"NIL":NIL,"REFUSE":REFUSE,"MAGIC":MAGIC}
    literals={"L_"+name:old.packed(value) for name,value in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):
            return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    cfg={"cfg_params","cfg_index","cfg_at","cfg_slot","cfg_opcode"}
    pk={"pk_uint_ok","pk_uint","pk_kind","pk_count","pk_child","pk_next","pk_field","pk_shape","pk_same","pk_text","pk_name","pk_equal_text"}
    body=ast.parse(SOURCE).body+[x for x in ast.parse(old.SOURCE).body if x.name in cfg]+[x for x in ast.parse(old.PACKET_SOURCE).body if x.name in pk]
    tree=Expand().visit(ast.Module(body=body,type_ignores=[]))
    key=["def pk_key_id(w:mutbuf,node:u64) -> u64:","    start = get(w,64+node*56+40)","    size = get(w,64+node*56+48)"]
    for i,name in enumerate(KEYS):
        args=", ".join(map(str,old.packed(name)));key += [f"    if pk_same(w,start,size,{args}) == 1:",f"        return {1<<i}"]
    key += ["    return 0"]
    return ast.unparse(ast.fix_missing_locations(tree))+"\n"+"\n".join(key)+"\n"+old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_calls_source_packet","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
