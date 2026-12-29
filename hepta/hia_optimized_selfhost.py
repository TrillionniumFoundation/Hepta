"""One-shot Core rewrite verification and pinned native HIA code generation.

Object output binds a Core proof to compiler output. Shared output additionally
requires the finite independent Core-to-ELF proof. Neither path loads a target.
"""
from __future__ import annotations

from hashlib import sha256
import json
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


def _core_wire(program):
    document = program.as_dict()
    document.setdefault("exports", sorted(program.scalar_entrypoints))
    return json.dumps(document, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def _check_capture(raw, wire, obj):
    capture = raw["capture"]
    _require(capture["execution"] == "sealed-memfd-exec" and capture["leader_reaped"] is True
             and type(capture["returncode"]) is int and capture["returncode"] == 0
             and capture["stdin_bytes"] == capture["stdin_written_bytes"] == len(wire)
             and capture["stdin_sha256"] == sha256(wire).hexdigest()
             and capture["stdout_bytes"] == len(obj) and capture["stdout_complete"] is True
             and capture["stdout_sha256"] == sha256(obj).hexdigest()
             and capture["stderr_complete"] is True and capture["stderr_bytes"] == 0,
             "native producer did not consume or return the expected bytes")


class _Leaf:
    """An explicit plan fixes the frame version before any producer is selected."""

    def __init__(self, program, machine_plan, manifest, pin):
        from . import hia_scalar_leaf_native_shared as shared
        from .hia_scalar_leaf import _scope, _plan, PLAN_SCHEMA_V2
        from .hia_compiler_leaf_producer import SelfhostLeafProducer, DELIVERY
        self.plan = _plan(program, machine_plan, _scope(program)[1])
        self.immediate = self.plan["schema"] == PLAN_SCHEMA_V2
        if self.immediate:
            from .hia_scalar_leaf_immediates_native import _frame
            self.producer = shared._ImmediateProducer(manifest, pin)
            self.compile = shared.build_verified_native_scalar_leaf_immediates
        else:
            from .hia_scalar_leaf_native import _frame
            self.producer = SelfhostLeafProducer(manifest, pin, delivery_profile=DELIVERY)
            self.compile = shared.build_verified_native_scalar_leaf
        self.frame, plan_bytes, _ = _frame(program, self.plan)
        self.plan_hash = sha256(plan_bytes).hexdigest()
        self.description = self.producer.description()

    def recheck(self, program, built, obj, subject, queries):
        from . import hia_scalar_leaf_native_shared as shared
        raw = built["producer_receipt"]
        _require(self.producer.description() == self.description == built["producer"]
                 and self.plan_hash == raw["machine_plan_sha256"] == built["machine_plan_sha256"]
                 and raw["frame_sha256"] == sha256(self.frame).hexdigest(),
                 "explicit leaf producer or plan differs")
        self.producer.check_receipt(raw, program, obj, machine_plan=self.plan)
        if self.immediate:
            from .hia_scalar_leaf_immediates_protocol import INSTRUCTION_PROFILE
            _require(built["scalar_instruction_profile"] == INSTRUCTION_PROFILE
                     and shared._source_identity(immediate=True) == built["source_identity"],
                     "immediate checker changed")
            shared._check_immediate_validation(built["validation"],
                dict(subject, scalar_instruction_profile=INSTRUCTION_PROFILE), query_directory=queries)
        else:
            from .hia_selfhost_leaf_proof import consume_execution_validation
            _require(shared._source_identity() == built["source_identity"], "leaf checker changed")
            consume_execution_validation(built["validation"], subject, deadline_met=True)


def build(base, candidate, output, *, manifest, manifest_sha256, kind, policy=None,
          timeout_seconds=60, linker=None, leaf_plan=None):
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
    _require(leaf_plan is None or kind == "shared", "leaf plans require checked shared output")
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
    leaf = None if leaf_plan is None else _Leaf(program, leaf_plan, manifest, manifest_sha256)
    selection = native._Selection(manifest, manifest_sha256) if leaf is None else None
    wire = _core_wire(program) if leaf is None else leaf.frame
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
                from .native_tool_identity import digest_executable
                queries = stage.parent / "queries"
                if leaf is None:
                    from . import hia_selfhost_scalar_shared as shared
                    from .hia_selfhost_shared_proof import consume_execution_validation
                    compile_shared = shared.build_verified_selfhost_scalar_shared
                    layout = shared.SELFHOST_SCALAR_LAYOUT
                else:
                    from .hia_safe_core_leaf_elf import LEAF_LAYOUT
                    compile_shared = leaf.compile
                    pins["machine_plan"] = leaf.plan
                    layout = LEAF_LAYOUT
                built = compile_shared(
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
                     and built["object_sha256"] == raw["object_sha256"] == object_hash,
                     "compiler, candidate or final artifact differs")
            machine = None
            if kind == "shared":
                machine = built["validation"]
                subject = {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
                           "object_sha256": object_hash, "final_image_sha256": final,
                           "entry_symbol": program.as_dict()["functions"][0]["name"],
                           "foreign_buffer_exports": [], "artifact_layout": layout}

            def recheck():
                directory.check()
                _check_capture(raw, wire, obj)
                if selection is not None:
                    selection.check()
                    _require(raw["compiler_manifest_sha256"] == selection.sha256
                             and raw["compiler_executable_sha256"] == selection.value["executable_sha256"]
                             and raw["compiler_wire_sha256"] == sha256(wire).hexdigest(),
                             "compiler or Core wire differs")
                _require_encoding_isolation()
                _require(opt.checker_identity() == proof["checker_sha256"]
                         and opt._solver_identity(z3) == proof["solver"], "Core checker or solver changed")
                if kind == "shared":
                    tool = built["toolchain"]
                    _require(digest_executable(Path(tool["path"])) == tool["sha256"], "linker changed")
                    if leaf is None:
                        _require(shared._source_identity() == built["source_identity"],
                                 "shared checker changed")
                        consume_execution_validation(machine, subject, deadline_met=remaining() > 0)
                    else:
                        remaining()
                        leaf.recheck(program, built, obj, subject, queries)
                    for row in machine["obligations"]:
                        _require(sha256(_read_artifact(queries / row["query_file"])).hexdigest()
                                 == row["query_sha256"], "machine proof query changed")
                remaining()

            binding = {"base_core_sha256": original.sha256, "base_input_sha256": original.input_sha256,
                       "candidate_core_sha256": program.sha256, "candidate_input_sha256": program.input_sha256,
                       "verification_sha256": proof["verification_sha256"], "target": native.TARGET,
                       "kind": kind, "object_sha256": object_hash,
                       "artifact_sha256": final, "linker_sha256": built.get("toolchain", {}).get("sha256"),
                       "machine_validation_sha256": None if machine is None else opt._digest(machine)}
            keys = (("compiler_manifest_sha256", "compiler_executable_sha256", "compiler_wire_sha256")
                    if leaf is None else ("producer_manifest_sha256", "producer_executable_sha256",
                                          "frame_sha256", "machine_plan_sha256"))
            binding.update({name: raw[name] for name in keys})
            if leaf is not None:
                binding["plan_schema"] = leaf.plan["schema"]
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
    schema = "hepta.hia.optimized-selfhost.v1" if leaf is None else "hepta.hia.optimized-selfhost-leaf.v1"
    return {"schema": schema, "status": "verified_core_selfhost_bound",
            "backend": "selfhost", "verification": proof, "native": built, "binding": binding,
            "binding_sha256": opt._digest(binding), "elapsed_seconds": time.monotonic() - started,
            "claims": {"core_equivalence_checked": True, "final_artifact_bound": True,
                       "independent_final_image_refinement_checked": machine is not None,
                       "python_emitter_used": False, "external_linker_used": kind == "shared",
                       "fallback_used": False, "generated_program_executed": False,
                       "performance_qualified": False, "deployment_authority": False,
                       "whole_language_soundness_proved": False}}
