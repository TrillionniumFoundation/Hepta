"""Author canonical AArch64 scalar-object transport to Mach-O entirely in HIA."""
from __future__ import annotations
import argparse,ast,copy,hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
pin=lambda raw:{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
NAMES=b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0"
def _original_source_program():
 source=r'''def convert(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 512 or n > 1048576:
        return 4294967295
    if read_n(s, 0, 8) != 282584257676671 or read_n(s, 8, 8) != 0:
        return 4294967295
    if read_n(s, 16, 8) != 4306960385 or read_n(s, 24, 8) != 0 or read_n(s, 32, 8) != 0:
        return 4294967295
    sh = read_n(s, 40, 8)
    if sh < 64 or sh > n - 448 or sh + 448 != n or (sh & 7) != 0:
        return 4294967295
    if read_n(s, 48, 8) != 274877906944 or read_n(s, 56, 4) != 4194304 or read_n(s, 60, 4) != 262151:
        return 4294967295
    text_size = read_n(s, sh + 96, 8)
    if text_size == 0 or text_size > n - 64 or (text_size & 3) != 0:
        return 4294967295
    symbols_at = (64 + text_size + 7) & 18446744073709551608
    symbols_size = read_n(s, sh + 160, 8)
    if symbols_size < 72 or symbols_size > 3168 or divide24(symbols_size) * 24 != symbols_size:
        return 4294967295
    if symbols_at > n or symbols_size > n - symbols_at:
        return 4294967295
    count = divide24(symbols_size)
    strings_at = symbols_at + symbols_size
    strings_size = read_n(s, sh + 224, 8)
    if strings_size < 2 or strings_size > n - strings_at:
        return 4294967295
    names_at = strings_at + strings_size
    if names_at > n or 60 > n - names_at:
        return 4294967295
    relocs_at = (names_at + 60 + 7) & 18446744073709551608
    relocs_size = read_n(s, sh + 416, 8)
    if relocs_at > sh or relocs_size != sh - relocs_at or divide24(relocs_size) * 24 != relocs_size:
        return 4294967295
    if zeroes(s, sh, 64) != 1:
        return 4294967295
    if section(s, sh + 64, 4294967297, 6, 64, text_size, 0, 16, 0) != 1:
        return 4294967295
    if section(s, sh + 128, 8589934599, 0, symbols_at, symbols_size, 8589934595, 8, 24) != 1:
        return 4294967295
    if section(s, sh + 192, 12884901903, 0, strings_at, strings_size, 0, 1, 0) != 1:
        return 4294967295
    if section(s, sh + 256, 12884901911, 0, names_at, 60, 0, 1, 0) != 1:
        return 4294967295
    if section(s, sh + 320, 4294967329, 0, names_at + 60, 0, 0, 1, 0) != 1:
        return 4294967295
    if section(s, sh + 384, 17179869233, 0, relocs_at, relocs_size, 4294967298, 8, 24) != 1:
        return 4294967295
    if zeroes(s, 64 + text_size, symbols_at - 64 - text_size) != 1 or zeroes(s, names_at + 60, relocs_at - names_at - 60) != 1:
        return 4294967295
NAMES_CHECKS
    if zeroes(s, symbols_at, 24) != 1 or read_n(s, symbols_at + 24, 8) != 281487861612544 or zeroes(s, symbols_at + 32, 16) != 1:
        return 4294967295
    imports = choose(relocs_size != 0, 2, 0)
    if count < imports + 3:
        return 4294967295
    exports = count - imports - 2
    if exports > 128 or byte(s, strings_at) != 0:
        return 4294967295
    i = 2
    pos = 1
    while i < count:
        row = symbols_at + i * 24
        if read_n(s, row, 4) != pos:
            return 4294967295
        size = name_size(s, strings_at + pos, names_at)
        if size == 0:
            return 4294967295
        j = 2
        while j < i:
            other = read_n(s, symbols_at + j * 24, 4)
            if equal(s, strings_at + pos, strings_at + other, size + 1) == 1:
                return 4294967295
            j = j + 1
        value = read_n(s, row + 8, 8)
        extent = read_n(s, row + 16, 8)
        if i < exports + 2:
            if read_n(s, row + 4, 4) != 65554 or value >= text_size or extent == 0 or extent > text_size - value or ((value | extent) & 3) != 0:
                return 4294967295
        else:
            if read_n(s, row + 4, 4) != 18 or value != 0 or extent != 0:
                return 4294967295
            if i == exports + 2:
                if size != 6 or read_n(s, strings_at + pos, 6) != 109330211561827:
                    return 4294967295
            else:
                if size != 4 or read_n(s, strings_at + pos, 4) != 1701147238:
                    return 4294967295
        pos = pos + size + 1
        i = i + 1
    if pos != strings_size:
        return 4294967295
    relcount = divide24(relocs_size)
    i = 0
    previous = 0
    while i < relcount:
        row = relocs_at + i * 24
        at = read_n(s, row, 8)
        info = read_n(s, row + 8, 8)
        sym = info >> 32
        if (at & 3) != 0 or at > text_size - 4 or (i != 0 and at <= previous):
            return 4294967295
        if (info & 4294967295) != 283 or sym < exports + 2 or sym > exports + 3 or read_n(s, row + 16, 8) != 0:
            return 4294967295
        if read_n(s, 64 + at, 4) != 2483027968:
            return 4294967295
        previous = at
        i = i + 1
    mac_count = count - 2
    mac_relocs = (320 + text_size + 7) & 18446744073709551608
    mac_symbols = mac_relocs + relcount * 8
    mac_strings = mac_symbols + mac_count * 16
    mac_string_size = (strings_size + mac_count + 7) & 18446744073709551608
    total = mac_strings + mac_string_size
    if total > 1048576 or length(o) < total or length(o) > 1048576:
        return 4294967294
    if length(w) > 1048576:
        return 4294967293
    i = 0
    while i < total:
        store(o, i, 0)
        i = i + 1
HEADER_WRITES
    write_n(o, 64, text_size, 8)
    write_n(o, 80, text_size, 8)
    write_n(o, 144, text_size, 8)
    write_n(o, 160, mac_relocs, 4)
    write_n(o, 164, relcount, 4)
    write_n(o, 192, mac_symbols, 4)
    write_n(o, 196, mac_count, 4)
    write_n(o, 200, mac_strings, 4)
    write_n(o, 204, mac_string_size, 4)
    write_n(o, 228, exports, 4)
    write_n(o, 232, exports, 4)
    write_n(o, 236, imports, 4)
    i = 0
    while i < text_size:
        store(o, 320 + i, byte(s, 64 + i))
        i = i + 1
    i = 0
    while i < relcount:
        row = relocs_at + (relcount - i - 1) * 24
        write_n(o, mac_relocs + i * 8, read_n(s, row, 8), 4)
        write_n(o, mac_relocs + i * 8 + 4, 754974720 | ((read_n(s, row + 8, 8) >> 32) - 2), 4)
        i = i + 1
    i = 0
    pos = 1
    while i < mac_count:
        row = symbols_at + (i + 2) * 24
        at = strings_at + read_n(s, row, 4)
        size = name_size(s, at, names_at)
        write_n(o, mac_symbols + i * 16, pos, 4)
        write_n(o, mac_symbols + i * 16 + 4, choose(i < exports, 271, 1), 4)
        write_n(o, mac_symbols + i * 16 + 8, read_n(s, row + 8, 8), 8)
        store(o, mac_strings + pos, 95)
        j = 0
        while j < size:
            store(o, mac_strings + pos + 1 + j, byte(s, at + j))
            j = j + 1
        pos = pos + size + 2
        i = i + 1
    return total

def divide24(value:u64) -> u64:
    result = 0
    while value >= 24:
        value = value - 24
        result = result + 1
    return result

def read_n(s:readbuf,at:u64,count:u64) -> u64:
    value = 0
    i = 0
    while i < count:
        value = value | (byte(s, at + i) << (8 * i))
        i = i + 1
    return value

def write_n(o:mutbuf,at:u64,value:u64,count:u64) -> u64:
    i = 0
    while i < count:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def section(s:readbuf,at:u64,kind:u64,flags:u64,offset:u64,size:u64,links:u64,alignment:u64,item_size:u64) -> u64:
    if read_n(s, at, 8) != kind or read_n(s, at + 8, 8) != flags or read_n(s, at + 16, 8) != 0:
        return 0
    if read_n(s, at + 24, 8) != offset or read_n(s, at + 32, 8) != size or read_n(s, at + 40, 8) != links:
        return 0
    if read_n(s, at + 48, 8) != alignment or read_n(s, at + 56, 8) != item_size:
        return 0
    return 1

def zeroes(s:readbuf,at:u64,count:u64) -> u64:
    i = 0
    while i < count:
        if byte(s, at + i) != 0:
            return 0
        i = i + 1
    return 1

def equal(s:readbuf,a:u64,b:u64,count:u64) -> u64:
    i = 0
    while i < count:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def name_size(s:readbuf,at:u64,end:u64) -> u64:
    if at >= end:
        return 0
    first = byte(s, at)
    if first != 95 and (first < 65 or first > 90) and (first < 97 or first > 122):
        return 0
    i = at + 1
    while i < end:
        c = byte(s, i)
        if c == 0:
            return i - at
        if c != 95 and (c < 65 or c > 90) and (c < 97 or c > 122) and (c < 48 or c > 57):
            return 0
        i = i + 1
    return 0
'''
 # The private exact quotient loop uses the retained author's integer subset.
 # Its callers first bind sizes to the original one-MiB input limit.
 checks=[]
 for at in range(0,len(NAMES),8):
  part=NAMES[at:at+8]
  checks.append(f"    if read_n(s, names_at + {at}, {len(part)}) != {int.from_bytes(part,'little')}:\n        return 4294967295")
 source=source.replace("NAMES_CHECKS","\n".join(checks))
 static=bytearray(320)
 struct.pack_into("<8I",static,0,0xfeedfacf,0x100000c,0,1,4,280,0,0)
 struct.pack_into("<II16sQQQQiiII",static,32,0x19,152,b"",0,0,320,0,7,7,1,0)
 struct.pack_into("<16s16sQQ8I",static,104,b"__text",b"__TEXT",0,0,320,4,0,0,0x80000400,0,0,0)
 struct.pack_into("<6I",static,184,2,24,0,0,0,0)
 struct.pack_into("<20I",static,208,11,80,*([0]*18))
 struct.pack_into("<6I",static,288,0x32,24,1,0x000b0000,0x000b0000,0)
 writes=[f"    write_n(o, {at}, {int.from_bytes(static[at:at+8],'little')}, 8)" for at in range(0,len(static),8) if any(static[at:at+8])]
 source=source.replace("HEADER_WRITES","\n".join(writes))
 return source,bytes(static)

def source_program():
 original_source,header=_original_source_program()
 original=ast.parse(original_source)
 body=original.body[0].body
 assert len(body)==97 and ast.unparse(body[39]).startswith("imports =")
 assert isinstance(body[45],ast.While) and isinstance(body[50],ast.While)
 assert isinstance(body[95],ast.While)
 dump=lambda value:ast.dump(ast.Module(body=value,type_ignores=[]),include_attributes=False)
 parse=lambda source:ast.parse(source).body
 def fn(signature,statements):
  node=ast.parse(signature+"\n    pass\n").body[0]
  node.body=copy.deepcopy(statements)
  return node
 class Failure(ast.NodeTransformer):
  def __init__(self,before,after):self.before,self.after=before,after
  def visit_Return(self,node):
   if isinstance(node.value,ast.Constant) and node.value.value==self.before:
    node.value=ast.Constant(value=self.after)
   return node
 def validator(signature,statements):
  node=fn(signature,statements)
  Failure(4294967295,0).visit(node)
  node.body+=parse("return 1")
  return node
 def restored_validator(node,prefix=0):
  restored=copy.deepcopy(node)
  assert ast.unparse(restored.body[-1])=="return 1"
  restored.body=restored.body[prefix:-1]
  Failure(0,4294967295).visit(restored)
  return restored.body
 shape=validator("def validate_shape(s:readbuf) -> u64:",body[:39])
 assert dump(restored_validator(shape))==dump(body[:39])
 symbol_loop=copy.deepcopy(body[45])
 assert len(symbol_loop.body)==11
 assert ast.unparse(symbol_loop.body[4])=="j = 2"
 assert isinstance(symbol_loop.body[5],ast.While)
 unique_body=copy.deepcopy(symbol_loop.body[4:6])
 symbol_body=copy.deepcopy(symbol_loop.body[6:9])
 assert ast.unparse(symbol_body[0])=="value = read_n(s, row + 8, 8)"
 assert ast.unparse(symbol_body[1])=="extent = read_n(s, row + 16, 8)"
 unique=validator("def unique_symbol_name(s:readbuf,symbols_at:u64,strings_at:u64,pos:u64,size:u64,i:u64) -> u64:",unique_body)
 valid=validator("def valid_symbol(s:readbuf,row:u64,strings_at:u64,pos:u64,size:u64,i:u64,exports:u64,text_size:u64) -> u64:",symbol_body)
 unique_check=parse("if unique_symbol_name(s, symbols_at, strings_at, pos, size, i) != 1:\n    return 4294967295")[0]
 valid_check=parse("if valid_symbol(s, row, strings_at, pos, size, i, exports, text_size) != 1:\n    return 4294967295")[0]
 symbol_loop.body=symbol_loop.body[:4]+[unique_check,valid_check]+symbol_loop.body[9:]
 symbol_prefix=parse("""text_size = section_read(s, 96)
symbols_at = section_read(s, 152)
strings_at = section_read(s, 216)
strings_size = section_read(s, 224)
names_at = section_read(s, 280)
count = divide24(section_read(s, 160))
relocs_size = section_read(s, 416)
""")
 symbol_segment=copy.deepcopy(body[39:45])+[symbol_loop]+copy.deepcopy(body[46:47])
 symbols=validator("def validate_symbols(s:readbuf) -> u64:",symbol_prefix+symbol_segment)
 symbol_inverse=restored_validator(symbols,len(symbol_prefix))
 restored_loop=symbol_inverse[6]
 assert ast.dump(restored_loop.body[4],include_attributes=False)==ast.dump(unique_check,include_attributes=False)
 assert ast.dump(restored_loop.body[5],include_attributes=False)==ast.dump(valid_check,include_attributes=False)
 restored_loop.body=restored_loop.body[:4]+restored_validator(unique)+restored_validator(valid)+restored_loop.body[6:]
 assert dump(symbol_inverse)==dump(body[39:47])
 reloc_prefix=parse("""text_size = section_read(s, 96)
relocs_at = section_read(s, 408)
relocs_size = section_read(s, 416)
count = divide24(section_read(s, 160))
imports = choose(relocs_size != 0, 2, 0)
exports = count - imports - 2
""")
 relocs=validator("def validate_relocations(s:readbuf) -> u64:",reloc_prefix+copy.deepcopy(body[47:51]))
 assert dump(restored_validator(relocs,len(reloc_prefix)))==dump(body[47:51])
 layout=parse("""def layout(s:readbuf,kind:u64) -> u64:
    text_size = section_read(s, 96)
    relcount = divide24(section_read(s, 416))
    mac_count = divide24(section_read(s, 160)) - 2
    mac_relocs = (320 + text_size + 7) & 18446744073709551608
    mac_symbols = mac_relocs + relcount * 8
    mac_strings = mac_symbols + mac_count * 16
    mac_string_size = (section_read(s, 224) + mac_count + 7) & 18446744073709551608
    total = mac_strings + mac_string_size
    imports = choose(relcount != 0, 2, 0)
    exports = mac_count - imports
    if kind == 0:
        return text_size
    if kind == 1:
        return relcount
    if kind == 2:
        return mac_count
    if kind == 3:
        return mac_relocs
    if kind == 4:
        return mac_symbols
    if kind == 5:
        return mac_strings
    if kind == 6:
        return mac_string_size
    if kind == 7:
        return total
    if kind == 8:
        return exports
    return imports
""")[0]
 kinds={"text_size":0,"relcount":1,"mac_count":2,"mac_relocs":3,"mac_symbols":4,"mac_strings":5,"mac_string_size":6,"total":7,"exports":8,"imports":9}
 class LayoutForward(ast.NodeTransformer):
  def visit_Name(self,node):
   if node.id in kinds and isinstance(node.ctx,ast.Load):
    return ast.Call(func=ast.Name(id="layout",ctx=ast.Load()),args=[ast.Name(id="s",ctx=ast.Load()),ast.Constant(value=kinds[node.id])],keywords=[])
   return node
 class LayoutInverse(ast.NodeTransformer):
  def visit_Call(self,node):
   if isinstance(node.func,ast.Name) and node.func.id=="layout":
    assert len(node.args)==2 and node.args[0].id=="s"
    return ast.Name(id=next(k for k,v in kinds.items() if v==node.args[1].value),ctx=ast.Load())
   return self.generic_visit(node)
 header_fn=fn("def emit_header(s:readbuf,o:mutbuf) -> u64:",body[61:89])
 LayoutForward().visit(header_fn)
 back=copy.deepcopy(header_fn);LayoutInverse().visit(back)
 assert dump(back.body)==dump(body[61:89])
 header_fn.body+=parse("return 0")
 text_prefix=parse("text_size = layout(s, 0)")
 text_fn=fn("def emit_text(s:readbuf,o:mutbuf) -> u64:",text_prefix+body[89:91]+parse("return 0"))
 assert dump(text_fn.body[len(text_prefix):-1])==dump(body[89:91])
 out_reloc_prefix=parse("relcount = layout(s, 1)\nmac_relocs = layout(s, 3)\nrelocs_at = section_read(s, 408)")
 out_relocs=fn("def emit_relocations(s:readbuf,o:mutbuf) -> u64:",out_reloc_prefix+body[91:93]+parse("return 0"))
 assert dump(out_relocs.body[len(out_reloc_prefix):-1])==dump(body[91:93])
 output_loop=copy.deepcopy(body[95])
 assert len(output_loop.body)==11
 assert isinstance(output_loop.body[8],ast.While)
 name_fn=fn("def emit_symbol_name(s:readbuf,o:mutbuf,at:u64,mac_strings:u64,pos:u64,size:u64) -> u64:",output_loop.body[6:9]+parse("return 0"))
 name_call=parse("emit_symbol_name(s, o, at, mac_strings, pos, size)")[0]
 output_loop.body=output_loop.body[:6]+[name_call]+output_loop.body[9:]
 out_symbol_prefix=parse("""symbols_at = section_read(s, 152)
strings_at = section_read(s, 216)
names_at = section_read(s, 280)
mac_count = layout(s, 2)
mac_symbols = layout(s, 4)
mac_strings = layout(s, 5)
exports = layout(s, 8)
""")
 out_symbols=fn("def emit_symbols(s:readbuf,o:mutbuf) -> u64:",out_symbol_prefix+body[93:95]+[output_loop]+parse("return 0"))
 out_symbol_inverse=copy.deepcopy(out_symbols.body[len(out_symbol_prefix):-1])
 back_loop=out_symbol_inverse[2]
 assert ast.dump(back_loop.body[6],include_attributes=False)==ast.dump(name_call,include_attributes=False)
 back_loop.body=back_loop.body[:6]+copy.deepcopy(name_fn.body[:-1])+back_loop.body[7:]
 assert dump(out_symbol_inverse)==dump(body[93:96])
 convert_prefix=parse("""if validate_shape(s) != 1:
    return 4294967295
if validate_symbols(s) != 1:
    return 4294967295
if validate_relocations(s) != 1:
    return 4294967295
total = layout(s, 7)
""")
 convert=fn("def convert(s:readbuf,o:mutbuf,w:mutbuf) -> u32:",convert_prefix+body[57:61]+parse("emit_header(s, o)\nemit_text(s, o)\nemit_relocations(s, o)\nemit_symbols(s, o)\nreturn total"))
 assert dump(convert.body[len(convert_prefix):len(convert_prefix)+4])==dump(body[57:61])
 field=parse("def section_read(s:readbuf,offset:u64) -> u64:\n    return read_n(s, read_n(s, 40, 8) + offset, 8)")[0]
 validation=[shape,symbols,unique,valid,relocs]
 for node in validation:
  assert all(not isinstance(n,ast.Call) or not isinstance(n.func,ast.Name) or n.func.id not in {"store","write_n","emit_header","emit_text","emit_relocations","emit_symbols","emit_symbol_name"} for n in ast.walk(node))
 result=ast.Module(body=[convert]+validation+[layout,header_fn,text_fn,out_relocs,out_symbols,name_fn,field]+copy.deepcopy(original.body[1:]),type_ignores=[])
 assert dump(result.body[-7:])==dump(original.body[1:])
 ast.fix_missing_locations(result)
 source=ast.unparse(result)+"\n"
 global DECOMPOSITION
 DECOMPOSITION={"retained_complete_source":original_source,"retained_source":pin(original_source.encode()),"complete_validation_ast_inverse_exact":True,"complete_output_ast_inverse_exact":True,"primitive_helper_ast_unchanged":True,"source_field_reloads_only_after_shape_validation":True,"layout_kinds":kinds,"layout_formula_scope":"same canonical sections and exact quotient after validation; no output or workspace mutation","original_native_argument_limit":16,"why":"decompose native-rejected 17-19 edge arguments without increasing the original 16-argument limit"}
 return source,header

def argument_counts(program):
 raw=render_assembly(program)
 sizes=[0 if not match.group(1).strip() else len(match.group(1).split(",")) for match in re.finditer(r"\(([^()]*)\)",raw)]
 return {"max_function_parameters":max(len(f["params"]) for f in program["functions"]),"max_block_parameters":max(len(b["params"]) for f in program["functions"] for b in f["blocks"]),"max_assembly_argument_list":max(sizes)}

def document():
 source,header=source_program()
 path=ROOT/"authoring/aarch64_darwin_executable/generate.py"
 spec=importlib.util.spec_from_file_location("darwin_executable_author",path);owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
 program=owner.document(source);program["module"]="darwin_macho_scalar_object";verify_program(program)
 counts={"functions":len(program["functions"]),"blocks":sum(len(f["blocks"]) for f in program["functions"]),"operations":sum(len(b["ops"]) for f in program["functions"] for b in f["blocks"])}
 counts.update(argument_counts(program))
 assert all(counts[key]<=16 for key in ("max_function_parameters","max_block_parameters","max_assembly_argument_list")),counts
 assert counts["functions"]<=128 and counts["blocks"]<=1536 and counts["operations"]<=8192
 return program,{"schema":"hepta.hia.darwin-macho-object-author.v2","decomposition":DECOMPOSITION,"authored_source":source,"header":pin(header),"counts":counts,"builder":pin(path.read_bytes()),"profile":"canonical ELF64 AArch64 scalar transport to Mach-O arm64 object","limits":{"input_bytes":1048576,"output_bytes":1048576,"workspace_bytes":1048576,"arguments":16,"functions":128,"blocks":1536,"operations":8192},"workspace_unused":True,"all_input_validation_precedes_output_writes":True,"text_bytes_unchanged":True,"allowed_relocations":[283],"mach_o_relocations":["ARM64_RELOC_BRANCH26"],"allowed_undefined_symbols":["calloc","free"],"native_qualified":False,"whole_delivery_qualified":False}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
 program,report=document();raw=render_assembly(program).encode();assert 0<len(raw)<=1048576
 report["assembly"]=pin(raw);report["reference"]=pin(Path(__file__).with_name("reference.py").read_bytes())
 with a.output.open("xb") as f:f.write(raw)
 with a.report.open("x") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
 print(json.dumps({"status":"PASS","assembly":pin(raw),"counts":report["counts"],"native_qualified":False}),flush=True)
if __name__=="__main__":main()
