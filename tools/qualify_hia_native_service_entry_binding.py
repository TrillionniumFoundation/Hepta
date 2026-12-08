"""Reproduce the finite service-entry relation with actual native programs.

This development component construction uses explicitly supplied, whole-image
bound native capabilities. It is not same-head cold, release or installation
admission. No HIA source is interpreted or compiled by this host observer.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_service_entry_binding as binding

pin, require = binding.pin, binding.require


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def captured(path):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "complete regular single-link construction input required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(fd)
        require(_identity(before) == _identity(opened),
                "construction input changed before capture")
        require(0 <= opened.st_size <= 64*1024*1024, "construction input extent exceeded")
        chunks, remaining = [], opened.st_size
        while remaining:
            chunk = os.read(fd, min(65536, remaining))
            require(bool(chunk), "construction input truncated")
            chunks.append(chunk)
            remaining -= len(chunk)
        require(os.read(fd, 1) == b"" and _identity(os.fstat(fd)) == _identity(opened),
                "construction input changed during capture")
    finally:
        os.close(fd)
    require(_identity(path.lstat()) == _identity(before), "construction path changed during capture")
    return b"".join(chunks)


def named(values):
    return b"HIANAM01"+struct.pack("<Q", len(values))+b"".join(
        struct.pack("<2Q", len(name.encode("ascii")), len(raw))+name.encode("ascii")+raw
        for name, raw in values.items())


def bundle(values):
    return b"HIAREL01"+struct.pack("<2Q", len(values), 0)+b"".join(
        struct.pack("<3Q", len(name.encode("ascii")), 0o400, len(raw))+name.encode("ascii")+raw
        for name, raw in values.items())


def members(raw):
    require(type(raw) is bytes and 24 <= len(raw) <= 32*1024*1024
            and raw[:8] == b"HIAREL01", "complete native source/image bundle required")
    count, reserved = struct.unpack_from("<2Q", raw, 8)
    require(1 <= count <= 256 and reserved == 0, "native bundle inventory differs")
    at, result = 24, {}
    for _ in range(count):
        require(at+24 <= len(raw), "truncated native bundle record")
        name_size, mode, size = struct.unpack_from("<3Q", raw, at)
        at += 24
        require(1 <= name_size <= 128 and mode == 0o400
                and name_size+size <= len(raw)-at, "native bundle member extent/mode differs")
        name = raw[at:at+name_size].decode("ascii")
        at += name_size
        require(name not in result, "duplicate native bundle member")
        result[name] = raw[at:at+size]
        at += size
    require(at == len(raw), "trailing native bundle bytes")
    return result


def construct(root, source_builder, compiler, output):
    root, output = Path(root), Path(output)
    profile = binding.load_profile(root)
    old = binding.history(root)
    preparation = binding.prepare(root)
    graph_path = root/binding.BOOT/("release_stage_"+binding.STAGE+".hiastd")
    graph_raw = captured(graph_path)
    require(pin(graph_raw) == profile["graph"]["current"], "current entry DAG required")
    inputs = {name: captured(root/name) for name in profile["source_files"]}
    for name, raw in inputs.items():
        require(pin(raw) == profile["source_files"][name], "captured complete HIA source differs")
    seed, compiler_raw = captured(source_builder), captured(compiler)
    require(pin(seed) == profile["construction"]["source_builder"]
            and pin(compiler_raw) == profile["construction"]["compiler"],
            "explicit native construction capabilities differ")
    output.mkdir(parents=True, exist_ok=False)
    calls = []
    expected_calls = {row["label"]: row for row in profile["construction"]["calls"]}

    def run(label, image, argv, wire):
        require(label in expected_calls and label not in {row["label"] for row in calls},
                "unknown or repeated native construction call")
        folder = output/label
        folder.mkdir()
        (folder/"stdin.bin").write_bytes(wire)
        fd = os.memfd_create("hia-service-entry-construction", os.MFD_ALLOW_SEALING)
        try:
            at = 0
            while at < len(image):
                count = os.write(fd, image[at:])
                require(count > 0, "short native image write")
                at += count
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
            require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15,
                    "native image descriptor was not sealed")
            started = time.monotonic()
            result = subprocess.run(["/proc/self/fd/"+str(fd), *argv], input=wire,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=output,
                env={"PATH": ""}, pass_fds=(fd,), timeout=120)
            elapsed = time.monotonic()-started
        finally:
            os.close(fd)
        (folder/"stdout.bin").write_bytes(result.stdout)
        (folder/"stderr.bin").write_bytes(result.stderr)
        observation = {"label": label, "executable": pin(image), "argv": argv,
                       "stdin": pin(wire), "stdout": pin(result.stdout),
                       "stderr": pin(result.stderr), "returncode": result.returncode}
        record = dict(observation, elapsed_seconds=elapsed,
                      sealed_image_descriptor=True, environment={"PATH": ""})
        (folder/"CALL.json").write_text(json.dumps(record, indent=2, sort_keys=True)+"\n")
        calls.append(record)
        require(observation == expected_calls[label],
                "actual complete native construction observation differs: "+label)
        return result.stdout

    sources = {name: raw for name, raw in inputs.items() if name.endswith(".hepta")}
    require(len(sources) == 12, "complete twelve-source native compilation required")
    by_name = {Path(name).name: raw for name, raw in sorted(sources.items())}
    wire = named(by_name)
    first = run("01-compile-all-12", seed, ["sources"], wire)
    second = run("02-compile-all-12-independent", seed, ["sources"], wire)
    require(first == second, "independent complete native compilations differ")
    objects = members(first)
    require(set(objects) == set(by_name) | {name+".bin" for name in by_name},
            "complete native compilation source/image inventory differs")
    for name, raw in by_name.items():
        require(objects[name] == raw, "native compiler did not return the captured source")
    compiled = {name: objects[Path(name).name+".bin"] for name in sources}
    require(compiled[binding.toolchain.SELFHOST] == compiler_raw,
            "actual independently compiled compiler differs")
    for name, raw in compiled.items():
        require(pin(raw) == profile["compiled"][name], "actual compiled entry image differs")
    kit_sources = {
        "source_build_policy.hepta": sources[binding.BOOT+"source_native_filter_pack.hepta"],
        "selfhost.hepta": sources[binding.toolchain.SELFHOST],
        "source_build_packer.hepta": sources[binding.BOOT+"native_filter_packer.hepta"],
    }
    kit = run("03-build-small-kit", seed, ["build"], bundle(kit_sources))
    kit_members = members(kit)
    require(set(kit_members) == set(kit_sources) | {name+".bin" for name in kit_sources},
            "complete native kit source/image inventory differs")
    for name, raw in kit_sources.items():
        require(kit_members[name] == raw, "native kit changed its captured source")
    small = run("04-pack-small-kit", seed, ["pack"], kit)
    require(pin(kit) == profile["small_kit"]["source_image_bundle"]
            and pin(small) == profile["small_kit"]["executable"],
            "actual complete native kit differs")
    products = {}
    for ordinal, row in enumerate(old["products"]):
        name = row["name"]
        if row["kind"] == "raw_flat":
            product = compiled[row["body_paths"][0]]
        elif row["kind"] == "native_filter":
            flat = compiled[row["body_paths"][0]]
            product = run("product-"+str(ordinal)+"-native-filter", small, ["build"],
                          b"HIANPF01"+struct.pack("<2Q", 1, len(flat))+flat)
        else:
            flat = compiled[row["packer_path"]]
            packer = run("product-"+str(ordinal)+"-packer", small, ["build"],
                         b"HIANPF01"+struct.pack("<2Q", 1, len(flat))+flat)
            require(pin(packer) == row["native_packer"] == profile["native_packers"][name],
                    "actual retained native packer differs")
            bodies = [compiled[path] for path in row["body_paths"]]
            packet = bytes.fromhex(row["packet_magic_hex"])+b"".join(
                struct.pack("<Q", len(body)) for body in bodies)+b"".join(bodies)
            product = run("product-"+str(ordinal)+"-construct", packer, [], packet)
        require(pin(product) == profile["products"][name], "complete actual native product differs")
        if "layout" in row:
            layout = binding.product_layout(row, profile["compiled"])
            expected = bytes.fromhex(layout["prefix_hex"])+b"".join(
                compiled[path] for path in row["body_paths"])
            require(product == expected, "independent complete product layout differs")
            for body in layout["bodies"]:
                require(product[body["offset"]:body["offset"]+body["bytes"]] == compiled[body["path"]],
                        "native body slice differs from independently compiled source")
        products[name] = pin(product)
        path = output/name
        path.write_bytes(product)
        path.chmod(0o500 if product.startswith(b"\x7fELF") else 0o400)
    require(len(calls) == len(expected_calls) == 11, "complete original native call inventory differs")
    for name, raw in inputs.items():
        require(captured(root/name) == raw, "source changed during native construction")
    require(captured(source_builder) == seed and captured(compiler) == compiler_raw
            and captured(graph_path) == graph_raw and binding.prepare(root) == preparation,
            "complete native construction inputs changed at final readback")
    report = {"schema": "hepta.hia.native-service-entry-component-construction.v1",
              "profile_sha256": binding.PROFILE_SHA256, "graph": pin(graph_raw),
              "source_files": profile["source_files"], "compiled": profile["compiled"],
              "source_builder": pin(seed), "compiler": pin(compiler_raw), "products": products,
              "calls": calls, "all_twelve_sources_compiled_twice_equal": True,
              "independent_complete_layouts_equal": True, "inputs_unchanged": True,
              "component_constructed": True, "scope": "development-component-construction",
              "same_head_cold_qualified": False, "whole_release_qualified": False,
              "same_installation_qualified": False}
    (output/"CONSTRUCTION.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = construct(args.root, args.source_builder, args.compiler, args.output)
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ("calls", "source_files", "compiled")}, sort_keys=True))


if __name__ == "__main__":
    main()
