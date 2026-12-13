"""Author native Core/explicit-plan admission and exact HIALFV01 projection.

Python authors source only. The HIA image parses both JSON subjects, validates
the complete closed primitive leaf domain, canonicalizes and hashes the actual
Core bytes, and binds every explicit register before publishing the frame.
The existing leaf producer owns interference checks and machine/ELF emission.
No Worker profile is enabled here.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import MAX_BYTES, MAX_DEPTH, MAX_NODES, _RESERVED_FUNCTIONS
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS
from hepta import hia_scalar_leaf_protocol as wire
from tools.generate_hia_json_decode import source_program as decoder_source
from tools.generate_hia_json_canonical import SOURCE as canonical_source
from tools.generate_hia_worker_install_bind import sha_functions
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE = "examples/hia_bootstrap/scalar_leaf_input.hepta"
INPUT_BYTES = 2 * MAX_BYTES + 3
OUTPUT_BYTES = 16 << 20
ARENA_BYTES = 64 << 20
WORKSPACE_BYTES = ARENA_BYTES + 16384
NAMES = ARENA_BYTES
META = ARENA_BYTES + 544
FRAME = ARENA_BYTES + 1024
SHA_STATE = ARENA_BYTES + 8192
HASH_OUTPUT = MAX_BYTES
NONE = (1 << 64) - 1
KEYS = (
    "schema", "module", "functions", "exports", "name", "params", "returns",
    "effects", "entry", "blocks", "return_loans", "id", "ops", "term", "op",
    "args", "out", "attrs", "type", "values", "value", "profile", "core_sha256",
    "value_registers",
)
LITERALS = {
    "u8": "u8", "ret": "ret", "plan_schema": wire.PLAN_SCHEMA,
    "profile": wire.PROFILE, "rdx": "rdx", "r8": "r8", "r9": "r9",
    **{"v" + str(i): "hepta.hia.program.v" + str(i) for i in range(1, 9)},
    **{"op" + str(code): name for name, code in wire.OPCODES.items()},
}

PROJECT = r'''
def project(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < OUTPUT_BYTES or length(w) < WORKSPACE_BYTES:
        return ABI
    if length(s) > INPUT_BYTES:
        return BAD
    put(o, 48, NODE_LIMIT)
    put(o, 56, DEPTH_LIMIT)
    decoded_size = widen(decode_json(s, w, o))
    if decoded_size >= 4294967292:
        return decoded_size
    if decoded_size > ARENA_BYTES or kind(w, 0) != 5 or count(w, 0) != 2:
        return BAD
    core = child(w, 0)
    plan = next_node(w, core)
    if get(w, 64 + core * 72 + 64) > MAX_BYTES or get(w, 64 + plan * 72 + 64) > MAX_BYTES:
        return BAD
    if check_plan(w, plan) == 0 or check_core(s, w, core) == 0:
        return BAD
    canonical_size = widen(canonical_subtree(s, o, w, core))
    if canonical_size > MAX_BYTES:
        return BAD
    digest_mut(o, w, 0, canonical_size, HASH_OUTPUT)
    hash_node = get(w, META + 56)
    hash_start = get(w, 64 + hash_node * 72 + 24)
    i = 0
    while i < 32:
        value = byte(o, HASH_OUTPUT + i)
        if byte(w, hash_start + i * 2) != hex_digit(value >> 4):
            return BAD
        if byte(w, hash_start + i * 2 + 1) != hex_digit(value & 15):
            return BAD
        i = i + 1
    name = get(w, META + 40)
    size = 64 + get(w, META + 16) * 64 + count(w, name)
    i = 0
    while i < size:
        store(o, i, byte(w, FRAME + i))
        i = i + 1
    return size

def check_plan(w:mutbuf, plan:u64) -> u64:
    if shape(w, plan, K_schema | K_profile | K_core_sha256 | K_value_registers) == 0:
        return 0
    if text_is(w, field(w, plan, K_schema), L_plan_schema) == 0:
        return 0
    if text_is(w, field(w, plan, K_profile), L_profile) == 0:
        return 0
    digest = field(w, plan, K_core_sha256)
    mapping = field(w, plan, K_value_registers)
    if kind(w, digest) != 4 or count(w, digest) != 64 or kind(w, mapping) != 6:
        return 0
    start = get(w, 64 + digest * 72 + 24)
    i = 0
    while i < 64:
        value = byte(w, start + i)
        if (value < 48 or value > 57) and (value < 97 or value > 102):
            return 0
        i = i + 1
    put(w, META + 48, plan)
    put(w, META + 56, digest)
    put(w, META + 64, mapping)
    return 1

def check_core(s:readbuf, w:mutbuf, core:u64) -> u64:
    required = K_schema | K_module | K_functions
    exports = field(w, core, K_exports)
    if exports != NONE:
        required = required | K_exports
    if shape(w, core, required) == 0 or ident(w, field(w, core, K_module)) == 0:
        return 0
    version = core_version(w, field(w, core, K_schema))
    functions = field(w, core, K_functions)
    if version == 0 or kind(w, functions) != 5 or count(w, functions) != 1:
        return 0
    fn = child(w, functions)
    if check_signature(w, fn, version) == 0:
        return 0
    name = get(w, META + 40)
    if exports != NONE:
        if kind(w, exports) != 5 or count(w, exports) > 1:
            return 0
        if count(w, exports) == 1 and text_equal(w, child(w, exports), name) == 0:
            return 0
    block = child(w, field(w, fn, K_blocks))
    if shape(w, block, K_id | K_params | K_ops | K_term) == 0:
        return 0
    entry = field(w, fn, K_entry)
    block_name = field(w, block, K_id)
    if ident(w, block_name) == 0 or text_equal(w, entry, block_name) == 0:
        return 0
    parameter = one_parameter(w, field(w, block, K_params))
    if parameter == NONE or text_equal(w, parameter, get(w, META + 24)) == 0:
        return 0
    ops = field(w, block, K_ops)
    if kind(w, ops) != 5 or count(w, ops) > MAX_OPS:
        return 0
    nops = count(w, ops)
    if count(w, get(w, META + 64)) != nops + 1:
        return 0
    put(w, META + 8, ops)
    put(w, META + 16, nops)
    put(w, NAMES, parameter)
    i = 0
    while i < 64 + nops * 64:
        put(w, FRAME + i, 0)
        i = i + 8
    input_register = map_register(w, parameter)
    if input_register == NONE:
        return 0
    put(w, FRAME, MAGIC)
    put(w, FRAME + 8, 1)
    put(w, FRAME + 16, nops)
    put(w, FRAME + 32, count(w, name))
    put(w, FRAME + 40, input_register)
    if check_operations(s, w, ops) == 0:
        return 0
    term = field(w, block, K_term)
    if shape(w, term, K_op | K_values) == 0 or text_is(w, field(w, term, K_op), L_ret) == 0:
        return 0
    values = field(w, term, K_values)
    if kind(w, values) != 5 or count(w, values) != 1:
        return 0
    returned = value_id(w, child(w, values), nops + 1)
    if returned == NONE:
        return 0
    put(w, META + 32, returned)
    put(w, FRAME + 24, returned)
    start = get(w, 64 + name * 72 + 24)
    i = 0
    while i < count(w, name):
        store(w, FRAME + 64 + nops * 64 + i, byte(w, start + i))
        i = i + 1
    return 1

def check_signature(w:mutbuf, fn:u64, version:u64) -> u64:
    required = K_name | K_params | K_returns | K_effects | K_entry | K_blocks
    loans = field(w, fn, K_return_loans)
    if loans != NONE:
        if version != 8 or kind(w, loans) != 5 or count(w, loans) != 1 or kind(w, child(w, loans)) != 0:
            return 0
        required = required | K_return_loans
    if shape(w, fn, required) == 0:
        return 0
    name = field(w, fn, K_name)
    if ident(w, name) == 0 or reserved(w, name) != 0 or ident(w, field(w, fn, K_entry)) == 0:
        return 0
    parameter = one_parameter(w, field(w, fn, K_params))
    returns = field(w, fn, K_returns)
    effects = field(w, fn, K_effects)
    blocks = field(w, fn, K_blocks)
    if parameter == NONE or kind(w, returns) != 5 or count(w, returns) != 1:
        return 0
    if text_is(w, child(w, returns), L_u8) == 0:
        return 0
    if kind(w, effects) != 5 or count(w, effects) != 0:
        return 0
    if kind(w, blocks) != 5 or count(w, blocks) != 1:
        return 0
    put(w, META, fn)
    put(w, META + 24, parameter)
    put(w, META + 40, name)
    return 1

def check_operations(s:readbuf, w:mutbuf, ops:u64) -> u64:
    node = child(w, ops)
    index = 1
    while node != NONE:
        if shape(w, node, K_op | K_args | K_out | K_attrs) == 0:
            return 0
        opcode = operation(w, field(w, node, K_op))
        if opcode == 0:
            return 0
        name = one_parameter(w, field(w, node, K_out))
        if name == NONE or value_id(w, name, index) != NONE:
            return 0
        arguments = field(w, node, K_args)
        arity = 2
        if opcode == 1:
            arity = 0
        if opcode == 8:
            arity = 1
        if kind(w, arguments) != 5 or count(w, arguments) != arity:
            return 0
        lhs = 0
        rhs = 0
        if arity > 0:
            first = child(w, arguments)
            lhs = value_id(w, first, index)
            if lhs == NONE:
                return 0
            if arity == 2:
                rhs = value_id(w, next_node(w, first), index)
                if rhs == NONE:
                    return 0
        attrs = field(w, node, K_attrs)
        literal = 0
        if opcode == 1:
            if shape(w, attrs, K_value) == 0:
                return 0
            literal = u8_literal(s, w, field(w, attrs, K_value))
            if literal == NONE:
                return 0
        else:
            if shape(w, attrs, 0) == 0:
                return 0
        register = map_register(w, name)
        if register == NONE:
            return 0
        put(w, NAMES + index * 8, name)
        record = FRAME + index * 64
        put(w, record, opcode)
        put(w, record + 8, register)
        put(w, record + 16, lhs)
        put(w, record + 24, rhs)
        put(w, record + 32, literal)
        index = index + 1
        node = next_node(w, node)
    return 1

def one_parameter(w:mutbuf, params:u64) -> u64:
    if kind(w, params) != 5 or count(w, params) != 1:
        return NONE
    param = child(w, params)
    if shape(w, param, K_name | K_type) == 0:
        return NONE
    name = field(w, param, K_name)
    if ident(w, name) == 0 or text_is(w, field(w, param, K_type), L_u8) == 0:
        return NONE
    return name

def value_id(w:mutbuf, name:u64, defined:u64) -> u64:
    if ident(w, name) == 0:
        return NONE
    i = 0
    while i < defined:
        if text_equal(w, name, get(w, NAMES + i * 8)) != 0:
            return i
        i = i + 1
    return NONE

def map_register(w:mutbuf, name:u64) -> u64:
    node = child(w, get(w, META + 64))
    start = get(w, 64 + name * 72 + 24)
    size = count(w, name)
    while node != NONE:
        record = 64 + node * 72
        if span_equal(w, start, size, get(w, record + 40), get(w, record + 48)) != 0:
            if text_is(w, node, L_rdx) != 0:
                return 2
            if text_is(w, node, L_r8) != 0:
                return 8
            if text_is(w, node, L_r9) != 0:
                return 9
            return NONE
        node = next_node(w, node)
    return NONE

def u8_literal(s:readbuf, w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 3:
        return NONE
    record = 64 + node * 72
    start = get(w, record + 24)
    size = get(w, record + 32)
    if size == 2 and byte(s, start) == 45 and byte(s, start + 1) == 48:
        return 0
    if size == 0 or size > 3:
        return NONE
    value = 0
    i = 0
    while i < size:
        ch = byte(s, start + i)
        if ch < 48 or ch > 57:
            return NONE
        value = value * 10 + ch - 48
        i = i + 1
    if value > 255:
        return NONE
    return value

def ident(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4:
        return 0
    size = count(w, node)
    if size == 0 or size > 128:
        return 0
    start = get(w, 64 + node * 72 + 24)
    if size >= 6:
        if byte(w, start) == 95 and byte(w, start + 1) == 95 and byte(w, start + 2) == 104 and byte(w, start + 3) == 105 and byte(w, start + 4) == 97 and byte(w, start + 5) == 95:
            return 0
    i = 0
    while i < size:
        ch = byte(w, start + i)
        valid = ch == 95 or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122)
        if i != 0 and ch >= 48 and ch <= 57:
            valid = True
        if valid == False:
            return 0
        i = i + 1
    return 1

def kind(w:mutbuf, node:u64) -> u64:
    if node >= get(w, 8):
        return NONE
    return get(w, 64 + node * 72)

def count(w:mutbuf, node:u64) -> u64:
    if node >= get(w, 8):
        return NONE
    return get(w, 64 + node * 72 + 32)

def child(w:mutbuf, node:u64) -> u64:
    tag = kind(w, node)
    if tag != 5 and tag != 6:
        return NONE
    return get(w, 64 + node * 72 + 24)

def next_node(w:mutbuf, node:u64) -> u64:
    if node >= get(w, 8):
        return NONE
    return get(w, 64 + node * 72 + 16)

def field(w:mutbuf, node:u64, key:u64) -> u64:
    if kind(w, node) != 6:
        return NONE
    item = child(w, node)
    while item != NONE:
        if key_id(w, item) == key:
            return item
        item = next_node(w, item)
    return NONE

def shape(w:mutbuf, node:u64, expected:u64) -> u64:
    if kind(w, node) != 6:
        return 0
    mask = 0
    item = child(w, node)
    while item != NONE:
        key = key_id(w, item)
        if key == 0:
            return 0
        mask = mask | key
        item = next_node(w, item)
    return choose(mask == expected, 1, 0)

def text_equal(w:mutbuf, left:u64, right:u64) -> u64:
    if kind(w, left) != 4 or kind(w, right) != 4:
        return 0
    return span_equal(w, get(w, 64 + left * 72 + 24), count(w, left), get(w, 64 + right * 72 + 24), count(w, right))

def span_equal(w:mutbuf, left:u64, nl:u64, right:u64, nr:u64) -> u64:
    if nl != nr:
        return 0
    i = 0
    while i < nl:
        if byte(w, left + i) != byte(w, right + i):
            return 0
        i = i + 1
    return 1

def text_is(w:mutbuf, node:u64, n:u64, a:u64, b:u64, c:u64, d:u64, e:u64, f:u64) -> u64:
    if kind(w, node) != 4:
        return 0
    return same(w, get(w, 64 + node * 72 + 24), count(w, node), n, a, b, c, d, e, f)

def same(w:mutbuf, start:u64, size:u64, n:u64, a:u64, b:u64, c:u64, d:u64, e:u64, f:u64) -> u64:
    if size != n:
        return 0
    i = 0
    while i < size:
        word = a
        if i >= 8:
            word = b
        if i >= 16:
            word = c
        if i >= 24:
            word = d
        if i >= 32:
            word = e
        if i >= 40:
            word = f
        if byte(w, start + i) != ((word >> ((i & 7) * 8)) & 255):
            return 0
        i = i + 1
    return 1
'''

def _packed(value):
    raw = value.encode("ascii")
    if len(raw) > 48:
        raise ValueError("closed leaf literal exceeds its six-word table")
    return (len(raw), *(int.from_bytes(raw[i:i + 8], "little") for i in range(0, 48, 8)))

def _canonical_nodes():
    nodes = ast.parse(canonical_source).body
    entry = nodes[0]
    if entry.name != "canonical_json":
        raise ValueError("canonical entry changed")
    starts = [i for i, stmt in enumerate(entry.body)
              if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
              and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "put"
              and ast.unparse(stmt.value) == "put(w, 56, 0)"]
    if len(starts) != 1:
        raise ValueError("canonical subtree cursor boundary changed")
    entry.name = "canonical_subtree"
    entry.args.args.append(ast.arg(arg="root", annotation=ast.Name(id="u64", ctx=ast.Load())))
    entry.body = ast.parse(
        "put(w, 64 + root * 72 + 8, 18446744073709551615)\n"
        "put(w, 64 + root * 72 + 16, 18446744073709551615)"
    ).body + entry.body[starts[0]:]
    initial = [stmt for stmt in entry.body if isinstance(stmt, ast.Assign)
               and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)
               and stmt.targets[0].id == "node"]
    if len(initial) != 1 or ast.unparse(initial[0].value) != "0":
        raise ValueError("canonical initial node changed")
    initial[0].value = ast.Name(id="root", ctx=ast.Load())
    entry.body[-1:-1] = ast.parse(f"if get(w, 56) > {MAX_BYTES}:\n    return {wire.BAD}").body
    class Stride(ast.NodeTransformer):
        def visit_BinOp(self, node):
            node = self.generic_visit(node)
            if isinstance(node.op, ast.Mult) and isinstance(node.right, ast.Constant) and node.right.value == 56:
                node.right = ast.Constant(72)
            return node
    result = []
    for fn in nodes:
        if fn.name == "next_node":
            continue
        if fn.name == "append_byte":
            fn.body = ast.parse(f"""index = get(w, 56)
