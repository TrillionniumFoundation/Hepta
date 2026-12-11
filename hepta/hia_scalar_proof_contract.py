"""Scope for the public scalar validators, including non-proof outcomes.

These fields describe the checker that ran and the property it attempted. They
are not a proof of the Python implementation, an ISA theorem, or permission to
execute code. Existing result fields remain available to existing consumers.
"""
from __future__ import annotations

from copy import deepcopy
from contextvars import ContextVar
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

# Scalar validators import this contract before clients may load Z3 themselves.
# Install controlled admission now; the optional solver is still loaded on use.
from . import hia_solver_environment as _solver_environment
from .hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from .hia_verified_input_identity import INPUT_SOURCE_FILES

SCHEMA = "hepta.hia.scalar-proof-scope.v1"
STRUCTURAL_TOTALITY_CHECKER = "hia-structural-totality"
CIRCUIT_TOTALITY_CHECKER = "hia-native-cnf-totality"
CIRCUIT_TRANSLATION_CHECKER = "hia-native-cnf-translation"
CIRCUIT_BOUND_CHECKER = "hia-native-cnf-feedback-bound"
FIELDS = ("subject", "property", "profile", "assumptions", "checker", "unproved_obligations")
PROVED_MEANING = (
    "The identified SMT checker established only the stated property for the "
    "identified Core subject within this profile and under these assumptions. "
    "Unproved obligations remain open; this is neither global safety nor execution authority."
)

_PROPERTIES = {
    "validate_translation": (
        "all_input_return_and_first_trap_equivalence",
        "For every well-typed argument tuple, the selected before and after functions "
        "have the same return values or the same first specified Core trap code."),
    "validate_scalar_calls": (
        "all_input_call_closure_return_and_first_trap_equivalence",
        "For every well-typed argument tuple, the selected before and after direct-call "
        "closures have the same return values or the same first specified Core trap code."),
    "validate_bounded_translation": (
        "all_input_feedback_bound_and_return_and_first_trap_equivalence",
        "For every well-typed argument tuple, the original selected function traverses "
        "the identified feedback edge at most max_backedges times, and the candidate "
        "preserves its return values or first specified Core trap code. The bound is "
        "a checked obligation, not an assumed loop bound."),
    "validate_scalar_totality": (
        "all_input_normal_return",
        "For every well-typed argument tuple, the selected function reaches a normal "
        "Core return with no specified Core trap or missing symbolic outcome."),
    "validate_scalar_call_totality": (
        "all_input_call_closure_normal_return",
        "For every well-typed argument tuple, the selected direct-call closure reaches "
        "a normal Core return with no specified Core trap or missing symbolic outcome."),
}
_MODULES = {
    "validate_translation": "hia_translation_validation",
    "validate_scalar_calls": "hia_scalar_call_validation",
    "validate_bounded_translation": "hia_bounded_unroll",
    "validate_scalar_totality": "hia_scalar_totality",
    "validate_scalar_call_totality": "hia_scalar_totality",
}
_DEPENDENCIES = tuple(sorted(set(CORE_ADMISSION_SOURCE_FILES) | set(INPUT_SOURCE_FILES) | {
    "hia_scalar_proof_contract.py", "hia_translation_validation.py",
    "hia_program.py", "hia_capability_flow.py", "hia_opcodes.py", "hia_schema.py",
    "hia_json_preflight.py", "hia_program_composite.py", "hia_program_runtime.py",
    "hia_bounded_memory.py", "hia_optimization.py", "hia_program_llvm.py",
    "hia_solver_environment.py", "hia_solver_identity.py", "hia_loaded_source.py",
}))
_PROGRAM_CAPTURE = ContextVar("hia_scalar_proof_program_capture", default=None)


def bind_nominal_program_execution(function):
    """Observe actual whole-program admission through every proof return path.

    The public entry retains its original profile and refusal conditions. The
    finally block also removes observers if an unexpected exception escapes.
    No optional program is selected merely to identify a checker.
    """
    @wraps(function)
    def checked(*args, **kwargs):
        from .hia_nominal_program_observation import NominalProgramCapture, _OBSERVERS
        capture = NominalProgramCapture()
        capture_token = _PROGRAM_CAPTURE.set(capture)
        observer_token = _OBSERVERS.set((*_OBSERVERS.get(), capture.observe))
        try:
            return function(*args, **kwargs)
        finally:
            _OBSERVERS.reset(observer_token)
            _PROGRAM_CAPTURE.reset(capture_token)
    return checked


