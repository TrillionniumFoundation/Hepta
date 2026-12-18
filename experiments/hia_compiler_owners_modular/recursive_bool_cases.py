"""Retain four original recursion probes and add two exact bool-result probes."""
from __future__ import annotations
import ast
from hashlib import sha256
import struct
from . import recursive_cases as prior

PROBES = prior.PROBES + ("self-bool", "mutual-bool")


def pseudo_source(kind):
    if kind in prior.PROBES:
        return prior.pseudo_source(kind)
    if kind not in PROBES:
        raise ValueError("fixed complete bool recursion case required")
    text = f'''def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = uint(s, 0)
    salt = uint(s, 8)
    live = salt ^ {prior.LIVE}
    flag = recurse_a(s, o, w, n, salt)
    value = 0
    if flag:
        value = 1
    write(o, 0, value)
    write(o, 8, live)
    return value
'''
    functions = (("a", "b", prior.A), ("b", "a", prior.B)) if kind.startswith("mutual") else (("a", "a", prior.A),)
    for name, target, constant in functions:
        text += f'''
def recurse_{name}(s:readbuf, o:mutbuf, w:mutbuf, n:u64, salt:u64) -> bool:
    local = (salt ^ n) + {constant}
    if n == 0:
        write(o, 16, local)
        return (local & 1) != 0
    child = recurse_{target}(s, w, o, n - 1, salt)
    remembered = uint(s, 8)
    previous = get(w, 16)
    write(o, 16, local)
    value = (local + previous + remembered) & 1
    if child:
        return value == 0
    return value != 0
'''
    return text + prior.HELPERS


def document(kind):
    if kind in prior.PROBES:
        return prior.document(kind)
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
    return raw, checked, {"schema": "hepta.audit.finite-recursive-bool-source.v1", "case": kind,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw), "functions": names,
        "callee_result": "bool", "caller_locals_live_across_call": True,
        "mutbuf_formals_swapped_across_recursive_call": True,
        "original_readbuf_used_after_call": True, "full_u64_output_observation_required": True,
        "bool_result_converted_by_branch": True,
        "unrelated_source_functions_removed": False, "all_input_termination_proved": False}


def prior_kind(kind):
    if kind not in PROBES:
        raise ValueError("fixed finite recursive/bool case required")
    return kind.replace("-bool", "-u64")


def normal_inputs(kind):
    return prior.normal_inputs(prior_kind(kind))


def trap_inputs(kind):
    return prior.trap_inputs(prior_kind(kind))


def initial_regions(kind):
    return prior.initial_regions(prior_kind(kind))


def oracle(kind, raw):
    if kind in prior.PROBES:
        return prior.oracle(kind, raw)
    if raw not in normal_inputs(kind):
        return None
    n, salt = struct.unpack("<2Q", raw)
    output, workspace = (bytearray(value) for value in initial_regions(kind))
    mutual = kind.startswith("mutual")

    def recurse(which, out, work, depth):
        local = ((salt ^ depth) + (prior.A if which == "a" else prior.B)) & prior.MASK
        if depth:
            child = recurse("b" if which == "a" and mutual else "a", work, out, depth - 1)
            previous = int.from_bytes(work[16:24], "little")
            value = child + local + previous + salt
        else:
            value = local
        out[16:24] = local.to_bytes(8, "little")
        return value & 1

    result = recurse("a", output, workspace, n)
    output[:8] = result.to_bytes(8, "little")
    output[8:16] = (salt ^ prior.LIVE).to_bytes(8, "little")
    return result, bytes(output), bytes(workspace)
