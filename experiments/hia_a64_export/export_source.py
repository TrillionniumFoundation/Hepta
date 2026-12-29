"""An independent AArch64-to-AArch64 scalar object path for explicit Core exports."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_binding")]
import binding_source as bind
from binding_source import bulk, src, named, need, eat
from hepta import hia_arm64_scalar as host
from hepta.hia_machine_aarch64_elf import write_elf_object
from tools import generate_hia_arm64_encoding as encoding
from tools import generate_hia_arm64_object_container as container


def helpers(source, chosen, prefix):
    nodes = [f for f in ast.parse(source).body if f.name in chosen]
    need(len(nodes) == len(chosen), "machine helper selection")
    for fn in nodes:
        fn.name = prefix + fn.name
        for arg in fn.args.args:
            if arg.annotation.id == "readbuf":
                arg.annotation.id = "mutbuf"
        for call in ast.walk(fn):
            if isinstance(call, ast.Call) and call.func.id in chosen:
                call.func.id = prefix + call.func.id
    return nodes


def must(text):
    return eat(text).replace("eat(", "must(").split(" ==")[0]


# A dedicated reader accepts a single effect-free export. In the work
# buffer, [64,4096) holds the name and text, then at most 64 fixed rows.
# Symbol tables live at the ordinary named reader's offsets above 858112.
READER = f"""
def obj_request(arena:mutbuf) -> u64:
    store_word(arena, 1048544, 0)
    store_word(arena, 1048552, 0)
    if {eat('hia-asm.v1 hepta.hia.program.v8 ')}:
        if module(arena) == 1:
            if {eat('exports(')}:
                return 1
    return 0

def obj_symbol(arena:mutbuf, o:mutbuf) -> u64:
    at = load_word(arena, 1048544)
    if {eat('__')}:
        return 0
    if {eat('main)')}:
        return 0
    if {eat('start)')}:
        return 0
    if {eat('_start)')}:
        return 0
    if {eat('_init)')}:
        return 0
    if {eat('_fini)')}:
        return 0
    named_lookup(arena, o, 0, 1)
    size = load_word(arena, 1048544) - at
    if size == 0 or size > 128:
        return 0
    i = 0
    while i < size:
        store(o, 64 + i, byte(arena, at + i))
        i = i + 1
    {must(chr(41)+chr(10)+'fn ')}
    named_lookup(arena, o, 0, 0)
    {must('(')}
    return size

def obj_params(arena:mutbuf, o:mutbuf, define:u64) -> u64:
    if {eat(')')}:
        return 0
    count = 0
    while count < 6:
        index = named_lookup(arena, o, 2, define)
        {must(':')}
        kind = typ(arena)
        if index != count or (kind != 8 and kind != 32 and kind != 64):
            fail(arena)
            return 0
        declare_slot(arena, o, index, kind)
        count = count + 1
        if {eat(')')}:
            return count
        {must(',')}
    fail(arena)
    return 0

def obj_op(arena:mutbuf, o:mutbuf, start:u64, d:u64) -> u64:
    if named_lookup(arena, o, 2, 1) != d:
        return 0
    {must(':')}
    width = typ(arena)
    if width != 8 and width != 32 and width != 64:
        return 0
    {must(' = ')}
    tag = opcode(arena)
    if tag == 6:
        {must(') {"'+ 'value' +'":')}
        value = decimal(arena)
        {must('}')}
        if (width == 8 and value > 255) or (width == 32 and value > 4294967295):
            return 0
        row(o, start, tag, d, value, width, 0)
    else:
        if tag < 17 or tag > 22:
            return 0
        left = named_lookup(arena, o, 2, 0)
        {must(',')}
        right = named_lookup(arena, o, 2, 0)
        {must(')')}
        if left >= d or right >= d:
            return 0
        if load_word(o, 858112 + left * 8) != width or load_word(o, 858112 + right * 8) != width:
            return 0
        row(o, start, tag, d, 0, width, 2)
        store_word(o, start + 40, left)
        store_word(o, start + 48, right)
    declare_slot(arena, o, d, width)
    {must(chr(10))}
    return 1

