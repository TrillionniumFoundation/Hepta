"""Separate v2 supplied-byte proof for exact constant divide shift/add-back variants."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import struct

from .hia_arm64_object_validation import Budget, capture_regular, _solver_identity
from .hia_x64_constant_division_validation import (
    MASK, core_contract, identity as original_identity, require, selection,
)
from .hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object

PROFILE = "hepta.hia.program.x86_64-constant-divide-leaf-explicit.v2"


def decode_text(text):
    """Independently decode one complete closed SysV scalar variant."""
    require(type(text) is bytes, "immutable supplied machine text required")
    if len(text) == 8:
        require(text[:3] == b"\x48\x89\xf8" and text[3:6] == b"\x48\xc1\xe8"
                and text[7:] == b"\xc3" and text[6] <= 63,
                "only MOV RAX,RDI; SHR immediate; terminal RET")
        return "power_shift", None, text[6]
    require(len(text) == 28 and text[:2] == b"\x48\xb8"
            and text[10:13] == b"\x48\xf7\xe7"    # actual unsigned MUL RDI
            and text[13:16] == b"\x48\x29\xd7"    # actual SUB RDI,RDX
            and text[16:19] == b"\x48\xd1\xef"    # actual SHR RDI,1
            and text[19:23] == b"\x48\x8d\x04\x3a"  # actual LEA RAX,[RDX+RDI]
            and text[23:26] == b"\x48\xc1\xe8" and text[27:] == b"\xc3",
            "only complete MUL-high/add-back/shift terminal leaf")
    magic, shift = struct.unpack_from("<Q", text, 2)[0], text[26]
    require(magic != 0 and shift <= 63, "nonzero magic and unmasked shift")
    return "mulhi_add_shift", magic, shift


def identity(budget):
    selection()
    path = Path(__file__).absolute()
    require(not path.is_symlink(), "ordinary versioned checker source required")
    return {"prior_checked_core_and_object_decoder": original_identity(budget),
            "v2_decoder": capture_regular(path, 8 * 1024 * 1024, budget)}


def validate_constant_division_v2_object(source, object_bytes, *, timeout_ms=15000):
    """Exact source and supplied bytes; never invokes the producer."""
    import z3 as z

    budget = Budget(timeout_ms)
    before = identity(budget)
    solver_before = _solver_identity(z, budget)
    checked, name, divisor = core_contract(source, budget)
    text, obj = bind_x64_leaf_module_object(object_bytes, (name,))
    require(obj["exports"][name]["offset"] == 0 and obj["exports"][name]["size"] == len(text),
            "single complete public text required")
    variant, magic, shift = decode_text(text)
    n = z.Int("unsigned_rdi")
    if variant == "power_shift":
        result = n / (1 << shift)
        bounds = z.And(result >= 0, result <= MASK)
    else:
        product = n * magic
        high = product / (1 << 64)
        residual = n - high
        half = residual / 2
        corrected = high + half
        result = corrected / (1 << shift)
        # The exact SUB and LEA are wrapping machine operations; establish
        # the corresponding unsigned integer arithmetic does not wrap.
        bounds = z.And(product >= 0, product < (1 << 128), high >= 0,
            high <= MASK, high <= n, residual >= 0, residual <= MASK,
            half >= 0, half <= MASK, corrected >= 0, corrected <= MASK,
            result >= 0, result <= MASK)
    checks = (
        ("caller_parameter_domain_satisfiable", z.BoolVal(True), "sat"),
        ("actual_decoded_intermediate_and_result_no_wrap", z.Not(bounds), "unsat"),
        ("decoded_rax_equals_original_checked_division", result != n / divisor, "unsat"),
    )
    obligations = []
    for label, claim, expected in checks:
        budget.check()
        s = z.SolverFor("QF_LIA")
        s.set(timeout=budget.remaining_ms())
        s.add(n >= 0, n <= MASK, claim)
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
    return {"schema": "hepta.hia.x86_64-constant-divide-v2-object-proof.v1",
            "profile": PROFILE, "ok": ok, "status": "verified_object_not_executed" if ok else "refuted_or_unknown",
            "core_sha256": checked.sha256, "artifact_sha256": sha256(object_bytes).hexdigest(),
            "divisor": divisor, "decoded_variant": variant, "decoded_magic": magic,
            "decoded_shift": shift, "object_binding": obj, "obligations": obligations,
            "checker": before, "solver": solver_before,
            "scope": {"supplied_object_only": True, "producer_used": False,
                "explicit_memory_access": False, "callee_saved_integer_registers_written": False,
                "caller_stack_return_precondition": True, "whole_abi_proved": False,
                "whole_isa_proved": False, "execution_authorized": False,
                "native_execution_observed": False, "production_activated": False}}
