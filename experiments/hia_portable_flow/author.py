"""Optional typed source for the native flow backend prefix. No fixture inputs."""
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

# IDs 12..17 correspond in order to the six unsigned comparisons.
OPS = ("const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or",
       "bit.xor", "bit.not", "bool.and", "bool.or", "bool.not", "compare.eq",
       "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge", "select")

BODY = r'''
def compile_flow(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) <= 8 or length(s) > 65536 or length(o) < 1048576:
        return BAD
    target = load_word(s, 0)
    if target != X86 and target != ARM and target != ANDROID and target != MAC and target != IOS:
        return BAD
    if widen(core_admission(s, o, w)) != 0:
        return BAD
    # Keep the entire symbol/definition arena intact until all relocations resolve.
    if get(o, 48) + get(w, 8) * 8 > STATE:
        return BAD
    version = schema_version(w, field(w, 0, K_schema))
    if version != 8 and version != 9:
        return BAD
    fns = field(w, 0, K_functions)
    public = field(w, 0, K_exports)
    if count(w, fns) != 1 or public == NONE or count(w, public) != 1:
        return BAD
    fn = child(w, fns)
    name = field(w, fn, K_name)
    if count(w, name) > 63 or same_text(w, child(w, public), name) == 0:
        return BAD
    first = byte(w, get(w, 64 + name * 56 + 24))
    if first == 95 or text_is(w, name, L_main) != 0 or text_is(w, name, L_start) != 0:
        return BAD
    if count(w, field(w, fn, K_effects)) != 0 or field(w, fn, K_return_loans) != NONE:
        return BAD
    params = field(w, fn, K_params)
    results = field(w, fn, K_returns)
    if count(w, params) > 6 or count(w, results) != 1 or type_id(w, child(w, results)) != 7:
        return BAD
    p = child(w, params)
    while p != NONE:
        if value_type(w, p) != 7:
            return BAD
        p = next_node(w, p)
    blocks = field(w, fn, K_blocks)
    if count(w, blocks) > 16 or index_graph(w, o, blocks) == 0:
        return BAD
    fill_range(o, STATE, 65536, 0)
    put(o, PC, CODE)
    put(o, X64, choose(target == X86, 1, 0))
    entry_id = symbol(w, o, field(w, fn, K_entry), 2, 0, 0)
    prologue(w, o, get(o, get(o, 32) + entry_id * 32))
    if entry_id != 0:
        fix(o, entry_id)
    block = child(w, blocks)
    index = 0
    while block != NONE:
        put(o, LABEL + index * 8, get(o, PC))
        ins = child(w, field(w, block, K_ops))
        while ins != NONE:
            if lower(s, w, o, ins) == 0:
                return BAD
            ins = next_node(w, ins)
        if finish_block(w, o, field(w, block, K_term)) == 0:
            return BAD
        index = index + 1
        block = next_node(w, block)
    end = get(o, PC)
    if get(o, ERROR) != 0 or end <= CODE or end > CODE + 8192:
        return BAD
    if target != X86 and end > CODE + 4096:
        return BAD
    if relocate(o, count(w, blocks)) == 0:
        return BAD
    # Admission has finished. Only the high part of o and the decoded name in w remain live.
    fill_range(o, 0, 16384, 0)
    apple = target == MAC or target == IOS
    start = choose(apple, 320, 64)
    i = 0
    while i < end - CODE:
        store(o, start + i, byte(o, CODE + i))
        i = i + 1
    if apple:
        return macho(o, w, name, start + i, choose(target == MAC, 1, 2), choose(target == MAC, 13, 16))
    return elf(o, w, name, start + i, choose(target == X86, 62, 183))

def index_graph(w:mutbuf, o:mutbuf, blocks:u64) -> u64:
    # Stack slots 0..15 are staging for simultaneous edge moves. Slots 16..143 are SSA.
    slot = 16
    moves = 0
    block = child(w, blocks)
    while block != NONE:
        params = field(w, block, K_params)
        if count(w, params) > 12:
            return 0
        p = child(w, params)
        while p != NONE:
            typ = value_type(w, p)
            if typ != 7 and typ != 11:
                return 0
            put(o, rec(o, p) + 96, slot)
            slot = slot + 1
            p = next_node(w, p)
        ins = child(w, field(w, block, K_ops))
        while ins != NONE:
            out = field(w, ins, K_out)
            if count(w, out) != 1:
                return 0
            dest = child(w, out)
            typ = value_type(w, dest)
            if typ != 7 and typ != 11:
                return 0
            put(o, rec(o, dest) + 96, slot)
            slot = slot + 1
            ins = next_node(w, ins)
        term = field(w, block, K_term)
        op = field(w, term, K_op)
        if text_is(w, op, L_jump) != 0:
            moves = moves + count(w, field(w, term, K_args))
        elif text_is(w, op, L_branch) != 0:
            moves = moves + count(w, field(w, field(w, term, K_then), K_args))
            moves = moves + count(w, field(w, field(w, term, K_else), K_args))
        elif text_is(w, op, L_ret) == 0:
            return 0
        if slot > 144 or moves > 40:
            return 0
        block = next_node(w, block)
    return 1

def slot_id(o:mutbuf, node:u64) -> u64:
    if node == NONE:
        put(o, ERROR, 1)
        return 16
    slot = get(o, rec(o, node) + 96)
    if slot < 16 or slot >= 144:
        put(o, ERROR, 1)
        return 16
    return slot

def write_at(o:mutbuf, at:u64, n:u64, word:u64) -> u64:
    if at < CODE or at + n > CODE + 8192:
        put(o, ERROR, 1)
        return 0
    i = 0
    while i < n:
        store(o, at + i, (word >> (8 * i)) & 255)
        i = i + 1
    return 0

def ins(o:mutbuf, width:u64, word:u64) -> u64:
    pc = get(o, PC)
    write_at(o, pc, width, word)
    put(o, PC, pc + width)
    return 0

def memory(o:mutbuf, store_bit:u64, reg:u64, slot:u64) -> u64:
    if slot >= 144:
        put(o, ERROR, 1)
        return 0
    if get(o, X64) != 0:
        if reg >= 8:
            ins(o, 1, 0x44)
        ins(o, 3, choose(store_bit == 1, 0x248489, 0x24848b) | ((reg & 7) << 11))
        ins(o, 4, slot * 4)
    else:
        ins(o, 4, choose(store_bit == 1, 0xb90003e0, 0xb94003e0) | reg | (slot << 10))
    return 0

def prologue(w:mutbuf, o:mutbuf, block:u64) -> u64:
    x = get(o, X64)
    if x != 0:
        ins(o, 3, 0xec8148)
        ins(o, 4, 576)
    else:
        ins(o, 4, 0xd10003ff | (576 << 10))
    p = child(w, field(w, block, K_params))
    i = 0
    while p != NONE:
        reg = choose(x != 0, (0x090801020607 >> (8 * i)) & 255, i)
        memory(o, 1, reg, slot_id(o, p))
        i = i + 1
        p = next_node(w, p)
    return 0

def lower(s:readbuf, w:mutbuf, o:mutbuf, inst:u64) -> u64:
    op = opcode(w, field(w, inst, K_op))
    if op == 0:
        return 0
    dest = child(w, field(w, inst, K_out))
    x = get(o, X64)
    reg = choose(x != 0, 0, 9)
    if op == 1:
        literal_node = child(w, field(w, inst, K_attrs))
        if value_type(w, dest) != 7 or kind(w, literal_node) != 3:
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
        if x != 0:
            ins(o, 1, 0xb8)
            ins(o, 4, imm)
        else:
            ins(o, 4, 0x52800009 | ((imm & 65535) << 5))
            ins(o, 4, 0x72a00009 | ((imm >> 16) << 5))
    else:
        args = field(w, inst, K_args)
        p = child(w, args)
        i = 0
        while p != NONE:
            if i >= 3:
                return 0
            memory(o, 0, reg + i, slot_id(o, definition(w, o, p)))
            i = i + 1
            p = next_node(w, p)
        if x != 0:
            xop(o, op)
        else:
            aop(o, op)
    memory(o, 1, reg, slot_id(o, dest))
    return 1

def fix(o:mutbuf, dest:u64) -> u64:
    i = get(o, FIXES)
    if i >= 33 or dest >= 16:
        put(o, ERROR, 1)
        return 0
    if get(o, X64) != 0:
        ins(o, 1, 0xe9)
    put(o, PATCH + i * 16, get(o, PC))
    put(o, PATCH + i * 16 + 8, dest)
    put(o, FIXES, i + 1)
    ins(o, 4, 0)
    return 0

def relocate(o:mutbuf, n:u64) -> u64:
    i = 0
    while i < get(o, FIXES):
        pc = get(o, PATCH + i * 16)
        dest = get(o, PATCH + i * 16 + 8)
        if dest >= n:
            return 0
        label = get(o, LABEL + dest * 8)
        if label < CODE or label >= get(o, PC) or pc < CODE or pc + 4 > get(o, PC):
            return 0
        if get(o, X64) != 0:
            write_at(o, pc, 4, 4294967296 + label - pc - 4)
        else:
            write_at(o, pc, 4, 0x14000000 | (((268435456 + label - pc) >> 2) & 0x3ffffff))
        i = i + 1
    return choose(get(o, ERROR) == 0, 1, 0)

def branch_args(w:mutbuf, o:mutbuf, edge_node:u64) -> u64:
    target = symbol(w, o, field(w, edge_node, K_target), 2, 0, 0)
    if target >= 16:
        put(o, ERROR, 1)
        return 0
    block = get(o, get(o, 32) + target * 32)
    reg = choose(get(o, X64) != 0, 0, 9)
    arg = child(w, field(w, edge_node, K_args))
    i = 0
    while arg != NONE:
        memory(o, 0, reg, slot_id(o, definition(w, o, arg)))
        memory(o, 1, reg, i)
        i = i + 1
        arg = next_node(w, arg)
    p = child(w, field(w, block, K_params))
    i = 0
    while p != NONE:
        memory(o, 0, reg, i)
        memory(o, 1, reg, slot_id(o, p))
        i = i + 1
        p = next_node(w, p)
    fix(o, target)
    return 0

def finish_block(w:mutbuf, o:mutbuf, term:u64) -> u64:
    op = field(w, term, K_op)
    x = get(o, X64)
    if text_is(w, op, L_ret) != 0:
        result = child(w, field(w, term, K_values))
        memory(o, 0, 0, slot_id(o, definition(w, o, result)))
        if x != 0:
            ins(o, 3, 0xc48148)
            ins(o, 4, 576)
            ins(o, 1, 0xc3)
        else:
            ins(o, 4, 0x910003ff | (576 << 10))
            ins(o, 4, 0xd65f03c0)
    elif text_is(w, op, L_jump) != 0:
        branch_args(w, o, term)
    elif text_is(w, op, L_branch) != 0:
        cond = field(w, term, K_cond)
        memory(o, 0, choose(x != 0, 0, 9), slot_id(o, definition(w, o, cond)))
        if x != 0:
            ins(o, 4, 0x840fc085)
        pc = get(o, PC)
        ins(o, 4, 0)
        branch_args(w, o, field(w, term, K_then))
        if x != 0:
            write_at(o, pc, 4, get(o, PC) - pc - 4)
        else:
            write_at(o, pc, 4, 0x34000009 | (((get(o, PC) - pc) >> 2) << 5))
        branch_args(w, o, field(w, term, K_else))
    else:
        return 0
    return 1
'''

