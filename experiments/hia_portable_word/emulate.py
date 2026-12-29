# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Opt-in QEMU Linux-user check of the 40 fixed A64 text fixtures."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack, pack_into, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PINS = {
    "trial.py": "75c89ac615438361966e44f6e4f486d249522498386db084d162d38074a4e2d8",
    "matrix.py": "295e3e3876f2f2891131954e288a836fd86766a4de37d6983a1f36d59ba202ef",
}
CAPTURE = "9e57d955ec8456ebee4b78148c8542faaf3142f9521b17e171749ca7349733a7"
EXPECTED = "5429c28713fbe96afd3e67998175272250f6eaa4f1b1d4d5eddd3a3376f28d80"
OUTPUT = "472237cad3771686791781a79cb43add2089f0c5e9a0cf6dec93ab0a050afddd"
ANDROID = "aarch64-linux-android"


def need(ok, reason):
    if not ok:
        raise AssertionError(reason)


def digest(data):
    return sha256(data).hexdigest()


def fixtures(trial, matrix):
    for file, (pin, core_pin) in trial["SOURCES"].items():
        name = Path(file).stem
        text = trial["checked"](HERE / file, pin).decode("ascii")
        yield name, text, core_pin, list(trial["cases"](name))
    for name, text, cases in matrix["programs"]():
        yield name, text, None, cases


def collect(trial, matrix, word, checker):
    from hepta.hia_agent_assembly import assemble_program
    targets = [t for t, backend in word["targets"]().items() if backend in word["ARM"]]
    need(len(targets) == 4 and ANDROID in targets, "four experimental A64 targets")
    records, texts, calls = [], {}, []
    for name, source, pin, cases in fixtures(trial, matrix):
        core = assemble_program(source)
        need(pin is None or core.sha256 == pin, "fixture Core")
        fn, = core.as_dict()["functions"]
        widths = [int(p["type"][1:]) for p in fn["params"]]
        result_width = int(fn["returns"][0][1:])
        materials, objects = {}, {}
        for target in targets:
            emitted = word["emit"](core, target=target)
            material = checker["extract"](emitted.object_bytes, target, fn["name"])
            need(material == emitted.text_bytes, "extracted section")
            materials[target] = material
            objects[target] = digest(emitted.object_bytes)
        need(len(set(materials.values())) == 1, "target text differs")
        label = "leaf" + str(len(records))
        texts[label] = materials[ANDROID]
        records.append(dict(name=name, core_sha256=core.sha256, parameters=widths,
                            return_width=result_width, cases=len(cases), objects=objects,
                            text_bytes=len(texts[label]), text_sha256=digest(texts[label])))
        for values, expected in cases:
            need(len(values) == len(widths) and 0 <= expected < 1 << result_width and
                 all(0 <= n < 1 << w for n, w in zip(values, widths, strict=True)), "typed case")
            calls.append((label, widths, values, expected))
    need(len(records) == 40 and len(calls) == 1917 and
         digest(b"".join(pack("<Q", row[-1]) for row in calls)) == EXPECTED, "case inventory")
    return records, texts, calls


