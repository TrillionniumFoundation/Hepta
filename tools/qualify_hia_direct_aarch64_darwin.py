#!/usr/bin/env python3
"""Prepare direct Darwin objects and run a physical-Mac execution component.

The Mac execution scope is explicit: macOS rejects the Linux RLIMIT_AS control.
CPU and wall limits remain enforced; peak RSS is observed and checked, never
reported as an enforced address-space limit. This command cannot grant iOS
signing, installation, mobile execution or network-recovery qualification.
"""
from __future__ import annotations

import argparse
import base64
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import signal
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    "hepta/hia_machine_aarch64.py", "hepta/hia_machine_aarch64_elf.py",
    "hepta/hia_program_aarch64_native.py", "hepta/hia_aarch64_elf.py",
    "hepta/hia_machine_aarch64_memory.py", "hepta/hia_program_aarch64_memory.py",
    "hepta/hia_machine_aarch64_macho.py", "hepta/hia_program_aarch64_darwin.py",
    "hepta/hia_schema.py", "hepta/hia_program.py", "hepta/hia_capability_flow.py",
    "hepta/hia_opcodes.py", "hepta/hia_json_preflight.py", "hepta/hia_json_decode.py",
    "hepta/hia_agent_assembly.py", "tests/test_hia_core_workspace_pipeline.py",
    "examples/hia_bootstrap/sha256.hepta", "tools/generate_hia_sha256.py",
    "tools/generate_hia_cli_discovery_json.py", "tools/hia_selfhost_bulk.py",
    "tools/hia_direct_apple_harness.c", "tools/qualify_hia_direct_aarch64_darwin.py",
    "tools/build_hia_direct_ios_app.py", "tests/test_hia_program_aarch64_darwin.py",
    "tools/hia_apple_lan_transport.h", "tools/hia_apple_lan_transport.m",
    "tools/qualify_hia_direct_ios_caller.py", "tools/hia_apple_lan_client.py",
)
REQUESTS = tuple({"id": "sha-" + str(n), "byte": (19 * n + 97) & 255, "size": n}
                 for n in (0, 3, 55, 56, 64, 119, 120, 127, 128, 129, 1024))


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def _git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise ValueError("exact Git source unavailable: " + result.stderr.strip())
    return result.stdout.strip()


def prepare(output):
    if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
    from tests.test_hia_core_workspace_pipeline import sha256_project
    from hepta.hia_program_aarch64_darwin import emit_aarch64_darwin_object, MACOS_TARGET, IOS_TARGET
    from hepta.hia_machine_aarch64_macho import inspect_object
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("prepared evidence must be outside the exact checkout")
    if _git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("preparation requires a clean exact source tree")
    source = {"commit": _git("rev-parse", "HEAD"), "tree": _git("rev-parse", "HEAD^{tree}")}
    inputs = {name: (ROOT / name).read_bytes() for name in SOURCE_FILES}
    output.mkdir(parents=True, exist_ok=False)
    files, objects = {}, []
    def put(name, raw):
        (output / name).write_bytes(raw)
        files[name] = {"bytes": len(raw), "sha256": digest(raw)}
    for version in (8, 9):
        workspace, core = sha256_project(word_memory=(version == 9))
        put("core-v" + str(version) + ".json", core.canonical_bytes)
        put("workspace-v" + str(version) + ".json", canonical(workspace))
        for platform_name, target in (("macos", MACOS_TARGET), ("ios", IOS_TARGET)):
            image = emit_aarch64_darwin_object(core, target=target)
            name = "sha-v" + str(version) + "-" + platform_name + ".o"
            metadata = {"name": name, "version": version, "core_sha256": image.core_sha256,
                "input_sha256": image.input_sha256, "implementation_sha256": image.implementation_sha256,
                "object_sha256": image.sha256, "object_bytes": len(image.object_bytes),
                "text_sha256": digest(image.text_bytes), "text_bytes": len(image.text_bytes),
                "target": target, "exports": image.exports, "symbols": image.symbols,
                "relocations": image.relocations, "frames": image.function_frames,
                "inspection": inspect_object(image.object_bytes, target=target)}
            put(name, image.object_bytes); put(name + ".json", canonical(metadata)); objects.append(metadata)
    put("requests.json", canonical(REQUESTS))
    for name, source_name in (
            ("harness.c", "tools/hia_direct_apple_harness.c"),
            ("run_darwin.py", "tools/qualify_hia_direct_aarch64_darwin.py"),
            ("build_ios_app.py", "tools/build_hia_direct_ios_app.py"),
            ("hia_apple_lan_transport.h", "tools/hia_apple_lan_transport.h"),
            ("hia_apple_lan_transport.m", "tools/hia_apple_lan_transport.m"),
            ("apple_receipt.py", "tools/qualify_hia_direct_ios_caller.py"),
            ("apple_lan_client.py", "tools/hia_apple_lan_client.py")):
        put(name, inputs[source_name])
    if source["commit"] != _git("rev-parse", "HEAD") or _git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Git source changed during preparation")
    if any((ROOT / name).read_bytes() != raw for name, raw in inputs.items()):
        raise ValueError("source bytes changed during object emission")
    manifest = {"schema": "hepta.hia.direct-apple-prepared.v2", "source": source,
                "source_sha256": {name: digest(raw) for name, raw in inputs.items()},
                "files": files, "objects": objects, "clean_before": True, "clean_after": True,
                "target_emission": {"llvm": False, "assembler": False, "external_linker": False,
                                    "hosted_backend": True},
                "ios_execution_qualified": False, "network_recovery_qualified": False}
    raw = canonical(manifest); (output / "manifest.json").write_bytes(raw)
    return {"status": "PREPARED_NOT_EXECUTED", "manifest_sha256": digest(raw), "source": source,
            "output": str(output), "objects": len(objects)}


