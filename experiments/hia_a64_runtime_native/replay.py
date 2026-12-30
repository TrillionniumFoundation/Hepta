"""Bootstrap native.hepta and its two support objects entirely in AArch64 HIA."""

import argparse
import json
from pathlib import Path
import platform
from struct import pack
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from generate import generate
from inspect_object import verify
from observe import Case, Runner, digest, checked, item, IMAGES, QEMU, COLD, TIMEOUT
from program import import_profile, need

SOURCES = {
    "start": "1b4c1e54ff6d9b659020d9a1c122a2e46231ece2d71f4642684dbad5ee802f54",
    "runtime": "3c72186a8adbb179fee2ad284638387d79e7512736a60a7127a123d65cd2ce04",
    "native": "4e24190bbe68e2bd6a4d33bfe8913b77f7d7c25f6a06add6bd917db67c3485e5",
}
START = "e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b"
RUNTIME = "76263fcb609bd7ae69170f9f2e30408093b82bcf7c5f23da670e8d5b9eb804e4"
C_RUNTIME = "d33bfe13950185e7dfbdb751b5c3e7f670ed99e5bb4a470ed34231df711040ce"
START_REQ = pack("<8sQ", b"HIA64ST1", 0x2468)
RT_REQ = pack("<8sQ", b"HIA64RT1", 0)
EXTRA_REQ = pack("<8sQ", b"HIA64RT1", 1)
INVALID = 0xffffffff
NO_SPACE = 0xfffffffe


def cold(source):
    return pack("<8s4Q", b"HIA64CF1", 0, 0, 0, len(source)) + source


def frame(source, start, runtime, mode=0):
    return (pack("<8s4Q", b"HIA64BN1", mode, len(start), len(runtime), len(source))
            + start + runtime + source)


def checks(normal, extra):
    return [
        Case("runtime", RT_REQ, normal),
        Case("minimum", RT_REQ, normal, cap=8192, area=6720, fill=0),
        Case("extra_bss", EXTRA_REQ, extra, cap=8192, area=6720, fill=37),
        Case("short", RT_REQ[:-1], b"", error=INVALID),
        Case("long", RT_REQ + b"x", b"", error=INVALID),
        Case("tag", b"X" + RT_REQ[1:], b"", error=INVALID),
        Case("oversize", pack("<8sQ", b"HIA64RT1", 2), b"", error=INVALID),
        Case("output", RT_REQ, b"", cap=8191, error=NO_SPACE),
        Case("scratch", RT_REQ, b"", area=6719, error=NO_SPACE),
        Case("full", RT_REQ, b"\xa5"*32 + b"\x11"*8, cap=32, area=8, fill=17, full=True, error=NO_SPACE),
    ]


