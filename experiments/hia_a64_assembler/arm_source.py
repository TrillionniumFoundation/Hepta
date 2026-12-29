"""Author the checked-in HIA program and independently compare its AArch64 products."""
from __future__ import annotations

import ast
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / name) for name in
                ("hia_assembler_android", "hia_v9_arm64", "hia_a64_cold", "hia_agent_audit")] + [str(ROOT)]
import caller
import qualify as v9
import run_cold as driver
from authoring import authoring
from hepta import hia_agent_assembly as asm
from tools import generate_hia_assembly_v2_frontend as front

cold, layout = driver.cold, driver.layout
compose, need = cold.compose, cold.need

# The HIA expander writes canonical text to o. Its last 32 bytes then
# become the three reader cursors and the exact logical text length.
# w holds the resulting SSA packet and the compiler's disjoint scratch.
ENTRY = """
def assemble(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 1048576 or length(o) != 1048576:
        return NO_SPACE
    n = widen(v2_expand(s, o, w))
    if n == 0 or n > 1048544:
        return INVALID
    store_word(o, 1048568, n)
    k = widen(read(o, w))
    if k > 858112:
        return INVALID
    store_word(w, 1048568, k)
    m = widen(compile(w, o))
    if m == 0 or m > 786432 or (m & 3) != 0:
        return INVALID
"""