def read_bundle(bundle, expected):
    bundle = Path(bundle).resolve()
    raw = (bundle / "manifest.json").read_bytes()
    if len(expected) != 64 or digest(raw) != expected:
        raise ValueError("the exact prepared manifest pin differs")
    manifest = json.loads(raw)
    if manifest["schema"] != "hepta.hia.direct-apple-prepared.v2":
        raise ValueError("unreviewed prepared schema")
    required = {"requests.json", "harness.c", "run_darwin.py", "build_ios_app.py",
                "hia_apple_lan_transport.h", "hia_apple_lan_transport.m",
                "apple_receipt.py", "apple_lan_client.py"}
    required |= {"core-v" + str(v) + ".json" for v in (8, 9)}
    required |= {"workspace-v" + str(v) + ".json" for v in (8, 9)}
    names = {"sha-v" + str(v) + "-" + p + ".o" for v in (8, 9) for p in ("macos", "ios")}
    required |= names | {n + ".json" for n in names}
    if (set(manifest["files"]) != required or len(manifest["objects"]) != 4
            or {r["name"] for r in manifest["objects"]} != names):
        raise ValueError("complete prepared file inventory differs")
    files = {}
    for name in sorted(required):
        raw = (bundle / name).read_bytes(); pin = manifest["files"][name]
        if len(raw) != pin["bytes"] or digest(raw) != pin["sha256"]:
            raise ValueError("prepared file changed: " + name)
        files[name] = raw
    if files["run_darwin.py"] != Path(__file__).read_bytes():
        raise ValueError("executing component reader differs from the prepared source")
    if json.loads(files["requests.json"]) != list(REQUESTS):
        raise ValueError("frozen eleven-request inventory differs")
    for metadata in manifest["objects"]:
        if json.loads(files[metadata["name"] + ".json"]) != metadata:
            raise ValueError("object metadata differs from manifest")
        if digest(files[metadata["name"]]) != metadata["object_sha256"]:
            raise ValueError("direct object identity differs")
        if digest(files["core-v" + str(metadata["version"]) + ".json"]) != metadata["core_sha256"]:
            raise ValueError("complete Core input differs")
    return manifest, files


