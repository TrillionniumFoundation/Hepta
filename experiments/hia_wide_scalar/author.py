"""Build the typed wide SysV HIA prefix. This generator never sees a target program."""
import ast
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_core_admission import source_program
from tools.generate_hia_core_json_frontend import KEYS, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

OPS = ("const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or",
       "bit.xor", "bit.not", "bool.and", "bool.or", "bool.not", "compare.eq",
       "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge", "select",
       "int.cast")

BODY = r'''
def compile_wide(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 1048576 or length(o) < 8388608:
        return BAD
    if widen(core_admission(s, o, w)) != 0:
        return BAD
    if get(o, 48) + get(w, 8) * 8 > STATE:
        return BAD
    if schema_version(w, field(w, 0, K_schema)) != 8:
        return BAD
    fns = field(w, 0, K_functions)
    public = field(w, 0, K_exports)
    if count(w, fns) < 1 or count(w, fns) > 2 or public == NONE:
        return BAD
    if count(w, public) != count(w, fns):
        return BAD
    put(o, PC, CODE)
    put(o, ERROR, 0)
    fn = child(w, fns)
    i = 0
    while fn != NONE:
        # Restore this function's validated namespace for definition lookups.
        put(o, 96, (i + 1) << 32)
        name = field(w, fn, K_name)
        if same_text(w, name, item(w, public, i)) == 0:
            return BAD
        if byte(w, get(w, 64 + name * 56 + 24)) == 95:
            return BAD
        if text_is(w, name, L_main) != 0 or text_is(w, name, L_start) != 0:
            return BAD
        put(o, OFFSETS + i * 8, get(o, PC) - CODE)
        if function_code(s, o, w, fn) == 0 or get(o, ERROR) != 0:
            return BAD
        fn = next_node(w, fn)
        i = i + 1
    size = get(o, PC) - CODE
    put(o, OFFSETS + i * 8, size)
    if size == 0 or size > 131072:
        return BAD
    fill_range(o, 0, 135168, 0)
    i = 0
    while i < size:
        store(o, 64 + i, byte(o, CODE + i))
        i = i + 1
    return elf(o, w, public, size)

def function_code(s:readbuf, o:mutbuf, w:mutbuf, fn:u64) -> u64:
    if count(w, field(w, fn, K_effects)) != 0 or field(w, fn, K_return_loans) != NONE:
        return 0
    results = field(w, fn, K_returns)
    if count(w, results) != 1 or type_id(w, child(w, results)) != 7:
        return 0
    blocks = field(w, fn, K_blocks)
    if count(w, blocks) != 1:
        return 0
    block = child(w, blocks)
    params = field(w, block, K_params)
    if count(w, params) == 0 or count(w, params) > 128:
        return 0
    if same_parameters(w, field(w, fn, K_params), params) == 0:
        return 0
    ops = field(w, block, K_ops)
    if count(w, ops) + count(w, params) > 768:
        return 0
    # Two bounded downward steps touch every intervening stack page.
    ins(o, 7, 0x00001000ec8148)
    ins(o, 4, 0x002404c6)
    ins(o, 7, 0x00000800ec8148)
    ins(o, 4, 0x002404c6)
    arg = child(w, params)
    index = 0
    while arg != NONE:
        if value_type(w, arg) != 7:
            return 0
        if index == 0:
            ins(o, 2, 0xf889)
        elif index == 1:
            ins(o, 2, 0xf089)
        elif index == 2:
            ins(o, 2, 0xd089)
        elif index == 3:
            ins(o, 2, 0xc889)
        elif index == 4:
            ins(o, 3, 0xc08944)
        elif index == 5:
            ins(o, 3, 0xc88944)
        else:
            ins(o, 3, 0x24848b)
            ins(o, 4, 6152 + (index - 6) * 8)
        save_slot(o, arg, index)
        index = index + 1
        arg = next_node(w, arg)
    inst = child(w, ops)
    while inst != NONE:
        if lower(s, w, o, inst, index) == 0:
            return 0
        index = index + 1
        inst = next_node(w, inst)
    term = field(w, block, K_term)
    if text_is(w, field(w, term, K_op), L_ret) == 0:
        return 0
    result = child(w, field(w, term, K_values))
    load_slot(o, definition(w, o, result), index, 0)
    ins(o, 7, 0x00001800c48148)
    ins(o, 1, 0xc3)
    return 1

def save_slot(o:mutbuf, dest:u64, index:u64) -> u64:
    put(o, rec(o, dest) + 96, index + 1)
    ins(o, 4, 0x24848948)
    return ins(o, 4, index * 8)

def load_slot(o:mutbuf, node:u64, limit:u64, reg:u64) -> u64:
    if node == NONE:
        put(o, ERROR, 1)
        return 0
    slot = get(o, rec(o, node) + 96)
    if slot == 0 or slot > limit:
        put(o, ERROR, 1)
        return 0
    ins(o, 4, 0x24848b48 | (reg << 19))
    return ins(o, 4, (slot - 1) * 8)

def ins(o:mutbuf, width:u64, word:u64) -> u64:
    at = get(o, PC)
    if at < CODE or at + width > CODE + 131072:
        put(o, ERROR, 1)
        return 0
    i = 0
    while i < width:
        store(o, at + i, (word >> (8 * i)) & 255)
        i = i + 1
    put(o, PC, at + width)
    return 0

def lower(s:readbuf, w:mutbuf, o:mutbuf, inst:u64, index:u64) -> u64:
    op = opcode(w, field(w, inst, K_op))
    out = field(w, inst, K_out)
    if op == 0 or count(w, out) != 1:
        return 0
    dest = child(w, out)
    typ = value_type(w, dest)
    if typ != 7 and typ != 8 and typ != 11:
        return 0
    attrs = field(w, inst, K_attrs)
    if op == 1:
        literal_node = child(w, attrs)
        if typ == 11 or kind(w, literal_node) != 3:
            return 0
        at = get(w, 64 + literal_node * 56 + 24)
        stop = at + count(w, literal_node)
        imm = 0
        while at < stop:
            digit = byte(s, at) - 48
            if digit > 9:
                return 0
            imm = imm * 10 + digit
            at = at + 1
        ins(o, 2, 0xb848)
        ins(o, 8, imm)
    else:
        nargs = count(w, field(w, inst, K_args))
        if nargs == 0 or nargs > 3:
            return 0
        load_slot(o, argument(w, o, inst, 0), index, 0)
        if nargs >= 2:
            load_slot(o, argument(w, o, inst, 1), index, 1)
        if nargs == 3:
            load_slot(o, argument(w, o, inst, 2), index, 2)
        if op == 19:
            if cast_mode(w, child(w, attrs)) != 2:
                return 0
        else:
            arithmetic(o, op)
    # Canonical zero extension in every 64-bit slot. Boolean operations are normalized.
    if typ == 7:
        ins(o, 2, 0xc089)
    save_slot(o, dest, index)
    return 1
'''

