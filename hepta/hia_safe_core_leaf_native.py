"""Fresh HIA-owned supplied-byte proof for the explicit zero-call u8 leaf.

HIA owns complete ELF binding, instruction decoding, closed leaf policy,
machine/Core circuits and SAT discharge. Core admission/transport, source/image
selection, obligation orchestration and evidence retention remain hosted in
this development API. It never falls back to a hosted ELF parser, executor,
solver, producer re-emission or finite input table. Installed service, loading,
execution and adoption authority are separate and remain false.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import time

from . import hia_safe_core as core
from .hia_cnf_native import NativeCnf, SAT, SOURCE as CNF_SOURCE, selected_cnf
from .hia_loaded_source import loaded_checker_identity
from .hia_optimization import _native_circuit_decision, _native_solver_identity
from .hia_program import verify_program
from .hia_safe_core_leaf_binder_native import NativeLeafELFBinder, SOURCE as BINDER_SOURCE, selected_leaf_binder
from .hia_safe_core_leaf_elf import LEAF_LAYOUT
from .hia_safe_core_x64 import SafeCoreMachineRejected
from .hia_safe_core_x64_decode_native import NativeSafeCoreX64Decode, SOURCE as DECODER_SOURCE, selected_safe_core_x64_decode

PROFILE = "hia.safe-core.pure-u8-scalar-leaf.native-word-circuit.x86_64.v1"
SOURCE_FILES = ("hia_safe_core_leaf_native.py", "hia_optimization.py", *core.CHECKER_SOURCE_FILES)


def require(value, message, *, validation=None, counterexample=None):
    if not value:
        raise core.SafeCoreRejected("native leaf: " + message, validation=validation,
                                    counterexample=counterexample)


def _identity(decoder, cnf, binder):
    for image, path in ((binder, BINDER_SOURCE), (decoder, DECODER_SOURCE), (cnf, CNF_SOURCE)):
        require(image.admitted_source_sha256 == sha256(path.read_bytes()).hexdigest(),
                "native image is not bound to the exact current source")
    return loaded_checker_identity(__name__, SOURCE_FILES, (
        ("leaf_elf_and_instruction_policy", "hia_safe_core_leaf_binder_native.py", binder),
        ("x64_decoder", "hia_safe_core_x64_decode_native.py", decoder),
        ("cnf", "hia_cnf_native.py", cnf),
    ))


def validate_native_leaf_artifact(document, object_bytes, final_bytes, *,
                                  artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=None,
                                  timeout_ms=15000, query_directory=None,
                                  decoder=None, cnf=None, binder=None):
    """Prove the original Core against freshly bound final machine bytes.

    Only this separately named native API admits its new owner. The original
    ordinary/call binders and validate_safe_core_artifact refusal are unchanged.
    No serialized report or caller-supplied decoded frame is an input.
    """
    require(type(object_bytes) is bytes and type(final_bytes) is bytes,
            "complete immutable supplied object and final bytes required")
    require(type(artifact_layout) is str and artifact_layout == LEAF_LAYOUT,
            "the original explicit leaf layout is required")
    require(scalar_instruction_profile is None or type(scalar_instruction_profile) is str
            and scalar_instruction_profile == core.LEAF_IMMEDIATE_POLICY,
            "unknown leaf instruction policy")
    require(type(timeout_ms) is int and 100 <= timeout_ms <= 60000, "timeout must be 100..60000 ms")
    started = time.monotonic_ns()
    deadline = started + timeout_ms * 1_000_000
    binder = selected_leaf_binder() if binder is None else binder
    decoder = selected_safe_core_x64_decode() if decoder is None else decoder
    cnf = selected_cnf() if cnf is None else cnf
    require(type(binder) is NativeLeafELFBinder and type(decoder) is NativeSafeCoreX64Decode
            and type(cnf) is NativeCnf, "all source-bound native leaf component types are required")
    checked = verify_program(document)
    function, blocks = core._profile(checked, foreign_buffer_exports=(), profile_version=1)
    core._leaf_core_profile(function, blocks)
    identity = _identity(decoder, cnf, binder)
    solver_identity = _native_solver_identity(cnf)
    binding = binder.bind(object_bytes, final_bytes, function["name"])
    require(binding is not None, "native complete zero-relocation ELF binding refused")
    try:
        frame, decoded = decoder.machine_scalar_frame(binding, 1)
    except SafeCoreMachineRejected as error:
        raise core.SafeCoreRejected("native leaf: native instruction decode refused: " + str(error)) from error
    require(binder.check_policy(binding["text"], frame,
                               immediate=scalar_instruction_profile is not None),
            "native complete leaf instruction policy refused")
    report = {"schema": "hepta.hia.safe-core-native-leaf-validation.v1", "profile": PROFILE,
        "artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": scalar_instruction_profile,
        "status": "unknown", "ok": False, "complete": False,
        "subject": {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                    "object_sha256": binding["binding"]["object_sha256"],
                    "final_image_sha256": binding["binding"]["final_image_sha256"],
                    "entry_symbol": function["name"]},
        "image_binding": binding["binding"], "source_identity": identity, "solver": solver_identity,
        "obligations": [], "decoded_instructions": decoded,
        "assumptions": ["The admitted Core verifier and identified HIA ELF, ISA, circuit and SAT models are trusted; complete hardware ISA soundness is not kernel-proved.",
                        "The caller supplies the original live, aligned nonwrapping SysV stack; concurrent code mutation, signals and side channels are outside this component proof.",
                        "No image loading, mapping observation, execution, adoption or installed service authority follows from this report."],
        "native_owned_roles": ["complete_zero_relocation_ELF_binding", "instruction_decode",
                               "whole_leaf_instruction_policy", "machine_word_projection",
                               "Core_scalar_formula_projection", "cross_model_obligations",
                               "bit_blast", "SAT_search", "SAT_word_witness_check", "SMT_query_format"],
        "remaining_hosted_roles": ["Core_admission_and_transport", "native_image_selection",
                                  "obligation_orchestration", "evidence_retention"],
        "hosted_solver_used": False, "hosted_machine_executor_used": False,
        "hosted_ELF_parser_used": False, "producer_reemission_used": False,
        "producer_summary_consumed": False, "finite_input_enumeration_used": False,
        "claims": {"all_input_refinement": False, "full_RAX_normalized": False,
                   "no_calls_imports_or_relocations": False, "whole_language_soundness_proved": False,
                   "execution_authority_granted": False, "installed_native_service_qualified": False,
                   "loaded_bytes_observed": False}}
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)

    def remaining():
        require(time.monotonic_ns() < deadline, "whole proof deadline exhausted", validation=report)

    try:
        remaining()
        names = tuple(blocks)
        edges, _ = core._core_graph_edges(blocks)
        plan = decoder.core_graph_plan(edges, names.index(function["entry"]), core.LIMITS["core_paths"])
        require(plan is not None, "native original Core graph plan refused", validation=report)
        order, paths = plan
        graph = blocks, tuple(names[index] for index in order)
        expected = cnf.project_scalar_graphs((function, function), (graph, graph), totality=False)
        require(expected is not None, "native original Core formula projection refused", validation=report)
        observed = decoder.project_scalar_values(binding, 1)
        require(observed is not None, "native actual machine projection refused", validation=report)
        circuits = cnf.bind_artifact_circuits(observed, expected, 1, signed_return=False)
        require(circuits is not None, "native independent model comparison refused", validation=report)
        no_violation = (), (), None
        obligations = (core._scalar_caller_contract(), no_violation, no_violation, *circuits)
        require(len(obligations) == len(core.ARTIFACT_OBLIGATIONS),
                "complete five-obligation inventory differs", validation=report)
        report["counts"] = dict(observed[3], core_terminal_paths=paths)
        for index, ((name, wanted), circuit) in enumerate(zip(core.ARTIFACT_OBLIGATIONS, obligations, strict=True)):
            remaining()
            before = time.monotonic_ns()
            solved = _native_circuit_decision(cnf, circuit, deadline, restart_search=index >= 3)
            require(solved is not None, "native solver refused or exhausted its lease", validation=report)
            verdict, model, discharge, formula = solved
            require(discharge["method"] == "native_hia_core_circuit" and "assignments_checked" not in discharge,
                    "only native circuit SAT discharge is admitted", validation=report)
            result = "sat" if verdict == SAT else "unsat"
            query = decoder.format_proof_query(formula)
            row = {"name": name, "expected": wanted, "result": result,
                   "query_sha256": sha256(query).hexdigest(), "native_cnf": discharge,
                   "elapsed_seconds": (time.monotonic_ns() - before) / 1_000_000_000}
            if index in (1, 2):
                row["structural_reduction"] = "HIA_closed_leaf_policy_and_machine_all_paths"
            filename = str(index).zfill(2) + "-" + name + ".smt2"
            report["obligations"].append(row)
            counterexample = None
            if result != wanted:
                counterexample = {"abi_words": [(model >> 1) & ((1 << 64) - 1)], "obligation": name}
                report.update(status="refuted", counterexample=counterexample)
                row["counterexample"] = counterexample
            if retained is not None:
                row["query_file"] = filename
                (retained / filename).write_bytes(query)
                (retained / (filename + ".result.json")).write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
            remaining()
            require(result == wanted, name + ": " + result, validation=report, counterexample=counterexample)
        require(identity == _identity(decoder, cnf, binder) and solver_identity == _native_solver_identity(cnf),
                "proof source or image identity changed", validation=report)
        require(len(report["obligations"]) == len(core.ARTIFACT_OBLIGATIONS),
                "complete native proof inventory differs", validation=report)
        remaining()
        report.update(status="native_smt_validated", ok=True, complete=True)
        report["claims"].update(all_input_refinement=True, full_RAX_normalized=True,
                                no_calls_imports_or_relocations=True)
        return report
    except core.SafeCoreRejected as error:
        if error.validation is not None:
            raise
        raise core.SafeCoreRejected(str(error), validation=report) from error
    finally:
        report["elapsed_seconds"] = (time.monotonic_ns() - started) / 1_000_000_000


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
