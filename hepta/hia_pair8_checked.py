"""Explicit checked direct build for an eight-byte HIA u32 pair leaf.

The independent verifier receives only the program, object and linked image.
This module never loads a function or changes a Worker or adopted generation.
"""
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from . import hia_optimization as opt, hia_pair8 as producer, hia_safe_core as safe
from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_program_native import TARGET, _implementation_hash
from .hia_safe_core_leaf_elf import PAIR8_LAYOUT
from .native_tool_identity import digest_executable

PROFILE = "u32-pair-select8.v1"
_LITERALS = (
    ("89f039f70f44c7c3", "89f839f70f44c6c3"),
    ("89f039f70f45c7c3", "89f839f70f45c6c3"),
    ("89f039f70f42c7c3", "89f839f70f42c6c3"),
    ("89f039f70f46c7c3", "89f839f70f46c6c3"),
    ("89f039f70f47c7c3", "89f839f70f47c6c3"),
    ("89f039f70f43c7c3", "89f839f70f43c6c3"),
)


def _require(ok, code, reason):
    if not ok:
        raise opt.OptimizationRejected("E_HIA_OPT_DIRECT_" + code + ": " + reason)


def _producer_identity():
    paths = ("hia_pair8.py", "hia_pair8_checked.py", "hia_agent_assembly.py", "hia_program_runtime.py",
             "hia_scalar_leaf.py", "hia_native_admission_io.py", "hia_agent_contract.py")
    records = {p: sha256(Path(__file__).with_name(p).read_bytes()).hexdigest() for p in paths}
    records.update(native=_implementation_hash(), encoder=sha256(producer._source()).hexdigest())
    return opt._digest(records)


