"""Independent source-bound f112/f39 loop and mixed-resource data contract.

The full original Core is admitted before projection. Each edge preserves the
ordered readbuf/mutbuf origins and stages all arguments before any copy.
RDX limits active call depth and stack bytes, not loop iterations or fuel.
Symbolic origins do not establish runtime physical disjointness or ownership.
No compiler, module target, VM or installed entry is executed here.
"""
from __future__ import annotations
import copy
import json
from . import hia_admitted_core_projection as projection
from .hia_current_budgeted_word_contract import frame_bytes, enter_budget, _signature

PROFILE = "hia.current-budgeted-loop-slots.v1-linux-x86_64"
INPUT_SCHEMA = "hepta.hia.bl-json.v1"
REQUEST_SCHEMA = "hepta.hia.current-budgeted-loop-requests.v1"
CURRENT_PROFILE = "hepta.hia.current-compiler-loop-slice.v1"
MAGIC = int.from_bytes(b"HIACBL01", "little")
LINK_MAGIC = int.from_bytes(b"HIACLL01", "little")
ABI_MAGIC = int.from_bytes(b"HIACLA01", "little")
ELF_FLAGS = int.from_bytes(b"HCL1", "little")
NAMESPACE_PREFIX = b".hia_budget_loop_slots_v1."
PUBLIC_PREFIX = b".hia_budget_loop_v1_r6m7_r1_e0e_p"
MAX_CALL_DEPTH = 256
MAX_CALL_STACK_BYTES = 6 << 20
CALL_BUDGET = (MAX_CALL_STACK_BYTES << 9) | MAX_CALL_DEPTH
MAX_BYTES = 8 << 20
MAX_PROFILE_BLOCKS = 8
CURRENT_SOURCE = projection.CURRENT_SOURCE
CURRENT_PARTITION = (
    b'{"schema":"hepta.hia.core-module-partition.v1","scope":"dependency-closure",'
    b'"root":"f112","modules":[{"name":"compiler_compare_token","functions":["f112"]},'
    b'{"name":"compiler_u32_read","functions":["f39"]}]}'
)
OPERATIONS = frozenset((
    "const", "call", "int.cast", "buffer.load", "buffer.load.u64.le", "buffer.store",
    "int.shl.checked", "int.shr.checked", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "bit.and", "bit.or", "bit.xor", "compare.eq", "compare.gt", "compare.ne", "compare.lt",
))
SCALARS = frozenset(("u64", "usize", "u8", "bool"))


class CurrentBudgetedLoopRejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise CurrentBudgetedLoopRejected(message)


def _wire(value):
    return projection._wire(value)


def _pin(raw):
    return projection._pin(raw)


def project_current_compiler_loop_slice(source_bytes):
    """Admit all original 127 functions, then project the exact two-function closure."""
    raw = projection._bytes(source_bytes, "current compiler source")
    _require(_pin(raw) == {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")},
             "current compiler source differs from the fixed source profile")
    admitted = projection.assemble_program(raw)
    return projection._project_checked(admitted, CURRENT_PARTITION,
                                       {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE)})


def check_current_loop_projection(source_bytes, projection_bytes):
    raw = projection._bytes(projection_bytes, "loop projection")
    expected = project_current_compiler_loop_slice(source_bytes)
    _require(raw == expected.projection_bytes,
             "loop projection differs from the complete actual source relation")
    return expected


def _resource_count(signature):
    params = signature["params"]
    count = 2 if params[:2] == ["readbuf", "mutbuf"] else 1 if params[:1] == ["mutbuf"] else 0
    _require(count in (1, 2) and len(params) <= 16
             and all(t == "u64" for t in params[count:])
             and signature["returns"] == ["u64"]
             and "return_loans" not in signature
             and len(signature["effects"]) == 3
             and set(signature["effects"]) == {"read", "write", "trap"},
             "outside the explicit readbuf/mutbuf or mutbuf/u64 signature")
    return count


