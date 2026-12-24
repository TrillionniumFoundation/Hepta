"""Author the independent HCL1 full-Core loan/scalar module object producer.

The old compiler/output profiles and their capacities are unchanged. Imports
and exported boundaries admit scalar/readbuf/mutbuf parameters and scalar/void
results. Bodies use the original verified Core lowering. Owned buffers remain
inside a module and use the existing mmap/munmap lowering; chains are refused.
The generated HIA, not a Python renderer, parses input and emits complete ELF.
"""
from __future__ import annotations
import ast
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base
from tools import generate_hia_scalar_helper_module_object as prior
from tools import generate_hia_scalar_module_object as first
from tools.hia_authoring_return_tails import share_authoring_return_tails

PROFILE="hia.core-loan-module-slots.v1-linux-x86_64"
MAGIC=int.from_bytes(b"HIACOLN1","little")
ELF_FLAGS=int.from_bytes(b"HCL1","little")
# This reached HCL1 author has its own module exports and inline keyword
# scanner, not classic read_exports or keyword-table initialization. The
# old module tables inherited from scalar v1 overlap the newer literal cache.
# Reuse only that unreachable classic export/keyword interval; keep each
# existing public bound, typed wire and scalar literal optimization intact.
MBASE=1010448
IMPORTS=MBASE+256
EXPORTS=MBASE+1280
WRAPPERS=EXPORTS+128*32
if not (1004304+256*24<=MBASE and WRAPPERS+128*16<=base.LITERAL_VALUES):
    raise ValueError("HCL1 private module tables overlap live workspace")
NAMESPACE_PREFIX=b".hia_core_loan_v1."
SOURCE_PATH=Path(__file__).resolve().parents[1]/"examples/hia_bootstrap/core_loan_module_object.hepta"
assert WRAPPERS+128*16<=1048576

def _definition(text,name):
    start=text.index("def "+name+"(")
    end=text.find("\ndef ",start)
    return text[start:] if end<0 else text[start:end]

def _replace(text,before,after):
    if text.count(before)!=1:raise ValueError("Retained boundary changed: "+before[:80])
    return text.replace(before,after,1)

