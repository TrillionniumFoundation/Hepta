"""HCFG6403 native JSON representation with dynamic void/tuple result slots."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_calls_source_packet_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="ea0335f9982f7e5b62acf5df8a8270b4579f73ed415b12254abfec2e705e60db"
spec=importlib.util.spec_from_file_location("native_cfg2_packet_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS;LITERALS=old.LITERALS;NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b"HCFG6403","little")
SOURCE=old.SOURCE
SOURCE=SOURCE.replace("32+nf*32","32+nf*48").replace("32+fi*32","32+fi*48").replace("32+f*32","32+f*48").replace("32+target*32","32+target*48")
SOURCE=SOURCE.replace("nb = nb+pk_count(w,pk_field(w,fn,K_blocks))","if fi == 0 and pk_count(w,pk_field(w,fn,K_returns)) != 1:\n            return REFUSE\n        nb = nb+pk_count(w,pk_field(w,fn,K_blocks))")
SOURCE=SOURCE.replace("put(o,table+16,pk_count(w,pk_field(w,fn,K_params)))","put(o,table+16,pk_count(w,pk_field(w,fn,K_params)))\n        returns = pk_count(w,pk_field(w,fn,K_returns))\n        put(o,table+32,returns)")
SOURCE=SOURCE.replace("cfg2_block(s,o,w,b,blocks,functions,first,index,nf)","cfg2_block(s,o,w,b,blocks,functions,first,index,nf,returns)")
SOURCE=SOURCE.replace("pk_kind(w,loans) != 5 or pk_count(w,loans) != 1 or pk_kind(w,pk_child(w,loans)) != 0","pk_kind(w,loans) != 5 or pk_count(w,loans) != pk_count(w,pk_field(w,fn,K_returns)) or cfg3_nulls(w,loans) == 0")
SOURCE=SOURCE.replace("pk_kind(w,returns) != 5 or pk_count(w,returns) != 1 or pk_text(w,pk_child(w,returns),L_u64) != 1","pk_kind(w,returns) != 5 or pk_count(w,returns) > 2 or cfg3_return_types(w,returns) == 0")
SOURCE=SOURCE.replace("nf:u64) -> u64:\n    if pk_shape(w,b","nf:u64,returns:u64) -> u64:\n    if pk_shape(w,b")
SOURCE=SOURCE.replace("if pk_kind(w,values) != 5 or pk_count(w,values) != 1:\n            return 0\n        slot = cfg_slot(w,b,count,pk_child(w,values),1)\n        if slot == NIL:\n            return 0\n        put(o,base+16,1)\n        put(o,base+24,slot)","if pk_kind(w,values) != 5 or pk_count(w,values) != returns:\n            return 0\n        put(o,base+16,1)\n        if returns > 0:\n            slot = cfg_slot(w,b,count,pk_child(w,values),1)\n            if slot == NIL:\n                return 0\n            put(o,base+24,slot)\n        if returns > 1:\n            second = cfg_slot(w,b,count,pk_next(w,pk_child(w,values)),1)\n            if second == NIL:\n                return 0\n            put(o,base+32,second)")
REPLACE=r'''
def cfg3_nulls(w:mutbuf,arr:u64) -> u64:
    item = pk_child(w,arr)
    while item != NIL:
        if pk_kind(w,item) != 0:
            return 0
        item = pk_next(w,item)
    return 1

def cfg3_return_types(w:mutbuf,arr:u64) -> u64:
    item = pk_child(w,arr)
    while item != NIL:
        if pk_text(w,item,L_u64) != 1:
            return 0
        item = pk_next(w,item)
    return 1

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
        while result != NIL:
            if pk_equal_text(w,pk_field(w,result,K_name),name) == 1:
                if want == 1 and pk_text(w,pk_field(w,result,K_type),L_u64) != 1:
                    return NIL
                if want == 2 and pk_text(w,pk_field(w,result,K_type),L_bool) != 1:
                    return NIL
                return i
            i = i+1
            result = pk_next(w,result)
        item = pk_next(w,item)
        j = j+1
    return NIL

def cfg3_defined(w:mutbuf,b:u64,upto:u64) -> u64:
    count = pk_count(w,pk_field(w,b,K_params))
    item = pk_child(w,pk_field(w,b,K_ops))
    i = 0
    while i < upto:
        count = count+pk_count(w,pk_field(w,item,K_out))
        item = pk_next(w,item)
        i = i+1
    return count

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
    if opcode == 0 or pk_kind(w,args) != 5 or pk_kind(w,out) != 5 or pk_count(w,out) > 2:
        return 0
    returns = pk_count(w,out)
    if cfg3_defined(w,b,i)+returns > 8:
        return 0
    if opcode != 8 and returns != 1:
        return 0
    result = pk_child(w,out)
    while result != NIL:
        if pk_shape(w,result,K_name | K_type) != 1 or pk_name(w,pk_field(w,result,K_name)) != 1:
            return 0
        if cfg_slot(w,b,i,pk_field(w,result,K_name),0) != NIL:
            return 0
        prior = pk_child(w,out)
        while prior != result:
            if pk_equal_text(w,pk_field(w,prior,K_name),pk_field(w,result,K_name)) == 1:
                return 0
            prior = pk_next(w,prior)
        typ = pk_field(w,result,K_type)
        if opcode >= 5 and opcode <= 7:
            if pk_text(w,typ,L_bool) != 1:
                return 0
        else:
            if pk_text(w,typ,L_u64) != 1:
                return 0
        result = pk_next(w,result)
    if opcode == 8:
        if pk_shape(w,attrs,K_function) != 1:
            return 0
        target = cfg2_index(w,fs,pk_field(w,attrs,K_function))
        if target == NIL:
            return 0
        callee = cfg2_at(w,fs,target)
        argc = pk_count(w,args)
        if argc > 4 or argc != pk_count(w,pk_field(w,callee,K_params)) or returns != pk_count(w,pk_field(w,callee,K_returns)):
            return 0
        put(o,base,opcode)
        put(o,base+24,returns)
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
    cfg={"cfg_params","cfg_index","cfg_at","cfg_opcode"}
    pk={"pk_uint_ok","pk_uint","pk_kind","pk_count","pk_child","pk_next","pk_field","pk_shape","pk_same","pk_text","pk_name","pk_equal_text"}
    body=[x for x in ast.parse(SOURCE).body if x.name!="cfg2_op"]+ast.parse(REPLACE).body+[x for x in ast.parse(old.old.SOURCE).body if x.name in cfg]+[x for x in ast.parse(old.old.PACKET_SOURCE).body if x.name in pk]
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
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_tuple_source_packet","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