# Operands live in eax/ecx/edx or w9/w10/w11. Every operation writes its first register.
A64 = [0x0b0a0129, 0x4b0a0129, 0x1b0a7d29, 0x0a0a0129, 0x2a0a0129, 0x4a0a0129,
       0x2a2903e9, 0x0a0a0129, 0x2a0a0129, 0x52000129]
ARM_CC = [0x1a9f17e9, 0x1a9f07e9, 0x1a9f27e9, 0x1a9f87e9, 0x1a9f97e9, 0x1a9f37e9]
X86 = ["01 c8", "29 c8", "0f af c1", "21 c8", "09 c8", "31 c8", "f7 d0",
       "21 c8", "09 c8", "83 f0 01"]
X86_CC = ["94", "95", "92", "96", "97", "93"]
BODY += "\ndef opcode(w:mutbuf, node:u64) -> u64:\n"
for i, name in enumerate(OPS, 1):
    BODY += f"    if text_is(w, node, {', '.join(map(str, packed(name)))}) != 0:\n        return {i}\n"
BODY += "    return 0\n"
BODY += "\ndef aop(o:mutbuf, op:u64) -> u64:\n"
for i, word in enumerate(A64+ARM_CC, 2):
    BODY += f"    if op == {i}:\n"
    if i >= 12:
        BODY += "        ins(o, 4, 0x6b0a013f)\n"
    BODY += f"        return ins(o, 4, {word})\n"
