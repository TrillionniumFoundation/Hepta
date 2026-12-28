#!/usr/bin/env python3
"""One source-bound Android hardware word-memory/checked-integer qualification.

The explicit Android producer emits the objects. Clang/LLD construct only the
independent finite consumers. The original scalar gate and word fixtures are
unchanged. This finite hosted result is not a Bionic/JNI/App, selfhost, complete
language, FP/SIMD, backend-refinement or detached-descendant containment claim.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sys
import time

MODULE_STARTED = time.monotonic()
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.qualify_hia_android_arm64_scalar import (
    WHOLE_SECONDS, CLEANUP_RESERVE_SECONDS, complete_source_snapshot, pinned_tools,
    require_shell_v2_feature,
)
from tools.qualify_hia_macos_arm64_scalar import file_hash
from tools.hia_android_word_fixtures import (
    canonical, fixture_files, observed_caller, scenarios, wrappers,
)
from tools.hia_android_word_elf import linked_text

SUPPORT = (
    "hepta/hia_android_arm64_direct.py", "hepta/hia_program_aarch64_direct.py",
    "hepta/hia_native_aarch64_byte_abi.py", "hepta/hia_machine_aarch64_direct.py",
    "tools/qualify_hia_android_arm64_word_memory.py", "tools/hia_android_word_fixtures.py",
    "tools/hia_android_word_elf.py", "tools/android_arm64_word_observer.c",
    "tools/android_arm64_word_link.ld", "tools/android_arm64_scalar_observer.S",
    "tools/hia_aarch64_word_memory_fixtures.py", "tools/hia_word_memory_cases.py",
    "tools/hia_aarch64_main_fixtures.py", "tools/qualify_hia_program.py",
    "tools/hia_linux_proc_maps.h", "tools/hia_linux_proc_maps_controls.c",
)


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_ANDROID_WORD_QUALIFICATION: " + message)


def validate_observer(output, spec, text, address):
    lines = output.splitlines()
    require(len(lines) >= 7, "complete finite observer output")
    mappings = []
    for phase, offset in (("before", 0), ("after", len(lines) - 2)):
        row = lines[offset].split()
        require(len(row) == 8 and row[:3] == ["mapping", "0", phase]
                and all(re.fullmatch(r"[0-9a-f]{16}", part) for part in row[3:7])
                and row[7] == "r-xp", "ordinary complete RX private mapping")
        actual, length, low, high = (int(part, 16) for part in row[3:7])
        require(actual == address and length == len(text) and 0 < low <= actual < high
                and actual + length <= high <= (1 << 64) - 1, "whole linked HIA text actually mapped RX")
        require(lines[offset + 1] == "text 0 " + phase + " " + text.hex(),
                "actual loaded HIA bytes equal independently relocated linked bytes")
        mappings.append(row[3:])
    require(mappings[0] == mappings[1], "same actual whole text/mapping before and after")
    body = lines[2:-2]
    expected, cursor = spec["expected_lines"], 0
    for index, case in enumerate(spec["rows"]):
        require(cursor < len(body) and body[cursor] == "enter " + str(index), "exact native call entry order")
        cursor += 1
        if not spec["trap"]:
            require(cursor < len(body), "complete normal-return ABI observation")
            words = body[cursor].split()
            require(len(words) == 18 and words[:2] == ["abi", str(index)]
                    and all(re.fullmatch(r"[0-9a-f]{16}", word) for word in words[2:]),
                    "all sixteen observed integer ABI values")
            observed = [int(word, 16) for word in words[2:]]
            require(observed[0] == (int(case["expected"]) & ((1 << 64) - 1))
                    and observed[1] == observed[2] and observed[1] % 16 == 0
                    and observed[14] == observed[15], "actual normalized x0, restored SP and unchanged x18")
            require(observed[3:14] == [0x13579bdf24680000 | r for r in range(19, 30)],
                    "all x19-x29 integer callee-saved registers preserved")
            cursor += 1
        require(cursor < len(body) and body[cursor] == expected[index], "unchanged original semantic oracle")
        cursor += 1
    require(body[cursor:] == expected[len(spec["rows"]):], "exact original allocation/resource counters")
    return {
        "calls": len(spec["rows"]), "normal_return_abi_observations": 0 if spec["trap"] else len(spec["rows"]),
        "native_abort_observed": bool(spec["trap"]), "reference_trap_kind": spec.get("trap_kind"),
        "actual_loaded_text_equal_before_after": True, "whole_text_rx_private_observed": True,
        "original_semantic_and_resource_assertions_retained": True,
        "trap_return_abi_claimed": False, "fp_simd_or_whole_abi_proved": False,
    }


class Run:
    def __init__(self, args):
        self.args = args
        self.started, self.deadline = MODULE_STARTED, MODULE_STARTED + WHOLE_SECONDS
        self.report = {
            "schema": "hepta.hia.android-arm64-word-native-qualification.v1", "status": "STARTED",
            "mode": "android-arm64-direct-object-hosted", "source_root": str(ROOT),
            "target": "aarch64-linux-android", "operator_python": sys.version,
            "operator_platform": platform.platform(), "whole_timeout_seconds": WHOLE_SECONDS,
            "cleanup_reserved_within_whole_seconds": CLEANUP_RESERVE_SECONDS,
            "command_cleanup_timeout_seconds": 3,
            "whole_deadline_includes": ["source", "fixtures", "tools", "device_identity", "build", "execution", "collection", "cleanup"],
            "commands": [], "builds": [], "scenarios": [], "native_requests": 0, "native_invocations": 0,
            "device_directory": args.device_directory, "device_directory_created": False,
            "device_directory_creation_unknown": False, "device_cleanup_confirmed": False,
            "device_execution_terminal_observed": False, "emulator_used": False,
            "device_cleanup_scope": "only known-created finite files and directories; process retirement not inferred",
            "self_hosted": False, "mcp_producer": False, "whole_release_qualified": False,
            "bionic_jni_or_app_delivery_qualified": False, "detached_descendant_containment": False,
            "backend_refinement_proved": False, "benchmark": False,
        }

    def save(self):
        self.report["wall_seconds"] = time.monotonic() - self.started
        (self.args.output / "summary.json").write_bytes(canonical(self.report))

    def remaining(self):
        available = self.deadline - time.monotonic()
        require(available > 0, "original whole qualification deadline expired")
        return available

    def capture(self, label, command, timeout, *, cwd=None, private=False, cleanup=False):
        from hepta.clang_capture import run_bounded
        reserve = 0 if cleanup else CLEANUP_RESERVE_SECONDS
        effective = min(timeout, self.remaining() - reserve - 3)
        require(effective > 0, "original budget must cover command and cleanup")
        row = {"label": label, "argv": command, "cwd": str(cwd or self.args.output),
               "declared_timeout_seconds": timeout, "effective_timeout_seconds": effective,
               "status": "STARTED", "identity_output_omitted": private, "cleanup_phase": cleanup}
        self.report["commands"].append(row)
        self.save()
        start, out, err = time.monotonic(), b"", b""
        try:
            result = run_bounded(command, cwd=cwd or self.args.output, timeout=effective,
                                 stdout_limit=1024 * 1024, stderr_limit=65536)
            out = result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
            err = result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
            row.update(returncode=result.returncode, stdout_total_bytes=len(out), stderr_total_bytes=len(err), status="COMPLETED")
            require(time.monotonic() - start <= effective, "command exceeded its original budget: " + label)
            self.remaining()
            require(result.returncode == 0, "command failed: " + label)
            if label.startswith("native-"):
                require(not err, "native observer stderr must be empty")
            return result.stdout
        except BaseException as error:
            failure = getattr(error, "capture", None)
            if failure is not None:
                out, err = failure.stdout, failure.stderr
                row.update(returncode=failure.returncode, stdout_total_bytes=failure.stdout_total_bytes,
                           stderr_total_bytes=failure.stderr_total_bytes)
            row.update(status="REJECTED", error=type(error).__name__ + ": " + str(error),
                       capture_error=getattr(error, "capture_error", None))
            raise
        finally:
            row["wall_seconds"] = time.monotonic() - start
            for stream, raw in (("stdout", out), ("stderr", err)):
                retained = b"[device identity bytes deliberately omitted]\n" if private else raw
                (self.args.output / (label + "." + stream)).write_bytes(retained)
                row[stream + "_original_prefix_sha256"] = sha256(raw).hexdigest()
                row[stream + "_original_prefix_bytes"] = len(raw)
                row[stream + "_retained_sha256"] = sha256(retained).hexdigest()
                row[stream + "_retained_bytes"] = len(retained)
            self.save()

    def device_binding(self, phase, *, cleanup=False):
        raw = self.capture("device-" + phase + "-list", [self.adb, "devices", "-l"], 5, private=True, cleanup=cleanup)
        online = [line.split() for line in raw.splitlines() if len(line.split()) >= 2 and line.split()[1] == "device"]
        require(len(online) == 1 and "transport_id:" + str(self.transport) in online[0], "same unique authorized online device")
        boot = self.capture("device-" + phase + "-boot", self.device +
                            ["shell", "cat", "/proc/sys/kernel/random/boot_id"], 5, private=True, cleanup=cleanup).strip()
        fingerprint = self.capture("device-" + phase + "-build", self.device +
            ["shell", "getprop", "ro.build.fingerprint"], 5, private=True, cleanup=cleanup).strip()
        digest = sha256((online[0][0] + "\0" + boot + "\0" + fingerprint).encode()).hexdigest()
        require(digest == self.tool_manifest["device"]["binding_sha256"], "exact pre-observed boot/build binding")
        return {"binding_sha256": digest, "transport_id": self.transport, "serial_exposed": False,
                "properties": self.tool_manifest["device"]["properties"]}

    def build(self, specs):
        from hepta.hia_android_arm64_direct import emit_android_arm64_direct_object, IMPORTS
        from hepta.hia_core_api import build_core
        from hepta.hia_program import verify_program
        common = self.args.output / "common"
        common.mkdir()
        copies = {"observer.c": "android_arm64_word_observer.c", "observer.S": "android_arm64_scalar_observer.S",
                  "link.ld": "android_arm64_word_link.ld", "hia_linux_proc_maps.h": "hia_linux_proc_maps.h",
                  "hia_linux_proc_maps_controls.c": "hia_linux_proc_maps_controls.c"}
        for target, source in copies.items():
            (common / target).write_bytes((ROOT / "tools" / source).read_bytes())
        controls = common / "mapping-parser-controls"
        self.capture("compile-mapping-parser-controls", [self.clang, "--target=x86_64-linux-gnu", "-std=c11", "-O2",
            "-Wall", "-Wextra", "-Werror", "hia_linux_proc_maps_controls.c", "-o", str(controls)], 35, cwd=common)
        require(self.capture("mapping-parser-controls", [str(controls)], 5) == "HIA_PROC_MAPS_CONTROLS_PASS 24\n",
                "all original operator-host C procfs parser controls")
        self.report["mapping_parser_controls"] = {"cases": 24, "scope": "operator-host C controls, not Android execution"}
        cflags = ["--target=aarch64-linux-android", "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding",
                  "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie", "-fno-asynchronous-unwind-tables",
                  "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror", "-std=c11"]
        self.capture("compile-observer", [self.clang, *cflags, "-c", "observer.c", "-o", "observer-c.o"], 35, cwd=common)
        self.capture("compile-observer-assembly", [self.clang, "--target=aarch64-linux-android", "-c",
            "observer.S", "-o", "observer-s.o"], 35, cwd=common)
        (self.args.output / "objects").mkdir()
        (self.args.output / "cases").mkdir()
        (self.args.output / "bin").mkdir()
        cache, texts, executable_hashes = {}, {}, {}
        for index, spec in enumerate(specs):
            self.remaining()
            raw = canonical(spec["document"])
            key = sha256(raw + canonical(spec["foreign"])).hexdigest()
            if key not in cache:
                folder = self.args.output / "objects" / key
                folder.mkdir()
                image = emit_android_arm64_direct_object(verify_program(raw), foreign_buffer_exports=spec["foreign"])
                receipt = build_core(raw, folder / "core.o", backend="android-arm64-direct-object-hosted",
                                     foreign_buffer_exports=spec["foreign"])
                require((folder / "core.o").read_bytes() == image.object_bytes
                        and receipt["target"] == "aarch64-linux-android", "public Android builder equals direct selector")
                (folder / "core.json").write_bytes(raw)
                (folder / "receipt.json").write_bytes(canonical(receipt))
                (folder / "wrappers.c").write_text(wrappers(spec["document"], spec["foreign"]))
                self.capture("compile-wrappers-" + str(len(cache)), [self.clang, *cflags, "-c", "wrappers.c",
                    "-o", "wrappers.o"], 35, cwd=folder)
                cache[key] = (image, folder)
                self.report["builds"].append({"key": key, "receipt": receipt})
            image, object_folder = cache[key]
            folder = self.args.output / "cases" / spec["name"]
            folder.mkdir()
            (folder / "core.o").write_bytes(image.object_bytes)
            caller, definitions = observed_caller(spec)
            (folder / "caller.original.c").write_text(spec["caller"])
            (folder / "caller.c").write_text(caller)
            self.capture("compile-caller-" + str(index), [self.clang, *cflags, *definitions,
                "-c", "caller.c", "-o", "caller.o"], 35, cwd=folder)
            executable = self.args.output / "bin" / (spec["name"] + ".elf")
            self.capture("link-" + str(index), [self.linker, "-m", "aarch64linux", "-static", "-z", "noexecstack",
                "-z", "max-page-size=65536", "-T", str(common / "link.ld"), "core.o", "caller.o",
                str(common / "observer-c.o"), str(common / "observer-s.o"), str(object_folder / "wrappers.o"),
                "-o", str(executable)], 45, cwd=folder)
            final = executable.read_bytes()
            text, identity = linked_text(image.object_bytes, final, exports=image.exports, imports=IMPORTS)
            texts[spec["name"]] = (text, identity["text_address"])
            executable_hashes[spec["name"] + ".elf"] = sha256(final).hexdigest()
            self.report["scenarios"].append({"name": spec["name"], "core_sha256": image.core_sha256,
                "object_sha256": image.sha256, "binary_sha256": sha256(final).hexdigest(),
                "linked_text_sha256": sha256(text).hexdigest(), "link_observation": identity,
                "original_caller_sha256": sha256(spec["caller"].encode()).hexdigest(),
                "observed_caller_sha256": sha256(caller.encode()).hexdigest(),
                "cases": len(spec["rows"]), "trap": spec["trap"], "observation": None})
            self.save()
        return texts, executable_hashes

    def execute(self):
        args, report = self.args, self.report
        self.save()
        targets = []
        try:
            source_raw, tools_raw = args.source_manifest.read_bytes(), args.tool_device_manifest.read_bytes()
            source_manifest, self.tool_manifest = json.loads(source_raw), json.loads(tools_raw)
            require(all(name in source_manifest for name in SUPPORT), "complete current Android producer/observer sources")
            before = complete_source_snapshot(ROOT, source_manifest, args.source_tree, self.deadline - CLEANUP_RESERVE_SECONDS)
            require(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v for k, v in os.environ.items()),
                    "explicit hosted production route without native helper selections")
            specs = scenarios()
            frozen = fixture_files(specs)
            require(set(path.name for path in args.fixtures.iterdir()) == set(frozen)
                    and all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()),
                    "same complete original word and arithmetic fixture bytes")
            report.update(source_before=before, source_manifest_sha256=sha256(source_raw).hexdigest(),
                tool_device_manifest_sha256=sha256(tools_raw).hexdigest(),
                fixture_sha256={name: sha256(raw).hexdigest() for name, raw in frozen.items()},
                tools_before=pinned_tools(self.tool_manifest), tools_binary_hash_scope=self.tool_manifest["tools_binary_hash_scope"])
            self.clang, self.linker, self.adb = (report["tools_before"][key]["invocation_path"] for key in ("clang", "linker", "adb"))
            self.transport = self.tool_manifest["device"]["transport_id"]
            require(type(self.transport) is int and self.transport > 0, "explicit observed transport")
            self.device = [self.adb, "-t", str(self.transport)]
            report["device_before"] = self.device_binding("before")
            report["device_features"] = require_shell_v2_feature(self.capture("device-features", self.device + ["features"], 5))
            for key, expected in self.tool_manifest["device"]["properties"].items():
                require(re.fullmatch(r"[a-z0-9_.]+", key) is not None, "ordinary declared Android property")
                actual = self.capture("device-property-" + key, self.device + ["shell", "getprop", key], 5).strip()
                require(actual == expected, "same pre-observed Android hardware property")
            require(self.tool_manifest["device"]["properties"].get("ro.product.cpu.abi") == "arm64-v8a", "actual Android arm64 ABI")
            qemu = self.capture("device-qemu-property", self.device + ["shell", "getprop", "ro.kernel.qemu"], 5).strip()
            hardware = self.capture("device-hardware-property", self.device + ["shell", "getprop", "ro.hardware"], 5).strip()
            require(qemu in ("", "0") and hardware and not any(word in hardware.lower() for word in ("ranchu", "goldfish", "qemu")),
                    "pre-observed physical phone without Android emulator markers")
            report["device_hardware_observation"] = {"ro.kernel.qemu": qemu, "ro.hardware": hardware}
            report["clang_version"] = self.capture("clang-version", [self.clang, "--version"], 5)
            report["linker_version"] = self.capture("linker-version", [self.linker, "--version"], 5)
            texts, hashes = self.build(specs)
            artifact_names = sorted(path.relative_to(args.output).as_posix() for directory in ("common", "objects", "cases", "bin")
                                    for path in (args.output / directory).rglob("*") if path.is_file())
            report["artifacts_before"] = {name: file_hash(args.output / name) for name in artifact_names}
            targets = [args.device_directory + "/bin/" + name for name in hashes]
            report["device_directory_creation_unknown"] = True
            self.capture("device-mkdir", self.device + ["shell", "mkdir", "-m", "700", args.device_directory], 5)
            report.update(device_directory_created=True, device_directory_creation_unknown=False)
            self.save()
            self.capture("device-push", self.device + ["push", str(args.output / "bin"), args.device_directory + "/bin"], 15)
            self.capture("device-chmod", self.device + ["shell", "chmod", "700", *targets], 5)
            def device_artifacts(phase):
                lines = self.capture("device-" + phase + "-sha256", self.device + ["shell", "sha256sum", *targets], 5).splitlines()
                expected = [[digest, args.device_directory + "/bin/" + name] for name, digest in hashes.items()]
                require([line.split() for line in lines] == expected, "all complete device executable bytes")
                return hashes
            report["device_artifacts_before"] = device_artifacts("before")
            report["observer_own_resource_limits"] = {"cpu_seconds": 10, "stack_bytes": 8388608, "core_bytes": 0,
                "wall_alarm_seconds": 20, "set_and_readback_required": True}
            report["native_transport"] = "separate adb shell -T requests; shell-v2 remote exit status, no PTY"
            for index, spec in enumerate(specs):
                report["native_requests"] += 1
                report["native_invocations"] = None
                self.save()
                output = self.capture("native-" + str(index), self.device + ["shell", "-T", targets[index]], 20)
                report["native_invocations"] = index + 1
                observation = validate_observer(output, spec, *texts[spec["name"]])
                report["scenarios"][index]["observation"] = observation
                self.save()
            report["device_execution_terminal_observed"] = True
            report["device_artifacts_after"] = device_artifacts("after")
            report["status"] = "OBSERVATIONS_COMPLETE"
        except BaseException as error:
            report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        finally:
            if report["device_directory_created"]:
                report["cleanup_status"] = "STARTED"
                try:
                    report["device_after"] = self.device_binding("cleanup", cleanup=True)
                    self.capture("device-remove-own-files", self.device + ["shell", "rm", "-f", *targets], 5, cleanup=True)
                    # If adb push failed, the known-owned bin may not exist.
                    # Never recurse or remove anything beyond the named files.
                    binary_dir = args.device_directory + "/bin"
                    self.capture("device-remove-own-bin", self.device + ["shell", "if [ -d " + binary_dir
                        + " ]; then rmdir " + binary_dir + "; fi"], 5, cleanup=True)
                    self.capture("device-remove-own-directory", self.device + ["shell", "rmdir", args.device_directory], 5, cleanup=True)
                    report.update(device_cleanup_confirmed=True, cleanup_status="CONFIRMED")
                except BaseException as error:
                    report.update(status="FAIL", cleanup_status="NOT_CONFIRMED", cleanup_error=type(error).__name__ + ": " + str(error))
            else:
                report["cleanup_status"] = "NOT_OWNED_CREATION_UNKNOWN" if report["device_directory_creation_unknown"] else "NOT_CREATED"
            if report["status"] == "OBSERVATIONS_COMPLETE":
                try:
                    after = complete_source_snapshot(ROOT, source_manifest, args.source_tree, self.deadline)
                    report.update(source_after=after, tools_after=pinned_tools(self.tool_manifest),
                                  artifacts_after={name: file_hash(args.output / name) for name in artifact_names})
                    require(before == after and report["tools_before"] == report["tools_after"]
                            and report["artifacts_before"] == report["artifacts_after"], "complete source/tools/artifacts remain stable")
                    require(args.source_manifest.read_bytes() == source_raw and args.tool_device_manifest.read_bytes() == tools_raw,
                            "same frozen input manifests")
                    require(set(path.name for path in args.fixtures.iterdir()) == set(frozen)
                            and all((args.fixtures / name).read_bytes() == raw for name, raw in frozen.items()), "same complete fixture bytes after execution")
                    require(report["device_cleanup_confirmed"] and report["native_invocations"] == 48, "every requested native terminal and cleanup observed")
                    self.remaining()
                    report.update(status="PASS", source_files_stable=True, fixtures_stable=True,
                        cases=720, normal_return_abi_observations=675, native_abort_observations=45,
                        word_owned_cases=186, word_borrowed_cases=240, word_bounds_cases=40,
                        arithmetic_result_cases=249, arithmetic_trap_cases=5,
                        source_tests_executed=0, loaded_mapping_permissions_observed=True)
                except BaseException as error:
                    report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
            self.save()
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--tool-device-manifest", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device-directory", required=True)
    args = parser.parse_args(argv)
    require(sys.dont_write_bytecode, "Python -B preserves the exact source tree")
    require(sys.platform == "linux" and platform.machine() == "x86_64", "actual Linux x86-64 operator host")
    args.output, args.fixtures = args.output.resolve(), args.fixtures.resolve()
    require(not args.output.is_relative_to(ROOT) and not args.fixtures.is_relative_to(ROOT), "evidence and fixtures outside exact source")
    require(re.fullmatch(r"/data/local/tmp/hepta-hia-android-word-[a-z0-9-]{16,64}", args.device_directory), "one explicit private device directory")
    args.output.mkdir(parents=True, exist_ok=False)
    report = Run(args).execute()
    print(json.dumps({"status": report["status"], "summary": str(args.output / "summary.json"),
        "native_invocations": report["native_invocations"], "wall_seconds": report["wall_seconds"],
        "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
