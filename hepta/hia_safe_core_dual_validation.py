"""Supplied-byte validation for a NEW finite dual-borrow Q32 profile.

No compiler, encoder or native function is invoked. A completed receipt is
conditional on the explicit trusted source/x86/ELF/solver models and caller
contract; it never grants execution authority.
"""
from hashlib import sha256
import importlib
import json
from pathlib import Path
import time

from .hia_program import verify_program
from .hia_safe_core import (
    ARTIFACT_OBLIGATIONS, ASSUMPTIONS as BASE_ASSUMPTIONS,
    CHECKER_SOURCE_FILES as BASE_CHECKER_FILES, CLAIMS as BASE_CLAIMS,
    UNPROVED_OBLIGATIONS, WORD_MEMORY_CLAIMS, SafeCoreRejected, _solver_identity, require,
)
from .hia_safe_core_dual_source import ARTIFACT_PROFILE, LIMITS as SOURCE_LIMITS, DualTheory, dual_profile
from .hia_safe_core_dual_x64 import DualExecutor, dual_obligations
from .hia_safe_core_elf import bind_final_artifact


SCHEMA = "hepta.hia.dual-borrow-q32-machine-validation.v1"
CHECKER = "hepta.hia_safe_core_dual_validation.validate_dual_q32_artifact"
PROPERTY = ("All-raw-input dual-borrow Core-to-final-ELF return/abort/caller-bytes refinement, "
            "ordered extent/null/wrap/alias guards, machine memory bounds and SysV preservation")
CLAIMS = {
    **BASE_CLAIMS, **WORD_MEMORY_CLAIMS,
    "two_borrowed_ranges_share_one_caller_byte_array": True,
    "raw_argument_abi_rejection_order_checked": True,
    "mutating_alias_is_checked_not_assumed_away": True,
    "unsigned64_checked_mul_and_cl_shift_in_independent_model": True,
    "whole_recursive_ndu_objective_proved": False,
}
ASSUMPTIONS = [
    BASE_ASSUMPTIONS[0],
    ("Each numerically admitted nonempty range has a live initialized synchronous allocation "
     "disjoint from the active stack. Pairwise overlap is checked by the wrapper, not assumed "
     "away for its raw rejection states. After all ABI guards, the mutable range is exclusive."),
    *BASE_ASSUMPTIONS[2:],
]
LIMITS = {
    **SOURCE_LIMITS,
    "smt_query_bytes": 16 * 1024 * 1024,
    "smt_total_query_bytes": 64 * 1024 * 1024,
    "counterexample_model_bytes": 1024 * 1024,
    "maximum_validation_ms": 60000,
}
CHECKER_SOURCE_FILES = tuple(dict.fromkeys((
    *BASE_CHECKER_FILES, "hia_safe_core_dual_memory.py", "hia_safe_core_dual_arithmetic.py",
    "hia_safe_core_dual_source.py", "hia_safe_core_dual_x64.py", "hia_safe_core_dual_validation.py",
)))


def checker_source_identity():
    return {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in CHECKER_SOURCE_FILES}


