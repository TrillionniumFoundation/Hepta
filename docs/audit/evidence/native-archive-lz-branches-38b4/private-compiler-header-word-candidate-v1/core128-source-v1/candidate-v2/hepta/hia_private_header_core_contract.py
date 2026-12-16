"""Explicit 128-function private-header compiler requests after full Core admission.

This is an independent finite source profile. It preserves real parameter
positions, ordered resource subsequences, interfaces and block-edge copies.
Symbolic resource origins do not establish physical separation or ownership.
The one current self SCC stays a budget-debiting call, never an unbudgeted jump.
"""
from __future__ import annotations
import copy
import json
from . import hia_admitted_core_projection as projection
from . import hia_current_budgeted_core_contract as predecessor
from .hia_current_budgeted_word_contract import frame_bytes, enter_budget, _signature

PROFILE = "hia.current-budgeted-core-slots.v1-linux-x86_64"
INPUT_SCHEMA = "hepta.hia.bp-json.v1"
REQUEST_SCHEMA = "hepta.hia.private-header-core-requests.v1"
CURRENT_PROFILE = "hepta.hia.private-header-compiler-complete-modules.v1"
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
CURRENT_SOURCE = {
    "path": "examples/hia_bootstrap/selfhost_private_header_word.hepta",
    "bytes": 477549,
    "sha256": "04cdb3aa1baf9cb0da7f14a58b47e30d74207cc637e62c38500d664578e0e2a7",
    "git_blob": "4bba48ea35f011df44377232ba46595290298138",
}
PREDECESSOR_SOURCE = dict(predecessor.CURRENT_SOURCE)
PREDECESSOR_CORE = {
    "bytes": 1189419,
    "sha256": "93397443abc75f0719edd595753ee79022a5f7e48e9c930f9b99b40706293b61",
    "git_blob": "aa9e47ca8e17fa67f7c6d16584a9ccc260e7e1ad",
}
CANDIDATE_CORE = {
    "bytes": 1190239,
    "sha256": "a9920787af573ecae4ae11030d4a1c3f4de08c641cf738e1447dfdfda6b79ff6",
    "git_blob": "4411ae7de7fb94ac192cdb5e07f388fd7016caa5",
}
PRIVATE_HELPER = {
    "bytes": 640,
    "sha256": "bf0f9b117be142e1a71d5176152fb46e70bcae9df6fd01f5bd0db4ba5c645a59",
    "git_blob": "2dc8f8a348cfd5ec1569e8aa113124458ae68df2",
}
PRIVATE_READ_OFFSETS = {0:6, 8:49, 24:8, 40:39, 56:41, 80:5, 88:11,
                        96:5, 112:3, 120:4, 224:4, 240:2, 248:2}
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
    _require(len(functions) == 128 and "f0" in functions, "complete current function inventory differs")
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


def _admit_inverse_relation(admitted, baseline):
    current = admitted.canonical_bytes
    previous = baseline.canonical_core
    _require(_pin(current) == CANDIDATE_CORE and _pin(previous) == PREDECESSOR_CORE,
             "full current or retained admitted Core differs")
    inverse = admitted.as_dict()
    functions = inverse["functions"]
    _require(len(functions) == 128 and functions[-1]["name"] == "f127"
             and _pin(_wire(functions[-1])) == PRIVATE_HELPER,
             "private helper is not the complete fixed word-load/mask function")
    offsets, sites = {}, []
    for function in functions[:-1]:
        for block in function["blocks"]:
            constants = {op["out"][0]["name"]: op["attrs"]["value"]
                         for op in block["ops"] if op["op"] == "const"}
            for oi, operation in enumerate(block["ops"]):
                if operation["op"] == "call" and operation["attrs"]["function"] == "f127":
                    _require(len(operation["args"]) == 2
                             and operation["args"][1] in constants,
                             "private helper requires its actual block-local fixed offset")
                    offset = constants[operation["args"][1]]
                    _require(type(offset) is int and offset in PRIVATE_READ_OFFSETS
                             and 0 <= offset and offset + 8 <= 256,
                             "private load leaves the locally initialized header")
                    offsets[offset] = offsets.get(offset, 0) + 1
                    sites.append({"function": function["name"], "block": block["id"],
                                  "operation": oi, "offset": offset})
                    operation["attrs"]["function"] = "f39"
    _require(offsets == PRIVATE_READ_OFFSETS and len(sites) == 179,
             "the complete private fixed read domain differs")
    functions.pop()
    _require(_wire(inverse) == previous,
             "retargeting 179 reads and removing the helper must restore all retained Core bytes")
    return {"predecessor_source": dict(PREDECESSOR_SOURCE),
            "predecessor_core": _pin(previous), "candidate_core": _pin(current),
            "retargeted_call_sites": sites, "removed_helper": dict(PRIVATE_HELPER),
            "complete_canonical_inverse_equal": True,
            "generic_f39_and_eight_names_table_calls_unchanged": True,
            "read_precondition": {
                "public_entry": "f0", "workspace_minimum_bytes": 1048576,
                "local_initialization": "f0 b8 operation 5 fills workspace [0,256) before any reachable private read",
                "retained_initialization_source": "complete inverse preserves the f0 prefix and all resource forwarding",
                "caller_zero_fill_required_for_this_rewrite": False,
                "live_readable_writable_extent_and_no_external_invalidation_required": True,
                "uninitialized_high_bytes_justified_by_mask": False,
                "arbitrary_external_private_helper_calls_qualified": False},
            "budget_equivalence_proved": False, "full_compiler_equivalence_proved": False}


