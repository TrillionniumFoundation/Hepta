"""Fresh per-function native word proofs for a bounded supplied call closure.

HIA owns complete object/final ELF binding, machine/frame projection, Core
arithmetic/call summaries, bit blasting and SAT search. Python still admits and
marshals Core, selects images, orchestrates obligations and retains evidence. This module neither
qualifies the installed MCP service nor grants execution/adoption authority.
There is no hosted solver, machine executor or finite-table fallback.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import time

from . import hia_safe_core as core
from .hia_cnf_native import NativeCnf, SAT, selected_cnf
from .hia_loaded_source import loaded_checker_identity
from .hia_optimization import _native_circuit_decision, _native_solver_identity
from .hia_safe_core_calls import _profile, CallProofRejected, LIMITS, ASSUMPTIONS
from .hia_safe_core_call_binder_native import NativeCallELFBinder, selected_call_binder
from .hia_safe_core_call_projector_native import NativeCallProjector, machine_call_frame, selected_call_projector
from .hia_safe_core_x64_decode_native import NativeSafeCoreX64Decode, selected_safe_core_x64_decode


PROFILE = "hia.safe-core.pure-acyclic-calls.native-word-circuit.x86_64.v1"
NATIVE_ASSUMPTIONS = [*ASSUMPTIONS[:3],
    "The identified Core admission, HIA ELF binding/instruction/frame/Core circuit models, HIA CNF/SAT images and host are trusted; complete ISA and host soundness are not kernel-proved.",
    *ASSUMPTIONS[4:]]
SOURCE_FILES = ("hia_safe_core_calls_native.py", "hia_safe_core_calls.py",
                "hia_optimization.py", *core.CHECKER_SOURCE_FILES)


def require(value, message, *, validation=None):
    if not value:
        raise CallProofRejected("native closure: " + message, validation=validation)


def _identity(decoder, projector, cnf, binder):
    return loaded_checker_identity(__name__, SOURCE_FILES, (
        ("call_elf_binder", "hia_safe_core_call_binder_native.py", binder),
        ("call_projector", "hia_safe_core_call_projector_native.py", projector),
        ("x64_decoder", "hia_safe_core_x64_decode_native.py", decoder),
        ("cnf", "hia_cnf_native.py", cnf),
    ))


def _caller_contract():
    # The private-entry vector fixture needs 128 bytes above the entry RSP.
    # Stack addresses are otherwise abstract offsets in the native model.
    nodes = [(1, 64, 0, 0, 0), (2, 64, 0, 0, 16384), (2, 64, 0, 0, (1 << 64) - 128),
             (2, 64, 0, 0, 15), (2, 64, 0, 0, 8),
             (15, 1, 0, 1, 0), (13, 1, 0, 2, 0), (3, 64, 0, 3, 0), (7, 1, 7, 4, 0),
             (3, 1, 5, 6, 0), (3, 1, 9, 8, 0), (2, 1, 0, 0, 0)]
    return nodes, [(10, 11)], None


def _graphs(decoder, functions):
    result, path_counts = {}, {}
    for name, function in functions.items():
        blocks = {block["id"]: block for block in function["blocks"]}
        names = tuple(blocks)
        edges, _ = core._core_graph_edges(blocks)
        planned = decoder.core_graph_plan(edges, names.index(function["entry"]), LIMITS["core_paths"])
        require(planned is not None, "native Core CFG planner refused")
        order, paths = planned
        result[name] = blocks, tuple(names[index] for index in order)
        path_counts[name] = paths
    return result, path_counts


def validate_native_call_artifact(document, object_bytes, final_bytes, *, export,
                                  timeout_ms=15000, query_directory=None,
                                  decoder=None, projector=None, cnf=None, binder=None):
    """Fresh exact supplied-byte proof with every semantic circuit solved in HIA.

    Selecting an absent/refusing component is a refusal. A saved Python or HIA
    report is never consumed as proof authority, and no fallback is attempted.
    """
    require(type(timeout_ms) is int and 100 <= timeout_ms <= LIMITS["total_timeout_ms"],
            "timeout must be 100..60000 ms")
    started = time.monotonic_ns()
    deadline = started + timeout_ms * 1_000_000
    checked, functions, edges, order = _profile(document, export)
    binder = selected_call_binder() if binder is None else binder
    require(type(binder) is NativeCallELFBinder, "source-bound native ELF binder is required")
    binding = binder.bind(object_bytes, final_bytes, tuple(functions), export)
    require(binding is not None, "native complete object/final ELF binding refused")
    decoder = selected_safe_core_x64_decode() if decoder is None else decoder
    projector = selected_call_projector() if projector is None else projector
    cnf = selected_cnf() if cnf is None else cnf
    require(type(decoder) is NativeSafeCoreX64Decode and type(projector) is NativeCallProjector
            and type(cnf) is NativeCnf, "all native semantic component types are required")
    identity = _identity(decoder, projector, cnf, binder)
    solver_identity = _native_solver_identity(cnf)
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)
    report = {"schema": "hepta.hia.safe-core-native-call-machine-validation.v1",
              "profile": PROFILE, "status": "unknown", "ok": False, "complete": False,
              "subject": {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                          "object_sha256": binding["binding"]["object_sha256"],
                          "final_image_sha256": binding["binding"]["final_image_sha256"],
                          "entry_symbol": export},
              "image_binding": binding["binding"], "source_identity": identity, "solver": solver_identity,
              "functions": [], "obligations": [], "assumptions": NATIVE_ASSUMPTIONS,
              "component_limits": {"circuit_nodes": 256, "machine_branch_depth": 4,
                                   "machine_steps_across_paths": 65536, "stack_bytes": 16384},
              "claims": {"all_input_refinement_per_function_and_entry": False,
                         "exact_actual_callee_bytes_and_targets_bound": False,
                         "internal_vector_ABI_and_call_return_stack_checked": False,
                         "whole_language_soundness_proved": False, "execution_authority_granted": False,
                         "installed_native_service_qualified": False, "loaded_bytes_observed": False},
              "native_owned_roles": ["complete_object_final_ELF_binding", "instruction_decode", "machine_call_frame_projection",
                                     "Core_scalar_and_call_formula_projection", "bit_blast", "SAT_search",
                                     "SAT_word_witness_check", "SMT_query_format"],
              "remaining_hosted_roles": ["Core_admission_and_closure_transport",
                                        "native_image_selection", "obligation_orchestration",
                                        "evidence_retention", "dynamic_loading_and_mapping_observer"],
              "hosted_solver_used": False, "hosted_machine_executor_used": False,
              "hosted_ELF_parser_used": False,
              "producer_reemission_used": False, "producer_summary_consumed": False,
              "finite_input_enumeration_used": False}

    def remaining():
        require(time.monotonic_ns() < deadline, "whole native proof deadline exhausted", validation=report)

    try:
        graphs, path_counts = _graphs(decoder, functions)
        indices = {name: index for index, name in enumerate(functions)}
        roots = [("__hia_native_fn_" + str(indices[name]), name) for name in order] + [(export, export)]
        for symbol, name in roots:
            remaining()
            needed = {name}
            pending = [name]
            while pending:
                for target in edges[pending.pop()]:
                    if target not in needed:
                        needed.add(target)
                        pending.append(target)
            closure = {callee: graphs[callee] for callee in order if callee in needed}
            projected = cnf.project_scalar_calls(name, ((functions, closure), (functions, closure)),
                                                 totality=False, expansion_limit=LIMITS["call_expansions"])
            require(projected is not None, "native original-Core call projection refused", validation=report)
            expected, expansions = projected
            frame, decoded = machine_call_frame(decoder, binding, functions, edges, symbol)
            machine = projector.project(frame)
            require(machine is not None, "native actual machine/frame projection refused", validation=report)
            counts = {key: machine[key] for key in ("machine_steps", "machine_paths", "maximum_stack_bytes")}
            observed = machine["nodes"], machine["value"], machine["aborted"], counts
            circuits = cnf.bind_artifact_circuits(observed, expected, len(functions[name]["params"]),
                                                 signed_return=False)
            require(circuits is not None, "native cross-model circuit binding refused", validation=report)
            no_violation = (), (), None
            obligations = (_caller_contract(), no_violation, no_violation, *circuits)
            require(len(obligations) == len(core.ARTIFACT_OBLIGATIONS),
                    "native complete obligation inventory differs", validation=report)
            report["functions"].append({"symbol": symbol, "core_function": name,
                "root_ABI": "SysV_AMD64" if symbol == export else "internal_vector",
                "core_expansions": expansions, "decoded_instructions": decoded,
                "Core_root_CFG_paths": path_counts[name], **counts})
            for index, ((obligation, expected_result), circuit) in enumerate(zip(core.ARTIFACT_OBLIGATIONS, obligations, strict=True)):
                remaining()
                before = time.monotonic_ns()
                solved = _native_circuit_decision(cnf, circuit, deadline, restart_search=index >= 3)
                require(solved is not None, "native solver returned unknown or exhausted its lease", validation=report)
                verdict, model, discharge, formula = solved
                require(discharge["method"] == "native_hia_core_circuit"
                        and "assignments_checked" not in discharge,
                        "finite enumeration is not an admitted proof method", validation=report)
                result = "sat" if verdict == SAT else "unsat"
                query = decoder.format_proof_query(formula)
                row = {"symbol": symbol, "core_function": name, "name": obligation,
                       "expected": expected_result, "result": result, "query_sha256": sha256(query).hexdigest(),
                       "elapsed_seconds": (time.monotonic_ns() - before) / 1_000_000_000,
                       "native_cnf": discharge}
                if index in (1, 2):
                    row["structural_reduction"] = "HIA_closed_call_frame_and_vector_authority_all_paths"
                filename = str(len(report["obligations"])).zfill(3) + "-" + symbol + "-" + obligation + ".smt2"
                if retained is not None:
                    row["query_file"] = filename
                    (retained / filename).write_bytes(query)
                report["obligations"].append(row)
                if result != expected_result:
                    counterexample = {"symbol": symbol, "obligation": obligation,
                                      "abi_words": [(model >> (1 + 64 * word)) & ((1 << 64) - 1)
                                                    for word in range(len(functions[name]["params"]))]}
                    report.update(status="refuted", counterexample=counterexample)
                    row["counterexample"] = counterexample
                if retained is not None:
                    (retained / (filename + ".result.json")).write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
                remaining()
                if result != expected_result:
                    raise CallProofRejected("native " + obligation + ": " + result,
                                            validation=report, counterexample=counterexample)
        require(identity == _identity(decoder, projector, cnf, binder) and solver_identity == _native_solver_identity(cnf),
                "native source or image identity changed", validation=report)
        require(len(report["obligations"]) == len(roots) * len(core.ARTIFACT_OBLIGATIONS),
                "complete native per-function proof inventory differs", validation=report)
        remaining()
        report.update(status="native_smt_validated", ok=True, complete=True)
        report["claims"].update(all_input_refinement_per_function_and_entry=True,
                                exact_actual_callee_bytes_and_targets_bound=True,
                                internal_vector_ABI_and_call_return_stack_checked=True)
        return report
    except CallProofRejected as error:
        if error.validation is not None:
            raise
        raise CallProofRejected(str(error), validation=report) from error
    finally:
        report["elapsed_seconds"] = (time.monotonic_ns() - started) / 1_000_000_000


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