def _loop_function(function, signatures):
    """Narrow the already-admitted body to the independent object's exact domain."""
    signature = _signature(function)
    resource_count = _resource_count(signature)
    blocks = function["blocks"]
    _require(1 <= len(blocks) <= MAX_PROFILE_BLOCKS and function["entry"] == blocks[0]["id"]
             and blocks[0]["params"] == function["params"], "CFG entry differs")
    indexes = {b["id"]: i for i, b in enumerate(blocks)}
    _require(len(indexes) == len(blocks), "duplicate CFG block")
    reachable = {blocks[0]["id"]}
    records = []
    for bi, block in enumerate(blocks):
        _require(block["id"] in reachable and len(block["params"]) <= 16,
                 "unreachable block or excessive block parameters")
        params = block["params"]
        _require(len(params) >= resource_count
                 and [p["type"] for p in params[:resource_count]] == signature["params"][:resource_count]
                 and all(p["type"] in SCALARS for p in params[resource_count:]),
                 "each block must retain the same ordered resource prefix")
        types = {p["name"]: p["type"] for p in params}
        origins = {p["name"]: i for i, p in enumerate(params[:resource_count])}
        _require(len(types) == len(params), "duplicate block parameter")
        for operation in block["ops"]:
            op, args, outs, attrs = (operation[k] for k in ("op", "args", "out", "attrs"))
            _require(op in OPERATIONS and all(a in types for a in args), "unsupported operation or absent value")
            if op == "buffer.store":
                _require(not outs and len(args) == 3 and attrs == {}
                         and args[0] in origins and types[args[0]] == "mutbuf" and types[args[1]] == "usize"
                         and types[args[2]] == "u8", "byte store must use a live original descriptor")
                continue
            _require(len(outs) == 1 and outs[0]["type"] in SCALARS
                     and outs[0]["name"] not in types, "unsupported or duplicate operation result")
            out_type = outs[0]["type"]
            if op in ("buffer.load", "buffer.load.u64.le"):
                _require(len(args) == 2 and attrs == {} and args[0] in origins
                         and types[args[1]] == "usize"
                         and (op == "buffer.load" or types[args[0]] == "mutbuf")
                         and out_type == ("u8" if op == "buffer.load" else "u64"),
                         "load must use a live original descriptor")
            elif op == "call":
                target = attrs.get("function")
                _require(set(attrs) == {"function"} and target in signatures and target != function["name"],
                         "call leaves the exact finite closure")
                callee = signatures[target]
                nr = _resource_count(callee)
                _require([types[a] for a in args] == callee["params"] and out_type == "u64"
                         and all(a in origins for a in args[:nr])
                         and len({origins[a] for a in args[:nr]}) == nr,
                         "call signature or distinct symbolic resource origins differ")
            elif op == "int.cast":
                pair = (types[args[0]], out_type) if len(args) == 1 else ()
                _require(attrs == {"mode": "wrap"} and pair in
                         (("u64", "usize"), ("u8", "u64"), ("u64", "u8")), "unsupported cast")
            elif op in ("int.shl.checked", "int.shr.checked"):
                _require(attrs == {} and len(args) == 2 and out_type == "u64"
                         and all(types[a] == "u64" for a in args), "checked shift types differ")
            elif op in ("compare.eq", "compare.gt", "compare.ne", "compare.lt"):
                _require(attrs == {} and len(args) == 2 and out_type == "bool"
                         and all(types[a] == "u64" for a in args), "comparison types differ")
            elif op != "const":
                _require(attrs == {} and len(args) == 2 and out_type in ("u64", "usize", "u8")
                         and all(types[a] == out_type for a in args), "arithmetic types differ")
            else:
                _require(not args and set(attrs) == {"value"}, "constant shape differs")
            types[outs[0]["name"]] = out_type
        term = block["term"]
        if term["op"] == "ret":
            values = term["values"]
            _require(len(values) == 1 and types.get(values[0]) == "u64", "CFG result must be one u64")
            edges = []
        elif term["op"] == "jump":
            edges = [{"target": term["target"], "args": term["args"]}]
        elif term["op"] == "branch":
            _require(types.get(term["cond"]) == "bool", "CFG branch requires a boolean")
            edges = [term["then"], term["else"]]
        else:
            raise CurrentBudgetedLoopRejected("unsupported CFG terminator")
        for arm, edge in enumerate(edges):
            target, args = edge["target"], edge["args"]
            _require(target in indexes, "loop edge must remain in the same complete function")
            target_params = blocks[indexes[target]]["params"]
            _require(len(args) == len(target_params)
                     and all(types.get(a) == p["type"] for a, p in zip(args, target_params))
                     and [origins.get(a) for a in args[:resource_count]] == list(range(resource_count)),
                     "edge changes the resource prefix, order or complete scalar signature")
            reachable.add(target)
            records.append({"from": block["id"], "arm": arm, "to": target,
                            "resource_origins": list(range(resource_count)), "arguments": list(args),
                            "target_parameters": copy.deepcopy(target_params), "parallel_copy_required": True,
                            "back_edge": indexes[target] <= bi})
    return {"signature": signature, "resource_count": resource_count, "edges": records,
            "back_edges": [row for row in records if row["back_edge"]],
            "loop_iteration_fuel_provided": False}


