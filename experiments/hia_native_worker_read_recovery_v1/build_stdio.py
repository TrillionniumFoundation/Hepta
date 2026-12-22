"""Build and exercise explicit retained-read ELF component transports.

This is not a whole Worker installation or a public provider selection. The
input is the exact five-component development build, never a cold receipt.
"""
from __future__ import annotations

import argparse
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author, stdio_author
from experiments.hia_native_worker_read_recovery_v1.compile_programs import (
    B3_BYTES, B3_SHA256, validate_compilation)
from experiments.hia_native_worker_read_recovery_v1.qualify_components import (
    CallLog, GuardedEntry, PROGRAM_PINS, admit_build)

HERE = Path(__file__).resolve().parent
PACKERS = ("retained_read_stdio_packer", "agent_journal_stdio_packer")
SEALS = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def sealed(raw, label):
    fd = os.memfd_create(label, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short component descriptor write")
            view = view[count:]
        os.lseek(fd, 0, os.SEEK_SET)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, SEALS)
        require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) == SEALS
                and os.pread(fd, len(raw) + 1, 0) == raw, "sealed component differs")
        return fd
    except BaseException:
        os.close(fd)
        raise


def mapped_call(image, payload, capacity, workspace=b"", fill=0):
    source = ctypes.create_string_buffer(payload, max(1, len(payload)))
    output = ctypes.create_string_buffer(bytes((fill,)) * capacity, capacity)
    state = ctypes.create_string_buffer(workspace, len(workspace)) if workspace else None
    code = image._entry(source, len(payload), output, capacity, state, len(workspace))
    return code, output.raw, state.raw if state is not None else b""


