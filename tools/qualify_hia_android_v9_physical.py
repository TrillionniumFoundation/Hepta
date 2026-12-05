"""Observe the exact original v9 Android package on an explicitly selected device.

All command streams and device/session identities stay in the private output
directory. This observes installation, the original finite native body, actual
loaded bytes, application requests and cold same-id replay. It does not qualify
Wi-Fi recovery, a Linux physical board, iOS, self-hosting or a common MCP release.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import traceback
import zipfile

PACKAGE = "org.hepta.directarm64.v9"
APK = (53801, "1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0")
ELF = (67992, "275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0")
BRIDGE = "1e336e7f46cef9264ea78cb14e10904cb7baa89b6cbce2bb68c103be290dbf19"
PAIRS = ((0, 0), (0, 1), (165, 55), (165, 56), (255, 63),
         (97, 64), (97, 65), (127, 127), (49, 128))


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def unique(rows):
    out = {}
    for key, value in rows:
        need(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def integer(value, low=0, high=(1 << 64) - 1):
    need(type(value) is int and low <= value <= high, "exact bounded integer")
    return value


def validate_native(child, owner, image, binary, byte, size, *, finite=False):
    """Independently join raw native records to the complete inspected ELF."""
    need(type(child) is dict and type(owner) is dict, "native record objects")
    need(child["kind"] == "child" and child["machine"] == "aarch64"
         and owner["kind"] == "owner" and owner["status"] == "PASS_CHILD", "native kinds")
    integer(child["pid"], 1); integer(child["ppid"], 1)
    need(child["pid"] == integer(owner["child_pid"], 1)
         and child["ppid"] == integer(owner["pid"], 1), "actual owner/child identity")
    need(integer(owner["returncode"]) == 0 and owner["timed_out"] is False, "native success")
    for key in ("child_reaped", "observed_echild", "process_group_empty",
                "cleanup_complete", "cleanup_within_deadline"):
        need(owner[key] is True, "original terminal custody: " + key)
    for key in ("kill_attempted", "pid_kill_attempted"):
        need(owner[key] is False, "positive execution required no cancellation")
    need(owner["group_probe_result"] == -3 and owner["wait_errno"] == 0, "empty owned process group")
    need(integer(owner["wall_limit_ns"]) == 3_000_000_000
         and integer(owner["work_limit_ns"]) == 2_750_000_000
         and integer(owner["cleanup_reserve_ns"]) == 250_000_000
         and integer(owner["wall_ns"], 1) <= 3_000_000_000, "original owner limits")
    started = integer(owner["started_ns"], 1)
    need(integer(owner["work_deadline_ns"]) - started == 2_750_000_000
         and integer(owner["overall_deadline_ns"]) - started == 3_000_000_000, "original deadlines")
    need(integer(child["parent_death_signal"]) == 9, "parent death custody")
    for key, expected in (("cpu_limit_seconds", 2), ("address_space_limit_bytes", 268435456),
                          ("core_limit_bytes", 0)):
        values = child[key]
        need(type(values) is list and len(values) == 2
             and all(integer(value) == expected for value in values), "original resource limits")
    need(integer(child["byte"]) == byte and integer(child["size"]) == size
         and child["finite"] is finite, "exact invocation")
    need(child["readback_before_entry"] is True and child["readback_after_entry"] is True
         and child["protection"] == "r-xp", "actual RX observations")
    for key in ("payload_bytes", "payload_vaddr", "payload_file_offset"):
        need(integer(child[key]) == image[key], "exact ELF range: " + key)
    address = integer(child["payload_address"], 1)
    bias = integer(child["load_bias"])
    need(address == bias + image["payload_vaddr"]
         and integer(child["entry_address"], 1) == bias + image["public_entry_vaddrs"]["digest"],
         "actual checked entry")
    start, end = integer(child["mapping_start"], 1), integer(child["mapping_end"], 1)
    need(start <= address and address + image["payload_bytes"] <= end
         and image["payload_file_offset"] == integer(child["mapping_file_offset"]) + address - start,
         "complete loaded mapping extent")
    need(integer(child["inode"], 1) > 0 and integer(child["file_bytes"]) == len(binary)
         and integer(child["mapped_address_space_bytes_before_readback"], 1) <= 268435456,
         "observed executable and address-space bounds")
    at, length = image["payload_file_offset"], image["payload_bytes"]
    expected_payload = binary[at:at + length]
    need(len(expected_payload) == length and sha256(expected_payload).hexdigest() == image["payload_sha256"],
         "complete final ELF payload")
    for field in ("payload_before_hex", "payload_after_hex"):
        encoded = child[field]
        need(type(encoded) is str and len(encoded) == 2 * length
             and re.fullmatch("[0-9a-f]+", encoded) is not None, "complete canonical payload bytes")
        need(bytes.fromhex(encoded) == expected_payload, "actual loaded bytes differ: " + field)
    before, after = child["resource_before"], child["resource_after"]
    need(type(before) is list and type(after) is list and len(before) == len(after) == 5,
         "complete original allocator counters")
    for value in before + after:
        integer(value)
    expected_allocations = 104 if finite else 12 if size else 8
    need(before == [0] * 5 and after[:4] == [expected_allocations, expected_allocations, 0, 0]
         and 0 < after[4] <= 8, "original finite allocator conservation")
    expected_digest = "00" * 32 if finite else sha256(bytes([byte]) * size).hexdigest()
    need(child["digest"] == expected_digest, "complete independent SHA result")
    return {"finite": finite, "native_calls": 36 if finite else 4,
            "loaded_payload_bytes": length, "loaded_payload_sha256": sha256(expected_payload).hexdigest(),
            "original_limits_and_terminal_custody": True, "digest": expected_digest,
            "allocations": expected_allocations, "wall_ns": owner["wall_ns"]}


class Observer:
    def __init__(self, output, adb):
        self.output, self.adb = output, str(Path(adb).resolve(strict=True))
        self.commands, self.serial = [], None
        self.adb_pin = pin(Path(self.adb).read_bytes())

    def run(self, label, args, *, accepted=(0,), seconds=20):
        directory = self.output / "commands" / (f"{len(self.commands):03d}-" + label)
        directory.mkdir(parents=True)
        argv = [self.adb, *(["-s", self.serial] if self.serial else []), *map(str, args)]
        intent = {"label": label, "argv": argv, "seconds": seconds,
                  "started_ns": time.monotonic_ns(), "accepted_returncodes": list(accepted)}
        save(directory / "INTENT.json", intent)
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=True)
        timed_out = False
        try:
            stdout, stderr = process.communicate(timeout=seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate(timeout=3)
        echild = False
        try:
            os.waitpid(process.pid, os.WNOHANG)
        except ChildProcessError:
            echild = True
        (directory / "stdout").write_bytes(stdout); (directory / "stderr").write_bytes(stderr)
        result = {**intent, "elapsed_ns": time.monotonic_ns() - intent["started_ns"],
                  "returncode": process.returncode, "timed_out": timed_out,
                  "terminal_echild": echild, "stdout": pin(stdout), "stderr": pin(stderr)}
        save(directory / "RESULT.json", result)
        self.commands.append(result)
        need(not timed_out and echild and process.returncode in accepted, "command terminal: " + label)
        need(len(stdout) <= 4 << 20 and len(stderr) <= 1 << 20, "complete command stream bound")
        return stdout, stderr

    def app_file(self, name, *, missing=False):
        need(re.fullmatch(r"[A-Za-z0-9_.-]+", name) is not None, "closed app filename")
        out, err = self.run("read-" + name, ["exec-out", "run-as", PACKAGE, "cat", "files/" + name],
                            accepted=(0, 1) if missing else (0,))
        if self.commands[-1]["returncode"] != 0:
            need(missing and b"No such file or directory" in err + out, "specific missing app file")
            return None
        need(not err, "app read stderr")
        return out

    def intent(self, operation, extras=()):
        return self.run("intent-" + operation,
                        ["shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity",
                         "--es", "operation", operation, *extras])

    def result(self, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            raw = self.app_file("latest.json", missing=True)
            if raw is not None:
                value = decode(raw)
                if predicate(value):
                    return value
                need(value.get("status") != "FAIL", "actual app refusal: " + value.get("error", ""))
            time.sleep(0.2)
        raise TimeoutError("original application result was not observed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--device-sha256", required=True)
    parser.add_argument("--request-prefix", required=True)
    args = parser.parse_args(argv)
    need(re.fullmatch("[0-9a-f]{64}", args.device_sha256) is not None, "explicit device identity")
    need(re.fullmatch("[A-Za-z0-9_-]{1,40}", args.request_prefix) is not None, "closed request prefix")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    source = Path(__file__).read_bytes()
    report = {"schema": "hepta.hia.android-v9-physical-observation.v1", "status": "RUNNING",
              "observer_source": pin(source), "device_install_qualified": False,
              "native_execution_qualified": False, "cold_same_request_recovery_qualified": False,
              "wifi_recovery_qualified": False, "common_mcp_release_qualified": False,
              "physical_linux_board_qualified": False, "ios_device_qualified": False}
    observer = None
    try:
        root = args.input.resolve(strict=True)
        apk, binary = (root / "hia-android-v9.apk").read_bytes(), (root / "libhia_sha_v9.so").read_bytes()
        need((len(apk), sha256(apk).hexdigest()) == APK and (len(binary), sha256(binary).hexdigest()) == ELF,
             "exact original built APK and ELF")
        bridge_path = root / "source/tools/hia_android_aarch64_bridge.py"
        need(sha256(bridge_path.read_bytes()).hexdigest() == BRIDGE, "immutable original byte reader")
        spec = importlib.util.spec_from_file_location("original_android_v9_bridge", bridge_path)
        bridge = importlib.util.module_from_spec(spec); spec.loader.exec_module(bridge)
        selected, archive = bridge.original_inputs((root / "original-linux.zip").read_bytes())
        image = bridge.inspect_android(binary, selected["core.o"])
        need(image == decode((root / "image-binding.json").read_bytes()), "fresh full object/ELF binding")
        with zipfile.ZipFile(io.BytesIO(apk)) as package:
            members = {i.filename: package.read(i) for i in package.infolist()}
        app_raw = members["assets/android-manifest.json"]; app = decode(app_raw)
        need(len(members) == 8 and app["package"] == PACKAGE and app["images"] == {"9": image}
             and members["lib/arm64-v8a/libhia_sha_v9.so"] == binary, "whole packaged image relation")
        bundle_hash = sha256(app_raw).hexdigest()
        observer = Observer(args.output, args.adb)
        devices, errors = observer.run("devices", ["devices"])
        need(not errors, "device inventory stderr")
        matches = [parts[0] for line in devices.decode().splitlines()[1:]
                   if len(parts := line.split()) == 2 and parts[1] == "device"
                   and sha256(parts[0].encode()).hexdigest() == args.device_sha256]
        need(len(matches) == 1, "one explicitly authorized connected device")
        observer.serial = matches[0]
        report["private_device_sha256"] = args.device_sha256
        properties = {}
        for key in ("ro.product.model", "ro.product.cpu.abilist", "ro.build.version.sdk", "ro.kernel.qemu"):
            raw, err = observer.run("property", ["shell", "/system/bin/getprop", key])
            need(not err, "property stderr"); properties[key] = raw.decode().strip()
        need(properties["ro.product.cpu.abilist"] == "arm64-v8a"
             and properties["ro.kernel.qemu"] in ("", "0"), "named physical-device candidate ABI")
        report["device_properties"] = properties
        path_raw, _ = observer.run("package-before", ["shell", "pm", "path", PACKAGE], accepted=(0, 1))
        if not path_raw.strip():
            installed, err = observer.run("install", ["install", "-t", "--no-incremental", root / "hia-android-v9.apk"], seconds=120)
            need(installed.strip().endswith(b"Success") and not err, "actual package install")
            report["installation_performed"] = True
        else:
            report["installation_performed"] = False
        path_raw, err = observer.run("package-after", ["shell", "pm", "path", PACKAGE])
        need(not err and len(path_raw.splitlines()) == 1 and path_raw.startswith(b"package:"), "one base APK")
        path = path_raw.decode().strip().removeprefix("package:")
        need(re.fullmatch(r"/data/app/[A-Za-z0-9_./=+~-]+/base\.apk", path) is not None, "closed installed APK path")
        installed_apk, err = observer.run("read-installed-apk", ["exec-out", "cat", path])
        need(not err and installed_apk == apk, "complete installed APK bytes")
        library = str(Path(path).parent / "lib/arm64/libhia_sha_v9.so")
        installed_elf, err = observer.run("read-installed-elf", ["exec-out", "run-as", PACKAGE, "cat", library])
        need(not err and installed_elf == binary, "complete installed executable bytes")
        report["device_install_qualified"] = True
        finite_raw, err = observer.run("original-finite-body", ["exec-out", "run-as", PACKAGE, library, "--finite"])
        need(not err and len(finite_raw.splitlines()) == 2, "complete finite native records")
        child, owner = map(decode, finite_raw.splitlines())
        report["finite"] = validate_native(child, owner, image, binary, 0, 0, finite=True)
        retained = {}; observations = []
        for index, (byte, size) in enumerate(PAIRS):
            identity = args.request_prefix + "_" + str(index)
            need(observer.app_file("request-" + identity + ".json", missing=True) is None,
                 "fresh request identity; no reused experiment")
            observer.intent("run", ["--es", "request_id", identity, "--ei", "byte", byte, "--ei", "size", size])
            result = observer.result(lambda x: x.get("request_id") == identity and x.get("status") == "EXECUTED")
            raw = observer.app_file("request-" + identity + ".json"); receipt = decode(raw)
            need(receipt == result and receipt["version"] == 9 and receipt["cached"] is False
                 and receipt["bundle_sha256"] == bundle_hash, "actual committed app result")
            native_raw = receipt["native_stdout_utf8"].encode()
            need(sha256(native_raw).hexdigest() == receipt["native_stdout_sha256"]
                 and len(native_raw.splitlines()) == 2, "complete original native stdout")
            actual_child, actual_owner = map(decode, native_raw.splitlines())
            need(actual_child == receipt["child"] and actual_owner == receipt["owner"], "parsed/raw native relation")
            evidence = validate_native(actual_child, actual_owner, image, binary, byte, size)
            need(receipt["digest"] == evidence["digest"], "committed independent digest")
            retained[identity] = raw; observations.append(evidence)
        report["requests"] = observations
        report["native_execution_qualified"] = True
        before_state = observer.app_file("state.json"); state = decode(before_state)
        need("pending" not in state and all(k in state["requests"] for k in retained), "complete durable state")
        pid_before, _ = observer.run("pid-before", ["shell", "pidof", PACKAGE])
        need(re.fullmatch(rb"[0-9]+\n?", pid_before) is not None, "one current app process")
        observer.run("cold-stop", ["shell", "am", "force-stop", PACKAGE])
        stopped, err = observer.run("pid-stopped", ["shell", "pidof", PACKAGE], accepted=(1,))
        need(not stopped and not err, "actual application process stopped")
        for index, (byte, size) in enumerate(PAIRS):
            identity = args.request_prefix + "_" + str(index)
            observer.intent("run", ["--es", "request_id", identity, "--ei", "byte", byte, "--ei", "size", size])
            replay = observer.result(lambda x: x.get("request_id") == identity and x.get("status") == "REPLAYED")
            need(replay["cached"] is True and replay["version"] == 9
                 and replay["receipt_sha256"] == sha256(retained[identity]).hexdigest()
                 and observer.app_file("request-" + identity + ".json") == retained[identity],
                 "cold same-id exact receipt replay")
        pid_after, _ = observer.run("pid-after", ["shell", "pidof", PACKAGE])
        need(re.fullmatch(rb"[0-9]+\n?", pid_after) is not None and pid_after != pid_before, "new actual app process")
        need(observer.app_file("state.json") == before_state, "replay preserved complete durable state")
        report["cold_same_request_recovery_qualified"] = True
        report["retained_receipts"] = {key: pin(raw) for key, raw in retained.items()}
        # Real observed records, with one meaningful evidence corruption each.
        reference = decode(next(iter(retained.values())))
        mutations = [("child", "payload_before_hex", "00" * image["payload_bytes"]),
                     ("child", "payload_after_hex", "00" * image["payload_bytes"]),
                     ("child", "entry_address", reference["child"]["entry_address"] + 4),
                     ("child", "payload_file_offset", image["payload_file_offset"] + 1),
                     ("child", "cpu_limit_seconds", [3, 3]),
                     ("owner", "child_reaped", False), ("owner", "observed_echild", False),
                     ("owner", "child_pid", reference["owner"]["child_pid"] + 1),
                     ("child", "resource_after", [9, 8, 1, 0, 2]),
                     ("child", "digest", "00" * 32)]
        rejected = []
        for section, key, value in mutations:
            changed = copy.deepcopy(reference); changed[section][key] = value
            try:
                validate_native(changed["child"], changed["owner"], image, binary, *PAIRS[0])
            except (ValueError, KeyError, TypeError):
                rejected.append(section + "." + key)
            else:
                raise ValueError("changed physical observation accepted: " + key)
        report["actual_record_negative_controls"] = rejected
        need(Path(__file__).read_bytes() == source and pin(Path(observer.adb).read_bytes()) == observer.adb_pin,
             "observer and ADB executable unchanged")
        need((root / "hia-android-v9.apk").read_bytes() == apk
             and (root / "libhia_sha_v9.so").read_bytes() == binary, "input bytes unchanged")
        report.update(status="PASS_INSTALLED_NATIVE_AND_COLD_COMPONENT", apk=pin(apk), elf=pin(binary),
                      original_linux_source=bridge.SOURCE, original_linux_members=archive["archive_members"],
                      native_calls=36 + 4 * len(PAIRS), loaded_observations=2 * (1 + len(PAIRS)))
    except BaseException as error:
        report.update(status="FAIL", error={"type": type(error).__name__, "message": str(error),
                                            "traceback": traceback.format_exc()})
    finally:
        if observer is not None:
            report["adb_executable"] = observer.adb_pin
            report["commands"] = observer.commands
        save(args.output / "REPORT.json", report)
        public = {key: report[key] for key in ("schema", "status", "observer_source",
                    "device_install_qualified", "native_execution_qualified",
                    "cold_same_request_recovery_qualified", "wifi_recovery_qualified",
                    "common_mcp_release_qualified", "physical_linux_board_qualified", "ios_device_qualified")}
        for key in ("apk", "elf", "native_calls", "loaded_observations", "actual_record_negative_controls"):
            if key in report:
                public[key] = report[key]
        save(args.output / "PUBLIC.json", public)
        print(json.dumps(public, sort_keys=True), flush=True)
    return 0 if report["status"] == "PASS_INSTALLED_NATIVE_AND_COLD_COMPONENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
