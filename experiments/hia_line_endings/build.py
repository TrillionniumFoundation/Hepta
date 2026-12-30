# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check native assembly, pack/link, independent ELF readback and recovery before use."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from author import ORIGINAL, checked, digest, generate, require

SOURCE = "bcea79f46849c0fc69a492cf455c089e520570e5b1e0315dec40e2c3ade4b4b4"
RAW = "211d128a223630c52dc2b57a4d02aa93c1caf62fb6946cdb55218f69eb476c2b"
NORMAL = "e1c8adc8886f33185c70c0a65a2aa69b0470971399df075177c335052367904d"
PREVIOUS = "0d7f79182d48a6a4946c130f40c2fe47643c652445356103763bcc154b8fbf87"
EMIT = "e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77"
BASE = "801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e"
SEED = "5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe"
IMAGE = "51577e76b97e2cf9291bdf94e32859549bf9f30dcc6dfd4d76d6be802dece29f"
BUNDLE = "a1f9a63f5c1337327f9e0714f26edae8f623c3cb1cd378ea41a560dbf664fc15"
PACK = "d77b403ca45059fddd1c7478f35145d237c37ef50eaf326172256549450e0e82"
LINK = "9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4"
FRAME = "f0bc2dbba8aa79edfa7ef21c58279b7f41ac06786a00d42ecb12e53f1e1b8ae6"
PINS = "b2fcc4f0660b5bb27b5854c4dc423cdab7c3f7e23ace3c197dd7b108d27183ac"
LIMITS = "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26"
READER = "c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e"
VM = "aa79a178da8d7211f4c32fdb585ae2915ec65ce107ad9aaaae5b17ba2325f640"
NAMES = "start prefix normalize shared frontend gate admit version render render-flat records tasks pack link".split()


def u64(value):
    return struct.pack("<Q", value)


def blob(data):
    return u64(len(data)) + data


def execution(allocator):
    source = checked(allocator / "limits.py", LIMITS)
    source = source.replace(b"8 if build else 2", b"70 if build else 2")
    source = source.replace(b"10 if build else 4", b"180 if build else 4")
    namespace = {"__name__": "fixed_hia_limits"}
    exec(compile(source, "fixed_hia_limits.py", "exec"), namespace)

    def run(path, data, status=0):
        child = namespace["limited"](path, data, build=True, mib=128)
        require(child.returncode == status and not child.stderr, (path.name, digest(data), child.returncode, status))
        require(bool(child.stdout) == (status == 0), "nonzero status with output or empty success")
        return child.stdout
    return run


def executable(path, data, pin):
    require(digest(data) == pin, path.name)
    with path.open("xb") as out:
        out.write(data)
    path.chmod(0o500)
    return path


def vm_control(root, source, probe, result):
    checked(root / "tests/test_hia_agent_stdio.py", VM)
    from tests.test_hia_agent_stdio import vm_window
    checks = [(probe, len(result), 128, len(result)), (probe, len(result)-1, 128, 0xfffffffe),
              (probe, len(result), 127, 0xfffffffd), (probe+b"\r", 64, 128, 0xffffffff),
              (b"hia-asm.v1 x\rX", 32, 128, 0xffffffff)]
    for raw, size, scratch, status in checks:
        rc, data = vm_window(source, raw, capacity=size, count=size, workspace=bytes(scratch),
                             schema="hepta.hia.program.v9")
        require(rc == status and (rc > 1048576 or data == result), "Core VM comparison")
    return len(checks)


def options(advanced=False):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "clear host selectors")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["root", "cold", "inprocess", "allocator"] + (["previous", "lines"] if advanced else []):
        parser.add_argument("--"+name, type=lambda p: Path(p).resolve(strict=True), required=True)
    parser.add_argument("--work", type=lambda p: Path(p).resolve(), required=True)
    return parser.parse_args()