def _build_checked_pair8(original, program, output, policy, remaining, started):
    """Called after ordinary option and policy checks in build_optimized_direct."""
    verified = opt.require_verified(original, program, policy)
    remaining()
    destination = Path(output).absolute()
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
        raise opt.OptimizationRejected("E_HIA_OPT_OUTPUT: new path in an existing directory required")
    import z3

    _require(verified["target"] == TARGET and verified["status"] == "verified"
             and (verified["base_sha256"], verified["base_input_sha256"]) ==
             (original.sha256, original.input_sha256)
             and (verified["candidate_sha256"], verified["candidate_input_sha256"]) ==
             (program.sha256, program.input_sha256), "BINDING", "Core equivalence subject differs")
    try:
        version = _producer_identity()
        _, name, request = producer.request_for(program)
        found = shutil.which("ld")
        _require(found is not None, "BINDING", "GNU ld unavailable")
        linker = Path(found).resolve(strict=True)
        linker_digest = digest_executable(linker)
        built = producer.build_pair8(program, timeout_seconds=min(60, remaining()))
    except producer.Pair8Rejected as exc:
        raise opt.OptimizationRejected("E_HIA_OPT_DIRECT_PROFILE: " + str(exc)) from exc
    _require(type(built) is producer.Pair8Build and type(built.text_bytes) is bytes
             and len(built.text_bytes) == 8 and type(built.object_bytes) is bytes
             and type(built.final_bytes) is bytes and type(built.request) is bytes
             and (built.core_sha256, built.input_sha256, built.export, built.request) ==
             (program.sha256, program.input_sha256, name, request)
             and built.encoder_source_sha256 == producer.ENCODER_SHA256
             and built.linker_sha256 == linker_digest, "BINDING", "producer identity or request differs")
    data = built.final_bytes
    obj_digest = sha256(built.object_bytes).hexdigest()
    artifact = sha256(data).hexdigest()
    body = sha256(built.text_bytes).hexdigest()
    expected = {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
                "object_sha256": obj_digest, "final_image_sha256": artifact, "entry_symbol": name,
                "foreign_buffer_exports": [], "artifact_layout": PAIR8_LAYOUT}
    timeout = min(60000, int(remaining() * 1000))
    _require(timeout >= 100, "BUDGET", "no final-image proof budget remains")
    try:
        proof = safe.validate_safe_core_artifact(program, built.object_bytes, data, profile_version=3,
                                                 artifact_layout=PAIR8_LAYOUT, timeout_ms=timeout)
    except ValueError as exc:
        raise opt.OptimizationRejected("E_HIA_OPT_DIRECT_PROOF: " + str(exc)) from exc
    _require(proof.get("ok") is True and proof.get("complete") is True
             and proof.get("status") == "smt_validated" and proof.get("subject") == expected
             and proof.get("profile") == safe.PAIR8_ARTIFACT_PROFILE
             and proof.get("validation_mode") == "independent_supplied_bytes"
             and proof.get("checker", {}).get("producer_reemission_used") is False
             and [(r.get("name"), r.get("result")) for r in proof.get("obligations", ())] ==
             list(safe.ARTIFACT_OBLIGATIONS), "PROOF", "missing or mismatched compact pair proof")
    image = proof.get("image_binding", {})
    _require(image.get("layout") == PAIR8_LAYOUT and image.get("linked_text_sha256") == body
             and image.get("object_sha256") == obj_digest and image.get("final_image_sha256") == artifact
             and image.get("entry_symbol") == name and image.get("entry_offset") == 0,
             "BINDING", "compact pair text differs from checked object or final image")
    # Semantics alone allow e.g. <= in place of < for a minimum. The exact
    # request must also name its reviewed PairSelect8.lean literal.
    _require(built.text_bytes.hex() == _LITERALS[request[0]][request[1]], "BINDING",
             "compact pair is not the reviewed encoding for this request")

    def recheck():
        remaining()
        producer._standalone()
        _require(version == _producer_identity() and digest_executable(linker) == linker_digest
                 and opt.checker_identity() == verified["checker_sha256"]
                 and opt._solver_identity(z3) == verified["solver"]
                 and safe._checker_source_identity() == proof["source_identity"]
                 and safe._solver_identity(z3) == proof["solver"],
                 "STALE", "producer, linker or verification inputs changed during build")
        remaining()

    binding = {"base_core_sha256": original.sha256, "base_input_sha256": original.input_sha256,
               "candidate_core_sha256": program.sha256, "candidate_input_sha256": program.input_sha256,
               "verification_sha256": verified["verification_sha256"], "profile": verified["profile"],
               "target": TARGET, "kind": "shared", "instruction_profile": PROFILE,
               "backend_implementation_sha256": version, "encoder_source_sha256": producer.ENCODER_SHA256,
               "request": list(request), "text_sha256": body, "object_sha256": obj_digest,
               "artifact_sha256": artifact, "linker_sha256": linker_digest,
               "machine_validation": "safe-core", "machine_validation_sha256": opt._digest(proof)}
    native = {"output": str(destination), "target": TARGET, "kind": "shared", "core_sha256": program.sha256,
              "implementation_sha256": version, "object_sha256": obj_digest, "artifact_sha256": artifact,
              "text_bytes": 8, "exports": [name], "machine_plan_sha256": None,
              "toolchain": {"path": str(linker), "sha256": linker_digest},
              "encoder": "bounded-hia-core-vm", "object_writer": "hosted"}
    result = {"schema": "hepta.hia.optimized-direct-pair8.v1",
              "status": "verified_core_direct_native_bound", "backend": "native",
              "verification": verified, "native": native, "machine_validation": proof,
              "binding": binding, "binding_sha256": opt._digest(binding),
              "claims": {"core_equivalence_checked": True, "unverified_candidate_published": False,
                         "final_artifact_bound": True, "direct_machine_code": True,
                         "llvm_codegen_used": False, "assembler_used": False, "fallback_used": False,
                         "independent_final_image_refinement_checked": True,
                         "backend_refinement_proved": False, "whole_language_soundness_proved": False,
                         "native_execution_qualified": False, "loaded_bytes_bound": False,
                         "performance_qualified": False, "deployment_authority": False}}
    with tempfile.TemporaryDirectory(prefix=".hia-pair8-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "verified.so"
        with stage.open("xb") as stream:
            stream.write(data)
        recheck()
        publish_verified(stage, destination, data)
        try:
            recheck()
            verify_published(stage, destination, data)
            remaining()
        except BaseException:
            withdraw_own_link(stage, destination)
            raise
    result["elapsed_seconds"] = time.monotonic() - started
    return result
