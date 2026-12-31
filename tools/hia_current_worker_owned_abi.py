"""Current flat-ABI admission for the migrated owned executor.
This is a distinct ABI profile, not a bypass of the historical v95 guard.
The cold-admitted compiler and complete observed table are retained unchanged.
"""
from __future__ import annotations
import re
import struct
from hashlib import sha256

PROFILE = "current-flat-acyclic-owned-reference-v1"
SCHEMA = "hepta.hia.current-flat-owned-reference-admission.v1"
MAX_DEPTH = 256
MAX_STACK = 6 << 20
WORKSPACE_BYTES = 1 << 20
FUNCTION_BASE = 4096
FUNCTION_STRIDE = 320
CALL_BASE = 858368
CALL_STATE = 874752
PUBLIC_PREFIX = bytes.fromhex(
    "554889e54883ec404889bdc0ffffff4889b5c8ffffff488995d0ffffff"
    "48898dd8ffffff4c8985e0ffffff4c898de8ffffff488dbdc0ffffff"
    "488db5f8ffffffe809000000488b85f8ffffffc9c3"
)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def bounded_graph(graph, frames):
    """Bound every function, including unreachable ones; reject every cycle."""
    require(type(graph) is dict and type(frames) is dict and set(graph) == set(frames)
            and 0 < len(graph) <= 128, "complete fixed call graph required")
    for name, targets in graph.items():
        require(type(name) is str and type(targets) is tuple
                and len(set(targets)) == len(targets)
                and all(type(target) is str and target in graph for target in targets)
                and type(frames[name]) is int and 0 < frames[name] <= 1 << 20,
                "invalid call target or actual frame extent")
    visiting, bounds = set(), {}
    def visit(name):
        if name in bounds:
            return bounds[name]
        require(name not in visiting, "cyclic current owned call graph refused")
        visiting.add(name)
        children = [visit(target) for target in graph[name]]
        depth = 1 + max((item["depth"] for item in children), default=0)
        stack = frames[name] + 16 + max((item["stack_bytes"] for item in children), default=0)
        require(depth <= MAX_DEPTH and stack + 80 <= MAX_STACK,
                "current owned call graph exceeds original depth or stack ceiling")
        visiting.remove(name)
        bounds[name] = {"depth": depth, "stack_bytes": stack}
        return bounds[name]
    for name in graph:
        visit(name)
    return bounds