def obj_read(arena:mutbuf, o:mutbuf) -> u32:
    fill_range(o, 858112, 97280, 0)
    size = obj_symbol(arena, o)
    if size == 0:
        return INVALID
    arity = obj_params(arena, o, 1)
    {must(' -> (')}
    width = typ(arena)
    if width != 8 and width != 32 and width != 64:
        return INVALID
    {must(') effects() entry(')}
    named_lookup(arena, o, 1, 1)
    {must(chr(41)+chr(10)+'block ')}
    named_lookup(arena, o, 1, 0)
    {must('(')}
    if arity != obj_params(arena, o, 0):
        return INVALID
    {must(chr(10))}
    n = 0
    while n <= 64 and load_word(arena, 1048552) == 0:
        eat(arena, 2, 8224, 0, 0, 0)
        if {eat('ret(')}:
            result = named_lookup(arena, o, 2, 0)
            {must(chr(41)+chr(10)+'end'+chr(10))}
            if load_word(arena, 1048552) != 0 or load_word(arena, 1048544) != load_word(arena, 1048568):
                return INVALID
            if result >= arity + n or load_word(o, 858112 + result * 8) != width:
                return INVALID
            return obj_finish(o, arena, size, arity, n, result, width)
        if n == 64:
            return INVALID
        if obj_op(arena, o, 4096 + n * 56, arity + n) == 0:
            return INVALID
        n = n + 1
    return INVALID
"""


EMIT = """
def obj_load(o:mutbuf, w:mutbuf, reg:u64, index:u64) -> u64:
    enc_address(o, w, (index + 1) * 8)
    enc_emit_word(o, w, 0xf9400000 | (16 << 5) | reg)
    return 0

def obj_store(o:mutbuf, w:mutbuf, index:u64, width:u64) -> u64:
    enc_normalize(o, w, 9, width)
    enc_address(o, w, (index + 1) * 8)
    enc_emit_word(o, w, 0xf9000000 | (16 << 5) | 9)
    return 0

def obj_expression(o:mutbuf, w:mutbuf, at:u64) -> u64:
    tag = load_word(o, at)
    if tag == 6:
        enc_constant(o, w, 9, load_word(o, at + 16))
    else:
        obj_load(o, w, 9, load_word(o, at + 40))
        obj_load(o, w, 10, load_word(o, at + 48))
        code = 0xca000000
        if tag == 17:
            code = 0xab000000
        if tag == 18:
            code = 0xeb000000
        if tag == 19:
            code = 0x9b007c00
        if tag == 20:
            code = 0x8a000000
        if tag == 21:
            code = 0xaa000000
        enc_emit_word(o, w, code | (10 << 16) | (9 << 5) | 9)
    obj_store(o, w, load_word(o, at + 8), load_word(o, at + 24))
    return 0

def obj_finish(o:mutbuf, w:mutbuf, size:u64, arity:u64, n:u64, result:u64, width:u64) -> u32:
    store_word(w, 0, 64 + size)
    enc_emit_word(o, w, 0xa9bf7bfd)
    enc_emit_word(o, w, 0x910003fd)
    frame = ((arity + n) * 8 + 15) & 18446744073709551600
    enc_emit_word(o, w, 0xd10003ff | (frame << 10))
    i = 0
    while i < arity:
        enc_emit_word(o, w, 0xaa0003e0 | (i << 16) | 9)
        obj_store(o, w, i, load_word(o, 858112 + i * 8))
        i = i + 1
    i = 0
    while i < n:
        obj_expression(o, w, 4096 + i * 56)
        i = i + 1
    obj_load(o, w, 0, result)
    enc_normalize(o, w, 0, width)
    enc_emit_word(o, w, 0x910003bf)
    enc_emit_word(o, w, 0xa8c17bfd)
    enc_emit_word(o, w, 0xd65f03c0)
    text = load_word(w, 0) - (64 + size)
    count = obj_elf_size(size, text)
    if count > 4096 or text > 2464:
        return INVALID
    fill_range(w, 0, count + 8, 0)
    obj_elf(o, w, size, text)
    i = 0
    while i < count:
        store(w, i, byte(w, i + 8))
        i = i + 1
    return count
