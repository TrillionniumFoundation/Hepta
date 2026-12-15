"""Explicit complete-Core-to-module data projection.

This module never emits, links, loads or executes target machine code. Its dataclass is
retained data, not an unforgeable admission receipt. Public consumers recheck
the complete Core with the existing verifier before comparing a projection.
The old scalar and borrowed object profiles are unchanged and cannot consume
this new transport merely because its source program was admitted. Existing
admission follows its original selected-authority rules; source-only controls
use the unselected portable Python profile.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re

from .hia_agent_assembly import assemble_program
from .hia_program import VerifiedProgram, verify_program
from .hia_program_tools import decode_json

PROFILE = "hepta.hia.admitted-core-module-projection.v1"
PARTITION_SCHEMA = "hepta.hia.core-module-partition.v1"
CURRENT_PROFILE = "hepta.hia.current-compiler-read-slice.v1"
MAX_BYTES = 8 << 20
MAX_MODULES = 64
MAX_FUNCTION_RECORDS = 128
MAX_BLOCKS = 1536
MAX_OPERATIONS = 8192
MAX_PARAMETERS = 16
MAX_RESULTS = 6
_IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")
CURRENT_SOURCE = {
    "path": "examples/hia_bootstrap/selfhost.hepta",
    "bytes": 477114,
    "sha256": "07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f",
    "git_blob": "939ff2b759465793faab3d48725ef51a84fb9028",
}
CURRENT_PARTITION = (
    b'{"schema":"hepta.hia.core-module-partition.v1","scope":"dependency-closure",'
    b'"root":"f15","modules":[{"name":"compiler_frame","functions":["f15"]},'
    b'{"name":"compiler_word_read","functions":["f37"]}]}'
)


class CoreProjectionRejected(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class CoreProjection:
    """Two immutable byte strings; callers cannot use the class as authority."""
    canonical_core: bytes
    projection_bytes: bytes


def _pin(raw):
    from hashlib import sha1
    return {
        "bytes": len(raw),
        "sha256": sha256(raw).hexdigest(),
        "git_blob": sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
    }


def _bytes(raw, what):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise CoreProjectionRejected(what + " requires nonempty bounded immutable bytes")
    return raw


def _wire(value):
    # All values here come from bounded parsed bytes or the existing verifier.
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    if not 0 < len(raw) <= MAX_BYTES:
        raise CoreProjectionRejected("projection representation exceeds unchanged 8 MiB input bound")
    return raw


def _name(value, what):
    if type(value) is not str or _IDENT.fullmatch(value) is None or value.startswith("__hia_"):
        raise CoreProjectionRejected(what + " has an invalid or reserved identifier")
    return value


def _partition(raw):
    data = decode_json(_bytes(raw, "partition"))
    if type(data) is not dict or set(data) != {"schema", "scope", "root", "modules"}:
        raise CoreProjectionRejected("partition has unexpected fields")
    if data["schema"] != PARTITION_SCHEMA or data["scope"] not in ("whole-program", "dependency-closure"):
        raise CoreProjectionRejected("partition is outside the explicit projection profile")
    if data["scope"] == "whole-program":
        if data["root"] is not None:
            raise CoreProjectionRejected("whole-program projection must not claim a subset root")
    else:
        _name(data["root"], "closure root")
    modules = data["modules"]
    if type(modules) is not list or not 1 <= len(modules) <= MAX_MODULES:
        raise CoreProjectionRejected("partition is outside the existing 64-object bound")
    module_names, function_names = set(), set()
    for module in modules:
        if type(module) is not dict or set(module) != {"name", "functions"}:
            raise CoreProjectionRejected("module partition has unexpected fields")
        name = _name(module["name"], "module")
        if name in module_names:
            raise CoreProjectionRejected("duplicate module name")
        module_names.add(name)
        names = module["functions"]
        if type(names) is not list or not 1 <= len(names) <= MAX_FUNCTION_RECORDS:
            raise CoreProjectionRejected("module needs real local definitions within the original bound")
        for name in names:
            _name(name, "function")
            if name in function_names:
                raise CoreProjectionRejected("a definition is assigned more than once")
            function_names.add(name)
    return data


def _calls(function):
    for bi, block in enumerate(function["blocks"]):
        for oi, operation in enumerate(block["ops"]):
            if operation["op"] == "call":
                yield bi, oi, operation["attrs"]["function"]


def _signature(function):
    # Preserve the full interface, including output order and returned origins.
    result = {
        "param_names": [item["name"] for item in function["params"]],
        "params": [item["type"] for item in function["params"]],
        "returns": list(function["returns"]),
        "effects": list(function["effects"]),
    }
    if "return_loans" in function:
        result["return_loans"] = function["return_loans"]
    return result


def _project_checked(checked, partition_raw, origin):
    """Private continuation of an admission in this call, never a public receipt."""
    if type(checked) is not VerifiedProgram or checked.structured_bytes is not None:
        raise CoreProjectionRejected("projection requires complete primitive linked Core")
    core_raw = _bytes(checked.canonical_bytes, "canonical Core")
    document = checked.as_dict()
    if (type(document["schema"]) is not str
            or document["schema"] not in tuple("hepta.hia.program.v" + str(i) for i in range(1, 10))):
        raise CoreProjectionRejected("projection requires a primitive Core schema")
    partition = _partition(partition_raw)
    functions = document["functions"]
    indexes = {function["name"]: index for index, function in enumerate(functions)}
    if len(indexes) != len(functions):
        raise CoreProjectionRejected("complete Core has duplicate function names")
    assigned = {name: mi for mi, module in enumerate(partition["modules"])
                for name in module["functions"]}
    if any(name not in indexes for name in assigned):
        raise CoreProjectionRejected("partition names a function absent from the admitted Core")
    if partition["scope"] == "whole-program":
        wanted = set(indexes)
    else:
        wanted, pending = set(), [partition["root"]]
        while pending:
            name = pending.pop()
            if name not in indexes:
                raise CoreProjectionRejected("closure references an absent admitted function")
            if name in wanted:
                continue
            wanted.add(name)
            pending.extend(target for _, _, target in _calls(functions[indexes[name]]))
    if set(assigned) != wanted:
        raise CoreProjectionRejected("partition must cover the exact selected dependency domain once")
    bodies = []
    for index, function in enumerate(functions):
        bodies.append({"index": index, "name": function["name"], **_pin(_wire(function))})
    modules, call_bindings = [], []
    externally_referenced = set()
    for function in functions:
        if function["name"] not in assigned:
            continue
        for bi, oi, target in _calls(function):
            if target not in assigned:
                raise CoreProjectionRejected("module call escapes the selected dependency closure")
            call_bindings.append({
                "caller_index": indexes[function["name"]], "block_index": bi,
                "operation_index": oi, "target_index": indexes[target],
                "target_module": assigned[target],
            })
            if assigned[function["name"]] != assigned[target]:
                externally_referenced.add(target)
    for mi, module in enumerate(partition["modules"]):
        names = module["functions"]
        selected = [functions[indexes[name]] for name in names]
        targets = set()
        block_count = sum(len(function["blocks"]) for function in selected)
        op_count = sum(len(block["ops"]) for function in selected for block in function["blocks"])
        if block_count > MAX_BLOCKS or op_count > MAX_OPERATIONS:
            raise CoreProjectionRejected("module exceeds unchanged block/instruction capacity")
        for function in selected:
            if (len(function["params"]) > MAX_PARAMETERS or len(function["returns"]) > MAX_RESULTS
                    or any(len(block["params"]) > MAX_PARAMETERS for block in function["blocks"])):
                raise CoreProjectionRejected("module exceeds unchanged parameter/result capacity")
            for bi, oi, target in _calls(function):
                if target not in assigned:
                    raise CoreProjectionRejected("module call escapes the selected dependency closure")
                if assigned[target] != mi:
                    targets.add(target)
        ordered_targets = sorted(targets, key=indexes.__getitem__)
        if len(selected) + len(ordered_targets) > MAX_FUNCTION_RECORDS:
            raise CoreProjectionRejected("local definitions plus actual imports exceed 128 records")
        imports = []
        for target in ordered_targets:
            target_function = functions[indexes[target]]
            imports.append({
                "alias": target, "module": partition["modules"][assigned[target]]["name"],
                "symbol": target, "function_index": indexes[target],
                "body": bodies[indexes[target]], "signature": _signature(target_function),
            })
        exports = [name for name in names if name in externally_referenced]
        if partition["scope"] == "dependency-closure" and partition["root"] in names:
            if partition["root"] not in exports:
                exports.append(partition["root"])
        if partition["scope"] == "whole-program":
            for name in document.get("exports", []):
                if name in names and name not in exports:
                    exports.append(name)
        projected = {"schema": document["schema"], "module": module["name"], "functions": selected}
        modules.append({
            "index": mi, "name": module["name"],
            "function_indices": [indexes[name] for name in names],
            "imports": imports, "logical_exports": exports,
            "projected_core": projected, "projected_core_pin": _pin(_wire(projected)),
            "blocks": block_count, "operations": op_count,
            "function_records_including_imports": len(selected) + len(imports),
        })
    plan = {
        "schema": PROFILE, "status": "ADMITTED_CORE_PROJECTION_UNEXECUTED",
        "origin": origin, "core": _pin(core_raw), "core_schema": document["schema"],
        "partition": partition, "all_core_functions": bodies, "modules": modules,
        "call_bindings": call_bindings,
        "omitted_function_indices": [i for i, f in enumerate(functions) if f["name"] not in assigned],
        "whole_program_coverage": partition["scope"] == "whole-program",
        "complete_core_admitted_before_projection": True,
        "workspace_name_resolution_repeated": False,
        "module_bodies_are_independently_admitted_programs": False,
        "object_profile": None, "linker_profile": None, "object_emitted": False,
        "target_executed": False, "native_compiler_abi_established": False,
        "legacy_borrowed_object_compatibility_claimed": False,
        "machine_code_space_qualified": False,
        "downstream_required_checks": [
            "actual module frontend framing and limits",
            "all caller/callee ABI and full signatures",
            "actual object local emission and source correspondence",
            "all objects, definitions, relocations and final linker layout",
        ],
    }
    return CoreProjection(core_raw, _wire(plan))


def project_linked_core(core_bytes, partition_bytes):
    """Recheck complete supplied Core once, then produce source-bound data.

    The input may be the exact --core-json output of the existing native
    workspace pipeline. This API does not trust an external success marker and
    makes no claim that the host recheck proves the preceding native execution.
    """
    raw = _bytes(core_bytes, "linked Core")
    partition = _bytes(partition_bytes, "partition")
    checked = verify_program(raw)
    return _project_checked(checked, partition, {"kind": "linked-core-bytes", "input": _pin(raw)})


def project_current_compiler_read_slice(source_bytes):
    """Parse/admit the full fixed current source; project its real f15/f37 closure."""
    raw = _bytes(source_bytes, "current compiler source")
    if _pin(raw) != {key: CURRENT_SOURCE[key] for key in ("bytes", "sha256", "git_blob")}:
        raise CoreProjectionRejected("current compiler source bytes differ from the explicit fixed profile")
    # The existing public parser verifies all 127 original functions before
    # selection. No changed source is accepted using the expected digest.
    checked = assemble_program(raw)
    return _project_checked(checked, CURRENT_PARTITION,
                            {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE)})


def check_projection(input_bytes, projection_bytes):
    """Regenerate from actual origin bytes; never trust a dataclass/cache.

    input_bytes is the original complete linked Core for a generic projection,
    or the actual full assembly source for the fixed current compiler profile.
    The returned canonical_core can be compared with a retained Core file.
    """
    raw = _bytes(projection_bytes, "projection")
    plan = decode_json(raw)
    if type(plan) is not dict or plan.get("schema") != PROFILE or type(plan.get("origin")) is not dict:
        raise CoreProjectionRejected("unknown projection transport")
    if plan["origin"].get("kind") == CURRENT_PROFILE:
        expected = project_current_compiler_read_slice(input_bytes)
    elif plan["origin"].get("kind") == "linked-core-bytes":
        expected = project_linked_core(input_bytes, _wire(plan.get("partition")))
    else:
        raise CoreProjectionRejected("unknown projection origin")
    if expected.projection_bytes != raw:
        raise CoreProjectionRejected("projection differs from the complete regenerated source relation")
    return expected
