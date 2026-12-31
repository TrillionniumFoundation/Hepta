"""Build the exact Core-domain projector for a complete HIACLD01 input frame.

The original cold policy still validates the report, support document, source
digests and compiler identity.  This stage only selects fixed Core paths from
the complete, bounded, strictly ordered installation source inventory.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
OUTPUT = "examples/hia_bootstrap/source_current_release_inventory.hepta"
MAX_COUNT = 4096
MAX_INVENTORY = 1 << 20
MAX_FRAME = 64 << 20
TABLE_BASE = 4096
ROWS_BASE = 1114112
WORK_BYTES = 2 << 20
MAGIC_COLD = int.from_bytes(b"HIACLD01", "little")
MAGIC_INVENTORY = int.from_bytes(b"HIASPI01", "little")


def _relative(value):
    if type(value) is not str:
        raise ValueError("source path must be text")
    try:
        raw = value.encode("ascii")
    except UnicodeEncodeError as error:
        raise ValueError("source path must be ASCII") from error
    if not 1 <= len(raw) <= 4095 or re.fullmatch(rb"[A-Za-z0-9._/-]+", raw) is None:
        raise ValueError("source path bytes are outside the original contract")
    if any(part in ("", ".", "..", ".git") for part in value.split("/")):
        raise ValueError("source path is not relative and canonical")
    return raw


def checked_paths(paths):
    if type(paths) is not tuple or not 1 <= len(paths) <= MAX_COUNT:
        raise ValueError("explicit bounded Core path tuple required")
    encoded = [_relative(path) for path in paths]
    if paths != tuple(sorted(set(paths))) or paths.count(CONTRACT) != 1:
        raise ValueError("complete sorted unique Core domain including support required")
    if 16 + sum(40 + len(raw) for raw in encoded) > MAX_INVENTORY:
        raise ValueError("original complete inventory byte bound exceeded")
    return paths


def path_table(paths):
    return b"".join(struct.pack("<Q", len(raw)) + raw for raw in
                    (_relative(path) for path in checked_paths(paths)))


def _pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("duplicate support object key")
        out[key] = value
    return out


def support_paths(raw):
    if type(raw) is not bytes or not 2 <= len(raw) <= MAX_FRAME:
        raise ValueError("complete bounded support bytes required")
    def invalid_constant(value):
        raise ValueError("nonfinite support number: " + value)
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                       parse_constant=invalid_constant)
    if type(value) is not dict or type(value.get("source_identity")) is not dict:
        raise ValueError("complete support source identity required")
    files = value["source_identity"].get("files")
    if type(files) is not dict or CONTRACT in files:
        raise ValueError("support source files must exclude the support document itself")
    for path, digest in files.items():
        _relative(path)
        if type(digest) is not str or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("canonical complete source SHA256 required")
    return checked_paths(tuple(sorted((*files, CONTRACT))))


SOURCE = 'def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(w) < 2097152 or length(o) < 33554432:\n        return 17\n    phase = get(w, 0)\n    mode = get(w, 16)\n    if phase == 0 and mode == 0:\n        if length(s) != 21 or uint(s, 0, 8) != 1 or uint(s, 8, 8) != 5 or uint(s, 16, 5) != 431315580258:\n            return 16\n        put(w, 16, 1)\n        return 0\n    if phase == 2 and mode == 3:\n        return 3\n    if phase != 1 or mode != 1:\n        return 16\n    constants(w)\n    size = project(s, o, w)\n    if size == 0:\n        return 16\n    put(w, 0, 1)\n    put(w, 16, 3)\n    put(w, 88, size)\n    return 0\n\ndef project(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n    size = length(s)\n    if size < 96 or size > 67108864 or uint(s, 0, 8) != MAGIC_COLD:\n        return 0\n    cold = uint(s, 8, 8)\n    inventory = uint(s, 16, 8)\n    support = uint(s, 24, 8)\n    if cold < 2 or support < 2 or cold > size or support > size:\n        return 0\n    if inventory < 16 or inventory > 1048576 or inventory > size:\n        return 0\n    if 64 + cold + inventory + support != size:\n        return 0\n    base = 64 + cold\n    end = base + inventory\n    if scan(s, w, base, end) == 0:\n        return 0\n    put(w, 128, 1)\n    root = json_parse(s, o, w, end, size)\n    if root == 0 or kind(o, root) != 3:\n        return 0\n    identity = unique_field(s, o, w, root, 0)\n    files = unique_field(s, o, w, identity, 1)\n    if files == 0 or kind(o, files) != 3:\n        return 0\n    cursor = files + 1\n    selected = 1\n    while cursor < following(o, files):\n        n = ascii_text(s, o, cursor, 65536, 4095)\n        if n == 0 or n == 18446744073709551615:\n            return 0\n        index = pin_find(s, o, w, n)\n        if index == 18446744073709551615 or index == get(w, 176):\n            return 0\n        row = 196608 + index * 24\n        if get(w, row + 16) != 0 or pin_string(s, o, cursor + 1, get(w, row) - 32) == 0:\n            return 0\n        put(w, row + 16, 1)\n        selected = selected + 1\n        if selected > CORE_COUNT:\n            return 0\n        cursor = following(o, cursor + 1)\n    if selected != CORE_COUNT:\n        return 0\n    put(w, 196608 + get(w, 176) * 24 + 16, 1)\n    at = 16777216\n    selected_size = 16\n    i = 0\n    while i < get(w, 152):\n        row = 196608 + i * 24\n        if get(w, row + 16) != 0:\n            n = get(w, row + 8)\n            put(o, at, n)\n            copy(s, o, at + 8, get(w, row), n)\n            at = at + 8 + n\n            selected_size = selected_size + 40 + n\n        i = i + 1\n    if selected_size > inventory or selected_size > 1048576:\n        return 0\n    digest_paths(o, w, 16777216, at - 16777216)\n    if same_mut(o, w, 0, 1008192, 32) == 0:\n        return 0\n    result_size = 64 + cold + selected_size + support\n    if length(o) < result_size:\n        return 0\n    copy(s, o, 0, 0, 64 + cold)\n    put(o, 16, selected_size)\n    put(o, base, MAGIC_INVENTORY)\n    put(o, base + 8, CORE_COUNT)\n    output = base + 16\n    i = 0\n    while i < get(w, 152):\n        row = 196608 + i * 24\n        if get(w, row + 16) != 0:\n            n = get(w, row + 8)\n            copy(s, o, output, get(w, row) - 40, 40 + n)\n            output = output + 40 + n\n        i = i + 1\n    copy(s, o, output, end, support)\n    return result_size\n\ndef scan(s:readbuf, w:mutbuf, base:u64, end:u64) -> u64:\n    if uint(s, base, 8) != MAGIC_INVENTORY:\n        return 0\n    count = uint(s, base + 8, 8)\n    if count < CORE_COUNT or count > 4096:\n        return 0\n    put(w, 152, count)\n    cursor = base + 16\n    previous = 0\n    previous_size = 0\n    contract = 0\n    i = 0\n    while i < count:\n        if cursor + 40 > end:\n            return 0\n        n = uint(s, cursor, 8)\n        if n == 0 or n > 4095 or cursor + 40 + n > end:\n            return 0\n        at = cursor + 40\n        if current_relative(s, at, n) == 0:\n            return 0\n        if i != 0 and raw_compare(s, previous, previous_size, at, n) != 1:\n            return 0\n        previous = at\n        previous_size = n\n        put(w, 196608 + i * 24, at)\n        put(w, 196608 + i * 24 + 8, n)\n        put(w, 196608 + i * 24 + 16, 0)\n        if n == constant_length(2) and raw_equal(s, w, at, 1000512, n) != 0:\n            put(w, 176, i)\n            contract = contract + 1\n        cursor = at + n\n        i = i + 1\n    return choose(cursor == end and contract == 1, 1, 0)\n\ndef unique_field(s:readbuf, o:mutbuf, w:mutbuf, root:u64, name:u64) -> u64:\n    if root == 0 or kind(o, root) != 3:\n        return 0\n    cursor = root + 1\n    found = 0\n    while cursor < following(o, root):\n        if text_equal(s, o, w, cursor, 1000000 + name * 256, constant_length(name)) != 0:\n            if found != 0:\n                return 0\n            found = cursor + 1\n        cursor = following(o, cursor + 1)\n    return found\n\ndef current_relative(s:readbuf, at:u64, n:u64) -> u64:\n    if relative(s, at, n) == 0:\n        return 0\n    i = 0\n    while i + 4 <= n:\n        if (i == 0 or byte(s, at + i - 1) == 47) and uint(s, at + i, 4) == 1953064750 and (i + 4 == n or byte(s, at + i + 4) == 47):\n            return 0\n        i = i + 1\n    return 1\n'


def source_program(paths):
    """Use the original JSON/UTF8 and SHA helpers, never a host-provided subset.

    The support source-file object supplies candidate names and hashes.  Each
    must match an original union row; the selected sorted names are then bound
    to the compile-time count and SHA of the complete Core path table.
    """
    import copy
    from tools import generate_hia_source_release_cold_admit as original
    from tools import generate_hia_json_preflight as json_author
    from tools.generate_hia_sha256_stream import source_program as sha_source
    from tools.generate_hia_sha256 import INITIAL, ROUND
    paths = checked_paths(paths)
    original_nodes = ast.parse(original.SOURCE).body
    pool = {node.name: ast.get_source_segment(original.SOURCE, node) for node in original_nodes}
    old_get = 'def get(w:mutbuf, at:u64) -> u64:\n    return word_load(w, at)'
    new_get = 'def get(w:mutbuf, at:u64) -> u64:\n    return load_word(w, at)'
    if pool['get'] == old_get:
        pool['get'] = new_get
    elif pool['get'] != new_get:
        raise ValueError('reviewed original/current word-load helper differs')
    raw = Path(json_author.__file__).read_text()
    decoder = [node.value.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
               and isinstance(node.value, ast.Constant) and type(node.value.value) is str
               and 'def preflight' in node.value.value]
    if len(decoder) != 1:
        raise ValueError('one actual original JSON decoder required')
    for node in ast.parse(decoder[0]).body:
        if node.name in ('decoded', 'hex4'):
            pool[node.name] = ast.get_source_segment(decoder[0], node)
    required = {'json_parse', 'kind', 'following', 'ascii_text', 'pin_find', 'pin_string',
                'same_mut', 'relative', 'raw_compare', 'raw_equal', 'text_equal', 'copy', 'get', 'put', 'uint'}
    pending = list(required)
    while pending:
        name = pending.pop()
        if name not in pool:
            raise ValueError('original cold helper is absent: ' + name)
        for node in ast.walk(ast.parse(pool[name])):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in pool and node.func.id not in required:
                    required.add(node.func.id); pending.append(node.func.id)
    helpers = '\n\n'.join(pool[name] for name in pool if name in required) + '\n'
    sha_nodes = [node for node in ast.parse(sha_source()).body if node.name != 'stream']
    sha_names = {node.name: 'sha_' + node.name for node in sha_nodes}
    class RelocateSHA(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node = copy.deepcopy(node); node.name = sha_names[node.name]
            return self.generic_visit(node)
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in ('byte', 'store', 'word_load', 'load_word') and isinstance(node.args[0], ast.Name) and node.args[0].id == 'w':
                    node.args[1] = ast.BinOp(left=ast.Constant(value=4096), op=ast.Add(), right=node.args[1])
                if name in sha_names: node.func.id = sha_names[name]
            return node
    helpers += '\n\n'.join(ast.unparse(ast.fix_missing_locations(RelocateSHA().visit(node))) for node in sha_nodes) + '\n'
    constants = '\ndef constants(w:mutbuf) -> u64:\n'
    strings = ('source_identity', 'files', CONTRACT)
    for index, value in enumerate(strings):
        for offset, byte in enumerate(value.encode()):
            constants += f'    store(w, {1000000 + index * 256 + offset}, {byte})\n'
    for offset, byte in enumerate(sha256(path_table(paths)).digest()):
        constants += f'    store(w, {1008192 + offset}, {byte})\n'
    constants += '    return 0\n\ndef constant_length(i:u64) -> u64:\n'
    for index, value in enumerate(strings):
        constants += f'    if i == {index}:\n        return {len(value)}\n'
    constants += '    return 0\n'
    digest = '\ndef digest_paths(o:mutbuf, w:mutbuf, start:u64, count:u64) -> u64:\n'
    for index, value in enumerate(ROUND): digest += f'    sha_put(w, {index * 8}, {value})\n'
    for index, value in enumerate(INITIAL): digest += f'    sha_put(w, {1024 + index * 8}, {value})\n'
    digest += '''    used = 0
    i = 0
    while i < count:
        store(w, 5208 + used, byte(o, start + i))
        used = used + 1
        if used == 64:
            sha_compress(w)
            used = 0
        i = i + 1
    store(w, 5208 + used, 128)
    used = used + 1
    while used != 56:
        if used == 64:
            sha_compress(w)
            used = 0
        else:
            store(w, 5208 + used, 0)
            used = used + 1
    bits = count << 3
    i = 0
    while i < 8:
        store(w, 5264 + i, (bits >> ((7 - i) * 8)) & 255)
        i = i + 1
    sha_compress(w)
    i = 0
    while i < 8:
        value = sha_get(w, 1024 + i * 8)
        j = 0
        while j < 4:
            store(o, i * 4 + j, (value >> ((3 - j) * 8)) & 255)
            j = j + 1
        i = i + 1
    return 0
'''
    source = SOURCE + '\n' + helpers + constants + digest
    for name, value in {'CORE_COUNT': len(paths), 'MAGIC_COLD': MAGIC_COLD,
                        'MAGIC_INVENTORY': MAGIC_INVENTORY}.items():
        source = re.sub(r'\b' + name + r'\b', str(value), source)
    return source


def document(paths):
    from tools.generate_hia_direct_load_plan import LinkerBuilder
    from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
    nodes = ast.parse(source_program(paths)).body
    names = {node.name: f"f{i}" for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    result = compact_authoring_cfg({"schema": "hepta.hia.program.v9",
                                   "module": "source_current_release_inventory", "functions": functions})
    functions = result["functions"]
    if len(functions) > 128 or sum(len(f["blocks"]) for f in functions) > 1536:
        raise ValueError("original 128-function/1536-block bound exceeded")
    if sum(len(b["ops"]) for f in functions for b in f["blocks"]) > 8192:
        raise ValueError("original 8192-instruction bound exceeded")
    return result


def generate(paths):
    from hepta.hia_agent_assembly import render_assembly
    raw = render_assembly(document(paths)).encode("utf-8")
    if len(raw) > 1 << 20:
        raise ValueError("original 1MiB source limit exceeded")
    return raw


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root = args.core_root
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("canonical Core root required")
    from tools import hia_selfhost_contract as contract
    paths = checked_paths(tuple(sorted((*contract._source_paths(root), contract.CONTRACT_PATH))))
    raw = generate(paths)
    target = args.output if args.output is not None else root / OUTPUT
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError("current inventory source differs from the complete Core domain")
    else:
        target.write_bytes(raw)
    print(json.dumps({"schema": "hepta.hia.current-release-inventory-author.v1",
                      "source_count": len(paths), "path_set_sha256": sha256(path_table(paths)).hexdigest(),
                      "source_bytes": len(raw), "source_sha256": sha256(raw).hexdigest()}, sort_keys=True))


if __name__ == "__main__":
    main()