def prepare_current_loop_object_requests(source_bytes, projection_bytes):
    checked = check_current_loop_projection(source_bytes, projection_bytes)
    plan, core = json.loads(checked.projection_bytes), json.loads(checked.canonical_core)
    _require(core["schema"] == "hepta.hia.program.v9", "the actual v9 source is required")
    functions = {f["name"]: f for f in core["functions"]}
    selected = [f for m in plan["modules"] for f in m["projected_core"]["functions"]]
    _require([f["name"] for f in selected] == ["f112", "f39"], "this profile binds exactly f112/f39")
    signatures = {f["name"]: _signature(f) for f in selected}
    finite = {f["name"]: _loop_function(f, signatures) for f in selected}
    _require(signatures["f112"]["params"] == ["readbuf", "mutbuf", "u64"], "public two-resource root signature differs")
    requests = []
    for module in plan["modules"]:
        module_core = copy.deepcopy(module["projected_core"])
        imports, interfaces = [], []
        for declaration in module["imports"]:
            actual = _signature(functions[declaration["symbol"]])
            _require(actual == declaration["signature"] == signatures[declaration["symbol"]],
                     "import differs from the complete actual target signature")
            interfaces.append({"target": declaration["symbol"], "signature": copy.deepcopy(actual)})
            imports.append({"alias": declaration["alias"], "module": declaration["module"],
                            "symbol": declaration["symbol"], "params": actual["params"],
                            "returns": actual["returns"], "effects": actual["effects"]})
        public = ["f112"] if any(f["name"] == "f112" for f in module_core["functions"]) else []
        if public:
            module_core["exports"] = public
        _require(len(module_core["functions"]) + len(imports) <= 128, "definitions plus imports exceed 128")
        request = {"schema": INPUT_SCHEMA, "imports": imports,
                   "exports": [{"local": n, "symbol": n} for n in module["logical_exports"]], "core": module_core}
        requests.append({"module_index": module["index"], "module": module["name"],
                         "output_profile": "elf" if public else "flat", "public_roots": public,
                         "actual_import_interfaces": interfaces, "json_input": request,
                         "json_input_pin": _pin(_wire(request)), "source_function_indices": module["function_indices"]})
    return _wire({"schema": REQUEST_SCHEMA, "status": "SOURCE_LOOP_REQUESTS_UNEXECUTED",
        "source": dict(CURRENT_SOURCE), "projection": _pin(checked.projection_bytes),
        "core": _pin(checked.canonical_core), "actual_signatures": signatures,
        "loop_relations": finite, "module_requests": requests,
        "call_contract": {"profile": PROFILE, "input_magic": MAGIC, "link_magic": LINK_MAGIC,
            "descriptor_magic": ABI_MAGIC, "elf_flags": ELF_FLAGS,
            "internal_symbol_namespace": NAMESPACE_PREFIX.decode(), "public_root_symbol_prefix": PUBLIC_PREFIX.decode(),
            "internal_argument_registers": ["rdi", "rsi", "rdx"], "logical_slot_bytes": 16,
            "frame_formula": "(local_slots + 2) * 16 + 640", "callee_debit": "((frame_bytes + 16) << 9) | 1",
            "root_initial_budget": CALL_BUDGET, "max_call_depth": MAX_CALL_DEPTH, "max_call_stack_bytes": MAX_CALL_STACK_BYTES,
            "internal_call_budget_source": "caller's already-debited saved rbp-16; never refill",
            "public_wrapper_bytes": 18, "public_root_resource_parameters": 2, "public_root_result": "u64",
            "os_entry": "trap", "edges": "lexically reachable blocks with same-function back edges; preserve typed ordered resource prefix; parallel copy",
            "loop_iteration_fuel_provided": False,
            "local_edge_budget_reinitialization": False,
            "stores": "each byte store checks its own original descriptor bounds; earlier effects survive a later trap",
            "symbolic_origins_establish_physical_disjointness": False, "storage_ownership_established": False,
            "general_recursive_modules_supported": False},
        "whole_core_admitted": True, "object_emitted": False, "linked": False,
        "target_executed": False, "native_abi_qualified": False, "old_profile_qualification_inherited": False})


def check_current_loop_object_requests(source_bytes, projection_bytes, requests_bytes):
    projection._bytes(requests_bytes, "loop requests")
    expected = prepare_current_loop_object_requests(source_bytes, projection_bytes)
    _require(requests_bytes == expected, "loop requests differ from the complete source relation")
    return expected