BODY += "    ins(o, 4, 0x7100013f)\n    return ins(o, 4, 0x1a8b1149)\n"
BODY += "\ndef xop(o:mutbuf, op:u64) -> u64:\n"
for i, raw in enumerate(X86 + ["39 c8 0f "+cc+" c0 0f b6 c0" for cc in X86_CC], 2):
    opbytes = bytes.fromhex(raw)
    BODY += f"    if op == {i}:\n        return ins(o, {len(opbytes)}, {int.from_bytes(opbytes,'little')})\n"
# test eax,eax / cmovne edx,ecx / mov eax,edx
BODY += "    return ins(o, 7, 0xd089d1450fc085)\n"

CONTAINER = r'''
def write_name(o:mutbuf, w:mutbuf, name:u64, pos:u64) -> u64:
    i = 0
    at = get(w, 64 + name * 56 + 24)
    while i < count(w, name):
        store(o, pos + i, byte(w, at + i))
        i = i + 1
    return 0

def elf(o:mutbuf, w:mutbuf, name:u64, end:u64, machine:u64) -> u32:
    size = end - 64
    symbols = (end + 7) & 0xfffffffffffffff8
    strings = symbols + 96
    names = strings + 5 + count(w, name)
    sections(o, names)
    table = (names + NAMES_SIZE + 7) & 0xfffffffffffffff8
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 1 | (machine << 16) | (1 << 32))
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, (64 << 16) | (7 << 32) | (5 << 48))
    store_word(o, symbols + 24, (3 << 32) | (1 << 48))
    store_word(o, symbols + 48, 1 | (1 << 48))
    store_word(o, symbols + 72, 4 | (18 << 32) | (1 << 48))
    store_word(o, symbols + 88, size)
    if machine == 183:
        store_word(o, strings, ARM_NAMES)
    else:
        store_word(o, strings, X86_NAMES)
    write_name(o, w, name, strings + 4)
    section(o, table, 1, TEXT, 1, 6, 64, size, 0, 16, 0)
    section(o, table, 2, RELA, 4, 0, symbols, 0, 3 | (1 << 32), 8, 24)
    section(o, table, 3, SYMTAB, 2, 0, symbols, 96, 4 | (3 << 32), 8, 24)
    section(o, table, 4, STRTAB, 3, 0, strings, 5 + count(w, name), 0, 1, 0)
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

def macho(o:mutbuf, w:mutbuf, name:u64, end:u64, platform:u64, minimum:u64) -> u32:
    size = end - 320
    symbols = (end + 7) & 0xfffffffffffffff8
    strings = symbols + 16
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, size)
    store_word(o, 72, 320)
    store_word(o, 80, size)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, APPLE_TEXT)
    store_word(o, 120, APPLE_SEG)
    store_word(o, 144, size)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 160, symbols)
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    store_word(o, 192, platform | (minimum << 48))
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 216, symbols | (1 << 32))
    store_word(o, 224, strings | ((count(w, name) + 3) << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 248, 1 << 32)
    store_word(o, 256, 1)
    store_word(o, symbols, 1 | (15 << 32) | (1 << 40))
    store(o, strings + 1, 95)
    write_name(o, w, name, strings + 2)
    return strings + count(w, name) + 3
'''

