"""Complete current-compiler module requests, after one full Core admission.

This is an independent finite source profile. It preserves real parameter
positions, ordered resource subsequences, interfaces and block-edge copies.
Symbolic resource origins do not establish physical separation or ownership.
The one current self SCC stays a budget-debiting call, never an unbudgeted jump.
"""
from __future__ import annotations
import copy
import json
from . import hia_admitted_core_projection as projection
from .hia_current_budgeted_word_contract import frame_bytes, enter_budget, _signature

PROFILE = "hia.current-budgeted-core-slots.v1-linux-x86_64"
INPUT_SCHEMA = "hepta.hia.bp-json.v1"
REQUEST_SCHEMA = "hepta.hia.current-budgeted-core-requests.v1"
CURRENT_PROFILE = "hepta.hia.current-compiler-complete-modules.v1"
MAGIC = int.from_bytes(b"HIACPC01", "little")
LINK_MAGIC = int.from_bytes(b"HIACPL01", "little")
ABI_MAGIC = int.from_bytes(b"HIACPA01", "little")
ELF_FLAGS = int.from_bytes(b"HCP1", "little")
NAMESPACE_PREFIX = b".hia_budget_core_slots_v1."
PUBLIC_PREFIX = b".hia_budget_core_v1_r6m7m7_r3_e0e_p"
MAX_CALL_DEPTH = 256
MAX_CALL_STACK_BYTES = 6 << 20
CALL_BUDGET = (MAX_CALL_STACK_BYTES << 9) | MAX_CALL_DEPTH
MAX_BYTES = 8 << 20
MAX_PROFILE_BLOCKS = 256
CURRENT_SOURCE = projection.CURRENT_SOURCE
SCALARS = frozenset(("u64", "usize", "u32", "u8", "bool"))
RESOURCES = frozenset(("readbuf", "mutbuf"))
OPERATIONS = frozenset((
    "const", "call", "int.cast", "buffer.load", "buffer.load.u64.le",
    "buffer.store", "buffer.store.u64.le", "buffer.fill_range", "buffer.len",
    "int.shl.checked", "int.shr.checked", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "bit.and", "bit.or", "bit.xor", "compare.eq", "compare.gt", "compare.ne", "compare.lt",
    "compare.le", "compare.ge", "bool.and", "bool.or", "select",
))


class CurrentBudgetedCoreRejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise CurrentBudgetedCoreRejected(message)


def _wire(value):
    return projection._wire(value)


def _pin(raw):
    return projection._pin(raw)


def _calls(function):
    return [op["attrs"]["function"] for block in function["blocks"]
            for op in block["ops"] if op["op"] == "call"]


def _partition(document):
    """Deterministic dependency-closed low module; no synthetic declarations."""
    functions = {fn["name"]: fn for fn in document["functions"]}
    _require(len(functions) == 127 and "f0" in functions, "complete current function inventory differs")
    seen, active, order, self_calls = set(), set(), [], []

    def visit(name):
        _require(name in functions, "absent complete-Core callee")
        _require(name not in active, "mutual recursive SCC is outside this profile")
        if name in seen:
            return
        seen.add(name)
        active.add(name)
        for target in _calls(functions[name]):
            if target == name:
                _require(name == "f45", "only the actual f45 self SCC is admitted")
                self_calls.append(name)
            else:
                visit(target)
        active.remove(name)
        order.append(name)

    visit("f0")
    _require(seen == set(functions) and self_calls == ["f45"],
             "the complete root closure or sole self-call differs")
    low = set(order[:64])
    _require("f45" in low and all(set(_calls(functions[n])) <= low for n in low),
             "helper module must be a closed actual dependency domain")
    ordered = [f["name"] for f in document["functions"]]
    return {"schema": projection.PARTITION_SCHEMA, "scope": "dependency-closure", "root": "f0",
            "modules": [
                {"name": "compiler_core_frontend", "functions": [n for n in ordered if n not in low]},
                {"name": "compiler_core_helpers", "functions": [n for n in ordered if n in low]},
            ]}