def build(args, source, generator, hashes, filename, probe, result):
    root, cold, tools, allocator, work = args.root, args.cold, args.inprocess, args.allocator, args.work
    require(not any(p in work.parents for p in (HERE, root, cold, tools, allocator, source.parent)), "new scratch")
    seed, base, pack, link = (cold / p for p in ("hia-self", "initial", "pack", "link"))
    old_image = checked(seed, SEED)
    for path, pin in ((base, BASE), (pack, PACK), (link, LINK),
                      (tools/"frame.sh", FRAME), (allocator/"check_link.py", READER)):
        checked(path, pin)
    bundle = checked(cold / "rebuild.bundle", BUNDLE)
    sys.path.insert(0, str(allocator))
    from check_link import parts, verify
    run = execution(allocator)
    os.umask(0o077)
    work.mkdir()
    src = work / "src"
    src.mkdir()
    updated = checked(source, hashes[0])
    require(updated == generator(root), "authoring mismatch")
    old = checked(cold / "src/normalize.flat.hepta", ORIGINAL)
    for line in checked(tools / "sources.sha256", PINS).decode().splitlines():
        pin, name = line.split()
        raw = checked(cold / name, pin)
        if name.startswith("src/"):
            (work / name).write_bytes(updated if name == "src/normalize.flat.hepta" else raw)
    require(bundle.count(blob(old)) == 1, "normalizer slot")
    changed = subprocess.check_output(["/bin/bash", tools / "frame.sh", src], timeout=30)
    require(changed == bundle.replace(blob(old), blob(updated)), "other inputs changed")
    (work / "rebuild.bundle").write_bytes(changed)
    cases = vm_control(root, src/"normalize.flat.hepta", probe, result)
    existing = [(seed, bundle, old_image)]
    if hasattr(args, "previous"):
        prev = args.previous/"hia-self-crlf"
        old_source = checked(args.previous/"src/normalize.flat.hepta", SOURCE)
        old_frame = (args.previous/"rebuild.bundle").read_bytes()
        require(old_frame == bundle.replace(blob(old), blob(old_source)), "prior inputs")
        existing.append((prev, old_frame, checked(prev, IMAGE)))

    def wrapper(data):
        return data.replace(b" pipeline_native\n", b" selfhost_exec\n", 1)
    shared = wrapper((src / "shared.flat.hepta").read_bytes())
    generated = run(seed, shared)
    require(run(base, shared) == generated, "standalone emitter")
    emit = executable(work / "emit", generated, EMIT)
    original = run(emit, wrapper(old))
    require(digest(original) == PREVIOUS, "original executable")
    raw, image = run(emit, updated), run(emit, wrapper(updated))
    require(digest(raw) == hashes[1] and digest(image) == hashes[2], "normalizer identity")
    for path in [base]+[row[0] for row in existing]:
        require(run(path, updated) == raw and run(path, wrapper(updated)) == image, "native assembly mismatch")
    expected = bytearray(original[:542] + raw)
    struct.pack_into("<QQ", expected, 96, len(expected), len(expected))
    require(expected == image, "unexpected stand-alone wrapper")
    executable(work / "normalize-old", original, PREVIOUS)
    normalizer = executable(work / "normalize", image, hashes[2])
    require(run(normalizer, probe) == result, "native readback")
    run(normalizer, probe+b"\r", 2)
    objects = [(cold / "objects" / (name + ".o")).read_bytes() for name in NAMES]
    require(verify(objects, old_image) == 18, "prior image readback")
    if hasattr(args, "previous"):
        prior_payload = checked(args.previous/"normalize", NORMAL)[542:]
        objects[2] = run(pack, b"HIAXKL05"+u64(2)+prior_payload)
        require(verify(objects, existing[1][2]) == 18, "previous link")
    objects[2] = run(pack, b"HIAXKL05"+u64(2)+raw)
    require(parts(objects[2]) == (raw, {"hia_normalize": 0}, []), "unexpected replacement object")
    linked = run(link, b"HIALNK01"+u64(len(objects))+u64(9)+u64(0)+b"hia_probe"+b"".join(map(blob, objects)))
    require(verify(objects, linked) == 18 and linked != old_image, "new image readback")
    for path, _, _ in existing:
        require(run(path, changed) == linked, "native self-build disagrees")
    revised = executable(work / filename, linked, hashes[3])
    require(run(revised, changed) == linked, "self-build mismatch")
    for _, frame, prior_image in existing:
        require(run(revised, frame) == prior_image, "prior build not reproduced")
    print(json.dumps(dict(seed=SEED, original_source=ORIGINAL, new_source=hashes[0], raw=hashes[1],
                          normalize=hashes[2], direct_bytes=len(image), original_frame=BUNDLE,
                          frame=digest(changed), frame_bytes=len(changed), image=digest(linked),
                          image_bytes=len(linked), source_modules=13, replaced=["normalize.flat.hepta"],
                          checked_relocations=18, native_assembly_paths=2+len(existing), core_vm_cases=cases,
                          fixed_point=True, restored=[digest(x[2]) for x in existing]), indent=2, sort_keys=True))


if __name__ == "__main__":
    build(options(), HERE/"normalize.flat.hepta", generate, (SOURCE, RAW, NORMAL, IMAGE), "hia-self-crlf",
          b"hia-asm.v1 m\r\nx\ny\r\n", b"hia-asm.v1 m\nx\ny\n")