SOURCE=r'''
def compile(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 1048576:
        return 4294967294
    if length(s) > 1048576:
        return 4294967295
    if length(o) > 1048576:
        return 4294967294
    fill_range(w,0,1048576,0)
    if module_frame(s,w) == 0:
        return 4294967295
    round = 0
    phase = 0
    while round < 4:
        phase = 0
        if round > 1:
            phase = round - 1
        fill_range(w,0,2048,0)
        put(w,48,phase)
        put(w,248,4)
        put(w,432,0)
        if round == 0:
            put(w,432,1)
        put(w,64,get(w,MBASE+16))
        put(w,1024,get(w,MBASE+48))
        put(w,MBASE+56,0)
        put(w,0,get(w,MBASE+32))
        next_token(s,w)
        expect(s,w,@hia-asm.v1@)
        expect(s,w,@hepta.hia.program.v8@)
        if get(w,32) != 0:
            fail(w,67)
        identifier(s,w)
        if module_equal(s,get(w,456),get(w,464),64,get(w,MBASE+8)) == 0:
            fail(w,67)
        next_token(s,w)
        expect(s,w,10)
        # Module exports belong to the typed packet; no old SysV exports line.
        put(w,232,2)
        put(w,640,1)
        elf_begin(o,w)
        put(w,240,get(w,56))
        while get(w,8) == @fn@ and get(w,40) == 0:
            parse_function(s,o,w)
        expect(s,w,0)
        if get(w,64) <= get(w,MBASE+16):
            fail(w,1)
        if get(w,40) != 0:
            return 4294967295
        if round == 0:
            put(w,MBASE+48,get(w,64))
        else:
            if get(w,64) != get(w,MBASE+48):
                return 4294967295
        if round == 1:
            check_calls(w)
        if round > 0:
            module_exports(s,w)
        if get(w,40) != 0:
            return 4294967295
        if phase > 0:
            module_finish(s,o,w)
        if phase == 1 and get(w,56) > length(o):
            return 4294967294
        round = round + 1
    fix_all(o,w)
    if get(w,40) != 0:
        return 4294967295
    return get(w,56)

def core_parameter_type(t:u64) -> u64:
    if (t >= 1 and t <= 7) or (t >= 10 and t <= 15):
        return 1
    return 0

def core_result_type(t:u64) -> u64:
    if t == 0 or (t >= 1 and t <= 5) or (t >= 10 and t <= 15):
        return 1
    return 0

def boundary_signature(w:mutbuf,fb:u64) -> u64:
    n = get(w,fb+24)
    nr = get(w,fb+184)
    if n > 16 or nr > 1:
        return 0
    if get(w,fb+176) > 15:
        return 0
    result = get(w,fb+32)
    if core_result_type(result) == 0:
        return 0
    if (nr == 0 and result != 0) or (nr == 1 and result == 0):
        return 0
    i = 0
    while i < n:
        if core_parameter_type(get(w,fb+48+i*8)) == 0:
            return 0
        i = i + 1
    return 1

def module_exports(s:readbuf,w:mutbuf) -> u64:
    i = 0
    j = 0
    f = 0
    record = 0
    n = get(w,MBASE+24)
    imported = get(w,MBASE+16)
    functions = get(w,64)
    while i < n:
        record = get(w,EXPORTS+i*32)
        if module_name(s,w,record+16,module_uint(s,record)) == 0:
            return fail(w,68)
        f = lookup_identifier(s,w,FBASE+240,FSTRIDE,get(w,64))
        if f < imported or f == functions:
            return fail(w,68)
        if boundary_signature(w,FBASE+f*FSTRIDE) == 0:
            return fail(w,68)
        if module_namespace_size(get(w,MBASE+8),get(w,EXPORTS+i*32+24),get(w,FBASE+f*FSTRIDE+24)) > 128:
            return fail(w,68)
        j = 0
        while j < i:
            if get(w,EXPORTS+j*32+8) == f:
                return fail(w,68)
            j = j + 1
        put(w,EXPORTS+i*32+8,f)
        i = i + 1
    return 0

def core_export_wrapper(o:mutbuf,w:mutbuf,index:u64) -> u64:
    f = get(w,EXPORTS+index*32+8)
    put(w,WRAPPERS+index*16,get(w,56))
    emit_bytes(o,w,3850979413,4)
    emit(o,w,232)
    relocation(o,w,1,f)
    emit_bytes(o,w,3284152777,4)
    put(w,WRAPPERS+index*16+8,13)
    return 0

def relocation(o:mutbuf,w:mutbuf,kind:u64,target:u64) -> u64:
    n = get(w,224)
    if n >= MAX_RELOCATIONS:
        return fail(w,44)
    if kind == 1 and target < get(w,MBASE+16):
        put(w,MBASE+56,get(w,MBASE+56)+1)
    if get(w,48) == 2:
        put(w,FIXBASE+n*24,get(w,56))
        put(w,FIXBASE+n*24+8,kind)
        put(w,FIXBASE+n*24+16,target)
    put(w,224,n+1)
    emit4(o,w,0)
    return 0

def fix_all(o:mutbuf,w:mutbuf) -> u64:
    i = 0
    at = 0
    kind = 0
    target = 0
    fb = 0
    bb = 0
    block_count = get(w,80)
    while i < get(w,224):
        at = get(w,FIXBASE+i*24)
        kind = get(w,FIXBASE+i*24+8)
        target = get(w,FIXBASE+i*24+16)
        if kind == 1:
            if target >= get(w,MBASE+16):
                if target >= get(w,64):
                    return fail(w,44)
                write4(o,at,get(w,FBASE+target*FSTRIDE)-at-4)
        else:
            if kind != 2 or target >= block_count:
                return fail(w,44)
            bb = BBASE+target*BSTRIDE
            owner = get(w,bb+16)
            first = get(w,MBASE+16)
            count = get(w,64)
            if owner < first or owner >= count:
                return fail(w,44)
            fb = FBASE+owner*FSTRIDE
            begin = get(w,fb+8)
            end = begin+get(w,fb+16)
            if target < begin or target >= end:
                return fail(w,44)
            write4(o,at,get(w,bb)-at-4)
        i = i + 1
    return 0

def module_finish(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    ni = get(w,MBASE+16)
    ne = get(w,MBASE+24)
    i = 0
    j = 0
    while i < ne:
        core_export_wrapper(o,w,i)
        i = i + 1
    text = get(w,56)-64
    align8(o,w)
    symbols = get(w,56)
    emit8(o,w,0)
    emit8(o,w,0)
    emit8(o,w,0)
    emit8(o,w,281487861612544)
    emit8(o,w,0)
    emit8(o,w,0)
    string_size = 1
    f = 0
    fb = 0
    record = 0
    nm = 0
    nf = 0
    ma = 0
    fa = 0
    i = 0
    while i < ne:
        record = EXPORTS+i*32
        f = get(w,record+8)
        fb = FBASE+f*FSTRIDE
        module_symbol(o,w,string_size,1,get(w,WRAPPERS+i*16)-64,13,0)
        string_size = string_size+module_namespace_size(get(w,MBASE+8),get(w,record+24),get(w,fb+24))+1
        i = i + 1
    i = 0
    while i < ni:
        record = get(w,IMPORTS+i*8)
        module_symbol(o,w,string_size,0,0,0,0)
        string_size = string_size+module_namespace_size(module_uint(s,record+8),module_uint(s,record+16),get(w,FBASE+i*FSTRIDE+24))+1
        i = i + 1
    strings = get(w,56)
    emit(o,w,0)
    i = 0
    while i < ne:
        record = EXPORTS+i*32
        fb = FBASE+get(w,record+8)*FSTRIDE
        module_namespace(s,o,w,64,get(w,MBASE+8),get(w,record+16),get(w,record+24),fb)
        i = i + 1
    i = 0
    while i < ni:
        record = get(w,IMPORTS+i*8)
        nm = module_uint(s,record+8)
        nf = module_uint(s,record+16)
        ma = record+176+module_uint(s,record)
        fa = ma+nm
        module_namespace(s,o,w,ma,nm,fa,nf,FBASE+i*FSTRIDE)
        i = i + 1
    names = get(w,56)
    SECTION_NAMES_EMIT
    align8(o,w)
    relocs = get(w,56)
    i = 0
    target = 0
    if get(w,48) == 1:
        while i < get(w,MBASE+56):
            emit8(o,w,0)
            emit8(o,w,0)
            emit8(o,w,0)
            i = i + 1
    else:
        while i < get(w,224):
            record = FIXBASE+i*24
            target = get(w,record+16)
            if get(w,record+8) == 1 and target < ni:
                emit8(o,w,get(w,record)-64)
                emit8(o,w,((2+ne+target)<<32)|4)
                emit8(o,w,18446744073709551612)
            i = i + 1
    headers = get(w,56)
    if get(w,48) == 2:
        put(o,40,headers)
        write4(o,48,ELF_FLAGS)
        write4(o,60,262151)
    elf_section(o,w,0,0,0,0,0,0,0)
    elf_section(o,w,4294967297,6,64,text,0,16,0)
    elf_section(o,w,8589934599,0,symbols,(2+ne+ni)*24,8589934595,8,24)
    elf_section(o,w,12884901903,0,strings,string_size,0,1,0)
    elf_section(o,w,12884901911,0,names,60,0,1,0)
    elf_section(o,w,4294967329,0,names+60,0,0,1,0)
    elf_section(o,w,17179869233,0,relocs,get(w,MBASE+56)*24,4294967298,8,24)
    return 0

def chain_instruction(o:mutbuf,w:mutbuf,op:u64,n:u64,a:u64,at:u64) -> u64:
    return fail(w,64)
'''