def validate_loaded_payload(binary, original_object, metadata, observed=None):
    """Independently match final linked text and each external BL to its import."""
    import struct
    from hashlib import sha256
    def require(ok, message):
        if not ok: raise ValueError("loaded Mach-O: " + message)
    require(type(binary) is bytes and len(binary) >= 32, "missing final file")
    header = struct.unpack_from("<IiiIIIII", binary)
    require(header[0:3] == (0xFEEDFACF, 0x0100000C, 0) and header[3] == 2,
            "final arm64 Mach-O header")
    ncmds, commands_bytes = header[4:6]
    require(ncmds <= 4096 and commands_bytes <= len(binary) - 32, "command bounds")
    cursor, sections, rx_sections, symtab, dynamic, build = 32, [], [], None, None, None
    for _ in range(ncmds):
        require(cursor + 8 <= 32 + commands_bytes, "short command")
        command, size = struct.unpack_from("<II", binary, cursor)
        require(size >= 8 and size <= 32 + commands_bytes - cursor, "command extent")
        if command == 0x19:
            require(size >= 72, "short segment")
            segment = struct.unpack_from("<II16sQQQQiiII", binary, cursor)
            require(size == 72 + segment[9] * 80, "section inventory")
            for n in range(segment[9]):
                section = struct.unpack_from("<16s16sQQIIIIIIII", binary, cursor + 72 + n * 80)
                sections.append(section)
                if segment[2].rstrip(b"\0") == b"__TEXT" and segment[7:9] == (5, 5):
                    rx_sections.append(section)
        elif command == 0x32:
            require(size >= 24 and build is None, "unique platform command")
            build = struct.unpack_from("<6I", binary, cursor)
            require(size == 24 + build[5] * 8, "platform tool inventory")
        elif command == 2:
            require(size == 24 and symtab is None, "symbol command")
            symtab = struct.unpack_from("<6I", binary, cursor)[2:]
        elif command == 11:
            require(size == 80 and dynamic is None, "indirect symbol command")
            dynamic = struct.unpack_from("<20I", binary, cursor)
        cursor += size
    require(cursor == 32 + commands_bytes and symtab is not None and dynamic is not None,
            "complete link metadata")
    require(build is not None and build[2:4] == (metadata["inspection"]["platform"],
            metadata["inspection"]["minimum_os"]), "final target platform/version")
    symoff, count, stroff, strsize = symtab
    require(count <= 1_000_000 and symoff <= len(binary) and count <= (len(binary) - symoff) // 16
            and stroff <= len(binary) and strsize <= len(binary) - stroff, "symbol/string ranges")
    strings, symbols = binary[stroff:stroff + strsize], []
    for n in range(count):
        nameoff, typ, sect, desc, value = struct.unpack_from("<IBBHQ", binary, symoff + 16 * n)
        require(nameoff < len(strings), "name offset")
        stop = strings.find(b"\0", nameoff)
        require(stop >= nameoff, "symbol terminator")
        name = strings[nameoff:stop].decode("ascii")
        symbols.append((name, typ, sect, value))
    def address(name):
        matches = [value for symbol, typ, section, value in symbols if symbol == name and (typ & 14) == 14]
        require(len(matches) == 1, "unique payload anchor " + name)
        return matches[0]
    begin, end = address("___hia_arm_payload_begin"), address("___hia_arm_payload_end")
    require(end > begin and end - begin == metadata["text_bytes"], "final full payload extent")
    containing = [s for s in sections if s[0].rstrip(b"\0") == b"__text"
                  and s[1].rstrip(b"\0") == b"__TEXT"
                  and begin >= s[2] and end <= s[2] + s[3]]
    require(len(containing) == 1, "single final code section")
    section = containing[0]
    require(section in rx_sections, "final payload segment permissions")
    offset = section[4] + begin - section[2]; size = end - begin
    require(offset <= len(binary) and size <= len(binary) - offset, "final payload file extent")
    linked = binary[offset:offset + size]
    original_start = metadata["inspection"]["text_offset"]
    original = original_object[original_start:original_start + metadata["text_bytes"]]
    require(sha256(original_object).hexdigest() == metadata["object_sha256"]
            and sha256(original).hexdigest() == metadata["text_sha256"], "original object identity")
    if observed is not None:
        require(observed.get("readback_before_entry") is True and observed.get("protection") == 5
                and observed.get("payload_vmaddr") == begin and observed.get("payload_file_offset") == offset
                and observed.get("payload_bytes") == size, "actual loaded mapping metadata")
        require(bytes.fromhex(observed["payload_hex"]) == linked, "complete actual loaded bytes")
    relocations = dict(metadata["relocations"])
    require(len(relocations) == len(metadata["relocations"]), "unique author relocation sites")
    indirectoff, indirect_count = dynamic[14:16]
    require(indirectoff <= len(binary) and indirect_count <= (len(binary) - indirectoff) // 4,
            "indirect import table extent")
    stubs = [s for s in sections if s[8] & 255 == 8]
    resolved = []
    for at in range(0, len(original), 4):
        word = struct.unpack_from("<I", linked, at)[0]
        if at not in relocations:
            require(linked[at:at + 4] == original[at:at + 4], "non-relocation instruction changed")
            continue
        require(struct.unpack_from("<I", original, at)[0] == 0x94000000 and word & 0xFC000000 == 0x94000000,
                "external fixup changed instruction kind")
        immediate = word & 0x3FFFFFF
        if immediate & (1 << 25): immediate -= 1 << 26
        target = begin + at + immediate * 4
        candidates = [s for s in stubs if s[2] <= target < s[2] + s[3] and s[10]
                      and (target - s[2]) % s[10] == 0]
        require(len(candidates) == 1, "external branch must target one complete import stub")
        stub = candidates[0]
        index = stub[9] + (target - stub[2]) // stub[10]
        require(index < indirect_count, "stub indirect-symbol index")
        symbol = struct.unpack_from("<I", binary, indirectoff + 4 * index)[0]
        require(symbol < len(symbols) and symbols[symbol][0] == "_" + relocations[at]
                and symbols[symbol][1] & 14 == 0, "external branch import differs")
        resolved.append({"offset": at, "import": relocations[at], "stub_vmaddr": target})
    require(len(resolved) == len(relocations), "complete external relocation inventory")
    return {"payload_bytes": len(linked), "loaded_payload_sha256": sha256(linked).hexdigest(),
            "original_text_sha256": sha256(original).hexdigest(), "resolved_imports": resolved,
            "non_relocation_bytes_unchanged": True,
            "payload_file_offset": offset, "payload_vmaddr": begin,
            "complete_loaded_bytes_equal_final_file": observed is not None}

