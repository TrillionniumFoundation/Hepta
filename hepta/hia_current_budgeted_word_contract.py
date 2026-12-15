"""Actual-source requests and call contract for the independent budgeted word profile.

Only source data is consumed here. This module never loads an image or runs
an object/owner. A descriptor or source hash does not grant storage ownership.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
from .hia_admitted_core_projection import CURRENT_PROFILE, CURRENT_SOURCE, check_projection

PROFILE = "hia.current-budgeted-word-slots.v1-linux-x86_64"
INPUT_SCHEMA = "hepta.hia.budget-word-json.v1"
REQUEST_SCHEMA = "hepta.hia.current-budgeted-word-requests.v1"
MAGIC = int.from_bytes(b"HIACBW01", "little")
LINK_MAGIC = int.from_bytes(b"HIACBL01", "little")
ABI_MAGIC = int.from_bytes(b"HIACBA01", "little")
ELF_FLAGS = int.from_bytes(b"HCB1", "little")
NAMESPACE_PREFIX = b".hia_budget_slots_v1."
PUBLIC_PREFIX = b".hia_budget_v1_m7_r1_e0e_p"
MAX_CALL_DEPTH = 256
MAX_CALL_STACK_BYTES = 6 << 20
CALL_BUDGET = (MAX_CALL_STACK_BYTES << 9) | MAX_CALL_DEPTH
MAX_BYTES = 8 << 20
OPERATIONS = frozenset((
    "const", "call", "int.cast", "buffer.load", "buffer.load.u64.le",
    "int.shl.checked", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "bit.and", "bit.or", "bit.xor",
))


class CurrentBudgetedWordRejected(ValueError):
    pass


def _wire(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode()
    if not 0 < len(raw) <= MAX_BYTES:
        raise CurrentBudgetedWordRejected("representation exceeds 8 MiB")
    return raw


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def frame_bytes(local_slots):
    if type(local_slots) is not int or not 1 <= local_slots <= 2048:
        raise CurrentBudgetedWordRejected("outside the original local slot bound")
    return (local_slots + 2) * 16 + 640


def enter_budget(budget, private_frame_bytes):
    """Data model of the existing debit for a bounded normal caller.

    The caller retains its own remainder in rbp-16 after a nested return.
    Consequently this is not an accumulated debit across sibling calls.
    This calculation is neither native execution nor a machine proof.
    """
    if (type(budget) is not int or not 0 <= budget <= (1 << 64) - 1
            or type(private_frame_bytes) is not int or private_frame_bytes % 16
            or not frame_bytes(1) <= private_frame_bytes <= frame_bytes(2048)):
        raise CurrentBudgetedWordRejected("invalid private budget data")
    depth, stack_bytes = budget & 511, budget >> 9
    if not 1 <= depth <= MAX_CALL_DEPTH or stack_bytes > MAX_CALL_STACK_BYTES:
        raise CurrentBudgetedWordRejected("not a bounded normal caller state")
    cost = ((private_frame_bytes + 16) << 9) | 1
    if budget < cost:
        raise CurrentBudgetedWordRejected("remaining private stack is insufficient")
    return budget - cost


def _signature(function):
    result = {"param_names": [p["name"] for p in function["params"]],
              "params": [p["type"] for p in function["params"]],
              "returns": copy.deepcopy(function["returns"]),
              "effects": copy.deepcopy(function["effects"])}
    if "return_loans" in function:
        result["return_loans"] = copy.deepcopy(function["return_loans"])
    return result


def _finite_function(function):
    signature = _signature(function)
    if ("return_loans" in signature or not 1 <= len(signature["params"]) <= 16
            or signature["params"][0] != "mutbuf"
            or any(t != "u64" for t in signature["params"][1:])
            or signature["returns"] != ["u64"]
            or len(signature["effects"]) != 3
            or set(signature["effects"]) != {"read", "write", "trap"}
            or len(function["blocks"]) != 1):
        raise CurrentBudgetedWordRejected("outside the single-origin word signature")
    block = function["blocks"][0]
    if (function["entry"] != block["id"] or block["params"] != function["params"]
            or block["term"]["op"] != "ret"):
        raise CurrentBudgetedWordRejected("finite owner requires the original entry and return")
    origin = function["params"][0]["name"]
    types = {p["name"]: p["type"] for p in function["params"]}
    for operation in block["ops"]:
        opcode, args, outs = operation["op"], operation["args"], operation["out"]
        if (opcode not in OPERATIONS or len(outs) != 1
                or outs[0]["type"] not in ("u64", "usize", "u8")):
            raise CurrentBudgetedWordRejected("unsupported operation or resource output")
        output_type = outs[0]["type"]
        if opcode in ("buffer.load", "buffer.load.u64.le"):
            expected = "u8" if opcode == "buffer.load" else "u64"
            if (len(args) != 2 or args[0] != origin
                    or types.get(args[1]) != "usize" or output_type != expected):
                raise CurrentBudgetedWordRejected("load must use the original descriptor")
        elif opcode == "call":
            if (not args or args[0] != origin
                    or any(types.get(a) != "u64" for a in args[1:])
                    or output_type != "u64" or operation["attrs"]["function"] == function["name"]):
                raise CurrentBudgetedWordRejected("call changes origin or finite recursion domain")
        elif opcode == "int.cast":
            pair = (types.get(args[0]), output_type) if len(args) == 1 else ()
            if pair not in (("u64", "usize"), ("u8", "u64")) or operation["attrs"] != {"mode": "wrap"}:
                raise CurrentBudgetedWordRejected("unsupported finite cast")
        elif opcode == "int.shl.checked":
            if len(args) != 2 or output_type != "u64" or any(types.get(a) != "u64" for a in args):
                raise CurrentBudgetedWordRejected("invalid finite checked shift")
        elif opcode != "const":
            if len(args) != 2 or any(types.get(a) != output_type for a in args):
                raise CurrentBudgetedWordRejected("finite operation signature differs")
        types[outs[0]["name"]] = output_type
    values = block["term"]["values"]
    if len(values) != 1 or types.get(values[0]) != "u64":
        raise CurrentBudgetedWordRejected("finite result is not one u64")
    return signature


def prepare_current_read_object_requests(source_bytes, projection_bytes):
    """Recheck the complete actual source, then prepare the f15/f37 owner inputs."""
    checked = check_projection(source_bytes, projection_bytes)
    plan = json.loads(checked.projection_bytes)
    if plan["origin"].get("kind") != CURRENT_PROFILE:
        raise CurrentBudgetedWordRejected("fixed current compiler source is required")
    core = json.loads(checked.canonical_core)
    if core["schema"] != "hepta.hia.program.v9":
        raise CurrentBudgetedWordRejected("actual v9 Core is required")
    functions = {f["name"]: f for f in core["functions"]}
    selected = [f for m in plan["modules"] for f in m["projected_core"]["functions"]]
    if [f["name"] for f in selected] != ["f15", "f37"]:
        raise CurrentBudgetedWordRejected("this is exactly the reviewed read closure")
    signatures = {f["name"]: _finite_function(f) for f in selected}
    requests = []
    for module in plan["modules"]:
        module_core = copy.deepcopy(module["projected_core"])
        imports, full_interfaces = [], []
        for declaration in module["imports"]:
            target = functions[declaration["symbol"]]
            actual = _signature(target)
            if actual != declaration["signature"] or actual != signatures[target["name"]]:
                raise CurrentBudgetedWordRejected("import differs from its actual target interface")
            # Names and return-origin metadata cannot be silently folded into
            # the retained finite 22-word type declaration.
            if "return_loans" in actual:
                raise CurrentBudgetedWordRejected("returned-loan object ABI is not supported")
            full_interfaces.append({"target": target["name"], "signature": copy.deepcopy(actual)})
            imports.append({
                "alias": declaration["alias"], "module": declaration["module"],
                "symbol": declaration["symbol"], "params": actual["params"],
                "returns": actual["returns"], "effects": actual["effects"],
            })
        exports = [{"local": name, "symbol": name} for name in module["logical_exports"]]
        # Only the actual root gets an external budget-initializing wrapper.
        public_names = ["f15"] if any(f["name"] == "f15" for f in module_core["functions"]) else []
        if public_names:
            module_core["exports"] = public_names
        if len(module_core["functions"]) + len(imports) > 128:
            raise CurrentBudgetedWordRejected("definitions plus imports exceed 128")
        request = {"schema": INPUT_SCHEMA, "imports": imports,
                   "exports": exports, "core": module_core}
        requests.append({
            "module_index": module["index"], "module": module["name"],
            "output_profile": "elf" if public_names else "flat",
            "public_roots": public_names, "actual_import_interfaces": full_interfaces,
            "json_input": request, "json_input_pin": _pin(_wire(request)),
            "source_function_indices": module["function_indices"],
        })
    contract = {
        "profile": PROFILE, "input_magic": MAGIC, "elf_flags": ELF_FLAGS,
        "link_magic": LINK_MAGIC, "descriptor_magic": ABI_MAGIC,
        "internal_symbol_namespace": NAMESPACE_PREFIX.decode(),
        "public_root_symbol_prefix": PUBLIC_PREFIX.decode(),
        "internal_argument_registers": ["rdi", "rsi", "rdx"],
        "rdi": "address of complete 16-byte logical argument slots",
        "rsi": "address of caller-owned u64 result slot",
        "rdx": "remaining depth in low 9 bits; private stack bytes above bit 8",
        "saved_budget_rbp_offset": -16, "saved_result_pointer_rbp_offset": -8,
        "root_initial_budget": CALL_BUDGET, "max_call_depth": MAX_CALL_DEPTH,
        "max_call_stack_bytes": MAX_CALL_STACK_BYTES,
        "frame_formula": "(local_slots + 2) * 16 + 640",
        "callee_debit": "((frame_bytes + 16) << 9) | 1",
        "internal_call_budget_source": "caller's already-debited saved rbp-16; never refill",
        "public_wrapper_bytes": 18, "os_entry": "trap",
        "finite_acyclic_call_checker_retained": True,
        "general_recursive_modules_supported": False,
        "descriptor_establishes_storage_ownership": False,
    }
    return _wire({
        "schema": REQUEST_SCHEMA, "status": "SOURCE_OBJECT_REQUESTS_UNEXECUTED",
        "source": dict(CURRENT_SOURCE), "projection": _pin(checked.projection_bytes),
        "core": _pin(checked.canonical_core), "call_contract": contract,
        "actual_signatures": signatures, "module_requests": requests,
        "whole_core_admitted": True, "native_frontend_run": False,
        "object_emitted": False, "linked": False, "target_executed": False,
        "native_abi_qualified": False, "old_profile_compatibility_claimed": False,
    })


def check_current_read_object_requests(source_bytes, projection_bytes, requests_bytes):
    if type(requests_bytes) is not bytes or not 0 < len(requests_bytes) <= MAX_BYTES:
        raise CurrentBudgetedWordRejected("bounded immutable request bytes are required")
    expected = prepare_current_read_object_requests(source_bytes, projection_bytes)
    if requests_bytes != expected:
        raise CurrentBudgetedWordRejected("requests differ from the complete actual source")
    return expected
