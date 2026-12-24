"""HCFG6405 separate combined pure CFG, calls, tuple/void and ninth stack word."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b"HCFG6405","little");ABI=0xfffffffd
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_tuple_calls_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="7d8336f39298a3321199729a0c86c56b5542d52d24b4a07c1aa51d402bbfaf5b"
spec=importlib.util.spec_from_file_location("hia_cfg_v3_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
SOURCE=old.SOURCE
SOURCE=SOURCE.replace("length(s) < 464 or length(s) > 3296","length(s) < 800 or length(s) > 3824").replace("nb > 8","nb > 5").replace("nb*384","nb*720").replace("b*384","b*720").replace("arity > 4","arity > 9").replace("p > 4","p > 9")
SOURCE=SOURCE.replace("put(o,8,80,8)","put(o,8,160,8)")
SOURCE=SOURCE.replace("nf*32+nb*256","nf*64+nb*416").replace("f*32+word(s,32+f*48)*256","f*64+word(s,32+f*48)*416").replace("(f+1)*32+b*256","(f+1)*64+b*416")
SOURCE=SOURCE.replace("emit(o,at,0xd10143ff)","emit(o,at,0xd10283ff)").replace("str_slot(30,8)","str_slot(30,19)")
SOURCE=SOURCE.replace("while i < arity:\n            emit(o,at+8+i*4,str_slot(i,i))\n            i = i+1\n        emit(o,at+24,bword(at+24,code_at(f,word(s,32+f*48))))","while i < arity and i < 8:\n            emit(o,at+8+i*4,str_slot(i,i+2))\n            i = i+1\n        if arity == 9:\n            emit(o,at+40,ldr_slot(9,20))\n            emit(o,at+44,str_slot(9,10))\n        emit(o,at+56,bword(at+56,code_at(f,word(s,32+f*48))))")
SOURCE=SOURCE.replace("narg > 4","narg > 9").replace("while i < 4:\n        slot = word(s,base+i*8)","while i < 9:\n        slot = word(s,base+i*8)")
SOURCE=SOURCE.replace("at = rec+8+i*8\n    if i >= 2:\n        at = rec+32+i*8\n    return word(s,at)","return word(s,rec+48+i*8)")
SOURCE=SOURCE.replace("argc > 4 or returns > 2","argc > 9 or returns > 2 or word(s,rec+8) != 0 or word(s,rec+16) != 0 or word(s,rec+120) != 0")
SOURCE=SOURCE.replace("while i < 4:\n        slot = call_arg","while i < 9:\n        slot = call_arg")
SOURCE=SOURCE.replace("base+128+i*64","base+208+i*128").replace("inbase+128+i*64","inbase+208+i*128")
SOURCE=SOURCE.replace("defined+imm > 8","defined+imm > 17").replace("defined >= 8","defined >= 17")
SOURCE=SOURCE.replace("zero_edge(s,rec+32)","zero_words(s,rec+32,12)").replace("zero_edge(s,rec) == 0 or zero_words(s,rec+32,12) == 0","zero_words(s,rec,16) == 0")
SOURCE=SOURCE.replace("zero_edge(s,base+64)","zero_words(s,base+64,9)").replace("zero_edge(s,base+96)","zero_words(s,base+136,9)").replace("base+96,t1","base+136,t1").replace("inbase+96,at+64","inbase+136,at+104")
SOURCE=SOURCE.replace("at = outbase+i*32","at = outbase+i*56").replace("emit_call(s,o,rec,at,defined)","emit_call(s,o,rec,at,defined+2)")
SOURCE=SOURCE.replace("str_slot(11,defined)","str_slot(11,defined+2)").replace("ldr_slot(9,x)","ldr_slot(9,x+2)").replace("ldr_slot(10,y)","ldr_slot(10,y+2)")
SOURCE=SOURCE.replace("at = outbase+128","at = outbase+224").replace("ldr_slot(0,cond)","ldr_slot(0,cond+2)").replace("ldr_slot(1,t0)","ldr_slot(1,t0+2)").replace("ldr_slot(30,8)","ldr_slot(30,19)").replace("0x910143ff","0x910283ff")
SOURCE=SOURCE.replace("ldr_slot(9,cond)","ldr_slot(9,cond+2)").replace("0xb40001e9","0xb4000329")
SOURCE=SOURCE.replace("while i < argc:\n        emit(o,at+4*i,ldr_slot(i,call_arg(s,rec,i)))\n        i = i+1\n    emit(o,at+16,0x94000000 | (((target*32+word(s,32+target*48)*256-(at+16)) >> 2) & 0x03ffffff))","while i < argc and i < 8:\n        emit(o,at+4*i,ldr_slot(i,call_arg(s,rec,i)+2))\n        i = i+1\n    if argc == 9:\n        emit(o,at+32,ldr_slot(9,call_arg(s,rec,8)+2))\n        emit(o,at+36,str_slot(9,0))\n    emit(o,at+40,0x94000000 | (((target*64+word(s,32+target*48)*416-(at+40)) >> 2) & 0x03ffffff))")
SOURCE=SOURCE.replace("emit(o,at+20,str_slot(0,result))","emit(o,at+44,str_slot(0,result))").replace("emit(o,at+24,str_slot(1,result+1))","emit(o,at+48,str_slot(1,result+1))")
SOURCE=SOURCE.replace("ldr_slot(9+i,word(s,base+i*8))","ldr_slot(9+i,word(s,base+i*8)+2)").replace("at+16+i*4,str_slot(9+i,i)","at+36+i*4,str_slot(9+i,i+2)").replace("emit(o,at+32,bword(at+32,code_at(f,target)))","emit(o,at+72,bword(at+72,code_at(f,target)))")
SOURCE+=r'''
def zero_words(s:readbuf,base:u64,count:u64) -> u64:
    i = 0
    while i < count:
        if word(s,base+8*i) != 0:
            return 0
        i = i+1
    return 1
'''
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            v={"ABI":ABI,"MAGIC":MAGIC}
            return ast.copy_location(ast.Constant(v[node.id]),node) if node.id in v else node
    body=ast.parse(SOURCE).body
    additions={"valid_word","valid_cond","bword","ldr_slot","str_slot","emit","put","word"}
    body += [n for n in ast.parse(old.old.old.SOURCE).body if n.name in additions]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_unified_pure","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
