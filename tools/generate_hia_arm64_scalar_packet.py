"""Author a native name-preserving packet for the finite ARM scalar lowerer.

The image reads Core JSON itself and emits HIALOW01 original-field records.
Semantic Core admission, scalar target admission and the lowerer's independent
packet checks remain required. This image does not assign SSA slots or emit A64.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_json_decode import source_program as decoder_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

KEYS = (
    "schema", "module", "functions", "exports", "name", "params", "returns",
    "effects", "entry", "blocks", "return_loans", "id", "ops", "term", "op",
    "args", "out", "attrs", "values", "type", "value",
)
LITERALS = {
    "schema": "hepta.hia.program.v8", "u8": "u8", "u32": "u32", "u64": "u64",
    "ret": "ret", "const": "const", "add": "int.add.wrap",
    "sub": "int.sub.wrap", "mul": "int.mul.wrap",
}

PACKET_SOURCE = r'''
def pack_core(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 30432 or length(w) < 128:
        return 4294967293
    # Decoder output is w; o is private parser scratch until validation ends.
    # Keep the Core limits fixed, independent of untrusted workspace contents.
    put(o, 48, 262144)
    put(o, 56, 64)
    status = widen(decode_json(s, w, o))
    if status >= 4294967292:
        return status
    if pk_validate(s, w) != 1:
        return 4294967291
    return pk_emit(s, o, w)

def pk_validate(s:readbuf, w:mutbuf) -> u64:
    fields = K_schema | K_module | K_functions
    exports = pk_field(w, 0, K_exports)
    if exports != 18446744073709551615:
        fields = fields | K_exports
        if pk_kind(w, exports) != 5 or pk_count(w, exports) != 1:
            return 0
    if pk_shape(w, 0, fields) != 1:
        return 0
    if pk_text(w, pk_field(w, 0, K_schema), L_schema) != 1:
        return 0
    if pk_name(w, pk_field(w, 0, K_module)) != 1:
        return 0
    functions = pk_field(w, 0, K_functions)
    if pk_kind(w, functions) != 5 or pk_count(w, functions) != 1:
        return 0
    fn = pk_child(w, functions)
    fields = K_name | K_params | K_returns | K_effects | K_entry | K_blocks
    loans = pk_field(w, fn, K_return_loans)
    if loans != 18446744073709551615:
        fields = fields | K_return_loans
        if pk_kind(w, loans) != 5 or pk_count(w, loans) != 1:
            return 0
        if pk_kind(w, pk_child(w, loans)) != 0:
            return 0
    if pk_shape(w, fn, fields) != 1:
        return 0
    name = pk_field(w, fn, K_name)
    if pk_name(w, name) != 1:
        return 0
    if exports != 18446744073709551615:
        if pk_equal_text(w, name, pk_child(w, exports)) != 1:
            return 0
    parameters = pk_field(w, fn, K_params)
    returns = pk_field(w, fn, K_returns)
    effects = pk_field(w, fn, K_effects)
    blocks = pk_field(w, fn, K_blocks)
    if pk_parameters(w, parameters) != 1:
        return 0
    if pk_kind(w, returns) != 5 or pk_count(w, returns) != 1:
        return 0
    if pk_width(w, pk_child(w, returns)) == 0:
        return 0
    if pk_kind(w, effects) != 5 or pk_count(w, effects) != 0:
        return 0
    if pk_kind(w, blocks) != 5 or pk_count(w, blocks) != 1:
        return 0
    block = pk_child(w, blocks)
    if pk_shape(w, block, K_id | K_params | K_ops | K_term) != 1:
        return 0
    entry = pk_field(w, fn, K_entry)
    if pk_name(w, entry) != 1 or pk_equal_text(w, entry, pk_field(w, block, K_id)) != 1:
        return 0
    block_params = pk_field(w, block, K_params)
    if pk_parameters(w, block_params) != 1:
        return 0
    if pk_count(w, parameters) != pk_count(w, block_params):
        return 0
    left = pk_child(w, parameters)
    right = pk_child(w, block_params)
    while left != 18446744073709551615:
        if pk_equal_text(w, pk_field(w, left, K_name), pk_field(w, right, K_name)) != 1:
            return 0
        if pk_width(w, pk_field(w, left, K_type)) != pk_width(w, pk_field(w, right, K_type)):
            return 0
        left = pk_next(w, left)
        right = pk_next(w, right)
    ops = pk_field(w, block, K_ops)
    if pk_kind(w, ops) != 5 or pk_count(w, ops) > 64:
        return 0
    if pk_count(w, block_params) + pk_count(w, ops) == 0:
        return 0
    item = pk_child(w, ops)
    while item != 18446744073709551615:
        if pk_operation(s, w, item) != 1:
            return 0
        item = pk_next(w, item)
    term = pk_field(w, block, K_term)
    if pk_shape(w, term, K_op | K_values) != 1:
        return 0
    if pk_text(w, pk_field(w, term, K_op), L_ret) != 1:
        return 0
    values = pk_field(w, term, K_values)
    if pk_kind(w, values) != 5 or pk_count(w, values) != 1:
        return 0
    return pk_name(w, pk_child(w, values))

def pk_parameters(w:mutbuf, array:u64) -> u64:
    if pk_kind(w, array) != 5 or pk_count(w, array) > 6:
        return 0
    item = pk_child(w, array)
    while item != 18446744073709551615:
        if pk_shape(w, item, K_name | K_type) != 1:
            return 0
        if pk_name(w, pk_field(w, item, K_name)) != 1:
            return 0
        if pk_width(w, pk_field(w, item, K_type)) == 0:
            return 0
        item = pk_next(w, item)
    return 1

def pk_operation(s:readbuf, w:mutbuf, item:u64) -> u64:
    if pk_shape(w, item, K_op | K_args | K_out | K_attrs) != 1:
        return 0
    opcode = pk_opcode(w, pk_field(w, item, K_op))
    args = pk_field(w, item, K_args)
    out = pk_field(w, item, K_out)
    attrs = pk_field(w, item, K_attrs)
    if opcode == 0 or pk_kind(w, args) != 5 or pk_kind(w, out) != 5:
        return 0
    if pk_count(w, out) != 1:
        return 0
    result = pk_child(w, out)
    if pk_shape(w, result, K_name | K_type) != 1:
        return 0
    width = pk_width(w, pk_field(w, result, K_type))
    if width == 0 or pk_name(w, pk_field(w, result, K_name)) != 1:
        return 0
    if opcode == 1:
        if pk_count(w, args) != 0 or pk_shape(w, attrs, K_value) != 1:
            return 0
        return pk_uint_ok(s, w, pk_field(w, attrs, K_value), width)
    if pk_count(w, args) != 2 or pk_shape(w, attrs, 0) != 1:
        return 0
    left = pk_child(w, args)
    right = pk_next(w, left)
    return choose(pk_name(w, left) == 1 and pk_name(w, right) == 1, 1, 0)

def pk_uint_ok(s:readbuf, w:mutbuf, node:u64, width:u64) -> u64:
    if pk_kind(w, node) != 3:
        return 0
    start = get(w, 64 + node * 56 + 24)
    size = pk_count(w, node)
    if size < 1 or size > 20:
        return 0
    value = 0
    i = 0
    while i < size:
        ch = byte(s, start + i)
        if ch < 48 or ch > 57:
            return 0
        digit = ch - 48
        if value > 1844674407370955161:
            return 0
        if value == 1844674407370955161 and digit > 5:
            return 0
        value = value * 10 + digit
        i = i + 1
    if width == 8 and value > 255:
        return 0
    if width == 32 and value > 4294967295:
        return 0
    return 1

def pk_uint(s:readbuf, w:mutbuf, node:u64) -> u64:
    start = get(w, 64 + node * 56 + 24)
    size = pk_count(w, node)
    i = 0
    value = 0
    while i < size:
        value = value * 10 + byte(s, start + i) - 48
        i = i + 1
    return value

def pk_emit(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    fn = pk_child(w, pk_field(w, 0, K_functions))
    block = pk_child(w, pk_field(w, fn, K_blocks))
    parameters = pk_field(w, block, K_params)
    ops = pk_field(w, block, K_ops)
    records = pk_count(w, parameters) + pk_count(w, ops)
    size = 192 + records * 432
    i = 0
    while i < size:
        store(o, i, 0)
        i = i + 1
    put(o, 0, 3544428904833960264)
    put(o, 8, pk_count(w, parameters))
    put(o, 16, pk_count(w, ops))
    put(o, 24, pk_width(w, pk_child(w, pk_field(w, fn, K_returns))))
    returned = pk_child(w, pk_field(w, pk_field(w, block, K_term), K_values))
    put(o, 32, pk_copy_name(o, w, 64, returned))
    item = pk_child(w, parameters)
    index = 0
    while item != 18446744073709551615:
        base = 192 + index * 432
        put(o, base + 8, pk_width(w, pk_field(w, item, K_type)))
        put(o, base + 24, pk_copy_name(o, w, base + 48, pk_field(w, item, K_name)))
        index = index + 1
        item = pk_next(w, item)
    item = pk_child(w, ops)
    while item != 18446744073709551615:
        pk_emit_operation(s, o, w, item, 192 + index * 432)
        index = index + 1
        item = pk_next(w, item)
    return size

def pk_emit_operation(s:readbuf, o:mutbuf, w:mutbuf, item:u64, base:u64) -> u64:
    opcode = pk_opcode(w, pk_field(w, item, K_op))
    result = pk_child(w, pk_field(w, item, K_out))
    put(o, base, opcode)
    put(o, base + 8, pk_width(w, pk_field(w, result, K_type)))
    put(o, base + 24, pk_copy_name(o, w, base + 48, pk_field(w, result, K_name)))
    if opcode == 1:
        put(o, base + 16, pk_uint(s, w, pk_field(w, pk_field(w, item, K_attrs), K_value)))
    else:
        left = pk_child(w, pk_field(w, item, K_args))
        right = pk_next(w, left)
        put(o, base + 32, pk_copy_name(o, w, base + 176, left))
        put(o, base + 40, pk_copy_name(o, w, base + 304, right))
    return 0

def pk_copy_name(o:mutbuf, w:mutbuf, offset:u64, node:u64) -> u64:
    start = get(w, 64 + node * 56 + 24)
    size = pk_count(w, node)
    i = 0
    while i < size:
        store(o, offset + i, byte(w, start + i))
        i = i + 1
    return size

def pk_kind(w:mutbuf, node:u64) -> u64:
    if node == 18446744073709551615:
        return 18446744073709551615
    return get(w, 64 + node * 56)

def pk_count(w:mutbuf, node:u64) -> u64:
    if node == 18446744073709551615:
        return 0
    return get(w, 64 + node * 56 + 32)

def pk_child(w:mutbuf, node:u64) -> u64:
    if pk_kind(w, node) != 5 and pk_kind(w, node) != 6:
        return 18446744073709551615
    return get(w, 64 + node * 56 + 24)

def pk_next(w:mutbuf, node:u64) -> u64:
    if node == 18446744073709551615:
        return 18446744073709551615
    return get(w, 64 + node * 56 + 16)

def pk_field(w:mutbuf, node:u64, flag:u64) -> u64:
    if pk_kind(w, node) != 6:
        return 18446744073709551615
    item = pk_child(w, node)
    while item != 18446744073709551615:
        if pk_key_id(w, item) == flag:
            return item
        item = pk_next(w, item)
    return 18446744073709551615

def pk_shape(w:mutbuf, node:u64, expected:u64) -> u64:
    if pk_kind(w, node) != 6:
        return 0
    actual = 0
    item = pk_child(w, node)
    while item != 18446744073709551615:
        flag = pk_key_id(w, item)
        if flag == 0:
            return 0
        actual = actual | flag
        item = pk_next(w, item)
    return choose(actual == expected, 1, 0)

def pk_same(w:mutbuf, start:u64, size:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    if size != n:
        return 0
    i = 0
    while i < n:
        word = a
        shift = i * 8
        if i >= 8:
            word = b
            shift = (i - 8) * 8
        if i >= 16:
            word = c
            shift = (i - 16) * 8
        if byte(w, start + i) != ((word >> shift) & 255):
            return 0
        i = i + 1
    return 1

def pk_text(w:mutbuf, node:u64, n:u64, a:u64, b:u64, c:u64) -> u64:
    if pk_kind(w, node) != 4:
        return 0
    return pk_same(w, get(w, 64 + node * 56 + 24), pk_count(w, node), n, a, b, c)

def pk_name(w:mutbuf, node:u64) -> u64:
    if pk_kind(w, node) != 4:
        return 0
    start = get(w, 64 + node * 56 + 24)
    size = pk_count(w, node)
    if size < 1 or size > 128:
        return 0
    i = 0
    while i < size:
        ch = byte(w, start + i)
        valid = ch == 95 or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122)
        if i > 0:
            valid = valid or (ch >= 48 and ch <= 57)
        if valid == False:
            return 0
        i = i + 1
    return 1

def pk_equal_text(w:mutbuf, left:u64, right:u64) -> u64:
    if pk_kind(w, left) != 4 or pk_kind(w, right) != 4:
        return 0
    size = pk_count(w, left)
    if size != pk_count(w, right):
        return 0
    a = get(w, 64 + left * 56 + 24)
    b = get(w, 64 + right * 56 + 24)
    i = 0
    while i < size:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def pk_width(w:mutbuf, node:u64) -> u64:
    if pk_text(w, node, L_u8) == 1:
        return 8
    if pk_text(w, node, L_u32) == 1:
        return 32
    if pk_text(w, node, L_u64) == 1:
        return 64
    return 0

def pk_opcode(w:mutbuf, node:u64) -> u64:
    if pk_text(w, node, L_const) == 1:
        return 1
    if pk_text(w, node, L_add) == 1:
        return 2
    if pk_text(w, node, L_sub) == 1:
        return 3
    if pk_text(w, node, L_mul) == 1:
        return 4
    return 0
'''


def packed(value):
    raw = value.encode("ascii")
    if len(raw) > 24:
        raise ValueError("packet literal exceeds fixed comparison words")
    return [len(raw), *(int.from_bytes(raw[i:i+8], "little") for i in (0, 8, 16))]


def source_program():
    tree = ast.parse(PACKET_SOURCE)
    constants = {"K_" + name: 1 << i for i, name in enumerate(KEYS)}
    literals = {"L_" + name: packed(value) for name, value in LITERALS.items()}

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
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

    tree = Expand().visit(tree)
    key = [
        "def pk_key_id(w:mutbuf, node:u64) -> u64:",
        "    start = get(w, 64 + node * 56 + 40)",
        "    size = get(w, 64 + node * 56 + 48)",
    ]
    for i, name in enumerate(KEYS):
        args = ", ".join(map(str, packed(name)))
        key += [f"    if pk_same(w, start, size, {args}) == 1:",
                f"        return {1 << i}"]
    key += ["    return 0"]
    return (ast.unparse(ast.fix_missing_locations(tree)) + "\n" +
            "\n".join(key) + "\n" + decoder_source())


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {
        node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
        for node in nodes
    }
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({
            "name": names[node.name],
            "params": [builder.param(value) for value in builder.params],
            "returns": [builder.returns],
            "effects": ["read", "write", "trap"],
            "entry": "b0",
            "blocks": builder.blocks,
        })
    return compact_authoring_cfg({
        "schema": "hepta.hia.program.v8",
        "module": "arm64_scalar_packet",
        "functions": functions,
    })


def main():
    path = (Path(__file__).resolve().parents[1] /
            "examples/hia_bootstrap/arm64_scalar_packet.hepta")
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