def validate_dual_q32_artifact(document, object_bytes, final_bytes, *,
                               foreign_buffer_exports, timeout_ms=15000, query_directory=None):
    """Prove all five obligations on exact supplied bytes, or retain rejection.

    No scalar layout, producer reemission or selected-input shortcut is
    inferred. There is one original deadline, including source/ELF/model
    preparation, all queries, witness retention and final identity rechecks.
    """
    require(type(object_bytes) is bytes and type(final_bytes) is bytes,
            "dual supplied object/final inputs must be exact immutable bytes")
    require(type(timeout_ms) is int and 100 <= timeout_ms <= LIMITS["maximum_validation_ms"],
            "dual validation timeout must be exactly 100..60000 ms")
    started = time.monotonic()
    deadline = started + timeout_ms / 1000
    checked = verify_program(document)
    fn, blocks = dual_profile(checked, foreign_buffer_exports=foreign_buffer_exports)
    identity = checker_source_identity()
    binding = bind_final_artifact(object_bytes, final_bytes, fn["name"])
    try:
        z = importlib.import_module("z3")
    except ImportError as exc:
        raise SafeCoreRejected("pinned Z3 is unavailable; no dual proof") from exc
    solver_identity = _solver_identity(z)
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)
    theory = DualTheory(z, timeout_ms)
    theory.started, theory.deadline = started, deadline
    theory.check_time()
    theory.arguments(fn, extent=foreign_buffer_exports[0][1])
    reference = theory.reference(fn, blocks)
    machine = DualExecutor(theory, binding)
    observed = machine.run()
    assumptions = machine.caller_assumptions()
    obligations = dual_obligations(theory, machine, reference, observed)
    reports, query_bytes_total = [], 0
    subject = {
        "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
        "object_sha256": sha256(object_bytes).hexdigest(),
        "final_image_sha256": sha256(final_bytes).hexdigest(),
        "entry_symbol": fn["name"], "foreign_buffer_exports": [list(pair) for pair in foreign_buffer_exports],
    }

    def report(status, *, complete):
        return {
            "schema": SCHEMA, "profile": ARTIFACT_PROFILE,
            "artifact_input_profile": ARTIFACT_PROFILE, "validation_mode": "independent_supplied_bytes",
            "ok": status == "smt_validated", "status": status, "complete": complete,
            "subject": dict(subject), "property": PROPERTY,
            "checker": {"name": CHECKER, "source_identity": identity,
                        "solver": solver_identity, "producer_reemission_used": False},
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "core_schema": checked.as_dict()["schema"], "backend_implementation_sha256": None,
            "source_identity": identity, "solver": solver_identity, "image_binding": binding["binding"],
            "function": fn["name"], "foreign_buffer_exports": subject["foreign_buffer_exports"],
            "model_counts": {
                "decoded_instructions": len(machine.code), "symbolic_machine_steps": machine.steps,
                "machine_terminal_paths": len(observed), "core_terminal_paths": len(reference),
                "maximum_observed_stack_bytes": -machine.minimum_stack_offset,
            },
            "obligations": list(reports), "claims": dict(CLAIMS) if complete else {},
            "assumptions": list(ASSUMPTIONS), "limits": dict(LIMITS),
            "unproved_obligations": [dict(item) for item in UNPROVED_OBLIGATIONS],
            "elapsed_seconds": time.monotonic() - started,
        }

    def refuse(message):
        raise SafeCoreRejected(message, validation=report("unknown", complete=False))

    def check_deadline():
        if time.monotonic() >= deadline:
            refuse("original dual validation deadline expired; no completed proof")

    def check_identity():
        if identity != checker_source_identity() or solver_identity != _solver_identity(z):
            refuse("dual checker or solver identity changed during validation")
        check_deadline()

    for index, (name, violation, expected) in enumerate(obligations):
        check_deadline()
        solver = z.Solver(ctx=theory.ctx)
        solver.add(*assumptions, violation)
        query = (solver.sexpr() + "\n(check-sat)\n").encode()
        if (len(query) > LIMITS["smt_query_bytes"]
                or len(query) > LIMITS["smt_total_query_bytes"] - query_bytes_total):
            refuse("dual SMT byte budget exceeded")
        query_bytes_total += len(query)
        filename = f"{index:02d}-{name}.smt2"
        row = {
            "name": name, "result": "not_run", "expected": expected,
            "query_sha256": sha256(query).hexdigest(), "elapsed_seconds": 0.0,
            "solver_timeout_ms": 0, "reason_unknown": "deadline_before_solver",
        }
        if retained is not None:
            with (retained / filename).open("xb") as stream:
                stream.write(query)
            row["query_file"] = filename
        reports.append(row)
        if retained is not None:
            (retained / (filename + ".result.json")).write_text(json.dumps(row, indent=2) + "\n")
        check_deadline()
        solver_timeout_ms = max(1, int((deadline - time.monotonic()) * 1000))
        solver.set(timeout=solver_timeout_ms)
        before = time.monotonic()
        result = str(solver.check())
        row.update(
            result=result, elapsed_seconds=time.monotonic() - before,
            solver_timeout_ms=solver_timeout_ms,
            reason_unknown=solver.reason_unknown() if result == "unknown" else None,
        )
        if retained is not None:
            (retained / (filename + ".result.json")).write_text(json.dumps(row, indent=2) + "\n")
        check_deadline()
        if result != expected:
            counterexample = None
            if result == "sat" and expected == "unsat":
                model = solver.model()
                abi_words = [model.eval(value, model_completion=True).as_long()
                             for value in theory.words]
                initial_rsp = model.eval(machine.sp, model_completion=True).as_long()
                model.eval(theory.memory, model_completion=True)
                model_smt2 = model.sexpr()
                if len(model_smt2.encode()) > LIMITS["counterexample_model_bytes"]:
                    refuse("dual counterexample retention budget exceeded")
                counterexample = {
                    "abi_words": abi_words, "initial_rsp": initial_rsp,
                    "obligation": name, "model_smt2": model_smt2,
                }
            check_deadline()
            if counterexample is not None:
                check_identity()
            raise SafeCoreRejected(
                name + ": " + result, counterexample=counterexample,
                validation=report("refuted" if counterexample is not None else "unknown", complete=False))
    require(tuple((row["name"], row["expected"]) for row in reports) == ARTIFACT_OBLIGATIONS,
            "dual completed obligation inventory differs")
    check_identity()
    return report("smt_validated", complete=True)
