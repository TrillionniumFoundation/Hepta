"""Qualify the ARM64 owner-flow subset against Core and complete image bytes."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
from struct import pack_into
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from linear_source import assembly, src
from cases import fixture, negatives, positives, substitute
from checked_linear import SOURCE, PRODUCT
from checked_owner import ARM, SOURCES, PRODUCT as PRIOR, prepare
from owner_reference import rename, table, encode
from qualify_owner import X86, controls
from qualify_arm import checked, need, pin, record

BRIDGE = "a4d1e2ae4f7492bb1883176d3ad47c4609d12181d990946e9497acc99015a2b8"
CORE_TEST = "d58a04f35c10ff0481154a19b8baa37dd82d27b741d87f8bb54f2b3273fdd1dc"


def core_suite():
    test = src.ROOT/"tests/test_hia_program.py"
    checked(test, CORE_TEST)
    sys.path.insert(0, str(test.parent))
    import test_hia_program
    need(Path(test_hia_program.__file__).resolve() == test.resolve(), "original test module")
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromModule(test_hia_program).run(result)
    need(result.wasSuccessful() and not result.skipped and result.testsRun == 23, "standard Core tests")
    return dict(tests=result.testsRun, failures=0, skipped=0, source_sha256=CORE_TEST)


def probe_oracle(data):
    """Private controls only. Never extends the six-profile checked interface."""
    doc = src.asm.assemble_program(data).as_dict()
    maps = [table([fn["name"] for fn in doc["functions"]], "internal")]
    for fn in doc["functions"]:
        names = []
        for block in fn["blocks"]:
            names.extend(v["name"] for v in block["params"])
            names.extend(v["name"] for ins in block["ops"] for v in ins["out"])
        maps.extend((table([b["id"] for b in fn["blocks"]], "b"), table(names, "v")))
    text, _ = encode(rename(doc, maps))
    image = bytearray(src.layout.expected(text)[0])
    pack_into("<Q", image, 160, 0xa00000)
    pc, labels = 240, {}
    for op,d,_,_ in src.statements():
        if op == "label":
            labels[d] = pc
        else:
            pc += 4
    need(pc <= 8192, "probe startup extent")
    image[240:8192] = bytes(8192-240)
    pc = 240
    for op,d,a,b in src.statements():
        if op != "label":
            pack_into("<I", image, pc, src.layout.statement(op,d,a,b,pc,labels))
            pc += 4
    return bytes(image)


def replay(args):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 replay")
    standard = core_suite()
    out = args.out.resolve()
    need(not out.is_relative_to(src.ROOT) and not out.is_relative_to(HERE), "fresh external output")
    out.mkdir(mode=0o700, parents=True)
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    raw = checked(HERE/"linear.hepta", SOURCE)
    need(raw == assembly(), "authoring repeatability")
    reference = src.oracle(raw)
    need(pin(reference) == PRODUCT, "reference assembler")
    images, calls = {}, []

    def install(key, image, digest, arm=True):
        need(pin(image) == digest, "tool identity " + key)
        path = out/key
        with path.open("xb") as stream:
            stream.write(image)
        path.chmod(0o500)
        images[key] = (path, digest, arm)
        return key

    def call(key, data, label, expected, status=0):
        path, digest, arm = images[key]
        checked(path, digest)
        p = subprocess.run([qemu, path] if arm else [path], cwd=out, input=data, capture_output=True,
                           env={"PATH":""}, timeout=60)
        need(p.returncode == status and not p.stderr and
             (p.stdout == expected if type(expected) is bytes else pin(p.stdout) == expected),
             str((key, label, status, p.returncode, pin(p.stdout))))
        calls.append(dict(tool=key, label=label, status=status, input=record(data), output=record(p.stdout)))
        return p.stdout

    stage = install("previous", args.seed.read_bytes(), PRIOR)
    for i in range(4):
        data = call(stage, raw, "bootstrap", reference)
        stage = install("stage"+str(i), data, PRODUCT)
    folders = {"large":args.layout, "fused":args.layout, "wide":args.wide, "legacy":args.normalize,
               "tuples":args.normalize, "borrowed":args.borrowed}
    sources = {k:checked(d/(k+".hepta"), SOURCES[k]) for k,d in folders.items()}
    x86 = install("fused.x86", (args.layout/"hia-as").read_bytes(), X86["fused"], False)
    bridge_bytes = call(x86, raw, "linear bridge", BRIDGE)
    bridge = install("bridge", bridge_bytes, BRIDGE, False)
    call(bridge, raw, "bridge returns to ARM", reference)

    def profile(name):
        original = sources[name]
        expected = prepare(name, original)
        product = call(stage, original, name, expected)
        call(bridge, original, name, expected)
        child = install(name+".arm", product, ARM[name])
        if name == "fused":
            call(child, raw, "linear bridge", bridge_bytes)
        return dict(name=name, original=record(original), emitted=record(product))

    def bad(item):
        label, data = item
        try:
            src.asm.assemble_program(data)
        except ValueError as exc:
            reason = exc.code
        else:
            raise ValueError("Core accepted " + label)
        for tool in (stage, bridge):
            call(tool, data, label, b"", 2)
        return dict(name=label, original=record(data), core=reason, native_status=2, output_bytes=0)

    full = [("full_"+key, substitute(sources["fused"], *controls()[key]))
            for key in ("missing_end", "missing_drop")]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tested = list(pool.map(profile, SOURCES))
        refused = list(pool.map(bad, [*full, *negatives(fixture()).items()]))
    trials = []
    for name, program in positives(fixture()).items():
        expected = probe_oracle(program)
        product = call(stage, program, name, expected)
        call(bridge, program, name, expected)
        image = install(name, product, pin(expected))
        if name in ("over_workspace", "over_exact"):
            status = 2
        elif name in ("over_copy", "over_source"):
            status = 86
        else:
            status = 0
        samples = (0, 1, 127, 128, 255) if status == 0 else (90,)
        for value in samples:
            data = bytes([value])
            call(image, data, "trial "+str(value), data if status == 0 else b"", status)
        trials.append(dict(name=name, original=record(program), emitted=record(product),
                           runtime_status=status, executions=len(samples)))
    for path,digest,_ in images.values():
        checked(path, digest)
    checked(qemu, qpin)
    need(len(refused) == 32 and len(trials) == 8, "control count")
    return dict(schema="hia.experimental.a64-linear.v1", status="PASS", source=record(raw),
                execution="Linux x86-64 and QEMU AArch64", standard=standard, after_seed=3,
                profiles=tested, refusals=refused, probes=trials, complete_verifier=False,
                general_heap=False, device_execution=False, public_cli_changed=False,
                calls=sorted(calls,key=lambda r:(r["tool"], r["label"])), qemu_sha256=qpin,
                tools={k:v[1] for k,v in images.items()}, scripts={name:pin((HERE/name).read_bytes())
                for name in ("qualify_linear.py", "checked_linear.py", "cases.py", "linear_source.py")})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("seed", "qemu", "layout", "wide", "normalize", "borrowed", "out"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    args = cli.parse_args()
    result = replay(args)
    report = json.dumps(result, sort_keys=True, indent=2).encode() + b"\n"
    (args.out/"observation.json").write_bytes(report)
    print(pin(report), len(result["calls"]), len(result["refusals"]), len(result["probes"]))