def project_current_compiler_core(source_bytes):
    raw = projection._bytes(source_bytes, "current compiler source")
    _require(_pin(raw) == {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")},
             "current source differs from the fixed complete-compiler profile")
    admitted = projection.assemble_program(raw)
    partition = _partition(admitted.as_dict())
    return projection._project_checked(admitted, _wire(partition),
                                       {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE)})


def check_current_core_projection(source_bytes, projection_bytes):
    raw = projection._bytes(projection_bytes, "complete current projection")
    expected = project_current_compiler_core(source_bytes)
    _require(raw == expected.projection_bytes, "projection differs from the complete actual source relation")
    return expected


def _resource_positions(signature):
    params = signature["params"]
    _require(1 <= len(params) <= 16 and all(t in SCALARS | RESOURCES for t in params)
             and signature["returns"] in (["u64"], ["u32"])
             and "return_loans" not in signature
             and len(signature["param_names"]) == len(params)
             and len(signature["effects"]) == 3
             and set(signature["effects"]) == {"read", "write", "trap"},
             "outside the explicit complete current scalar/borrowed signature")
    positions = [i for i, t in enumerate(params) if t in RESOURCES]
    _require(len(positions) <= 3, "more than three source resource parameters")
    return positions


def _core_function(function, signatures):
    signature = _signature(function)
    resource_positions = _resource_positions(signature)
    resource_types = [signature["params"][i] for i in resource_positions]
    blocks = function["blocks"]
    _require(1 <= len(blocks) <= MAX_PROFILE_BLOCKS and function["entry"] == blocks[0]["id"]
             and blocks[0]["params"] == function["params"], "complete CFG entry differs")
    indexes = {b["id"]: i for i, b in enumerate(blocks)}
    _require(len(indexes) == len(blocks), "duplicate CFG block")
    reachable, records, self_calls = {blocks[0]["id"]}, [], []
    for bi, block in enumerate(blocks):
        params = block["params"]
        _require(block["id"] in reachable and len(params) <= 16, "unreachable or oversized block")
        actual_resources = [p for p in params if p["type"] in RESOURCES]
        _require([p["type"] for p in actual_resources] == resource_types
                 and all(p["type"] in SCALARS | RESOURCES for p in params),
                 "each block must preserve the ordered resource subsequence")
        types = {p["name"]: p["type"] for p in params}
        origins = {p["name"]: i for i, p in enumerate(actual_resources)}
        _require(len(types) == len(params), "duplicate block parameter")
        for oi, operation in enumerate(block["ops"]):
            op, args, outs, attrs = (operation[k] for k in ("op", "args", "out", "attrs"))
            _require(op in OPERATIONS and all(a in types for a in args),
                     "unsupported operation or absent source value")
            if op in ("buffer.store", "buffer.store.u64.le", "buffer.fill_range"):
                expected_types = ["mutbuf", "usize", "u8" if op == "buffer.store" else "u64"]
                if op == "buffer.fill_range":
                    expected_types = ["mutbuf", "usize", "usize", "u8"]
                _require(not outs and attrs == {} and [types[a] for a in args] == expected_types
                         and args[0] in origins, "write must use its live original mutable descriptor")
                continue
            _require(len(outs) == 1 and outs[0]["type"] in SCALARS
                     and outs[0]["name"] not in types, "unsupported or duplicate result")
            out_type = outs[0]["type"]
            if op in ("buffer.load", "buffer.load.u64.le"):
                _require(len(args) == 2 and attrs == {} and args[0] in origins
                         and types[args[1]] == "usize"
                         and out_type == ("u8" if op == "buffer.load" else "u64"), "load interface differs")
            elif op == "buffer.len":
                _require(len(args) == 1 and attrs == {} and args[0] in origins and out_type == "usize",
                         "length must use its live original descriptor")
            elif op == "call":
                target = attrs.get("function")
                _require(set(attrs) == {"function"} and target in signatures, "call leaves complete source")
                callee = signatures[target]
                positions = _resource_positions(callee)
                _require([types[a] for a in args] == callee["params"] and [out_type] == callee["returns"],
                         "call full scalar/resource/return signature differs")
                resource_args = [args[i] for i in positions]
                _require(all(a in origins for a in resource_args)
                         and len({origins[a] for a in resource_args}) == len(resource_args),
                         "call aliases symbolic original resources")
                if target == function["name"]:
                    _require(target == "f45" and signature["params"] == ["mutbuf", "mutbuf", "u64", "u64"]
                             and signature["returns"] == ["u64"]
                             and block["id"] == "b10" and oi == 5 and oi == len(block["ops"]) - 1
                             and block["term"] == {"op": "ret", "values": [outs[0]["name"]]},
                             "self call is not the actual budgeted f45 tail site")
                    self_calls.append({"block": block["id"], "operation": oi,
                                       "lowering": "call; callee debits saved remainder"})
            elif op == "int.cast":
                pair = (types[args[0]], out_type) if len(args) == 1 else ()
                _require(attrs == {"mode": "wrap"} and pair in
                         (("u64", "usize"), ("u8", "u64"), ("u64", "u8"),
                          ("usize", "u64"), ("u64", "u32")), "unsupported current cast")
            elif op in ("compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge"):
                _require(attrs == {} and len(args) == 2 and out_type == "bool"
                         and types[args[0]] == types[args[1]]
                         and (types[args[0]] == "u64" or
                              (types[args[0]] == "bool" and op in ("compare.eq", "compare.ne"))),
                         "comparison types differ")
            elif op in ("bool.and", "bool.or"):
                _require(attrs == {} and [types[a] for a in args] == ["bool", "bool"]
                         and out_type == "bool", "boolean types differ")
            elif op == "select":
                _require(attrs == {} and [types[a] for a in args] == ["bool", "u64", "u64"]
                         and out_type == "u64", "select true/false types differ")
            elif op != "const":
                _require(attrs == {} and [types[a] for a in args] == ["u64", "u64"]
                         and out_type == "u64", "current arithmetic/checked shift types differ")
            else:
                _require(not args and set(attrs) == {"value"}, "constant shape differs")
            types[outs[0]["name"]] = out_type
        term = block["term"]
        if term["op"] == "ret":
            _require([types.get(v) for v in term["values"]] == signature["returns"], "result signature differs")
            edges = []
        elif term["op"] == "jump":
            edges = [{"target": term["target"], "args": term["args"]}]
        elif term["op"] == "branch":
            _require(types.get(term["cond"]) == "bool", "branch requires a boolean")
            edges = [term["then"], term["else"]]
        else:
            raise CurrentBudgetedCoreRejected("unsupported CFG terminator")
        for arm, edge in enumerate(edges):
            target, args = edge["target"], edge["args"]
            _require(target in indexes, "edge must remain in its complete function")
            target_params = blocks[indexes[target]]["params"]
            _require(len(args) == len(target_params)
                     and all(types.get(a) == p["type"] for a, p in zip(args, target_params)),
                     "edge complete scalar/resource types differ")
            resource_args = [a for a in args if types[a] in RESOURCES]
            _require([origins.get(a) for a in resource_args] == list(range(len(resource_types))),
                     "edge changes ordered resource origins")
            reachable.add(target)
            records.append({"from": block["id"], "arm": arm, "to": target,
                            "resource_origins": list(range(len(resource_types))), "arguments": list(args),
                            "target_parameters": copy.deepcopy(target_params), "parallel_copy_required": True,
                            "back_edge": indexes[target] <= bi})
    return {"signature": signature, "resource_parameter_positions": resource_positions,
            "edges": records, "self_calls": self_calls, "loop_iteration_fuel_provided": False}


