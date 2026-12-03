#!/usr/bin/env python3
"""Execute the closed Apple v2 bundle through actual native Mac LAN callbacks.

The original direct HIA objects, complete final Mach-O file, live RX bytes,
production request store and production dispatch are exercised together.
This Foundation owner is a named component, not an installed iOS app.
"""
from __future__ import annotations

import argparse
import base64
from hashlib import sha256
import ipaddress
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import traceback
import types


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def module_at(path):
    raw = path.read_bytes()
    module = types.ModuleType("qualified_" + path.stem)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def qualify(source, expected_source, output):
    source, output = source.resolve(strict=True), output.absolute()
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "an actual arm64 Mac execution host is required")
    require(not output.is_relative_to(source), "evidence must be outside the clean source")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    public, private = output / "public", output / "private"
    public.mkdir(mode=0o700); private.mkdir(mode=0o700)
    processes, private_keys = [], []
    started = time.monotonic_ns()
    report = {"schema": "hepta.hia.apple-v2-native-lan-component.v1", "status": "HOLD",
        "commands": [], "checks": [], "calls": [], "claims": {
            "actual_mac_native_lan_callbacks": False,
            "ios_ui_and_transport_compiled": False,
            "ios_signed": False, "ios_installed": False, "ios_executed": False,
            "physical_ios_lan_recovery": False, "ios_app_adoption_or_rollback": False,
            "remote_stat_independently_verified_by_client": False,
            "hard_ios_cpu_wall_address_space_qualified": False,
            "whole_native_delivery_qualified": False}}
    source_names = ("tools/build_hia_direct_ios_app.py", "tools/qualify_hia_direct_aarch64_darwin.py",
        "tools/qualify_hia_direct_ios_caller.py", "tools/hia_direct_apple_harness.c",
        "tools/hia_apple_lan_transport.h", "tools/hia_apple_lan_transport.m",
        "tools/hia_apple_lan_client.py", "tools/qualify_hia_apple_lan_native.py",
        "tests/fixtures/hia_apple_lan_native_component.m")
    source_raw = {name: (source / name).read_bytes() for name in source_names}

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(source), *args],
                                       timeout=30).decode().strip()

    def save():
        report["wall_ns"] = time.monotonic_ns() - started
        (public / "REPORT.json").write_bytes(canonical(report))

    def check(name, ok, **facts):
        require(ok, name)
        report["checks"].append({"name": name, "passed": True, **facts})
        save()

    def command(label, argv, *, expected=0, timeout=60):
        began = time.monotonic_ns()
        result = subprocess.run([str(a) for a in argv], cwd=output, capture_output=True, timeout=timeout)
        (public / (label + ".stdout")).write_bytes(result.stdout)
        (public / (label + ".stderr")).write_bytes(result.stderr)
        row = {"label": label, "argv": [str(a) for a in argv], "returncode": result.returncode,
               "duration_ns": time.monotonic_ns() - began,
               "stdout": pin(result.stdout), "stderr": pin(result.stderr)}
        report["commands"].append(row); save()
        require(result.returncode == expected,
                label + ": expected " + str(expected) + ", got " + str(result.returncode) +
                "; " + result.stderr.decode(errors="replace")[:1000])
        return result

    def unchanged():
        require(git("rev-parse", "HEAD") == expected_source and
                git("status", "--porcelain", "--untracked-files=all") == "",
                "exact source changed")
        require(all((source / name).read_bytes() == raw for name, raw in source_raw.items()),
                "qualification source bytes changed")

    def stop(process):
        if process.poll() is None:
            process.kill()
        code = process.wait(timeout=3)
        return code

    try:
        unchanged()
        report["source"] = {"head": expected_source, "tree": git("rev-parse", "HEAD^{tree}"),
                           "files": {name: pin(raw) for name, raw in source_raw.items()}}
        report["host"] = {"system": platform.system(), "machine": platform.machine(),
                          "model": command("host-model", ["/usr/sbin/sysctl", "-n", "hw.model"]).stdout.decode().strip()}
        reader = module_at(source / "tools/qualify_hia_direct_aarch64_darwin.py")
        prepared = reader.prepare(public / "bundle")
        manifest_sha = prepared["manifest_sha256"]
        bundle = public / "bundle"
        manifest, files = reader.read_bundle(bundle, manifest_sha)
        check("explicit-v2-closed-twenty-file-bundle",
              manifest["schema"] == "hepta.hia.direct-apple-prepared.v2" and len(files) == 20,
              manifest=pin((bundle / "manifest.json").read_bytes()))
        report["prepared"] = prepared
        builder = module_at(bundle / "build_ios_app.py")
        ios = builder.build(bundle, manifest_sha, public / "unsigned-ios")
        check("actual-two-unsigned-ios-apps-with-lan",
              ios["status"] == "UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED" and
              len(ios["apps"]) == 2 and ios["claims"]["foreground_lan_transport_compiled"] is True)
        report["unsigned_ios"] = {"report": pin((public / "unsigned-ios/ios-build.json").read_bytes()),
                                  "claims": ios["claims"]}
        caller = module_at(source / "tools/qualify_hia_direct_ios_caller.py")
        original_controls = caller.qualify(source, bundle, manifest_sha, public / "original-caller-controls")
        check("original-complete-caller-controls",
              original_controls["status"] == "PASS_MAC_CALLER_AND_UNSIGNED_IOS_COMPILE_COMPONENT" and
              len(original_controls["mac_receipts"]) == 22 and len(original_controls["ios_file_checks"]) == 2)
        report["original_caller_controls"] = pin((public / "original-caller-controls/REPORT.json").read_bytes())

        build = public / "mac-native"
        build.mkdir()
        (build / "caller.c").write_bytes(files["harness.c"])
        for name in ("hia_apple_lan_transport.h", "hia_apple_lan_transport.m"):
            (build / name).write_bytes(files[name])
        fixture = source_raw["tests/fixtures/hia_apple_lan_native_component.m"].decode()
        sdk = command("mac-sdk", ["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path"]).stdout.decode().strip()
        clang = ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "-target", "arm64-apple-macos13.0",
                 "-isysroot", sdk, "-O2", "-D_DARWIN_C_SOURCE"]
        command("mac-caller", clang + ["-std=c11", "-Dmain=hia_component_original_main", "-c",
                build / "caller.c", "-o", build / "caller.o"])
        command("mac-transport", clang + ["-fobjc-arc", "-Wall", "-Wextra", "-Werror", "-c",
                build / "hia_apple_lan_transport.m", "-o", build / "transport.o"])
        images, metadata = {}, {}
        for item in manifest["objects"]:
            if item["target"] != "arm64-apple-macos13.0":
                continue
            version = item["version"]
            metadata[version] = item
            definitions = ('#define HIA_COMPONENT_VERSION @"' + str(version) + '"\n' +
                '#define HIA_COMPONENT_CORE_SHA @"' + item["core_sha256"] + '"\n' +
                '#define HIA_COMPONENT_MANIFEST_SHA @"' + manifest_sha + '"\n')
            unit = definitions + builder.REQUEST_STORE_SOURCE + builder.REQUEST_DISPATCH_SOURCE + fixture
            (build / ("owner-v" + str(version) + ".m")).write_text(unit)
            obj = build / item["name"]; obj.write_bytes(files[item["name"]])
            image = build / ("native-lan-v" + str(version))
            command("mac-owner-v" + str(version), clang + ["-fobjc-arc",
                build / ("owner-v" + str(version) + ".m"), build / "caller.o", build / "transport.o",
                obj, "-framework", "Foundation", "-o", image])
            validation = reader.validate_loaded_payload(image.read_bytes(), files[item["name"]], item)
            require(validation["complete_loaded_bytes_equal_final_file"] is False,
                    "file-only validation cannot claim live bytes")
            images[version] = image
        report["images"] = {str(v): pin(p.read_bytes()) for v, p in images.items()}
        require(set(images) == {8, 9}, "both complete native component images")

        address = None
        interface = command("private-interface", ["/sbin/ifconfig", "en0"]).stdout.decode()
        networks = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
        for line in interface.splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[0] == "inet":
                candidate = ipaddress.ip_address(fields[1])
                if any(candidate in network for network in networks):
                    require(address in (None, str(candidate)), "one actual private interface address")
                    address = str(candidate)
        require(address is not None, "actual private en0 IPv4 required")
        session_dir = private / "session"
        state = private / "business"
        command("create-original-session", [images[8], "create", session_dir, address])
        session = json.loads((session_dir / "session.json").read_bytes())
        private_keys.extend((session["key"].encode(), bytes.fromhex(session["key"])))
        session_identity = {k: session[k] for k in ("session", "created_ns", "deadline_ns", "boot", "connection_limit")}

        def entry_count():
            directory = state / "native-call-observations"
            return len(list(directory.glob("entry-*.json"))) if directory.exists() else 0

        def start(version, label):
            ready = public / (label + "-ready.json")
            stdout = (public / (label + "-server.stdout")).open("wb")
            stderr = (public / (label + "-server.stderr")).open("wb")
            process = subprocess.Popen([str(images[version]), "serve", str(session_dir), str(state), str(ready)],
                                       cwd=output, stdout=stdout, stderr=stderr, start_new_session=True)
            processes.append((process, stdout, stderr))
            until = time.monotonic() + 5
            while not ready.exists() and process.poll() is None and time.monotonic() < until:
                time.sleep(.01)
            require(ready.exists() and process.poll() is None, label + " did not bind")
            actual = json.loads((session_dir / "session.json").read_bytes())
            require({k: actual[k] for k in session_identity} == session_identity,
                    "restart renewed original session/deadline/allowance")
            return process

        requests = json.loads(files["requests.json"])
        sequence = 0

        def identity(version, request):
            return {**request, "version": str(version), "core_sha256": metadata[version]["core_sha256"],
                    "prepared_manifest_sha256": manifest_sha}

        def exchange(label, operation, version=8, request=None, key=None,
                     expected_status="PORTABLE_PAYLOAD_BYTES_VERIFIED", drop=False):
            nonlocal sequence
            sequence += 1
            destination = public / ("exchange-" + label)
            argv = [sys.executable, "-I", "-B", bundle / "apple_lan_client.py",
                "--session-file", session_dir / "session.json", "--sequence", str(sequence),
                "--operation", operation, "--output", destination]
            if operation != "status":
                request_file = public / (label + "-identity.json")
                request_file.write_bytes(canonical(identity(version, request)))
                argv += ["--request-key", key, "--request-json", request_file,
                    "--prepared-bundle", bundle, "--manifest-sha256", manifest_sha,
                    "--final-image", images[version], "--final-image-sha256", report["images"][str(version)]["sha256"],
                    "--target", "arm64-apple-macos13.0"]
            if drop:
                argv.append("--discard-after-ack")
            expected_code = 0 if expected_status in ("PORTABLE_PAYLOAD_BYTES_VERIFIED", "AUTHENTICATED_STATUS_RECEIVED") else 3 if expected_status == "REFUSED" else 2
            command("client-" + label, argv, expected=expected_code, timeout=15)
            value = json.loads((destination / "REPORT.json").read_bytes())
            require(value["status"] == expected_status, label + " has another complete client outcome")
            report["calls"].append({"label": label, "sequence": sequence, "operation": operation,
                "status": value["status"], "receipt": pin((destination / "REPORT.json").read_bytes())})
            if expected_status == "PORTABLE_PAYLOAD_BYTES_VERIFIED":
                result = value["responses"][-1]["result"]
                observed = json.loads(base64.b64decode(result["native_receipt_b64"], validate=True))
                caller.complete_receipt(reader, images[version].read_bytes(), files[metadata[version]["name"]],
                                        metadata[version], observed, images[version].stat(), identity(version, request))
                require(value["business_validation"]["remote_stat_independently_verified"] is False,
                        "portable client must not claim local stat verification")
                return result
            return value

        process = start(8, "initial-v8")
        exchange("initial-status", "status", expected_status="AUTHENTICATED_STATUS_RECEIVED")
        originals = {}
        for request in requests:
            key = "v8-" + request["id"]
            result = exchange(key, "run", 8, request, key)
            require(result["executed_now"] is True, "first v8 request did not execute")
            originals[key] = result
        check("eleven-actual-v8-native-requests", entry_count() == 11, actual_entries=entry_count())
        first = requests[0]
        replay = exchange("v8-replay", "run", 8, first, "v8-" + first["id"])
        check("same-key-replays-original-native-receipt", replay["executed_now"] is False and
              replay["native_receipt_sha256"] == originals["v8-" + first["id"]]["native_receipt_sha256"] and entry_count() == 11)
        conflicting = {**first, "byte": first["byte"] ^ 1}
        exchange("changed-identity-refused", "run", 8, conflicting, "v8-" + first["id"], expected_status="REFUSED")
        exchange("uninstalled-version-refused", "run", 9, first, "new-v9-before-switch", expected_status="REFUSED")
        check("identity-refusals-added-no-native-entry", entry_count() == 11)

        lost_request = requests[1]
        lost_key = "lost-v8-" + lost_request["id"]
        lost = exchange("lost-result", "run", 8, lost_request, lost_key, expected_status="UNKNOWN", drop=True)
        require(lost["transport_ack_received"] is True and lost["business_result_received"] is False,
                "ACK cannot grant completion")
        until = time.monotonic() + 3
        committed = state / "hia-request-ledger-v1" / (lost_key + ".committed.json")
        while not committed.exists() and time.monotonic() < until:
            time.sleep(.01)
        require(committed.exists(), "lost-result original request did not retain its actual outcome")
        recovered = exchange("lost-receipt", "receipt", 8, lost_request, lost_key)
        check("actual-reset-unknown-and-original-receipt", recovered["executed_now"] is False and entry_count() == 12)
        stop(process)
        process = start(8, "cold-v8")
        cold = exchange("cold-original-receipt", "receipt", 8, lost_request, lost_key)
        check("cold-process-keeps-original-key-and-receipt", cold["native_receipt_sha256"] == recovered["native_receipt_sha256"] and entry_count() == 12)
        stop(process)
        process = start(9, "selected-v9")
        retained = exchange("v9-reads-v8-receipt", "receipt", 8, first, "v8-" + first["id"])
        require(retained["native_receipt_sha256"] == originals["v8-" + first["id"]]["native_receipt_sha256"], "version switch replaced an old receipt")
        v9 = {}
        for request in requests:
            key = "v9-" + request["id"]
            v9[key] = exchange(key, "run", 9, request, key)
        check("eleven-actual-v9-native-requests", entry_count() == 23, actual_entries=entry_count())
        exchange("new-version-cannot-rebind-old-key", "run", 9, first, "v8-" + first["id"], expected_status="REFUSED")
        stop(process)
        process = start(8, "returned-v8")
        back = exchange("v8-reads-v9-receipt", "receipt", 9, first, "v9-" + first["id"])
        require(back["native_receipt_sha256"] == v9["v9-" + first["id"]]["native_receipt_sha256"], "return to v8 changed v9 receipt")
        exchange("new-request-after-return", "run", 8, first, "fresh-return-v8")
        check("actual-component-version-switch-and-return", entry_count() == 24,
              installed_ios_adoption_or_rollback=False)

        for kind, key in (("stage-pending", "unknown-pending-v8"), ("stage-receipt", "uncommitted-receipt-v8")):
            request_file = public / (kind + "-identity.json")
            request_file.write_bytes(canonical(identity(8, lost_request)))
            before = entry_count()
            command(kind, [images[8], kind, state, key, request_file], expected=73)
            ledger = state / "hia-request-ledger-v1"
            pending = (ledger / (key + ".pending.json")).read_bytes()
            if kind == "stage-pending":
                exchange("unknown-pending-refused", "run", 8, lost_request, key, expected_status="REFUSED")
                check("process-death-pending-kept-without-native-retry",
                      entry_count() == before and (ledger / (key + ".pending.json")).read_bytes() == pending and
                      not (ledger / (key + ".receipt.json")).exists())
            else:
                retained_receipt = (ledger / (key + ".receipt.json")).read_bytes()
                result = exchange("uncommitted-readonly", "receipt", 8, lost_request, key)
                require(result["status"] == "RETAINED_UNCOMMITTED" and not (ledger / (key + ".committed.json")).exists(),
                        "read-only receipt changed uncommitted state")
                recovered = exchange("uncommitted-recover", "run", 8, lost_request, key)
                check("process-death-receipt-recovers-without-native-reexecution",
                      recovered["status"] == "RECOVERED" and recovered["executed_now"] is False and
                      entry_count() == before + 1 and
                      (ledger / (key + ".pending.json")).read_bytes() == pending and
                      (ledger / (key + ".receipt.json")).read_bytes() == retained_receipt and
                      (ledger / (key + ".committed.json")).exists())
        stop(process)
        check("exact-actual-native-entry-total", entry_count() == 25, actual_entries=entry_count())
        actual = json.loads((session_dir / "session.json").read_bytes())
        check("all-network-operations-retain-one-original-session",
              {k: actual[k] for k in session_identity} == session_identity and actual["last_seq"] == sequence,
              completed_sequences=sequence, connections=actual["connections"],
              original_deadline_ns=actual["deadline_ns"], native_call_limit_claimed=False)
        # Retain all actual journal/entry bytes, excluding the private HMAC session.
        shutil.copytree(state, public / "original-business-state")
        reader.read_bundle(bundle, manifest_sha)
        unchanged()
        report["claims"]["actual_mac_native_lan_callbacks"] = True
        report["claims"]["ios_ui_and_transport_compiled"] = True
        report["status"] = "PASS_CLOSED_V2_MAC_NATIVE_LAN_AND_UNSIGNED_IOS_COMPONENT"
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        report["traceback"] = traceback.format_exc()
    finally:
        for process, stdout, stderr in processes:
            try:
                stop(process)
            except BaseException as error:
                report.setdefault("cleanup_errors", []).append(str(error))
            stdout.close(); stderr.close()
        if report.get("cleanup_errors"):
            report["status"] = "HOLD"
        save()
        # A session secret is never an output artifact. Fail before publication.
        index = []
        for path in sorted(public.rglob("*")):
            if path.is_file():
                raw = path.read_bytes()
                require(not any(secret in raw for secret in private_keys), "private session key found in public evidence")
                index.append({"path": str(path.relative_to(public)), **pin(raw)})
        (public / "INDEX.json").write_bytes(canonical({"source": expected_source, "files": index,
            "private_session_files_published": False, "ios_device_execution_qualified": False}))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = qualify(args.source, args.expected_source, args.output)
    print(json.dumps({"status": report["status"], "checks": len(report["checks"]),
                      "calls": len(report["calls"]), "error": report.get("error"),
                      "claims": report["claims"]}, sort_keys=True))
    return 0 if report["status"] == "PASS_CLOSED_V2_MAC_NATIVE_LAN_AND_UNSIGNED_IOS_COMPONENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
