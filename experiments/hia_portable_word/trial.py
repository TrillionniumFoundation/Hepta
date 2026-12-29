# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check single-source unsigned leaves. No object or linked image is executed."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
FILES = {
    "hepta/hia_arm64_scalar.py": "5df2a9028b9657e118225c056be8ba28abf064391d4dfc15efe77da4814df8c4",
    "hepta/hia_ios_arm64_scalar.py": "2fac727290636131c08e9abbce1ae51b6cb106c0a8c5c0dce7fb5682530fd93e",
    "hepta/hia_android_arm64_scalar.py": "d6509a26e58a873d8397f67613af8fa1d6361ba7634cd46d80033c348bf9cf1b",
    "hepta/hia_program_aarch64_direct.py": "e4283dc9937e15277240e7d3787e9ae4da01de5a1d04f29ba9c2b1e88025d14c",
    "hepta/hia_machine_aarch64_direct.py": "3dc939414a1c69e5db69a818123e89389b4b3d51eb739443f05fd25f8c52ecf0",
    "hepta/hia_machine_aarch64_macho.py": "4cc0c9dc33cae247ef9925bf945647ceaf4888c13d1b2c115864df9f5e631e64",
    "hepta/hia_machine_aarch64_elf.py": "5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c",
    "hepta/hia_core_api.py": "f607aa142b76ea2ade97893ec30c83a3d2b1cba16f61b4a2d27e39648d158a10",
    "hepta/hia_opcodes.py": "89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75",
    "hepta/hia_program_runtime.py": "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0",
    "hepta/hia_program.py": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
    "hepta/hia_agent_assembly.py": "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
    "hepta/hia_program_native.py": "fe115d2a21eedb410a16d9f674d4f63320256ef4259cf4ecbc798bfd76f068bc",
    "hepta/hia_arm64_object_format.py": "acd6e16dbd8054041a332da71ddc11aae8258c3568a036fe79bf3255fdb45f15"
}
SOURCES = {
    "gray8.hepta": [
        "e90042bde9ee139248f6617b0eb8d9a5a9a2eb9ed23a1f3929fd6897bfde7e04",
        "596523437d08f8d7ef07d9c98d88515195cef48015c71d6183fe03e5c0265a87"
    ],
    "channel.hepta": [
        "704c3697ca4ced309f0133cd932222006cfc77fd4d77293298330a3e5b033819",
        "a359c26d939405f2c1af2b29fa86dcb3a6b7d936877b16837069c8813657f13d"
    ],
    "invert.hepta": [
        "4f2dd3452b86a5a9c8a650f092a94a05a490d66a35cfaa18355e129b8fe20593",
        "8d074a5c481fa3ac753cf83a967751963d425405c00d98d7a264af9078bb528b"
    ],
    "weighted.hepta": [
        "e2a3e1df085b3d37b764681f1486a49c7b8d6d7ff81fd70c8704aae8be7ea208",
        "ef78230478e64d94724eda2333f850808310a86bebb4753070d5d23232daa4ef"
    ]
}
MODULES = {
    "word.py": "b40fd9529a538636f925bf79b2eb207b42f6c18f49d4426733154b0d874accdc",
    "check.py": "6e0c9c8da166418fe3a5d70cc09c4a288af7b5bbfa64806a7acb31a7be95ffc5"
}


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    need(path.is_file() and not path.is_symlink(), "missing input")
    raw = path.read_bytes()
    need(digest(raw) == expected, "input changed: " + path.name)
    return raw


