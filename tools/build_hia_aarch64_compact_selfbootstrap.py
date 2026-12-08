"""Construct one-MiB compact AArch64 seeds from fresh x86 HIA stages.

Only the first x86 B0 is trusted Python code generation. Its native B1/B2/B3
fixed point builds the HIA cross compiler and HIA packer; those native images
produce the AArch64 seeds. The separate target qualification must actually
execute successors on a physical target. This build alone claims neither
target execution nor a complete cold or installed-release qualification.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_flat_cli_aarch64_compact import document, frame, inspect_executable
from tools.hia_aarch64_compact_profile import profile_value, execution_profile
from tools.qualify_hia_selfhost import build_seed, compile_stage

SOURCE = "examples/hia_bootstrap/selfhost_aarch64_compact.hepta"
PACKER_SOURCE = "examples/hia_bootstrap/flat_cli_aarch64_compact_packer.hepta"
SOURCE_FILES = (
    SOURCE,
    PACKER_SOURCE,
    'examples/hia_bootstrap/selfhost.hepta',
    'tools/generate_hia_flat_cli_aarch64_compact.py',
    'tools/build_hia_aarch64_compact_selfbootstrap.py',
    'tools/qualify_hia_aarch64_android_compact.py',
    'tools/hia_aarch64_compact_profile.py',
    'tools/generate_hia_selfhost_aarch64_compact.py',
    'tools/hia_selfhost_aarch64_compact_codegen.py',
    'tools/qualify_hia_selfhost.py',
    'tools/hia_selfhost_child.py',
    'tools/generate_hia_selfhost.py',
    'tools/generate_hia_selfhost_aarch64.py',
    'tools/hia_selfhost_aarch64_codegen.py',
    'tools/hia_selfhost_aarch64_shared_call.py',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
)

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def emit(path, raw, *, executable=False):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    return pin(raw)


def source_identity():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=15, text=True).strip()
    identity = {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
                "worktree_clean": not git("status", "--porcelain", "--untracked-files=all")}
    if not identity["worktree_clean"] or Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT:
        raise ValueError("seed construction requires the complete clean source checkout")
    return identity


def fixture_source():
    text = """def transform(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 4:
        return 4294967295
    if length(o) < 4:
        return 4294967294
    i = 0
    while i < 4:
        store(o, i, byte(s, i) ^ 90)
        i = i + 1
    return 4
"""
    nodes = ast.parse(text).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id)
                  for node in nodes}
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total_scalar_functions(nodes))
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    value = compact_authoring_cfg({"schema": "hepta.hia.program.v8",
                                   "module": "aarch64_target_byte_transform", "functions": functions})
    return render_assembly(value).encode()


def changed_source(source):
    # A live, emitted extra function changes the complete compiler image without
    # altering its entry semantics. It stays within the original 128-function cap.
    if source.count(b"\nfn ") + int(source.startswith(b"fn ")) != 127:
        raise ValueError("changed-source witness requires exactly 127 retained functions")
    marker = (b"fn f127() -> (u64) effects() entry(b0)\n"
              b"block b0()\n"
              b"  v0:u64 = const() {\"value\":72623859790382856}\n"
              b"  ret(v0)\nend\n")
    return source + marker


def build(output):
    output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    report = {"schema": "hepta.hia.aarch64-compact-selfbootstrap-seeds.v1", "passed": False,
              "scope": "DEVELOPMENT_COMPACT_1M_SEED_CONSTRUCTION_ONLY", "native_target_executed": False,
              "full_cold_qualified": False, "installed_package_qualified": False,
              "MCP_qualified": False, "original_one_mib_profile_qualified": False,
              "automatic_retries": 0, "profile": profile_value(),
              "execution_profile": execution_profile(), "stages": {}}
    try:
        identity = source_identity()
        captured = {name: (ROOT / name).read_bytes() for name in SOURCE_FILES}
        before = {name: pin(raw) for name, raw in captured.items()}
        emit(output / "source-before.json", canonical(before))
        report["source_commit"] = identity["commit"]
        report["source_identity_before"] = identity
        report["source_manifest"] = before
        if captured[PACKER_SOURCE] != render_assembly(document()).encode():
            raise ValueError("checked-in HIA packer differs from its explicit author")
        from tools.generate_hia_selfhost_aarch64_compact import document as compiler_document
        compiler_program, compiler_proof = compiler_document()
        if captured[SOURCE] != render_assembly(compiler_program).encode():
            raise ValueError("checked-in compact compiler differs from its explicit author")
        report["compact_compiler_author"] = compiler_proof
        x86_source = captured["examples/hia_bootstrap/selfhost.hepta"]
        previous, receipt = build_seed(output, x86_source)
        report["stages"]["x86-B0-trust-boundary"] = receipt
        x86_images = []
        for label in ("x86-B1", "x86-B2", "x86-B3"):
            previous, receipt = compile_stage(output, label, previous, x86_source,
                image_format="seed-shared" if label == "x86-B1" else "flat-x86-64",
                workspace_fill=0x5a if label == "x86-B3" else 0)
            report["stages"][label] = receipt
            x86_images.append(previous.read_bytes())
        if not x86_images[0] == x86_images[1] == x86_images[2]:
            raise ValueError("fresh native x86 B1/B2/B3 fixed point failed")
        cross, receipt = compile_stage(output, "x86-a64-cross", previous, captured[SOURCE])
        report["stages"]["x86-a64-cross"] = receipt
        packer, receipt = compile_stage(output, "x86-flat-packer", previous, captured[PACKER_SOURCE])
        report["stages"]["x86-flat-packer"] = receipt
        payload = output / "payload"
        payload.mkdir(mode=0o700)
        pins = {}
        for label, source in (("C0", captured[SOURCE]), ("P0", captured[PACKER_SOURCE])):
            flat_path, receipt = compile_stage(output, label + "-flat", cross, source)
            flat = flat_path.read_bytes()
            report["stages"][label + "-flat"] = receipt
            pins[label + ".flat"] = emit(payload / (label + ".flat"), flat)
            request = frame(flat)
            executable_path, receipt = compile_stage(output, label + "-ELF", packer, request)
            executable = executable_path.read_bytes()
            inspection = inspect_executable(executable, flat)
            report["stages"][label + "-ELF"] = {**receipt, "inspection": inspection}
            pins[label + ".elf"] = emit(payload / (label + ".elf"), executable, executable=True)
        for name, source in (("compiler.hepta", captured[SOURCE]),
                             ("packer.hepta", captured[PACKER_SOURCE]),
                             ("compiler-changed.hepta", changed_source(captured[SOURCE])),
                             ("transform.hepta", fixture_source())):
            pins[name] = emit(payload / name, source)
        after = source_identity()
        if after != identity or any((ROOT / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError("seed construction source changed")
        report.update(passed=True, fresh_x86_fixed_point=True, source_before_after_equal=True,
                      payload=pins, target_translation_owner="native HIA compiler",
                      target_packaging_owner="native HIA packer",
                      native_successor_host_codegen_used=False,
                      initial_seed_trust_boundary="Python x86 B0 native emitter and ld only",
                      target_selfcompile_claimed=False, source_identity_after=after)
        emit(output / "payload-manifest.json", canonical({"schema": report["schema"],
             "payload": pins, "source_manifest": before, "profile": profile_value(),
             "execution_profile": execution_profile()}))
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report["elapsed_ns"] = time.monotonic_ns() - started
    emit(output / "REPORT.json", canonical(report))
    print(json.dumps({key: report[key] for key in ("passed", "scope", "source_commit", "error") if key in report}))
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    return build(parser.parse_args().output.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