def _item(identity, statement):
    return {"id": identity, "statement": statement}


def _source_identity(name):
    names = set(_DEPENDENCIES) | {_MODULES[name] + ".py"}
    if name == "validate_scalar_call_totality":
        names.add("hia_scalar_call_validation.py")
    from .hia_scalar_symbolic_native import selected_scalar_symbolic

    native = selected_scalar_symbolic()
    if native is not None:
        names.add("hia_scalar_symbolic_native.py")
    hashes = {n: sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in sorted(names)}
    if native is not None:
        hashes["scalar_symbolic.image.bin"] = native.image_sha256
    from .hia_cnf_native import selected_cnf
    from .hia_scalar_reference_native import selected_scalar_reference

    for label, adapter, selected in (
        ("cnf", "hia_cnf_native.py", selected_cnf()),
        ("scalar_reference", "hia_scalar_reference_native.py", selected_scalar_reference()),
    ):
        if selected is not None:
            hashes[adapter] = sha256(Path(__file__).with_name(adapter).read_bytes()).hexdigest()
            hashes[label + ".image.bin"] = selected.image_sha256
    return hashes


def begin_scalar_proof(name):
    """Observe named checker inputs before checking; an absent identity fails closed."""
    scope = {"name": name, "source_identity": None,
             "native_program_capture": _PROGRAM_CAPTURE.get()}
    try:
        scope["source_identity"] = _source_identity(name)
    except (OSError, ValueError) as error:
        scope["identity_error"] = type(error).__name__
    return scope


def _solver_identity(result):
    solver = result.get("bound_solver") if "bound_solver" in result else result.get("solver")
    if not isinstance(solver, dict):
        return None
    if isinstance(solver.get("identity"), dict):
        return solver["identity"]
    if "binding_sha256" in solver and "library_sha256" in solver:
        return solver
    return None


def _unestablished(result, reason):
    result.update(status="unknown", reason=reason, counterexample=None)
    for key, value in result.get("claims", {}).items():
        if value is True:
            result["claims"][key] = False


def _current_solver_identity(solver):
    """Rebind a Z3 conclusion at publication, after query and witness replay.

    Loading and recording a qualified installation before solving does not
    establish that the same payload still owns the completed proof. Native
    HIA choices are separately bound by the selected-image source inventory.
    Do not import a replacement Z3 module here or authorize a missing one.
    """
    if solver.get("name") != "Z3":
        return True
    module = sys.modules.get("z3")
    if module is None:
        return False
    fresh = _solver_environment.solver_identity(
        module, include_path="library_path" in solver)
    return _same_plain_json(solver, fresh)


