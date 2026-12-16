"""Explicit cold-publication build and invocation of the five-call Core CLI.

The Python entry owns files and processes and prepares the existing source-bound
Core requests. HIA emits the carrier; the actual frontend/object/linker images
perform compilation inside it. The produced HIACPA01 compiler is read as data,
never executed here. No Worker/default provider, ledger or installation changes.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import os
import re
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from hepta import hia_current_core_pipeline_protocol as wire
from tools.hia_current_core_build_io import capture, json_bytes, parse_json, pin, require_pin, save_json, save_raw
from tools.hia_current_core_publication_inputs import CurrentCorePublicationInputs, checked_path, require
from tools import generate_hia_current_core_pipeline as author

SELF = "tools/hia_current_core_pipeline.py"
SCHEMA = "hepta.hia.current-core-component-cli.v1"
ENV = {"PATH": "", "LANG": "C", "LC_ALL": "C"}
NATIVE_SECONDS = 30
MAX_RECORD = 16 << 20
OWNER = "tools/hia_selfhost_process_owner.py"


def canonical_wire(value):
    import json
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def no_ambient_selection():
    from tools.hia_current_core_build_phase import no_ambient_selection as original
    require(original(), "ambient native/default/verifier selection is not empty")
    require(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,
            "this explicit CLI requires the ordinary -I -S -B interpreter entry")


class Files:
    """A current physical capture; historical stamps never replace fresh reads."""
    def __init__(self):
        self.files = {}

    def read(self, path, maximum=64 << 20):
        path = checked_path(str(path))
        raw, observed = capture(path, maximum)
        key = str(path)
        if key in self.files:
            require((raw, observed) == self.files[key][:2], "input changed during recapture")
            maximum = min(maximum, self.files[key][2])
        self.files[key] = (raw, observed, maximum)
        return raw

    def row(self, row, maximum=64 << 20):
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "git_blob"},
                "complete original file locator required")
        raw = self.read(checked_path(row["path"]), maximum)
        require_pin(raw, row)
        return raw

    def check(self):
        for name, (raw, observed, maximum) in self.files.items():
            require(capture(Path(name), maximum) == (raw, observed), "original file changed after use")

    def rows(self):
        return {name: {"pin": pin(raw), "physical": observed}
                for name, (raw, observed, _) in self.files.items()}


def bound(path, raw):
    return {"path": str(checked_path(str(path))), **pin(raw)}


def loaded_sources(files):
    """Bind source files and reject bytecode caches, not attest executed code."""
    # Normal rendering can import additional project modules. Complete it
    # before enumerating the actual source closure, then re-read the HIA file.
    packer = files.read(ROOT / author.PACKER, 1 << 20)
    require(packer == author.render_assembly(author.document()).encode(),
            "normal physical HIA packer differs from the complete actual author")
    result = {}
    for name, module in sorted(tuple(sys.modules.items())):
        location = getattr(module, "__file__", None)
        if not location:
            continue
        path = Path(location).absolute()
        try:
            relative = path.relative_to(ROOT).as_posix()
        except ValueError:
            continue
        require(path.suffix == ".py" and path == path.resolve(strict=True),
                "project module does not name its actual ordinary Python source")
        cached = getattr(module, "__cached__", None)
        require(cached is None or not Path(cached).exists(),
                "project bytecode cache is outside this source-bound CLI profile")
        result[relative] = files.read(path)
    result[author.PACKER] = files.read(ROOT / author.PACKER, 1 << 20)
    return result


def expected_carrier(images):
    """HIA-VM data oracle only. Never substitute it for native packer output."""
    prefix, holes = author.template()
    ordered = tuple(images[role] for role in wire.ROLE_NAMES)
    wire.pack_frame(ordered)
    raw = bytearray(prefix + b"".join(ordered))
    offsets = [len(prefix), len(prefix) + len(ordered[0]),
               len(prefix) + len(ordered[0]) + len(ordered[1])]
    for name, image_index in zip(author.CALLS, author.CALL_IMAGE, strict=True):
        hole = holes[name]
        displacement = offsets[image_index] - hole - 4
        require(-(1 << 31) <= displacement < 1 << 31, "component rel32 leaves its range")
        struct.pack_into("<i", raw, hole, displacement)
    struct.pack_into("<Q", raw, 96, len(raw))
    struct.pack_into("<Q", raw, 104, len(raw))
    require(len(raw) <= wire.PACK_LIMIT, "complete carrier exceeds its explicit pack bound")
    return bytes(raw)


def compile_data(files, folder, selected):
    """Read the actual ordinary compile_stage response and full output buffer."""
    from tools.qualify_hia_selfhost import _compile_observation_size
    folder = checked_path(str(folder))
    source = files.read(folder / "packer.input.bin", 1 << 20)
    require(source == files.read(ROOT / author.PACKER, 1 << 20),
            "native compiler did not receive the actual normal HIA packer")
    raw = files.read(folder / "packer.receipt.json", MAX_RECORD)
    receipt = parse_json(raw)
    output = files.read(folder / "packer.output.bin", 1 << 20)
    size = _compile_observation_size(
        receipt, output, image_format="flat-x86-64",
        compiler_sha256=sha256(selected._cold.compiler_bytes).hexdigest(),
        source_sha256=sha256(source).hexdigest(), input_bytes=len(source))
    require(size is not None, "ordinary complete compiler ABI receipt was not successful")
    image = files.read(folder / "packer.image.bin", 1 << 20)
    require(image == output[:size] and receipt.get("produced_bytes") == size
            and receipt.get("produced_sha256") == sha256(image).hexdigest(),
            "retained packer image differs from the actual native compilation")
    return image, receipt


def result_reader_sources(files):
    """Preload the complete retained data reader before source custody freezes."""
    from hepta import hia_current_budgeted_core_native
    # This imports representation readers and their ordinary dependencies only.
    # No NativeHiaJsonImage is instantiated and no component image is mapped.
    require(all(callable(getattr(hia_current_budgeted_core_native, name, None))
                for name in ("packet_assembly", "public_entry_symbol", "unpack_linked")),
            "complete current result reader is unavailable")
    return loaded_sources(files)


def checked_loaded_sources(files, before):
    """Re-read every loaded project source and reject a late or changed closure."""
    after = loaded_sources(files)
    files.check()
    require(type(before) is dict and after == before,
            "loaded project source closure changed after the original capture")
    return after


def successful_owner(files, folder, label, command, *, input_raw=None):
    """Require the original source-bound owner and its full request, no replay."""
    from tools.hia_native_prepare_process import _stdin_command
    request_raw = files.read(folder / (label + ".owner.json.request.json"), 1 << 20)
    request = parse_json(request_raw)
    owner_raw = files.read(folder / (label + ".owner.json"), 4 << 20)
    owner = parse_json(owner_raw)
    implementation = files.read(ROOT / OWNER, 1 << 20)
    expected_command = command
    if input_raw is not None:
        require(files.read(folder / (label + ".input"), wire.RESULT_LIMIT) == input_raw,
                "owned stdin capture differs")
        expected_command = _stdin_command(command, folder / (label + ".input"), input_raw, ENV)
    require(type(request) is dict and request.get("command") == expected_command
            and request.get("cwd") == str(folder) and request.get("env") == ENV
            and request.get("qualification_seconds") == NATIVE_SECONDS
            and request.get("cleanup_seconds") == 3
            and type(request.get("started_ns")) is int
            and request.get("deadline_ns") == request["started_ns"] + NATIVE_SECONDS * 1000000000
            and request.get("implementation_sha256") == sha256(implementation).hexdigest()
            and request.get("stdout_path") == str(folder / (label + ".stdout"))
            and request.get("stderr_path") == str(folder / (label + ".stderr"))
            and request.get("receipt_path") == str(folder / (label + ".owner.json")),
            "original owner request is not this exact bounded invocation")
    require(type(owner) is dict and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and owner.get("schema") == request.get("schema")
            and owner.get("request_sha256") == sha256(request_raw).hexdigest()
            and owner.get("implementation_sha256") == request["implementation_sha256"]
            and owner.get("returncode") == 0 and type(owner.get("returncode")) is int
            and owner.get("exit_observed_before_deadline") is True
            and owner.get("cleanup", {}).get("complete") is True
            and owner.get("cleanup", {}).get("observed_echild") is True
            and not any(e.get("kind") == "owned_child_sigkill" for e in owner.get("events", [])),
            "original owner has not confirmed successful completion and ECHILD")
    require(files.read(folder / (label + ".stderr"), MAX_RECORD) == b"",
            "successful private invocation has unexpected stderr")
    return owner


def phase_command(action, folder, spec_sha):
    return [sys.executable, "-I", "-S", "-B", str(ROOT / SELF), "_phase",
            action, str(folder), spec_sha]


def verify_custody(files, selected, custody):
    require(type(custody) is dict and type(custody.get("native_inputs")) is dict
            and type(custody.get("host_authoring_inputs")) is dict,
            "complete original same-source custody required")
    named = {**custody["native_inputs"], **custody["host_authoring_inputs"]}
    captured = {}
    for name, row in named.items():
        require(type(name) is str and not name.startswith("/") and ".." not in Path(name).parts,
                "source custody path is redirected")
        captured[name] = files.read(ROOT / name)
        require_pin(captured[name], row)
    require(selected._cold.capture_custody(captured, root=ROOT) == custody,
            "original clean Git/source custody does not rederive")
    return captured


def read_phase(files, folder, action, selected):
    raw = files.read(folder / "SPEC.json", MAX_RECORD)
    spec = parse_json(raw)
    require(type(spec) is dict and set(spec) ==
            {"schema", "action", "source_root", "publication", "publication_identity", "compile"}
            and spec["schema"] == SCHEMA and spec["action"] == action
            and spec["source_root"] == str(ROOT) and spec["publication_identity"] == selected.identity,
            "original phase specification differs from current production selection")
    require(files.row(spec["publication"], 16384) == selected._files[str(selected.path)][0],
            "phase publication record differs")
    command = phase_command(action, folder, sha256(raw).hexdigest())
    observed_owner = successful_owner(files, folder, "process", command)
    parent = parse_json(files.read(folder / "PARENT_OBSERVATION.json", MAX_RECORD))
    adapter = parent.get("owner", {})
    require(parent.get("action") == action and parent.get("command") == command
            and parent.get("returncode") == 0 and type(parent.get("returncode")) is int
            and adapter.get("preparation_completed") is True
            and adapter.get("supervisor_returncode") == 0
            and adapter.get("request_sha256") == observed_owner["request_sha256"]
            and adapter.get("receipt_sha256") == sha256(files.read(folder / "process.owner.json", 4 << 20)).hexdigest()
            and parent.get("stdout_pin") == pin(files.read(folder / "process.stdout", MAX_RECORD))
            and parent.get("stderr_pin") == pin(b""),
            "original parent did not confirm this owner's complete terminal publication")
    result = parse_json(files.read(folder / "PHASE_RESULT.json", MAX_RECORD))
    require(result.get("schema") == SCHEMA and result.get("action") == action
            and result.get("success") is True and result.get("finally_errors") == []
            and result.get("executed_python_code_attested") is False
            and result.get("source_inputs_unchanged") is True
            and result.get("publication_identity") == selected.identity,
            "complete original private phase did not succeed")
    verify_custody(files, selected, result.get("source_custody"))
    return spec, result


def selected_carrier(files, build, selected):
    """Recheck both actual producers; a JSON success flag alone is insufficient."""
    compile_folder, pack_folder = build / "compile", build / "pack"
    compile_spec, first = read_phase(files, compile_folder, "compile", selected)
    pack_spec, second = read_phase(files, pack_folder, "pack", selected)
    require(compile_spec["compile"] is None and pack_spec["compile"] == str(compile_folder),
            "original compile-to-pack edge is redirected")
    image, compile_receipt = compile_data(files, compile_folder, selected)
    packet = wire.pack_frame(tuple(selected.images[role] for role in wire.ROLE_NAMES))
    require(files.read(pack_folder / "input.bin", wire.PACK_LIMIT) == packet,
            "actual packer input is not the three current production images")
    returned = parse_json(files.read(pack_folder / "CALL_RETURNED.json", MAX_RECORD))
    full = files.read(pack_folder / "full-output.bin", wire.PACK_LIMIT)
    carrier = files.read(pack_folder / "pipeline.elf", wire.PACK_LIMIT)
    require(len(full) == wire.PACK_LIMIT and type(returned.get("result_u64")) is int
            and 0 < returned["result_u64"] <= wire.PACK_LIMIT
            and len(carrier) == returned["result_u64"] and carrier == full[:len(carrier)]
            and full[len(carrier):] == bytes([165]) * (wire.PACK_LIMIT - len(carrier))
            and returned.get("image_pin") == pin(image)
            and returned.get("source_pin") == pin(packet)
            and returned.get("output_pin") == pin(full)
            and returned.get("source_unchanged") is True
            and second.get("output_pin") == pin(carrier)
            and first.get("output_pin") == pin(image),
            "actual packer return/input/output/unchanged guard differs")
    require(carrier == expected_carrier(selected.images),
            "full native packer output differs from actual HIA data oracle")
    require(files.files[str(pack_folder / "pipeline.elf")][1]["mode"] == 0o500,
            "owned carrier executable mode differs")
    return carrier


def _phase(action, directory, spec_sha):
    folder = checked_path(directory)
    require(action in ("compile", "pack") and re.fullmatch("[0-9a-f]{64}", spec_sha),
            "fixed private producer action and specification required")
    files, selected = Files(), None
    record = {"schema": SCHEMA, "action": action, "success": False, "native_call_started": False,
              "native_call_returned": False, "finally_errors": [], "executed_python_code_attested": False,
              "produced_target_executed": False, "installed_worker_qualified": False}
    start = time.monotonic_ns()
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        spec_raw = files.read(folder / "SPEC.json", MAX_RECORD)
        require(sha256(spec_raw).hexdigest() == spec_sha, "private phase specification changed")
        spec = parse_json(spec_raw)
        require(type(spec) is dict and set(spec) ==
                {"schema", "action", "source_root", "publication", "publication_identity", "compile"}
                and spec["schema"] == SCHEMA and spec["action"] == action
                and spec["source_root"] == str(ROOT), "private phase binding differs")
        raw = files.row(spec["publication"], 16384)
        selected = CurrentCorePublicationInputs(spec["publication"]["path"], sha256(raw).hexdigest())
        require(selected.identity == spec["publication_identity"], "publication changed before private phase")
        record["publication_identity"] = selected.identity
        source_inputs = loaded_sources(files)
        record["custody_before"] = selected._cold.capture_custody(source_inputs, root=ROOT)
        if action == "compile":
            require(spec["compile"] is None, "compile phase has a foreign predecessor")
            from tools.qualify_hia_selfhost import compile_stage, release_compiler_calls
            # The ordinary compiler helper retains its original 20-second ABI
            # invocation. The enclosing original process owner adds no retry.
            source = files.read(ROOT / author.PACKER, 1 << 20)
            source_inputs.update(loaded_sources(files))
            selected._cold.capture_custody(source_inputs, root=ROOT)
            save_json(folder / "CALL_STARTED.json", {"action": action, "source_pin": pin(source),
                      "compiler_pin": pin(selected._cold.compiler_bytes)})
            record["native_call_started"] = True
            with release_compiler_calls(selected._cold.report_bytes):
                path, receipt = compile_stage(folder, "packer", selected._cold.compiler, source)
            record["native_call_returned"] = True
            output = files.read(path, 1 << 20)
            record["output_pin"] = pin(output)
        else:
            compile_folder = checked_path(spec["compile"])
            require(compile_folder == folder.parent / "compile", "normal compile location is redirected")
            read_phase(files, compile_folder, "compile", selected)
            image, _ = compile_data(files, compile_folder, selected)
            packet = wire.pack_frame(tuple(selected.images[role] for role in wire.ROLE_NAMES))
            save_raw(folder / "input.bin", packet)
            # Reuse the existing six-argument RW-to-RX loader; it is a private
            # normal producer, not a hosted substitute for the HIA packer.
            import ctypes
            from hepta.hia_json_preflight_native import NativeHiaJsonImage
            expected = expected_carrier(selected.images)
            source_inputs.update(loaded_sources(files))
            selected._cold.capture_custody(source_inputs, root=ROOT)
            native = NativeHiaJsonImage(image, sha256(image).hexdigest())
            source = ctypes.create_string_buffer(packet, len(packet))
            output = ctypes.create_string_buffer(bytes([165]) * wire.PACK_LIMIT, wire.PACK_LIMIT)
            workspace = ctypes.create_string_buffer(4096)
            save_json(folder / "CALL_STARTED.json", {"action": action, "image_pin": pin(image),
                      "source_pin": pin(packet), "capacity": wire.PACK_LIMIT, "workspace_bytes": 4096})
            record["native_call_started"] = True
            before = time.monotonic_ns()
            returned = native._entry(source, len(packet), output, wire.PACK_LIMIT, workspace, 4096)
            elapsed = time.monotonic_ns() - before
            record["native_call_returned"] = True
            full = output.raw
            save_raw(folder / "full-output.bin", full)
            observation = {"result_u64": returned, "image_pin": pin(image), "source_pin": pin(packet),
                           "output_pin": pin(full), "source_unchanged": source.raw == packet,
                           "native_elapsed_ns": elapsed, "capacity": wire.PACK_LIMIT, "workspace_bytes": 4096}
            save_json(folder / "CALL_RETURNED.json", observation)
            require(observation["source_unchanged"] and 0 < returned <= wire.PACK_LIMIT
                    and full[returned:] == bytes([165]) * (wire.PACK_LIMIT - returned),
                    "actual native packer refused or changed input/tail")
            carrier = full[:returned]
            require(carrier == expected,
                    "native packer output differs from full HIA VM data oracle")
            path = folder / "pipeline.elf"
            save_raw(path, carrier); path.chmod(0o500)
            files.read(path, wire.PACK_LIMIT)
            record["output_pin"] = pin(carrier)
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
        if selected is not None:
            try:
                record["source_custody"] = selected._cold.capture_custody(loaded_sources(files), root=ROOT)
                files.check()
            except BaseException as error:
                record["success"] = False
                record["finally_errors"].append({"scope": "source-custody", "type": type(error).__name__, "message": str(error)})
        record["source_inputs_unchanged"] = not record["finally_errors"]
        record["elapsed_ns"] = time.monotonic_ns() - start
        record["captured_inputs"] = files.rows()
        save_json(folder / "PHASE_RESULT.json", record)
    return 0 if record["success"] else 1


def build(publication, expected_sha, output):
    """Use completed same-source cold/publication; never bootstrap qualification."""
    from tools.hia_native_prepare_process import capture as run_owned
    files, selected = Files(), None
    out = checked_path(output)
    require(not out.is_relative_to(ROOT), "production outputs must be outside the source tree")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "action": "build", "success": False, "phases": [],
              "produced_target_executed": False, "installed_worker_qualified": False,
              "whole_compiler_qualified": False, "executed_python_code_attested": False}
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        selected = CurrentCorePublicationInputs(publication, expected_sha)
        original = files.read(selected.path, 16384)
        custody = selected._cold.capture_custody(loaded_sources(files), root=ROOT)
        for action in ("compile", "pack"):
            folder = out / action
            folder.mkdir(mode=0o700)
            spec = {"schema": SCHEMA, "action": action, "source_root": str(ROOT),
                    "publication": bound(selected.path, original), "publication_identity": selected.identity,
                    "compile": str(out / "compile") if action == "pack" else None}
            spec_raw = json_bytes(spec)
            save_raw(folder / "SPEC.json", spec_raw)
            command = phase_command(action, folder, sha256(spec_raw).hexdigest())
            process, owner = run_owned(command, cwd=folder, env=ENV, output=folder,
                                       label="process", timeout=NATIVE_SECONDS)
            row = {"action": action, "command": command, "owner": owner,
                   "returncode": process.returncode, "stdout_pin": pin(process.stdout),
                   "stderr_pin": pin(process.stderr)}
            save_json(folder / "PARENT_OBSERVATION.json", row)
            report["phases"].append(row)
            require(owner.get("preparation_completed") is True and process.returncode == 0 and not process.stderr,
                    "normal private producer did not finish; keep original owner/UNKNOWN, no replay")
            read_phase(files, folder, action, selected)
        carrier = selected_carrier(files, out, selected)
        report.update(success=True, publication_identity=selected.identity, carrier_pin=pin(carrier),
                      source_custody=selected._cold.capture_custody(loaded_sources(files), root=ROOT))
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
        report["finally_errors"] = errors
        if errors:
            report["success"] = False
        report["captured_inputs"] = files.rows()
        save_json(out / "BUILD_REPORT.json", report)
    if report["success"]:
        raw = json_bytes({"schema": wire.PACK_SCHEMA, "profile": wire.PROFILE, "build_root": str(out),
                          "publication": bound(selected.path, original), "publication_identity": selected.identity,
                          "carrier_pin": pin(carrier), "source_custody": report["source_custody"],
                          "build_report": pin((out / "BUILD_REPORT.json").read_bytes()),
                          "hianam_production_claimed": False, "installed_worker_qualified": False})
        save_raw(out / "pipeline-manifest.json", raw)
    return 0 if report["success"] else 1


def select_carrier(path, expected_sha, files):
    raw = files.read(checked_path(path), MAX_RECORD)
    require(type(expected_sha) is str and re.fullmatch("[0-9a-f]{64}", expected_sha)
            and sha256(raw).hexdigest() == expected_sha, "complete external carrier manifest pin required")
    value = parse_json(raw)
    require(type(value) is dict and set(value) == {"schema", "profile", "build_root", "publication",
            "publication_identity", "carrier_pin", "source_custody", "build_report",
            "hianam_production_claimed", "installed_worker_qualified"}
            and value["schema"] == wire.PACK_SCHEMA and value["profile"] == wire.PROFILE
            and value["hianam_production_claimed"] is False and value["installed_worker_qualified"] is False
            and json_bytes(value) == raw, "independent exact pipeline selection domain required")
    publication = files.row(value["publication"], 16384)
    selected = CurrentCorePublicationInputs(value["publication"]["path"], sha256(publication).hexdigest())
    build_root = checked_path(value["build_root"])
    require(not build_root.is_relative_to(ROOT) and selected.identity == value["publication_identity"],
            "carrier/current-publication relationship differs")
    report_raw = files.read(build_root / "BUILD_REPORT.json", MAX_RECORD)
    require_pin(report_raw, value["build_report"])
    report = parse_json(report_raw)
    require(report.get("success") is True and report.get("finally_errors") == []
            and report.get("publication_identity") == selected.identity
            and report.get("carrier_pin") == value["carrier_pin"]
            and report.get("source_custody") == value["source_custody"],
            "complete original build report differs")
    carrier = selected_carrier(files, build_root, selected)
    require_pin(carrier, value["carrier_pin"])
    # Recreate the exact originally captured host/native custody domain. New
    # invocation imports are captured separately, without rewriting history.
    verify_custody(files, selected, value["source_custody"])
    return selected, build_root / "pack" / "pipeline.elf", carrier


def compile_current(manifest, expected_sha, output):
    """Call the actual five-component ELF once; retain its target without exec."""
    from tools.hia_native_prepare_process import capture as run_owned
    from hepta.hia_current_budgeted_core_contract import (
        CURRENT_SOURCE, project_current_compiler_core, prepare_current_core_object_requests)
    files, selected = Files(), None
    source_inputs = None
    out = checked_path(output)
    require(not out.is_relative_to(ROOT), "pipeline results must be outside the source tree")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "action": "compile-current", "success": False,
              "native_pipeline_started": False, "native_pipeline_terminal": False,
              "produced_target_executed": False, "installed_worker_qualified": False,
              "whole_compiler_qualified": False, "executed_python_code_attested": False}
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        selected, executable, carrier = select_carrier(manifest, expected_sha, files)
        source = files.read(ROOT / CURRENT_SOURCE["path"], 1 << 20)
        require_pin(source, CURRENT_SOURCE)
        projection = project_current_compiler_core(source)
        requests_raw = prepare_current_core_object_requests(source, projection.projection_bytes)
        requests = parse_json(requests_raw)
        modules = requests["module_requests"]
        require(requests["all_127_current_functions_projected_once"] is True
                and len(requests["core_relations"]) == 127 and len(modules) == 2
                and [row["module_index"] for row in modules] == [0, 1]
                and [row["public_roots"] for row in modules] == [["f0"], []]
                and [row["output_profile"] for row in modules] == ["elf", "flat"],
                "complete current two-module request/profile order differs")
        raws = tuple(canonical_wire(row["json_input"]) for row in modules)
        for row, raw in zip(modules, raws, strict=True):
            require_pin(raw, row["json_input_pin"])
        packet = wire.request_frame(*raws)
        save_raw(out / "whole-source.hepta", source)
        save_raw(out / "projection.json", projection.projection_bytes)
        save_raw(out / "complete.core.json", projection.canonical_core)
        save_raw(out / "requests.json", requests_raw)
        for index, raw in enumerate(raws):
            save_raw(out / ("module" + str(index) + ".json"), raw)
        source_inputs = result_reader_sources(files)
        report["source_custody"] = selected._cold.capture_custody(source_inputs, root=ROOT)
        selected.check(); files.check()
        report["native_pipeline_started"] = True
        save_json(out / "CALL_STARTED.json", {"carrier_pin": pin(carrier), "input_pin": pin(packet),
                  "command": [str(executable)], "seconds": NATIVE_SECONDS})
        process, owner = run_owned([str(executable)], cwd=out, env=ENV, output=out,
                                   label="pipeline", raw=packet, timeout=NATIVE_SECONDS)
        report["owner"] = owner
        report["returncode"] = process.returncode
        report["stdout_pin"] = pin(process.stdout); report["stderr_pin"] = pin(process.stderr)
        report["native_pipeline_terminal"] = (
            owner.get("status") in ("OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED")
            and owner.get("cleanup", {}).get("complete") is True
            and owner.get("cleanup", {}).get("observed_echild") is True)
        require(owner.get("preparation_completed") is True and process.returncode == 0 and not process.stderr,
                "native pipeline did not finish successfully; original terminal/UNKNOWN retained without replay")
        successful_owner(files, out, "pipeline", [str(executable)], input_raw=packet)
        decoded = wire.result_data(process.stdout, expected_request=packet)
        require(decoded["exit_status"] == 0, "native five-call carrier reported refusal")
        for name, raw in decoded["segments"].items():
            save_raw(out / (name + ".bin"), raw)
        save_raw(out / "linked-image.elf", decoded["image"])
        save_raw(out / "descriptor.bin", decoded["descriptor"])
        report.update(success=True, calls=decoded["calls"], segment_pins=decoded["segment_pins"],
                      image_pin=pin(decoded["image"]), descriptor_pin=pin(decoded["descriptor"]),
                      binding=decoded["binding"], publication_identity=selected.identity,
                      actual_component_call_count=5, target_os_entry="trap; not called")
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
                final_sources = checked_loaded_sources(files, source_inputs)
                report["source_custody_after"] = selected._cold.capture_custody(final_sources, root=ROOT)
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
    build_parser = sub.add_parser("build")
    build_parser.add_argument("--publication-inputs", required=True)
    build_parser.add_argument("--publication-sha256", required=True)
    build_parser.add_argument("--output", required=True)
    compile_parser = sub.add_parser("compile-current")
    compile_parser.add_argument("--manifest", required=True)
    compile_parser.add_argument("--manifest-sha256", required=True)
    compile_parser.add_argument("--output", required=True)
    phase_parser = sub.add_parser("_phase", help=argparse.SUPPRESS)
    phase_parser.add_argument("phase", choices=("compile", "pack"))
    phase_parser.add_argument("output")
    phase_parser.add_argument("spec_sha256")
    args = parser.parse_args(argv)
    if args.action == "build":
        return build(args.publication_inputs, args.publication_sha256, args.output)
    if args.action == "compile-current":
        return compile_current(args.manifest, args.manifest_sha256, args.output)
    return _phase(args.phase, args.output, args.spec_sha256)


if __name__ == "__main__":
    raise SystemExit(main())