def refusal_controls(binary, obj, metadata, observed):
    valid = validate_loaded_payload(binary, obj, metadata, observed)
    controls = []
    def refused(name, raw, original, observation):
        try: validate_loaded_payload(raw, original, metadata, observation)
        except (ValueError, KeyError, struct.error):
            controls.append(name); return
        raise AssertionError("final-byte refusal accepted " + name)
    wrong = copy.deepcopy(observed); wrong["protection"] = 7
    refused("writable-live-text", binary, obj, wrong)
    wrong = copy.deepcopy(observed); wrong["readback_before_entry"] = False
    refused("no-before-entry-readback", binary, obj, wrong)
    wrong = copy.deepcopy(observed); wrong["payload_hex"] = wrong["payload_hex"][:-2]
    refused("short-live-readback", binary, obj, wrong)
    changed = bytearray(obj); changed[-1] ^= 1
    refused("different-original-object", binary, bytes(changed), observed)
    offset, size = valid["payload_file_offset"], valid["payload_bytes"]
    changed = bytearray(binary); changed[offset] ^= 1
    wrong = copy.deepcopy(observed); wrong["payload_hex"] = changed[offset:offset + size].hex()
    refused("non-relocation-instruction-substitution", bytes(changed), obj, wrong)
    first = next(row for row in valid["resolved_imports"] if row["import"] == "mmap")
    other = next(row for row in valid["resolved_imports"] if row["import"] == "munmap")
    delta = other["stub_vmaddr"] - (valid["payload_vmaddr"] + first["offset"])
    changed = bytearray(binary)
    struct.pack_into("<I", changed, offset + first["offset"], 0x94000000 | ((delta // 4) & 0x3FFFFFF))
    wrong = copy.deepcopy(observed); wrong["payload_hex"] = changed[offset:offset + size].hex()
    refused("foreign-import-at-reviewed-call-site", bytes(changed), obj, wrong)
    return controls


def _command(output, label, argv, timeout=30):
    started = time.monotonic()
    result = subprocess.run(argv, cwd=output, capture_output=True, timeout=timeout)
    (output / (label + ".stdout")).write_bytes(result.stdout)
    (output / (label + ".stderr")).write_bytes(result.stderr)
    record = {"argv": argv, "returncode": result.returncode, "wall_seconds": time.monotonic() - started,
              "stdout_sha256": digest(result.stdout), "stderr_sha256": digest(result.stderr)}
    (output / (label + ".command.json")).write_bytes(canonical(record))
    if result.returncode:
        raise ValueError(label + " failed: " + result.stderr.decode(errors="replace")[:2000])
    return result


def _target(output, label, argv):
    def limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    started = time.monotonic()
    with (output / (label + ".stdout")).open("wb") as stdout, (output / (label + ".stderr")).open("wb") as stderr:
        process = subprocess.Popen(argv, cwd=output, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                   preexec_fn=limits, start_new_session=True)
        while True:
            pid, status, usage = os.wait4(process.pid, os.WNOHANG)
            if pid: break
            if time.monotonic() - started >= 3:
                os.killpg(process.pid, signal.SIGKILL)
                _, status, usage = os.wait4(process.pid, 0)
                process.returncode = -signal.SIGKILL
                raise ValueError("original three-second target deadline exceeded: " + label)
            time.sleep(0.002)
        process.returncode = os.waitstatus_to_exitcode(status)
    out = (output / (label + ".stdout")).read_bytes(); err = (output / (label + ".stderr")).read_bytes()
    metrics = {"argv": argv, "returncode": process.returncode, "wall_seconds": time.monotonic() - started,
               "user_cpu_seconds": usage.ru_utime, "system_cpu_seconds": usage.ru_stime,
               "darwin_ru_maxrss_bytes": usage.ru_maxrss, "address_space_limit_enforced": False,
               "rss_acceptance_ceiling_bytes": 256 << 20, "stdout_sha256": digest(out),
               "stderr_sha256": digest(err)}
    (output / (label + ".command.json")).write_bytes(canonical(metrics))
    if process.returncode != 0 or err or usage.ru_maxrss > 256 << 20:
        raise ValueError("target execution or observed RSS acceptance failed: " + label)
    return out, metrics


def run_component(bundle, expected, output):
    output = Path(output).resolve(); output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.direct-apple-execution-component.v1", "status": "FAIL",
              "prepared_manifest_sha256": expected, "platform": platform.platform(),
              "machine": platform.machine(), "records": [], "replay": [],
              "claims": {"whole_native_delivery_qualified": False, "darwin_address_space_limit_enforced": False,
                         "ios_signed": False, "ios_installed": False, "ios_executed": False,
                         "network_recovery_qualified": False, "self_hosted_arm_compiler": False,
                         "llvm_business_codegen_used": False}}
    try:
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise ValueError("this component requires a named actual arm64 Mac")
        manifest, files = read_bundle(bundle, expected)
        report["source"] = manifest["source"]
        report["source_sha256"] = manifest["source_sha256"]
        report["hardware_model"] = _command(output, "hardware", ["/usr/sbin/sysctl", "-n", "hw.model"]).stdout.decode().strip()
        report["compiler"] = _command(output, "compiler", ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "--version"]).stdout.decode()
        limit_probe = (
            "import resource,json\n"
            "v=268435456\n"
            "try:\n resource.setrlimit(resource.RLIMIT_AS,(v,v));r={'accepted':True,'after':resource.getrlimit(resource.RLIMIT_AS)}\n"
            "except (ValueError,OSError) as e:r={'accepted':False,'error':type(e).__name__+': '+str(e)}\n"
            "print(json.dumps(r,sort_keys=True))\n")
        report["darwin_address_space_probe"] = json.loads(_command(output, "address-space-limit",
            [sys.executable, "-I", "-S", "-B", "-c", limit_probe]).stdout)
        # This scope never silently promotes an observed-RSS run into a complete
        # hard-address-space qualification, even if another OS release accepts AS.
        for name in ("harness.c", "requests.json"):
            (output / name).write_bytes(files[name])
        images = {}
        for metadata in manifest["objects"]:
            if not metadata["target"].startswith("arm64-apple-macos"): continue
            version = metadata["version"]; obj = files[metadata["name"]]
            object_path = output / metadata["name"]; object_path.write_bytes(obj)
            image = output / ("sha-v" + str(version))
            _command(output, "link-v" + str(version),
                ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "-arch", "arm64", "-mmacosx-version-min=13.0",
                 "-std=c11", "-D_DARWIN_C_SOURCE", "-O2", str(output / "harness.c"), str(object_path), "-o", str(image)])
            _command(output, "signature-v" + str(version), ["/usr/bin/codesign", "--verify", "--strict", str(image)])
            raw = image.read_bytes()
            observed_raw, metrics = _target(output, "loaded-v" + str(version), [str(image), "--inspect"])
            observed = json.loads(observed_raw)
            if observed["digest"] != sha256(b"aaa").hexdigest():
                raise ValueError("loaded inspection did not execute the same complete SHA")
            evidence = validate_loaded_payload(raw, obj, metadata, observed)
            refusals = refusal_controls(raw, obj, metadata, observed)
            images[version] = {"path": image, "bytes": raw, "sha256": digest(raw)}
            report["records"].append({"version": version, "core_sha256": metadata["core_sha256"],
                "object_sha256": metadata["object_sha256"], "final_macho_sha256": digest(raw),
                "final_bytes": len(raw), "loaded_readback": evidence, "negative_controls": refusals,
                "inspection_metrics": metrics})
        for ordinal, version in enumerate((8, 8, 9, 9, 8)):
            selected = images[version]
            selection = {"version": version, "image": selected["path"].name, "sha256": selected["sha256"]}
            (output / "active.json").write_bytes(canonical(selection))
            if (output / "requests.json").read_bytes() != files["requests.json"]:
                raise ValueError("saved requests changed across restart/adoption/rollback")
            results = []
            for request in json.loads((output / "requests.json").read_bytes()):
                if selected["path"].read_bytes() != selected["bytes"]:
                    raise ValueError("installed image changed before a fresh target process")
                raw, metrics = _target(output, "replay-" + str(ordinal) + "-" + request["id"],
                    [str(selected["path"]), str(request["byte"]), str(request["size"])])
                expected_digest = sha256(bytes([request["byte"]]) * request["size"]).digest()
                if raw != expected_digest:
                    raise ValueError("complete saved SHA request differs")
                results.append({**request, "digest": raw.hex(), "metrics": metrics})
            report["replay"].append({"ordinal": ordinal, "selection": selection,
                "saved_requests_sha256": digest(files["requests.json"]), "results": results})
        if any(image["path"].read_bytes() != image["bytes"] for image in images.values()):
            raise ValueError("installed image changed during execution")
        read_bundle(bundle, expected)
        report["status"] = "PASS_EXECUTION_COMPONENT_WITH_ADDRESS_SPACE_LIMIT_HOLD"
        report["complete_sha_requests"] = sum(len(row["results"]) for row in report["replay"])
        report["fresh_target_processes"] = report["complete_sha_requests"] + len(report["records"])
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    (output / "component.json").write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare"); prep.add_argument("--output", required=True, type=Path)
    run = sub.add_parser("run-component")
    run.add_argument("--bundle", required=True, type=Path)
    run.add_argument("--manifest-sha256", required=True)
    run.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "prepare":
        report = prepare(args.output); print(json.dumps(report, sort_keys=True)); return 0
    report = run_component(args.bundle, args.manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in report if key not in {"records", "replay", "source_sha256"}},
                     sort_keys=True))
    return 0 if report["status"] == "PASS_EXECUTION_COMPONENT_WITH_ADDRESS_SPACE_LIMIT_HOLD" else 1


if __name__ == "__main__":
    raise SystemExit(main())