def replay(args, work):
    root = args.root.resolve(strict=True)
    paths = {"runtime": HERE / "runtime.hepta", "start": args.start,
             "native": root / "experiments/hia_a64_native/native.hepta"}
    raw = {k: checked(p.read_bytes(), SOURCES[k], k) for k, p in paths.items()}
    profile = import_profile(root)
    need(generate(root) == raw["runtime"], "authoring drift")
    import wide
    import encoding
    import layout
    import reference
    import evaluate
    from hepta.hia_machine_aarch64_elf import write_elf_object

    # Only Core and independent reference data are constructed on the host.
    # Each guest image below comes from the preceding verified HIA command.
    units, text, objects, initial = {}, {}, {}, {}
    for key, source in raw.items():
        units[key] = wide.admit(source)
        code = text[key] = encoding.reference(units[key])
        objects[key] = write_elf_object(code, [{"name": "f0", "global": True,
                                               "offset": 0, "size": len(code)}], [])
        exe, _ = layout.expected(code)
        initial[key] = checked(exe, IMAGES[key][0], "reference " + key)

    def evaluate_emitter(key, request, witness):
        rc, data, ticks = evaluate.evaluate(units[key], request, fill=165)
        need(rc == len(data) and ticks > 0, "reference evaluation " + key)
        return checked(data, witness, "emitter output " + key)

    expected_start = evaluate_emitter("start", START_REQ, START)
    expected_rt = evaluate_emitter("runtime", RT_REQ, RUNTIME)
    extra = evaluate_emitter("runtime", EXTRA_REQ, "41155b12231832cdb30c3c467f3d56705e43c1ae1f7a38329be9b88e31400e3e")
    inspection = verify(expected_rt, profile)
    verify(extra, profile, extra=1)
    need(sum(a != b for a, b in zip(extra, expected_rt, strict=True)) == 1, "BSS-only edit")
    probes = checks(expected_rt, extra)
    for c in probes:
        rc, payload, _ = evaluate.evaluate(units["runtime"], c.data, cap=c.cap, area=c.area, fill=c.fill)
        need(rc == (c.error or len(c.expected)) and payload == (b"" if c.full else c.expected),
             "Core evaluator " + c.name)

    runner = Runner(work, args.qemu, args.cold)
    seed_cases = [Case(k, cold(raw[k]), initial[k]) for k in SOURCES]
    images, _ = runner.batch(runner.seed, "seed", 0, runner.seed_text, seed_cases)
    report = {"schema": "hia.a64.runtime.v1", "cold_sha256": COLD, "qemu_sha256": QEMU,
              "timeout_seconds": TIMEOUT, "physical_device": False, "runtime_sections": inspection,
              "source_sha256": SOURCES, "core_sha256": {k: u.core for k, u in units.items()},
              "initial_guest_images": {k: item(v) for k, v in images.items()}, "rounds": []}

    # From the second round on, the support emitters run under the runtime
    # and startup object produced in the previous round.
    for i in range(3):
        abi = int(i > 0)
        start = runner.batch(images["start"], "start", abi, text["start"],
                             [Case("o", START_REQ, expected_start)])[0]["o"]
        runtime = runner.batch(images["runtime"], "runtime", abi, text["runtime"],
                               [Case("o", RT_REQ, expected_rt)])[0]["o"]
        references, layouts = {}, {}
        for key, obj in objects.items():
            elf, loaded, meta = reference.expected(start, runtime, obj)
            need(loaded == text[key], "relocated HIA text " + key)
            references[key] = checked(elf, IMAGES[key][1], "linked " + key)
            layouts[key] = meta
        requests = [Case(k, frame(raw[k], start, runtime), references[k]) for k in SOURCES]
        requests += [Case("packet", frame(raw["native"], start, runtime, 1), units["native"].packet),
                     Case("text", frame(raw["native"], start, runtime, 2), text["native"]),
                     Case("object", frame(raw["native"], start, runtime, 3), objects["native"])]
        observed, log = runner.batch(images["native"], "native", abi, text["native"], requests)
        next_images = {k: observed[k] for k in SOURCES}
        if i:
            need(images == next_images, "executable fixed point")
        report["rounds"].append({"generation": i+1, "input_native_sha256": digest(images["native"]),
                                 "start": item(start), "runtime": item(runtime),
                                 "outputs": {k: digest(v) for k, v in observed.items()},
                                 "wire_sha256": log["wire_sha256"], "native_layout": layouts["native"]})
        images = next_images

    _, controls = runner.batch(images["runtime"], "runtime", 1, text["runtime"], probes)
    refusals = runner.refuse(images["runtime"], 1, text["runtime"])
    report.update(controls=controls, framing_refusals=refusals,
                  guest_processes=runner.calls, guest_calls=runner.frames)
    diff = None
    if args.compare_runtime:
        # Optional reference-only path. Neither the first boot nor any
        # successor in the three rounds above receives the C support.
        c_runtime = checked(args.compare_runtime.read_bytes(), C_RUNTIME, "Debian observer")
        cases = [Case("external", frame(raw["runtime"], start, c_runtime),
                      reference.expected(start, c_runtime, objects["runtime"])[0])]
        reference_image = runner.batch(images["native"], "native", 1, text["native"], cases)[0]["external"]
        _, c_controls = runner.batch(reference_image, "runtime", 2, text["runtime"], probes)
        c_refusals = runner.refuse(reference_image, 2, text["runtime"])
        need(c_controls == controls and c_refusals == refusals, "observable differences against C")
        diff = {"c_runtime": item(c_runtime), "c_image": item(reference_image),
                "hia_image": item(images["runtime"]), "common_loaded_text": digest(text["runtime"]),
                "equal_call_observations": len(probes), "equal_framing_refusals": len(refusals),
                "timing_compared": False}
    return report, diff, runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "cold", "qemu", "scratch", "start"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--compare-runtime", type=Path, help="optional pinned Debian runtime.o for comparison")
    parser.add_argument("--output", type=Path, help="new file for the HIA-emitted runtime.o")
    args = parser.parse_args()
    need(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    parent = args.scratch.resolve(strict=True)
    for src in (args.root, HERE, args.start.parent):
        need(not parent.is_relative_to(src.resolve(strict=True)), "separate scratch directory required")
    with tempfile.TemporaryDirectory(dir=parent, prefix="hia-runtime-") as work:
        report, diff, runtime = replay(args, Path(work))
    expected = json.loads((HERE / "results.json").read_bytes())
    need(report == expected["bootstrap"], "bootstrap receipt changed")
    if args.compare_runtime:
        need(diff == expected["comparison"], "C comparison changed")
    if args.output:
        with args.output.open("xb") as f:
            f.write(runtime)
    print(json.dumps({"bootstrap": report, "comparison": diff}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
