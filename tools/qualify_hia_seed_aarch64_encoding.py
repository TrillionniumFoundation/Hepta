"""Compare native HIA-emitted A64 words with an independent target assembler.

Clang is an oracle in this development command only. It is never invoked by the
cross-backend, its AArch64 products or their self-compilation generations.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_seed_aarch64_backend import program
from tools.generate_hia_worker_config_json import document
from tools.hia_native_seed_test_support import NativeSeeds
from tools.qualify_hia_seed_aarch64_backend import native_call, pin, SIZE

ROOT = Path(__file__).resolve().parents[1]


def vectors():
    for value in (0, 1, 0xFFFFFFFF, 0x1122334455667788, (1 << 64) - 1):
        assembly = [f"movz x9, #{value & 65535}"]
        assembly += [f"movk x9, #{(value >> (i * 16)) & 65535}, lsl #{i * 16}"
                     for i in range(1, 4)]
        yield (3, 0, 0, value, 0, 0), assembly
    yield (2, 0, 1, 0, 0, 0), ["mov x9, x3"]
    for command in range(4, 9):
        for displacement in (0, 16, -8, -16392):
            reg = "x9" if command == 6 else "x16"
            operation = "sub" if displacement < 0 else "add"
            value = abs(displacement)
            assembly = [f"{operation} {reg}, x29, #{value & 4095}"]
            if value >= 4096:
                assembly.append(f"{operation} {reg}, {reg}, #{value >> 12}, lsl #12")
            if command in (4, 5):
                assembly.append(f"{'ldr' if command == 4 else 'str'} x9, [x16]")
            elif command in (7, 8):
                assembly.append(f"{'ldrb' if command == 7 else 'strb'} w9, [x16]")
            yield (command, 0, 5, displacement & ((1 << 64) - 1), 0, 0), assembly
    for command, instruction in ((9, "adds x9,x9,x3"), (10, "subs x9,x9,x3"),
                                  (11, "and x9,x9,x3"), (12, "orr x9,x9,x3"),
                                  (13, "eor x9,x9,x3"), (14, "cmp x9,x3"),
                                  (15, "tst x9,x3"), (18, "mul x9,x9,x3"),
                                  (24, "mvn x9,x9")):
        yield (command, 0, 1, 0, 0, 0), [instruction]
    for value in (0, 1, 4095):
        for group, instruction in ((0, "adds"), (3, "subs")):
            yield (16, 0, 0, value, group, 0), [f"{instruction} x9,x9,#{value}"]
    for shift in (0, 1, 32, 63):
        for group, instruction in ((0, "lsl"), (1, "lsr")):
            yield (17, 0, 0, shift, group, 0), [f"{instruction} x9,x9,#{shift}"]
    for group, instruction in ((0, "lslv"), (1, "lsrv")):
        yield (17, 0, 0, 0, group, 1), [f"{instruction} x9,x9,x3"]
    for condition, name in ((2, "lo"), (3, "hs"), (4, "eq"), (5, "ne"),
                            (6, "ls"), (7, "hi")):
        yield (26, 0, 0, 0, condition, 0), [f"cset x9,{name}"]
        yield (27, 0, 1, 0, condition, 0), [f"csel x9,x3,x9,{name}"]
    yield (30, 0, 0, 0, 0, 0), ["mov x0,x9", "ret"]
    yield (31, 0, 0, 0, 0, 0), ["mov sp,x29", "ldp x29,x30,[sp],#16"]
    yield (32, 0, 0, 0, 0, 0), [".inst 0"]
    for frame in (16, 112, 4096, 8192, 16912):
        assembly = ["stp x29,x30,[sp,#-16]!", "mov x29,sp"]
        remaining = frame
        while remaining:
            piece = min(remaining, 4096)
            assembly += ["sub sp,sp,#1,lsl #12" if piece == 4096 else f"sub sp,sp,#{piece}",
                         "ldr x15,[sp]"]
            remaining -= piece
        yield (100, 0, 0, frame, 0, 0), assembly


def text_bytes(raw):
    assert raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", raw, 18)[0] == 183
    offset = struct.unpack_from("<Q", raw, 40)[0]
    stride, count, strings_index = struct.unpack_from("<3H", raw, 58)
    assert stride == 64 and strings_index < count
    strings_at, strings_size = struct.unpack_from("<2Q", raw, offset + 64 * strings_index + 24)
    strings = raw[strings_at:strings_at + strings_size]
    found = []
    for index in range(count):
        at = offset + index * stride
        name = struct.unpack_from("<I", raw, at)[0]
        if strings[name:].split(b"\0")[0] == b".text":
            file_at, size = struct.unpack_from("<2Q", raw, at + 24)
            found.append(raw[file_at:file_at + size])
    assert len(found) == 1
    return found[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--clang", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    seeds = NativeSeeds(ROOT, args.bootstrap, output / "construction")
    report = {"schema": "hepta.hia.aarch64-numeric-encoding-oracle.v1", "passed": False,
              "clang_is_development_oracle_only": True, "cases": []}
    try:
        clang = args.clang.resolve(strict=True)
        report["clang"] = pin(clang.read_bytes())
        report["author"] = pin((ROOT / "tools/generate_hia_seed_aarch64_backend.py").read_bytes())
        entry = '''def encode(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    put(w,0,0)
    put(w,8,0)
    put(w,16,0)
    if word(s,0) == 100:
        prologue(o,w,word(s,24))
    else:
        enc(o,w,word(s,0),word(s,8),word(s,16),word(s,24),word(s,32),word(s,40))
    if get(w,16) != 0:
        return 4294967295
    return get(w,0)
'''
        names = {"enc", "a64_reg", "a64_condition", "a64", "a64_immediate", "a64_address",
                 "little", "emit", "get", "put", "word", "prologue"}
        selected = [n for n in ast.parse(program()).body if n.name in names]
        source = entry + "\n" + "\n\n".join(ast.unparse(n) for n in selected)
        raw = render_assembly(document(source, "aarch64_encoding_observer")).encode()
        image = seeds.compile(raw)
        (output / "encoding-observer.hepta").write_bytes(raw)
        (output / "encoding-observer.flat").write_bytes(image)
        assembly = [".text"]
        expected = bytearray()
        for index, (values, lines) in enumerate(vectors()):
            result = native_call(image, struct.pack("<6Q", *values), b"\xa5" * SIZE, b"\x6d" * SIZE)
            assert 0 < result[0] < 1024
            assert result[2][result[0]:] == b"\xa5" * (SIZE - result[0])
            emitted = result[2][:result[0]]
            report["cases"].append({"values": values, "assembly": lines,
                                    "offset": len(expected), "emitted_hex": emitted.hex()})
            expected.extend(emitted)
            assembly += [f"vector_{index}:", *lines]
        source_path = output / "oracle.s"
        source_path.write_text("\n".join(assembly) + "\n")
        object_path = output / "oracle.o"
        child = subprocess.run([str(clang), "--target=aarch64-linux-gnu", "-c", "-x", "assembler",
                                str(source_path), "-o", str(object_path)], capture_output=True, timeout=20)
        report["returncode"] = child.returncode
        report["stderr_hex"] = child.stderr.hex()
        assert child.returncode == 0 and not child.stdout and not child.stderr
        actual = text_bytes(object_path.read_bytes())
        (output / "native-emitted.bin").write_bytes(expected)
        (output / "assembler-emitted.bin").write_bytes(actual)
        assert actual == expected, next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b),
                                        (len(actual), len(expected)))
        assert pin(clang.read_bytes()) == report["clang"]
        report.update(passed=True, vectors=len(report["cases"]),
                      complete_words=len(actual) // 4, emitted=pin(actual))
    finally:
        seeds.save()
        (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}), flush=True)


if __name__ == "__main__":
    main()