def verify_current_entry(source, image, workspace, observation, compiler_sha256):
    from hepta.hia_agent_assembly import _parse_assembly_document
    from tools import generate_hia_selfhost as author
    require(type(source) is bytes and 0 < len(source) <= WORKSPACE_BYTES
            and type(image) is bytes and 0 < len(image) <= WORKSPACE_BYTES
            and type(workspace) is bytes and len(workspace) == WORKSPACE_BYTES
            and type(observation) is dict
            and type(compiler_sha256) is str and re.fullmatch("[0-9a-f]{64}", compiler_sha256),
            "bounded current owned inputs required")
    require((author.FBASE, author.FSTRIDE, author.CBASE, author.CSTATE)
            == (FUNCTION_BASE, FUNCTION_STRIDE, CALL_BASE, CALL_STATE),
            "current compiler layout differs")
    require(observation.get("schema") == "hepta.hia.compiler-function-observation.v1"
            and observation.get("fixed_layout_independently_checked") is True
            and observation.get("compiler_admission_authority") is False
            and observation.get("native_store_qualified") is False
            and observation.get("image_sha256") == compiler_sha256
            and observation.get("input_sha256") == sha256(source).hexdigest()
            and observation.get("output_sha256") == sha256(image).hexdigest()
            and observation.get("workspace_sha256") == sha256(workspace).hexdigest(),
            "actual current compiler observation differs")
    document = _parse_assembly_document(source)
    functions = document["functions"]
    require(document.get("schema") == "hepta.hia.program.v9" and not document.get("exports")
            and 4 <= len(functions) <= 128
            and [f["name"] for f in functions] == ["f" + str(i) for i in range(len(functions))],
            "complete ordinary current-owned source inventory required")
    word = lambda at: struct.unpack_from("<Q", workspace, at)[0]
    count = len(functions)
    require(word(1024) == word(64) == count and word(56) == len(image)
            and word(40) == word(232) == word(640) == 0,
            "current compiler output counters differ")
    records = observation.get("functions")
    require(type(records) is list and len(records) == count,
            "complete observed function records required")
    require(image[:len(PUBLIC_PREFIX)] == PUBLIC_PREFIX
            and word(FUNCTION_BASE) == len(PUBLIC_PREFIX),
            "current public wrapper differs")
    graph, frames, details = {}, {}, []
    expected_matrix = bytearray(128 * 128)
    ordinal = {f["name"]: i for i, f in enumerate(functions)}
    primitive = {"bool", "u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64",
                 "usize", "readbuf", "mutbuf"}
    for i, function in enumerate(functions):
        base = FUNCTION_BASE + i * FUNCTION_STRIDE
        start = word(base)
        end = word(base + FUNCTION_STRIDE) if i + 1 < count else len(image)
        expected_record = {"ordinal": i, "name": function["name"], "start": start,
                           "end": end, "bytes": end - start,
                           "parameters": len(function["params"]),
                           "blocks": len(function["blocks"]), "results": len(function["returns"])}
        require(records[i] == expected_record and 0 < start < end <= len(image)
                and word(base + 24) == len(function["params"])
                and word(base + 16) == len(function["blocks"])
                and word(base + 184) == len(function["returns"]),
                "observed function record differs from current source")
        require(set(function["effects"]) <= {"read", "write", "trap"}
                and all(p["type"] in primitive for p in function["params"])
                and all(kind in primitive for kind in function["returns"]),
                "current owned source has external or owned ABI effects")
        definitions = [p["name"] for p in function["params"]]
        calls = set()
        for block in function["blocks"]:
            definitions.extend(p["name"] for p in block["params"])
            for op in block["ops"]:
                definitions.extend(p["name"] for p in op["out"])
                if op["op"] == "call":
                    require(set(op["attrs"]) == {"function"} and op["attrs"]["function"] in ordinal,
                            "unknown current owned direct call target")
                    calls.add(op["attrs"]["function"])
        require(definitions and all(re.fullmatch(r"v[0-9]+", name) for name in definitions),
                "current owned variable inventory differs")
        # Current read_value_name assigns dense slots on first occurrence.
        # The source spelling vN is not the compiler workspace slot number.
        maximum = len(set(definitions)) - 1
        require(maximum < 2048 and word(base + 40) == maximum,
                "actual compiler frame does not match complete source variables")
        frame = (maximum + 2) * 16 + 576
        prologue = bytearray(b"\x55\x48\x89\xe5")
        remaining = frame
        while remaining:
            amount = min(remaining, 4096)
            prologue += b"\x48\x81\xec" + struct.pack("<I", amount) + b"\x48\x8b\x04\x24"
            remaining -= amount
        prologue += b"\x48\x89\xb5\xf8\xff\xff\xff"
        require(image[start:start + len(prologue)] == prologue,
                "current frame probe or result pointer prologue differs")
        graph[function["name"]] = tuple(sorted(calls))
        frames[function["name"]] = frame
        for target in calls:
            expected_matrix[i * 128 + ordinal[target]] = 1
        details.append({**expected_record, "maximum_variable": maximum,
                        "frame_bytes": frame, "prologue_sha256": sha256(prologue).hexdigest()})
    bounds = bounded_graph(graph, frames)
    require(workspace[CALL_BASE:CALL_BASE + len(expected_matrix)] == expected_matrix,
            "actual native call matrix differs from complete source graph")
    require(all(word(CALL_STATE + i * 8) == (1 if i < count else 0) for i in range(128)),
            "actual native call graph closure differs")
    private = functions[3]
    private_base = FUNCTION_BASE + 3 * FUNCTION_STRIDE
    require([p["type"] for p in private["params"]] == ["readbuf"] + ["mutbuf"] * 6
            and private["returns"] == ["u32"] and private["entry"] == "b0"
            and word(private_base + 32) == 3 and word(private_base + 184) == 1
            and word(private_base + 264) == 0
            and tuple(word(private_base + 48 + i * 8) for i in range(7)) == (6, 7, 7, 7, 7, 7, 7),
            "current owned private entry signature differs")
    entry = word(private_base)
    return entry, {
        "schema": SCHEMA, "profile": PROFILE,
        "source_sha256": sha256(source).hexdigest(), "image_sha256": sha256(image).hexdigest(),
        "compiler_sha256": compiler_sha256, "workspace_sha256": sha256(workspace).hexdigest(),
        "private_entry": entry, "function_count": count, "functions": details,
        "call_graph": {name: list(targets) for name, targets in graph.items()},
        "bounds": bounds, "maximum_depth": max(v["depth"] for v in bounds.values()),
        "maximum_stack_bytes_including_public_wrapper": 80 + max(v["stack_bytes"] for v in bounds.values()),
        "depth_ceiling": MAX_DEPTH, "stack_ceiling": MAX_STACK,
        "legacy_v95_private_abi": False, "legacy_v95_guard_qualified": False,
        "compiler_source_changed": False, "worker_release_qualified": False,
    }