"""


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    if obj_request(o) == 1:
        return obj_read(o, w)
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""")
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    compiler = src.compiler_nodes()
    names = {n.name:n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n,ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1 and len(bulk.ref.TAGS) == 42, "known opcodes")
    limit[0].comparators[0] = ast.Constant(41)
    for i, (width, arity) in enumerate(((0,5), (128,1), (0,1), (64,2), (0,3), (0,2), (0,3), (0,4)),34):
        test = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0, ast.parse(test).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower[6:6] = ast.parse(bulk.EMIT + bulk.LOWER + bulk.MOVE).body
    bind.update_compiler(compiler)
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *named.numeric_reader(), *bind.reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes(),
             *ast.parse(READER + EMIT).body,
             *helpers(encoding.SOURCE, {"constant","normalize","address","emit_word","get","put"}, "enc_"),
             *helpers(container.SOURCE, {"elf_size","elf","copy","field","section","section_names","put"}, "obj_")]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "unique bounded functions")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


BITS = {"bit.and":0x8a000000, "bit.or":0xaa000000, "bit.xor":0xca000000}


def _with_bits(doc):
    # Independently lower the verified SSA function. This extension is
    # local and leaves the public hosted producer and proof profiles alone.
    fn, = doc["functions"]
    need(not fn["effects"] and 0 <= len(fn["params"]) <= 6 and len(fn["returns"]) == 1
         and fn["returns"][0] in host.WIDTHS and len(fn["blocks"]) == 1, "one scalar block")
    block, = fn["blocks"]
    need(block["term"]["op"] == "ret" and len(block["ops"]) <= 64, "bounded scalar return")
    ops = {"int.add.wrap":0xab000000,"int.sub.wrap":0xeb000000,"int.mul.wrap":0x9b007c00,**BITS}
    for op in block["ops"]:
        need(op["op"] == "const" or op["op"] in ops, "scalar opcode")
    values = block["params"] + [op["out"][0] for op in block["ops"]]
    need(all(v["type"] in host.WIDTHS for v in values), "unsigned scalar")
    slots = {v["name"]:8*(i+1) for i,v in enumerate(values)}
    frame = (len(values)*8+15)&-16
    code = host._ScalarA64()
    code.word(0xa9bf7bfd)
    code.word(0x910003fd)
    code.word(0xd10003ff | frame << 10)
    for i,v in enumerate(block["params"]):
        code.move(9,i)
        code.normalize(9,v["type"])
        code.store(slots[v["name"]],9)
    for op in block["ops"]:
        dest, = op["out"]
        if op["op"] == "const":
            code.constant(9,op["attrs"]["value"])
        else:
            a,b = op["args"]
            code.load(9,slots[a])
            code.load(10,slots[b])
            code.word(ops[op["op"]] | (10 << 16) | (9 << 5) | 9)
        code.normalize(9,dest["type"])
        code.store(slots[dest["name"]],9)
    code.load(0,slots[block["term"]["values"][0]])
    code.normalize(0,fn["returns"][0])
    for word in (0x910003bf,0xa8c17bfd,0xd65f03c0):
        code.word(word)
    return bytes(code.data),frame


def scalar(program):
    doc = program.as_dict()
    need(program.structured_bytes is None and doc["schema"] == host.CORE_SCHEMA
         and len(doc["functions"]) == 1, "one primitive v8 function")
    fn, = doc["functions"]
    name = fn["name"]
    need(name not in host._RESERVED_EXPORTS and not name.startswith("__")
         and doc.get("exports") == [name] and program.scalar_entrypoints == frozenset({name}),
         "explicit ordinary scalar export")
    need(len(name) <= 128 and len(fn["blocks"]) == 1 and fn["blocks"][0]["params"] == fn["params"],
         "bounded symbol and matching parameters")
    if any(op["op"] in BITS for op in fn["blocks"][0]["ops"]):
        text, frame = _with_bits(doc)
    else:
        _, function, block = host._checked_scalar(program)
        text, frame = host._lower_checked_scalar_a64(function, block)
    need(0 < frame <= 560 and len(text) <= 2464, "local frame and code bound")
    symbol = {"name":name, "offset":0, "size":len(text), "global":True}
    return write_elf_object(text,[symbol],[])


def oracle(raw):
    return scalar(src.asm.assemble_program(raw))