def reader_nodes():
    """Collapse the source and the three cursor slots without aliased Core arguments."""
    nodes = compose.reader_input()
    # v1 authoring has two spaces before an instruction. The unmodified
    # v2 expander trims the line. Consume this optional indentation only.
    spaces = [n for n in ast.walk(nodes[0]) if isinstance(n, ast.Call)
              and n.func.id == "must" and n.args[2].value == 2 and n.args[3].value == 0x2020]
    need(len(spaces) == 1, "numbered instruction indentation")
    spaces[0].func.id = "eat"
    signatures = {fn.name: [arg.arg for arg in fn.args.args] for fn in nodes}
    both = {k: args.index("w") for k, args in signatures.items() if "s" in args and "w" in args}

    class Regions(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name in both:
                del node.args.args[both[node.name]]
            for a in node.args.args:
                if a.arg in ("s", "w"):
                    a.arg = "arena"
                    a.annotation.id = "mutbuf"
            return self.generic_visit(node)

        def visit_Name(self, node):
            if node.id in ("s", "w"):
                node.id = "arena"
            return node

        def visit_BinOp(self, node):
            if isinstance(node.op, ast.Sub) and ast.unparse(node) == "length(s) - load_word(s, 32)":
                return ast.Constant(0)
            return self.generic_visit(node)

        def visit_Call(self, node):
            key = node.func.id
            if key in both:
                del node.args[both[key]]
            if key == "length" and node.args[0].id == "w":
                return ast.Constant(24)
            if key in ("load_word", "store_word"):
                buf = node.args[0].id
                if buf == "s":
                    need(key == "load_word" and node.args[1].value == 32, "framed source length")
                    node.args[1] = ast.Constant(1048568)
                elif buf == "w":
                    index = node.args[1].value
                    need(index in (0, 8, 16), "reader cursor")
                    node.args[1] = ast.Constant(1048544 + index)
            return self.generic_visit(node)

    return [Regions().visit(n) for n in nodes]


def frontend_nodes():
    """Give the original expander's internal names a private prefix."""
    nodes = ast.parse(front.source_program()).body
    table = {fn.name: "v2_" + fn.name for fn in nodes}
    for fn in nodes:
        fn.name = table[fn.name]
        for item in ast.walk(fn):
            if isinstance(item, ast.Call):
                item.func.id = table.get(item.func.id, item.func.id)
    return nodes


def statements():
    """Use the Android filter's checked read/write loops with one HIA call."""
    rows = caller.program()
    begin = rows.index(("label", "received", 0, 0))
    end = rows.index(("label", "write", 0, 0))
    body = rows[:begin + 1]

    def address(d, addr):
        body.append(("movz", d, 0, addr & 65535))
        if addr >> 16:
            body.append(("movk", d, 1, addr >> 16))

    address(0, caller.SOURCE)
    body.append(("add_i", 1, 19, 0))
    address(2, caller.OUTPUT)
    address(3, caller.CAP)
    address(4, caller.CORE_WORK)
    address(5, caller.CAP)
    address(9, caller.TEXT)
    body.append(("blr", 9, 0, 0))
    body.append(("cmp_i", 0, 0, 0))
    body.append(("skip", 1, 0, 0))
    body.append(("jump", "success", 0, 0))
    address(10, caller.CAP)
    body.append(("cmp", 0, 10, 0))
    body.append(("skip", 9, 0, 0))
    body.append(("jump", "invalid", 0, 0))
    body.append(("add_i", 19, 0, 0))
    address(20, caller.OUTPUT)
    address(21, 8)
    return body + rows[end:]


def runtime_nodes():
    ops = statements()
    labels = [d for op, d, _, _ in ops if op == "label"]
    need(len(labels) == len(set(labels)), "unique branch targets")
    records = []
    for op, d, a, b in ops:
        if op in ("label", "jump", "call"):
            d = labels.index(d)
        else:
            need(d != 18, "reserved platform register")
        need(all(type(x) is int and 0 <= x < 65536 for x in (d, a, b)), "instruction field")
        records.append((cold.TAGS.index(op) << 48) | (d << 32) | (a << 16) | b)
    text = ["def runtime(o:mutbuf, w:mutbuf) -> u64:"]
    for row in records:
        text.append(f"    ins(o, w, {row})")
    text.append("    return 0")
    return ast.parse("\n".join(text)).body


def compiler_nodes():
    # The x86 bootstrap and the ARM backend accept up to 16 and 64
    # parameters per block respectively. Read the four header words
    # after slot validation to keep them out of the inner loop's live set.
    nodes = compose.compiler_input()
    index = next(n for n in nodes if n.name == "index_rows")
    body = next(n.body for n in index.body if isinstance(n, ast.While))
    loads = body[1:5]
    need([n.targets[0].id for n in loads] == ["tag", "d", "imm", "width"]
         and all(n.value.func.id == "load_word" for n in loads), "index header")
    end = next(i for i, n in enumerate(body) if isinstance(n, ast.While))
    need(not any(isinstance(node, ast.Call) and node.func.id != "load_word"
                 for stmt in body[5:end + 1] for node in ast.walk(stmt)), "read-only slot check")
    body[1:end + 1] = body[5:end + 1] + loads
    return nodes


def assembly(edited=False):
    # Keep the original compiler's ELF placement, headers, and branch fixups.
    startup = ENTRY + cold.START[cold.START.index("    used = 8192 + m"):]
    nodes = [*ast.parse(startup).body, *ast.parse(compose.MAIN).body[1:3],
             *frontend_nodes(), *reader_nodes(), *compiler_nodes(),
             *ast.parse(cold.ASSEMBLE).body, *runtime_nodes()]
    need(len(nodes) == len({node.name for node in nodes}), "unique functions")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return cold.author.source(edited=edited, text=code, module="selfhost_exec")


def oracle(raw, edited=False):
    """Use the independent Core encoder, original ELF layout and operand checker."""
    unit = driver.wide.admit(raw)
    code = driver.n.encoding.reference(unit, edited=edited)
    rows = statements()
    labels = {}
    pc = 240
    for op, d, _, _ in rows:
        if op == "label":
            need(d not in labels, "label")
            labels[d] = pc
        else:
            pc += 4
    need(pc <= 8192, "entry overlaps text")
    startup = bytearray()
    for op, d, a, b in rows:
        if op != "label":
            startup.extend(pack("<I", layout.statement(op, d, a, b, 240 + len(startup), labels)))
    image, _ = layout.expected(code)
    return image[:240] + bytes(startup).ljust(8192 - 240, b"\x00") + image[8192:]


def compact(raw):
    program = asm.assemble_program(raw)
    _, v2, _ = authoring(program, asm)
    data = v2.encode()
    need(asm.assemble_program(data).sha256 == program.sha256, "compact syntax identity")
    return data
