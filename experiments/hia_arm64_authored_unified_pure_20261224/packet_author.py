"""New native HCFG6405 canonical mixed pure CFG/tuple/nine-argument packet."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_tuple_source_packet_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="a10085e442c797b3f0ee885109eaffbca9be40fd4607154c4c832058c3ae838f"
spec=importlib.util.spec_from_file_location("native_cfg3_source_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
KEYS=old.KEYS;LITERALS=old.LITERALS;NIL=old.NIL;REFUSE=old.REFUSE;MAGIC=int.from_bytes(b"HCFG6405","little")
SOURCE=old.SOURCE.replace("nb > 8","nb > 5").replace("pk_count(w,blocks) > 8","pk_count(w,blocks) > 5").replace("nb*384","nb*720").replace("b*384","b*720").replace("(first+index)*384","(first+index)*720")
SOURCE=SOURCE.replace("pk_count(w,args) > 4","pk_count(w,args) > 9").replace("base+128+i*64","base+208+i*128").replace("base+128+j*64","base+208+j*128").replace("base+96,first","base+136,first")
REPLACE=old.REPLACE.replace("cfg3_defined(w,b,i)+returns > 8","cfg3_defined(w,b,i)+returns > 17").replace("argc > 4","argc > 9")
REPLACE=REPLACE.replace("at = base+8+j*8\n            if j >= 2:\n                at = base+32+j*8\n            put(o,at,slot)","put(o,base+48+j*8,slot)")
def source_program():
    constants={"K_"+name:1<<i for i,name in enumerate(KEYS)}|{"NIL":NIL,"REFUSE":REFUSE,"MAGIC":MAGIC}
    literals={"L_"+name:old.old.old.packed(value) for name,value in LITERALS.items()}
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
    helpers=[]
    for x in ast.parse(old.old.old.SOURCE).body:
        if x.name in cfg:
            if x.name=="cfg_params":x=ast.parse(ast.unparse(x).replace("pk_count(w, p) > 4","pk_count(w, p) > 9")).body[0]
            helpers.append(x)
    body=[x for x in ast.parse(SOURCE).body if x.name!="cfg2_op"]+ast.parse(REPLACE).body+helpers+[x for x in ast.parse(old.old.old.PACKET_SOURCE).body if x.name in pk]
    tree=Expand().visit(ast.Module(body=body,type_ignores=[]))
    key=["def pk_key_id(w:mutbuf,node:u64) -> u64:","    start = get(w,64+node*56+40)","    size = get(w,64+node*56+48)"]
    for i,name in enumerate(KEYS):
        args=", ".join(map(str,old.old.old.packed(name)));key += [f"    if pk_same(w,start,size,{args}) == 1:",f"        return {1<<i}"]
    key += ["    return 0"]
    return ast.unparse(ast.fix_missing_locations(tree))+"\n"+"\n".join(key)+"\n"+old.old.old.decoder_source()
def document():
    nodes=ast.parse(source_program()).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_unified_source_packet","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
