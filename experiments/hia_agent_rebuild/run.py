"""Observe three native Agent generations on the original cold-qualified tree."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HELPER = HERE / "agent_rebuild.hepta"
PROFILES = ("flat", "elf", "exec")
IMAGES = ("agent_stdio_dispatch", "core_json_frontend", "assembly_v2_frontend", "selfhost")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def save_executable(path, image):
    require(image.startswith(b"\x7fELF\x02\x01"), "expected Linux ELF")
    with path.open("xb") as stream:
        stream.write(image)
    path.chmod(0o700)
    return path


def call(program, data, *args, refuse=False):
    result = subprocess.run([program, *args], input=data, capture_output=True, timeout=20,
                            env={"PATH": "", "LANG": "C"}, cwd=program.parent)
    if refuse:
        require(result.returncode > 0 and not result.stdout, "refusal published bytes or trapped")
    else:
        require(result.returncode == 0 and not result.stderr and result.stdout,
                f"{program.name} {args} failed: {result.returncode} {result.stderr[:120]!r}")
    return result.stdout


def controls(helper, sources):
    items = [b"one", b"two", b"\0", b"x" * 64]
    records = [call(helper, b"L" + item) for item in items]
    for item, record in zip(items, records, strict=True):
        require(record == struct.pack("<Q", len(item)) + item, "wrong image record")
    joined = b"".join(records)
    for profile in range(3):
        frame = call(helper, bytes([48 + profile]) + joined)
        require(frame == struct.pack("<8s5Q", b"HIAAGNT2", *map(len, items), profile)
                + b"".join(items), "frame differs from independent reference")
    for wire in [b"", b"L", b"3" + joined, b"0" + joined[:-1], b"0" + joined + b"x",
                 b"1" + bytes(8) + joined, b"2" + b"\xff" * 8 + joined,
                 b"S" + sources["agent_stdio_packer"], b"P" + sources["selfhost"],
                 b"L" + bytes(1048569)]:
        call(helper, wire, refuse=True)
    require(len(call(helper, b"L" + bytes(1048568))) == 1048576, "exact capacity")


def generation(folder, previous, sources, reference, helper_source):
    folder.mkdir(mode=0o700)
    helper = save_executable(folder / "frame", call(previous, helper_source, "assemble"))
    controls(helper, sources)
    special = {}
    for tag, key in ((b"S", "selfhost"), (b"P", "agent_stdio_packer")):
        wire = call(helper, tag + sources[key])
        header, body = sources[key].split(b"\n", 1)
        require(wire == header.rsplit(b" ", 1)[0] + b" selfhost_exec\n" + body, "profile edit drift")
        special[key] = save_executable(folder / key, call(previous, wire, "assemble"))
    compiler = special["selfhost"]
    packer = special["agent_stdio_packer"]
    records = []
    for name in IMAGES:
        image = call(compiler, sources[name])
        require(image == call(reference["flat"], sources[name], "assemble"), f"{name} compiler mismatch")
        records.append(call(helper, b"L" + image))
    products = {}
    frames = {}
    for number, profile in enumerate(PROFILES):
        frame = call(helper, bytes([48 + number]) + b"".join(records))
        image = call(packer, frame)
        require(image == reference[profile].read_bytes(), f"{profile} executable differs")
        products[profile] = save_executable(folder / profile, image)
        cap = json.loads(call(products[profile], b"", "capabilities"))
        require(cap["build_profile"] == number, "wrong profile")
        frames[profile] = digest(frame)
    report = {"frame_sha256": frames, "image_sha256": {k: digest(v.read_bytes()) for k, v in products.items()},
              "helper_sha256": digest(helper.read_bytes()), "compiler_sha256": digest(compiler.read_bytes()),
              "packer_sha256": digest(packer.read_bytes())}
    return products["exec"], report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--cold", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -I -B")
    root, output = args.root, args.output
    require(root.is_absolute() and root.resolve(strict=True) == root and output.is_absolute()
            and output.resolve() == output and root not in output.parents, "canonical paths required")
    sys.path.insert(0, str(root))
    from tools.build_hia_agent_stdio import build
    from tools.qualify_hia_capability_trace import checkout_identity
    identity = checkout_identity(args.expected_head)
    cold = json.loads(args.cold.read_bytes())
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and all(cold["checks"].values()), "cold failed")
    compiler = Path(cold["nested_report"]).parent / "qualification.evidence/B3.image.bin"
    require(cold["generation_sha256"] == [digest(compiler.read_bytes())] * 3, "B3 differs")
    output.mkdir(mode=0o700)
    files = {key: root / "examples/hia_bootstrap" / (key + ".hepta")
             for key in (*IMAGES, "agent_stdio_packer")}
    sources = {key: path.read_bytes() for key, path in files.items()}
    helper_source = HELPER.read_bytes()
    report = {"schema": "hepta.audit.agent-stdio-rebuild.v1", "status": "HOLD",
              "head": args.expected_head, "helper_source_sha256": digest(helper_source),
              "observer_sha256": digest(Path(__file__).read_bytes()),
              "cold_sha256": digest(args.cold.read_bytes()), "generations": [],
              "hosted_observer": True, "active_service_changed": False,
              "whole_native_delivery_qualified": False}
    try:
        references = {p: build(output / ("base-" + p), compiler, args.cold, output_profile=p)
                      for p in PROFILES}
        previous = references["exec"]
        for step in range(1, 4):
            previous, row = generation(output / f"g{step}", previous, sources, references, helper_source)
            report["generations"].append(row)
            require(row == report["generations"][0], "generation drift")
            print(step, row["image_sha256"], flush=True)
        require(all(p.read_bytes() == sources[k] for k, p in files.items())
                and HELPER.read_bytes() == helper_source and digest(args.cold.read_bytes()) == report["cold_sha256"]
                and checkout_identity(args.expected_head) == identity, "source changed")
        report["status"] = "NATIVE_AGENT_STDIO_REBUILD_PASS"
    except Exception as error:
        report["error"] = str(error)
        raise
    finally:
        with (output / "report.json").open("x") as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(report["status"], flush=True)


if __name__ == "__main__":
    main()
