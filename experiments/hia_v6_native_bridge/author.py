"""Optional regeneration of the checked-in HIA prefix. Never reads test inputs."""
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

OPS = ("const", "int.cast", "int.neg.checked", "int.add.checked", "int.sub.checked",
       "int.div.checked", "int.rem.checked", "compare.ge", "compare.gt", "compare.ne",
       "compare.lt", "bool.and", "bool.or", "select")
HEADER = b'{"schema":"hepta.hia.program.v6",'
SOURCE = '''
def bridge(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 33 or n > 65536 or length(o) < n:
        return BAD
    if prefix(s) == 0:
        return BAD
    if widen(core_admission(s, o, w)) != 0:
        return BAD
    if schema_version(w, field(w, 0, K_schema)) != 6:
        return BAD
    if scalar_graph(w) == 0:
        return BAD
    i = 0
    while i < n:
        store(o, i, byte(s, i))
        i = i + 1
    store(o, 30, 56)
    return n

def scalar_graph(w:mutbuf) -> u64:
    fns = field(w, 0, K_functions)
    exports = field(w, 0, K_exports)
    if count(w, fns) != 1 or count(w, exports) != 1:
        return 0
    if text_is(w, child(w, exports), L_target) == 0:
        return 0
    fn = child(w, fns)
    params = field(w, fn, K_params)
    if count(w, params) != 2:
        return 0
    p = child(w, params)
    while p != NONE:
        if text_is(w, field(w, p, K_type), L_i32) == 0:
            return 0
        p = next_node(w, p)
    returns = field(w, fn, K_returns)
    if count(w, returns) != 1 or text_is(w, child(w, returns), L_i32) == 0:
        return 0
    effects = field(w, fn, K_effects)
    if count(w, effects) != 1 or text_is(w, child(w, effects), L_trap) == 0:
        return 0
    if field(w, fn, K_return_loans) != NONE:
        return 0
    block = child(w, field(w, fn, K_blocks))
    while block != NONE:
        if scalar_list(w, field(w, block, K_params)) == 0:
            return 0
        ins = child(w, field(w, block, K_ops))
        while ins != NONE:
            if scalar_op(w, field(w, ins, K_op)) == 0:
                return 0
            if scalar_list(w, field(w, ins, K_out)) == 0:
                return 0
            ins = next_node(w, ins)
        term = field(w, field(w, block, K_term), K_op)
        if text_is(w, term, L_jump) == 0 and text_is(w, term, L_branch) == 0 and text_is(w, term, L_ret) == 0:
            return 0
        block = next_node(w, block)
    return 1

def scalar_list(w:mutbuf, array:u64) -> u64:
    p = child(w, array)
    while p != NONE:
        t = field(w, p, K_type)
        if text_is(w, t, L_i32) == 0 and text_is(w, t, L_i64) == 0 and text_is(w, t, L_bool) == 0:
            return 0
        p = next_node(w, p)
    return 1

def octet_group(s:readbuf, start:u64, expect:u64) -> u64:
    i = 0
    while i < 8:
        if byte(s, start + i) != (expect & 255):
            return 0
        expect = expect >> 8
        i = i + 1
    return 1

def prefix(s:readbuf) -> u64:
'''
for offset in range(0, 32, 8):
    pattern = int.from_bytes(HEADER[offset:offset + 8], "little")
    SOURCE += f"    if octet_group(s, {offset}, {pattern}) == 0:\n        return 0\n"
SOURCE += "    return choose(byte(s, 32) == 44, 1, 0)\n\ndef scalar_op(w:mutbuf, op:u64) -> u64:\n"
SOURCE += "    allowed = 0\n"
for op in OPS:
    SOURCE += f"    allowed = allowed | text_is(w, op, {', '.join(map(str, packed(op)))})\n"
SOURCE += "    return allowed\n"

VALUES = {"BAD": 0xffffffff, "NONE": (1 << 64) - 1,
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
    helpers = Literals().visit(ast.parse(SOURCE)).body
    all_nodes = [helpers[0], *original[1:], original[0], *helpers[1:]]
    names = {fn.name: f"f{i}" for i, fn in enumerate(all_nodes)}
    signatures = {fn.name: ([a.annotation.id for a in fn.args.args], fn.returns.id) for fn in all_nodes}
    functions = []
    for fn in helpers:
        b = Builder(fn, names, signatures, total_scalar_functions(all_nodes))
        b.statements(fn.body)
        functions.append(dict(name=names[fn.name], params=[b.param(p) for p in b.params],
                              returns=[b.returns], effects=["read", "write", "trap"],
                              entry="b0", blocks=b.blocks))
    doc = assemble_program(old).as_dict()
    doc["module"] = "selfhost_exec"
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