BODY += "\ndef opcode(w:mutbuf, node:u64) -> u64:\n"
for i, name in enumerate(OPS, 1):
    BODY += f"    if text_is(w, node, {', '.join(map(str, packed(name)))}) != 0:\n        return {i}\n"
BODY += "    return 0\n"

# Operands live in rax, rcx and rdx. The only signed multiply used here takes
# the low 64 bits, which are identical to the corresponding unsigned product.
ENCODING = ["48 01 c8", "48 29 c8", "48 0f af c1", "48 21 c8", "48 09 c8",
            "48 31 c8", "48 f7 d0", "48 21 c8", "48 09 c8", "83 f0 01"]
ENCODING += [f"48 39 c8 0f {cc} c0 0f b6 c0" for cc in ("94","95","92","96","97","93")]
ENCODING += ["48 85 c0 48 0f 45 d1 48 89 d0"]
BODY += "\ndef arithmetic(o:mutbuf, op:u64) -> u64:\n"
for i, code in enumerate(ENCODING, 2):
    BODY += f"    if op == {i}:\n"
    raw = bytes.fromhex(code)
    for p in range(0, len(raw), 8):
        segment = raw[p:p+8]
        BODY += f"        ins(o, {len(segment)}, {int.from_bytes(segment, 'little')})\n"
    BODY += "        return 0\n"
BODY += "    put(o, ERROR, 1)\n    return 0\n"

