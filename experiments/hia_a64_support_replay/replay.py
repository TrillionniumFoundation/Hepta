"""Link the pinned native ARM64 compiler and optionally boot it in QEMU linux-user."""

import argparse
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from support import ENV, checked, digest, inventory, need, read, rebuild

PROGRAM = "4e24190bbe68e2bd6a4d33bfe8913b77f7d7c25f6a06add6bd917db67c3485e5"
RESULTS = "caff58c31e1a5cc7fa1e8518d66462be350c4ad371c92ddc9e7abfb8ebd7b341"
GENERATIONS = "b713e0275d97b50741d537f44cebec020bc3f2ecf9b59d593e3960e2a7838da9"
CROSS = "6cd95668120918212e774f5608d2455f4497712d1c3ac74529d3242229505caa"
EMITTER = "9c6fddbfb29bcf73d72e38f68dd4e5f440fa40127cd742fe1d37b3e53358d7e1"
FLAT = "e18df8e3f0e5da9f507f36f443465ca0a931adeaee6c26e7e505822c85e74762"
HOST = "c2ff7e4603c9ba44e18cd186b90a2ef52b748e2429eb55c3955089ba3bf63eda"
GUEST = "cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f"
QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
ORACLE = "28e7dc931415f406d4fbec02c396b5eafc82dc292b4fcd843314d672d0484daf"
STAGES = ((1, "packet"), (2, "text"), (3, "object"), (0, "executable"))
LIMIT = 1048576
TIMEOUT = 20


def install(path, data, witness):
    with path.open("xb") as stream:
        stream.write(checked(data, witness, path.name))
    path.chmod(0o500)
    need(read(path, witness) == data, "command copy mismatch")
    return path


def invoke(work, command, data):
    p = subprocess.run(command, cwd=work, input=data, env=ENV, timeout=TIMEOUT, capture_output=True)
    need(p.returncode == 0 and not p.stderr and p.stdout,
         f"{command[0].name} status {p.returncode}, stderr bytes {len(p.stderr)}")
    return p.stdout


def host_build(work, products, raw):
    emitter = install(work / "emitter", read(products / "host_emitter", EMITTER), EMITTER)
    flat = invoke(work, [emitter], raw)
    need(flat == read(products / "native.flat", FLAT), "original x86-64 text")
    header, body = raw.split(b"\n", 1)
    request = header.rsplit(b" ", 1)[0] + b" selfhost_exec\n" + body
    host = invoke(work, [emitter], request)
    need(host[542:] == flat and host == read(products / "native", HOST), "x86-64 executable")
    return install(work / "host", host, HOST)


def requests(raw, start, runtime):
    return {name: struct.pack("<8s4Q", b"HIA64BN1", mode, len(start), len(runtime), len(raw))
            + start + runtime + raw for mode, name in STAGES}


def observer(batch, frames, outputs, index):
    fill = 165 if index == 3 else 0
    wire = struct.pack("<I", 4)
    need(batch["key"] == ("kit" if index == 1 else f"generation{index-1}"), "input generation")
    for (mode, name), row in zip(STAGES, batch["rows"], strict=True):
        frame = frames[name]
        need(row["name"] == f"generation{index}" + ("." + name if mode else "")
             and row["input_sha256"] == digest(frame) and row["input_bytes"] == len(frame)
             and row["area"] == row["cap"] == LIMIT and row["fill"] == fill and not row["full"],
             "historical HIA input")
        need(row["rc"] == row["output_bytes"] == len(outputs[name])
             and row["output_sha256"] == digest(outputs[name]), "historical HIA product")
        wire += struct.pack("<5I", len(frame), LIMIT, LIMIT, fill, 0) + frame
    need(len(wire) == batch["wire_bytes"] and digest(wire) == batch["wire_sha256"], "observer wire")
    need(batch["loaded_before"] == batch["loaded_after"] == digest(outputs["text"]), "historical text")
    return wire


