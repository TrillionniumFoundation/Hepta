"""Separate HCFG6403 authored explicit void/two-u64 internal returns."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b"HCFG6403","little");ABI=0xfffffffd
BASE=Path(__file__).resolve().parent.parent/"hia_arm64_authored_calls_cfg_20261224/author.py"
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=="91dcf41073e81305b0fad1e0e5e7abbd43096383138273cc0410f6735e7c0619"
spec=importlib.util.spec_from_file_location("hia_cfg_v2_author",BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
# Exact deterministic source authoring of new HIA program. Runtime HIA,
# not Python, computes instruction words, result stores and branch offsets.
SOURCE=old.SOURCE
SOURCE=SOURCE.replace("32+f*32","32+f*48").replace("32+target*32","32+target*48").replace("32+nf*32","32+nf*48")
SOURCE=SOURCE.replace("length(s) < 448 or length(s) > 3232","length(s) < 464 or length(s) > 3296")
SOURCE=SOURCE.replace("rank = word(s,32+f*48+24)\n        if","rank = word(s,32+f*48+24)\n        returns = word(s,32+f*48+32)\n        if returns > 2 or word(s,32+f*48+40) != 0:\n            return ABI\n        if f == 0 and returns != 1:\n            return ABI\n        if")
SOURCE=SOURCE.replace("valid_block(s,b,nf,first,first+fc,rank)","valid_block(s,b,nf,first,first+fc,rank,returns)")
SOURCE=SOURCE.replace("emit_block(s,o,b,nf,f)","emit_block(s,o,b,nf,f,word(s,32+f*48+32))")
SOURCE=SOURCE.replace("if target >= nf or argc > 4 or word(s,rec+24) != 0:","returns = word(s,rec+24)\n    if target >= nf or argc > 4 or returns > 2:").replace("word(s,32+target*48+16) != argc:","word(s,32+target*48+16) != argc or word(s,32+target*48+32) != returns:")
SOURCE=SOURCE.replace("end:u64,rank:u64) -> u64:","end:u64,rank:u64,returns:u64) -> u64:")
SOURCE=SOURCE.replace("mask = 0\n    while i < 4:", "mask = 0\n    defined = p\n    while i < 4:")
SOURCE=SOURCE.replace("if valid_call(s,rec,nf,rank,p+i,mask) == 0:\n                    return 0","if valid_call(s,rec,nf,rank,defined,mask) == 0 or defined+imm > 8:\n                    return 0\n                defined = defined+imm")
SOURCE=SOURCE.replace("if zero_edge(s,rec+32) == 0:\n                    return 0","if zero_edge(s,rec+32) == 0 or defined >= 8:\n                    return 0")
SOURCE=SOURCE.replace("valid_word(x,p+i,mask)","valid_word(x,defined,mask)").replace("valid_word(y,p+i,mask)","valid_word(y,defined,mask)").replace("mask = mask | (1 << (p+i))","mask = mask | (1 << defined)\n                defined = defined+1")
SOURCE=SOURCE.replace("if valid_word(cond,p+count,mask) == 0 or t0 != 0 or a0 != 0 or t1 != 0 or a1 != 0:\n            return 0","if a0 != 0 or t1 != 0 or a1 != 0:\n            return 0\n        if returns == 0:\n            if cond != 0 or t0 != 0:\n                return 0\n        else:\n            if valid_word(cond,defined,mask) == 0:\n                return 0\n            if returns == 1:\n                if t0 != 0:\n                    return 0\n            else:\n                if valid_word(t0,defined,mask) == 0:\n                    return 0")
SOURCE=SOURCE.replace("p+count,mask","defined,mask")
SOURCE=SOURCE.replace("b:u64,nf:u64,f:u64) -> u64:","b:u64,nf:u64,f:u64,returns:u64) -> u64:")
SOURCE=SOURCE.replace("count = word(s,inbase+8)\n    i = 0","count = word(s,inbase+8)\n    defined = p\n    i = 0")
SOURCE=SOURCE.replace("at = outbase+i*24","at = outbase+i*32")
SOURCE=SOURCE.replace("emit_call(s,o,rec,at,p+i)","emit_call(s,o,rec,at,defined)\n            defined = defined+imm")
SOURCE=SOURCE.replace("str_slot(11,p+i)","str_slot(11,defined)")
SOURCE=SOURCE.replace("emit(o,at+16,str_slot(11,defined))\n        else:","emit(o,at+16,str_slot(11,defined))\n            defined = defined+1\n        else:")
SOURCE=SOURCE.replace("emit(o,at+16,str_slot(11,defined))\n        i","emit(o,at+16,str_slot(11,defined))\n            defined = defined+1\n        i")
SOURCE=SOURCE.replace("at = outbase+96","at = outbase+128")
SOURCE=SOURCE.replace("emit(o,at,ldr_slot(0,cond))\n        emit(o,at+4,ldr_slot(30,8))\n        emit(o,at+8,0x910143ff)\n        emit(o,at+12,0xd65f03c0)","if returns > 0:\n            emit(o,at,ldr_slot(0,cond))\n        if returns > 1:\n            emit(o,at+4,ldr_slot(1,t0))\n        emit(o,at+8,ldr_slot(30,8))\n        emit(o,at+12,0x910143ff)\n        emit(o,at+16,0xd65f03c0)")
SOURCE=SOURCE.replace("emit(o,at+20,str_slot(0,result))","returns = word(s,rec+24)\n    if returns > 0:\n        emit(o,at+20,str_slot(0,result))\n    if returns > 1:\n        emit(o,at+24,str_slot(1,result+1))")
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={"ABI":ABI,"MAGIC":MAGIC}
            return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    body=ast.parse(SOURCE).body
    additions={"valid_word","valid_cond","zero_edge","bword","ldr_slot","str_slot","emit","put","word"}
    body += [n for n in ast.parse(old.old.SOURCE).body if n.name in additions]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body
    names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":names[n.name],"params":[b.param(v) for v in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    return compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"arm64_authored_tuple_calls","functions":fs})
if __name__=="__main__":
    out=Path(sys.argv[1]);out.write_text(render_assembly(document()));print(out.name,out.stat().st_size)
