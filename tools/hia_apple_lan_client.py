#!/usr/bin/env python3
"""Finite authenticated client for the Apple foreground LAN transport.

A transport ACK never proves business completion. This client performs no
automatic retry. For run/receipt, retain the original request key and identity.
Portable byte validation does not independently verify remote device/inode or
qualify iOS hard resource limits.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import stat
import struct
import time
import types

REQUEST_MAGIC = b"HIAPLAN1"
RESPONSE_MAGIC = b"HIAPLAR1"
REQUEST_DOMAIN = b"hepta.hia.apple-lan.request.v1\0"
RESPONSE_DOMAIN = b"hepta.hia.apple-lan.response.v1\0"
IDENTITY_FIELDS = {"id", "version", "byte", "size", "core_sha256", "prepared_manifest_sha256"}
KEY = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX32 = re.compile(r"[0-9a-f]{32}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def pin(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def ordinary(path, limit, *, private=False):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size <= limit,
                "ordinary bounded single-link file required")
        if private:
            require(before.st_uid == os.geteuid() and stat.S_IMODE(before.st_mode) == 0o600,
                    "session file must be owned by this user with mode 0600")
        chunks, remaining = [], before.st_size
        while remaining:
            block = os.read(descriptor, min(remaining, 1 << 20))
            require(bool(block), "short file")
            chunks.append(block)
            remaining -= len(block)
        require(os.read(descriptor, 1) == b"", "file grew")
        after, named = os.fstat(descriptor), path.lstat()
        identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                              s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        require(identity(before) == identity(after) == identity(named), "file identity changed")
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def integer(value, maximum, message):
    require(type(value) is int and 0 <= value <= maximum, message)
    return value


def read_session(path):
    value = json.loads(ordinary(path, 65536, private=True))
    require(type(value) is dict and value.get("schema") == "hepta.hia.apple-lan-session.v1", "session object/schema")
    require(HEX64.fullmatch(value.get("key", "")) and HEX32.fullmatch(value.get("session", "")),
            "session/key encoding")
    address = ipaddress.IPv4Address(value["bind"])
    require(any(address in ipaddress.ip_network(network)
                for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")),
            "literal private LAN IPv4 required")
    require(integer(value["port"], 65535, "port") > 0, "actual bound port required")
    return value


def read_identity(path):
    value = json.loads(ordinary(path, 4096))
    require(type(value) is dict and set(value) == IDENTITY_FIELDS, "exact six-field request identity")
    require(type(value["id"]) is str and KEY.fullmatch(value["id"]), "identity id")
    require(value["version"] in ("8", "9"), "business version")
    integer(value["byte"], 255, "byte range/type")
    integer(value["size"], 1024, "size range/type")
    for field in ("core_sha256", "prepared_manifest_sha256"):
        require(type(value[field]) is str and HEX64.fullmatch(value[field]), field)
    return value


def request_frame(session, sequence, operation, key=None, identity=None):
    require(integer(sequence, 9007199254740991, "sequence") > 0, "positive sequence")
    parts = [session["session"], str(sequence), operation]
    if operation in ("run", "receipt"):
        require(type(key) is str and KEY.fullmatch(key), "request key")
        parts.append(key)
    if operation == "run":
        require(identity is not None, "run identity")
        parts.extend((identity["id"], identity["version"], str(identity["byte"]), str(identity["size"]),
                      identity["core_sha256"], identity["prepared_manifest_sha256"]))
    require(operation in ("run", "receipt", "status"), "closed operation set")
    payload = ("\t".join(parts) + "\n").encode("ascii")
    require(0 < len(payload) <= 1024, "frame size")
    body = REQUEST_MAGIC + struct.pack("!I", len(payload)) + payload
    return body + hmac.digest(bytes.fromhex(session["key"]), REQUEST_DOMAIN + body, "sha256")


def receive_exact(connection, length, deadline):
    chunks, remaining = [], length
    while remaining:
        timeout = deadline - time.monotonic()
        require(timeout > 0, "original client deadline elapsed")
        connection.settimeout(timeout)
        block = connection.recv(remaining)
        if not block:
            raise EOFError("connection ended before the complete response")
        chunks.append(block)
        remaining -= len(block)
    return b"".join(chunks)


def response_frame(connection, session, sequence, request_sha, deadline):
    header = receive_exact(connection, 12, deadline)
    require(header[:8] == RESPONSE_MAGIC, "response magic")
    length = struct.unpack("!I", header[8:])[0]
    require(0 < length <= 1024 * 1024, "response byte limit")
    payload = receive_exact(connection, length, deadline)
    signature = receive_exact(connection, 32, deadline)
    require(hmac.compare_digest(signature, hmac.digest(bytes.fromhex(session["key"]),
                                                     RESPONSE_DOMAIN + header + payload, "sha256")),
            "response authentication")
    value = json.loads(payload)
    require(type(value) is dict and value.get("schema") == "hepta.hia.apple-lan-response.v1",
            "response schema")
    require(value.get("session") == session["session"] and type(value.get("seq")) is int
            and value["seq"] == sequence and value.get("request_sha256") == request_sha,
            "response request identity")
    base = {"schema", "session", "seq", "request_sha256", "phase"}
    phase = value.get("phase")
    expected = base if phase == "TRANSPORT_ACCEPTED" else base | ({"result"} if phase == "RESULT" else {"error"})
    require(phase in ("TRANSPORT_ACCEPTED", "RESULT", "REFUSED") and set(value) == expected,
            "closed response phase/schema")
    return value, header + payload + signature


def verify_business(result, key, identity, prepared_bundle, manifest_sha, final_image, final_image_sha, target):
    require(type(result) is dict and result.get("request_key") == key, "journal request key")
    require(result.get("identity_sha256") == hashlib.sha256(canonical(identity)).hexdigest(),
            "complete original request identity")
    require(result.get("status") in ("COMMITTED", "REPLAYED", "RECOVERED", "RETAINED_UNCOMMITTED"),
            "journal completion state")
    require(result.get("executed_now") is (result["status"] == "COMMITTED"), "execution/replay scope")
    require(HEX64.fullmatch(result.get("receipt_sha256", "")), "retained journal receipt pin")
    raw = base64.b64decode(result["native_receipt_b64"], validate=True)
    require(len(raw) <= 1024 * 1024 and hashlib.sha256(raw).hexdigest() == result.get("native_receipt_sha256"),
            "original native receipt bytes/hash")
    observed = json.loads(raw)
    require(observed == result.get("native_receipt") and observed.get("digest") == result.get("digest"),
            "native receipt JSON/digest binding")
    if "identity" in result:
        require(result["identity"] == identity, "retained identity object")
    for field in ("hard_cpu_budget_qualified", "hard_wall_budget_qualified", "hard_memory_budget_qualified",
                  "whole_native_delivery_qualified"):
        require(result.get(field) is False, "unsupported resource/delivery scope changed")

    require(HEX64.fullmatch(manifest_sha) and identity["prepared_manifest_sha256"] == manifest_sha,
            "expected prepared manifest identity")
    bundle = Path(prepared_bundle).resolve()
    manifest_raw = ordinary(bundle / "manifest.json", 16 * 1024 * 1024)
    require(hashlib.sha256(manifest_raw).hexdigest() == manifest_sha, "prepared manifest pin")
    manifest = json.loads(manifest_raw)
    require(manifest.get("schema") in ("hepta.hia.direct-apple-prepared.v1", "hepta.hia.direct-apple-prepared.v2"),
            "explicit prepared Apple schema")
    helper_raw = ordinary(bundle / "run_darwin.py", 4 * 1024 * 1024)
    require(pin(helper_raw) == {"bytes": manifest["files"]["run_darwin.py"]["bytes"],
                               "sha256": manifest["files"]["run_darwin.py"]["sha256"]},
            "prepared reader bytes differ before import")
    helper = types.ModuleType("hia_explicit_prepared_apple_reader")
    helper.__file__ = str(bundle / "run_darwin.py")
    exec(compile(helper_raw, helper.__file__, "exec"), helper.__dict__)
    manifest, files = helper.read_bundle(bundle, manifest_sha)
    require(target in ("arm64-apple-macos13.0", "arm64-apple-ios16.0"), "explicit Apple platform profile")
    choices = [item for item in manifest["objects"]
               if str(item["version"]) == identity["version"] and item["target"] == target]
    require(len(choices) == 1, "one original business object per requested version and target")
    metadata = choices[0]
    require(metadata["core_sha256"] == identity["core_sha256"], "original core identity")
    original = files[metadata["name"]]
    binary = ordinary(final_image, 128 * 1024 * 1024)
    require(type(final_image_sha) is str and HEX64.fullmatch(final_image_sha)
            and hashlib.sha256(binary).hexdigest() == final_image_sha, "independent expected final-image pin")
    require(manifest["schema"] == "hepta.hia.direct-apple-prepared.v2",
            "formal LAN profile requires the complete prepared v2 reader/client inventory")
    for name in ("apple_receipt.py", "apple_lan_client.py"):
        require(name in files and name in manifest["files"], "explicit prepared portable-reader/client closure")
        expected = manifest["files"][name]
        require(pin(files[name]) == {"bytes": expected["bytes"], "sha256": expected["sha256"]},
                "prepared portable reader/client bytes")
    require(files["apple_lan_client.py"] == ordinary(Path(__file__).resolve(), 1024 * 1024),
            "executing client differs from prepared source")
    adapter = types.ModuleType("hia_explicit_prepared_portable_receipt_reader")
    adapter.__file__ = str(bundle / "apple_receipt.py")
    exec(compile(files["apple_receipt.py"], adapter.__file__, "exec"), adapter.__dict__)
    validation = adapter.portable_receipt(helper, binary, original, metadata, observed, identity)
    return {"status": "PORTABLE_PAYLOAD_BYTES_VERIFIED", "native_receipt": pin(raw),
            "final_image": pin(binary), "original_object": pin(original),
            "prepared_manifest": pin(manifest_raw), "target": target, "validation": validation,
            "journal_receipt_sha256_observed": result["receipt_sha256"],
            "journal_envelope_independently_verified": False,
            "remote_stat_independently_verified": False,
            "ios_device_execution_independently_qualified": False,
            "hard_native_cpu_wall_as_qualified": False}


def exchange(session, sequence, operation, output, *, key=None, identity=None,
             discard_after_ack=False, prepared_bundle=None, manifest_sha=None, final_image=None, final_image_sha=None, target=None):
    output = Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    frame = request_frame(session, sequence, operation, key, identity)
    (output / "request.bin").write_bytes(frame)
    started = time.monotonic()
    deadline = started + 10.0
    report = {"schema": "hepta.hia.apple-lan-client.v1", "status": "UNKNOWN",
              "request": pin(frame), "seq": sequence, "operation": operation,
              "automatic_retries": 0, "responses": [], "transport_ack_received": False,
              "business_result_received": False, "result_frame_received": False, "ios_device_qualification": False}
    connection = None
    try:
        connection = socket.create_connection((session["bind"], session["port"]),
                                              timeout=max(0.001, deadline - time.monotonic()))
        report["socket"] = {"local": connection.getsockname(), "peer": connection.getpeername()}
        connection.settimeout(max(0.001, deadline - time.monotonic()))
        connection.sendall(frame)
        connection.shutdown(socket.SHUT_WR)
        ack, ack_raw = response_frame(connection, session, sequence, report["request"]["sha256"], deadline)
        (output / "ack.bin").write_bytes(ack_raw)
        require(ack["phase"] == "TRANSPORT_ACCEPTED", "first response must be transport ACK")
        report["responses"].append(ack)
        report["transport_ack_received"] = True
        if discard_after_ack:
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            report["reason"] = "result deliberately not read; retrieve the original key's receipt with a new sequence"
            return report
        result, result_raw = response_frame(connection, session, sequence, report["request"]["sha256"], deadline)
        (output / "result.bin").write_bytes(result_raw)
        require(result["phase"] in ("RESULT", "REFUSED"), "one final response")
        connection.settimeout(max(0.001, deadline - time.monotonic()))
        require(connection.recv(1) == b"", "extra response bytes")
        report["responses"].append(result)
        if result["phase"] == "REFUSED":
            report["status"] = "REFUSED"
            return report
        report["result_frame_received"] = True
        report["business_result_received"] = operation != "status"
        if operation == "status":
            report["status"] = "AUTHENTICATED_STATUS_RECEIVED"
        else:
            report["business_validation"] = verify_business(result["result"], key, identity,
                                                            prepared_bundle, manifest_sha, final_image, final_image_sha, target)
            report["status"] = "PORTABLE_PAYLOAD_BYTES_VERIFIED"
        return report
    except Exception as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        return report
    finally:
        if connection is not None:
            connection.close()
        report["elapsed_seconds"] = time.monotonic() - started
        raw = canonical(report) + b"\n"
        require(session["key"].encode() not in raw, "private session key must not enter evidence")
        (output / "REPORT.json").write_bytes(raw)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-file", type=Path, required=True)
    parser.add_argument("--sequence", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--operation", choices=("status", "run", "receipt"), required=True)
    parser.add_argument("--request-key")
    parser.add_argument("--request-json", type=Path)
    parser.add_argument("--prepared-bundle", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--final-image", type=Path)
    parser.add_argument("--final-image-sha256")
    parser.add_argument("--target", choices=("arm64-apple-macos13.0", "arm64-apple-ios16.0"))
    parser.add_argument("--discard-after-ack", action="store_true",
                        help="actual reset control; leaves business outcome UNKNOWN")
    args = parser.parse_args(argv)
    identity = None
    if args.operation != "status":
        require(all((args.request_key, args.request_json, args.prepared_bundle,
                     args.manifest_sha256, args.final_image, args.final_image_sha256, args.target)), "run/receipt require complete original identity and reader inputs")
        identity = read_identity(args.request_json)
    session = read_session(args.session_file)
    report = exchange(session, args.sequence, args.operation, args.output, key=args.request_key,
                      identity=identity, discard_after_ack=args.discard_after_ack,
                      prepared_bundle=args.prepared_bundle, manifest_sha=args.manifest_sha256,
                      final_image=args.final_image, final_image_sha=args.final_image_sha256, target=args.target)
    print(json.dumps({"status": report["status"], "report": str(args.output / "REPORT.json"),
                      "transport_ack_received": report["transport_ack_received"],
                      "business_result_received": report["business_result_received"],
                      "ios_device_qualification": False}, sort_keys=True))
    return 0 if report["status"] in ("PORTABLE_PAYLOAD_BYTES_VERIFIED", "AUTHENTICATED_STATUS_RECEIVED") else 3 if report["status"] == "REFUSED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
