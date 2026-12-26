"""Build the opt-in, statically linked, native HIA tools command from a qualified cold tree."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_large import bootstrap as bootstrap_large
from tools.build_hia_primitive_import import digest
from tools.generate_hia_agent_tools import (
    BOOT, MAGIC, SLOTS, HEADER, FRAME, LIMIT, MAXIMUM, adapter, catalog_bytes, catalog,
)
from tools.generate_hia_agent_rebuild import LARGE_CODE
from tools.generate_hia_native_filter import MAGIC as FILTER_MAGIC
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable


ORDINARY = ("agent_tools", "agent_tools_link", "agent_tools_rebuild", "native_filter_packer", "agent_stdio_dispatch",
            "core_json_frontend", "assembly_v2_frontend", "assembly_core_frontend",
            "primitive_import", "borrowed_import", "agent_tools_mcp", "agent_u8_table",
            "scalar_leaf_immediates_native", "agent_affine_leaf",
            "core_admission", "agent_arm_packet", "arm64_scalar_lowering", "arm64_object_container")
WIDE = ("wide_import", "record_import", "enum_import", "task_import")


def capture():
    names = (*ORDINARY, *WIDE[1:], "selfhost", "selfhost_five", "selfhost_large")
    return {key: (BOOT / (key + ".hepta")).read_bytes() for key in names}


def frame(parts):
    if set(parts) != set(SLOTS):
        raise ValueError("component set")
    header = struct.pack("<2Q", MAGIC, len(SLOTS))
    for index, name in enumerate(SLOTS, 1):
        length = len(parts[name])
        if not 0 < length <= LIMIT:
            raise ValueError("component extent")
        header += struct.pack("<2Q", index, length)
    packet = header + b"".join(parts[name] for name in SLOTS)
    if len(header) != FRAME or len(packet) > MAXIMUM:
        raise ValueError("link input")
    return packet


def inspect_layout(data, parts):
    """Check every byte and each relative call using the actual component lengths."""
    inspection = inspect_executable(data)
    prefix, sites = adapter()
    pos = len(prefix)
    offsets = {}
    for name in SLOTS:
        offsets[name] = pos
        end = pos + len(parts[name])
        if data[pos:end] != parts[name]:
            raise ValueError("linked body " + name)
        pos = end
    if pos != len(data) or pos > MAXIMUM:
        raise ValueError("total length")
    fixed = bytearray(data[:len(prefix)])
    fixed[96:112] = bytes(16)  # Already checked by inspect_executable.
    for at, key in sites.items():
        target = at + 4 + struct.unpack_from("<i", fixed, at)[0]
        if target != offsets[key]:
            raise ValueError("target " + key)
        fixed[at:at+4] = bytes(4)
    if fixed != prefix:
        raise ValueError("unexpected tool adapter")
    return inspection, offsets


def link(tool, packet):
    return subprocess.run([tool.resolve()], input=packet, cwd=tool.parent, timeout=40,
                          capture_output=True, env={"PATH": "", "LANG": "C"})


def bootstrap(work, compiler, sources):
    original = compiler.read_bytes()
    files, images = {}, {}

    def compile_one(key, base, raw):
        path, _ = compile_stage(work, key, base, raw)
        files[key] = path
        images[key] = path.read_bytes()
        return path

    # B3 is the existing seed for operations in this command. Independently
    # replay it on the original HIA source before building the wider profiles.
    compile_one("selfhost", compiler, sources["selfhost"])
    if images["selfhost"] != original:
        raise ValueError("base fixed point")
    for key in ORDINARY:
        compile_one(key, compiler, sources[key])
    prior = compiler
    for i in range(1, 5):
        prior = compile_one("W" + str(i), prior, sources["selfhost_five"])
    if not images["W2"] == images["W3"] == images["W4"]:
        raise ValueError("W fixed point")
    for key in WIDE:
        src = "primitive_import" if key == "wide_import" else key
        compile_one(key, prior, sources[src])
    large = work / "large"
    large.mkdir(mode=0o700)
    standalone, large_image, g = bootstrap_large(large, compiler, sources["selfhost_large"])
    inspect_executable(standalone)
    parts = {key: images[key] for key in (*ORDINARY, *WIDE) if key in SLOTS}
    if standalone[LARGE_CODE:] != large_image or not large_image:
        raise ValueError("G4 standalone entry layout")
    parts.update(selfhost=original, selfhost_five=images["W4"],
                 large_entry=standalone[HEADER:LARGE_CODE], selfhost_large=large_image)
    packet = frame(parts)
    linker = images["agent_tools_link"]
    request = struct.pack("<2Q", FILTER_MAGIC, len(linker)) + linker
    tool = compile_one("linker", files["native_filter_packer"], request)
    inspect_executable(images["linker"])
    if not images["linker"].endswith(linker):
        raise ValueError("linker body")
    tool.chmod(0o500)
    result = link(tool, packet)
    if result.returncode != 0 or result.stderr:
        raise ValueError("HIA tool suite link failed")
    data = result.stdout
    inspection, offsets = inspect_layout(data, parts)
    if compiler.read_bytes() != original or any(p.read_bytes() != images[k] for k, p in files.items()):
        raise ValueError("toolchain changed")
    ledger = {key: dict(offset=offsets[key], bytes=len(parts[key]), sha256=digest(parts[key]))
              for key in SLOTS}
    return data, dict(executable=inspection, components=ledger, packet_sha256=digest(packet),
                      images={**{k: digest(v) for k, v in images.items()}, **g},
                      large_executable_sha256=digest(standalone))


def build(output, compiler, cold_report):
    base = compiler.read_bytes()
    cold = cold_report.read_bytes()
    admitted = admit_cold_build(base, cold)
    sources = capture()
    for key, src in sources.items():
        if admitted.get("examples/hia_bootstrap/" + key + ".hepta") != digest(src):
            raise ValueError("source not covered by cold build")
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        data, observed = bootstrap(Path(directory), compiler, sources)
    if (base != compiler.read_bytes() or cold != cold_report.read_bytes()
            or sources != capture() or admitted != current_sources()):
        raise ValueError("build input changed")
    image = output / "hia-tools"
    image.write_bytes(data)
    if image.read_bytes() != data:
        raise ValueError("image readback")
    image.chmod(0o500)
    proc = subprocess.run([image.resolve(), "tools"], input=b"", capture_output=True, cwd=output,
                          env={"PATH": "", "LANG": "C"}, timeout=10)
    if proc.returncode or proc.stderr or proc.stdout != catalog_bytes() or image.read_bytes() != data:
        raise ValueError("native catalog")
    report = dict(schema="hepta.hia.tools-build.v1", compiler=digest(base), cold=digest(cold),
                  sources={k: digest(v) for k, v in sources.items()}, catalog=catalog(),
                  catalog_sha256=digest(proc.stdout), default_compiler_changed=False,
                  whole_compiler_correctness_proved=False, production_activated=False, **observed)
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report))
