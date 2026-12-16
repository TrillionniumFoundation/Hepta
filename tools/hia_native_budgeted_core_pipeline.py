"""Explicit same-source cold HIA text to native two-module machine code.

One invocation owns normal projector compilation, native syntax, native
whole-Core projection, then the existing five-call carrier. Complete hosted
Core/body/resource/ABI admission remains required. The produced ELF is data.
Audit images, incomplete cold provenance and default selection are rejected.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from hepta.hia_native_budgeted_pipeline_contract import (
    PROFILE, admit_native_pipeline_input, admit_actual_projector_packet,
)
from hepta.hia_native_budgeted_core_projector import (
    NativeBudgetedCoreProjector, NativeBudgetedCoreProjectionCapture,
    MAX_INPUT_BYTES, OUTPUT_SCRATCH_BYTES, WORKSPACE_BYTES,
)
from tools import generate_hia_native_budgeted_core_projector as projector_author
from tools.hia_current_core_pipeline import (
    Files, ENV, NATIVE_SECONDS, wire, checked_path, require, require_pin,
    no_ambient_selection, select_carrier, parse_json, pin, bound,
    save_raw, save_json, result_reader_sources, successful_owner, verify_custody,
)
from tools.hia_private_header_core_build_phase import object_tables
from tools.qualify_hia_selfhost import (
    CAPACITY, compile_stage, release_compiler_calls, _compile_observation_size,
)

SELF = "tools/hia_native_budgeted_core_pipeline.py"
SCHEMA = "hepta.hia.native-budgeted-core-source-pipeline.v1"
PROJECTOR_SOURCE = "examples/hia_bootstrap/native_budgeted_core_projector.hepta"
PHASES = ("projector-build", "project")
MAX_RECORD = 16 << 20
MAX_SOURCE = 1 << 20


def pipeline_sources(files, selected):
    """Capture the exact normal projector HIA inside the admitted cold domain."""
    # Preload the original release-observer route before the source capture.
    # Importing these modules neither constructs an image nor invokes one.
    from tools import (replay_hia_selfhost_cold, hia_selfhost_native_observer,
                       generate_hia_native_observer)
    from hepta import hia_scalar_reference_native
    require(projector_author.SOURCE_PATH == PROJECTOR_SOURCE,
            "normal projector author source location differs")
    source = files.read(ROOT / PROJECTOR_SOURCE, MAX_SOURCE)
    require(PROJECTOR_SOURCE in selected._sources
            and selected._sources[PROJECTOR_SOURCE] == sha256(source).hexdigest(),
            "projector HIA is absent from this complete same-source cold qualification")
    require(source == projector_author.render_assembly(projector_author.document()).encode(),
            "physical projector HIA differs from its complete normal author")
    result = result_reader_sources(files)
    result[PROJECTOR_SOURCE] = source
    return result


def phase_command(action, folder, spec_sha):
    return [sys.executable, "-I", "-S", "-B", str(ROOT / SELF), "_phase",
            action, str(folder), spec_sha]


def phase_spec(files, folder, action, carrier_binding, selected):
    require(action in PHASES, "unknown normal private phase")
    parent = folder.parent
    return {"schema": SCHEMA, "action": action, "source_root": str(ROOT),
            "carrier": carrier_binding, "publication_identity": selected.identity,
            "source_input": bound(parent / "source.hepta", files.read(parent / "source.hepta", MAX_SOURCE)),
            "partition_input": bound(parent / "partition.json", files.read(parent / "partition.json", MAX_INPUT_BYTES)),
            "projector_build": str(parent / "00-projector-build") if action == "project" else None,
            "syntax": str(parent / "01-syntax") if action == "project" else None}


def read_phase_spec(files, folder, action, carrier_binding, selected):
    raw = files.read(folder / "SPEC.json", MAX_RECORD)
    spec = parse_json(raw)
    require(spec == phase_spec(files, folder, action, carrier_binding, selected),
            "complete phase specification or original source edge differs")
    require(files.row(spec["carrier"], MAX_RECORD) == files.row(carrier_binding, MAX_RECORD),
            "normal carrier binding differs")
    return raw, spec


def read_owned_result(files, folder, action, label, command, raw=None):
    owner = successful_owner(files, folder, label, command, input_raw=raw)
    parent = parse_json(files.read(folder / "PARENT_OBSERVATION.json", MAX_RECORD))
    adapter = parent.get("owner", {})
    stdout = files.read(folder / (label + ".stdout"), wire.RESULT_LIMIT)
    require(parent.get("action") == action and parent.get("command") == command
            and type(parent.get("returncode")) is int and parent["returncode"] == 0
            and adapter.get("preparation_completed") is True
            and adapter.get("supervisor_returncode") == 0
            and adapter.get("request_sha256") == owner["request_sha256"]
            and adapter.get("receipt_sha256") == sha256(files.read(folder / (label + ".owner.json"), 4 << 20)).hexdigest()
            and parent.get("stdout_pin") == pin(stdout) and parent.get("stderr_pin") == pin(b""),
            "normal parent did not observe this exact bounded child terminal")
    if raw is not None:
        require(parent.get("input_pin") == pin(raw), "original owned stdin pin differs")
    return stdout


def read_normal_phase(files, folder, action, carrier_binding, selected):
    raw, spec = read_phase_spec(files, folder, action, carrier_binding, selected)
    read_owned_result(files, folder, action, "process",
                      phase_command(action, folder, sha256(raw).hexdigest()))
    result = parse_json(files.read(folder / "PHASE_RESULT.json", MAX_RECORD))
    require(result.get("schema") == SCHEMA and result.get("action") == action
            and result.get("success") is True and result.get("finally_errors") == []
            and result.get("source_inputs_unchanged") is True
            and result.get("publication_identity") == selected.identity
            and result.get("executed_python_code_attested") is False
            and result.get("normal_component_production_claimed") is False
            and result.get("produced_target_executed") is False,
            "complete normal private phase did not succeed")
    verify_custody(files, selected, result.get("source_custody"))
    require(result.get("custody_before") == result["source_custody"],
            "normal phase source custody changed")
    return spec, result


def read_projector_build(files, folder, carrier_binding, selected):
    """Read the full ordinary compile_stage output and original ABI receipt."""
    _, phase = read_normal_phase(files, folder, "projector-build", carrier_binding, selected)
    source = files.read(folder / "projector.input.bin", MAX_SOURCE)
    require(source == files.read(ROOT / PROJECTOR_SOURCE, MAX_SOURCE),
            "native compiler input is not the actual normal projector source")
    receipt = parse_json(files.read(folder / "projector.receipt.json", MAX_RECORD))
    output = files.read(folder / "projector.output.bin", CAPACITY)
    size = _compile_observation_size(receipt, output, image_format="flat-x86-64",
        compiler_sha256=sha256(selected._cold.compiler_bytes).hexdigest(),
        source_sha256=sha256(source).hexdigest(), input_bytes=len(source))
    require(size is not None, "complete original projector compiler ABI receipt refused")
    image = files.read(folder / "projector.image.bin", CAPACITY)
    require(image == output[:size] and receipt.get("produced_bytes") == size
            and receipt.get("produced_sha256") == sha256(image).hexdigest()
            and phase.get("output_pin") == pin(image),
            "projector image differs from its complete actual native compilation")
    return image


def read_syntax(files, folder, selected, source):
    executable = selected.toolchain / "hia-seed-assembly"
    require(str(executable) in selected._files,
            "syntax executable is absent from the full normal toolchain inventory")
    require(files.read(executable, 4 << 20) == selected._files[str(executable)][0],
            "syntax executable changed from complete normal construction")
    result = read_owned_result(files, folder, "syntax", "syntax",
        [str(executable), "--agent-compact"], source)
    require(0 < len(result) <= MAX_INPUT_BYTES, "native syntax output exceeds the original Core input bound")
    return result


def read_projector_capture(files, folder, admitted, image):
    """Retain the full output tail as decoder scratch without an A5 assertion."""
    returned = parse_json(files.read(folder / "CALL_RETURNED.json", MAX_RECORD))
    capture = NativeBudgetedCoreProjectionCapture(
        returned.get("status"), files.read(folder / "input.bin", MAX_INPUT_BYTES),
        files.read(folder / "source-after.bin", MAX_INPUT_BYTES),
        files.read(folder / "full-output.bin", OUTPUT_SCRATCH_BYTES),
        files.read(folder / "full-workspace.bin", WORKSPACE_BYTES))
    require(capture.source_before == admitted.projector_input
            and returned.get("image_pin") == pin(image)
            and returned.get("input_pin") == pin(capture.source_before)
            and returned.get("source_after_pin") == pin(capture.source_after)
            and returned.get("output_pin") == pin(capture.output_after)
            and returned.get("workspace_pin") == pin(capture.workspace_after),
            "complete original projector call binding differs")
    packet = capture.packet_bytes()
    require(files.read(folder / "packet.bin", MAX_INPUT_BYTES) == packet,
            "packet differs from the full actual returned prefix")
    raws, framed = admit_actual_projector_packet(admitted, packet)
    for index, raw in enumerate(raws):
        require(files.read(folder / ("module" + str(index) + ".json"), MAX_INPUT_BYTES) == raw,
                "frontend input is not the actual native packet slice")
    require(files.read(folder / "carrier.input.bin", wire.WIRE_LIMIT) == framed,
            "carrier frame differs from complete actual packet slices")
    return packet, raws, framed


def save_admission(folder, admitted):
    save_raw(folder / "canonical.core.json", admitted.canonical_core)
    save_raw(folder / "projection.reference.json", admitted.projection)
    save_raw(folder / "requests.reference.json", admitted.requests_record)
    save_json(folder / "TARGET_SHAPE.json", admitted.shape)


def _phase(action, directory, spec_sha):
    """Fixed normal producers inside the unchanged 30-second process owner."""
    folder = checked_path(directory)
    require(action in PHASES and re.fullmatch("[0-9a-f]{64}", spec_sha),
            "fixed normal phase and complete specification digest required")
    files, selected, source_inputs = Files(), None, None
    started = time.monotonic_ns()
    record = {"schema": SCHEMA, "action": action, "success": False,
              "native_call_started": False, "native_call_returned": False,
              "finally_errors": [], "executed_python_code_attested": False,
              "normal_component_production_claimed": False, "produced_target_executed": False,
              "whole_core_body_admission": "hosted", "object_abi_resource_admission": "hosted"}
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        raw = files.read(folder / "SPEC.json", MAX_RECORD)
        require(sha256(raw).hexdigest() == spec_sha, "normal phase specification changed")
        spec = parse_json(raw)
        carrier_binding = spec["carrier"]
        manifest = files.row(carrier_binding, MAX_RECORD)
        selected, _, _ = select_carrier(carrier_binding["path"], sha256(manifest).hexdigest(), files)
        read_phase_spec(files, folder, action, carrier_binding, selected)
        record["publication_identity"] = selected.identity
        source_inputs = pipeline_sources(files, selected)
        record["custody_before"] = selected._cold.capture_custody(source_inputs, root=ROOT)
        if action == "projector-build":
            source = source_inputs[PROJECTOR_SOURCE]
            save_json(folder / "CALL_STARTED.json", {"action": action, "source_pin": pin(source),
                      "compiler_pin": pin(selected._cold.compiler_bytes),
                      "ordinary_compiler_seconds": 20, "enclosing_owner_seconds": NATIVE_SECONDS})
            record["native_call_started"] = True
            # Original helper, observer, 20-second compiler bound and 1 MiB
            # output/workspace are retained. No alternate image is accepted.
            with release_compiler_calls(selected._cold.report_bytes):
                path, receipt = compile_stage(folder, "projector", selected._cold.compiler, source)
            record["native_call_returned"] = True
            path.chmod(0o600)
            record["output_pin"] = pin(files.read(path, CAPACITY))
        else:
            image = read_projector_build(files, checked_path(spec["projector_build"]), carrier_binding, selected)
            source = files.row(spec["source_input"], MAX_SOURCE)
            partition = files.row(spec["partition_input"], MAX_INPUT_BYTES)
            core = read_syntax(files, checked_path(spec["syntax"]), selected, source)
            admitted = admit_native_pipeline_input(core, partition)
            save_admission(folder, admitted)
            save_raw(folder / "input.bin", admitted.projector_input)
            save_json(folder / "CALL_STARTED.json", {"action": action, "image_pin": pin(image),
                      "source_pin": pin(admitted.projector_input),
                      "output_scratch_bytes": OUTPUT_SCRATCH_BYTES, "workspace_bytes": WORKSPACE_BYTES})
            native = NativeBudgetedCoreProjector(image, sha256(image).hexdigest())
            record["native_call_started"] = True
            before = time.monotonic_ns()
            capture = native.capture(admitted.projector_input)
            elapsed = time.monotonic_ns() - before
            record["native_call_returned"] = True
            # Preserve every returned byte before interpreting a status/frame.
            save_raw(folder / "source-after.bin", capture.source_after)
            save_raw(folder / "full-output.bin", capture.output_after)
            save_raw(folder / "full-workspace.bin", capture.workspace_after)
            save_json(folder / "CALL_RETURNED.json", {
                "status": capture.status, "image_pin": pin(image),
                "input_pin": pin(capture.source_before), "source_after_pin": pin(capture.source_after),
                "output_pin": pin(capture.output_after), "workspace_pin": pin(capture.workspace_after),
                "native_elapsed_ns": elapsed, "output_tail_is_decoder_scratch": True})
            packet = capture.packet_bytes()
            save_raw(folder / "packet.bin", packet)
            raws, framed = admit_actual_projector_packet(admitted, packet)
            for index, value in enumerate(raws):
                save_raw(folder / ("module" + str(index) + ".json"), value)
            save_raw(folder / "carrier.input.bin", framed)
            record.update(output_pin=pin(packet), actual_module_pins=[pin(v) for v in raws],
                          carrier_input_pin=pin(framed), host_reference_used_as_frontend_input=False)
        record["success"] = True
    except BaseException as error:
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        for label, check in (("files", files.check), ("ambient", no_ambient_selection),
                             ("publication", None if selected is None else selected.check)):
            if check is not None:
                try:
                    check()
                except BaseException as error:
                    record["success"] = False
                    record["finally_errors"].append({"scope": label, "type": type(error).__name__, "message": str(error)})
        if selected is not None and source_inputs is not None:
            try:
                final = pipeline_sources(files, selected)
                require(final == source_inputs, "normal phase loaded source closure changed")
                record["source_custody"] = selected._cold.capture_custody(final, root=ROOT)
                require(record["source_custody"] == record["custody_before"], "normal source custody changed")
                files.check()
            except BaseException as error:
                record["success"] = False
                record["finally_errors"].append({"scope": "source-custody", "type": type(error).__name__, "message": str(error)})
        record["source_inputs_unchanged"] = not record["finally_errors"]
        record["elapsed_ns"] = time.monotonic_ns() - started
        record["captured_inputs"] = files.rows()
        save_json(folder / "PHASE_RESULT.json", record)
    return 0 if record["success"] else 1


def invoke_owned(folder, action, command, *, label, observations, raw=None):
    from tools.hia_native_prepare_process import capture as run_owned
    process, owner = run_owned(command, cwd=folder, env=ENV, output=folder,
                               label=label, raw=raw, timeout=NATIVE_SECONDS)
    row = {"action": action, "command": command, "owner": owner,
           "returncode": process.returncode, "stdout_pin": pin(process.stdout),
           "stderr_pin": pin(process.stderr)}
    if raw is not None:
        row["input_pin"] = pin(raw)
    save_json(folder / "PARENT_OBSERVATION.json", row)
    observations.append(row)
    require(owner.get("preparation_completed") is True and process.returncode == 0 and not process.stderr,
            "normal owned phase did not complete; preserve its original terminal without replay")
    return process, row


def compile_source(manifest, expected_sha, source_path, partition_path, output):
    """One actual sequence; full same-source cold and normal carrier are required."""
    files, selected, source_inputs = Files(), None, None
    out = checked_path(output)
    require(not out.is_relative_to(ROOT), "normal pipeline output must be outside the source tree")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "profile": PROFILE, "action": "compile-source", "success": False,
              "phases": [], "produced_target_executed": False, "installed_worker_qualified": False,
              "whole_compiler_qualified": False, "normal_component_production_claimed": False,
              "executed_python_code_attested": False, "whole_core_body_admission": "hosted",
              "object_abi_resource_admission": "hosted", "old_qualification_inherited": False,
              "host_reference_used_as_frontend_input": False, "historical_process_order_rewritten": False}
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        selected, executable, carrier_image = select_carrier(manifest, expected_sha, files)
        carrier_binding = bound(checked_path(manifest), files.read(checked_path(manifest), MAX_RECORD))
        source = files.read(checked_path(source_path), MAX_SOURCE)
        partition = files.read(checked_path(partition_path), MAX_INPUT_BYTES)
        require(source and partition, "complete nonempty source and partition required")
        save_raw(out / "source.hepta", source)
        save_raw(out / "partition.json", partition)
        source_inputs = pipeline_sources(files, selected)
        report["source_custody"] = selected._cold.capture_custody(source_inputs, root=ROOT)
        report["publication_identity"] = selected.identity
        selected.check(); files.check()

        build = out / "00-projector-build"
        build.mkdir(mode=0o700)
        save_json(build / "SPEC.json", phase_spec(files, build, "projector-build", carrier_binding, selected))
        spec_raw = files.read(build / "SPEC.json", MAX_RECORD)
        _, row = invoke_owned(build, "projector-build",
            phase_command("projector-build", build, sha256(spec_raw).hexdigest()),
            label="process", observations=report["phases"])
        image = read_projector_build(files, build, carrier_binding, selected)

        syntax = out / "01-syntax"
        syntax.mkdir(mode=0o700)
        syntax_image = selected.toolchain / "hia-seed-assembly"
        require(str(syntax_image) in selected._files,
                "syntax executable is absent from the actual normal toolchain inventory")
        require(files.read(syntax_image, 4 << 20) == selected._files[str(syntax_image)][0],
                "syntax executable differs from its complete normal construction")
        _, row = invoke_owned(syntax, "syntax", [str(syntax_image), "--agent-compact"],
                               label="syntax", raw=source, observations=report["phases"])
        core = read_syntax(files, syntax, selected, source)
        admitted = admit_native_pipeline_input(core, partition)
        save_raw(out / "syntax.core.json", core)
        save_admission(out, admitted)

        project = out / "02-project"
        project.mkdir(mode=0o700)
        save_json(project / "SPEC.json", phase_spec(files, project, "project", carrier_binding, selected))
        spec_raw = files.read(project / "SPEC.json", MAX_RECORD)
        _, row = invoke_owned(project, "project",
            phase_command("project", project, sha256(spec_raw).hexdigest()),
            label="process", observations=report["phases"])
        _, actual = read_normal_phase(files, project, "project", carrier_binding, selected)
        packet, raws, framed = read_projector_capture(files, project, admitted, image)
        require(actual.get("output_pin") == pin(packet)
                and actual.get("actual_module_pins") == [pin(v) for v in raws]
                and actual.get("carrier_input_pin") == pin(framed)
                and actual.get("host_reference_used_as_frontend_input") is False,
                "actual projector report differs from its complete original packet")

        linked = out / "03-native-components"
        linked.mkdir(mode=0o700)
        process, row = invoke_owned(linked, "pipeline", [str(executable)],
                                    label="pipeline", raw=framed, observations=report["phases"])
        complete = read_owned_result(files, linked, "pipeline", "pipeline", [str(executable)], framed)
        require(complete == process.stdout, "full native carrier stream changed")
        decoded = wire.result_data(complete, expected_request=framed)
        require(decoded["exit_status"] == 0, "original five-call native carrier refused")
        tables = {name: object_tables(decoded["segments"][name]) for name in ("object0", "object1")}
        relocations = [sum(len(t["entries"]) for t in tables[name]["relocation_tables"])
                       for name in ("object0", "object1")]
        require(relocations == admitted.shape["external_call_relocations_expected"],
                "complete actual relocation inventory differs from the admitted source")
        save_json(linked / "OBJECT_TABLES.json", {"tables": tables, "relocation_counts": relocations})
        for name, raw in decoded["segments"].items():
            save_raw(linked / (name + ".bin"), raw)
        save_raw(out / "linked-image.elf", decoded["image"])
        save_raw(out / "descriptor.bin", decoded["descriptor"])
        report.update(success=True, target_shape=admitted.shape, calls=decoded["calls"],
                      projector_image_pin=pin(image), syntax_output_pin=pin(core),
                      actual_native_packet_pin=pin(packet), actual_module_pins=[pin(v) for v in raws],
                      carrier_image_pin=pin(carrier_image), carrier_input_pin=pin(framed),
                      segment_pins=decoded["segment_pins"], image_pin=pin(decoded["image"]),
                      descriptor_pin=pin(decoded["descriptor"]), binding=decoded["binding"],
                      actual_relocation_counts=relocations, projector_compiler_call_count=1,
                      syntax_call_count=1, projector_call_count=1, native_carrier_component_call_count=5,
                      target_os_entry="trap; not called", native_text_projection_and_link_complete=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        errors = []
        for label, check in (("files", files.check), ("ambient", no_ambient_selection),
                             ("publication", None if selected is None else selected.check)):
            if check is not None:
                try:
                    check()
                except BaseException as error:
                    errors.append({"scope": label, "type": type(error).__name__, "message": str(error)})
        if selected is not None and source_inputs is not None:
            try:
                final = pipeline_sources(files, selected)
                require(final == source_inputs, "normal pipeline loaded source closure changed")
                report["source_custody_after"] = selected._cold.capture_custody(final, root=ROOT)
                require(report["source_custody_after"] == report["source_custody"], "normal source custody changed")
                files.check()
            except BaseException as error:
                errors.append({"scope": "source-custody", "type": type(error).__name__, "message": str(error)})
        report["finally_errors"] = errors
        if errors:
            report["success"] = False
        report["captured_inputs"] = files.rows()
        save_json(out / "RESULT.json", report)
    return 0 if report["success"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    command = sub.add_parser("compile-source")
    command.add_argument("--manifest", required=True)
    command.add_argument("--manifest-sha256", required=True)
    command.add_argument("--source", required=True)
    command.add_argument("--partition", required=True)
    command.add_argument("--output", required=True)
    private = sub.add_parser("_phase")
    private.add_argument("phase", choices=PHASES)
    private.add_argument("directory")
    private.add_argument("spec_sha256")
    args = parser.parse_args(argv)
    if args.action == "_phase":
        return _phase(args.phase, args.directory, args.spec_sha256)
    return compile_source(args.manifest, args.manifest_sha256, args.source, args.partition, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
