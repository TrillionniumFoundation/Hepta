"""Independent supplied-byte proof for an explicit unsigned constant-division leaf.

This profile is separate from the ordinary scalar module and all Agent/Runtime
selectors. A plan is never trusted to establish equivalence.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import struct

from .hia_arm64_object_validation import Budget, capture_regular, _solver_identity
from .hia_program import verify_program
from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
from .hia_x64_scalar_leaf_module_validation import (
    _identity as core_checker_identity,
    _selection as original_selection,
    bind_x64_leaf_module_object,
)

PROFILE = "hepta.hia.program.x86_64-constant-divide-leaf-explicit.v1"
MAX_CORE = 131072
MASK = (1 << 64) - 1


class ConstantDivisionRejected(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise ConstantDivisionRejected("E_HIA_X64_CONSTANT_DIVIDE: " + reason)


def selection():
    original_selection()
    require(selected_hosted_scalar_producer() is None,
            "this separate experimental profile is not an Agent/Runtime selector")


def core_contract(source, budget):
    selection()
    require(type(source) is bytes and 0 < len(source) <= MAX_CORE,
            "bounded canonical Core required")
    checked = verify_program(source)
    require(checked.canonical_bytes == source and checked.structured_bytes is None,
            "exact canonical primitive Core required")
    doc = checked.as_dict()
    require(doc["schema"] == "hepta.hia.program.v8" and len(doc["functions"]) == 1,
            "exact one-function primitive v8 source required")
    f = doc["functions"][0]
    name = f["name"]
    require(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", name) is not None
            and not name.startswith("__") and checked.scalar_entrypoints == frozenset((name,))
            and len(f["params"]) == 1 and f["params"][0]["type"] == "u64"
            and f["returns"] == ["u64"] and f["effects"] == ["trap"]
            and len(f["blocks"]) == 1, "closed scalar u64 ABI and trap effect required")
    b = f["blocks"][0]
    require(b["id"] == f["entry"] and b["params"] == f["params"]
            and len(b["ops"]) == 2 and b["term"]["op"] == "ret",
            "exact constant division block required")
    const, divide = b["ops"]
    require(const["op"] == "const" and const["args"] == []
            and set(const["attrs"]) == {"value"} and len(const["out"]) == 1
            and const["out"][0]["type"] == "u64", "unsigned literal divisor required")
    divisor = const["attrs"]["value"]
    require(type(divisor) is int and 2 <= divisor <= MASK,
            "profile requires a nonzero divisor of at least two")
    require(divide["op"] == "int.div.checked" and divide["attrs"] == {}
            and divide["args"] == [f["params"][0]["name"], const["out"][0]["name"]]
            and len(divide["out"]) == 1 and divide["out"][0]["type"] == "u64"
            and b["term"]["values"] == [divide["out"][0]["name"]],
            "actual full checked quotient must be the single public result")
    budget.check()
    return checked, name, divisor


def decode_text(text):
    """Decode the complete closed instruction sequence; no plan/producer input."""
    require(type(text) is bytes and len(text) == 21,
            "exact bounded one-entry text extent")
    require(text[:2] == b"\x48\xb8" and text[10:13] == b"\x48\xf7\xe7"
            and text[13:16] == b"\x48\x89\xd0"
            and text[16:19] == b"\x48\xc1\xe8" and text[20:] == b"\xc3",
            "only MOVABS RAX; MUL RDI; MOV RAX,RDX; SHR RAX; terminal RET")
    magic = struct.unpack_from("<Q", text, 2)[0]
    shift = text[19]
    require(magic != 0 and shift <= 63, "explicit nonzero magic and unmasked shift required")
    return magic, shift


def identity(budget):
    selection()
    source = Path(__file__).absolute()
    require(not source.is_symlink(), "checker source must be a regular installed file")
    return {"original_core_object_checker": core_checker_identity(budget),
            "new_decoder": capture_regular(source, 8 * 1024 * 1024, budget)}


def validate_constant_division_object(source, object_bytes, *, timeout_ms=15000):
    """Actual supplied bytes and exact source only; never calls the emitter."""
    import z3 as z

    budget = Budget(timeout_ms)
    before = identity(budget)
    solver_before = _solver_identity(z, budget)
    checked, name, divisor = core_contract(source, budget)
    text, obj = bind_x64_leaf_module_object(object_bytes, (name,))
    require(obj["exports"][name]["offset"] == 0 and obj["exports"][name]["size"] == len(text),
            "the whole object text must be the one exported leaf")
    magic, shift = decode_text(text)
    # Mathematical model: unsigned MUL(RAX, RDI) returns the exact
    # 128-bit product split between RDX:RAX. SHR then divides high by 2^s.
    # Prove no overflow in the modeled 128-bit product, unsigned result extent,
    # and exact quotient for every input. Divisor is nonzero from actual Core.
    n = z.Int("unsigned_rdi")
    product = n * magic
    hi = product / (1 << 64)
    result = hi / (1 << shift)
    assumptions = (n >= 0, n <= MASK)
    checks = [
        ("caller_parameter_domain_satisfiable", z.BoolVal(True), "sat"),
        ("mul_product_and_rax_unsigned_extent", z.Not(z.And(product >= 0, product < (1 << 128),
             hi >= 0, hi <= MASK, result >= 0, result <= MASK)), "unsat"),
        ("decoded_full_rax_equals_original_checked_division", result != n / divisor, "unsat"),
    ]
    obligations = []
    for label, claim, expected in checks:
        budget.check()
        s = z.SolverFor("QF_LIA")
        s.set(timeout=budget.remaining_ms())
        s.add(*assumptions, claim)
        query = s.to_smt2()
        observed = str(s.check())
        row = {"name": label, "expected": expected, "result": observed,
               "smt2_sha256": sha256(query.encode()).hexdigest()}
        if observed == "sat" and expected == "unsat":
            row["counterexample"] = str(s.model().eval(n, model_completion=True))
        if observed == "unknown":
            row["reason"] = s.reason_unknown()
        obligations.append(row)
    require(identity(budget) == before and _solver_identity(z, budget) == solver_before,
            "checker or solver identity changed")
    budget.check()
    ok = all(o["result"] == o["expected"] for o in obligations)
    return {"schema": "hepta.hia.x86_64-constant-divide-object-proof.v1", "profile": PROFILE,
            "ok": ok, "status": "verified_object_not_executed" if ok else "refuted_or_unknown",
            "core_sha256": checked.sha256, "artifact_sha256": sha256(object_bytes).hexdigest(),
            "divisor": divisor, "decoded_magic": magic, "decoded_shift": shift,
            "object_binding": obj, "obligations": obligations, "checker": before,
            "solver": solver_before, "scope": {"supplied_object_only": True,
            "producer_used": False, "explicit_memory_access": False,
            "callee_saved_integer_registers_written": False,
            "caller_stack_return_precondition": True, "whole_abi_proved": False,
            "whole_isa_proved": False, "execution_authorized": False,
            "native_execution_observed": False, "production_activated": False}}