SYMBOLS = dict(TEXT=".text", RELA=".rela.text", SYMTAB=".symtab", STRTAB=".strtab",
               SHSTRTAB=".shstrtab", STACK=".note.GNU-stack")
NAMES = ("\0" + "\0".join(SYMBOLS.values()) + "\0").encode()
BODY += CONTAINER + "\ndef sections(o:mutbuf, at:u64) -> u64:\n"
for i in range(0, len(NAMES), 8):
    BODY += f"    store_word(o, at + {i}, {int.from_bytes(NAMES[i:i+8], 'little')})\n"
BODY += "    return 0\n"
WORDS = dict(X86=b"x86_64g\n", ARM=b"linux64\n", ANDROID=b"android\n", MAC=b"macos13\n",
             IOS=b"ios16.0\n", ARM_NAMES=b"\0$x\0", X86_NAMES=b"\0.L\0",
             APPLE_TEXT=b"__text", APPLE_SEG=b"__TEXT")
S = 983040
VALUES = {"BAD": 0xffffffff, "NONE": 2**64-1, "NAMES_SIZE": len(NAMES),
          "STATE": S, "PC": S, "X64": S+8, "FIXES": S+16, "ERROR": S+24,
          "LABEL": S+128, "PATCH": S+512, "CODE": S+2048,
          **{k: NAMES.index(v.encode()+b"\0") for k, v in SYMBOLS.items()},
          **{k: int.from_bytes(v, "little") for k, v in WORDS.items()},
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
    return full[:-len(unchanged)]


if __name__ == "__main__":
    sys.stdout.write(author())
