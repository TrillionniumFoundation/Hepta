"""Fixed finite recursion inputs, HIA sources and an independent byte oracle."""
from __future__ import annotations
import ast
from hashlib import sha256
import struct

PROBES = ("self-u64", "self-u32", "mutual-u64", "mutual-u32")
MASK = (1 << 64) - 1
A = 0xfedcba9876543210
B = 0x0123456789abcdef
LIVE = 0x55aa55aa33cc33cc

HELPERS = """
def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def get(w:mutbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(w, at + i) << (i * 8))
        i = i + 1
    return value

def write(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
"""


def pseudo_source(kind):
    if kind not in PROBES:
        raise ValueError("fixed recursion case required")
    result = kind.split("-")[1]
    widen = "    wide = widen(child)\n" if result == "u32" else ""
    result_value = "wide" if result == "u32" else "child"
    text = f"""def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = uint(s, 0)
    salt = uint(s, 8)
    live = salt ^ {LIVE}
    value = recurse_a(s, o, w, n, salt)
    write(o, 0, value)
    write(o, 8, live)
    return value
"""
    functions = (("a", "b", A), ("b", "a", B)) if kind.startswith("mutual") else (("a", "a", A),)
    for name, target, constant in functions:
        text += f"""
def recurse_{name}(s:readbuf, o:mutbuf, w:mutbuf, n:u64, salt:u64) -> {result}:
    local = (salt ^ n) + {constant}
    if n == 0:
        write(o, 16, local)
        return local
    child = recurse_{target}(s, w, o, n - 1, salt)
{widen}    remembered = uint(s, 8)
    previous = get(w, 16)
    write(o, 16, local)
    return {result_value} + local + previous + remembered
"""
    if result == "u32":
        text += "\ndef widen(value:u32) -> u64:\n    return value\n"
    return text + HELPERS


def document(kind):
    from tools import generate_hia_selfhost as base
    from tools.hia_authoring_cfg import thread_authoring_branches
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    nodes = ast.parse(pseudo_source(kind)).body
    names = base._source_function_names(nodes)
    signatures = {n.name: ([arg.annotation.id for arg in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(x) for x in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    core = thread_authoring_branches(base.compact_authoring_cfg({
        "schema": "hepta.hia.program.v8", "module": "finite_" + kind.replace("-", "_"), "functions": functions}))
    checked = verify_program(core).as_dict()
    raw = render_assembly(checked).encode()
    return raw, checked, {"schema": "hepta.audit.finite-recursion-source.v1", "case": kind,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "functions": names, "callee_result": kind.split("-")[1],
        "caller_locals_live_across_call": True, "mutbuf_formals_swapped_across_recursive_call": True,
        "original_readbuf_used_after_call": True, "full_u64_output_observed": True,
        "unrelated_source_functions_removed": False, "all_input_termination_proved": False}


def normal_inputs(kind):
    if kind not in PROBES:
        raise ValueError("fixed recursion case required")
    return tuple(struct.pack("<2Q", n, salt) for n in (0, 1, 2, 7, 16)
                 for salt in (0, 0xffffffff, 0x100000000, 0x8000000000000001, MASK))


def trap_inputs(kind):
    if kind not in PROBES:
        raise ValueError("fixed recursion case required")
    return (struct.pack("<2Q", 200000, 0xdeadbeef80000001),)


def initial_regions(kind):
    if kind not in PROBES:
        raise ValueError("fixed recursion case required")
    return b"\xa5" * 32, b"\x5a" * 32


def oracle(kind, raw):
    if raw not in normal_inputs(kind):
        return None
    n, salt = struct.unpack("<2Q", raw)
    output, workspace = (bytearray(value) for value in initial_regions(kind))
    result_mask = 0xffffffff if kind.endswith("u32") else MASK
    mutual = kind.startswith("mutual")

    def recurse(which, out, work, depth):
        local = ((salt ^ depth) + (A if which == "a" else B)) & MASK
        if depth:
            child = recurse("b" if which == "a" and mutual else "a", work, out, depth - 1)
            previous = int.from_bytes(work[16:24], "little")
            value = (child + local + previous + salt) & MASK
        else:
            value = local
        out[16:24] = local.to_bytes(8, "little")
        return value & result_mask

    result = recurse("a", output, workspace, n)
    output[:8] = result.to_bytes(8, "little")
    output[8:16] = (salt ^ LIVE).to_bytes(8, "little")
    return result & 0xffffffff, bytes(output), bytes(workspace)
