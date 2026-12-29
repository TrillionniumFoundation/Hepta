"""Link actual HIA-owned leaf bytes and prove the complete supplied image.

No hosted emitter or assembler is called. The explicit plan and native capture
remain bound to the operator's exact producer. GNU ld is separately pinned.
Publication requires fresh independent LEAF_LAYOUT validation; a build receipt
never authorizes loading, execution or adoption.
"""
from __future__ import annotations

from hashlib import sha256
import math
import os
from pathlib import Path
import shutil
import tempfile
import time

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_compiler_leaf_producer import DELIVERY, SelfhostLeafProducer
from .hia_compiler_producer import selected_compiler_producer
from .hia_program import verify_program
from .hia_program_selfhost import REQUIRED_SEALS, _OutputDirectory, _digest, _path, _require_host
from .hia_safe_core import _checker_source_identity, validate_safe_core_artifact
from .hia_safe_core_leaf_elf import LEAF_LAYOUT
from .hia_scalar_leaf import _scope
from .hia_scalar_leaf_native import _frame, _independent_producer_scope
from .hia_scalar_leaf_protocol import TARGET, OUTPUT_BYTES
from . import hia_scalar_leaf_immediates_protocol as v2
from .native_tool_identity import digest_executable

PROFILE = "hepta.hia.selfhost-pure-u8-scalar-leaf-shared.x86_64.v1"
PROFILE_V2 = "hepta.hia.selfhost-pure-u8-scalar-leaf-shared.x86_64.v2"
MAX_OBJECT_BYTES = OUTPUT_BYTES


class NativeLeafSharedRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise NativeLeafSharedRejected("E_HIA_NATIVE_LEAF_SHARED: " + message)


def _admit(document, machine_plan):
    checked = verify_program(document)
    require(checked.structured_bytes is None and
            checked.as_dict()["schema"] == "hepta.hia.program.v8",
            "the shared leaf delivery requires explicit primitive Core v8")
    function, _block = _scope(checked)
    _frame(checked, machine_plan)
    return checked, function


def _explicit_selection(expected=None):
    _independent_producer_scope()
    active = selected_compiler_producer()
    if expected is None:
        require(active is None, "standalone leaf build needs its own explicit selection")
    else:
        require(type(expected) is SelfhostLeafProducer and active is expected
                and expected.delivery_profile == DELIVERY,
                "leaf delivery must use the exact active operator-selected producer")
        expected.description()


def _source_identity(*, immediate=False):
    result = _checker_source_identity()
    files = (
        "hia_scalar_leaf_native_shared.py", "hia_compiler_leaf_producer.py",
        "hia_compiler_producer.py", "hia_scalar_leaf_native.py",
        "hia_scalar_leaf_protocol.py", "hia_scalar_leaf.py", "hia_program.py",
        "hia_program_selfhost.py", "hia_program_native.py",
        "artifact_publication.py", "native_tool_identity.py", "clang_capture.py",
    )
    if immediate:
        files += ("hia_scalar_leaf_immediates_native.py", "hia_scalar_leaf_immediates_protocol.py",
                  "hia_core_api.py", "hia_selfhost_leaf_proof.py")
    for name in files:
        result[name] = sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
    return result


