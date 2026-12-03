#!/usr/bin/env python3
"""Observe real Wi-Fi loss and cold recovery of the already qualified APK.

This observer never rebuilds, reinstalls, clears data, changes a saved network,
or sends business operations through ADB. ADB selects the original USB device,
observes custody, controls this one test application and switches Wi-Fi off/on.
The original native, session and connection budgets remain unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import time
import traceback
import zipfile

SOURCE = "0c58990a73875458c913a6639da910e5dac33af9"
ORIGINAL_REPORT = "ae2366863cc00fa788cdca5a9b4b2c97971fae4fad10f3030ecc74db0954471e"
TRANSFER = "bfef6c48d265b4259883192159d67414ebf033b44da0228a55336ac1276fb70a"
CLIENT = "b4f18b5c73771015724f738fa87fda76283fa1fa6ffb74e75dac283d9c4dc5cc"
PACKAGE = "org.hepta.directarm64.lan"
COMPONENT = PACKAGE + "/.MainActivity"
ADB = "/usr/bin/adb"
MAX_BYTES = 4 << 20


def need(value, message):
    if not value:
        raise AssertionError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def replace_control(path, value):
    temporary = path.with_name(path.name + ".next")
    save(temporary, json_bytes(value))
    os.replace(temporary, path)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def original_usb(expected):
    result = subprocess.run([ADB, "devices", "-l"], capture_output=True, timeout=10)
    need(result.returncode == 0, "USB inventory command failed")
    rows = [line.split() for line in result.stdout.decode().splitlines()[1:] if line.strip()]
    selected = [row[0] for row in rows if len(row) > 2 and row[1] == "device"
                and any(word.startswith("usb:") for word in row[2:])
                and hashlib.sha256(row[0].encode()).hexdigest() == expected]
    need(len(selected) == 1, "the exact original authorized USB device is unavailable")
    return selected[0], result.stdout, result.stderr


def process_start_ticks(pid):
    try:
        fields = Path("/proc/%d/stat" % pid).read_text().rsplit(")", 1)[1].split()
        return fields[19]
    except (OSError, IndexError):
        return None


def bind_receipt(receipt, request_id, expected, returned=None):
    need((receipt.get("request_id"), receipt.get("version"), receipt.get("byte"), receipt.get("size"))
         == (request_id, *expected), "receipt does not bind the exact requested identity and input")
    if returned is not None:
        need(returned == receipt, "authenticated execution response differs from original receipt content")


def guard_main(control_path):
    """Independent, bounded one-shot restoration if the observer disappears."""
    os.umask(0o077)
    control_path = control_path.resolve(strict=True)
    report_path = control_path.parent / "guard-result.json"
    started = time.monotonic_ns()
    report = {"schema": "hepta.android.wifi-restoration-guard.v1",
              "status": "HOLD", "commands": [], "started_ns": started}
    try:
        initial = json.loads(control_path.read_bytes())
        deadline = initial["guard_deadline_monotonic_ns"]
        need(started < deadline <= started + 65_000_000_000, "bounded guard deadline")
        expected = initial["original_serial_sha256"]
        parent_pid = initial["parent_pid"]
        parent_ticks = initial["parent_start_ticks"]
        need(process_start_ticks(parent_pid) == parent_ticks, "guard parent identity is unavailable")
        # The original sixty seconds include three ten-second ADB operations.
        # One additional second is reserved for durable publication and exit.
        restoration_start = deadline - 31_000_000_000
        need(started < restoration_start, "guard startup consumed its restoration reserve")
        save(control_path.parent / "guard-ready.json", json_bytes({
            "schema": "hepta.android.wifi-restoration-guard-ready.v1", "pid": os.getpid(),
            "parent_pid": parent_pid, "parent_start_ticks": parent_ticks,
            "guard_deadline_monotonic_ns": deadline,
            "restoration_start_monotonic_ns": restoration_start}))
        trigger = False
        while time.monotonic_ns() < restoration_start:
            current = json.loads(control_path.read_bytes())
            need(current["original_serial_sha256"] == expected
                 and current["guard_deadline_monotonic_ns"] == deadline,
                 "guard authority changed")
            if current["finished"]:
                need(not current["armed"], "finished guard remains armed")
                report["status"] = "DISARMED_AFTER_PARENT_RESTORATION"
                break
            if process_start_ticks(parent_pid) != parent_ticks:
                trigger = True
                break
            time.sleep(0.1)
        else:
            trigger = True
        if trigger:
            current = json.loads(control_path.read_bytes())
            if current["armed"]:
                serial, inventory, errors = original_usb(expected)
                save(control_path.parent / "guard-usb.stdout", inventory)
                save(control_path.parent / "guard-usb.stderr", errors)
                for index, args in enumerate((["shell", "svc", "wifi", "enable"],
                                              ["shell", "settings", "get", "global", "wifi_on"])):
                    remaining = (deadline - time.monotonic_ns()) / 1e9
                    need(remaining > 1, "guard restoration deadline exhausted")
                    result = subprocess.run([ADB, "-s", serial, *args],
                                            capture_output=True, timeout=min(10, remaining - 0.5))
                    save(control_path.parent / ("guard-%d.stdout" % index), result.stdout)
                    save(control_path.parent / ("guard-%d.stderr" % index), result.stderr)
                    report["commands"].append({"args": args, "returncode": result.returncode,
                                               "stdout": pin(result.stdout), "stderr": pin(result.stderr)})
                    need(result.returncode == 0, "guard restoration command failed")
                need(result.stdout.strip() == b"1", "guard did not observe enabled Wi-Fi")
                report["status"] = "RESTORED_BY_INDEPENDENT_GUARD"
            else:
                report["status"] = "EXPIRED_WITHOUT_RADIO_CHANGE"
        need(time.monotonic_ns() <= deadline, "guard exceeded the original sixty-second total")
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    report["wall_ns"] = time.monotonic_ns() - started
    save(report_path, json_bytes(report))
    return 0 if report["status"] != "HOLD" else 1


class Observer:
    def __init__(self, base, output):
        os.umask(0o077)
        self.base = base.resolve(strict=True)
        self.output = output.absolute()
        need(self.output.parent.resolve(strict=True) == self.output.parent
             and not self.output.exists() and not self.output.is_relative_to(self.base),
             "fresh separate observation directory required")
        self.output.mkdir(mode=0o700)
        self.public = self.output / "public"
        self.private = self.output / "private"
        self.public.mkdir(mode=0o700)
        self.private.mkdir(mode=0o700)
        self.report = {"schema": "hepta.android.physical-wifi-cold-recovery.v1", "status": "HOLD",
                       "source_commit": SOURCE, "package": PACKAGE, "commands": [], "exchanges": [],
                       "checks": {}, "claims": {"whole_delivery_qualified": False,
                                                "physical_wifi_radio_recovery": False,
                                                "phone_reboot_executed": False}}
        self.serial = None
        self.count = 0
        self.sequence = 0
        self.session = None
        self.session_pin = None
        self.started = time.monotonic_ns()
        self.guard = None
        self.control = None
        self.radio_armed = False
        self.created_session = False

    def command(self, label, args, *, private=False, timeout=20, allow_failure=False):
        self.count += 1
        label = "%04d-%s" % (self.count, label)
        started = time.monotonic_ns()
        process = subprocess.Popen([str(word) for word in args], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        expired = False
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate(timeout=3)
        need(len(stdout) <= MAX_BYTES and len(stderr) <= MAX_BYTES, "bounded observer command streams")
        stdout_private = private or bool(self.serial and self.serial.encode() in stdout)
        stderr_private = private or bool(self.serial and self.serial.encode() in stderr)
        stdout_path = (self.private if stdout_private else self.public) / (label + ".stdout")
        stderr_path = (self.private if stderr_private else self.public) / (label + ".stderr")
        save(stdout_path, stdout)
        save(stderr_path, stderr)
        row = {"label": label, "argv": ["<original-usb-device>" if str(x) == self.serial else str(x) for x in args],
               "returncode": process.returncode, "timed_out": expired,
               "wall_ns": time.monotonic_ns() - started,
               "stdout": {**pin(stdout), "path": str(stdout_path.relative_to(self.output)),
                          "private": stdout_private},
               "stderr": {**pin(stderr), "path": str(stderr_path.relative_to(self.output)),
                          "private": stderr_private}}
        self.report["commands"].append(row)
        if not allow_failure:
            need(process.returncode == 0 and not expired, label + " command failed")
        return row, stdout, stderr

    def adb(self, label, args, **kwargs):
        return self.command(label, [ADB, "-s", self.serial, *args], **kwargs)

    def app_file(self, label, name, *, private=False):
        _, raw, error = self.adb(label, ["exec-out", "run-as", PACKAGE, "cat", "files/" + name],
                                 private=private)
        need(not error, label + " unexpected stderr")
        return raw

    def state(self, label):
        raw = self.app_file(label, "state.json")
        return raw, self.client.strict_json(raw)

    def invoke(self, label, operation, extra=()):
        _, before, _ = self.adb(label + "-before", ["shell", "run-as", PACKAGE, "stat", "-c",
                                                  "%d:%i:%s:%Y", "files/latest.json"], allow_failure=True)
        self.adb(label + "-intent", ["shell", "am", "start", "-W", "-n", COMPONENT,
                                     "--es", "operation", operation, *extra], timeout=30)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            row, current, _ = self.adb(label + "-stat", ["shell", "run-as", PACKAGE, "stat", "-c",
                                                       "%d:%i:%s:%Y", "files/latest.json"], allow_failure=True)
            if row["returncode"] == 0 and current != before:
                raw = self.app_file(label + "-latest", "latest.json")
                _, after, _ = self.adb(label + "-stable", ["shell", "run-as", PACKAGE, "stat", "-c",
                                                         "%d:%i:%s:%Y", "files/latest.json"])
                if current == after:
                    return self.client.strict_json(raw)
            time.sleep(0.03)
        raise AssertionError(label + " no fresh bounded application result")

    def read_session(self, label):
        raw = self.app_file(label, "lan-session-private.json", private=True)
        path = self.private / (label + ".json")
        save(path, raw)
        return self.client.load_session(path)

    def same_session(self, value):
        for name in ("session", "key_hex", "address", "port", "bundle_sha256", "boot_count",
                     "started_elapsed_ns", "deadline_elapsed_ns"):
            need(value[name] == self.session[name], "original session authority changed: " + name)

    def exchange(self, label, command, *, offline=False):
        sequence = self.sequence
        self.sequence += 1
        target = self.public / ("lan-" + label)
        result = self.client.exchange(self.session, self.session_pin, sequence, command, target,
                                      manifest_raw=self.manifest_raw)
        record = {"label": label, "sequence": sequence, "command": command, "status": result["status"],
                  "directory": str(target.relative_to(self.public)),
                  "report": pin((target / "report.json").read_bytes()),
                  "actual_peer": result.get("actual_peer"), "actual_local": result.get("actual_local")}
        self.report["exchanges"].append(record)
        if offline:
            need(result["status"] == "FAIL" and "accepted" not in result and "actual_peer" not in result
                 and result["received_stream"]["bytes"] == 0, "offline endpoint unexpectedly accepted a connection")
            return result
        need(result["status"] == "PASS_AUTHENTICATED_LAN_EXCHANGE"
             and result["stream_eof_observed"] is True
             and result["actual_peer"] == [self.session["address"], self.session["port"]]
             and result["actual_local"][0] not in ("127.0.0.1", self.session["address"]),
             label + " actual authenticated LAN exchange failed")
        return result["response"]["result"]

    def receipt(self, label, request_id):
        raw = self.app_file(label, "request-" + request_id + ".json")
        receipt = self.client.strict_json(raw)
        need(receipt.get("request_id") == request_id, "receipt filename and original request identity differ")
        bound = self.client.verify_execution(receipt, self.manifest, pin(self.manifest_raw))
        image = self.manifest["images"][str(receipt["version"])]
        expected = self.images[receipt["version"]][image["payload_file_offset"]:
                                                  image["payload_file_offset"] + image["payload_bytes"]]
        need(bytes.fromhex(receipt["child"]["payload_before_hex"])
             == bytes.fromhex(receipt["child"]["payload_after_hex"]) == expected,
             "complete actual final ELF and loaded payload differ")
        need(receipt["owner"]["wait_errno"] == 0 and receipt["owner"]["group_probe_result"] == -3,
             "original native process cleanup differs")
        return raw, receipt, bound

    def replay(self, label, request_id, original):
        before, state = self.state(label + "-before")
        receipt = self.client.strict_json(original)
        result = self.exchange(label, ["run", request_id, str(receipt["byte"]), str(receipt["size"])])
        need(result["status"] == "REPLAYED" and result["version"] == receipt["version"]
             and result["receipt_sha256"] == pin(original)["sha256"], "replay did not retain original execution")
        fetched = self.exchange(label + "-receipt", ["receipt", request_id])
        need(fetched["receipt_utf8"].encode() == original, "LAN recovery changed the original receipt")
        need(self.state(label + "-after")[0] == before
             and self.app_file(label + "-original", "request-" + request_id + ".json") == original,
             "old request changed committed business state or original bytes")

    def wifi_state(self, label):
        return self.adb(label, ["shell", "settings", "get", "global", "wifi_on"])[1].strip()

    def wlan(self, label):
        row, raw, error = self.adb(label, ["shell", "ip", "-f", "inet", "addr", "show", "wlan0"],
                                   private=True, allow_failure=True)
        need(not row["timed_out"] and
             (row["returncode"] == 0 or
              (row["returncode"] == 1 and not raw and b'Device "wlan0" does not exist' in error)),
             "absence of a WLAN address requires an actual completed interface observation")
        return re.findall(rb"\binet ([0-9.]+)/([0-9]+)", raw)

    def network_identity(self, label):
        _, raw, _ = self.adb(label, ["shell", "cmd", "wifi", "status"], private=True)
        text = raw.decode()
        need("Wifi is enabled" in text and "Supplicant state: COMPLETED" in text,
             "original Wi-Fi network is not connected")
        fields = {}
        for name in ("SSID", "BSSID", "Net ID", "Security type"):
            matched = re.search(r"(?<![A-Za-z])" + re.escape(name) + r": ([^,\r\n]+)", text)
            need(matched is not None, "complete private network identity unavailable")
            fields[name] = matched.group(1)
        return fields, pin(raw)

    def arm_guard(self):
        path = self.private / "guard-control.json"
        self.control = {"original_serial_sha256": self.report["device"]["serial_sha256"],
                        "guard_deadline_monotonic_ns": time.monotonic_ns() + 60_000_000_000,
                        "parent_pid": os.getpid(), "parent_start_ticks": process_start_ticks(os.getpid()),
                        "armed": False, "finished": False}
        replace_control(path, self.control)
        self.guard_stdout = (self.private / "guard.stdout").open("xb")
        self.guard_stderr = (self.private / "guard.stderr").open("xb")
        self.guard = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                       "--guard-control", str(path)], stdin=subprocess.DEVNULL,
                                      stdout=self.guard_stdout, stderr=self.guard_stderr, start_new_session=True)
        ready_path = self.private / "guard-ready.json"
        ready_deadline = time.monotonic() + 5
        while not ready_path.is_file():
            need(self.guard.poll() is None, "restoration guard failed before READY")
            need(time.monotonic() < ready_deadline, "restoration guard READY deadline")
            time.sleep(0.02)
        ready_raw = ready_path.read_bytes()
        ready = json.loads(ready_raw)
        need(ready["pid"] == self.guard.pid and self.guard.poll() is None
             and ready["parent_pid"] == self.control["parent_pid"]
             and ready["parent_start_ticks"] == self.control["parent_start_ticks"]
             and ready["guard_deadline_monotonic_ns"] == self.control["guard_deadline_monotonic_ns"],
             "live restoration guard READY does not bind its original parent and deadline")
        save(self.public / "guard-ready.json", ready_raw)
        self.control["armed"] = True
        replace_control(path, self.control)
        self.radio_armed = True
        self.report["restoration_guard"] = {"pid": self.guard.pid, "independent_process_group": True,
                                           "ready": pin(ready_raw),
                                           "restore_deadline_monotonic_ns": self.control["guard_deadline_monotonic_ns"],
                                           "total_limit_ns_including_restoration": 60_000_000_000}

    def restore_radio(self, label):
        self.adb(label, ["shell", "svc", "wifi", "enable"], timeout=10)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self.wifi_state(label + "-state") == b"1":
                self.radio_armed = False
                self.control.update(armed=False, finished=True)
                replace_control(self.private / "guard-control.json", self.control)
                return
            time.sleep(0.1)
        raise AssertionError("original enabled Wi-Fi state was not restored")

    def installed_identity(self, label):
        _, raw, _ = self.adb(label + "-apk", ["shell", "sha256sum", self.installed_apk])
        need(raw.decode().split()[0] == self.transfer["files"]["hia-direct-arm64-debug.apk"]["sha256"],
             "actual installed APK changed")
        for version in (8, 9):
            _, raw, _ = self.adb(label + "-elf-" + str(version),
                                 ["shell", "run-as", PACKAGE, "sha256sum",
                                  self.native_dir + "/libhia_sha_v" + str(version) + ".so"])
            need(raw.decode().split()[0] == self.manifest["images"][str(version)]["final_elf_sha256"],
                 "actual installed native executable changed")

    def execute(self):
        guard_handles_closed = False
        try:
            original_raw = (self.base / "physical-lan-v1/REPORT.json").read_bytes()
            need(pin(original_raw)["sha256"] == ORIGINAL_REPORT, "original physical qualification changed")
            original = json.loads(original_raw)
            need(original["status"] == "PASS_PHYSICAL_ANDROID_LAN_COMPONENT"
                 and original["source_head"] == SOURCE, "original qualification is not the frozen physical source")
            save(self.private / "original-physical-report.json", original_raw)
            transfer_raw = (self.base / "transfer-RESULT.json").read_bytes()
            need(pin(transfer_raw)["sha256"] == TRANSFER, "original complete source/asset transfer changed")
            self.transfer = json.loads(transfer_raw)
            need(self.transfer["source_commit"] == SOURCE, "original source identity differs")
            input_dir = self.public / "inputs"
            input_dir.mkdir(mode=0o700)
            for name, expected in self.transfer["files"].items():
                need(Path(name).name == name, "closed original input path")
                raw = (self.base / name).read_bytes()
                need(pin(raw) == expected, "original input changed: " + name)
                save(input_dir / name, raw)
            save(input_dir / "transfer-RESULT.json", transfer_raw)
            client_raw = (self.base / "hia_android_lan_client.py").read_bytes()
            need(pin(client_raw)["sha256"] == CLIENT, "exact original authenticated client changed")
            import types
            self.client = types.ModuleType("frozen_original_android_lan")
            self.client.__file__ = str(self.base / "hia_android_lan_client.py")
            exec(compile(client_raw, self.client.__file__, "exec"), self.client.__dict__)
            with zipfile.ZipFile(self.base / "hia-direct-arm64-debug.apk") as archive:
                need(archive.testzip() is None, "complete original APK CRC")
                self.images = {version: archive.read("lib/arm64-v8a/libhia_sha_v%d.so" % version)
                               for version in (8, 9)}
                self.manifest_raw = archive.read("assets/android-manifest.json")
            self.manifest = self.client.strict_json(self.manifest_raw)
            need(self.manifest_raw == (self.base / "android-manifest.json").read_bytes(),
                 "exact original APK asset manifest changed")
            expected = original["device"]["serial_sha256"]
            self.serial, device_inventory, device_errors = original_usb(expected)
            save(self.private / "usb-devices.stdout", device_inventory)
            save(self.private / "usb-devices.stderr", device_errors)
            properties = {}
            for name in ("ro.product.model", "ro.product.device", "ro.product.cpu.abilist",
                         "ro.build.version.sdk", "ro.build.version.release", "ro.build.fingerprint",
                         "ro.kernel.qemu"):
                properties[name] = self.adb("property-" + name, ["shell", "getprop", name])[1].decode().strip()
                need(properties[name] == original["device"]["properties"][name],
                     "original named physical device or OS changed: " + name)
            need(properties["ro.kernel.qemu"] != "1", "physical phone required")
            need(self.adb("selinux", ["shell", "getenforce"])[1].strip() == b"Enforcing",
                 "SELinux changed")
            boot = int(self.adb("boot-before", ["shell", "settings", "get", "global", "boot_count"])[1])
            self.report["device"] = {"model": "Motorola razr 60 Ultra / XT2551-3", "physical": True,
                                     "serial_sha256": expected, "properties": properties,
                                     "boot_count_before": boot}
            need(self.wifi_state("wifi-originally-enabled") == b"1", "original Wi-Fi must already be enabled")
            addresses = self.wlan("wlan-original")
            need(len(addresses) == 1 and addresses[0] == (b"192.168.0.2", b"24"),
                 "original selected private WLAN address changed")
            network_before, network_pin = self.network_identity("network-original")
            save(self.private / "network-identity-before.json", json_bytes(network_before))
            self.report["original_network_status"] = network_pin
            _, package_raw, _ = self.adb("installed-package", ["shell", "pm", "path", PACKAGE])
            package_line = package_raw.decode().strip()
            need(package_line.startswith("package:") and "\n" not in package_line, "single existing APK required")
            self.installed_apk = package_line[len("package:"):]
            self.native_dir = str(Path(self.installed_apk).parent / "lib" / "arm64")
            self.installed_identity("installed-before")
            initial_raw, initial = self.state("initial-existing-state")
            need(pin(initial_raw) == original["final_state"]["pin"]
                 and initial["version"] == 8 and initial["generation"] == 2
                 and len(initial["requests"]) == 4 and "pending" not in initial,
                 "original four committed requests changed before this profile")
            old_receipts = {}
            for request_id, entry in initial["requests"].items():
                raw, receipt, _ = self.receipt("original-" + request_id, request_id)
                bind_receipt(receipt, request_id, (entry["version"], entry["byte"], entry["size"]))
                need(pin(raw)["sha256"] == entry["receipt_sha256"], "original state/receipt mismatch")
                old_receipts[request_id] = raw
            self.report["original_state"] = pin(initial_raw)
            self.report["original_retained_receipts"] = {name: pin(raw) for name, raw in old_receipts.items()}
            # Both counterexamples use complete, actually verified original
            # executions. Neither invents a synthetic native success receipt.
            originals = list(old_receipts.values())
            first = self.client.strict_json(originals[0])
            other = self.client.strict_json(originals[1])
            try:
                bind_receipt(first, "wifi_v8_20261203_2c4ada_v1", (8, 255, 1024))
            except AssertionError:
                self.report["checks"]["valid_but_wrong_original_request_refused"] = True
            else:
                raise AssertionError("valid but wrong original receipt was accepted")
            try:
                bind_receipt(first, first["request_id"], (first["version"], first["byte"], first["size"]), other)
            except AssertionError:
                self.report["checks"]["substituted_authenticated_response_refused"] = True
            else:
                raise AssertionError("a different original execution response was accepted")
            old_private = self.client.strict_json(self.app_file("previous-session", "lan-session-private.json",
                                                                private=True))
            need(old_private.get("enabled") is False, "another active test session already owns this application")
            self.created_session = True
            ready = self.invoke("start-new-observation-session", "lan_start",
                                ["--es", "bind_address", "192.168.0.2", "--ei", "port", "0"])
            need(ready["status"] == "LAN_READY", "new bounded observation session was not created")
            self.session, self.session_pin = self.read_session("session-original")
            need(self.session["boot_count"] == boot and self.session["last_sequence"] == -1
                 and self.session["connections"] == 0
                 and self.session["deadline_elapsed_ns"] - self.session["started_elapsed_ns"] == 600_000_000_000,
                 "original session budget or identity differs")
            self.report["session"] = {name: self.session[name] for name in
                                      ("session", "address", "port", "bundle_sha256", "boot_count",
                                       "started_elapsed_ns", "deadline_elapsed_ns")}
            status = self.exchange("initial-status", ["status"])
            need(status["version"] == 8 and status["generation"] == 2 and status["completed_requests"] == 4,
                 "initial LAN state differs")
            v8_id = "wifi_v8_20261203_2c4ada_v1"
            v9_id = "wifi_v9_20261203_2c4ada_v1"
            need(v8_id not in initial["requests"] and v9_id not in initial["requests"], "new request namespace exists")
            executed = self.exchange("v8-before-radio-loss", ["run", v8_id, "255", "1024"])
            need(executed["status"] == "EXECUTED" and executed["version"] == 8, "new v8 did not execute")
            v8_raw, v8_receipt, v8_bound = self.receipt("v8-original-receipt", v8_id)
            bind_receipt(v8_receipt, v8_id, (8, 255, 1024), executed)
            need(self.exchange("v8-complete-original-receipt", ["receipt", v8_id])["receipt_utf8"].encode() == v8_raw,
                 "authenticated original v8 receipt bytes differ")
            before_raw, before_state = self.state("before-radio-loss")
            need("pending" not in before_state and len(before_state["requests"]) == 5
                 and before_state["requests"][v8_id]["receipt_sha256"] == pin(v8_raw)["sha256"],
                 "v8 was not committed before radio loss")
            cfg_before, _ = self.read_session("session-before-radio-loss")
            self.same_session(cfg_before)
            old_pid = self.adb("old-app-pid", ["shell", "pidof", PACKAGE])[1].strip()
            need(old_pid, "original application process unavailable")

            self.arm_guard()
            disabled_at = time.monotonic_ns()
            self.adb("disable-selected-phone-wifi", ["shell", "svc", "wifi", "disable"], timeout=10)
            deadline = time.monotonic() + 10
            while True:
                disabled = self.wifi_state("observe-radio-disabled") == b"0"
                no_address = not self.wlan("observe-wlan-address-absent")
                if disabled and no_address:
                    break
                need(time.monotonic() < deadline, "Wi-Fi radio did not become disabled")
                time.sleep(0.1)
            self.report["checks"]["radio_disabled_and_original_wlan_address_absent"] = True
            self.exchange("offline-old-request", ["run", v8_id, "255", "1024"], offline=True)
            need(self.state("offline-state")[0] == before_raw, "offline request changed business state")
            cfg_offline, _ = self.read_session("session-offline")
            self.same_session(cfg_offline)
            need(cfg_offline["last_sequence"] == cfg_before["last_sequence"]
                 and cfg_offline["connections"] == cfg_before["connections"],
                 "offline connection changed accepted request authority")
            self.adb("stop-only-selected-test-application", ["shell", "am", "force-stop", PACKAGE])
            absence_row, absent, _ = self.adb("old-app-absent", ["shell", "pidof", PACKAGE], allow_failure=True)
            need(not absence_row["timed_out"] and absence_row["returncode"] in (0, 1)
                 and not absent.strip(), "old application absence was not observed after explicit stop")
            restarted = self.invoke("restart-while-radio-disabled", "status")
            need(restarted["status"] == "READY" and restarted["completed_requests"] == 5,
                 "offline application restart changed business state")
            new_pid = self.adb("new-app-pid", ["shell", "pidof", PACKAGE])[1].strip()
            need(new_pid and new_pid != old_pid, "cold application process identity did not change")
            public_offline = self.client.strict_json(self.app_file("offline-listener-status", "lan-session.json"))
            need(public_offline["status"] == "HOLD", "offline listener silently changed its bound address")
            cfg_cold, _ = self.read_session("session-offline-after-cold")
            self.same_session(cfg_cold)
            need(cfg_cold["last_sequence"] == cfg_before["last_sequence"]
                 and cfg_cold["connections"] == cfg_before["connections"]
                 and self.state("offline-cold-state")[0] == before_raw,
                 "offline cold restart renewed authority or altered committed state")
            self.restore_radio("restore-original-enabled-wifi")
            self.report["radio_disable_to_enable_ns"] = time.monotonic_ns() - disabled_at
            deadline = time.monotonic() + 45
            while self.wlan("observe-original-wlan-return") != addresses:
                need(time.monotonic() < deadline, "original WLAN address did not return")
                time.sleep(0.2)
            network_after, network_after_pin = self.network_identity("network-restored")
            need(network_after == network_before, "restored connection selected a different saved network or AP")
            save(self.private / "network-identity-after.json", json_bytes(network_after))
            self.report["restored_network_status"] = network_after_pin
            resumed = self.invoke("resume-original-session-after-radio-return", "status")
            need(resumed["status"] == "READY", "original application did not resume")
            cfg_resumed, _ = self.read_session("session-restored")
            self.same_session(cfg_resumed)
            need(cfg_resumed["last_sequence"] == cfg_before["last_sequence"]
                 and cfg_resumed["connections"] == cfg_before["connections"],
                 "network recovery renewed original sequence or connection allowance")
            need(self.state("after-network-recovery")[0] == before_raw, "network recovery changed original state")
            public_resumed = self.client.strict_json(self.app_file("resumed-listener", "lan-session.json"))
            need(public_resumed["resumed_without_extending_deadline"] is True
                 and public_resumed["process_id"] == int(new_pid),
                 "listener did not resume in the observed new process")
            status = self.exchange("status-after-radio-return", ["status"])
            need(status["completed_requests"] == 5 and status["generation"] == 2,
                 "restored LAN state differs")
            self.replay("v8-original-after-radio-return", v8_id, v8_raw)
            self.replay("historical-v8-after-radio-return", "lan_v8_original", old_receipts["lan_v8_original"])
            self.replay("historical-v9-after-radio-return", "lan_v9_original", old_receipts["lan_v9_original"])
            self.exchange("adopt-v9", ["select", "9", "2"])
            executed = self.exchange("v9-after-radio-return", ["run", v9_id, "65", "119"])
            need(executed["status"] == "EXECUTED" and executed["version"] == 9, "adopted v9 did not execute")
            v9_raw, v9_receipt, v9_bound = self.receipt("v9-original-receipt", v9_id)
            bind_receipt(v9_receipt, v9_id, (9, 65, 119), executed)
            need(self.exchange("v9-complete-original-receipt", ["receipt", v9_id])["receipt_utf8"].encode() == v9_raw,
                 "authenticated original v9 receipt bytes differ")
            self.exchange("rollback-v8", ["select", "8", "3"])
            self.replay("v9-after-rollback", v9_id, v9_raw)
            self.replay("v8-after-rollback", v8_id, v8_raw)
            final = self.exchange("final-status", ["status"])
            need(final["version"] == 8 and final["generation"] == 4 and final["completed_requests"] == 6,
                 "final adoption/rollback state differs")
            final_raw, final_state = self.state("final-state")
            need("pending" not in final_state and len(final_state["requests"]) == 6,
                 "unexpected pending or extra request after recovery")
            for request_id, original_receipt in old_receipts.items():
                need(self.app_file("final-original-" + request_id, "request-" + request_id + ".json")
                     == original_receipt, "a historical receipt changed")
            cfg_final, _ = self.read_session("session-final")
            self.same_session(cfg_final)
            events_raw = self.app_file("complete-server-events", "lan-events-" + self.session["session"] + ".json")
            events = self.client.strict_json(events_raw)
            online = [row for row in self.report["exchanges"] if row["label"] != "offline-old-request"]
            need(len(events) == cfg_final["connections"] == len(online)
                 and cfg_final["last_sequence"] == self.sequence - 1, "entire socket inventory differs")
            for row in online:
                matched = [event for event in events if event.get("sequence") == row["sequence"]
                           and event.get("accepted_bytes_written", 0) > 0]
                need(len(matched) == 1, "accepted original socket identity is not unique")
                event = matched[0]
                need([event["local_address"], event["local_port"]] == row["actual_peer"]
                     and [event["peer_address"], event["peer_port"]] == row["actual_local"]
                     and event["response_delivery_claimed"] is False
                     and event["within_connection_deadline"] is True and event["elapsed_ns"] <= 8_000_000_000,
                     "original socket identity or watchdog changed")
            self.installed_identity("installed-after")
            need(int(self.adb("boot-after", ["shell", "settings", "get", "global", "boot_count"])[1]) == boot,
                 "phone rebooted during the profile")
            need(self.wifi_state("wifi-final-enabled") == b"1" and self.wlan("wlan-final") == addresses,
                 "original enabled network state was not restored")
            for name, expected in self.transfer["files"].items():
                need(pin((self.base / name).read_bytes()) == expected, "original input changed during observation")
            self.report["checks"].update(original_apk_and_both_elf_bytes_unchanged=True,
                                         original_network_restored=True, original_session_and_deadline_retained=True,
                                         cold_process_changed_without_reexecuting_old_requests=True,
                                         all_four_historical_receipts_unchanged=True,
                                         new_v8_and_v9_complete_live_bytes_verified=True,
                                         original_native_limits_and_cleanup_verified=True,
                                         adoption_and_rollback_preserve_old_receipts=True)
            self.report["native_executions"] = [v8_bound, v9_bound]
            self.report["cold_process"] = {"old_pid": old_pid.decode(), "new_pid": new_pid.decode()}
            self.report["final_state"] = {"pin": pin(final_raw), "version": 8, "generation": 4,
                                          "requests": 6, "pending": False}
            self.report["connection_inventory"] = {"events": pin(events_raw), "connections": len(events),
                                                   "offline_request_accepted": False,
                                                   "last_sequence": cfg_final["last_sequence"]}
            self.report["claims"].update(physical_wifi_radio_recovery=True,
                                         actual_wlan_absence_observed=True,
                                         same_original_receipts_recovered_after_cold_restart=True,
                                         unchanged_session_key_and_deadline=True,
                                         complete_loaded_native_bytes_verified=True,
                                         phone_reboot_executed=False, whole_delivery_qualified=False,
                                         inflight_radio_cut_after_authenticated_accept_tested=False)
            self.report["status"] = "PASS_PHYSICAL_ANDROID_WIFI_COLD_RECOVERY"
        except Exception as error:
            self.report["error"] = type(error).__name__ + ": " + str(error)
            self.report["traceback"] = traceback.format_exc()
        finally:
            cleanup_errors = []
            if self.radio_armed:
                try:
                    self.restore_radio("failure-restore-original-wifi")
                except Exception as error:
                    cleanup_errors.append("Wi-Fi restoration: " + type(error).__name__ + ": " + str(error))
            if self.guard is not None:
                try:
                    if not self.radio_armed:
                        self.control.update(armed=False, finished=True)
                        replace_control(self.private / "guard-control.json", self.control)
                    remaining = max(0, (self.control["guard_deadline_monotonic_ns"] - time.monotonic_ns()) / 1e9)
                    self.guard.wait(timeout=remaining + 3)
                    self.guard_stdout.close()
                    self.guard_stderr.close()
                    guard_handles_closed = True
                    guard_raw = (self.private / "guard-result.json").read_bytes()
                    guard_report = json.loads(guard_raw)
                    save(self.public / "guard-result.json", guard_raw)
                    self.report.setdefault("restoration_guard", {}).update(
                        returncode=self.guard.returncode, report=pin(guard_raw), status=guard_report["status"])
                    need(self.guard.returncode == 0, "independent restoration guard failed")
                    if self.report["status"].startswith("PASS_"):
                        need(guard_report["status"] == "DISARMED_AFTER_PARENT_RESTORATION",
                             "normal restoration required emergency guard")
                except Exception as error:
                    cleanup_errors.append("guard custody: " + type(error).__name__ + ": " + str(error))
                finally:
                    if not guard_handles_closed:
                        self.guard_stdout.close()
                        self.guard_stderr.close()
            if self.created_session:
                try:
                    stopped = self.invoke("stop-only-owned-lan-listener", "lan_stop")
                    need(stopped["status"] == "LAN_STOPPED", "owned LAN listener did not stop")
                    if self.session is None:
                        stopped_raw = self.app_file("stopped-session-after-incomplete-start",
                                                    "lan-session-private.json", private=True)
                        stopped_session = self.client.strict_json(stopped_raw)
                        need(stopped_session["enabled"] is False
                             and stopped_session["session"] != old_private["session"],
                             "incomplete session start did not publish an owned disabled session")
                        self.session = stopped_session
                    probe = socket.socket()
                    probe.settimeout(2)
                    try:
                        need(probe.connect_ex((self.session["address"], self.session["port"])) != 0,
                             "owned listener remained reachable after cleanup")
                    finally:
                        probe.close()
                    self.report["checks"]["owned_listener_closed"] = True
                except Exception as error:
                    cleanup_errors.append("owned listener: " + type(error).__name__ + ": " + str(error))
            self.report["cleanup_errors"] = cleanup_errors
            if cleanup_errors:
                self.report["status"] = "HOLD"
                self.report["claims"]["physical_wifi_radio_recovery"] = False
            self.report["wall_ns"] = time.monotonic_ns() - self.started
            self.report["original_bounds"] = {
                "native_cpu_seconds": 2, "native_address_space_bytes": 268435456,
                "native_total_wall_ns": 3_000_000_000, "native_work_ns": 2_750_000_000,
                "native_cleanup_reserve_ns": 250_000_000, "native_parent_death_signal": 9,
                "session_elapsed_ns": 600_000_000_000, "session_connections": 96,
                "server_connection_ns": 8_000_000_000, "client_connection_seconds": 10}
            self.report["observer_source"] = pin(Path(__file__).read_bytes())
            raw = json_bytes(self.report)
            save(self.public / "REPORT.json", raw)
            print(json.dumps({"status": self.report["status"], "report": str(self.public / "REPORT.json"),
                              "pin": pin(raw), "error": self.report.get("error"),
                              "cleanup_errors": cleanup_errors, "wall_ns": self.report["wall_ns"],
                              "radio_recovery_qualified": self.report["claims"]["physical_wifi_radio_recovery"]},
                             sort_keys=True))
        return 0 if self.report["status"] == "PASS_PHYSICAL_ANDROID_WIFI_COLD_RECOVERY" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--guard-control", type=Path)
    args = parser.parse_args()
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
         "isolated Python -I -B without optimized assertions required")
    if args.guard_control is not None:
        need(args.input_dir is None and args.output is None, "guard argument scope")
        return guard_main(args.guard_control)
    need(args.input_dir is not None and args.output is not None, "explicit original inputs and fresh output required")
    return Observer(args.input_dir, args.output).execute()


if __name__ == "__main__":
    raise SystemExit(main())