def source_program():
    original=base.source_program(byte_word_io=True)
    original_nodes=ast.parse(original).body
    definitions={node.name:ast.get_source_segment(original,node) for node in original_nodes}
    # New profile refuses chains explicitly; all old profiles remain untouched.
    read=definitions["read_type"]
    read=_replace(read,"    return t","    if t == 9:\n        return fail(w,41)\n    return t")
    definitions["read_type"]=read
    fragments=[]
    for name in ("module_uint","module_equal","module_name","module_frame","module_hex",
                 "module_namespace_size","module_namespace","module_symbol"):
        fragment=_definition(prior.SOURCE,name)
        if name=="module_frame":
            fragment=_replace(fragment,"module_uint(s, 8) != 2","module_uint(s, 8) != 1")
            fragment=_replace(fragment,"effects > 14 or (effects & 1) != 0","effects > 15")
            fragment=_replace(fragment,"count > 16 or module_type(result) == 0","count > 16 or core_result_type(result) == 0")
            fragment=_replace(fragment,"module_type(value) == 0","core_parameter_type(value) == 0")
            fragment=_replace(fragment,"        pos = pos + nf\n        i = i + 1\n    i = 0", "        pos = pos + nf\n        if module_namespace_size(nt,nf,count) > 128:\n            return 0\n        i = i + 1\n    i = 0")
            fragment=_replace(fragment,"        put(w, fb + 184, 1)",
                "        put(w, fb + 184, 0)\n        put(w, fb + 192, result)\n        if result != 0:\n            put(w, fb + 184, 1)")
        if name in {"module_name", "module_frame"}:
            fragment=fragment.replace("length(s)","extent")
            first_line,body=fragment.split("\n",1)
            fragment=first_line+"\n    extent = length(s)\n"+body
        fragments.append(fragment)
    text=SOURCE+"\n"+"\n".join(fragments)
    text=text.replace("NAMESPACE_PREFIX_SIZE",str(len(NAMESPACE_PREFIX)))
    text=text.replace("NAMESPACE_PREFIX_EMIT",first._emissions(NAMESPACE_PREFIX))
    text=text.replace("SECTION_NAMES_EMIT",first._emissions(first.SECTION_NAMES))
    values={key:getattr(base,key) for key in ("FBASE","FSTRIDE","BBASE","BSTRIDE","FIXBASE","MAX_RELOCATIONS")}
    values.update(MBASE=MBASE,IMPORTS=IMPORTS,EXPORTS=EXPORTS,WRAPPERS=WRAPPERS,MAGIC=MAGIC,ELF_FLAGS=ELF_FLAGS)
    for key,value in values.items():text=re.sub(r"\b"+key+r"\b",str(value),text)
    for key,value in base.W.items():text=text.replace("@"+key+"@",str(value))
    for node in ast.parse(text).body:
        if not isinstance(node,ast.FunctionDef):raise ValueError("Non-function authoring node")
        definitions[node.name]=ast.get_source_segment(text,node)
    # Only actual source-call reachability selects authoring functions. No body
    # predicate, opcode or budget is weakened by this selection.
    order=[];pending=["compile"]
    builtins={"length","byte","store","fill_range","choose"}
    while pending:
        name=pending.pop(0)
        if name in order:continue
        if name not in definitions:raise ValueError("Missing authoring callee "+name)
        order.append(name)
        for node in ast.walk(ast.parse(definitions[name])):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id not in builtins:
                pending.append(node.func.id)
    return "\n\n".join(definitions[name] for name in order)+"\n"