class _ImmediateProducer:
    """Standalone v2 only. No v1 Agent selection or implicit plan conversion."""

    def __init__(self, manifest, manifest_sha256):
        from .hia_scalar_leaf_immediates_native import _Selection
        self.manifest = Path(manifest).absolute()
        self.selection = _Selection(self.manifest, manifest_sha256)

    def description(self):
        from .hia_core_api import _require_encoding_isolation
        require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
                "standalone v2 leaf does not compose with ambient manifests")
        _require_encoding_isolation()
        _explicit_selection()
        self.selection.check()
        value = self.selection.value
        return {"schema": "hepta.hia.native-scalar-leaf-producer-binding.v2",
                "profile": v2.PRODUCER_PROFILE, "target": TARGET,
                "manifest_schema": v2.MANIFEST_SCHEMA,
                "scalar_instruction_profile": v2.INSTRUCTION_PROFILE,
                "producer_manifest_sha256": self.selection.sha256,
                "producer_executable_sha256": value["executable_sha256"],
                "producer_image_sha256": value["image_sha256"],
                "producer_source_sha256": dict(value["source_sha256"]),
                "compiler_sha256": value["compiler_sha256"],
                "cold_report_sha256": value["cold_report_sha256"]}

    def emit(self, program, *, machine_plan, timeout_seconds):
        from .hia_scalar_leaf_immediates_native import emit_native_scalar_leaf_immediates
        return emit_native_scalar_leaf_immediates(program, machine_plan=machine_plan,
            manifest=self.manifest, manifest_sha256=self.selection.sha256, timeout_seconds=timeout_seconds)

    def check_receipt(self, receipt, program, data, *, machine_plan):
        from .hia_scalar_leaf_immediates_native import _frame as frame_v2
        frame, plan, _ = frame_v2(program, machine_plan)
        selected = self.description()
        expected = {key: value for key, value in selected.items()
                    if key not in {"schema", "target", "manifest_schema"}}
        expected.update(schema="hepta.hia.native-scalar-leaf-emission.v2", status="native_emitted_not_executed",
                        core_sha256=program.sha256, input_sha256=program.input_sha256,
                        machine_plan_sha256=sha256(plan).hexdigest(), frame_sha256=sha256(frame).hexdigest(),
                        object_sha256=sha256(data).hexdigest(), object_bytes=len(data))
        require(type(receipt) is dict and set(receipt) == set(expected) | {
                "capture", "claims", "kernel_executable_seals"}
                and all(receipt.get(key) == value for key, value in expected.items()),
                "native v2 receipt differs from the exact Core, plan, producer or object")
        capture, seals = receipt["capture"], receipt["kernel_executable_seals"]
        require(type(seals) is int and seals & REQUIRED_SEALS == REQUIRED_SEALS
                and capture["execution"] == "sealed-memfd-exec" and capture["leader_reaped"] is True
                and capture["returncode"] == 0 and capture["stderr_complete"] is True
                and capture["stderr_bytes"] == 0 and capture["stdout_complete"] is True
                and capture["stdin_sha256"] == expected["frame_sha256"]
                and capture["stdin_bytes"] == capture["stdin_written_bytes"] == len(frame)
                and capture["stdout_sha256"] == expected["object_sha256"]
                and capture["stdout_bytes"] == len(data), "v2 producer capture differs")
        require(receipt["claims"] == {
            "native_frame_and_plan_admission": True, "native_instruction_and_elf_bytes": True,
            "python_emitter_used": False, "external_assembler_used": False, "external_linker_used": False,
            "fallback_used": False, "compiler_executed": True, "generated_program_executed": False,
            "independent_final_byte_proof": False, "operator_pin_is_correctness_proof": False,
            "whole_language_soundness_proved": False, "production_mcp_activated": False},
            "native v2 emission claims differ")


