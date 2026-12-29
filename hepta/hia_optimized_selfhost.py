"""One-shot Core rewrite verification and pinned native HIA code generation.

Object output binds a Core proof to compiler output. Shared output additionally
requires the finite independent Core-to-ELF proof. Neither path loads a target.
"""
from __future__ import annotations

from hashlib import sha256
import math
from pathlib import Path
import tempfile
import time

from . import hia_optimization as opt
from . import hia_program_selfhost as native
from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_program import verify_program


def _require(condition, detail):
    if not condition:
        raise opt.OptimizationRejected("E_HIA_OPT_SELFHOST: " + detail)


def build(base, candidate, output, *, manifest, manifest_sha256, kind, policy=None,
          timeout_seconds=60, linker=None):
    started = time.monotonic()
    _require(type(timeout_seconds) in (int, float) and 0 < timeout_seconds <= 60
             and math.isfinite(timeout_seconds), "total budget must be in (0,60] seconds")
    deadline = started + timeout_seconds

    def remaining():
        seconds = deadline - time.monotonic()
        _require(seconds > 0, "original build deadline exhausted")
        return seconds

    _require(type(kind) is str and kind in {"object", "shared"}, "select object or shared")
    _require(linker is None or kind == "shared", "object emission accepts no linker")
    options = opt._policy(policy)
    _require(options["target"] == native.TARGET, "Linux x86-64 target required")
    from .hia_core_api import _require_encoding_isolation
    from .hia_program_native import _read_artifact
    native._require_host()
    _require_encoding_isolation()
    destination = native._path(output)
    _require(not destination.exists() and not destination.is_symlink()
             and destination.parent.is_dir() and destination.parent.resolve() == destination.parent,
             "a new output under an existing nonsymlink directory is required")
    original, program = verify_program(base), verify_program(candidate)
    _require(program.structured_bytes is None and program.as_dict()["schema"] in native.CORE_SCHEMAS,
             "explicit primitive Core v8/v9 required")
    options["timeout_ms"] = min(options["timeout_ms"], int(remaining() * 1000))
    proof = opt.require_verified(original, program, options)
    _require((proof["base_sha256"], proof["base_input_sha256"],
              proof["candidate_sha256"], proof["candidate_input_sha256"], proof["target"])
             == (original.sha256, original.input_sha256, program.sha256,
                 program.input_sha256, native.TARGET), "Core proof subject differs")
    remaining()
    import z3
    selection = native._Selection(manifest, manifest_sha256)
    directory = native._OutputDirectory(destination.parent)
    try:
        with tempfile.TemporaryDirectory(prefix=".hia-rewrite-", dir=directory.anchor) as tmp:
            directory.check()
            stage = Path(tmp).resolve(strict=True) / ("candidate.o" if kind == "object" else "candidate.so")
            pins = dict(manifest=manifest, manifest_sha256=manifest_sha256)
            if kind == "object":
                built = native.build_program_selfhost(program, stage, **pins,
                                                      timeout_seconds=min(30, remaining()))
                raw = built
            else:
                from . import hia_selfhost_scalar_shared as shared
                from .hia_selfhost_shared_proof import consume_execution_validation
                from .native_tool_identity import digest_executable
                queries = stage.parent / "queries"
                built = shared.build_verified_selfhost_scalar_shared(
                    program, stage, **pins, timeout_seconds=remaining(), query_directory=queries,
                    linker="ld" if linker is None else linker)
                raw = built["producer_receipt"]
            remaining()
            data = _read_artifact(stage)
            final = sha256(data).hexdigest()
            obj = data if kind == "object" else bytes.fromhex(built["object_bytes_hex"])
            object_hash = sha256(obj).hexdigest()
            _require(built["ok"] is True and built["kind"] == kind and built["target"] == native.TARGET
                     and built["core_sha256"] == raw["core_sha256"] == program.sha256
                     and built["input_sha256"] == raw["input_sha256"] == program.input_sha256
                     and built["artifact_sha256"] == final and built["artifact_bytes"] == len(data)
                     and raw["compiler_manifest_sha256"] == selection.sha256
                     and raw["compiler_executable_sha256"] == selection.value["executable_sha256"]
                     and built["object_sha256"] == raw["object_sha256"] == raw["capture"]["stdout_sha256"]
                     == object_hash and raw["capture"]["stdout_complete"] is True,
                     "compiler, candidate or final artifact differs")
            machine = None
            if kind == "shared":
                machine = built["validation"]
                subject = {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
                           "object_sha256": object_hash, "final_image_sha256": final,
                           "entry_symbol": program.as_dict()["functions"][0]["name"],
                           "foreign_buffer_exports": [], "artifact_layout": shared.SELFHOST_SCALAR_LAYOUT}

            def recheck():
                directory.check()
                selection.check()
                _require_encoding_isolation()
                _require(opt.checker_identity() == proof["checker_sha256"]
                         and opt._solver_identity(z3) == proof["solver"], "Core checker or solver changed")
                if kind == "shared":
                    tool = built["toolchain"]
                    _require(digest_executable(Path(tool["path"])) == tool["sha256"]
                             and shared._source_identity() == built["source_identity"],
                             "shared checker or linker changed")
                    consume_execution_validation(machine, subject, deadline_met=remaining() > 0)
                    for row in machine["obligations"]:
                        _require(sha256(_read_artifact(queries / row["query_file"])).hexdigest()
                                 == row["query_sha256"], "machine proof query changed")
                remaining()

            binding = {"base_core_sha256": original.sha256, "base_input_sha256": original.input_sha256,
                       "candidate_core_sha256": program.sha256, "candidate_input_sha256": program.input_sha256,
                       "verification_sha256": proof["verification_sha256"], "target": native.TARGET,
                       "kind": kind, "compiler_manifest_sha256": selection.sha256,
                       "compiler_executable_sha256": raw["compiler_executable_sha256"],
                       "compiler_wire_sha256": raw["compiler_wire_sha256"], "object_sha256": object_hash,
                       "artifact_sha256": final, "linker_sha256": built.get("toolchain", {}).get("sha256"),
                       "machine_validation_sha256": None if machine is None else opt._digest(machine)}
            captured = directory.anchor / destination.name
            recheck()
            publish_verified(stage, captured, data)
            try:
                recheck()
                verify_published(stage, destination, data)
                directory.check()
                remaining()
            except BaseException:
                withdraw_own_link(stage, captured)
                raise
    finally:
        directory.close()
    built["output"] = str(destination)
    return {"schema": "hepta.hia.optimized-selfhost.v1", "status": "verified_core_selfhost_bound",
            "backend": "selfhost", "verification": proof, "native": built, "binding": binding,
            "binding_sha256": opt._digest(binding), "elapsed_seconds": time.monotonic() - started,
            "claims": {"core_equivalence_checked": True, "final_artifact_bound": True,
                       "independent_final_image_refinement_checked": machine is not None,
                       "python_emitter_used": False, "external_linker_used": kind == "shared",
                       "fallback_used": False, "generated_program_executed": False,
                       "performance_qualified": False, "deployment_authority": False,
                       "whole_language_soundness_proved": False}}
