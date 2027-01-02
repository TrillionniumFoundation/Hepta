#!/usr/bin/env python3
"""One bounded, source-bound Android arm64 hosted scalar CPU qualification.

This finite experiment uses the unchanged Mac/Linux portable Core/case bytes.
An existing C/assembly toolchain constructs only the independent freestanding
consumer. One existing operator-authorized device runs that consumer once.
No Bionic/JNI/App, whole-backend selfhost, FP/SIMD, mapping or backend
refinement proof, performance ranking, or whole release qualification is asserted.
The explicit retained mode consumes original six-owner worker objects and
receipts. It does not remap producer images or regenerate objects; the original
240-second whole deadline, cleanup reserve and per-command limits still apply.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import re
import struct
import sys
import time

MODULE_STARTED = time.monotonic()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.qualify_hia_macos_arm64_scalar import (
    canonical, file_hash, fixture_files, fixtures, _fixture_include,
)

WHOLE_SECONDS = 240
CLEANUP_RESERVE_SECONDS = 45
SUPPORT = (
    "tools/qualify_hia_android_arm64_scalar.py",
    "tools/qualify_hia_macos_arm64_scalar.py",
    "tools/android_arm64_scalar_observer.c",
    "tools/hia_linux_proc_maps.h",
    "tools/hia_linux_proc_maps_controls.c",
    "tools/android_arm64_scalar_observer.S",
    "tools/android_arm64_scalar_link.ld",
)
REQUIRED_SOURCE = (
    "hepta/hia_program.py", "hepta/clang_capture.py", "hepta/hia_arm64_scalar.py",
    "hepta/hia_android_arm64_scalar.py", "hepta/hia_machine_aarch64_elf.py",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json", *SUPPORT,
)


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_ANDROID_SCALAR_QUALIFICATION: " + message)


def complete_source_snapshot(root, manifest, expected_tree, deadline):
    """Bind all ordinary tracked bytes and executable modes without invoking Git."""
    require(type(manifest) is dict and 1 <= len(manifest) <= 10000, "bounded source manifest")
    require(re.fullmatch(r"[0-9a-f]{40}", expected_tree) is not None, "explicit Git tree identity")
    require(all(name in manifest for name in REQUIRED_SOURCE), "complete producer/observer source closure")
    actual_names = set()
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if relative.parts[0] == ".git":
            continue
        require(not path.is_symlink(), "ordinary source members only")
        if path.is_file():
            actual_names.add(relative.as_posix())
    require(actual_names == set(manifest), "exact complete source file inventory")
    observed, nodes = {}, {}
    for relative, expected in sorted(manifest.items()):
        require(time.monotonic() < deadline, "original whole qualification deadline expired")
        require(type(relative) is str and not Path(relative).is_absolute()
                and ".." not in Path(relative).parts
                and type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected),
                "ordinary exact source hash entry")
        path = root / relative
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        require(digest == expected, "source hash differs: " + relative)
        # Git records the owner execute bit for an ordinary file. Its mode is
        # part of the selected tree identity, not an exemption from it.
        mode = b"100755" if path.stat().st_mode & 0o100 else b"100644"
        observed[relative] = digest
        blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).digest()
        node = nodes
        for part in Path(relative).parts[:-1]:
            node = node.setdefault(part, {})
            require(type(node) is dict, "ordinary source path topology")
        node[Path(relative).name] = (mode, blob)
    def tree(node):
        data = bytearray()
        for name, value in sorted(node.items(), key=lambda pair: pair[0].encode()
                                  + (b"/" if type(pair[1]) is dict else b"")):
            mode, digest = (b"40000", tree(value)) if type(value) is dict else value
            data.extend(mode + b" " + name.encode() + b"\0" + digest)
        return sha1(b"tree " + str(len(data)).encode() + b"\0" + data).digest()
    actual_tree = tree(nodes).hex()
    require(actual_tree == expected_tree, "complete actual source Git tree differs")
    return {"files": observed, "sha256": sha256(canonical(observed)).hexdigest(),
            "git_tree": actual_tree, "scope": "complete-tracked-tree"}


def elf_function(image, name, length, *, executable=False):
    """Read a whole ordinary A64 function extent; no loader or ISA proof."""
    require(type(image) is bytes and 64 <= len(image) <= 16 * 1024 * 1024, "bounded ELF bytes")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", image)
    ident, typ, machine, version, _, phoff, shoff, _, ehsize, phsize, phnum, shsize, shnum, shnames = header
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and typ == (2 if executable else 1)
            and machine == 183 and version == 1 and ehsize == 64,
            "exact AArch64 ELF64 object or freestanding executable")
    require(shsize == 64 and 1 <= shnum <= 4096 and 0 < shnames < shnum
            and shoff + shnum * 64 <= len(image), "bounded complete ELF section table")
    sections = [struct.unpack_from("<IIQQQQIIQQ", image, shoff + i * 64) for i in range(shnum)]
    matches = []
    for section in sections:
        if section[1] != 2:
            continue
        _, _, _, _, offset, size, link, _, _, entsize = section
        require(entsize == 24 and size % 24 == 0 and size // 24 <= 65536
                and offset + size <= len(image) and 0 < link < shnum, "bounded ordinary symbol table")
        strings = sections[link]
        require(strings[1] == 3 and strings[4] + strings[5] <= len(image), "complete symbol strings")
        table = image[strings[4]:strings[4] + strings[5]]
        for position in range(offset, offset + size, 24):
            string, info, visibility, index, value, extent = struct.unpack_from("<IBBHQQ", image, position)
            require(string < len(table), "bounded symbol string")
            end = table.find(b"\0", string)
            require(end >= string, "terminated symbol string")
            if table[string:end] != name.encode() or info != 0x12 or index == 0:
                continue
            require(visibility == 0 and 0 < index < shnum and extent == length, "one exact public function extent")
            text = sections[index]
            require(text[1] == 1 and text[2] & 6 == 6 and text[2] & 1 == 0,
                    "function section declares allocated executable nonwritable bytes")
            relative = value - text[3] if executable else value
            require(0 <= relative and relative + length <= text[5]
                    and text[4] + relative + length <= len(image), "whole file function extent")
            matches.append(image[text[4] + relative:text[4] + relative + length])
    require(len(matches) == 1, "one exact ordinary HIA function symbol")
    if executable:
        require(phsize == 56 and 1 <= phnum <= 32 and phoff + phnum * phsize <= len(image),
                "complete bounded ELF program headers")
        loads, stacks = [], []
        for index in range(phnum):
            row = struct.unpack_from("<IIQQQQQQ", image, phoff + index * phsize)
            kind, flags, offset, address, _, files, memory, alignment = row
            require(kind not in (2, 3), "no interpreter or dynamic program segment")
            if kind == 1:
                require(flags in (4, 5, 6) and files <= memory and offset + files <= len(image)
                        and alignment >= 16384 and alignment & (alignment - 1) == 0
                        and offset % alignment == address % alignment,
                        "bounded declared RX/R/RW segments with at least 16-KiB alignment")
                loads.append(row)
            elif kind == 0x6474e551:
                stacks.append(flags)
        require(loads and stacks == [6], "explicit nonexecuting stack segment")
        require(any(row[1] == 5 and row[3] <= header[4] < row[3] + row[6] for row in loads),
                "entry lies in a declared RX segment")
    return matches[0]


def validate_android_observer(output, workload, texts):
    """Validate finite integer, actual-text and procfs mapping observations."""
    require(1 <= len(texts) <= 64 and all(type(text) is bytes
            and 1 <= len(text) <= 65536 for text in texts),
            "bounded nonempty expected function texts")
    lines = output.splitlines()
    expected = [case["expected"] for fixture in workload for case in fixture["cases"]]
    case_lines = [line.split() for line in lines if line.startswith("case ")]
    text_lines = [line.split() for line in lines if line.startswith("text ")]
    mapping_lines = [line.split() for line in lines if line.startswith("mapping ")]
    require(len(case_lines) == len(expected) and len(text_lines) == len(texts) * 2
            and len(mapping_lines) == len(texts) * 2
            and len(lines) == len(case_lines) + len(text_lines) + len(mapping_lines),
            "exact complete observation denominator including mappings")
    ordered, mapping_before = [], []
    for phase_number, phase in enumerate(("before", "after")):
        for index, text in enumerate(texts):
            row = mapping_lines[phase_number * len(texts) + index]
            require(len(row) == 8 and row[:3] == ["mapping", str(index), phase]
                    and all(re.fullmatch(r"[0-9a-f]{16}", value) for value in row[3:7])
                    and row[7] == "r-xp", "complete ordinary RX private mapping record")
            address, length, low, high = (int(value, 16) for value in row[3:7])
            require(address > 0 and length == len(text) and low < high
                    and low <= address < high and address + length <= high
                    and address + length <= (1 << 64) - 1,
                    "one actual mapping covers the whole expected function extent")
            identity = row[3:]
            if phase_number == 0:
                mapping_before.append(identity)
            else:
                require(identity == mapping_before[index],
                        "same actual function extent and mapping before and after calls")
            ordered.extend((row, ["text", str(index), phase, text.hex()]))
        if phase_number == 0:
            ordered.extend(case_lines)
    require([line.split() for line in lines] == ordered,
            "exact mappings/text before, calls, mappings/text after observation order")
    for index, (row, value) in enumerate(zip(case_lines, expected)):
        require(len(row) == 19 and row[:2] == ["case", str(index)]
                and all(re.fullmatch(r"[0-9a-f]{16}", word) for word in row[2:]) and int(row[2], 16) == value,
                "complete actual normalized scalar return")
        observed = [int(word, 16) for word in row[3:]]
        require(observed[0] == value and observed[1] == observed[2] and observed[1] % 16 == 0
                and observed[14] == observed[15], "x0, restored aligned SP and unchanged x18")
        require(observed[3:14] == [0x13579bdf24680000 | i for i in range(19, 30)], "x19-x29 preserved")
    return {"programs": len(workload), "cases": len(expected), "all_expected_results": True,
            "android_integer_abi_observed": True,
            "observed_registers": ["x0", "x18", *["x" + str(i) for i in range(19, 30)], "sp"],
            "actual_loaded_bytes_equal_before_after": True, "loaded_mapping_permissions_observed": True,
            "loaded_mapping_scope": "whole HIA function ranges, RX private and nonwritable, before and after calls",
            "mapping_records_per_phase": len(texts),
            "fp_simd_registers_observed": False, "whole_abi_formally_proved": False}


def pinned_tools(manifest):
    result = {}
    for label in ("clang", "linker", "adb"):
        row = manifest[label]
        invocation = Path(row["invocation_path"])
        require(invocation.is_absolute() and invocation.is_file(), "existing absolute tool invocation")
        binary = invocation.resolve(strict=True)
        require(str(binary) == row["resolved_binary"] and file_hash(binary) == row["sha256"],
                "exact pre-observed tool binary: " + label)
        result[label] = {"invocation_path": str(invocation), "resolved_binary": str(binary),
                         "sha256": row["sha256"]}
    return result


def require_shell_v2_feature(output):
    # The public `adb features` command prints one feature per line. The
    # device wire's comma-separated representation is not this CLI output.
    features = output.splitlines()
    require(features and all(re.fullmatch(r"[a-z0-9_]+", feature) for feature in features)
            and "shell_v2" in features, "ordinary shell-v2 transport with remote exit status")
    return features


def select_adb_transport(output, transport_id):
    """Return the serial for exactly one pre-observed online transport."""
    require(type(transport_id) is int and transport_id > 0,
            "explicit pre-observed device transport")
    require(type(output) is str, "ordinary ADB device-list text")
    token = "transport_id:" + str(transport_id)
    online = [fields for line in output.splitlines()
              if len(fields := line.split()) >= 2 and fields[1] == "device"]
    selected = [fields for fields in online if token in fields[2:]]
    require(len(selected) == 1, "same unique pre-observed online transport")
    fields = selected[0]
    require([field for field in fields[2:] if field.startswith("transport_id:")] == [token],
            "one canonical selected transport field")
    return fields[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--tool-device-manifest", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device-directory", required=True)
    parser.add_argument("--retained-subjects", type=Path)
    parser.add_argument("--retained-subjects-sha256")
    args = parser.parse_args(argv)
    require(bool(args.retained_subjects) == bool(args.retained_subjects_sha256),
            "retained subjects require their exact manifest SHA256")
    retained_mode = args.retained_subjects is not None
    require(not retained_mode or sys.dont_write_bytecode, "retained consumer requires Python -B")
    args.output = args.output.resolve()
    args.fixtures = args.fixtures.resolve()
    require(sys.platform == "linux" and platform.machine() == "x86_64", "actual operator Linux x86-64 host")
    require(not args.output.is_relative_to(ROOT), "keep evidence outside the exact source tree")
    require(re.fullmatch(r"/data/local/tmp/hepta-hia-android-a6095-[a-z0-9-]{16,64}",
                         args.device_directory), "one explicit private device directory")
    args.output.mkdir(parents=True, exist_ok=False)
    started, deadline = MODULE_STARTED, MODULE_STARTED + WHOLE_SECONDS
    report = {
        "schema": "hepta.hia.android-arm64-scalar-native-qualification.v2",
        "status": "STARTED", "mode": ("android-arm64-scalar-object-retained-six-owner"
                                    if retained_mode else "android-arm64-scalar-object-hosted"),
        "python": sys.version, "platform": platform.platform(), "source_root": str(ROOT),
        "whole_timeout_seconds": WHOLE_SECONDS, "command_cleanup_timeout_seconds": 3,
        "cleanup_reserved_within_whole_seconds": CLEANUP_RESERVE_SECONDS,
        "whole_deadline_includes": ["source", "fixtures", "device_identity", "build", "execution", "collection", "cleanup"],
        "device_directory": args.device_directory, "device_directory_created": False,
        "device_directory_creation_unknown": False, "device_cleanup_confirmed": False,
        "device_cleanup_scope": "known-created file and directory only; remote process retirement not inferred",
        "device_execution_terminal_observed": False, "native_requests": 0, "native_invocations": 0, "commands": [],
        "self_hosted": False, "mcp_producer": False, "refinement_proof": False,
        "whole_release_qualified": False, "benchmark": False,
        "bionic_jni_or_app_delivery_qualified": False,
        "loaded_mapping_permissions_observed": False, "detached_descendant_containment": False,
    }

    subjects = None
    if retained_mode:
        report.update(target_object_reemitted=False, native_owner_images_mapped_on_target=False)
    def save():
        report["wall_seconds"] = time.monotonic() - started
        (args.output / "summary.json").write_bytes(canonical(report))

    def remaining():
        available = deadline - time.monotonic()
        require(available > 0, "original whole qualification deadline expired")
        return available

    def capture(label, command, timeout, *, private=False, cleanup=False):
        # The capture primitive has its existing three-second reap budget. It
        # is reserved inside this job's one original deadline, never added to it.
        reserve = 0 if cleanup else CLEANUP_RESERVE_SECONDS
        effective = min(timeout, remaining() - reserve - 3)
        require(effective > 0, "no original whole budget remains for command and cleanup")
        row = {"label": label, "argv": command, "declared_timeout_seconds": timeout,
               "effective_timeout_seconds": effective, "status": "STARTED",
               "identity_output_omitted": private, "cleanup_phase": cleanup}
        report["commands"].append(row)
        save()
        command_started, out, err = time.monotonic(), b"", b""
        try:
            result = run_bounded(command, cwd=args.output, timeout=effective,
                                 stdout_limit=1024 * 1024, stderr_limit=65536)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, stdout_total_bytes=len(out),
                       stderr_total_bytes=len(err), status="COMPLETED")
            require(time.monotonic() - command_started <= effective,
                    "command returned after its original wall budget: " + label)
            remaining()
            require(result.returncode == 0, "command failed: " + label)
            return result.stdout
        except BaseException as error:
            failure = getattr(error, "capture", None)
            if failure is not None:
                out, err = failure.stdout, failure.stderr
                row.update(returncode=failure.returncode,
                           stdout_total_bytes=failure.stdout_total_bytes,
                           stderr_total_bytes=failure.stderr_total_bytes)
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic() - command_started
            for stream, raw in (("stdout", out), ("stderr", err)):
                retained = b"[device identity bytes deliberately omitted]\n" if private else raw
                (args.output / (label + "." + stream)).write_bytes(retained)
                row[stream + "_original_prefix_sha256"] = sha256(raw).hexdigest()
                row[stream + "_original_prefix_bytes"] = len(raw)
                row[stream + "_retained_sha256"] = sha256(retained).hexdigest()
                row[stream + "_retained_bytes"] = len(retained)
            save()

    save()
    try:
        source_manifest_raw = args.source_manifest.read_bytes()
        tool_manifest_raw = args.tool_device_manifest.read_bytes()
        source_manifest = json.loads(source_manifest_raw)
        tool_manifest = json.loads(tool_manifest_raw)
        before = complete_source_snapshot(ROOT, source_manifest, args.source_tree,
                                          deadline - CLEANUP_RESERVE_SECONDS)
        report.update(source_before=before, source_manifest_sha256=sha256(source_manifest_raw).hexdigest(),
                      tool_device_manifest_sha256=sha256(tool_manifest_raw).hexdigest(),
                      observer_source_before={p: file_hash(ROOT / p) for p in SUPPORT})
        from hepta.clang_capture import run_bounded
        from hepta.hia_program import execute_program, verify_program
        if retained_mode:
            from tools.hia_arm64_scalar_subjects import RetainedScalarSubjects
            require("tools/hia_arm64_scalar_subjects.py" in source_manifest,
                    "consumer source binds strict retained-subject reader")
        else:
            from hepta.hia_android_arm64_scalar import (
                build_android_arm64_scalar_object as build, emit_android_arm64_scalar_object as emit,
            )
        require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
                        for k, v in os.environ.items()), "explicit hosted producer selection only")
        frozen = fixture_files()
        require(set(p.name for p in args.fixtures.iterdir()) == set(frozen), "exact shared fixture inventory")
        for name, raw in frozen.items():
            require((args.fixtures / name).read_bytes() == raw, "unchanged portable Core/case bytes")
        report["fixture_sha256"] = {name: sha256(raw).hexdigest() for name, raw in frozen.items()}
        if retained_mode:
            subjects = RetainedScalarSubjects(args.retained_subjects, args.retained_subjects_sha256,
                target="aarch64-linux-android", consumer_source=source_manifest,
                workload=fixtures(), fixtures=frozen)
            report["retained_subjects_before"] = subjects.check()
            remaining()
        report["tools_before"] = pinned_tools(tool_manifest)
        report["tools_binary_hash_scope"] = tool_manifest["tools_binary_hash_scope"]
        clang, linker, adb = (report["tools_before"][name]["invocation_path"]
                              for name in ("clang", "linker", "adb"))
        expected_device = tool_manifest["device"]
        transport = expected_device["transport_id"]
        require(type(transport) is int and transport > 0, "explicit pre-observed device transport")
        adb_device = [adb, "-t", str(transport)]

        def device_binding(phase, *, cleanup=False):
            raw = capture("device-" + phase + "-list", [adb, "devices", "-l"], 5, private=True, cleanup=cleanup)
            serial = select_adb_transport(raw, transport)
            boot = capture("device-" + phase + "-boot", adb_device +
                           ["shell", "cat", "/proc/sys/kernel/random/boot_id"], 5, private=True, cleanup=cleanup).strip()
            fingerprint = capture("device-" + phase + "-build", adb_device +
                                  ["shell", "getprop", "ro.build.fingerprint"], 5, private=True, cleanup=cleanup).strip()
            digest = sha256((serial + "\0" + boot + "\0" + fingerprint).encode()).hexdigest()
            require(digest == expected_device["binding_sha256"], "exact device boot/build binding")
            return {"binding_sha256": digest, "transport_id": transport, "serial_exposed": False,
                    "properties": expected_device["properties"]}

        report["device_before"] = device_binding("before")
        features = require_shell_v2_feature(capture("device-features", adb_device + ["features"], 5))
        report["device_features"] = features
        report["device_shell_v2_confirmed"] = True
        report["clang_version"] = capture("clang-version", [clang, "--version"], 5)
        report["linker_version"] = capture("linker-version", [linker, "--version"], 5)
        for name in ("hia_linux_proc_maps.h", "hia_linux_proc_maps_controls.c"):
            (args.output / name).write_bytes((ROOT / "tools" / name).read_bytes())
        controls = args.output / "mapping-parser-controls"
        capture("compile-mapping-parser-controls", [clang, "--target=x86_64-linux-gnu",
                "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                "hia_linux_proc_maps_controls.c", "-o", str(controls)], 35)
        controls_stdout = capture("mapping-parser-controls", [str(controls)], 5)
        require(controls_stdout == "HIA_PROC_MAPS_CONTROLS_PASS 24\n",
                "all actual operator C mapping parser controls")
        report["mapping_parser_controls"] = {
            "scope": "operator-host C parser controls, not Android execution",
            "cases": 24, "executable_sha256": file_hash(controls),
        }
        workload, texts, artifacts = fixtures(), [], {}
        report["builds"] = []
        for fixture in workload:
            remaining()
            raw = (args.fixtures / (fixture["name"] + ".core.json")).read_bytes()
            checked = verify_program(raw)
            for case in fixture["cases"]:
                result = execute_program(checked, fixture["name"], case["arguments"], max_steps=128)
                require(result["status"] == "returned" and result["values"] == [case["expected"]],
                        "independent current Core execution differs from modular reference")
            path = args.output / (fixture["name"] + ".o")
            if subjects is None:
                image = emit(checked)
                built = build(raw, path)
                require(path.read_bytes() == image.object_bytes, "public builder equals direct emitter")
            else:
                image = subjects.object(fixture["name"])
                with path.open("xb") as stream:
                    stream.write(image.object_bytes)
                require(path.read_bytes() == image.object_bytes, "retained object copied without re-emission")
                built = image.receipt
            remaining()
            require(elf_function(image.object_bytes, fixture["name"], len(image.text_bytes)) == image.text_bytes,
                    "exact whole object function bytes")
            report["builds"].append(built)
            texts.append(image.text_bytes)
            artifacts[path.name] = file_hash(path)
        (args.output / "fixture.inc").write_text(_fixture_include(workload, texts))
        for source, destination in (("tools/android_arm64_scalar_observer.c", "observer.c"),
                                    ("tools/android_arm64_scalar_observer.S", "observer.S"),
                                    ("tools/android_arm64_scalar_link.ld", "link.ld")):
            (args.output / destination).write_bytes((ROOT / source).read_bytes())
        cflags = ["--target=aarch64-linux-gnu", "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding",
                  "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie",
                  "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-O2", "-Wall", "-Wextra",
                  "-Werror", "-std=c11"]
        capture("compile-c", [clang, *cflags, "-c", "observer.c", "-o", "observer-c.o"], 35)
        capture("compile-assembly", [clang, "--target=aarch64-linux-gnu", "-c", "observer.S",
                                      "-o", "observer-s.o"], 35)
        executable = args.output / "observer.elf"
        capture("link", [linker, "-m", "aarch64linux", "-static", "-z", "noexecstack",
                         "-z", "max-page-size=65536", "-T", "link.ld", "observer-c.o", "observer-s.o",
                         *artifacts, "-o", str(executable)], 45)
        final = executable.read_bytes()
        for fixture, text in zip(workload, texts):
            require(elf_function(final, fixture["name"], len(text), executable=True) == text,
                    "final executable preserves exact whole HIA function bytes")
        for name in ("fixture.inc", "observer.c", "observer.S", "link.ld", "observer-c.o", "observer-s.o", "observer.elf",
                     "hia_linux_proc_maps.h", "hia_linux_proc_maps_controls.c", "mapping-parser-controls"):
            artifacts[name] = file_hash(args.output / name)
        report["artifacts_before"] = artifacts
        report["object_to_executable_text_equal"] = True
        report["declared_elf_segments_checked"] = True
        target = args.device_directory + "/observer.elf"
        report["device_directory_creation_unknown"] = True
        capture("device-mkdir", adb_device + ["shell", "mkdir", "-m", "700", args.device_directory], 5)
        report["device_directory_created"] = True
        report["device_directory_creation_unknown"] = False
        save()
        capture("device-push", adb_device + ["push", str(executable), target], 15)
        capture("device-chmod", adb_device + ["shell", "chmod", "700", target], 5)

        def device_artifact(phase):
            row = capture("device-" + phase + "-sha256", adb_device + ["shell", "sha256sum", target], 5).split()
            require(row == [artifacts["observer.elf"], target], "exact full executable bytes on device")
            return row[0]

        report["device_artifact_before"] = device_artifact("before")
        report["native_requests"] = 1
        report["native_invocations"] = None
        report["native_transport"] = "adb shell -T; shell-v2 remote exit status, no PTY"
        report["observer_own_resource_limits"] = {
            "cpu_seconds": 10, "stack_bytes": 8388608, "core_bytes": 0,
            "wall_alarm_seconds": 20, "set_and_readback_required": True,
        }
        save()
        output = capture("native", adb_device + ["shell", "-T", target], 20)
        report["native_invocations"] = 1
        report["device_execution_terminal_observed"] = True
        report["observation"] = validate_android_observer(output, workload, texts)
        report["loaded_mapping_permissions_observed"] = report["observation"]["loaded_mapping_permissions_observed"]
        report["device_artifact_after"] = device_artifact("after")
        report["status"] = "OBSERVATIONS_COMPLETE"
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
    finally:
        if report["device_directory_created"]:
            report["cleanup_status"] = "STARTED"
            try:
                report["device_after"] = device_binding("cleanup", cleanup=True)
                capture("device-remove-own-file", adb_device + ["shell", "rm", "-f", target], 5, cleanup=True)
                capture("device-remove-own-directory", adb_device + ["shell", "rmdir", args.device_directory], 5, cleanup=True)
                report.update(device_cleanup_confirmed=True, cleanup_status="CONFIRMED")
            except BaseException as cleanup_error:
                report["cleanup_status"] = "NOT_CONFIRMED"
                report["cleanup_error"] = type(cleanup_error).__name__ + ": " + str(cleanup_error)
                if report["status"] == "OBSERVATIONS_COMPLETE":
                    report.update(status="FAIL", error="own-directory cleanup was not confirmed")
        else:
            report["cleanup_status"] = "NOT_OWNED_CREATION_UNKNOWN" if report["device_directory_creation_unknown"] else "NOT_CREATED"
        if report["status"] == "OBSERVATIONS_COMPLETE":
            try:
                after = complete_source_snapshot(ROOT, source_manifest, args.source_tree, deadline)
                report["source_after"] = after
                report["observer_source_after"] = {p: file_hash(ROOT / p) for p in SUPPORT}
                report["artifacts_after"] = {name: file_hash(args.output / name) for name in artifacts}
                report["tools_after"] = pinned_tools(tool_manifest)
                require(before == after and report["observer_source_before"] == report["observer_source_after"],
                        "full source and observer identities remain stable")
                require(report["artifacts_before"] == report["artifacts_after"]
                        and report["tools_before"] == report["tools_after"], "exact artifacts and selected tool binaries remain stable")
                require(args.source_manifest.read_bytes() == source_manifest_raw
                        and args.tool_device_manifest.read_bytes() == tool_manifest_raw, "frozen input manifest bytes remain stable")
                require(set(p.name for p in args.fixtures.iterdir()) == set(frozen)
                        and all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()),
                        "same complete portable fixture bytes remain stable")
                if subjects is not None:
                    report["retained_subjects_after"] = subjects.check()
                    require(report["retained_subjects_after"] == report["retained_subjects_before"],
                            "retained inputs changed during target observation")
                remaining()
                report.update(status="PASS", source_files_stable=True, fixtures_stable=True,
                              device_identity_stable=True, source_tests_executed=0)
            except BaseException as identity_error:
                report.update(status="FAIL", error=type(identity_error).__name__ + ": " + str(identity_error))
        save()
    print(json.dumps({"status": report["status"], "summary": str(args.output / "summary.json"),
                      "native_invocations": report["native_invocations"], "wall_seconds": report["wall_seconds"],
                      "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
