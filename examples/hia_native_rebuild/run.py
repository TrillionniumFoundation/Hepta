"""Recompile the real HIA compiler and backend components through native Core JSON.

Run from a Hepta checkout using python3 -I -S -B. Requires an existing matching
cold report. All new artifacts go in a fresh directory outside the checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_names import profile_source
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

SUBJECTS = (
    "selfhost", "assembly_core_frontend", "core_json_frontend", "core_json_cli_packer",
    "native_filter_packer", "machine_encoding", "machine_instructions", "machine_state",
    "machine_plan", "arm64_encoding", "scalar_leaf_native", "scalar_leaf_immediates_native",
)
EXEC = ("selfhost", "assembly_core_frontend", "native_filter_packer", "core_json_cli_packer")
MIB = 1 << 20


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def identity(path):
    with path.open("rb") as stream:
        return {"bytes": os.fstat(stream.fileno()).st_size,
                "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def executable(path):
    inspect_executable(path.read_bytes())
    path.chmod(0o500)
    return path


def call(app, source, output, *, expected=0):
    with source.open("rb") as inp, output.open("xb") as dst:
        p = subprocess.run([app], stdin=inp, stdout=dst, stderr=subprocess.PIPE, timeout=20,
                           env={"PATH": ""}, cwd=output.parent)
    require(p.returncode == expected and not p.stderr, f"{app.name} exited {p.returncode}")
    require((output.stat().st_size > 0) == (expected == 0), f"output differs for {app.name}")


def pipe(parser, compiler, source, output):
    """No Python reads, writes, tee or temporary file between the native entries."""
    deadline = time.monotonic() + 20
    children = []
    log = output.with_name(output.name + ".stderr")
    read_fd, write_fd = os.pipe()
    try:
        try:
            require(os.fstat(read_fd).st_ino == os.fstat(write_fd).st_ino, "not the same pipe")
            options = dict(cwd=output.parent, env={"PATH": ""}, close_fds=True)
            with source.open("rb") as src, output.open("xb") as dst, \
                    log.open("xb") as err:
                children.append(subprocess.Popen([compiler], stdin=read_fd, stdout=dst, stderr=err, **options))
                children.append(subprocess.Popen([parser], stdin=src, stdout=write_fd, stderr=err, **options))
        finally:
            os.close(read_fd)
            os.close(write_fd)
        codes = [p.wait(timeout=max(0, deadline - time.monotonic())) for p in reversed(children)]
        require(codes == [0, 0] and not log.stat().st_size,
                f"{source.name} native parser/compiler exits {codes}")
    finally:
        for p in children:
            if p.poll() is None:
                p.kill()
            p.wait()


def package(images, name):
    """Frame existing images. The two checked-in HIA packers emit all ELF bytes."""
    folder = images / name
    folder.mkdir()
    parser = (images / "assembly_core_frontend.flat").read_bytes()
    frontend = (images / "core_json_frontend.flat").read_bytes()
    compiler = (images / "selfhost.flat").read_bytes()
    tools = {}
    for output, packer, frame in (
            ("parse", "native_filter_packer", struct.pack("<8sQ", b"HIAFLT01", len(parser)) + parser),
            *((kind, "core_json_cli_packer",
               struct.pack("<8s3Q", b"HIAJCLI1", len(frontend), len(compiler), mode) + frontend + compiler)
              for kind, mode in (("flat", 0), ("exec", 2)))):
        wire = folder / (output + ".frame")
        wire.write_bytes(frame)
        call(images / (packer + ".exec"), wire, folder / output)
        tools[output] = executable(folder / output)
    return tools


def generator_audit(sources):
    """Separate read-only authoring comparison, after both native rounds."""
    from hepta.hia_agent_assembly import render_assembly
    rows = {}
    for name in SUBJECTS:
        module = importlib.import_module("tools.generate_hia_" + name.removesuffix("_packer"))
        document = module.document()
        if name == "selfhost":
            document, _ = document
        require(render_assembly(document).encode() == sources[name + ".flat"].read_bytes(),
                f"{name} differs from its authoring generator")
        path = Path(module.__file__)
        rows[name] = {"generator": path.relative_to(ROOT).as_posix(), **identity(path)}
    return rows


def check_encoder(path):
    """Observe the reconstructed flat x86 encoder through its original ABI."""
    from hepta.hia_machine_encoding_native import NativeMachineEncoding
    encoder = NativeMachineEncoding(path.read_bytes(), identity(path)["sha256"])
    require(encoder.encode("ret") == bytes.fromhex("c3"), "return encoding")
    for value in range(256):
        actual = encoder.encode("mov_imm", r=0, value=value, mode=1)
        require(actual == b"\xb8" + value.to_bytes(4, "little"), "mov eax, imm32")
    return dict(encoder.calls)


def run(cold, out):
    require(not out.is_relative_to(ROOT), "use an output directory outside this checkout")
    own_source = identity(Path(__file__))
    raw = cold.read_bytes()
    outer = json.loads(raw)
    nested = Path(outer["nested_report"])
    require(identity(nested)["sha256"] == outer["nested_report_sha256"], "nested report digest")
    inner = json.loads(nested.read_bytes())
    generation = inner["generations"][-1]
    b3 = Path(generation["produced_image"])
    require(generation["case"] == "B3" and generation["produced_sha256"] == identity(b3)["sha256"],
            "wrong B3")
    admitted = admit_cold_build(b3.read_bytes(), raw)
    out.mkdir(mode=0o700)
    inputs = out / "inputs"
    inputs.mkdir()
    sources = {}
    inventory = {}
    for name in SUBJECTS:
        src = ROOT / "examples/hia_bootstrap" / (name + ".hepta")
        relative = src.relative_to(ROOT).as_posix()
        require(admitted[relative] == identity(src)["sha256"], f"source mismatch for {name}")
        sources[name + ".flat"] = src
        inventory[name] = {"source": relative, **identity(src)}
        if name in EXEC:
            changed = inputs / (name + ".hepta")
            changed.write_bytes(profile_source(src.read_bytes(), "selfhost_exec"))
            sources[name + ".exec"] = changed
            inventory[name]["exec_header_variant"] = identity(changed)

    # B3 and B4 are flat images. Only these initial calls require the host ABI runner.
    original = sources["selfhost.flat"]
    b4, _ = compile_stage(out, "B4", b3, original.read_bytes())
    require(b4.read_bytes() == b3.read_bytes(), "B3 did not reproduce itself")
    compiler, _ = compile_stage(out, "standalone", b4, sources["selfhost.exec"].read_bytes())
    executable(compiler)
    reference = out / "direct"
    reference.mkdir()
    for key, src in sources.items():
        call(compiler, src, reference / key)
        if key.endswith(".exec"):
            executable(reference / key)
    require((reference / "selfhost.exec").read_bytes() == compiler.read_bytes(), "exec fixed point")
    require((reference / "selfhost.flat").read_bytes() == b3.read_bytes(), "flat fixed point")

    # The original narrow delivery must actually refuse, with no partial prefix.
    denied = out / "narrow.stdout"
    call(reference / "assembly_core_frontend.exec", original, denied, expected=3)
    first = package(reference, "filters")
    small = out / "narrow-encoder.flat"
    pipe(reference / "assembly_core_frontend.exec", first["flat"], sources["machine_encoding.flat"], small)
    require(small.read_bytes() == (reference / "machine_encoding.flat").read_bytes(),
            "the original narrow transport failed its small-source control")
    # This separate measurement is never an input to the actual compilation pipe.
    measurement = out / "selfhost.size-observation.json"
    call(first["parse"], original, measurement)
    size = measurement.stat().st_size
    require(MIB < size <= 8 * MIB, "reassess the capacity boundary for this source")
    rounds = []
    active = first
    for phase in ("first", "replay"):
        target = out / phase
        target.mkdir()
        for key, source in sources.items():
            result = target / key
            pipe(active["parse"], active[result.suffix[1:]], source, result)
            require(result.read_bytes() == (reference / key).read_bytes(), f"{phase} mismatch {key}")
            if result.suffix == ".exec":
                executable(result)
        active = package(target, "filters")
        require(all(active[k].read_bytes() == first[k].read_bytes() for k in first),
                f"{phase} packed filters changed")
        rounds.append({"phase": phase, "direct_matches": len(sources),
                       "selfhost": identity(target / "selfhost.flat"),
                       "encoder": identity(target / "machine_encoding.flat"),
                       "encoder_calls": check_encoder(target / "machine_encoding.flat"),
                       "repacked_filters_equal": sorted(first)})

    authors = generator_audit(sources)
    require(cold.read_bytes() == raw and current_sources() == admitted and b3.read_bytes() == b4.read_bytes(),
            "original cold source or compiler changed")
    require(own_source == identity(Path(__file__)), "the replay driver changed")
    summary = {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "script": own_source, "cold_report": identity(cold),
        "source_manifest_files": len(admitted), "B3": identity(b3), "B4": identity(b4),
        "sources": inventory, "generators_reproduced_sources": authors,
        "capacity": {"subject": "selfhost.hepta", "selfhost_exec_output_limit": MIB,
                     "original_exit": 3, "original_stdout": identity(denied),
                     "narrow_machine_encoding_control": identity(small),
                     "native_filter_output_limit": 8 * MIB, "separate_core_observation": identity(measurement),
                     "bytes_over_narrow_limit": size - MIB},
        "direct_reference": {key: identity(reference / key) for key in sources},
        "native_filters": {key: identity(path) for key, path in first.items()},
        "rounds": rounds, "payload_transport": "native parser stdout directly piped to native compiler stdin",
        "host_roles": ["Python source generators and comparison", "original cold B0 and GNU ld",
                       "initial flat ABI runner", "profile labels, framing, processes, files and comparisons",
                       "encoder test driver"], "production_activation": False,
        "whole_compiler_correctness_proved": False}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"PASS. Two rounds of {len(sources)} matching images. Core JSON {size} bytes. B3 {identity(b3)['sha256']}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cold-report", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    run(args.cold_report.resolve(strict=True), args.output.resolve())
