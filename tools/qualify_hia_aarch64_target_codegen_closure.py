"""Observe real AArch64 codegen mutation and target-built Core-JSON delivery.

This follows a source-matching physical self-bootstrap report. It adds the
stronger code-generator mutation witness and reconstructs the Core-JSON
frontend/compiler/packer on the same physical target. It is not the complete
cold workflow or installed MCP qualification. The controller imports only the
standard-library physical observer; target HIA owns every translation and ELF.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import traceback

ORIGINAL_SUB = 0xD10103FF
CHANGED_SUB = 0xD10143FF
CLI_PREFIX_BYTES = 1736
CLI_HOLES = {"profile": 1280, "frontend": 1288, "compiler": 1472}
CLI_PREFIX_SHA256 = "bc72141c4acccc72ec937e3ab4cacab3a3e2c01276b907bf207aed289dc43c72"
EXTRA_SOURCES = (
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_json_cli_aarch64_host4_packer.hepta",
    "tools/generate_hia_core_json_cli_aarch64_host4.py",
)


def source_identity(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, timeout=15, text=True).strip()
    identity = {"commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
                "worktree_clean": not git("status", "--porcelain", "--untracked-files=all")}
    if not identity["worktree_clean"] or Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("complete clean source checkout required")
    return identity


def mutated_codegen(source):
    old = b'{"value":3506504703}'
    new = b'{"value":3506521087}'
    if source.count(old) != 1 or new in source:
        raise ValueError("unique retained A64 wrapper SUB SP,#64 required")
    at = source.index(old)
    start = source.rfind(b"\nfn ", 0, at) + 1
    if not source[start:].startswith(b"fn f13(v0:mutbuf,v1:mutbuf)"):
        raise ValueError("codegen mutation is outside the retained wrapper author")
    changed = source.replace(old, new)
    if changed.replace(new, old) != source or len(changed) != len(source):
        raise ValueError("codegen mutation is not an exact one-site inverse")
    return changed


def wrapper_word(image):
    if len(image) < 12 or struct.unpack_from("<II", image) != (0xA9BF7BFD, 0x910003FD):
        raise ValueError("native image does not start with the retained AAPCS64 wrapper")
    return struct.unpack_from("<I", image, 8)[0]


def inspect_cli(raw, frontend, compiler):
    size = CLI_PREFIX_BYTES + len(frontend) + len(compiler)
    if (len(raw) != size or size > 4 << 20 or not frontend or not compiler
            or len(frontend) % 4 or len(compiler) % 4):
        raise ValueError("Core-JSON executable exceeds the retained host4 envelope")
    if raw[CLI_PREFIX_BYTES:] != frontend + compiler:
        raise ValueError("Core-JSON executable does not contain the actual target-generated images")
    if struct.unpack_from("<HHIQQQIHHHHHH", raw, 16) != (2, 183, 1, 0x4000B0, 64, 0, 0, 64, 56, 2, 0, 0, 0):
        raise ValueError("invalid Core-JSON AArch64 executable header")
    if struct.unpack_from("<IIQQQQQQ", raw, 64) != (1, 5, 0, 0x400000, 0x400000, size, size, 4096):
        raise ValueError("Core-JSON image is not the expected RX mapping")
    if struct.unpack_from("<IIQQQQQQ", raw, 120) != (0x6474E551, 6, 0, 0, 0, 0, 0, 16):
        raise ValueError("Core-JSON stack is executable or malformed")
    prefix = bytearray(raw[:CLI_PREFIX_BYTES])
    if struct.unpack_from("<I", prefix, CLI_HOLES["profile"])[0] != 0x52800026:
        raise ValueError("Core-JSON native profile differs from explicit ELF output selection")
    for name, target in (("frontend", CLI_PREFIX_BYTES), ("compiler", CLI_PREFIX_BYTES + len(frontend))):
        at = CLI_HOLES[name]
        expected = 0x94000000 | ((target - at) // 4)
        if struct.unpack_from("<I", prefix, at)[0] != expected:
            raise ValueError("Core-JSON native branch does not enter its actual target-generated image")
        struct.pack_into("<I", prefix, at, 0x94000000)
    struct.pack_into("<I", prefix, CLI_HOLES["profile"], 0x52800006)
    struct.pack_into("<QQ", prefix, 96, 0, 0)
    if sha256(prefix).hexdigest() != CLI_PREFIX_SHA256:
        raise ValueError("Core-JSON fixed adapter differs from the independent complete literal prefix")


def new_program():
    parameters = [{"name": "v0", "type": "readbuf"}, {"name": "v1", "type": "mutbuf"},
                  {"name": "v2", "type": "mutbuf"}]
    ops = [{"op": "const", "args": [], "out": [{"name": "v3", "type": "usize"}], "attrs": {"value": 0}},
           {"op": "const", "args": [], "out": [{"name": "v4", "type": "u8"}], "attrs": {"value": 42}},
           {"op": "buffer.store", "args": ["v1", "v3", "v4"], "out": [], "attrs": {}},
           {"op": "const", "args": [], "out": [{"name": "v5", "type": "u32"}], "attrs": {"value": 1}}]
    document = {"schema": "hepta.hia.program.v8", "module": "selfhost_elf", "functions": [{
        "name": "f0", "params": parameters, "returns": ["u32"], "effects": ["write", "trap"],
        "entry": "b0", "blocks": [{"id": "b0", "params": parameters, "ops": ops,
                                   "term": {"op": "ret", "values": ["v5"]}}]}]}
    assembly = (b"hia-asm.v1 hepta.hia.program.v8 selfhost_elf\n"
                b"fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(write,trap) entry(b0)\n"
                b"block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
                b'  v3:usize = const() {"value":0}\n'
                b'  v4:u8 = const() {"value":42}\n'
                b"  _ = buffer.store(v1,v3,v4)\n"
                b'  v5:u32 = const() {"value":1}\n'
                b"  ret(v5)\nend\n")
    return document, assembly


def object_text(raw):
    if len(raw) < 64 or raw[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError("target Core-JSON result is not ELF64")
    fields = struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
    if fields[:3] != (1, 183, 1) or fields[8] != 0 or fields[9] != 0 or fields[10:] != (64, 6, 4):
        raise ValueError("target Core-JSON result is not the retained A64 relocatable object")
    at = fields[5]
    if at % 8 or at + 6 * 64 != len(raw):
        raise ValueError("invalid A64 object section extent")
    rows = [struct.unpack_from("<IIQQQQIIQQ", raw, at + i * 64) for i in range(6)]
    if any(rows[0]) or any(row[4] < 64 or row[4] + row[5] > at for row in rows[1:]):
        raise ValueError("invalid bounded A64 object section")
    text = rows[1]
    if text[1:4] != (1, 6, 0):
        raise ValueError("invalid A64 text section flags")
    return raw[text[4]:text[4] + text[5]]


def admit_predecessor(parent, expected, serial, base):
    if (parent.get("passed") is not True or parent.get("unknown_effect") is not False
            or parent.get("scope") != "ACTUAL_ANDROID_BOUNDED_NATIVE_SELFBOOTSTRAP_ONLY"
            or parent.get("serial") != serial
            or base.canonical(parent.get("source_identity_before")) != base.canonical(expected)
            or base.canonical(parent.get("source_identity_after")) != base.canonical(expected)
            or parent.get("target_compiler_selfcompile") is not True
            or parent.get("target_hia_packer_selfcompile") is not True):
        raise ValueError("source-matching complete physical predecessor qualification required")
    if (base.canonical(parent.get("profile")) != base.canonical(base.EXPECTED_PROFILE)
            or base.canonical(parent.get("execution_profile")) != base.canonical(base.EXPECTED_EXECUTION_PROFILE)):
        raise ValueError("physical predecessor changed the retained resource profile")
    closed_sources = parent.get("source_manifest")
    if (type(closed_sources) is not dict or set(closed_sources) != base.SOURCE_FILES
            or any(not base.admit_pin(value) for value in closed_sources.values())):
        raise ValueError("physical predecessor source domain is incomplete")
    return closed_sources


def qualify(o, args, base):
    expected = {"commit": args.source_commit, "tree": args.source_tree, "worktree_clean": True}
    before_identity = source_identity(args.source)
    if before_identity != expected:
        raise ValueError("source differs from its explicit commit/tree pins")
    parent_raw = base.read_bounded(args.base_report, base.METADATA_BYTES)
    if sha256(parent_raw).hexdigest() != args.base_report_sha256:
        raise ValueError("physical predecessor report pin differs")
    parent = json.loads(parent_raw)
    closed_sources = admit_predecessor(parent, expected, args.serial, base)
    sources = {name: base.read_bounded(args.source / name, base.SOURCE_BYTES)
               for name in sorted(base.SOURCE_FILES | set(EXTRA_SOURCES))}
    if any(base.pin(sources[name]) != value for name, value in closed_sources.items()):
        raise ValueError("current source no longer matches the physical predecessor")
    controller = base.read_bounded(Path(__file__), base.SOURCE_BYTES)
    incoming = {}
    for name in ("B3.flat", "B3.elf", "P1.flat", "P1.elf", "compiler.hepta", "transform.hepta"):
        limit = base.SOURCE_BYTES if name.endswith(".hepta") else base.IMAGE_BYTES
        raw = base.read_bounded(args.base_report.parent / "artifacts" / name, limit)
        if (not raw or name.endswith(".flat") and len(raw) % 4
                or base.pin(raw) != parent["retained_target_files"][name]):
            raise ValueError("actual physical predecessor bytes differ: " + name)
        incoming[name] = raw
    if incoming["compiler.hepta"] != sources["examples/hia_bootstrap/selfhost_aarch64_host4.hepta"]:
        raise ValueError("physical compiler source differs from the retained author")
    o.prefix = incoming["B3.elf"][:-len(incoming["B3.flat"])]
    o.inspect(incoming["B3.elf"], incoming["B3.flat"])
    o.inspect(incoming["P1.elf"], incoming["P1.flat"])
    if wrapper_word(incoming["B3.flat"]) != ORIGINAL_SUB:
        raise ValueError("physical predecessor wrapper does not use the original 64-byte reservation")
    o.report.update(source_identity_before=expected, source_manifest={name: base.pin(raw) for name, raw in sources.items()},
                    base_physical_report=base.pin(parent_raw), base_physical_report_source_identity=expected,
                    inherited_current_source_physical_artifacts={name: base.pin(raw) for name, raw in incoming.items()},
                    fresh_cold_claimed=False, controller=base.pin(controller),
                    execution_profile=parent["execution_profile"], profile=parent["profile"],
                    target_private_directory=o.device, serial=args.serial)
    devices = o.command("physical-usb-inventory", [o.adb, "devices", "-l"]).decode()
    matches = [line.split() for line in devices.splitlines() if line.split() and line.split()[0] == args.serial]
    if len(matches) != 1 or matches[0][1] != "device" or not any(x.startswith("usb:") for x in matches[0][2:]):
        raise ValueError("explicit physical USB target required")
    qemu = o.shell("no-emulator", ["getprop", "ro.kernel.qemu"]).strip()
    if args.serial.startswith("emulator-") or qemu not in {b"", b"0"}:
        raise ValueError("emulator is outside this physical qualification")
    before = o.identity("before")
    if before != parent["device_after"]:
        raise ValueError("current physical target identity differs")
    o.report["device_before"] = before
    o.report.update(physical_usb_device_record=matches[0], android_emulator_property=qemu.decode(),
                    adb={"path": o.adb, **base.pin(o.adb_before)})
    o.shell("actual-shell-status-control", ["/system/bin/false"], expected=1)
    o.shell("create-owned-directory", ["mkdir", "-m", "700", o.device])
    o.device_created = True
    o.push("OWNER", o.nonce)
    for name, raw in incoming.items():
        o.push(name, raw, executable=name.endswith(".elf"))
    changed = mutated_codegen(incoming["compiler.hepta"])
    o.push("compiler-codegen80.hepta", changed)
    generations, previous = [], "B3.elf"
    for label in ("D1", "D2", "D3"):
        image = o.run(label + "-real-codegen-selfcompile", previous, "compiler-codegen80.hepta", output_name=label + ".flat")
        previous, executable = o.pack(label, label + ".flat", packer="P1.elf")
        generations.append((image, executable))
    if (generations[0][0] == generations[1][0] or generations[1] != generations[2]
            or generations[2][0] == incoming["B3.flat"]
            or [wrapper_word(pair[0]) for pair in generations] != [ORIGINAL_SUB, CHANGED_SUB, CHANGED_SUB]):
        raise ValueError("real codegen mutation did not acquire and reproduce its changed native wrapper")
    restored = []
    previous = "D3.elf"
    for label in ("R1", "R2"):
        image = o.run(label + "-restore-source", previous, "compiler.hepta", output_name=label + ".flat")
        previous, executable = o.pack(label, label + ".flat", packer="P1.elf")
        restored.append((image, executable))
    if (wrapper_word(restored[0][0]) != CHANGED_SUB or restored[0][0] == incoming["B3.flat"]
            or restored[1] != (incoming["B3.flat"], incoming["B3.elf"])):
        raise ValueError("the native two-generation original-codegen restoration failed")
    ordinary = o.run("original-transform-compile", "B3.elf", "transform.hepta", output_name="original-transform.flat")
    altered = o.run("changed-transform-compile", "D3.elf", "transform.hepta", output_name="changed-transform.flat")
    comparison = bytearray(ordinary)
    struct.pack_into("<I", comparison, 8, CHANGED_SUB)
    if altered != comparison or wrapper_word(ordinary) != ORIGINAL_SUB:
        raise ValueError("changed code generator did not change exactly the new program wrapper word")
    o.push("transform.input", bytes((0, 1, 254, 255)))
    for label in ("original-transform", "changed-transform"):
        o.pack(label, label + ".flat", packer="P1.elf")
        if o.run(label + "-actual-run", label + ".elf", "transform.input", output_name=label + ".output") != bytes((90, 91, 164, 165)):
            raise ValueError("codegen mutation changed the new program's required result")
    o.push("frontend.hepta", sources[EXTRA_SOURCES[0]])
    o.push("json-packer.hepta", sources[EXTRA_SOURCES[1]])
    frontend = o.run("target-build-json-frontend", "B3.elf", "frontend.hepta", output_name="frontend.flat")
    o.run("target-build-json-packer", "B3.elf", "json-packer.hepta", output_name="json-packer.flat")
    o.pack("json-packer", "json-packer.flat", packer="P1.elf")
    request = struct.pack("<4Q", int.from_bytes(base.PACK_MAGIC, "little"), len(frontend), len(incoming["B3.flat"]), 1)
    request += frontend + incoming["B3.flat"]
    if len(request) > base.IMAGE_BYTES:
        raise ValueError("target Core-JSON components exceed the unchanged host4 packing profile")
    o.push("core-json.pack", request)
    cli = o.run("target-pack-complete-core-json", "json-packer.elf", "core-json.pack", output_name="core-json.elf")
    inspect_cli(cli, frontend, incoming["B3.flat"])
    o.shell("core-json-executable-mode", ["chmod", "500", o.device + "/core-json.elf"])
    program, assembly = new_program()
    program_raw = json.dumps(program, sort_keys=True, separators=(",", ":")).encode()
    o.push("new-program.json", program_raw)
    o.push("new-program-object.hepta", assembly)
    o.push("new-program-flat.hepta", assembly.replace(b" selfhost_elf\n", b" selfhost\n", 1))
    json_object = o.run("native-core-json-compile", "core-json.elf", "new-program.json", output_name="json-program.o")
    direct_object = o.run("native-direct-object-compile", "B3.elf", "new-program-object.hepta", output_name="direct-program.o")
    direct_flat = o.run("native-direct-flat-compile", "B3.elf", "new-program-flat.hepta", output_name="json-program.flat")
    if json_object != direct_object or object_text(json_object) != direct_flat:
        raise ValueError("actual target Core-JSON object differs from direct HIA and its flat text")
    o.pack("json-program", "json-program.flat", packer="P1.elf")
    o.push("empty.input", b"")
    if o.run("actual-core-json-program-text", "json-program.elf", "empty.input", output_name="json-program.output") != b"*":
        raise ValueError("actual native program produced the wrong byte")
    for label, raw in (("invalid-json", b"{bad"),
                       ("wrong-json-schema", program_raw.replace(b"hepta.hia.program.v8", b"hepta.hia.program.v999")),
                       ("wrong-json-output-profile", program_raw.replace(b"selfhost_elf", b"selfhost")),
                       ("unknown-json-opcode", program_raw.replace(b"buffer.store", b"unknown.operation"))):
        o.push(label + ".input", raw)
        o.run(label, "core-json.elf", label + ".input", output_name=label + ".output", expected=2)
    after = o.identity("after")
    if before != after:
        raise ValueError("physical device identity changed")
    for name in sorted(o.files):
        o.check_remote(name, base.read_bounded(o.output / "artifacts" / name, base.IMAGE_BYTES))
    if (source_identity(args.source) != expected or base.read_bounded(args.base_report, base.METADATA_BYTES) != parent_raw
            or base.read_bounded(Path(__file__), base.SOURCE_BYTES) != controller
            or base.read_bounded(Path(o.adb), base.METADATA_BYTES) != o.adb_before
            or any(base.read_bounded(args.source / name, base.SOURCE_BYTES) != raw for name, raw in sources.items())
            or any(base.read_bounded(args.base_report.parent / "artifacts" / name,
                                     base.SOURCE_BYTES if name.endswith(".hepta") else base.IMAGE_BYTES) != raw
                   for name, raw in incoming.items())):
        raise ValueError("complete source, controller or predecessor relation changed")
    o.check_remote("OWNER", o.nonce)
    o.shell("remove-owned-directory", ["rm", "-r", o.device])
    o.shell("removed-directory-control", ["test", "-e", o.device], expected=1)
    o.report.update(passed=True, source_identity_after=expected, device_after=after,
                    retained_target_files=o.files, target_private_directory_removed=True,
                    real_codegen_mutation={"D1": base.pin(generations[0][0]), "D2": base.pin(generations[1][0]),
                                          "D3": base.pin(generations[2][0]), "D1_differs_D2": True,
                                          "D2_equals_D3": True, "actual_stack_bytes": [64, 80, 80]},
                    two_generation_restoration=True, changed_codegen_program_semantics_preserved=True,
                    full_before_after_input_equality=True, emulator_used=False,
                    target_core_json_construction=True, target_core_json_executed=True,
                    target_core_json_executable=base.pin(cli), native_core_json_negative_controls=4,
                    target_machine_code_and_packaging_owners="actual native HIA processes",
                    host_codegen_or_linker_used=False, installed_service_qualified=False, full_cold_qualified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--base-report", type=Path, required=True)
    parser.add_argument("--base-report-sha256", required=True)
    parser.add_argument("--adb", type=Path, required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.source = args.source.resolve(strict=True)
    args.base_report = args.base_report.resolve(strict=True)
    if (not re.fullmatch("[0-9a-f]{40}", args.source_commit) or not re.fullmatch("[0-9a-f]{40}", args.source_tree)
            or not re.fullmatch("[0-9a-f]{64}", args.base_report_sha256)
            or not re.fullmatch("[A-Za-z0-9_.:-]{1,96}", args.serial)):
        parser.error("complete source/report pins and explicit device serial required")
    if source_identity(args.source) != {"commit": args.source_commit, "tree": args.source_tree, "worktree_clean": True}:
        raise ValueError("source identity failed before loading its standard-library observer")
    sys.path.insert(0, str(args.source))
    from tools import qualify_hia_aarch64_android_selfbootstrap as base
    report = {"schema": "hepta.hia.aarch64-target-codegen-closure.v1", "passed": False,
              "scope": "ACTUAL_ANDROID_CODEGEN_AND_CORE_JSON_CONSTRUCTION_ONLY",
              "automatic_retries": 0, "unknown_effect": False, "commands": [], "native_invocations": [],
              "started_unix_ns": time.time_ns(), "whole_work_seconds": 600,
              "full_cold_qualified": False, "installed_service_qualified": False, "MCP_qualified": False}
    observer = base.Observer(args, report)
    try:
        qualify(observer, args, base)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), retained_target_files=observer.files,
                      private_directory_retained_after_failure=observer.device_created)
    report.update(elapsed_seconds=time.monotonic() - observer.started, completed_unix_ns=time.time_ns())
    base.emit(observer.output / "REPORT.json", base.canonical(report))
    print(json.dumps({key: report[key] for key in ("passed", "scope", "elapsed_seconds", "error") if key in report}), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