CONTAINER = r'''
def write_name(o:mutbuf, w:mutbuf, name:u64, pos:u64) -> u64:
    i = 0
    at = get(w, 64 + name * 56 + 24)
    while i < count(w, name):
        store(o, pos + i, byte(w, at + i))
        i = i + 1
    return 0

def elf(o:mutbuf, w:mutbuf, exports:u64, size:u64) -> u32:
    symbols = (64 + size + 7) & 0xfffffffffffffff8
    symbytes = 24 * (1 + count(w, exports))
    strings = symbols + symbytes
    cursor = 1
    i = 0
    while i < count(w, exports):
        name = item(w, exports, i)
        record = symbols + 24 * (i + 1)
        begin = get(o, OFFSETS + i * 8)
        stop = get(o, OFFSETS + i * 8 + 8)
        store_word(o, record, cursor | (18 << 32) | (1 << 48))
        store_word(o, record + 8, begin)
        store_word(o, record + 16, stop - begin)
        write_name(o, w, name, strings + cursor)
        cursor = cursor + count(w, name) + 1
        i = i + 1
    names = strings + cursor
    sections(o, names)
    table = (names + NAMES_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (62 << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (7 << 32) | (5 << 48))
    section(o, table, 1, TEXT, 1, 6, 64, size, 0, 16, 0)
    section(o, table, 2, RELA, 4, 0, symbols, 0, 3 | (1 << 32), 8, 24)
    section(o, table, 3, SYMTAB, 2, 0, symbols, symbytes, 4 | (1 << 32), 8, 24)
    section(o, table, 4, STRTAB, 3, 0, strings, cursor, 0, 1, 0)
    section(o, table, 5, SHSTRTAB, 3, 0, names, NAMES_SIZE, 0, 1, 0)
    section(o, table, 6, STACK, 1, 0, names + NAMES_SIZE, 0, 0, 1, 0)
    return table + 448

def section(o:mutbuf, at:u64, index:u64, name:u64, kind:u64, flags:u64, begin:u64, extent:u64, links:u64, align:u64, stride:u64) -> u64:
    pos = at + index * 64
    store_word(o, pos, name | (kind << 32))
    store_word(o, pos + 8, flags)
    store_word(o, pos + 24, begin)
    store_word(o, pos + 32, extent)
    store_word(o, pos + 40, links)
    store_word(o, pos + 48, align)
    store_word(o, pos + 56, stride)
    return 0

'''

SYMBOLS = dict(TEXT=".text", RELA=".rela.text", SYMTAB=".symtab", STRTAB=".strtab",
               SHSTRTAB=".shstrtab", STACK=".note.GNU-stack")
NAMES = ("\0" + "\0".join(SYMBOLS.values()) + "\0").encode()
BODY += CONTAINER + "\ndef sections(o:mutbuf, at:u64) -> u64:\n"
for i in range(0, len(NAMES), 8):
    BODY += f"    store_word(o, at + {i}, {int.from_bytes(NAMES[i:i+8], 'little')})\n"
BODY += "    return 0\n"
S = 7 * 1048576
VALUES = {"BAD": 0xffffffff, "NONE": 2**64-1, "NAMES_SIZE": len(NAMES),
          "STATE": S, "PC": S, "ERROR": S+8, "OFFSETS": S+16, "CODE": S+1024,
          **{k: NAMES.index(v.encode()+b"\0") for k, v in SYMBOLS.items()},
          **{"K_" + name: 1 << i for i, name in enumerate(KEYS)}}


class Literals(ast.NodeTransformer):
    def visit_Name(self, node):
        return ast.Constant(VALUES[node.id]) if node.id in VALUES else node

    def visit_Call(self, node):
        self.generic_visit(node)
        if node.func.id == "text_is" and isinstance(node.args[-1], ast.Name):
            label = node.args.pop().id
            assert label.startswith("L_")
            node.args.extend(ast.Constant(v) for v in packed(label[2:]))
        return node


def author():
    old = (ROOT / "examples/hia_bootstrap/core_admission.hepta").read_bytes()
    assert sha256(old).hexdigest() == "24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3"
    original = ast.parse(source_program()).body
    assert len(original) == 76 and original[0].name == "core_admission"
    helpers = Literals().visit(ast.parse(BODY)).body
    all_nodes = [helpers[0], *original[1:], original[0], *helpers[1:]]
    names = {fn.name: f"f{i}" for i, fn in enumerate(all_nodes)}
    assert len(names) == len(all_nodes)
    signatures = {fn.name: ([a.annotation.id for a in fn.args.args], fn.returns.id) for fn in all_nodes}
    functions = []
    total = total_scalar_functions(all_nodes)
    for fn in helpers:
        b = Builder(fn, names, signatures, total)
        b.statements(fn.body)
        functions.append(dict(name=names[fn.name], params=[b.param(p) for p in b.params],
                              returns=[b.returns], effects=["read", "write", "trap"],
                              entry="b0", blocks=b.blocks))
    doc = assemble_program(old).as_dict()
    doc["module"] = "selfhost_exec"
    doc["schema"] = "hepta.hia.program.v9"
    doc["functions"][0]["name"] = "f76"
    doc["functions"] = functions + doc["functions"]
    optimized = compact_authoring_cfg(doc)
    doc["functions"][:len(helpers)] = optimized["functions"][:len(helpers)]
    full = render_assembly(doc)
    unchanged = old.decode().split("\n", 1)[1].replace("fn f0(", "fn f76(", 1)
    assert full.endswith(unchanged)
    return full


if __name__ == "__main__":
    sys.stdout.write(author())