def process_call(executable, expected, payload, log, *, sealed_input=True, arguments=()):
    program = input_fd = None
    raw = None
    primary = None
    observation_errors = []
    started = time.monotonic_ns()
    result = None
    row = {"role": executable.name, "image": expected, "arguments": list(arguments),
           "sealed_executable": True, "sealed_input": sealed_input,
           "timeout_seconds": 5, "timed_out": False, "launch_attempted": False}
    stage = "read-executable"
    try:
        raw = admission.read_regular(executable)
        require(admission.pin(raw) == expected, "component executable changed before launch")
        stage = "seal-executable"
        program = sealed(raw, "hia-retained-read-component")
        if sealed_input:
            stage = "seal-input"
            input_fd = sealed(payload, "hia-retained-read-input")
        stage = "retain-input"
        row["input"] = log.keep(payload)
        stage = "launch"
        parameters = {"stdin": input_fd} if sealed_input else {"input": payload}
        row["launch_attempted"] = True
        result = subprocess.run(["/proc/self/fd/" + str(program), *arguments],
            pass_fds=(program,), env={"PATH": ""}, capture_output=True, timeout=5,
            check=False, **parameters)
        stage = "retain-output"
        row.update({"returncode": result.returncode, "stdout": log.keep(result.stdout),
                    "stderr": log.keep(result.stderr)})
    except BaseException as exc:
        primary = exc
        row["failure_stage"] = stage
        row["error"] = {"type": type(exc).__name__, "message": str(exc),
                        "errno": getattr(exc, "errno", None)}
        if isinstance(exc, subprocess.TimeoutExpired):
            row["timed_out"] = True
            for name, data in (("stdout", exc.stdout or b""), ("stderr", exc.stderr or b"")):
                try:
                    row[name] = log.keep(data)
                except BaseException as failure:
                    observation_errors.append((name + "-retention", failure))
        raise
    finally:
        row["elapsed_ns"] = time.monotonic_ns() - started
        # Acquisition, observation and evidence failures all leave this scope
        # through both original descriptors. No failed query can skip close.
        for name, fd, expected_bytes in (("executable", program, raw),
                                        ("input", input_fd, payload)):
            if fd is None:
                continue
            try:
                row[name + "_seals_after"] = fcntl.fcntl(fd, fcntl.F_GET_SEALS)
                after = os.pread(fd, len(expected_bytes) + 1, 0)
                row[name + "_bytes_after"] = admission.pin(after)
                require(row[name + "_seals_after"] == SEALS and after == expected_bytes,
                        "executed component " + name + " identity changed")
            except BaseException as failure:
                observation_errors.append((name + "-observation", failure))
            finally:
                try:
                    os.close(fd)
                    row[name + "_descriptor_closed"] = True
                except BaseException as failure:
                    row[name + "_descriptor_closed"] = False
                    observation_errors.append((name + "-close", failure))
        if raw is not None:
            try:
                require(admission.read_regular(executable) == raw,
                        "executed component file identity changed")
            except BaseException as failure:
                observation_errors.append(("executable-file-observation", failure))
        row["observation_errors"] = [{"stage": name, "type": type(exc).__name__,
                                     "message": str(exc), "errno": getattr(exc, "errno", None)}
                                    for name, exc in observation_errors]
        try:
            with (log.output / "processes.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
        except BaseException as failure:
            observation_errors.append(("process-evidence", failure))
        if observation_errors:
            details = "; ".join(name + ": " + repr(exc) for name, exc in observation_errors)
            if primary is not None:
                primary.add_note("Component cleanup/observation: " + details)
            else:
                raise admission.SourceRefused("Component cleanup/observation failed: " + details) \
                    from observation_errors[0][1]
    return result, row


def standalone_controls(executables, business_images, log):
    from hepta.hia_agent_store import wire
    from hepta.hia_agent_contract import VERSION
    results = []

    def invoke(role, payload, expected, *, sealed_input=True, arguments=(), returncode=0):
        item = executables[role]
        result, row = process_call(Path(item["path"]), item["image"], payload, log,
                                  sealed_input=sealed_input, arguments=arguments)
        require(result.returncode == returncode and result.stderr == b"" and result.stdout == expected,
                "standalone component differs: " + role)
        row["comparison_passed"] = True
        results.append(row)
        return result.stdout

    def mapped(name, payload, capacity, workspace=b""):
        log.group = "standalone-reference:" + name
        count, output, _ = mapped_call(business_images[name], payload, capacity, workspace)
        require(type(count) is int and 0 <= count <= capacity, "mapped reference refused the case")
        return output[:count]

    ref = {"id": "a-123", "sha256": "b" * 64, "uri": "hia://artifacts/a-123"}
    encoded = wire(ref)
    for data, offset, limit in ((b"", 0, 1), ("甲乙".encode(), 0, 5), (b"a\xff", 0, 1),
                                (b"\0" * 70000, 0, 65536), (b"abc", 3, 1)):
        payload = struct.pack("<8s3Q", b"HIAARC01", offset, limit, len(encoded)) + encoded + data
        expected = mapped("agent_read_page", payload, 40 + 69 + 4 * ((limit + 2) // 3),
                          bytes(len(encoded) + 4128))
        invoke("hia-agent-read-page", payload, expected)
    basic_page = struct.pack("<8s2Q", b"HIAARP01", 0, 3) + b"abc"
    invoke("hia-agent-read-page", basic_page, b"", sealed_input=False, returncode=2)
    invoke("hia-agent-read-page", basic_page, b"", arguments=("unexpected",), returncode=2)

    arguments = {"artifact": ref, "catalog_sha256": "c" * 64, "max_bytes": 512}
    request = wire(arguments)
    plan = mapped("agent_read_request", request, 8192, bytes(32768))
    invoke("hia-agent-read-request", request, plan)
    invoke("hia-agent-read-request", wire({**arguments, "unknown": True}), b"", returncode=2)
    invoke("hia-agent-read-request", request, b"", sealed_input=False, returncode=2)

    # This exercises the first real retained effect transition. It does not
    # supply an invented Store row or mark the complete read transaction done.
    effect = struct.pack("<8s4Q", b"HIAFDE01", 1, 1, 0, len(plan)) + plan
    action = mapped("agent_read_request", effect, 8192, bytes(32768))
    require(len(action) >= 48, "retained effect omitted its complete action")
    invoke("hia-agent-read-effect", effect, struct.pack("<Q", len(action)) + action,
           sealed_input=False)
    # The retained reactor distinguishes malformed framing (2) from truncated
    # pipe I/O (4); an empty stream is the original clean end-of-session (0).
    invoke("hia-agent-read-effect", b"", b"", sealed_input=False)
    invoke("hia-agent-read-effect", b"badmagic" + effect[8:], b"", sealed_input=False, returncode=2)
    invoke("hia-agent-read-effect", effect[:39], b"", sealed_input=False, returncode=4)
    invoke("hia-agent-read-effect", effect[:-1], b"", sealed_input=False, returncode=4)

    for generation in (0, 1, (1 << 40) + 5):
        ready = struct.pack("<8s9Q", b"HIATXR01", 1, 0, 0, 0, 0, generation, 0, 0, 0)
        expected = struct.pack("<2Q", 1, generation)
        require(mapped("agent_store_transport", ready, 16, bytes(8)) == expected,
                "Store readiness reference differs")
        invoke("hia-agent-store-ready", ready, expected)
    invoke("hia-agent-store-ready", ready[:8] + struct.pack("<Q", 2) + ready[16:], b"", returncode=2)

    generation = (1 << 40) + 5
    acknowledged = b"HIAJWZ01HIASTCP1" + struct.pack("<6Q", 5, 8, 1, 0, 2, generation)
    expected = b"HIAJWG01" + struct.pack("<4Q", 1, 2, generation, 0)
    require(mapped("agent_journal_transport", acknowledged, 40, struct.pack("<3Q", 17, 0, 0)) == expected,
            "Journal cost acknowledgement reference differs")
    invoke("hia-agent-journal-read-workflow", acknowledged, expected)
    invoke("hia-agent-journal-read-workflow", acknowledged[:-1], b"", returncode=2)

    identity = b"r-" + b"a" * 64
    details = b'{"error":null,"replayed":false}'
    cost = struct.pack("<8s6Q", b"HIAJCF01", 123456789, 1, 0, 8, 66, len(details))
    cost += b"hia_read" + identity + details
    cost_result = mapped("agent_journal_transport", cost, 1024, bytes(24))
    # HIA emits the existing typed INSERT, including the exact original ID.
    fields = (b"", b"hia_read", identity, b"123456789", b"completed", details)
    cursor = 184
    directory = bytearray()
    for index, field in enumerate(fields):
        directory.extend(struct.pack("<3Q", 0 if index == 0 else 3, cursor, len(field)))
        cursor += len(field)
    independent = struct.pack("<8s4Q", b"HIAINS01", 1, 2, 0, 6) + directory + b"".join(fields)
    require(cost_result == independent, "Journal cost INSERT differs from the independent typed fixture")
    invoke("hia-agent-journal-cost", cost, struct.pack("<Q", len(cost_result)) + cost_result)

    def recipe(request_id, completed):
        def field(key, value=None):
            key = key.encode()
            if value is None:
                return bytes((1, len(key), 0)) + key
            value = value.encode()
            return bytes((0, len(key), len(value))) + key + value
        return (field("contract_version", VERSION) + bytes((0, 10, len(request_id))) +
                b"request_id" + request_id + field("status", "completed" if completed else "rejected")
                + field("result" if completed else "error"))
    for stage in (13, 14):
        state = bytearray(512)
        state[:8] = b"HIAJRN02"
        struct.pack_into("<Q", state, 8, 10)
        state[192:258] = identity
        packet = struct.pack("<8s7Q", b"HIAJIN01", 0, 520, stage, 4300, 0, 0, 0) + state
        body = recipe(identity, stage == 13)
        expected = struct.pack("<8s5Q", b"HIAJOU01", len(body), len(body), 0, 0, 0) + body
        invoke("hia-agent-journal", packet, expected)
    invoke("hia-agent-journal", packet, b"", sealed_input=False, returncode=2)
    invoke("hia-agent-journal", packet[:16] + struct.pack("<Q", 519) + packet[24:], b"", returncode=2)

    # The transaction executable requires an actual inherited Store descriptor.
    # This component stage only verifies its original missing-descriptor refusal.
    invoke("hia-agent-store-unique", b"", b"", returncode=2)
    return results


def build(core_root, component_build, compiler, output):
    core_root, component_build = Path(core_root), Path(component_build)
    compiler, output = Path(compiler), Path(output)
    _, original_raw, baseline, _, _ = current_author.load_inputs(core_root)
    before = admission.capture_core(core_root, baseline)
    compiler_raw = admission.read_regular(compiler, max_bytes=B3_BYTES)
    require(len(compiler_raw) == B3_BYTES and sha256(compiler_raw).hexdigest() == B3_SHA256,
            "retained development B3 differs")
    input_report_raw = admission.read_regular(component_build / "BUILD.json")
    input_report = json.loads(input_report_raw, object_pairs_hook=admission.unique_object)
    admit_build(input_report)
    require(input_report["build_driver"] == admission.pin(admission.read_regular(HERE / "compile_programs.py"))
            and input_report["source_author_driver"] == admission.pin(admission.read_regular(HERE / "current_author.py")),
            "component producer source differs")
    business, business_sources = {}, {}
    for name, pins in PROGRAM_PINS.items():
        source = admission.read_regular(component_build / "authored" / (name + ".hepta"))
        raw = admission.read_regular(component_build / "compiles" / (name + ".flat"))
        require(admission.pin(source) == pins["source"] and admission.pin(raw) == pins["image"],
                "read component source or image differs")
        business[name], business_sources[name] = raw, source
    drivers = {name: admission.read_regular(HERE / name) for name in (
        "build_stdio.py", "stdio_author.py", "STDIO_SOURCE_PINS.json",
        "compile_programs.py", "qualify_components.py")}
    output.mkdir(mode=0o700)
    authored = output / "authored"
    command = [sys.executable, "-B", "-m", "experiments.hia_native_worker_read_recovery_v1.stdio_author",
               "--core-source-root", str(core_root), "--output", str(authored)]
    author = subprocess.run(command, cwd=core_root,
        env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, timeout=90, check=False)
    (output / "source-author.stdout").write_bytes(author.stdout)
    (output / "source-author.stderr").write_bytes(author.stderr)
    require(author.returncode == 0, "stdio source author failed")
    author_raw = admission.read_regular(authored / "REPORT.json")
    author_report = json.loads(author_raw, object_pairs_hook=admission.unique_object)
    require(author_report.get("status") == "CURRENT_READ_STDIO_AUTHORED"
            and author_report.get("core") == input_report["core"]
            and author_report.get("native_target_entries") == 0
            and author_report.get("complete_core_source_files") == 4298
            and author_report.get("driver") == admission.pin(drivers["stdio_author.py"])
            and author_report.get("source_manifest") == admission.pin(drivers["STDIO_SOURCE_PINS.json"])
            and author_report.get("current_author_manifest") == admission.pin(original_raw)
            and author_report.get("role_modes") == stdio_author.ROLE_MODES
            and set(author_report.get("role_prefixes", {})) == set(current_author.ROLE_PROGRAMS)
            and set(author_report.get("programs", {})) == set(PACKERS)
            and all(author_report.get(key) is False for key in stdio_author.FALSE_BOUNDARIES),
            "stdio source author relation differs")
    from tools.qualify_hia_selfhost import compile_stage
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    directory = output / "compiles"
    directory.mkdir(mode=0o700)
    targets = output / "executables"
    targets.mkdir(mode=0o700)
    log = CallLog(output)
    images, compiled, captured_sources, executables = {}, {}, {}, {}
    report = {
        "schema": "hepta.hia.current-retained-read-stdio-development-build.v1",
        "core": input_report["core"], "compiler": admission.pin(compiler_raw),
        "compiler_scope": "retained-development-B3", "fresh_cold_campaign": None,
        "input_component_build": admission.pin(input_report_raw),
        "source_author_report": admission.pin(author_raw),
        "driver_sources": {name: admission.pin(raw) for name, raw in drivers.items()},
        "passed": False, **{key: False for key in stdio_author.FALSE_BOUNDARIES}}
    started = time.monotonic()
    try:
        for name in PACKERS:
            source = admission.read_regular(authored / (name + ".hepta"))
            expected = {key: author_report["programs"][name][key] for key in ("bytes", "sha256")}
            require(admission.pin(source) == expected, "packer source changed")
            image_path, receipt = compile_stage(directory, name, compiler, source, output_extension=".flat")
            raw = admission.read_regular(image_path)
            validate_compilation(receipt, source, raw)
            native = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
            native.admitted_source_sha256 = sha256(source).hexdigest()
            native._entry = GuardedEntry(native._entry, name, log)
            images[name] = native
            captured_sources[name] = source
            compiled[name] = {"source": expected, "image": admission.pin(raw),
                              "receipt": receipt, "original_compile_wall_limit_seconds": 20}
        for role, declared in author_report["role_prefixes"].items():
            prefix = admission.read_regular(authored / "prefixes" / (role + ".bin"))
            require(admission.pin(prefix) == declared["prefix"], "transport prefix changed")
            names = declared["images"]
            parts = [business[name] for name in names]
            if role == stdio_author.JOURNAL_ROLE:
                require(names == ["agent_journal", "agent_journal_transport"]
                        and declared["mode"] == "journal-two-image-v1"
                        and len(declared["calls"]) == 2, "Journal composition differs")
                packer = images["agent_journal_stdio_packer"]
                request = struct.pack("<8s2Q", b"HIAJPK01", *map(len, parts)) + b"".join(parts)
            else:
                require(names == [current_author.ROLE_PROGRAMS[role]]
                        and declared["mode"] == stdio_author.ROLE_MODES[role]
                        and len(declared["calls"]) == 1, "single-image composition differs")
                packer = images["retained_read_stdio_packer"]
                request = struct.pack("<8sQ", b"HIAMCPK1", declared["mode"]) + parts[0]
            size = len(prefix) + sum(map(len, parts))
            log.group = "pack:" + role
            count, result, _ = mapped_call(packer, request, size)
            expected = bytearray(prefix)
            struct.pack_into("<2Q", expected, 96, size, size)
            image_offset = 0
            for hole, part in zip(declared["calls"], parts):
                require(type(hole) is int and 176 <= hole <= len(prefix) - 4, "call hole differs")
                struct.pack_into("<i", expected, hole, len(prefix) + image_offset - hole - 4)
                image_offset += len(part)
            expected.extend(b"".join(parts))
            require(count == size and result == expected, "native packer changed fixed transport or image bytes")
            log.group = "pack-small-output:" + role
            refused, unchanged, _ = mapped_call(packer, request, size - 1, fill=0xa7)
            require(refused == 0xfffffffe and unchanged == b"\xa7" * (size - 1),
                    "packer small-output refusal changed")
            path = targets / role
            with path.open("xb") as stream:
                stream.write(result)
            path.chmod(0o500)
            executables[role] = {"path": str(path), "image": admission.pin(result),
                "prefix": declared, "complete_component_images": {name: PROGRAM_PINS[name]["image"] for name in names}}
        for mode in (0, 1, 5, 6, 7, 18, 19, 20, 22, 26, 45, (1 << 64) - 1):
            log.group = "closed-pack-mode:" + str(mode)
            code, result, _ = mapped_call(images["retained_read_stdio_packer"],
                struct.pack("<8sQ", b"HIAMCPK1", mode) + b"\x90", 64, fill=0xa7)
            require(code == 0xffffffff and result == b"\xa7" * 64,
                    "undeclared transport mode was accepted or mutated output")
        for packet in (b"", b"HIAMCPK1" + bytes(8), b"badmagic" + struct.pack("<Q", 4) + b"\x90"):
            log.group = "closed-pack-header"
            code, result, _ = mapped_call(images["retained_read_stdio_packer"], packet, 64, fill=0xa7)
            require(code == 0xffffffff and result == b"\xa7" * 64, "invalid stdio pack header accepted")
        for name, raw in business.items():
            native = NativeHiaJsonImage(raw, PROGRAM_PINS[name]["image"]["sha256"])
            native.admitted_source_sha256 = PROGRAM_PINS[name]["source"]["sha256"]
            native._entry = GuardedEntry(native._entry, "business:" + name, log)
            images[name] = native
        process_results = standalone_controls(executables, images, log)
        report.update({"passed": True, "native_compiler_calls": len(compiled),
                       "native_packer_and_reference_calls": log.count,
                       "standalone_process_calls": len(process_results),
                       "standalone_process_results": process_results,
                       "native_executables": executables, "packer_compilations": compiled,
                       "store_transaction_with_real_engine_qualified": False,
                       "retained_read_full_transaction_qualified": False})
    finally:
        # Retain completed compile/pack evidence even when a later control fails.
        # Its presence never changes the independent overall passed flag.
        report.update({"native_compiler_calls": len(compiled),
                       "packer_compilations": compiled, "native_executables": executables})
        log.stream.close()
        for name, native in images.items():
            expected = business[name] if name in business else admission.read_regular(directory / (name + ".flat"))
            require(native._mapping[:] == expected, "mapped component changed")
            native._mapping.close()
        require(admission.capture_core(core_root, baseline) == before, "complete Core changed during stdio build")
        require(admission.read_regular(compiler, max_bytes=B3_BYTES) == compiler_raw
                and admission.read_regular(component_build / "BUILD.json") == input_report_raw,
                "compiler or input component report changed")
        for name, raw in business.items():
            require(admission.read_regular(component_build / "compiles" / (name + ".flat")) == raw
                    and admission.read_regular(component_build / "authored" / (name + ".hepta"))
                        == business_sources[name],
                    "input business source or image changed")
        for name, raw in drivers.items():
            require(admission.read_regular(HERE / name) == raw, "stdio driver source changed")
        require(admission.read_regular(HERE / "SOURCE_PINS.json") == original_raw
                and admission.read_regular(authored / "REPORT.json") == author_raw,
                "stdio author relation changed")
        for name, source in captured_sources.items():
            require(admission.read_regular(authored / (name + ".hepta")) == source,
                    "native packer source changed")
        for role, item in executables.items():
            require(admission.pin(admission.read_regular(Path(item["path"]))) == item["image"]
                    and admission.pin(admission.read_regular(authored / "prefixes" / (role + ".bin")))
                        == item["prefix"]["prefix"],
                    "native executable or fixed prefix changed")
        report.update({"source_after": True, "complete_core_source_files": len(before),
                       "complete_core_snapshot": admission.pin(current_author.json_bytes(before)),
                       "elapsed_seconds": time.monotonic() - started,
                       "retained_native_calls": log.count,
                       "calls_log": admission.pin(admission.read_regular(output / "calls.jsonl"))})
        with (output / "BUILD.json").open("xb") as stream:
            stream.write(current_author.json_bytes(report))
    require(report["passed"], "stdio component build failed; original evidence retained")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--component-build", required=True, type=Path)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = build(args.core_source_root, args.component_build, args.compiler, args.output)
    print(json.dumps({"passed": report["passed"],
        "native_executables": len(report["native_executables"]),
        "standalone_process_calls": report["standalone_process_calls"],
        "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
