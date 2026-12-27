"""Local Linux x86-64 differential check over the frozen eleven scalar fixtures.

Only the pinned host tools below run. Generated target objects and linked images
are data for LLVM inspection, never loaded as libraries or invoked by the host.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as c
from hashlib import sha256
import os
from pathlib import Path
import platform
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.clang_capture import run_bounded
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_object_validation import (
    validate_arm64_scalar_object, validate_ios_arm64_scalar_object,
)
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object
from hepta.hia_program import verify_program
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

PINS = {
    "libLLVM.so.19.1": "3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a",
    "rust-lld": "5b224e53ad32986a5bf2e349addbe00c5ef37814a6a5584a9f2e3d03bb524306",
    "libLLVM.so.20.1-rust-1.90.0-stable": "8b5a80181103c555aa4572cfad086681aa0e87a345e95683d299523442e8ca27",
}
FIXTURES_SHA256 = "9cca1605ed9c07791ce020604e855a025326c76a9b7318fba75d6119d4e2f2e6"
TARGETS = {
    "arm64-apple-ios16": (emit_ios_arm64_scalar_object, "ios", 16, 2),
    "arm64-apple-macos13": (emit_macos_arm64_scalar_object, "macos", 13, 1),
    "aarch64-linux-android": (emit_android_arm64_scalar_object, "android", 0, 0),
}
MASK = (1 << 64) - 1


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stage_tools(directory, llvm, lld):
    """Use private copies and fixed pins, including the Rust LLVM dependency."""
    llvm, lld = llvm.resolve(strict=True), lld.resolve(strict=True)
    require(len(lld.parents) >= 4, "expected rust-lld in the Rust toolchain layout")
    names = tuple(PINS)
    for name, source in zip(names, (llvm, lld, lld.parents[3] / names[2])):
        require(source.is_file() and 0 < source.stat().st_size <= 256 << 20,
                "expected a bounded regular host tool for " + name)
        digest = sha256()
        with source.open("rb") as original, (directory / name).open("xb") as copy:
            for block in iter(lambda: original.read(1 << 20), b""):
                copy.write(block)
                digest.update(block)
        require(digest.hexdigest() == PINS[name], "unrecognized host tool bytes for " + name)
    (directory / "rust-lld").chmod(0o500)


class Decoder:
    """LLVM 19 C object and disassembly APIs for locally generated inputs."""

    def __init__(self, directory):
        lib = c.CDLL(str(directory / "libLLVM.so.19.1"))
        ptr, string, integer, size = c.c_void_p, c.c_char_p, c.c_int, c.c_uint64

        def declare(name, result, *args):
            fn = getattr(lib, "LLVM" + name)
            fn.restype, fn.argtypes = result, list(args)
            setattr(self, name, fn)

        for part in ("TargetInfo", "Target", "TargetMC", "AsmPrinter", "Disassembler"):
            declare("InitializeAArch64" + part, None)
            getattr(self, "InitializeAArch64" + part)()
        declare("CreateDisasm", ptr, string, ptr, integer, ptr, ptr)
        declare("DisasmInstruction", c.c_size_t, ptr, ptr, size, size, ptr, c.c_size_t)
        declare("DisasmDispose", None, ptr)
        declare("CreateMemoryBufferWithMemoryRangeCopy", ptr, string, c.c_size_t, string)
        declare("DisposeMemoryBuffer", None, ptr)
        declare("CreateBinary", ptr, ptr, ptr, c.POINTER(string))
        declare("DisposeBinary", None, ptr)
        declare("GetSectionContents", ptr, ptr)
        declare("GetSectionSize", size, ptr)
        declare("GetSectionContainsSymbol", integer, ptr, ptr)
        for kind in ("Section", "Symbol"):
            declare("ObjectFileCopy" + kind + "Iterator", ptr, ptr)
            declare("ObjectFileIs" + kind + "IteratorAtEnd", integer, ptr, ptr)
            declare("MoveToNext" + kind, None, ptr)
            declare("Dispose" + kind + "Iterator", None, ptr)
            declare("Get" + kind + "Name", string, ptr)
            declare("Get" + kind + "Address", size, ptr)

    def inspect(self, image, target, name):
        apple = target.startswith("arm64-apple")
        symbol = (("_" if apple else "") + name).encode()
        with ExitStack() as stack:
            def own(pointer, release):
                require(pointer, "LLVM could not open the generated image or iterator")
                stack.callback(release, pointer)
                return pointer
            buf = own(self.CreateMemoryBufferWithMemoryRangeCopy(image, len(image), b"fixture"),
                      self.DisposeMemoryBuffer)
            error = c.c_char_p()
            binary = own(self.CreateBinary(buf, None, c.byref(error)), self.DisposeBinary)
            decoder = own(self.CreateDisasm(target.encode(), None, 0, None, None), self.DisasmDispose)
            sec = own(self.ObjectFileCopySectionIterator(binary), self.DisposeSectionIterator)
            sections = []
            while not self.ObjectFileIsSectionIteratorAtEnd(binary, sec):
                if self.GetSectionName(sec) == (b"__text" if apple else b".text"):
                    size, address = self.GetSectionSize(sec), self.GetSectionAddress(sec)
                    require(0 < size <= 4096 and size % 4 == 0, "unexpected A64 section extent")
                    sym = own(self.ObjectFileCopySymbolIterator(binary), self.DisposeSymbolIterator)
                    found = []
                    while not self.ObjectFileIsSymbolIteratorAtEnd(binary, sym):
                        if self.GetSymbolName(sym) == symbol:
                            require(self.GetSectionContainsSymbol(sec, sym), "symbol outside code")
                            found.append(self.GetSymbolAddress(sym))
                        self.MoveToNextSymbol(sym)
                    require(found == [address], "expected one fixture symbol at the start of the section")
                    pointer = self.GetSectionContents(sec)
                    require(pointer, "missing text bytes")
                    lines = []
                    for offset in range(0, size, 4):
                        line = c.create_string_buffer(256)
                        count = self.DisasmInstruction(decoder, pointer + offset, 4,
                                                       address + offset, line, len(line))
                        require(count == 4, "incomplete A64 decode")
                        lines.append(" ".join(line.value.decode("ascii").split()))
                    sections.append((c.string_at(pointer, size), lines))
                self.MoveToNextSection(sec)
            require(len(sections) == 1, "expected exactly one text section")
            return sections[0]


def interpret(lines, arguments, bits, fill):
    """Concrete interpretation of this fixture vocabulary from LLVM spelling."""
    require(lines[:2] == ["stp x29, x30, [sp, #-16]!", "mov x29, sp"]
            and lines[2].startswith("sub sp, sp, #")
            and lines[-3:] == ["mov sp, x29", "ldp x29, x30, [sp], #16", "ret"],
            "unexpected frame or return")
    frame = int(lines[2].split("#")[1])
    require(0 < frame <= 560 and frame % 16 == 0, "unexpected frame size")
    high = (MASK ^ ((1 << bits) - 1)) if fill else 0
    regs = {"x" + str(i): v | high for i, v in enumerate(arguments)}
    regs["x29"] = 0x100000 - 16
    memory = {}

    def value(item):
        return int(item[1:], 0) if item.startswith("#") else regs[item]

    for line in lines[3:-3]:
        op, rest = line.split(" ", 1)
        dest, src, *extra = rest.split(", ")
        require(dest in ("x0", "x9", "x10", "x16"), "unexpected register in " + line)
        if op in ("str", "ldr"):
            require(src == "[x16]" and not extra, "unexpected memory operand")
            addr = regs["x16"]
            require(regs["x29"] - frame <= addr <= regs["x29"] - 8 and addr % 8 == 0,
                    "access outside the frame")
            if op == "str":
                memory[addr] = regs[dest]
            else:
                regs[dest] = memory[addr]
            continue
        a = value(src)
        if op == "mov" and not extra:
            result = a
        elif op == "movk" and len(extra) == 1 and extra[0].startswith("lsl #"):
            shift = int(extra[0][5:])
            result = (regs[dest] & ~(65535 << shift)) | (a << shift)
        else:
            require(len(extra) == 1, "unexpected operands in " + line)
            b = value(extra[0])
            if op in ("sub", "subs"):
                result = a - b
            elif op == "adds":
                result = a + b
            elif op == "mul":
                result = a * b
            elif op == "lsl":
                result = a << b
            elif op == "lsr":
                result = a >> b
            else:
                raise ValueError("unexpected instruction " + line)
        regs[dest] = result & MASK
    return regs["x0"]


def link(directory, target, source, output, *, mismatch=False):
    _, system, minimum, platform_id = TARGETS[target]
    if platform_id:
        version = str(minimum) + ".0"
        args = ["-flavor", "darwin", "-dylib", "-arch", "arm64", "-platform_version",
                system, version, version, "-no_adhoc_codesign", "-no_uuid", "-fatal_warnings",
                "-install_name", "@rpath/libhia.dylib"]
    else:
        args = ["-flavor", "gnu", "-m", "aarch64linux", "-shared", "-z", "noexecstack",
                "-soname", "libhia.so"]
    result = run_bounded([str(directory / "rust-lld"), *args, "-o", output.name, source.name],
                         cwd=output.parent, timeout=15, stdout_limit=65536, stderr_limit=65536,
                         env={"LD_LIBRARY_PATH": str(directory), "LC_ALL": "C"})
    if mismatch:
        require(result.returncode > 0 and "has platform" in result.stderr and not output.exists(),
                "wrong-platform object did not receive the expected refusal")
        return
    require(result.returncode == 0 and not result.stderr, "link failed: " + result.stderr)
    image = output.read_bytes()
    if platform_id:
        header = struct.unpack_from("<8I", image)
        require(header[:4] == (0xfeedfacf, 0x0100000c, 0, 6), "expected ARM64 MH_DYLIB")
        cursor, versions = 32, []
        for _ in range(header[4]):
            tag, size = struct.unpack_from("<II", image, cursor)
            if tag == 0x32:
                versions.append(struct.unpack_from("<II", image, cursor + 8))
            require(tag not in (0x1b, 0x1d), "unexpected Apple UUID or code signature")
            cursor += size
        require(versions == [(platform_id, minimum << 16)], "linked Apple target differs")
    else:
        require(image[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<2H", image, 16) == (3, 183),
                "expected AArch64 ET_DYN")
    return image


def check(directory, output):
    workload = fixtures()
    require(sha256(canonical(workload)).hexdigest() == FIXTURES_SHA256, "fixture digest changed")
    decoder = Decoder(directory)
    rows, first, snapshots = [], {}, set()
    for fixture in workload:
        name = fixture["name"]
        core = canonical(fixture["document"])
        checked = verify_program(core)
        (output / (name + ".core.hepta")).write_bytes(core)
        texts = set()
        for target, (emit, system, _, apple) in TARGETS.items():
            prefix = output / (system + "-" + name)
            source = prefix.with_suffix(".o")
            first.setdefault(system, source)
            emitted = emit(checked)
            snapshots.add(emitted.source_snapshot_sha256)
            obj = emitted.object_bytes
            source.write_bytes(obj)
            proof = (validate_ios_arm64_scalar_object(core, obj) if system == "ios"
                     else validate_arm64_scalar_object(core, obj, target=target))
            prefix.with_suffix(".validation.json").write_bytes(canonical(proof))
            require(proof["ok"] and proof["status"] == "smt_validated_not_executed"
                    and proof["target"] == target and proof["object_sha256"] == sha256(obj).hexdigest()
                    and proof["input_sha256"] == sha256(core).hexdigest()
                    and [o["result"] for o in proof["obligations"]] == ["sat"] + ["unsat"] * 4,
                    "object validation failed for " + prefix.name)
            text, words = decoder.inspect(obj, target, name)
            texts.add(text)
            require(sha256(text).hexdigest() == proof["object_binding"]["text_sha256"],
                    "LLVM and the supplied-object checker selected different text")
            linked = link(directory, target, source, prefix.with_suffix(".dylib" if apple else ".so"))
            body, lines = decoder.inspect(linked, target, name)
            require(body == text and lines == words, "linked instructions changed")
            prefix.with_suffix(".s").write_text("\n".join(lines) + "\n", encoding="ascii")
            for case in fixture["cases"]:
                for fill in (False, True):
                    value = interpret(lines, case["arguments"], int(fixture["type"][1:]), fill)
                    require(value == case["expected"], "differential mismatch for " + prefix.name)
            rows.append({"target": target, "name": name, "core_sha256": proof["input_sha256"],
                         "object_sha256": proof["object_sha256"], "text_sha256": sha256(text).hexdigest(),
                         "linked_sha256": sha256(linked).hexdigest(), "instructions": len(words),
                         "cases": len(fixture["cases"])})
        require(len(texts) == 1, "different A64 texts for " + name)
    for target, other in (("arm64-apple-ios16", "macos"), ("arm64-apple-macos13", "ios")):
        link(directory, target, first[other], output / (other + "-wrong.dylib"), mismatch=True)
    require(len(snapshots) == 1, "the Python producer package changed between objects")
    counts = {"objects": len(rows), "instructions_per_stage": sum(r["instructions"] for r in rows),
              "model_comparisons": sum(r["cases"] for r in rows) * 2, "wrong_platform_refusals": 2}
    summary = {"schema": "hepta.hia.scalar-arm64-local-cross-check.v1", "status": "PASS",
               "tool_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
               "package_snapshot_sha256": snapshots.pop(),
               "tools": PINS, "fixture_sha256": FIXTURES_SHA256, "counts": counts,
               "native_target_execution": False, "device_qualification": False, "objects": rows}
    (output / "SUMMARY.json").write_bytes(canonical(summary))
    print(canonical({"status": "PASS", "output": str(output), **counts}).decode(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--llvm", type=Path, required=True, help="pinned Linux libLLVM.so.19.1")
    parser.add_argument("--lld", type=Path, required=True, help="pinned rust-lld in a Rust 1.90 toolchain")
    parser.add_argument("--output", type=Path, required=True, help="new external results directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="hia-scalar-host-", dir="/tmp") as temporary:
        directory = Path(temporary)
        try:
            require(sys.platform == "linux" and platform.machine() == "x86_64",
                    "this local tool requires Linux x86-64")
            require(not any(k.startswith("LD_") and v for k, v in os.environ.items()),
                    "run in a trusted environment without dynamic loader overrides")
            output = Path(os.path.abspath(args.output))
            require(output.parent.resolve(strict=True) == output.parent
                    and not output.is_relative_to(ROOT) and not output.is_symlink(),
                    "choose an external output path with an ordinary existing parent")
            stage_tools(directory, args.llvm, args.lld)
            output.mkdir(mode=0o700)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        check(directory, output)


if __name__ == "__main__":
    main()
