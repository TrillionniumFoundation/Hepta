#!/usr/bin/env python3
"""Finite Win64 scalar observations, with separate Linux and Windows modes.

Production emission is always direct Python-to-machine-bytes. The external C
compiler, assembler and linker below build only the independent test observer.
Linux ms_abi observations do not qualify Windows loading or unwinding. The
Windows mode requires real Windows x64, MSVC and the operating system unwinder.
Neither mode grants a capability or establishes backend refinement/selfhosting.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
MODES = ("linux-ms-abi-observer", "windows-x64-native")
WHOLE_SECONDS = 90


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_WINDOWS_SCALAR_QUALIFICATION: " + message)


def fixtures():
    """Keep all original 868 cases and add every unsigned width/arity/frame edge."""
    from tools.qualify_hia_macos_arm64_scalar import fixtures as portable, _document, _operation
    result = portable()
    for typ in ("u8", "u32", "u64"):
        mask = (1 << int(typ[1:])) - 1
        for count in range(7):
            name = "hia_windows_" + typ + "_p" + str(count)
            operations = [_operation("factor", typ, "const", value=17)]
            previous = "p0" if count else "factor"
            for index in range(1, count):
                product, total = "m" + str(index), "a" + str(index)
                operations += [_operation(product, typ, "int.mul.wrap", (previous, "factor")),
                               _operation(total, typ, "int.add.wrap", (product, "p" + str(index)))]
                previous = total
            arguments = [[]] if not count else [[0] * count, [1] * count, [mask] * count,
                list(range(1, count + 1))] + [[mask if i == j else 0 for i in range(count)]
                                            for j in range(count)]
            cases = []
            for row in arguments:
                expected = row[0] if count else 17
                for value in row[1:]:
                    expected = (17 * expected + value) & mask
                cases.append({"arguments": row, "expected": expected})
            result.append({"name": name, "type": typ, "cases": cases,
                           "document": _document(name, typ, count, operations, previous)})
        name = "hia_windows_" + typ + "_maximum_frame"
        operations = [_operation("v0", typ, "const", value=mask)]
        for index in range(1, 64):
            opcode = ("int.add.wrap", "int.sub.wrap", "int.mul.wrap")[(index - 1) % 3]
            operations.append(_operation("v" + str(index), typ, opcode,
                              ("v" + str(index - 1), "p" + str((index - 1) % 6))))
        cases = []
        for row in ([0] * 6, [1, 2, 3, 4, 5, 6], [mask] * 6):
            expected = mask
            for index in range(1, 64):
                argument = row[(index - 1) % 6]
                expected = ((expected + argument, expected - argument, expected * argument)
                            [(index - 1) % 3]) & mask
            cases.append({"arguments": row, "expected": expected})
        result.append({"name": name, "type": typ, "cases": cases,
                       "document": _document(name, typ, 6, operations, "v63")})
    mixed = ("u8", "u32", "u64", "u8", "u32", "u64")
    arguments = [[0] * 6, [(1 << int(typ[1:])) - 1 for typ in mixed],
                 [17, 0x89abcdef, 0xfedcba9876543210, 128, 0x76543210, 0x123456789abcdef]]
    for returned in (0, 4, 5):
        typ = mixed[returned]
        name = "hia_windows_mixed_return_" + str(returned)
        document = _document(name, typ, 6, [], "p" + str(returned))
        parameters = [{"name": "p" + str(i), "type": value} for i, value in enumerate(mixed)]
        document["functions"][0]["params"] = parameters
        document["functions"][0]["blocks"][0]["params"] = [dict(value) for value in parameters]
        result.append({"name": name, "type": typ, "document": document,
                       "cases": [{"arguments": row, "expected": row[returned]} for row in arguments]})
    return result


def coff_sections(data):
    """Independent finite-record inspection for qualification, not a proof API."""
    require(type(data) is bytes and 140 <= len(data) <= 65536, "bounded immutable COFF")
    machine, count, stamp, symbols, symbol_count, optional, flags = struct.unpack_from("<HHIIIHH", data)
    require((machine, count, stamp, symbol_count, optional, flags) == (0x8664, 3, 0, 7, 0, 0),
            "exact scalar COFF header")
    require(140 <= symbols and symbols + 7 * 18 + 4 <= len(data), "complete symbol table")
    strings = symbols + 7 * 18
    require(strings + struct.unpack_from("<I", data, strings)[0] == len(data), "exact string-table extent")
    result = {}
    extents = [(0, 140), (symbols, len(data))]
    for index, expected in enumerate((b".text", b".xdata", b".pdata")):
        name, virtual, address, length, pointer, reloc, line, nreloc, nline, characteristics = \
            struct.unpack_from("<8sIIIIIIHHI", data, 20 + 40 * index)
        require(name.rstrip(b"\0") == expected and virtual == address == line == nline == 0,
                "exact scalar section identity")
        require(characteristics == (0x60500020 if index == 0 else 0x40300040),
                "read-only sections with text-only execution")
        require(140 <= pointer and 0 < length <= 32768 and pointer + length <= symbols,
                "bounded nonempty section payload")
        require(pointer % (16 if index == 0 else 4) == 0, "section file alignment")
        require((nreloc, reloc) == (0, 0) if index < 2 else nreloc == 3 and reloc > 0,
                "only pdata carries its three relocations")
        extents.append((pointer, pointer + length))
        result[expected.decode()] = data[pointer:pointer + length]
        if index == 2:
            require(reloc + 30 <= symbols, "complete pdata relocation table")
            require([struct.unpack_from("<IIH", data, reloc + i * 10) for i in range(3)]
                    == [(0, 0, 3), (4, 0, 3), (8, 2, 3)], "exact pdata RVA relocations")
            extents.append((reloc, reloc + 30))
        # Section symbols, including auxiliary length/relocation records, must
        # bind the section that the pdata relocations actually reference.
        symbol = struct.unpack_from("<8sIhHBB", data, symbols + 36 * index)
        require(symbol == (name, 0, index + 1, 0, 3, 1), "exact static section symbol")
        auxiliary = struct.unpack_from("<IHHIhBBH", data, symbols + 36 * index + 18)
        require(auxiliary == (length, nreloc, 0, 0, 0, 0, 0, 0), "exact section auxiliary record")
    extents.sort()
    require(all(left[1] <= right[0] for left, right in zip(extents, extents[1:])),
            "nonoverlapping object records")
    require(all(not any(data[left[1]:right[0]]) for left, right in zip(extents, extents[1:])),
            "only zero alignment padding outside records")
    require(result[".pdata"] == struct.pack("<III", 0, len(result[".text"]), 0),
            "complete function extent and unwind RVA addends")
    require(len(result[".xdata"]) == 8, "one bounded unwind record")
    unwind, text = result[".xdata"], result[".text"]
    require(unwind[:2] == b"\x01\x07" and unwind[3:5] == b"\0\x07",
            "version-one handler-free seven-byte allocation prolog")
    if unwind[2] == 1:
        require(unwind[5] & 15 == 2 and unwind[6:] == b"\0\0", "small allocation unwind code")
        frame = ((unwind[5] >> 4) + 1) * 8
    else:
        require(unwind[2] == 2 and unwind[5] == 1, "large allocation unwind code")
        frame = struct.unpack_from("<H", unwind, 6)[0] * 8
        require(frame > 128, "shortest unwind allocation encoding")
    require(8 <= frame <= 568 and frame % 16 == 8, "finite 16-byte-aligned body stack")
    immediate = struct.pack("<I", frame)
    require(text.startswith(b"\x48\x81\xec" + immediate)
            and text.endswith(b"\x48\x81\xc4" + immediate + b"\xc3"),
            "unwind allocation matches actual instruction bytes")
    return result


def _array(data):
    return ",".join(str(value) for value in data)


def observer_header(rows, images, *, windows):
    lines = []
    for index, (row, image) in enumerate(zip(rows, images)):
        name = row["name"]
        if windows:
            lines.append("extern uint64_t " + name + "(void);")
        lines += ["static const unsigned char text_" + str(index) + "[]={" + _array(image.text_bytes) + "};",
                  "static const unsigned char unwind_" + str(index) + "[]={" + _array(image.unwind_bytes) + "};"]
        cases = []
        widths = [int(parameter["type"][1:]) for parameter in row["document"]["functions"][0]["params"]]
        for case in row["cases"]:
            variants = [case["arguments"]]
            if any(width < 64 for width in widths):
                variants.append([value | (0xa5b6c7d8e9f00123 & ~((1 << width) - 1))
                                 for value, width in zip(case["arguments"], widths)])
            for arguments in variants:
                args = arguments + [0] * (6 - len(arguments))
                cases.append("{{" + ",".join("UINT64_C(" + str(x) + ")" for x in args)
                             + "},UINT64_C(" + str(case["expected"]) + ")}")
        lines.append("static const struct Case cases_" + str(index) + "[]={" + ",".join(cases) + "};")
    lines.append("static struct Fixture fixtures[]={")
    for index, (row, image) in enumerate(zip(rows, images)):
        i = str(index)
        entry = "(void*)&" + row["name"] if windows else "NULL"
        lines.append('{"' + row["name"] + '",text_' + i + ',sizeof(text_' + i + '),unwind_' + i
                     + ',' + str(image.frame_bytes) + ',' + entry + ',cases_' + i + ',sizeof(cases_' + i
                     + ')/sizeof(cases_' + i + '[0])},')
    lines.append("};")
    return "\n".join(lines) + "\n"


def run_observer(output, mode):
    from hepta.hia_program import verify_program
    from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object
    require(mode in MODES, "explicit observation mode")
    windows = mode == "windows-x64-native"
    require(platform.machine().lower() in ("amd64", "x86_64"), "actual x64 host required")
    require(platform.system() == ("Windows" if windows else "Linux"), "actual requested host required")
    start = time.monotonic()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    rows = fixtures()
    images = [emit_windows_x64_scalar_object(verify_program(row["document"])) for row in rows]
    for row, image in zip(rows, images):
        sections = coff_sections(image.object_bytes)
        require(sections[".text"] == image.text_bytes and sections[".xdata"] == image.unwind_bytes,
                "independent COFF section bytes differ")
        (output / (row["name"] + ".obj")).write_bytes(image.object_bytes)
    (output / "fixtures.h").write_text(observer_header(rows, images, windows=windows), encoding="ascii")
    shutil.copyfile(ROOT / "tools/hia_windows_x64_observer.c", output / "observer.c")
    assembly = "hia_windows_x64_observer." + ("asm" if windows else "S")
    shutil.copyfile(ROOT / "tools" / assembly, output / assembly)

    def run(argv, name):
        remaining = WHOLE_SECONDS - (time.monotonic() - start)
        require(remaining > 0, "original 90-second whole observation budget exceeded")
        completed = subprocess.run(argv, cwd=output, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   timeout=remaining, check=False)
        (output / (name + ".log")).write_bytes(completed.stdout)
        require(completed.returncode == 0, name + " failed; original log retained")
        return completed.stdout

    executable = output / ("observer.exe" if windows else "observer")
    if windows:
        require(shutil.which("cl") and shutil.which("ml64"), "MSVC x64 developer environment required")
        run(["ml64", "/nologo", "/c", "/Foobserver-asm.obj", assembly], "assemble-observer")
        run(["cl", "/nologo", "/W4", "/O2", "/Feobserver.exe", "observer.c", "observer-asm.obj"]
            + [row["name"] + ".obj" for row in rows]
            + ["/link", "/DYNAMICBASE", "/NXCOMPAT", "/INCREMENTAL:NO"], "link-observer")
    else:
        require(shutil.which("gcc") is not None, "GCC test observer required")
        run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-o", str(executable),
             "observer.c", assembly], "compile-observer")
    observation = json.loads(run([str(executable)], "execute-observer"))
    expected_cases = sum(len(row["cases"]) * (2 if any(parameter["type"] != "u64" for parameter
                            in row["document"]["functions"][0]["params"]) else 1) for row in rows)
    require(observation == {"functions": len(rows), "cases": expected_cases,
            "abi_observations": expected_cases, "compiler_abi_calls": expected_cases,
            "unwind_observations": 4 * len(rows) if windows else 0,
            "loaded_bytes_match": True, "code_pages_read_execute": True,
            "loaded_text_observations_before": len(rows), "loaded_text_observations_after": len(rows),
            "windows_whole_span_rx_before": len(rows) if windows else 0,
            "windows_whole_span_rx_after": len(rows) if windows else 0,
            "observer_negative_controls": 18}, "exact native observer result required")
    elapsed = time.monotonic() - start
    require(elapsed <= WHOLE_SECONDS, "original 90-second whole observation budget exceeded")
    result = {"schema": "hepta.hia.windows-x64-scalar-observation.v1", "mode": mode,
              "ok": True, "observation": observation, "whole_seconds": elapsed,
              "whole_budget_seconds": WHOLE_SECONDS, "host_system": platform.system(),
              "host_machine": platform.machine(), "observer_image_sha256": sha256(executable.read_bytes()).hexdigest(),
              "subjects": [{"name": row["name"], "core_sha256": image.core_sha256,
                  "input_sha256": image.input_sha256, "object_sha256": image.sha256,
                  "text_sha256": sha256(image.text_bytes).hexdigest(), "frame_bytes": image.frame_bytes,
                  "translation_validation": asdict(image.verification),
                  "source_snapshot_sha256": image.source_snapshot_sha256} for row, image in zip(rows, images)],
              "windows_native_observed": windows, "backend_refinement_proved": False,
              "self_hosted": False, "whole_native_delivery_qualified": False,
              "loaded_python_correspondence_proved": False}
    (output / "observation.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    require(re.fullmatch("[0-9a-f]{40}", args.expected_commit) is not None, "exact source commit")
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(ROOT), *arguments], timeout=15).decode().strip()
    require(git("rev-parse", "HEAD") == args.expected_commit, "source commit differs")
    require(not git("status", "--porcelain", "--untracked-files=all"), "complete clean source checkout required")
    tree = git("rev-parse", "HEAD^{tree}")
    result = run_observer(args.output, args.mode)
    require(git("rev-parse", "HEAD") == args.expected_commit
            and not git("status", "--porcelain", "--untracked-files=all"), "source checkout changed")
    result.update(source_commit=args.expected_commit, source_tree=tree)
    Path(args.output, "observation.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf8")
    print(json.dumps({key: result[key] for key in ("ok", "mode", "source_commit", "observation",
                                                 "windows_native_observed", "whole_seconds")}))


if __name__ == "__main__":
    main()
