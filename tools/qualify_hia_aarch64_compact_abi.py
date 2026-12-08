"""Independent physical ABI oracle for compact target-emitted codegen witnesses.

Clang assembles only the test caller. The two complete HIA program images are
included byte-for-byte, with no relocations or rewriting. This oracle is not a
compiler, seed, packer, installed service, or full-cold qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import traceback

IMAGE_NAMES = ("original-transform.flat", "changed-transform.flat")
EXTRA_SOURCES = set()


def source_identity(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, timeout=15, text=True).strip()
    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("exact source checkout root required")
    return {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
            "worktree_clean": not git("status", "--porcelain", "--untracked-files=all")}


def wrapper(raw, stack_bytes):
    if (len(raw) < 24 or len(raw) % 4 or stack_bytes not in (64, 80) or struct.unpack_from("<III", raw) !=
            (0xA9BF7BFD, 0x910003FD, 0xD10003FF | (stack_bytes << 10))):
        raise ValueError("actual HIA wrapper prologue differs")
    for at in range(12, min(len(raw), 4096), 4):
        if struct.unpack_from("<I", raw, at)[0] == 0xD65F03C0:
            if struct.unpack_from("<III", raw, at - 8) != (0x910003BF, 0xA8C17BFD, 0xD65F03C0):
                raise ValueError("wrapper does not restore SP from x29 and pop x29/x30")
            return raw[:at + 4]
    raise ValueError("bounded actual wrapper epilogue was not found")


def object_text(raw, images):
    if len(raw) < 64 or raw[:16] != b"\x7fELF\x02\x01\x01" + bytes(9):
        raise ValueError("oracle assembler result is not the retained ELF64 encoding")
    h = struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
    if h[:5] != (1, 183, 1, 0, 0) or h[6:11] != (0, 64, 0, 0, 64):
        raise ValueError("oracle assembler produced an unexpected object header")
    table, count, names_index = h[5], h[11], h[12]
    if not 0 < names_index < count <= 64 or table % 8 or table + count * 64 != len(raw):
        raise ValueError("oracle object section domain differs")
    rows = [struct.unpack_from("<IIQQQQIIQQ", raw, table + 64 * i) for i in range(count)]
    if any(rows[0]) or any(row[4] < 64 or row[4] + row[5] > table for row in rows[1:]):
        raise ValueError("oracle object has unbounded sections")
    if any(row[1] in (4, 9) and row[5] for row in rows):
        raise ValueError("the independent test caller must have no relocations")
    def payload(row):
        return raw[row[4]:row[4] + row[5]]
    def name(strings, offset):
        if not 0 <= offset < len(strings):
            raise ValueError("unbounded oracle symbol name")
        end = strings.find(b"\0", offset)
        if end < 0:
            raise ValueError("unterminated oracle symbol name")
        return strings[offset:end].decode("ascii")
    strings = payload(rows[names_index])
    names = [name(strings, row[0]) for row in rows]
    if names.count(".text") != 1 or names.count(".symtab") != 1:
        raise ValueError("oracle text/symbol sections are ambiguous")
    text_index = names.index(".text")
    text_row = rows[text_index]
    if text_row[1:4] != (1, 6, 0) or text_row[8] != 4:
        raise ValueError("oracle text is not aligned read/execute code")
    text = payload(text_row)
    symbols_row = rows[names.index(".symtab")]
    if (symbols_row[1] != 2 or symbols_row[9] != 24 or symbols_row[5] % 24
            or not 0 < symbols_row[6] < count):
        raise ValueError("oracle symbol table differs")
    symbol_strings = payload(rows[symbols_row[6]])
    symbols = {}
    records = payload(symbols_row)
    for at in range(0, len(records), 24):
        n, info, other, section, value, size = struct.unpack_from("<IBBHQQ", records, at)
        label = name(symbol_strings, n)
        if label and section == 0:
            raise ValueError("oracle test caller has an undefined symbol")
        if label in ("_start", "actual_original", "actual_changed"):
            if label in symbols or section != text_index or value + size > len(text):
                raise ValueError("oracle executable symbol differs")
            symbols[label] = {"offset": value, "bytes": size}
    if set(symbols) != {"_start", "actual_original", "actual_changed"} or symbols["_start"]["offset"] != 0:
        raise ValueError("oracle entry and actual image symbols are incomplete")
    for symbol, raw_image in zip(("actual_original", "actual_changed"), images):
        span = symbols[symbol]
        if (span["bytes"] != len(raw_image) or span["offset"] % 4
                or text[span["offset"]:span["offset"] + span["bytes"]] != raw_image):
            raise ValueError("oracle assembler changed the actual HIA-generated image")
    return text, symbols


def oracle_elf(text):
    """Package only the independent caller; no producer or HIA image is changed."""
    if not text or len(text) % 4 or len(text) > 1 << 20:
        raise ValueError("independent ABI oracle text is outside its envelope")
    end = (4096 + len(text) + 4095) & ~4095
    header = (b"\x7fELF\x02\x01\x01" + bytes(9)
              + struct.pack("<HHIQQQIHHHHHH", 2, 183, 1, 0x401000, 64, 0, 0, 64, 56, 3, 0, 0, 0)
              + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, end, end, 4096)
              + struct.pack("<IIQQQQQQ", 1, 6, end, 0x600000, 0x600000, 131072, 131072, 4096)
              + struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 16))
    return header + bytes(4096 - len(header)) + text + bytes(end - 4096 - len(text)) + bytes(131072)


def qualify(o, args, base):
    expected = {"commit": args.source_commit, "tree": args.source_tree, "worktree_clean": True}
    before = source_identity(args.source)
    if before != expected:
        raise ValueError("explicit exact clean source identity required")
    predecessor_raw = base.read_bounded(args.codegen_report, base.METADATA_BYTES)
    if sha256(predecessor_raw).hexdigest() != args.codegen_report_sha256:
        raise ValueError("complete codegen predecessor report differs")
    predecessor = json.loads(predecessor_raw)
    if (predecessor.get("passed") is not True or predecessor.get("unknown_effect") is not False
            or predecessor.get("scope") != "ACTUAL_ANDROID_COMPACT_1M_CODEGEN_CLOSURE_ONLY"
            or base.canonical(predecessor.get("source_identity_before")) != base.canonical(expected)
            or base.canonical(predecessor.get("source_identity_after")) != base.canonical(expected)
            or predecessor.get("serial") != args.serial
            or predecessor.get("two_generation_restoration") is not True
            or predecessor.get("changed_codegen_program_semantics_preserved") is not True):
        raise ValueError("complete source-matching physical codegen predecessor required")
    manifest = predecessor.get("source_manifest")
    if (type(manifest) is not dict or set(manifest) != base.SOURCE_FILES | EXTRA_SOURCES
            or any(not base.admit_pin(value) for value in manifest.values())
            or base.canonical(predecessor.get("profile")) != base.canonical(base.EXPECTED_PROFILE)
            or base.canonical(predecessor.get("execution_profile")) != base.canonical(base.EXPECTED_EXECUTION_PROFILE)):
        raise ValueError("codegen source domain differs")
    sources = {name: base.read_bounded(args.source / name, base.SOURCE_BYTES) for name in sorted(manifest)}
    if any(base.pin(raw) != manifest[name] for name, raw in sources.items()):
        raise ValueError("codegen source bytes changed")
    images = [base.read_bounded(args.codegen_report.parent / "artifacts" / name, base.IMAGE_BYTES)
              for name in IMAGE_NAMES]
    if any(base.pin(raw) != predecessor["retained_target_files"][name] for name, raw in zip(IMAGE_NAMES, images)):
        raise ValueError("actual target-generated test program changed")
    original_wrapper, changed_wrapper = wrapper(images[0], 64), wrapper(images[1], 80)
    comparison = bytearray(images[0])
    struct.pack_into("<I", comparison, 8, 0xD10143FF)
    if bytes(comparison) != images[1] or len(original_wrapper) != len(changed_wrapper):
        raise ValueError("codegen witness changed more than its explicit wrapper reservation")
    inputs = {Path(__file__).resolve(): base.read_bounded(Path(__file__), base.SOURCE_BYTES),
              args.caller: base.read_bounded(args.caller, base.SOURCE_BYTES),
              args.clang: base.read_bounded(args.clang, 64 << 20),
              args.llvm_mc: base.read_bounded(args.llvm_mc, 64 << 20),
              args.source / "tools/qualify_hia_aarch64_literal_decode.py": base.read_bounded(args.source / "tools/qualify_hia_aarch64_literal_decode.py", base.SOURCE_BYTES),
              args.source / "tests/hia_aarch64_codegen_abi_caller.S": base.read_bounded(args.source / "tests/hia_aarch64_codegen_abi_caller.S", base.SOURCE_BYTES)}
    template = inputs[args.caller]
    if (template != inputs[args.source / "tests/hia_aarch64_codegen_abi_caller.S"]
            or sha256(inputs[args.clang]).hexdigest() != args.clang_sha256
            or sha256(inputs[args.llvm_mc]).hexdigest() != args.llvm_mc_sha256):
        raise ValueError("exact source-committed caller and explicitly pinned independent tools required")
    for name in IMAGE_NAMES:
        if template.count(('"' + name + '"').encode()) != 1:
            raise ValueError("ABI caller input domain differs")
    oracle = o.output / "oracle"
    oracle.mkdir(mode=0o700)
    oracle_files = {}
    for name, raw in zip(IMAGE_NAMES, images):
        base.emit(oracle / name, raw)
        oracle_files[oracle / name] = raw
        absolute = str(oracle / name)
        if any(c in absolute for c in '\\"\r\n'):
            raise ValueError("oracle input path cannot be represented as an incbin literal")
        template = template.replace(('"' + name + '"').encode(), ('"' + absolute + '"').encode())
    o.report.update(source_identity_before=before, source_manifest=manifest,
                    predecessor_report=base.pin(predecessor_raw), serial=args.serial,
                    independent_oracle_inputs={str(path): base.pin(raw) for path, raw in inputs.items()},
                    actual_target_images={name: base.pin(raw) for name, raw in zip(IMAGE_NAMES, images)},
                    actual_wrappers={"original": {**base.pin(original_wrapper), "bytes_hex": original_wrapper.hex()},
                                     "changed": {**base.pin(changed_wrapper), "bytes_hex": changed_wrapper.hex()}},
                    wrapper_restore="mov sp,x29; ldp x29,x30,[sp],#16; ret",
                    host_assembler_used_only_for_independent_caller=True,
                    HIA_images_modified_by_oracle=False, host_linker_used=False,
                    oracle_elf_packager="explicit standard-library test-only ELF envelope",
                    execution_profile=base.EXPECTED_EXECUTION_PROFILE,
                    adb={"path": o.adb, **base.pin(o.adb_before)}, oracle_cases=[])
    o.command("independent-clang-version", [str(args.clang), "--version"])
    for mode in range(3):
        assembly = oracle / ("abi" + str(mode) + ".S")
        assembly_bytes = ("#define ABI_MODE " + str(mode) + "\n").encode() + template
        base.emit(assembly, assembly_bytes)
        oracle_files[assembly] = assembly_bytes
        obj = oracle / ("abi" + str(mode) + ".o")
        o.command("assemble-independent-caller-" + str(mode),
                  [str(args.clang), "-target", "aarch64-linux-gnu", "-c", "-x", "assembler-with-cpp", str(assembly), "-o", str(obj)])
        object_bytes = base.read_bounded(obj, base.IMAGE_BYTES)
        oracle_files[obj] = object_bytes
        text, symbols = object_text(object_bytes, images)
        text_path = oracle / ("abi" + str(mode) + ".text.bin")
        base.emit(text_path, text)
        oracle_files[text_path] = text
        literal_output = oracle / ("literal-" + str(mode))
        o.command("independent-complete-literal-decode-" + str(mode),
            [sys.executable, "-I", "-S", "-B",
             str(args.source / "tools/qualify_hia_aarch64_literal_decode.py"),
             "--image", str(text_path), "--image-sha256", sha256(text).hexdigest(),
             "--llvm-mc", str(args.llvm_mc), "--llvm-mc-sha256", args.llvm_mc_sha256,
             "--output", str(literal_output)])
        literal_raw = base.read_bounded(literal_output / "REPORT.json", base.METADATA_BYTES)
        literal = json.loads(literal_raw)
        if (literal.get("passed") is not True or literal.get("image") != base.pin(text)
                or literal.get("decoder") != base.pin(inputs[args.llvm_mc])
                or literal.get("controller") != base.pin(inputs[args.source / "tools/qualify_hia_aarch64_literal_decode.py"])
                or literal.get("instruction_count") != len(text) // 4
                or literal.get("every_encoding_matches_original_bytes") is not True
                or literal.get("no_opaque_data_directives") is not True
                or literal.get("complete_inputs_unchanged") is not True):
            raise ValueError("complete native caller and embedded HIA instructions failed independent decoding")
        for path in literal_output.iterdir():
            oracle_files[path] = base.read_bounded(path, base.METADATA_BYTES)
        executable = oracle_elf(text)
        base.emit(oracle / ("abi" + str(mode) + ".elf"), executable)
        oracle_files[oracle / ("abi" + str(mode) + ".elf")] = executable
        o.report["oracle_cases"].append({"mode": mode, "assembly": base.pin(assembly_bytes),
                                         "object": base.pin(object_bytes), "text": base.pin(text),
                                         "symbols": symbols, "literal_decode_report": base.pin(literal_raw),
                                         "complete_decoded_instructions": len(text) // 4,
                                         "executable": base.pin(executable)})
    devices = o.command("physical-usb-inventory", [o.adb, "devices", "-l"]).decode()
    matches = [line.split() for line in devices.splitlines() if line.split() and line.split()[0] == args.serial]
    if len(matches) != 1 or matches[0][1] != "device" or not any(x.startswith("usb:") for x in matches[0][2:]):
        raise ValueError("explicit physical USB target required")
    qemu = o.shell("no-emulator", ["getprop", "ro.kernel.qemu"]).strip()
    device = o.identity("before")
    if (args.serial.startswith("emulator-") or qemu not in {b"", b"0"}
            or device != predecessor["device_after"]):
        raise ValueError("current physical target differs")
    o.report.update(device_before=device, physical_usb_device_record=matches[0], android_emulator_property=qemu.decode(),
                    target_private_directory=o.device)
    o.shell("actual-shell-status-control", ["/system/bin/false"], expected=1)
    o.shell("create-owned-directory", ["mkdir", "-m", "700", o.device])
    o.device_created = True
    o.push("OWNER", o.nonce)
    o.push("empty.input", b"")
    for mode, status in ((0, 0), (1, 10), (2, 12)):
        name = "abi" + str(mode) + ".elf"
        o.push(name, base.read_bounded(oracle / name, base.IMAGE_BYTES), executable=True)
        result = o.run("actual-abi-caller-" + str(mode), name, "empty.input", output_name=name + ".output", expected=status)
        o.report["native_invocations"][-1].update(
            host_codegen_used=True, host_codegen_scope="independent test caller assembly only",
            target_HIA_images_modified_by_host=False)
        if mode == 0 and result != b"A64ABI1\n" + struct.pack("<Q", 2048):
            raise ValueError("native caller did not complete all 2048 checked calls")
    after_device = o.identity("after")
    if after_device != device:
        raise ValueError("physical target identity changed")
    for name in sorted(o.files):
        o.check_remote(name, base.read_bounded(o.output / "artifacts" / name, base.IMAGE_BYTES))
    if (source_identity(args.source) != expected
            or base.read_bounded(args.codegen_report, base.METADATA_BYTES) != predecessor_raw
            or base.read_bounded(Path(o.adb), base.METADATA_BYTES) != o.adb_before
            or any(base.read_bounded(args.source / name, base.SOURCE_BYTES) != raw for name, raw in sources.items())
            or any(base.read_bounded(path, 64 << 20) != raw for path, raw in inputs.items())
            or any(base.read_bounded(path, base.METADATA_BYTES) != raw for path, raw in oracle_files.items())
            or any(base.read_bounded(args.codegen_report.parent / "artifacts" / name, base.IMAGE_BYTES) != raw
                   for name, raw in zip(IMAGE_NAMES, images))):
        raise ValueError("complete source/predecessor/oracle input relation changed")
    o.check_remote("OWNER", o.nonce)
    o.shell("remove-owned-directory", ["rm", "-r", o.device])
    o.shell("removed-directory-control", ["test", "-e", o.device], expected=1)
    o.report.update(passed=True, source_identity_after=expected, device_after=after_device,
                    retained_target_files=o.files, target_private_directory_removed=True,
                    full_before_after_input_equality=True, successful_calls_per_actual_image=1024,
                    successful_checked_calls_in_one_native_process=2048, native_negative_controls=2,
                    checked_state=["exact SP", "16-byte SP alignment", "x18 unchanged", "x19-x29", "d8-d15",
                                   "return value", "actual output bytes", "output trailing canary"],
                    emulator_used=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--codegen-report", type=Path, required=True)
    parser.add_argument("--codegen-report-sha256", required=True)
    parser.add_argument("--caller", type=Path, default=Path(__file__).resolve().parents[1] / "tests/hia_aarch64_codegen_abi_caller.S")
    parser.add_argument("--clang", type=Path, required=True)
    parser.add_argument("--clang-sha256", required=True)
    parser.add_argument("--llvm-mc", type=Path, required=True)
    parser.add_argument("--llvm-mc-sha256", required=True)
    parser.add_argument("--adb", type=Path, required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for name in ("source", "codegen_report", "caller", "clang", "llvm_mc"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    if (not re.fullmatch("[0-9a-f]{40}", args.source_commit) or not re.fullmatch("[0-9a-f]{40}", args.source_tree)
            or not re.fullmatch("[0-9a-f]{64}", args.codegen_report_sha256)
            or not re.fullmatch("[0-9a-f]{64}", args.clang_sha256)
            or not re.fullmatch("[0-9a-f]{64}", args.llvm_mc_sha256)
            or not re.fullmatch("[A-Za-z0-9_.:-]{1,96}", args.serial)):
        parser.error("complete source/report pins and explicit device serial required")
    if source_identity(args.source) != {"commit": args.source_commit, "tree": args.source_tree, "worktree_clean": True}:
        raise ValueError("source identity failed before loading its standard-library observer")
    sys.path.insert(0, str(args.source))
    from tools import qualify_hia_aarch64_android_compact as base
    report = {"schema": "hepta.hia.aarch64-compact-codegen-abi-oracle.v1", "passed": False,
              "scope": "INDEPENDENT_PHYSICAL_COMPACT_ABI_AND_LITERAL_DECODE_ONLY", "automatic_retries": 0, "unknown_effect": False,
              "commands": [], "native_invocations": [], "started_unix_ns": time.time_ns(),
              "full_cold_qualified": False, "installed_service_qualified": False, "MCP_qualified": False}
    observer = base.Observer(args, report)
    try:
        qualify(observer, args, base)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), retained_target_files=observer.files,
                      private_directory_retained_after_failure=observer.device_created)
    report.update(elapsed_seconds=time.monotonic() - observer.started, completed_unix_ns=time.time_ns())
    base.emit(observer.output / "REPORT.json", base.canonical(report))
    print(json.dumps({key: report[key] for key in ("passed", "scope", "elapsed_seconds", "error") if key in report}), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
