"""Recompile one pinned cold HIA source through three AArch64 user-mode processes."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import time

QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
SOURCE = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
HISTORY = "3c488bf0e10f44d171abdc0c5414c8343416e438c4775fb227d761beaafec530"
CROSS = "6cd95668120918212e774f5608d2455f4497712d1c3ac74529d3242229505caa"
ELF = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
TEXT = "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5"
STAGES = ((1, "packet"), (2, "text"), (3, "object"), (0, "executable"))
LIMIT = 1 << 20
TIMEOUT = 20
ENV = {"LC_ALL": "C", "PATH": ""}


def require(value, why):
    if not value:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, fingerprint):
    data = path.read_bytes()
    require(digest(data) == fingerprint, "input mismatch at " + path.name)
    return data


def install(path, data, fingerprint):
    require(digest(data) == fingerprint, "unrecognized executable")
    with path.open("xb") as stream:
        stream.write(data)
    path.chmod(0o500)
    require(pinned(path, fingerprint) == data, "copy changed")


def request(source, history, reference, index):
    # Reconstruct only the four ordinary self-compilation requests. The
    # outer frame belongs to the observer. The inner one belongs to f0.
    require(len(history["rows"]) == len(STAGES), "archived request count")
    expected_name = "cold" if index == 1 else f"generation{index - 1}"
    require(history["key"] == expected_name, "archived generation")
    fill = 165 if index == 3 else 0
    batch = struct.pack("<I", len(STAGES))
    for (mode, stage), row in zip(STAGES, history["rows"], strict=True):
        inner = struct.pack("<8s4Q", b"HIA64CF1", mode, 0, 0, len(source)) + source
        name = f"generation{index}" + ("." + stage if mode else "")
        require(row["name"] == name and row["input_sha256"] == digest(inner)
                and row["input_bytes"] == len(inner) and row["cap"] == row["area"] == LIMIT
                and not row["full"] and row["fill"] == fill, "request differs from device record")
        require(row["rc"] == row["output_bytes"] == len(reference[stage])
                and row["output_sha256"] == digest(reference[stage]), "cross artifact mismatch")
        batch += struct.pack("<5I", len(inner), LIMIT, LIMIT, fill, 0) + inner
    return batch


def generation(work, initial, batch, reference, index):
    guest = work / f"cold-g{index-1}"
    install(guest, initial, ELF)
    text = reference["text"]
    require(initial[8192:8192+len(text)] == text, "HIA text placement")
    started = time.monotonic_ns()
    result = subprocess.run([work / "qemu-aarch64", "-L", work / "empty", guest],
                            cwd=work, input=batch, capture_output=True, timeout=TIMEOUT, env=ENV)
    wall = time.monotonic_ns() - started
    require(result.returncode == 0 and not result.stderr,
            f"generation {index} status {result.returncode} stderr bytes {len(result.stderr)}")
    response = result.stdout
    require(len(response) == 2*len(text) + sum(24 + len(data) for data in reference.values()),
            "observer byte count")
    require(response.startswith(text) and response.endswith(text), "loaded text before or after")
    pos = len(text)
    outputs, timing = {}, {"host_process_wall_ns": wall, "guest_calls_ns": {}}
    for _, stage in STAGES:
        rc, ns, unchanged = struct.unpack_from("<3Q", response, pos)
        pos += 24
        require(rc == len(reference[stage]) and unchanged == 0 and 0 < ns <= TIMEOUT * 10**9,
                f"bad observation for {stage}")
        data = response[pos:pos+rc]
        require(data == reference[stage], f"generation {index} mismatch in {stage}")
        pos += rc
        outputs[stage] = data
        timing["guest_calls_ns"][stage] = ns
    require(pos + len(text) == len(response) and outputs["executable"] == initial, "fixed point")
    record = {"generation": index, "input_elf_sha256": digest(initial),
              "batch_sha256": digest(batch), "scratch_fill": 165 if index == 3 else 0,
              "loaded_before_sha256": digest(response[:len(text)]),
              "loaded_after_sha256": digest(response[pos:]), "observer_bytes": len(response),
              "outputs_sha256": {key: digest(data) for key, data in outputs.items()}}
    # Feed the observed next ELF, never a reference substituted for it.
    return outputs["executable"], record, timing


def run(args, work):
    base = args.root / "experiments/hia_a64_cold"
    raw = pinned(base / "cold.hepta", SOURCE)
    records = json.loads(pinned(base / "generations.json", HISTORY))
    cross = json.loads(pinned(args.products / "cross.json", CROSS))
    reference = {}
    for _, stage in STAGES:
        name = "cold.arm64." + stage
        info = cross["observations"][name]
        reference[stage] = pinned(args.products / name, info["sha256"])
        require(info["bytes"] == len(reference[stage]), "cross output length")
    require(digest(reference["executable"]) == ELF and digest(reference["text"]) == TEXT, "initial code")
    batches = [request(raw, records[i], reference, i + 1) for i in range(3)]
    require(batches[0] == batches[1] != batches[2], "expected scratch fill change in generation 3")
    qemu = work / "qemu-aarch64"
    install(qemu, pinned(args.qemu, QEMU), QEMU)
    (work / "empty").mkdir(mode=0o700)
    version = subprocess.run([qemu, "--version"], cwd=work, stdin=subprocess.DEVNULL,
                             capture_output=True, check=True, timeout=5, env=ENV)
    require(not version.stderr, "QEMU version")
    report = {"schema": "hia.a64.x86.cold.qemu.v1", "source_sha256": SOURCE,
              "android_reference_sha256": HISTORY, "x86_cross_report_sha256": CROSS,
              "qemu_sha256": QEMU, "qemu_version": version.stdout.decode().splitlines()[0],
              "host": "linux-x86_64", "guest": "aarch64-linux-user", "physical_device": False,
              "timeout_seconds_per_guest": TIMEOUT,
              "bytes": {k: len(v) for k, v in reference.items()}, "generations": []}
    compiler = reference["executable"]
    times = []
    for index, batch in enumerate(batches, 1):
        compiler, result, timing = generation(work, compiler, batch, reference, index)
        report["generations"].append(result)
        times.append(timing)
    return report, times


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("root", "products", "qemu", "scratch"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == "linux" and platform.machine() == "x86_64", "requires Linux x86-64")
    parent = args.scratch.resolve(strict=True)
    for src in (args.root, args.products, Path(__file__).parent):
        require(not parent.is_relative_to(src.resolve(strict=True)), "separate scratch directory required")
    with tempfile.TemporaryDirectory(prefix="hia-cold-", dir=parent) as work:
        report, times = run(args, Path(work))
    expected = json.loads(Path(__file__).with_suffix(".json").read_bytes())
    require(report == expected["result"], "deterministic replay report differs")
    print(json.dumps({"result": report, "timings": times}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
