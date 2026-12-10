"""Observe actual public borrowed ABI behavior through the native coordinator.

The fixtures below are authored on the host before compilation. The pinned
native executable alone admits and compiles them. ctypes only invokes the
resulting shared libraries and observes actual caller memory.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import traceback
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_selfhost_borrowed_native import BorrowedCompileRejected, NativeBorrowedCompiler, request_bytes
from tests.test_hia_native_byte_abi import byte_program
from tests.test_hia_program import b, branch, c, f, i, m, ret
from tools.hia_selfhost_borrowed_policy import HEADER, PRIVATE_NAME


def source(document):
    fixture = deepcopy(document)
    fixture["schema"] = "hepta.hia.program.v9"
    return HEADER + render_assembly(fixture).encode().split(b"\n", 1)[1]


def many_loans(count):
    parameters = []
    ops = [c("sum0", "u32", 0)]
    for index in range(count):
        parameters += [("scalar" + str(index), "u32"), ("loan" + str(index), "mutbuf")]
        ops += [i("int.cast", ["scalar" + str(index)], [("byte" + str(index), "u8")], mode="wrap"),
                i("call", ["loan" + str(index), "byte" + str(index)], [("unused" + str(index), "u32")], function="touch"),
                i("int.add.wrap", ["sum" + str(index), "scalar" + str(index)], [("sum" + str(index + 1), "u32")])]
    touch = f("touch", [("loan", "mutbuf"), ("byte", "u8")], ["u32"], ["write", "trap"], [
        b("entry", [("loan", "mutbuf"), ("byte", "u8")], [c("zero", "usize", 0),
            i("buffer.len", ["loan"], [("size", "usize")]), i("compare.ne", ["size", "zero"], [("nonempty", "bool")]),
        ], branch("nonempty", ("store", "loan", "byte"), ("empty",))),
        b("store", [("writer", "mutbuf"), ("value", "u8")], [c("at", "usize", 0),
            i("buffer.store", ["writer", "at", "value"]), c("ok", "u32", 0)], ret("ok")),
        b("empty", [], [c("nothing", "u32", 0)], ret("nothing")),
    ])
    return m(f("many", parameters, ["u32"], ["write", "trap"], [b("entry", parameters, ops, ret("sum" + str(count)))]), touch)


def public_case(parameters, result="u32", effects=(), operations=()):
    return m(f("entry", parameters, [result], list(effects), [b("entry", parameters,
        [*operations, c("answer", result, 17)], ret("answer"))]))


def qualify(manifest, expected_sha256, output):
    if not __debug__:
        raise ValueError("borrowed qualification requires enabled assertions")
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    selected = NativeBorrowedCompiler(manifest, expected_sha256)
    report = {"schema": "hepta.hia.selfhost-borrowed-component-controls.v1", "passed": False,
        "manifest_sha256": selected.manifest_sha256, "executable_sha256": selected.executable_sha256,
        "controls": [], "compilations": [], "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False, "default_profile_changed": False}

    def save():
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def checked(label, condition):
        if not condition:
            raise AssertionError(label)
        report["controls"].append(label)

    def compile(label, payload, exports):
        # The process launcher remains necessary byte transport. These owners
        # must never contribute semantic validation, assembly or machine code.
        with patch("hepta.hia_program.verify_program", side_effect=AssertionError("host Core verifier")), \
             patch("hepta.hia_agent_assembly.assemble_program", side_effect=AssertionError("host assembler")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("host emitter")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("host compiler/linker")):
            raw = selected.compile(payload, exports)
        path = output / (label + ".so")
        with path.open("xb") as stream:
            stream.write(raw)
        report["compilations"].append({"case": label, "source_sha256": sha256(payload).hexdigest(),
            "exports": exports, "image_bytes": len(raw), "image_sha256": sha256(raw).hexdigest()})
        return ctypes.CDLL(str(path))

    def refusal(label, payload, exports, stage):
        try:
            selected.compile(payload, exports)
        except BorrowedCompileRejected as exc:
            checked(label, exc.stage == stage and exc.status == 0xffffffff)
        else:
            raise AssertionError("native accepted " + label)

    save()
    try:
        basic_source = source(byte_program())
        exports = tuple((name, 1 << 20) for name in ("copy_bytes", "echo_status", "readonly", "mixed"))
        lib = compile("basic", basic_source, exports)
        copy = lib.copy_bytes; copy.restype = ctypes.c_uint64; copy.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 2
        for length in (0, 1, 255, 4097):
            data = bytes((n * 137 + 23) & 255 for n in range(length))
            original = ctypes.create_string_buffer(b"S" + data + b"s")
            destination = ctypes.create_string_buffer(b"D" + b"\xa5" * length + b"d")
            value = copy(ctypes.addressof(original) + 1, length, ctypes.addressof(destination) + 1, length)
            checked("copy-canaries-" + str(length), value == 0 and original.raw == b"S" + data + b"s\0"
                and destination.raw == b"D" + data + b"d\0")
        echo = lib.echo_status; echo.restype = ctypes.c_uint64
        echo.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 2 + [ctypes.c_uint64]
        for value in (0, 1, 0xffffffff, 0x87654321, 0xffff000087654321):
            checked("u32-status-" + hex(value), echo(None, 0, None, 0, value) == value & 0xffffffff)
        reader = lib.readonly; reader.restype = ctypes.c_uint64; reader.argtypes = [ctypes.c_void_p, ctypes.c_uint64] * 2
        shared = ctypes.create_string_buffer(b"01234567")
        checked("read-read-overlap", reader(ctypes.addressof(shared), 6, ctypes.addressof(shared) + 1, 6) == 11)
        checked("adjacent-read-write", copy(ctypes.addressof(shared), 4, ctypes.addressof(shared) + 4, 4) == 0
                and shared.raw == b"01230123\0")
        mixed = lib.mixed; mixed.restype = ctypes.c_uint64; mixed.argtypes = [ctypes.c_uint64] * 10
        target = ctypes.create_string_buffer(b"X\xa5Y")
        value = mixed(0x1234, 0x1234fffe, 0x1ffffffff, 3, ctypes.addressof(shared), 4,
                      0x12345, ctypes.addressof(target) + 1, 1, 0x187654321)
        checked("mixed-signed-boolean-register-stack", value == (0x34 - 2 + 0xffffffff + 0x87654321) & 0xffffffff
                and target.raw == b"XEY\0")
        for count in range(1, 9):
            library = compile("loans-" + str(count), source(many_loans(count)), (("many", 1 << 20),))
            many = library.many; many.restype = ctypes.c_uint64; many.argtypes = [ctypes.c_uint64] * (count * 3)
            buffers = [ctypes.create_string_buffer(b"L\xa5R") for _ in range(count)]
            args = []
            for index, buffer in enumerate(buffers):
                args += [0xffff000080000000 + index * 17 + 3, ctypes.addressof(buffer) + 1, 1]
            expected = sum(args[::3]) & 0xffffffff
            checked("loan-count-and-stack-" + str(count), many(*args) == expected
                and all(buffer.raw == bytes([76, args[index * 3] & 255, 82, 0]) for index, buffer in enumerate(buffers)))
            before = [buffer.raw for buffer in buffers]
            empty = list(args)
            for index in range(count):
                empty[index * 3 + 1:index * 3 + 3] = [(1 << 64) - 1, 0]
            checked("empty-alias-" + str(count), many(*empty) == expected and [b.raw for b in buffers] == before)
            for left in range(count):
                for right in range(left + 1, count):
                    alias = list(args); alias[right * 3 + 1] = alias[left * 3 + 1]
                    checked(f"mutable-overlap-{count}-{left}-{right}", many(*alias) == 4 << 32
                        and [b.raw for b in buffers] == before)
            if count == 8:
                for index in range(count):
                    for name, pointer, length, status in (
                        ("null", 0, 1, 2), ("wrap", (1 << 64) - 1, 2, 3),
                        ("extent", args[index * 3 + 1], (1 << 20) + 1, 1)):
                        bad = list(args); bad[index * 3 + 1:index * 3 + 3] = [pointer, length]
                        checked(f"guard-before-writes-{name}-{index}", many(*bad) == status << 32
                            and [b.raw for b in buffers] == before)

        # Actual libc imports remain attached to the original checked Core body.
        owned = m(f("entry", [("destination", "mutbuf")], ["u32"], ["alloc", "read", "write", "trap"], [
            b("entry", [("destination", "mutbuf")], [c("size", "usize", 1), c("zero", "usize", 0), c("value", "u8", 99),
                i("buffer.new", ["size"], [("owner", "buffer")]), i("borrow.mut", ["owner"], [("loan", "mutbuf")]),
                i("buffer.store", ["loan", "zero", "value"]), i("loan.end", ["loan"]),
                i("borrow.read", ["owner"], [("reader", "readbuf")]), i("buffer.load", ["reader", "zero"], [("readback", "u8")]),
                i("loan.end", ["reader"]), i("owner.drop", ["owner"]),
                i("buffer.store", ["destination", "zero", "readback"]), i("int.cast", ["readback"], [("result", "u32")], mode="wrap"),
            ], ret("result")),
        ]))
        ownlib = compile("owned-internal", source(owned), (("entry", 32),))
        own = ownlib.entry; own.restype = ctypes.c_uint64; own.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        allocated = ctypes.create_string_buffer(b"A\xa5Z")
        checked("native-owned-import-relocations", own(ctypes.addressof(allocated) + 1, 1) == 99
            and allocated.raw == b"AcZ\0")

        for label, document in (
            ("public-u64-result", public_case([("loan", "readbuf")], "u64")),
            ("public-unit-param", public_case([("loan", "readbuf"), ("unit", "unit")])),
            ("public-owner-param", public_case([("owner", "buffer"), ("loan", "readbuf")], effects=("alloc",),
                operations=(i("owner.drop", ["owner"]),))),
            ("public-nine-loans", public_case([("loan" + str(i), "readbuf") for i in range(9)])),
            ("public-no-loans", public_case([])),
        ):
            refusal(label, source(document), (("entry", 32),), 4)
        for label, manifest_value in (
            ("missing-name", (("missing", 32),)),
            ("zero-extent", (("copy_bytes", 0),)),
            ("large-extent", (("copy_bytes", (1 << 20) + 1),)),
            ("duplicate-name", (("copy_bytes", 32), ("copy_bytes", 32))),
            ("loader-hook", (("_init", 32),)),
            ("reserved-prefix", (("__hia_unknown", 32),)),
            ("private-entry-export", ((PRIVATE_NAME.decode(), 32),)),
        ):
            refusal(label, basic_source, manifest_value, 4 if label == "missing-name" else 2)
        refusal("wrong-profile-header", basic_source.replace(b"selfhost_borrowed_bytes", b"ordinary", 1), exports, 2)
        refusal("private-entry-reference", basic_source.replace(b'"function":"read_byte"',
            b'"function":"' + PRIVATE_NAME + b'"', 1), exports, 2)
        hidden_call = (HEADER + b"fn entry(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
            b"block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
            b'  v3:u32 = call(v0,v1,v2) {"function":"' + PRIVATE_NAME + b'"}\n'
            b"  ret(v3)\nend\n")
        refusal("cannot-call-injected-private-entry", hidden_call, (("entry", 32),), 2)
        refusal("undefined-private-call", basic_source.replace(b"fn read_byte(", b"fn missing_read_byte(", 1), exports, 3)
        unused_bad = (basic_source + b"fn unused(v0:u32) -> (u32) effects() entry(b0)\nblock b0(v0:u32)\n"
            b'  v1:u64 = const() {"value":1}\n  ret(v1)\nend\n')
        refusal("bad-unexported-body", unused_bad, exports, 3)
        bad_wire = request_bytes(basic_source, exports)
        for label, wire, stage in (("empty-wire", b"", 2), ("truncated-wire", bad_wire[:-1], 2),
                ("trailing-wire", bad_wire + b"x", 2), ("wire-bound", b"x" * ((1 << 20) + 1), 1)):
            try:
                selected.compile_wire(wire)
            except BorrowedCompileRejected as exc:
                checked(label, exc.stage == stage and exc.status == 0xffffffff)
            else:
                raise AssertionError("native accepted " + label)
        # Explicit selection binds the entire fixed transport and file custody.
        original_manifest = json.loads(Path(manifest).read_bytes())
        original_exe = Path(manifest).parent / original_manifest["executable_path"]
        with tempfile.TemporaryDirectory(prefix="hia-borrowed-selection-") as temporary:
            folder = Path(temporary); altered = bytearray(original_exe.read_bytes()); altered[176] ^= 1
            path = folder / original_manifest["executable_path"]; path.write_bytes(altered)
            declaration = {**original_manifest, "executable_sha256": sha256(altered).hexdigest()}
            raw = (json.dumps(declaration, sort_keys=True) + "\n").encode(); selection = folder / "manifest.json"; selection.write_bytes(raw)
            try:
                NativeBorrowedCompiler(selection, sha256(raw).hexdigest())
            except BorrowedCompileRejected as exc:
                checked("re-pinned-transport-tamper", "fixed transport differs" in str(exc))
            else:
                raise AssertionError("altered transport accepted")
            path.write_bytes(original_exe.read_bytes()); raw = Path(manifest).read_bytes(); selection.write_bytes(raw)
            captured = NativeBorrowedCompiler(selection, sha256(raw).hexdigest())
            replacement = folder / "replacement"; replacement.write_bytes(path.read_bytes()); replacement.replace(path)
            try:
                captured.compile(basic_source, exports)
            except BorrowedCompileRejected:
                checked("identical-bytes-replaced-inode", True)
            else:
                raise AssertionError("replaced transport pathname accepted")
        selected._check()
        report.update(passed=True, control_count=len(report["controls"]), native_source_compilations=len(report["compilations"]))
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.manifest, args.manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in ("passed", "control_count", "native_source_compilations")}, sort_keys=True))


if __name__ == "__main__":
    main()