def prepare_current_core_object_requests(source_bytes, projection_bytes):
    checked = check_current_core_projection(source_bytes, projection_bytes)
    plan, core = json.loads(checked.projection_bytes), json.loads(checked.canonical_core)
    _require(core["schema"] == "hepta.hia.program.v9", "actual v9 source required")
    functions = {f["name"]: f for f in core["functions"]}
    selected = [f for m in plan["modules"] for f in m["projected_core"]["functions"]]
    _require(len(selected) == len(functions) == 127 and {f["name"] for f in selected} == set(functions)
             and not plan["omitted_function_indices"], "complete current coverage differs")
    signatures = {name: _signature(fn) for name, fn in functions.items()}
    relations = {name: _core_function(fn, signatures) for name, fn in functions.items()}
    _require(sum(len(r["self_calls"]) for r in relations.values()) == 1,
             "the complete current self-call count differs")
    _require(signatures["f0"]["params"] == ["readbuf", "mutbuf", "mutbuf"]
             and signatures["f0"]["returns"] == ["u32"], "public compiler signature differs")
    requests = []
    for module in plan["modules"]:
        module_core = copy.deepcopy(module["projected_core"])
        imports, interfaces = [], []
        for declaration in module["imports"]:
            actual = _signature(functions[declaration["symbol"]])
            _require(actual == declaration["signature"] == signatures[declaration["symbol"]],
                     "import differs from complete actual target interface")
            interfaces.append({"target": declaration["symbol"], "signature": copy.deepcopy(actual)})
            imports.append({"alias": declaration["alias"], "module": declaration["module"],
                            "symbol": declaration["symbol"], "params": actual["params"],
                            "returns": actual["returns"], "effects": actual["effects"]})
        public = ["f0"] if any(f["name"] == "f0" for f in module_core["functions"]) else []
        if public:
            module_core["exports"] = public
        _require(len(module_core["functions"]) + len(imports) <= 128, "definitions plus imports exceed 128")
        request = {"schema": INPUT_SCHEMA, "imports": imports,
                   "exports": [{"local": n, "symbol": n} for n in module["logical_exports"]], "core": module_core}
        requests.append({"module_index": module["index"], "module": module["name"],
                         "output_profile": "elf" if public else "flat", "public_roots": public,
                         "actual_import_interfaces": interfaces, "json_input": request,
                         "json_input_pin": _pin(_wire(request)), "source_function_indices": module["function_indices"]})
    return _wire({"schema": REQUEST_SCHEMA, "status": "SOURCE_COMPLETE_CORE_REQUESTS_UNEXECUTED",
        "source": dict(CURRENT_SOURCE), "projection": _pin(checked.projection_bytes),
        "core": _pin(checked.canonical_core), "actual_signatures": signatures,
        "core_relations": relations, "module_requests": requests,
        "call_contract": {"profile": PROFILE, "input_magic": MAGIC, "link_magic": LINK_MAGIC,
            "descriptor_magic": ABI_MAGIC, "elf_flags": ELF_FLAGS,
            "internal_symbol_namespace": NAMESPACE_PREFIX.decode(), "public_root_symbol_prefix": PUBLIC_PREFIX.decode(),
            "internal_argument_registers": ["rdi", "rsi", "rdx"], "logical_slot_bytes": 16,
            "frame_formula": "(local_slots + 2) * 16 + 640", "callee_debit": "((frame_bytes + 16) << 9) | 1",
            "root_initial_budget": CALL_BUDGET, "max_call_depth": MAX_CALL_DEPTH, "max_call_stack_bytes": MAX_CALL_STACK_BYTES,
            "internal_call_budget_source": "caller's already-debited saved rbp-16; never refill",
            "public_wrapper_bytes": 18, "public_root_parameters": ["readbuf", "mutbuf", "mutbuf"],
            "public_root_result": "u32", "os_entry": "trap",
            "self_scc": ["f45"], "self_call_lowering": "call, with callee prologue and budget debit",
            "self_tail_jump_optimization_used": False, "loop_iteration_fuel_provided": False,
            "local_edge_budget_reinitialization": False,
            "symbolic_origins_establish_physical_disjointness": False, "storage_ownership_established": False,
            "general_recursive_modules_supported": False},
        "whole_core_admitted": True, "all_127_current_functions_projected_once": True,
        "object_emitted": False, "linked": False, "target_executed": False,
        "native_abi_qualified": False, "old_profile_qualification_inherited": False})


def check_current_core_object_requests(source_bytes, projection_bytes, request_bytes):
    raw = projection._bytes(request_bytes, "complete Core object requests")
    expected = prepare_current_core_object_requests(source_bytes, projection_bytes)
    _require(raw == expected, "requests differ from complete current source and actual imports")
    return json.loads(expected)