def caller(texts, calls):
    from hepta.hia_machine_aarch64_direct import A64Code
    c = A64Code()
    c.alu_imm("sub", "sp", 16)
    for label, widths, values, _ in calls:
        for high in (False, True):
            for i, (width, n) in enumerate(zip(widths, values, strict=True)):
                # A second call deliberately sets all unused input bits.
                # This checks the normalization property of this leaf, not
                # a claim that every platform ABI supplies such a register.
                value = n | ((1 << 64)-(1 << width)) if high else n
                c.mov_imm("x"+str(i), value)
            c.call(label)
            c.call("output")
    c.mov_imm("x0", 0)
    c.mov_imm("x8", 93)  # Linux exit
    c._word(0xd4000001)

    # Capture the complete x0 after each call. The repository's bounded
    # capture expects UTF-8. Encode sixteen low-first nibbles as A through P.
    symbols = {"output": c.offset()}
    c.mov_rr("x5", "x0")
    c.mov_rr("x1", "sp")
    for i in range(16):
        c.mov_rr("x6", "x5")
        c.alu_imm("and", "x6", 15)
        c.alu_imm("add", "x6", 65)
        c.store_u8("x1", i, "x6")
        c.shift_imm("shr", "x5", 4)
    c.mov_imm("x0", 1)
    c.mov_imm("x2", 16)
    c.mov_imm("x8", 64)  # Linux write to stdout
    c._word(0xd4000001)
    c.cmp("x0", "x2")
    c.jcc("ne", "short")
    c.ret()
    c.label("short")
    c.mov_imm("x0", 1)
    c.mov_imm("x8", 93)
    c._word(0xd4000001)

    code, calls26 = c.finalize()
    material = bytearray(code)
    for key, leaf in texts.items():
        symbols[key] = len(material)
        material.extend(leaf)
    need(len(calls26) == 4*len(calls), "direct calls")
    for fixup in calls26:
        offset = fixup["offset"]
        distance = symbols[fixup["symbol"]]-offset
        need(fixup["type"] == 283 and fixup["addend"] == 0 and
             unpack_from("<I", code, offset)[0] == 0x94000000 and
             distance % 4 == 0 and 0 < distance < 1 << 27, "CALL26 layout")
        pack_into("<I", material, offset, 0x94000000 | (distance >> 2))
    # One read/execute load segment. The only writable storage is the
    # 16-byte call scratch on the non-executable guest stack.
    base, start = 0x400000, 64+2*56
    size = start+len(material)
    ident = b"\x7fELF\x02\x01\x01"+bytes(9)
    header = pack("<16sHHIQQQIHHHHHH", ident, 2, 183, 1, base+start, 64, 0,
                  0, 64, 56, 2, 0, 0, 0)
    load = pack("<II6Q", 1, 5, 0, base, base, size, size, 65536)
    stack = pack("<II6Q", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    image = header + load + stack + material
    need(len(image) == size and size < 1 << 20, "image size")
    for name, leaf in texts.items():
        offset = start + symbols[name]
        need(image[offset:offset+len(leaf)] == leaf, "leaf changed in caller")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    args = parser.parse_args()
    need(sys.platform == "linux" and sys.flags.isolated and sys.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux -IB")
    root = args.hepta.resolve(strict=True)
    for file, pin in PINS.items():
        path = HERE / file
        need(not path.is_symlink() and digest(path.read_bytes()) == pin, "fixture driver")
    trial = runpy.run_path(str(HERE / "trial.py"))
    matrix = runpy.run_path(str(HERE / "matrix.py"))
    for file, pin in trial["FILES"].items():
        trial["checked"](root / file, pin)
    for file, pin in trial["MODULES"].items():
        trial["checked"](HERE / file, pin)
    trial["checked"](root / "hepta/clang_capture.py", CAPTURE)
    sys.path.insert(0, str(root))
    from hepta.clang_capture import run_bounded
    word = runpy.run_path(str(HERE / "word.py"))
    checker = runpy.run_path(str(HERE / "check.py"))
    records, texts, calls = collect(trial, matrix, word, checker)
    image = caller(texts, calls)
    found = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
    need(found, "existing qemu-aarch64 required")
    qemu = Path(found).resolve(strict=True)
    qemu_sha = digest(qemu.read_bytes())
    with TemporaryDirectory(prefix="hia-word-") as work:
        path = Path(work).resolve(strict=True) / "fixed.elf"
        with path.open("xb") as out:
            out.write(image)
        path.chmod(0o500)
        need(path.read_bytes() == image, "guest identity")
        options = dict(cwd=work, env={"LC_ALL":"C", "LANG":"C"},
                       timeout=30, stdout_limit=65536, stderr_limit=65536)
        version = run_bounded([str(qemu), "--version"], **options)
        need(version.returncode == 0 and version.stdout.startswith("qemu-aarch64"), "emulator version")
        result = run_bounded([str(qemu), str(path)], **options)
        need(result.returncode == 0 and result.raw_stderr == b"" and path.read_bytes() == image and
             digest(qemu.read_bytes()) == qemu_sha, "guest execution or emulator changed")
    data = result.raw_stdout
    need(len(data) == len(calls)*32 and all(65 <= digit <= 80 for digit in data), "guest framing")
    for i, (label, _, _, expected) in enumerate(calls):
        for high in (0, 1):
            offset = 32*i + 16*high
            actual = sum((digit-65) << (4*j) for j, digit in enumerate(data[offset:offset+16]))
            need(actual == expected, (i, label, high, actual, expected))
    need(digest(data) == OUTPUT, "guest results")
    return dict(schema="hepta.experiment.unsigned-word-qemu.v1", qemu_sha256=qemu_sha,
                qemu_version=version.stdout.splitlines()[0], fixture_driver_sha256=PINS,
                guest_sha256=digest(image), guest_bytes=len(image), imported_symbols=[],
                output_sha256=digest(data), output_bytes=len(data), reference_sha256=EXPECTED,
                inputs=len(calls), calls=2*len(calls), checked_objects=len(records)*4,
                source_target=ANDROID, records=records, identical_text_required=True,
                emulated_linux_user=True, native_execution=False, device_accessed=False,
                android_loader_checked=False, apple_loader_checked=False, deployment_authorized=False)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