if index < {MAX_BYTES}:
    store(o, index, value)
put(w, 56, index + 1)
return 0""").body
        result.append(Stride().visit(fn))
    return result

def _sha_nodes():
    nodes = ast.parse(sha_functions()).body
    class PrivateState(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id in {"byte", "store", "word_load"}
                    and isinstance(node.args[0], ast.Name) and node.args[0].id == "w"):
                node.args[1] = ast.BinOp(ast.Constant(SHA_STATE - 4096), ast.Add(), node.args[1])
            return node
    by_name = {node.name: node for node in nodes}
    pending, reached = ["digest_mut"], set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
        reached.add(name)
        pending.extend(call.func.id for call in ast.walk(by_name[name])
                       if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                       and call.func.id in by_name)
    return [PrivateState().visit(fn) for fn in nodes if fn.name in reached]

def source_program():
    constants = {"K_" + key: 1 << i for i, key in enumerate(KEYS)}
    constants.update(INPUT_BYTES=INPUT_BYTES, OUTPUT_BYTES=OUTPUT_BYTES, ARENA_BYTES=ARENA_BYTES,
                     WORKSPACE_BYTES=WORKSPACE_BYTES, NAMES=NAMES, META=META, FRAME=FRAME,
                     HASH_OUTPUT=HASH_OUTPUT, MAX_BYTES=MAX_BYTES, MAX_OPS=wire.MAX_OPS,
                     NODE_LIMIT=2 * MAX_NODES + 1, DEPTH_LIMIT=MAX_DEPTH + 1,
                     NONE=NONE, MAGIC=wire.MAGIC, BAD=wire.BAD, ABI=wire.ABI)
    literals = {"L_" + key: _packed(value) for key, value in LITERALS.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    args.append(arg)
            node.args = args
            return node
        def visit_Name(self, node):
            return ast.copy_location(ast.Constant(constants[node.id]), node) if node.id in constants else node
    definitions = [PROJECT]
    keys = ["def key_id(w:mutbuf, node:u64) -> u64:",
            "    start = get(w, 64 + node * 72 + 40)", "    size = get(w, 64 + node * 72 + 48)"]
    for i, key in enumerate(KEYS):
        keys.extend(["    if same(w, start, size, " + ", ".join(map(str, _packed(key))) + ") != 0:",
                     "        return " + str(1 << i)])
    keys.append("    return 0")
    definitions.append("\n".join(keys))
    version = ["def core_version(w:mutbuf, node:u64) -> u64:"]
    for i in range(1, 9):
        version.extend([f"    if text_is(w, node, L_v{i}) != 0:", f"        return {i}"])
    version.append("    return 0")
    definitions.append("\n".join(version))
    operation = ["def operation(w:mutbuf, node:u64) -> u64:"]
    for code in wire.OPCODES.values():
        operation.extend([f"    if text_is(w, node, L_op{code}) != 0:", f"        return {code}"])
    operation.append("    return 0")
    definitions.append("\n".join(operation))
    reserved = ["def reserved(w:mutbuf, node:u64) -> u64:"]
    for value in sorted(_RESERVED_FUNCTIONS | _RESERVED_EXPORTS):
        reserved.extend(["    if text_is(w, node, " + ", ".join(map(str, _packed(value))) + ") != 0:",
                         "        return 1"])
    reserved.append("    return 0")
    definitions.append("\n".join(reserved))
    body = Expand().visit(ast.parse("\n\n".join(definitions))).body
    decoder = decoder_source(wire_spans=True)
    boundary = "length(s) > 8388608"
    if decoder.count(boundary) != 2:
        raise ValueError("JSON parser transport admission changed")
    # Pair transport only: every exact decoded Core/plan subject span remains
    # <= MAX_BYTES. Closed admission does not expand either subject's domain.
    decoder = decoder.replace(boundary, f"length(s) > {INPUT_BYTES}")
    body += ast.parse(decoder).body + _canonical_nodes() + _sha_nodes()
    if len(body) > 128 or len({fn.name for fn in body}) != len(body):
        raise ValueError("leaf input author exceeds unchanged function identity/capacity domain")
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[]))) + "\n"

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    result = compact_authoring_cfg({"schema": "hepta.hia.program.v9", "module": "scalar_leaf_input",
                                   "functions": functions})
    blocks = [block for fn in result["functions"] for block in fn["blocks"]]
    if len(blocks) > 1536 or sum(len(block["ops"]) for block in blocks) > 8192:
        raise ValueError("leaf input author exceeds unchanged compiler graph domain")
    if max(len(fn["blocks"]) for fn in result["functions"]) > 256:
        raise ValueError("leaf input author exceeds unchanged per-function block domain")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / SOURCE
    raw = render_assembly(document()).encode()
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("scalar leaf input source differs")
    else:
        path.write_bytes(raw)
        path.chmod(0o644)
    print(SOURCE, len(raw))

if __name__ == "__main__":
    main()
