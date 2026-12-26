"""Check the HIA selector policy, final x86-64 image and observed live code."""
from __future__ import annotations

import ctypes
import _ctypes
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_safe_core import (_Theory, _profile, ARTIFACT_OBLIGATIONS, PINNED_Z3_VERSION,
                                 validate_safe_core_artifact)
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from tools.qualify_hia_machine_registers import explicit_plan


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_policy(program):
    """Compare against a separate 66-bit objective with no possible carry loss."""
    import z3 as z

    require(z.get_version_string() == PINNED_Z3_VERSION, "wrong solver version")
    function, blocks = _profile(program)
    require(function["name"] == "choose" and function["returns"] == ["u64"]
            and [x["type"] for x in function["params"]] == ["u64"] * 6
            and not function["effects"], "unexpected selector ABI")
    theory = _Theory(z, 15000)
    theory.arguments(function)
    coverage, abort, value, _ = theory.merge(theory.reference(function, blocks, None))
    direct, planned, leaf, p_fee, l_fee, minimum = [z.ZeroExt(2, w) for w in theory.words]
    unknown = 2**64 - 1
    unavailable = z.BitVecVal(2**65, 66, ctx=theory.ctx)

    def score(base, charge):
        return z.If(z.Or(base == 0, base == unknown, charge == unknown), unavailable, base + charge)

    p, l = score(planned, p_fee), score(leaf, l_fee)
    valid = z.And(direct != unknown, direct != 0, minimum != 0, z.ULE(minimum, direct))
    choose_p = z.And(valid, z.ULT(p, l), z.ULE(p, direct - minimum))
    choose_l = z.And(valid, z.ULT(l, p), z.ULE(l, direct - minimum))
    expected = z.If(choose_p, theory.bv(1), z.If(choose_l, theory.bv(2), theory.bv(0)))
    solver = z.SolverFor("QF_BV", ctx=theory.ctx)
    solver.set(timeout=15000)
    solver.add(z.Or(z.Not(coverage), abort, value != expected))
    query = (solver.sexpr() + "\n(check-sat)\n").encode()
    result = solver.check()
    require(result != z.unknown, "incomplete policy proof")
    require(result == z.unsat, "policy mismatch")
    return {"policy_disagreement": "unsat", "query_sha256": sha256(query).hexdigest(),
            "objective_bits": 66, "input_words": 6, "solver_version": z.get_version_string()}


@contextmanager
def native(program):
    """Check this experiment's fixed direct CMOV emission before invoking it."""
    policy = check_policy(program)
    plan = explicit_plan(program, select="cmov_scalar")
    image = emit_program_machine(program, machine_plan=plan)
    with TemporaryDirectory() as temp, ExitStack() as stack:
        path = Path(temp).resolve() / "choose.so"
        compile_program_machine(image, program=program, output=path, linker="ld", machine_plan=plan)
        binary, _, fd = _pin_native_artifact(path)
        stack.callback(os.close, fd)
        proof = validate_safe_core_artifact(program, image.object_bytes, binary)
        require(proof["ok"] and proof["complete"] and proof["core_sha256"] == program.sha256
                and tuple((row["name"], row["result"]) for row in proof["obligations"])
                == ARTIFACT_OBLIGATIONS, "incomplete final-byte proof")
        lib = ctypes.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW)
        stack.callback(_ctypes.dlclose, lib._handle)
        fn = lib.choose
        fn.argtypes, fn.restype = [ctypes.c_uint64] * 6, ctypes.c_uint64

        def observe():
            live = bind_loaded_safe_core_artifact(image.object_bytes, binary, "choose", fd, fn)
            require(live["image_binding"] == proof["image_binding"], "selector binding mismatch")
            return live

        before = observe()
        receipt = {"policy": policy, "proof_profile": proof["profile"], "plan": plan,
                   "subject": proof["subject"], "machine_text_bytes": len(image.text_bytes),
                   "obligations": [{k: row[k] for k in ("name", "result", "query_sha256")}
                                   for row in proof["obligations"]]}
        yield fn, receipt
        require(observe() == before, "selector mapping changed")
        receipt["matched_live_mapping_before_and_after"] = True