def generations(work, qemu_path, wires, outputs, history):
    qemu = install(work / "qemu-aarch64", read(qemu_path, QEMU), QEMU)
    prefix = work / "empty"
    prefix.mkdir(mode=0o700)
    rows, timings = [], []
    code = outputs["text"]
    image = outputs["executable"]
    for index, wire in enumerate(wires, 1):
        guest = install(work / f"generation{index-1}", image, GUEST)
        started = time.monotonic_ns()
        data = invoke(work, [qemu, "-L", prefix, guest], wire)
        times = {"host_wall_ns": time.monotonic_ns() - started, "guest_calls_ns": {}}
        need(len(data) == history[index-1]["stdout_bytes"]
             and data.startswith(code) and data.endswith(code), "loaded code or stream size")
        pos, actual = len(code), {}
        for _, stage in STAGES:
            count, elapsed, unchanged = struct.unpack_from("<3Q", data, pos)
            pos += 24
            need(count == len(outputs[stage]) and not unchanged and 0 < elapsed <= TIMEOUT * 10**9,
                 "unexpected guest response")
            actual[stage] = data[pos:pos+count]
            need(actual[stage] == outputs[stage], "guest " + stage + " changed")
            pos += count
            times["guest_calls_ns"][stage] = elapsed
        need(pos + len(code) == len(data) and actual["executable"] == image, "complete guest fixed point")
        rows.append({"generation": index, "input_elf_sha256": digest(image), "wire_sha256": digest(wire),
                     "loaded_before_sha256": digest(data[:len(code)]), "loaded_after_sha256": digest(data[pos:]),
                     "scratch_fill": history[index-1]["rows"][0]["fill"],
                     "output_sha256": {name: digest(data) for name, data in actual.items()}})
        timings.append(times)
        image = actual["executable"]  # Boot the guest's own output next.
    return {"qemu_sha256": QEMU, "timeout_per_guest_seconds": TIMEOUT, "physical_device": False,
            "generations": rows}, timings


def replay(args, work):
    root = args.root.resolve(strict=True)
    base = root / "experiments/hia_a64_native"
    raw = read(base / "native.hepta", PROGRAM)
    retained = json.loads(read(base / "results.json", RESULTS))
    history = json.loads(read(base / "generations.json", GENERATIONS))
    cross = json.loads(read(args.products / "cross.json", CROSS))
    start, live, archived, support = rebuild(root, args.llvm_lib.resolve(strict=True), work)
    need(retained["files"] == {"native": GUEST, "start.o": digest(start), "runtime.o": digest(archived)},
         "native support identities")
    host = host_build(work, args.products, raw)
    original = requests(raw, start, live)
    restored = requests(raw, start, archived)

    # Link with the untouched locally compiled objects first.
    outputs = {name: invoke(work, [host], frame) for name, frame in original.items()}
    checked(outputs["executable"], GUEST, "direct support ELF")
    for name in ("packet", "text", "object"):
        label = "native.arm64." + name
        need(outputs[name] == read(args.products / label, cross["observations"][label]["sha256"]),
             "earlier cross output changed")
    wires = [observer(history[i], restored, outputs, i + 1) for i in range(3)]
    for name, frame in restored.items():
        need(invoke(work, [host], frame) == outputs[name], "historical metadata changed " + name)

    # Independent section/symbol-based linker over the checked sources.
    read(root / "experiments/hia_a64_static/reference.py", ORACLE)
    sys.path[:0] = [str(root / "experiments/hia_a64_static"), str(root / "experiments/hia_a64_self"), str(root)]
    import reference

    exe, text, layout = reference.expected(start, live, outputs["object"])
    need(exe == outputs["executable"] and text == outputs["text"], "independent ELF layout")
    need(reference.expected(start, archived, outputs["object"]) == (exe, text, layout), "archived layout")
    for key in ("kit", "generation1", "generation2", "generation3"):
        need(retained["images"][key] == dict(layout, key=key), "historical layout " + key)
    host_report = {
        "source": inventory(raw), "android_results_sha256": RESULTS, "android_generations_sha256": GENERATIONS,
        "cross_report_sha256": CROSS, "oracle_sha256": ORACLE, "host_emitter_sha256": EMITTER,
        "x86_64_compiler_sha256": HOST, "x86_64_flat_sha256": FLAT, "support": support,
        "direct_requests": {k: inventory(v) for k, v in original.items()},
        "archived_requests": {k: inventory(v) for k, v in restored.items()},
        "identical_products": {k: inventory(v) for k, v in outputs.items()}, "layout": layout,
    }
    report = {"schema": "hia.a64.support.replay.v1", "host": host_report}
    if args.qemu:
        report["user_mode"], report["timings"] = generations(work, args.qemu, wires, outputs, history)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("root", "products", "llvm-lib", "scratch"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--qemu", type=Path, help="optional pinned Linux user-mode QEMU")
    args = parser.parse_args()
    need(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    parent = args.scratch.resolve(strict=True)
    for src in (args.root, args.products, args.llvm_lib, HERE):
        need(not parent.is_relative_to(src.resolve(strict=True)), "separate scratch parent required")
    with tempfile.TemporaryDirectory(prefix="hia-native-", dir=parent) as tmp:
        report = replay(args, Path(tmp))
    expected = json.loads((HERE / "results.json").read_bytes())
    for field in ("schema", "host", "user_mode") if args.qemu else ("schema", "host"):
        need(report[field] == expected[field], "deterministic report changed at " + field)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