def _check_immediate_validation(validation, subject, query_directory=None):
    """Check the fresh v2 proof's exact scope without widening the v1 Agent consumer."""
    import z3
    from . import hia_safe_core as safe
    from . import hia_selfhost_leaf_proof as leaf
    from .hia_program_native import _read_artifact
    require(set(subject) == {"core_sha256", "input_sha256", "object_sha256", "final_image_sha256",
            "entry_symbol", "foreign_buffer_exports", "artifact_layout", "scalar_instruction_profile"}
            and subject["artifact_layout"] == LEAF_LAYOUT and subject["foreign_buffer_exports"] == []
            and subject["scalar_instruction_profile"] == v2.INSTRUCTION_PROFILE, "invalid v2 proof subject")
    source, solver = _checker_source_identity(), safe._solver_identity(z3)
    expected = {"schema": safe.SCHEMA, "profile": safe.LEAF_IMMEDIATE_ARTIFACT_PROFILE,
                "artifact_input_profile": safe.LEAF_IMMEDIATE_ARTIFACT_PROFILE,
                "validation_mode": "independent_supplied_bytes", "subject": subject,
                "property": safe.ARTIFACT_PROPERTY, "core_schema": "hepta.hia.program.v8",
                "core_sha256": subject["core_sha256"], "input_sha256": subject["input_sha256"],
                "function": subject["entry_symbol"], "foreign_buffer_exports": [],
                "backend_implementation_sha256": None, "source_identity": source, "solver": solver,
                "checker": {"name": leaf.CHECKER, "source_identity": source, "solver": solver,
                            "producer_reemission_used": False},
                "claims": leaf.claims(), "assumptions": leaf.assumptions(),
                "limits": safe.LIMITS, "unproved_obligations": safe.UNPROVED_OBLIGATIONS}
    require(type(validation) is dict and validation.get("ok") is True and validation.get("complete") is True
            and validation.get("status") == "smt_validated"
            and all(k in validation and validation[k] == v for k, v in expected.items()),
            "incomplete or mismatched v2 final-image proof")
    image = validation["image_binding"]
    require(all(image[k] == subject[k] for k in ("object_sha256", "final_image_sha256", "entry_symbol"))
            and image["layout"] == LEAF_LAYOUT and image["dynamic_imports"] == [] and image["relocations"] == [],
            "v2 proof image differs")
    rows = validation["obligations"]
    require(len(rows) == len(safe.ARTIFACT_OBLIGATIONS), "incomplete v2 obligation set")
    for index, (row, (name, verdict)) in enumerate(zip(rows, safe.ARTIFACT_OBLIGATIONS)):
        require(row["name"] == name and row["expected"] == row["result"] == verdict
                and _digest(row["query_sha256"]),
                "v2 proof obligation differs")
        if query_directory is not None:
            filename = f"{index:02d}-{name}.smt2"
            require(row.get("query_file") == filename
                    and sha256(_read_artifact(Path(query_directory) / filename)).hexdigest() == row["query_sha256"],
                    "v2 proof query differs")


def build_verified_native_scalar_leaf(document, output, *, machine_plan,
        manifest, manifest_sha256, target=TARGET, linker="ld",
        timeout_seconds=60, timeout_ms=15000, query_directory=None,
        command_log=None, selected_producer=None):
    return _build(document, output, machine_plan=machine_plan, manifest=manifest, manifest_sha256=manifest_sha256,
                  target=target, linker=linker, timeout_seconds=timeout_seconds, timeout_ms=timeout_ms,
                  query_directory=query_directory, command_log=command_log, selected_producer=selected_producer,
                  immediate=False)


def build_verified_native_scalar_leaf_immediates(document, output, *, machine_plan,
        manifest, manifest_sha256, target=TARGET, linker="ld",
        timeout_seconds=60, timeout_ms=15000, query_directory=None, command_log=None):
    """Link a sealed native v2 leaf and prove the actual ELF under the immediate policy."""
    return _build(document, output, machine_plan=machine_plan, manifest=manifest, manifest_sha256=manifest_sha256,
                  target=target, linker=linker, timeout_seconds=timeout_seconds, timeout_ms=timeout_ms,
                  query_directory=query_directory, command_log=command_log, selected_producer=None, immediate=True)