def cases(name):
    if name == "gray8":
        steps = {i*65280 + 32640 + d for i in range(255) for d in (-1, 0, 1)}
        for n in sorted(steps | {0, 16646400, 16646401, 2**32-1}):
            yield [n], min(255, (n+32640)//65280)
    elif name == "channel":
        for v in range(256):
            yield [(0xab00ffff | (v << 16))], v
    elif name == "invert":
        for a in [0, 1, 2**32-1, 2**57, 2**64-1]:
            for b in [0, 1, 0x55aa55aa, 2**64-1]:
                for c in [0, 0x0123456789abcdef, 2**64-1]:
                    yield [a,b,c], ~(((a << 7) ^ b) | c) & 0xffffffff
    elif name == "weighted":
        for v in range(256):
            args = [v, 17, 255-v, 201, (v*7)%256, 251]
            a,b,c,d,e,f = args
            yield args, (a*b + c*d + e-f) % 256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--prove", action="store_true")
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run -IB")
    need(not any(k.startswith("HEPTA_") for k in os.environ), "clean environment")
    root = args.hepta.resolve(strict=True)
    for file, pin in FILES.items():
        checked(root / file, pin)
    for file, pin in MODULES.items():
        checked(HERE / file, pin)
    sys.path.insert(0, str(root))
    word = runpy.run_path(str(HERE / "word.py"))
    checker = runpy.run_path(str(HERE / "check.py"))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_ios_arm64_scalar import (emit_ios_arm64_scalar_object, emit_ios_simulator_arm64_scalar_object)

    legacy = dict(android=emit_android_arm64_scalar_object, macos=emit_macos_arm64_scalar_object,
                  ios=emit_ios_arm64_scalar_object)
    legacy["ios-simulator"] = emit_ios_simulator_arm64_scalar_object
    targets = word["targets"]()
    emit, validate = word["emit"], checker["validate"]
    rows, raw, cores = [], {}, {}
    controls, legacy_refusals, matches = [], [], []
    counts = {}
    for file, (source_pin, core_pin) in SOURCES.items():
        name = Path(file).stem
        raw[name] = checked(HERE / file, source_pin).decode("ascii")
        program = assemble_program(raw[name])
        need(program.sha256 == core_pin and
             assemble_program(render_assembly(program)).canonical_bytes == program.canonical_bytes,
             "v1 round trip")
        cores[name] = program
        counts[name] = 0
        for values, expected in cases(name):
            actual = execute_program(program, name, values)["result"]
            need(actual == expected, (name, values, actual, expected))
            counts[name] += 1
        arm_texts = set()
        for target, public in targets.items():
            obj = emit(program, target=target)
            need(obj == emit(program, target=target) and obj.core_sha256 == core_pin, "re-emission")
            row = dict(name=name, target=target, producer=obj.producer,
                       source_sha256=source_pin, core_sha256=core_pin,
                       text_sha256=digest(obj.text_bytes), text_bytes=len(obj.text_bytes),
                       object_sha256=digest(obj.object_bytes), object_bytes=len(obj.object_bytes),
                       result_upper_bound=obj.result_upper_bound)
            if public in word["LINUX"]:
                original = word["LINUX"][public](program, target=target)
                need(obj.object_bytes == original.object_bytes and obj.text_bytes == original.text_bytes,
                     "Linux unchanged")
            else:
                platform = word["ARM"][public]
                try:
                    old = legacy[platform](program, target=target)
                except ValueError as error:
                    need(name != "weighted" and "effect-free unsigned register scalar ABI" in str(error),
                         "unexpected legacy refusal")
                    legacy_refusals.append([name, target])
                else:
                    need(name == "weighted" and old.core_sha256 == core_pin, "legacy baseline changed")
                    matches.append([name, target])
                text = checker["extract"](obj.object_bytes, target, name)
                need(text == obj.text_bytes, "supplied object extraction")
                arm_texts.add(text)
                if args.prove:
                    proof = validate(program, target, obj.object_bytes)
                    need(proof["result"] == "unsat" and
                         all(proof[k] == row[k] for k in ("text_sha256","object_sha256","core_sha256")),
                         (name, target, proof))
                    row["proof"] = proof
            rows.append(row)
        need(len(arm_texts) == 1, "experimental A64 code differs by platform")

    android = "aarch64-linux-android"

    def modified(name, old, new):
        need(raw[name].count(old) == 1, "control source")
        return assemble_program(raw[name].replace(old, new))

    for name, old, new, expected in (
        ("gray8", "const 65280", "const 0", "positive constant divisor required"),
        ("gray8", "rounded,scale", "rounded,numerator", "positive constant divisor required"),
        ("gray8", "high,ceiling,numerator", "high,numerator,ceiling", "checked cast may trap"),
        ("channel", "const 255", "const 511", "checked cast may trap"),
        ("channel", "const 16", "const 32", "in-range constant shift required"),
        ("channel", "pixel,offset", "pixel,pixel", "in-range constant shift required"),
        ("invert", "const 7", "const 64", "in-range constant shift required"),
    ):
        variant = modified(name, old, new)
        try:
            emit(variant, target=android)
        except word["Unsupported"] as exc:
            need(str(exc) == expected, (name, str(exc), expected))
            controls.append([name, new, expected])
        else:
            raise AssertionError("unsafe specialization accepted")
    different = None
    if args.prove:
        variant = modified("gray8", "const 32640", "const 32639")
        changed = emit(variant, target=android)
        different = validate(cores["gray8"], android, changed.object_bytes)
        need(different["result"] == "sat", "incorrect rounding admitted")
        need(execute_program(variant, "gray8", [32640])["result"] == 0 and
             execute_program(cores["gray8"], "gray8", [32640])["result"] == 1,
             "missing rounding witness")
    need(counts == {"gray8":769, "channel":256, "invert":60, "weighted":256},
         "interpreter case counts")
    need(len(rows) == 24 and len(legacy_refusals) == 12 and len(matches) == 4,
         "inventory")
    return dict(schema="hepta.experiment.unsigned-word-trial.v1", inputs_checked=len(FILES),
                module_sha256=MODULES, profile=word["PROFILE"], interpreter=counts,
                legacy_refusals=legacy_refusals, legacy_matches=matches, controls=controls,
                targets=targets, objects=rows, repeated_objects=len(rows),
                solver="Z3 4.15.4" if args.prove else None,
                supplied_a64_checks=sum("proof" in r for r in rows),
                wrong_rounding_counterexample=different,
                scope=dict(native_execution=False, linked_image_checked=False,
                           public_profile_changed=False, full_isa_proved=False,
                           full_abi_proved=False, deployment_authorized=False))


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