def finish_scalar_proof(result, scope, *, started_ns=None, deadline_ms=None):
    """Bind the actual outcome without promoting checks, tests, or unknowns to proofs."""
    name = scope["name"]
    identity = scope["source_identity"]
    solver = _solver_identity(result)
    programs, program_error = [], None
    capture = scope.get("native_program_capture")
    if capture is not None:
        try:
            capture.check_owners()
        except Exception as error:
            program_error = type(error).__name__
            _unestablished(result, "scope_native_program_identity_changed_or_unavailable")
    if result["status"] in {"proved", "disproved"}:
        try:
            if identity is None or identity != _source_identity(name):
                _unestablished(result, "scope_checker_identity_changed_or_unavailable")
            elif solver is None:
                _unestablished(result, "scope_solver_identity_unavailable")
        except (OSError, ValueError):
            _unestablished(result, "scope_checker_identity_unavailable")
        # Totality's two entries already recheck their actual solver in their
        # mandatory finalization paths. Repeating that complete wheel capture
        # here spends the same frozen proof budget twice without a new gate.
        if (result["status"] in {"proved", "disproved"}
                and name in {"validate_translation", "validate_scalar_calls", "validate_bounded_translation"}):
            try:
                if not _current_solver_identity(solver):
                    _unestablished(result, "scope_solver_identity_changed_or_unavailable")
            except Exception:
                # A missing, replaced or unreadable solver is incomplete
                # evidence. Preserve the scoped report, never a proof claim.
                _unestablished(result, "scope_solver_identity_changed_or_unavailable")
    if capture is not None and program_error is None:
        try:
            # Every owner/solver callback above has completed. Independently
            # re-read the selected executable and complete captured inputs at
            # this terminal boundary, inside the original proof deadline.
            programs = capture.records()
        except Exception as error:
            program_error = type(error).__name__
            _unestablished(result, "scope_native_program_identity_changed_or_unavailable")
    if started_ns is not None:
        result["wall_ns"] = time.monotonic_ns() - started_ns
        if (type(deadline_ms) is int and deadline_ms > 0
                and result["wall_ns"] > deadline_ms * 1_000_000
                and result["status"] in {"proved", "disproved"}):
            _unestablished(result, "proof_deadline_exhausted")
    totality = name in {"validate_scalar_totality", "validate_scalar_call_totality"}
    subject = {"kind": "canonical_core" if totality else "canonical_core_comparison",
               "function": result.get("function"),
               "selection": "selected_public_scalar_call_closure" if "call" in name
                            else "selected_public_scalar_function"}
    keys = ("program_sha256", "input_sha256") if totality else (
        "before_sha256", "after_sha256", "before_input_sha256", "after_input_sha256")
    subject.update({key: result.get(key) for key in keys})
    if "call_closures" in result:
        subject["call_closures"] = deepcopy(result["call_closures"])
    if "call_closure" in result:
        subject["call_closure"] = deepcopy(result["call_closure"])
    if name == "validate_bounded_translation":
        subject.update(reference_sha256=result.get("reference_sha256"),
                       feedback_edge=deepcopy(result.get("feedback_edge")),
                       max_backedges=result.get("max_backedges"))
    property_id, statement = _PROPERTIES[name]
    assumptions = [
        _item("typed_inputs", "The quantified domain is every argument tuple of the selected verified Core signature and its fixed-width scalar types."),
        _item("core_semantics", "The qualified primitive v1-v7 Core scalar semantics, trap ordering and the declared profile limits define the observations."),
        _item("trusted_implementation", "The listed Python checker, verifier, encoder and counterexample replay implementations are trusted; their correctness is not machine-proved."),
        _item("loaded_source", "The executing imported code corresponds to the recorded on-disk source inventory; no concurrent code, solver or process tampering occurs. Source hashes do not attest loaded memory."),
        _item("solver", "The identified Z3 Python binding and native library correctly answer the generated bit-vector queries; Python, the host OS and hardware execute them correctly."),
        _item("point_of_use", "Consumers rebind the exact Core and recompute the required proof at use; a serialized result never grants execution authority."),
    ]
    obligations = [
        _item("checker_soundness", "A machine-checked correctness theorem for the Python verifier, SMT encoders, replay and Z3 remains open."),
        _item("whole_language", "No theorem for all HIA programs or constructs outside this scalar profile is established."),
        _item("other_exports", "Behavior or totality of other public exports is not established by this selected-entry proof."),
        _item("core_to_machine", "Compilation, actual native bytes and ISA refinement are not checked by this Core query."),
        _item("abi_ffi_loading", "ABI, FFI, linking, loading and host-memory contracts require separate validation."),
        _item("resources", "Physical resource quotas, VM instruction budgets, wall time, energy and performance gains are not proved."),
        _item("concurrency", "Concurrency, signals, faults, side channels and hostile process modification are outside this proof."),
    ]
    if not totality:
        obligations.append(_item("normal_return_totality", "Equivalence may preserve a trap; it does not establish that every input returns normally."))
    if result["status"] != "proved":
        obligations.append(_item("requested_property", "The requested property is not established by this result; inspect status, reason and any replayed counterexample."))
    kind = "trusted_executable_smt_checker"
    method = "SMT unsatisfiability; concrete canonical-interpreter replay for counterexamples"
    meaning = PROVED_MEANING
    checker_name = result.get("bound_solver", result.get("solver", {})).get("name")
    if totality and checker_name == STRUCTURAL_TOTALITY_CHECKER:
        kind = "trusted_executable_structural_checker"
        method = "Typed scalar DAG, nontrapping operations and return-only sinks; no SMT"
        if name == "validate_scalar_call_totality":
            method = "Typed scalar DAGs and acyclic nontrapping direct-call closure; no SMT"
        meaning = PROVED_MEANING.replace("SMT checker", "HIA structural checker")
        assumptions[2] = _item("trusted_implementation", "The canonical verifier and selected HIA graph and nontrapping-instruction checks are trusted, not machine-proved.")
        assumptions[4] = _item("termination_rule", "Every transition in the verified finite DAG leads to a successor or to a normal return; its admitted fixed-width scalar operations cannot trap.")
        if name == "validate_scalar_call_totality":
            assumptions[4] = _item("termination_rule", "Every admitted CFG and the direct-call graph are acyclic; each scalar operation or already resolved call returns without trapping.")
        obligations[0] = _item("checker_soundness", "A machine-checked correctness theorem for the canonical verifier and HIA structural checker remains open.")
    elif name == "validate_bounded_translation" and checker_name == CIRCUIT_BOUND_CHECKER:
        kind = "trusted_executable_hia_circuit_checker"
        method = "HIA projection and CNF search for truncation or missing outcomes; separate first-trap equivalence query"
        meaning = PROVED_MEANING.replace("SMT checker", "bounded HIA checker")
        assumptions[2] = _item("trusted_implementation", "The canonical verifier, finite unfolding, HIA marker projection, and independent Core replay are trusted, not machine-proved.")
        assumptions[4] = _item("solver", "The identified HIA solver correctly decides the projected bound query; the nested equivalence has its own checker and assumptions.")
        obligations[0] = _item("checker_soundness", "A machine-checked correctness theorem for finite unfolding, native marker encoding, search and replay remains open.")
    elif (name, checker_name) in {("validate_scalar_totality", CIRCUIT_TOTALITY_CHECKER),
                                 ("validate_scalar_call_totality", CIRCUIT_TOTALITY_CHECKER),
                                 ("validate_translation", CIRCUIT_TRANSLATION_CHECKER),
                                 ("validate_scalar_calls", CIRCUIT_TRANSLATION_CHECKER)}:
        kind = "trusted_executable_hia_circuit_checker"
        query = "any input without a normal return" if totality else "an observable difference or missing terminal outcome"
        search = ("exhaustive finite word-table search"
                  if result["solver"]["discharge"]["method"] == "native_hia_exhaustive_word_table"
                  else "CNF search")
        method = f"HIA word-circuit projection and {search} for {query}; independent Core replay for counterexamples"
        meaning = PROVED_MEANING.replace("SMT checker", "HIA circuit checker")
        assumptions[2] = _item("trusted_implementation", "The canonical verifier, typed circuit projection and independent Core replay are trusted, not machine-proved.")
        assumptions[4] = _item("solver", "The selected HIA word-circuit evaluator or Boolean solver correctly answers the projected counterexample query.")
        obligations[0] = _item("checker_soundness", "A machine-checked correctness theorem for the Core projection, native circuit encoding, solver and replay remains open.")
    result.update(proof_scope_schema=SCHEMA, proved_meaning=meaning,
        subject=subject, property={"id": property_id, "statement": statement},
        assumptions=assumptions, unproved_obligations=obligations,
        checker={"name": "hepta." + _MODULES[name] + "." + name,
                 "kind": kind,
                 "method": method,
                 "source_identity": deepcopy(identity),
                 "source_identity_sha256": sha256(json.dumps(identity, sort_keys=True,
                     separators=(",", ":")).encode()).hexdigest() if identity is not None else None,
                 "source_identity_error": scope.get("identity_error"),
                 "runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
                 "solver": deepcopy(solver), "machine_checked_implementation": False},
        execution_authority=False)
    if programs:
        result["checker"]["native_programs"] = programs
        result["assumptions"].append(_item("native_nominal_admission",
            "The actually observed source-bound HIA nominal program performs complete input admission; its executable and selection were rechecked, but its semantic refinement is not machine-proved."))
    if program_error is not None:
        result["checker"]["native_program_identity_error"] = program_error
    return result


def _same_plain_json(left, right):
    # Scope is an inert JSON contract. Python subclasses must not spoof
    # equality to remove assumptions or turn a different subject into a match.
    if type(left) is not type(right):
        return False
    if type(right) is dict:
        return (len(left) == len(right) and all(type(key) is str for key in left)
                and all(key in left and _same_plain_json(left[key], value)
                        for key, value in right.items()))
    if type(right) is list:
        return len(left) == len(right) and all(_same_plain_json(a, b) for a, b in zip(left, right))
    return type(right) in (str, int, float, bool, type(None)) and left == right


def same_scalar_proof_scope(receipt, fresh):
    """Require the newly recomputed scope, not a caller's broadened description."""
    if not all(key in receipt and _same_plain_json(receipt[key], fresh[key])
               for key in (*FIELDS, "proof_scope_schema", "proved_meaning", "execution_authority")):
        return False
    if fresh.get("equivalence") is not None:
        return (type(receipt.get("equivalence")) is dict
                and same_scalar_proof_scope(receipt["equivalence"], fresh["equivalence"]))
    return True