def _build(document, output, *, machine_plan, manifest, manifest_sha256, target, linker, timeout_seconds,
           timeout_ms, query_directory, command_log, selected_producer, immediate):
    require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
            and 0 < timeout_seconds <= 60, "total budget must be finite and in (0,60] seconds")
    deadline = time.monotonic() + timeout_seconds
    require(type(timeout_ms) is int and 100 <= timeout_ms <= 60000,
            "proof timeout must be 100..60000 milliseconds")
    require(type(target) is str and target == TARGET, "only Linux x86-64 shared leaf output is admitted")
    require(command_log is None or type(command_log) is list, "command log must be a plain list")
    commands = [] if command_log is None else command_log

    def remaining(maximum, *, capture=False):
        value = min(maximum, deadline - time.monotonic() - (3 if capture else 0))
        require(value > 0, "original native leaf shared build deadline exhausted")
        return value

    _require_host()
    _explicit_selection(selected_producer)
    if immediate:
        from .hia_scalar_leaf_immediates_native import _frame as frame_v2
        require(selected_producer is None, "v2 leaf delivery has no Agent selector")
        checked = verify_program(document)
        require(checked.structured_bytes is None and checked.as_dict()["schema"] == "hepta.hia.program.v8",
                "the shared v2 leaf requires explicit primitive Core v8")
        function, _ = _scope(checked)
        require(function["name"] in checked.scalar_entrypoints, "the selected leaf must be public")
        _, plan_bytes, _ = frame_v2(checked, machine_plan)
        machine_plan = plan_bytes
    else:
        checked, function = _admit(document, machine_plan)
    remaining(60)
    before = _source_identity(immediate=immediate)
    if immediate:
        producer = _ImmediateProducer(manifest, manifest_sha256)
    else:
        producer = (SelfhostLeafProducer(manifest, manifest_sha256, delivery_profile=DELIVERY)
                    if selected_producer is None else selected_producer)
    require(producer.manifest == Path(manifest).absolute()
            and producer.selection.sha256 == manifest_sha256,
            "active native leaf manifest path or byte pin differs")
    producer_identity = producer.description()
    destination = _path(output)
    require(not destination.exists() and not destination.is_symlink()
            and destination.parent.is_dir() and destination.parent.resolve() == destination.parent,
            "output must be a new path under an existing nonsymlink directory")
    require(type(linker) is str and linker, "explicit GNU ld selection is required")
    found = shutil.which(linker)
    require(found is not None, "GNU ld is unavailable")
    tool = Path(found).resolve(strict=True)
    tool_sha = digest_executable(tool)
    from .hia_program_native import _read_artifact, _run_logged
    version = _run_logged([str(tool), "--version"], command_log=commands,
        parent_death_guard=True, timeout=remaining(10, capture=True),
        stdout_limit=65536, stderr_limit=65536)
    require(version.returncode == 0 and version.stdout.startswith("GNU ld "), "only GNU ld is admitted")
    flags = ["-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
             "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both"]
    directory = _OutputDirectory(destination.parent)
    try:
        directory.check()
        with tempfile.TemporaryDirectory(prefix=".hia-native-leaf-", dir=directory.anchor) as temporary:
            working = Path(temporary).resolve(strict=True)
            obj, candidate = working / "program.o", working / "program.so"
            image = producer.emit(checked, machine_plan=machine_plan,
                                  timeout_seconds=remaining(30, capture=True))
            if immediate:
                require(image.plan_bytes == plan_bytes and image.profile == v2.PROFILE
                        and image.scalar_instruction_profile == v2.INSTRUCTION_PROFILE,
                        "v2 native emission changed the selected plan or instruction policy")
            object_bytes = image.object_bytes
            require(0 < len(object_bytes) <= MAX_OBJECT_BYTES, "native leaf object exceeds its bound")
            with obj.open("xb") as stream:
                stream.write(object_bytes)
            producer.check_receipt(image.producer_receipt, checked, object_bytes, machine_plan=machine_plan)
            directory.check()
            linked = _run_logged([str(tool), *flags, str(obj), "-o", str(candidate)],
                command_log=commands, parent_death_guard=True,
                timeout=remaining(30, capture=True), stdout_limit=65536, stderr_limit=1048576)
            require(linked.returncode == 0, "GNU ld rejected the native leaf: " + linked.stderr[:3000])
            final_bytes = _read_artifact(candidate)
            proof_ms = min(timeout_ms, int(remaining(60) * 1000))
            require(proof_ms >= 100, "insufficient original budget for independent leaf proof")
            options = {"scalar_instruction_profile": v2.INSTRUCTION_PROFILE} if immediate else {}
            validation = validate_safe_core_artifact(checked, object_bytes, final_bytes,
                artifact_layout=LEAF_LAYOUT, timeout_ms=proof_ms, query_directory=query_directory, **options)

            def recheck():
                _explicit_selection(selected_producer)
                require(before == _source_identity(immediate=immediate), "native leaf builder or checker source changed")
                if immediate:
                    subject = {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                        "object_sha256": sha256(object_bytes).hexdigest(), "final_image_sha256": sha256(final_bytes).hexdigest(),
                        "entry_symbol": function["name"], "foreign_buffer_exports": [], "artifact_layout": LEAF_LAYOUT,
                        "scalar_instruction_profile": v2.INSTRUCTION_PROFILE}
                    _check_immediate_validation(validation, subject, query_directory)
                require(producer.description() == producer_identity, "native leaf producer selection changed")
                producer.check_receipt(image.producer_receipt, checked, object_bytes, machine_plan=machine_plan)
                require(digest_executable(tool) == tool_sha, "linker executable changed")
                require(_read_artifact(obj) == object_bytes and _read_artifact(candidate) == final_bytes,
                        "actual native leaf object or linked image changed")
                directory.check()
                remaining(60)

            recheck()
            captured = directory.anchor / destination.name
            publication = publish_verified(candidate, captured, final_bytes)
            try:
                recheck()
                verify_published(candidate, destination, final_bytes)
                directory.check()
                remaining(60)
            except BaseException:
                withdraw_own_link(candidate, captured)
                raise
    finally:
        directory.close()
    return {
        "schema": "hepta.hia.native-scalar-leaf-shared-build.v2" if immediate else
                  "hepta.hia.native-scalar-leaf-shared-build.v1", "ok": True,
        **options, "profile": PROFILE_V2 if immediate else PROFILE,
        "target": TARGET, "kind": "shared", "output": str(destination),
        "status": "independently_smt_validated_not_executed", "artifact_layout": LEAF_LAYOUT,
        "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
        "machine_plan_sha256": sha256(image.plan_bytes).hexdigest(),
        "object_sha256": sha256(object_bytes).hexdigest(), "object_bytes": len(object_bytes),
        "object_bytes_hex": object_bytes.hex(),
        "machine_text_sha256": sha256(image.text_bytes).hexdigest(),
        "machine_text_bytes": len(image.text_bytes),
        "artifact_sha256": publication["sha256"], "artifact_bytes": publication["bytes"],
        "exports": [function["name"]], "producer": producer_identity,
        "producer_receipt": image.producer_receipt, "source_identity": before,
        "validation": validation, "flags": flags, "commands": commands,
        "toolchain": {"path": str(tool), "sha256": tool_sha, "version": version.stdout.splitlines()[0],
                      "role": "link_actual_HIA_owned_zero_import_leaf_object_only"},
        "claims": {"native_compiler_executed": True, "python_emitter_used": False,
            "fallback_used": False, "external_assembler_used": False, "external_linker_used": True,
            "explicit_complete_register_plan": True, "implicit_profitability_optimizer_used": False,
            "fresh_independent_actual_byte_validation": True, "generated_program_executed": False,
            "actual_loaded_bytes_observed": False, "serialized_receipt_authorizes_execution": False,
            "whole_worker_self_hosted": False, "whole_language_soundness_proved": False,
            "loaded_python_correspondence_proved": False,
            "mcp_profile_enabled": selected_producer is not None, "production_activated": False},
    }