def project_private_header_compiler_core(source_bytes, predecessor_source_bytes):
    raw = projection._bytes(source_bytes, "private-header compiler source")
    _require(_pin(raw) == {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")},
             "source differs from the explicit private-header compiler profile")
    # Retain the complete original profile and actual original admission.
    baseline = predecessor.project_current_compiler_core(predecessor_source_bytes)
    admitted = projection.assemble_program(raw)
    inverse = _admit_inverse_relation(admitted, baseline)
    partition = _partition(admitted.as_dict())
    return projection._project_checked(admitted, _wire(partition),
        {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE),
         "predecessor_source": dict(PREDECESSOR_SOURCE), "inverse_core_relation": inverse})


def check_private_header_core_projection(source_bytes, predecessor_source_bytes, projection_bytes):
    raw = projection._bytes(projection_bytes, "complete current projection")
    expected = project_private_header_compiler_core(source_bytes, predecessor_source_bytes)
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


def prepare_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes):
    checked = check_private_header_core_projection(source_bytes, predecessor_source_bytes, projection_bytes)
    plan, core = json.loads(checked.projection_bytes), json.loads(checked.canonical_core)
    _require(core["schema"] == "hepta.hia.program.v9", "actual v9 source required")
    functions = {f["name"]: f for f in core["functions"]}
    selected = [f for m in plan["modules"] for f in m["projected_core"]["functions"]]
    _require(len(selected) == len(functions) == 128 and {f["name"] for f in selected} == set(functions)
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
        "source": dict(CURRENT_SOURCE), "source_profile": CURRENT_PROFILE,
        "predecessor_source": dict(PREDECESSOR_SOURCE),
        "inverse_core_relation": plan["origin"]["inverse_core_relation"],
        "projection": _pin(checked.projection_bytes),
        "core": _pin(checked.canonical_core), "actual_signatures": signatures,
        "core_relations": relations, "module_requests": requests,
        "call_contract": {"profile": PROFILE, "input_magic": MAGIC, "link_magic": LINK_MAGIC,
            "descriptor_magic": ABI_MAGIC, "elf_flags": ELF_FLAGS,
            "internal_symbol_namespace": NAMESPACE_PREFIX.decode(), "public_root_symbol_prefix": PUBLIC_PREFIX.decode(),
            "internal_argument_registers": ["rdi", "rsi", "rdx"], "logical_slot_bytes": 16,
            "frame_formula": "(maximum_dense_ssa_index + 2) * 16 + 640", "callee_debit": "((frame_bytes + 16) << 9) | 1",
            "root_initial_budget": CALL_BUDGET, "max_call_depth": MAX_CALL_DEPTH, "max_call_stack_bytes": MAX_CALL_STACK_BYTES,
            "internal_call_budget_source": "caller's already-debited saved rbp-16; never refill",
            "public_wrapper_bytes": 18, "public_root_parameters": ["readbuf", "mutbuf", "mutbuf"],
            "public_root_result": "u32", "os_entry": "trap",
            "self_scc": ["f45"], "self_call_lowering": "call, with callee prologue and budget debit",
            "self_tail_jump_optimization_used": False, "loop_iteration_fuel_provided": False,
            "local_edge_budget_reinitialization": False,
            "symbolic_origins_establish_physical_disjointness": False, "storage_ownership_established": False,
            "general_recursive_modules_supported": False},
        "whole_core_admitted": True, "all_128_private_header_functions_projected_once": True,
        "object_emitted": False, "linked": False, "target_executed": False,
        "native_abi_qualified": False, "old_profile_qualification_inherited": False})


def check_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes, request_bytes):
    raw = projection._bytes(request_bytes, "complete Core object requests")
    expected = prepare_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes)
    _require(raw == expected, "requests differ from complete current source and actual imports")
    return json.loads(expected)
