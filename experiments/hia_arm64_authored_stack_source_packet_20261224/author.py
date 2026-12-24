"""Native canonical JSON HCFG6404 bounded pure nine-u64 argument packet."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_calls_source_packet_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="ea0335f9982f7e5b62acf5df8a8270b4579f73ed415b12254abfec2e705e60db"
spec=importlib.util.spec_from_file_location("native_cfg2_source_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS;LITERALS=old.LITERALS;NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b"HCFG6404","little")
SOURCE=r'''
def cfg4_packet(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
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
    fn = pk_child(w,functions)
    fi = 0
    while fn != NIL:
        if cfg2_fn(w,fn) != 1 or cfg2_index(w,functions,pk_field(w,fn,K_name)) != fi:
            return REFUSE
        fi = fi+1
        fn = pk_next(w,fn)
    size = 32+nf*1056
    i = 0
    while i < size:
        store(o,i,0)
        i = i+1
    put(o,0,MAGIC)
    put(o,8,nf)
    fi = 0
    fn = pk_child(w,functions)
    while fn != NIL:
        if cfg4_fn_emit(s,o,w,fn,functions,fi) == 0:
            return REFUSE
        fi = fi+1
        fn = pk_next(w,fn)
    i = 0
    while i < nf:
        if cfg4_rank(o,nf,0) == 0:
            return REFUSE
        i = i+1
    if cfg4_rank(o,nf,1) == 0 or cfg4_reach(o,nf) == 0:
        return REFUSE
    return size

def cfg4_op(s:readbuf,o:mutbuf,w:mutbuf,b:u64,item:u64,i:u64,base:u64,fs:u64) -> u64:
    if pk_shape(w,item,K_op | K_args | K_out | K_attrs) != 1:
        return 0
    node = pk_field(w,item,K_op)
    opcode = cfg_opcode(w,node)
    if pk_text(w,node,L_call) == 1:
        opcode = 5
    elif opcode > 4:
        return 0
    args = pk_field(w,item,K_args)
    out = pk_field(w,item,K_out)
    attrs = pk_field(w,item,K_attrs)
    if opcode == 0 or pk_kind(w,args) != 5 or pk_kind(w,out) != 5 or pk_count(w,out) != 1:
        return 0
    result = pk_child(w,out)
    if pk_shape(w,result,K_name | K_type) != 1 or pk_name(w,pk_field(w,result,K_name)) != 1 or pk_text(w,pk_field(w,result,K_type),L_u64) != 1:
        return 0
    if cfg_slot(w,b,i,pk_field(w,result,K_name),0) != NIL:
        return 0
    if opcode == 5:
        if pk_shape(w,attrs,K_function) != 1:
            return 0
        target = cfg2_index(w,fs,pk_field(w,attrs,K_function))
        if target == NIL:
            return 0
        callee = cfg2_at(w,fs,target)
        argc = pk_count(w,args)
        if argc > 9 or argc != pk_count(w,pk_field(w,callee,K_params)):
            return 0
        put(o,base,opcode)
        put(o,base+32,target)
        put(o,base+40,argc)
        j = 0
        a = pk_child(w,args)
        while a != NIL:
            arg = cfg_slot(w,b,i,a,1)
            if arg == NIL:
                return 0
            put(o,base+48+j*8,arg)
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

def cfg4_fn_emit(s:readbuf,o:mutbuf,w:mutbuf,fn:u64,fs:u64,fi:u64) -> u64:
    b = pk_child(w,pk_field(w,fn,K_blocks))
    if pk_shape(w,b,K_id | K_params | K_ops | K_term) != 1 or pk_name(w,pk_field(w,b,K_id)) != 1:
        return 0
    params = pk_field(w,b,K_params)
    ops = pk_field(w,b,K_ops)
    if cfg_params(w,params) != 1 or pk_kind(w,ops) != 5 or pk_count(w,ops) > 8:
        return 0
    n = pk_count(w,ops)
    p = pk_count(w,params)
    if n+p > 17:
        return 0
    base = 32+fi*1056
    put(o,base,p)
    put(o,base+8,n)
    item = pk_child(w,ops)
    i = 0
    while item != NIL:
        if cfg4_op(s,o,w,b,item,i,base+32+i*128,fs) == 0:
            return 0
        i = i+1
        item = pk_next(w,item)
    term = pk_field(w,b,K_term)
    if pk_shape(w,term,K_op | K_values) != 1 or pk_text(w,pk_field(w,term,K_op),L_ret) != 1:
        return 0
    v = pk_field(w,term,K_values)
    if pk_kind(w,v) != 5 or pk_count(w,v) != 1:
        return 0
    result = cfg_slot(w,b,n,pk_child(w,v),1)
    if result == NIL:
        return 0
    put(o,base+24,result)
    return 1

def cfg4_rank(o:mutbuf,nf:u64,check:u64) -> u64:
    f = 0
    while f < nf:
        base = 32+f*1056
        best = 0
        i = 0
        while i < get(o,base+8):
            rec = base+32+i*128
            if get(o,rec) == 5:
                target = get(o,rec+32)
                rank = get(o,32+target*1056+16)+1
                if rank > best:
                    best = rank
            i = i+1
        if best >= nf or best < get(o,base+16):
            return 0
        if check == 1:
            if best != get(o,base+16):
                return 0
        else:
            put(o,base+16,best)
        f = f+1
    return 1

def cfg4_reach(o:mutbuf,nf:u64) -> u64:
    mask = 1
    i = 0
    while i < nf:
        f = 0
        while f < nf:
            if (mask & (1 << f)) != 0:
                base = 32+f*1056
                j = 0
                while j < get(o,base+8):
                    rec = base+32+j*128
                    if get(o,rec) == 5:
                        mask = mask | (1 << get(o,rec+32))
                    j = j+1
            f = f+1
        i = i+1
    return choose(mask == ((1 << nf)-1),1,0)
'''
def source_program():
    constants={"K_"+name:1<<i for i,name in enumerate(KEYS)}|{"NIL":NIL,"REFUSE":REFUSE,"MAGIC":MAGIC}
    literals={"L_"+name:old.old.packed(value) for name,value in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for a in node.args:
                if isinstance(a,ast.Name) and a.id in literals:args.extend(ast.Constant(x) for x in literals[a.id])
                else:args.append(a)
            node.args=args;return node
        def visit_Name(self,node):
            return ast.copy_location(ast.Constant(constants[node.id]),node) if node.id in constants else node
    base={"cfg2_root","cfg2_fn","cfg2_index","cfg2_at"}
    inherited=[x for x in ast.parse(old.SOURCE).body if x.name in base]
    for i,x in enumerate(inherited):
        if x.name=="cfg2_fn":
            src=ast.unparse(x).replace("pk_count(w, blocks) < 1 or pk_count(w, blocks) > 8","pk_count(w, blocks) != 1")
            inherited[i]=ast.parse(src).body[0]
    cfg={"cfg_params","cfg_slot","cfg_opcode"}
    c=[x for x in ast.parse(old.old.SOURCE).body if x.name in cfg]
    for i,x in enumerate(c):
        if x.name=="cfg_params":c[i]=ast.parse(ast.unparse(x).replace("pk_count(w, p) > 4","pk_count(w, p) > 9")).body[0]
    pk={"pk_uint_ok","pk_uint","pk_kind","pk_count","pk_child","pk_next","pk_field","pk_shape","pk_same","pk_text","pk_name","pk_equal_text"}
    body=ast.parse(SOURCE).body+inherited+c+[x for x in ast.parse(old.old.PACKET_SOURCE).body if x.name in pk]
    tree=Expand().visit(ast.Module(body=body,type_ignores=[]))
    key=["def pk_key_id(w:mutbuf,node:u64) -> u64:","    start = get(w,64+node*56+40)","    size = get(w,64+node*56+48)"]
    for i,name in enumerate(KEYS):
        args=", ".join(map(str,old.old.packed(name)));key += [f"    if pk_same(w,start,size,{args}) == 1:",f"        return {1<<i}"]
    key += ["    return 0"]
    return ast.unparse(ast.fix_missing_locations(tree))+"\n"+"\n".join(key)+"\n"+old.old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_stack_source_packet","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
