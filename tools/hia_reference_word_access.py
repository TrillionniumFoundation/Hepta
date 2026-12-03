"""Guarded eight-byte access profile for the complete independent reference VM.

Both original VM sources, all admission/step accounting and the independent
VM backend remain unchanged. Only three complete, fixed helper functions are
replaced in two separately named source products. The complete inverse first
authenticates every candidate function and all surrounding program metadata.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    "owned": {
        "parent": "examples/hia_bootstrap/owned_reference.hepta",
        "bytes": 285394,
        "sha256": "5106673b05282dab7db39a5af431699de2e978ee6197c9291089fa616e872dbe",
        "output": "examples/hia_bootstrap/cold_reference_word/owned_reference.hepta",
        "module": "owned_reference_word_access",
    },
    "export-30m": {
        "parent": "examples/hia_bootstrap/cold_export_reference_vm.hepta",
        "bytes": 285403,
        "sha256": "8f4b483eb94d8c67962317be8fe564dfe9d1b786f4d37c40cdf91075ccfda160",
        "output": "examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta",
        "module": "cold_export_reference_vm_word_access",
    },
}
TARGETS = {"uint": "f81", "get": "f82", "write": "f83"}
ORIGINALS = {
    "uint": """def uint(s:readbuf, at:u64, size:u64) -> u64:
    value = 0
    i = 0
    while i < size:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value
""",
    "get": """def get(w:mutbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(w, at + i) << (i * 8))
        i = i + 1
    return value
""",
    "write": """def write(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
""",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def function_shape(fn):
    result = copy.deepcopy(fn)
    result["name"] = "fixed_reference_helper"
    return result


def helper_source(name):
    require(name in ORIGINALS, "unknown reference helper")
    original = ast.parse(ORIGINALS[name]).body[0]
    result = copy.deepcopy(original)
    if name == "uint":
        guard = """if size == 8 and at <= length(s) and length(s) - at >= 8:
    return wide_read(s, at)
"""
        stub = "def wide_read(s:readbuf, at:u64) -> u64:\n    return 0\n"
    elif name == "get":
        guard = """if at <= length(w) and length(w) - at >= 8:
    return wide_read(w, at)
"""
        stub = "def wide_read(w:mutbuf, at:u64) -> u64:\n    return 0\n"
    else:
        guard = """if size == 8 and at <= length(o) and length(o) - at >= 8:
    wide_write(o, at, value)
    return 0
"""
        stub = "def wide_write(o:mutbuf, at:u64, value:u64) -> u64:\n    return 0\n"
    result.body = [ast.parse(guard).body[0], *result.body]
    require(ast.dump(ast.Module(body=result.body[1:], type_ignores=[]), include_attributes=False)
            == ast.dump(ast.Module(body=original.body, type_ignores=[]), include_attributes=False),
            "reference fallback differs from the complete original")
    return ast.unparse(ast.fix_missing_locations(result)) + "\n\n" + stub


def _canonical(source):
    raw = render_assembly(document(source, "reference_word_access_helper")).encode()
    return json.loads(assemble_program(raw).canonical_bytes)


def original_helper(name):
    return _canonical(ORIGINALS[name])["functions"][0]


def replacement_helper(name):
    doc = _canonical(helper_source(name))
    require(len(doc["functions"]) == 2, "reference helper stub inventory differs")
    fn = copy.deepcopy(doc["functions"][0])
    require(doc["functions"][1]["name"] == "f1", "reference intrinsic stub identity differs")
    used = set()
    def visit(value):
        if isinstance(value, str):
            used.add(value)
        elif isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, dict):
            for child in value.values():
                visit(child)
    for block in fn["blocks"]:
        visit(block["term"])
        for op in block["ops"]:
            visit(op["args"])
    found = 0
    for block in fn["blocks"]:
        ops = []
        for op in block["ops"]:
            if op["op"] != "call":
                ops.append(op)
                continue
            require(op["attrs"] == {"function": "f1"}, "unexpected helper call")
            require(len(op["args"]) == (3 if name == "write" else 2),
                    "reference intrinsic arguments differ")
            offset = "reference_word_offset"
            require(offset not in used, "reference helper temporary collides")
            ops.append({"op": "int.cast", "args": [op["args"][1]],
                        "attrs": {"mode": "wrap"}, "out": [{"name": offset, "type": "usize"}]})
            if name == "write":
                require(all(result["name"] not in used for result in op["out"]),
                        "discarded reference write value is used")
                ops.append({"op": "buffer.store.u64.le",
                            "args": [op["args"][0], offset, op["args"][2]], "attrs": {}, "out": []})
            else:
                require(len(op["out"]) == 1 and op["out"][0]["type"] == "u64",
                        "reference word result differs")
                ops.append({"op": "buffer.load.u64.le",
                            "args": [op["args"][0], offset], "attrs": {}, "out": op["out"]})
            found += 1
        block["ops"] = ops
    require(found == 1, "reference intrinsic is missing or repeated")
    return fn


def parent_document(profile, *, root=ROOT):
    require(profile in PROFILES, "unknown reference profile")
    spec = PROFILES[profile]
    path = Path(root) / spec["parent"]
    require(path.is_file() and not path.is_symlink(), "reference parent is not regular")
    raw = path.read_bytes()
    require(len(raw) == spec["bytes"] and sha256(raw).hexdigest() == spec["sha256"],
            "complete fixed reference parent source differs")
    parent = json.loads(assemble_program(raw).canonical_bytes)
    require([fn["name"] for fn in parent["functions"]] == ["f" + str(i) for i in range(86)],
            "reference parent function inventory differs")
    for name, identifier in TARGETS.items():
        actual = next(fn for fn in parent["functions"] if fn["name"] == identifier)
        require(function_shape(actual) == function_shape(original_helper(name)),
                "complete original reference helper differs: " + name)
    return parent


def compose(profile, *, root=ROOT):
    parent = parent_document(profile, root=root)
    current = copy.deepcopy(parent)
    current["module"] = PROFILES[profile]["module"]
    for name, identifier in TARGETS.items():
        index = next(i for i, fn in enumerate(current["functions"]) if fn["name"] == identifier)
        replacement = replacement_helper(name)
        replacement["name"] = identifier
        require(replacement["params"] == parent["functions"][index]["params"]
                and replacement["returns"] == parent["functions"][index]["returns"]
                and replacement["effects"] == parent["functions"][index]["effects"],
                "reference helper interface changed: " + name)
        current["functions"][index] = replacement
    # Parse and admit the complete new Core, never an isolated loose function.
    raw = render_assembly(current).encode()
    require(json.loads(assemble_program(raw).canonical_bytes) == current,
            "complete reference profile is not canonical")
    return current


def restore(current, profile, *, root=ROOT):
    parent = parent_document(profile, root=root)
    expected = compose(profile, root=root)
    require(current == expected, "complete current reference profile differs")
    restored = copy.deepcopy(current)
    restored["module"] = parent["module"]
    originals = {fn["name"]: fn for fn in parent["functions"]}
    for index, fn in enumerate(restored["functions"]):
        if fn["name"] in TARGETS.values():
            restored["functions"][index] = copy.deepcopy(originals[fn["name"]])
    require(restored == parent, "complete reference parent inverse differs")
    return restored


def rendered(profile, *, root=ROOT):
    current = compose(profile, root=root)
    restore(current, profile, root=root)
    return render_assembly(current).encode()