def document():
    nodes=ast.parse(source_program()).body
    names=base._source_function_names(nodes)
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=base.total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        builder=base.Builder(node,names,signatures,total)
        builder.statements(node.body)
        functions.append({"name":names[node.name],"params":[builder.param(p) for p in builder.params],
            "returns":[builder.returns],"effects":["read","write","trap"],"entry":"b0","blocks":builder.blocks})
    doc=base.compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"core_loan_module_object","functions":functions})
    doc=share_authoring_return_tails(doc)
    blocks=[b for f in doc["functions"] for b in f["blocks"]]
    counts={"functions":len(functions),"blocks":len(blocks),"instructions":sum(len(b["ops"]) for b in blocks),"max_block_params":max(len(b["params"]) for b in blocks),"max_function_blocks":max(len(f["blocks"]) for f in functions)}
    if (counts["functions"]>128 or counts["blocks"]>1536 or counts["instructions"]>base.MAX_INSTRUCTIONS
        or any(len(f["blocks"])>256 for f in functions) or any(len(b["params"])>16 for b in blocks)
        or any(len({p["name"] for b in f["blocks"] for p in [*b["params"],*(v for op in b["ops"] for v in op["out"])]})>2048 for f in functions)):
        raise ValueError("New producer exceeds unchanged capacities: "+str(counts))
    return doc

def main():
    import json,sys
    if sys.argv[1:] not in ([],["--check"]):raise SystemExit("usage: --check or no arguments")
    doc=document();raw=render_assembly(doc).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes()!=raw:raise SystemExit("Generated Core-loan producer is stale")
    else:SOURCE_PATH.write_bytes(raw)
    print(json.dumps({"path":str(SOURCE_PATH),"bytes":len(raw),"functions":len(doc["functions"]),
        "blocks":sum(len(f["blocks"]) for f in doc["functions"]),
        "instructions":sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"])}))
if __name__=="__main__":main()
