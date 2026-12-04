#!/usr/bin/env python3
"""Bounded authenticated LAN observer for the separately installed Android app.

The session key is provisioned through the device's existing authorized local
debug connection and remains in a private local file. It is never in a command
line, report, packet, or published artifact. Business operations use the actual
private IPv4 TCP connection. Dropping after the authenticated acceptance frame
retains an UNKNOWN business outcome until the original request is read back.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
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

REQUEST_MAGIC = b"HIADLAN1"
RESPONSE_MAGIC = b"HIADLAR1"
REQUEST_DOMAIN = b"hepta.hia.android-lan.request.v1\0"
RESPONSE_DOMAIN = b"hepta.hia.android-lan.response.v1\0"
MAX_RESPONSE = 4 << 20


def need(value, why):
    if not value:
        raise ValueError(why)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, "duplicate response JSON member")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("nonfinite JSON value")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def load_session(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == os.geteuid() and not (before.st_mode & 0o077)
             and 0 < before.st_size <= 8192, "session must be a private owned regular file")
        raw = stream.read(8193)
        after = os.fstat(stream.fileno())
    need((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
         == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
         and len(raw) == before.st_size, "session changed during complete readback")
    value = strict_json(raw)
    need(value.get("schema") == "hepta.hia.android-lan-private.v1" and value.get("enabled") is True,
         "closed session authority")
    need(re.fullmatch(r"[0-9a-f]{32}", value.get("session", "")) is not None
         and re.fullmatch(r"[0-9a-f]{64}", value.get("key_hex", "")) is not None,
         "session/key encoding")
    address = ipaddress.ip_address(value["address"])
    need(isinstance(address, ipaddress.IPv4Address) and address.is_private
         and not address.is_loopback and not address.is_unspecified,
         "only the selected private IPv4 LAN endpoint is allowed")
    need(type(value["port"]) is int and 1024 <= value["port"] <= 65535, "session port")
    return value, pin(raw)


def request_payload(session, sequence, command):
    need(type(sequence) is int and 0 <= sequence <= 1_000_000_000, "sequence bound")
    need(command and all(type(word) is str and word.isascii() and "\t" not in word
                         and "\n" not in word and "\r" not in word for word in command), "command encoding")
    operation = command[0]
    def integer(word, maximum):
        need(re.fullmatch(r"0|[1-9][0-9]{0,18}", word) is not None and int(word) <= maximum,
             "canonical command integer")
    if operation == "status":
        need(len(command) == 1, "closed status command")
    elif operation == "receipt":
        need(len(command) == 2 and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", command[1]) is not None,
             "closed receipt command")
    elif operation == "run":
        need(len(command) == 4 and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", command[1]) is not None,
             "closed run command")
        integer(command[2], 255); integer(command[3], 1024)
    elif operation == "select":
        need(len(command) == 3 and command[1] in ("8", "9"), "closed selection command")
        integer(command[2], 1_000_000_000)
    else:
        raise ValueError("unreviewed LAN operation")
    raw = ("\t".join([session["session"], str(sequence), *command]) + "\n").encode("ascii")
    need(len(raw) <= 1024, "request byte bound")
    return raw


def request_frame(session, payload):
    header = REQUEST_MAGIC + struct.pack(">I", len(payload))
    return header + payload + hmac.digest(bytes.fromhex(session["key_hex"]), REQUEST_DOMAIN + header + payload, "sha256")


def read_exact(stream, count, deadline, capture):
    result = bytearray()
    while len(result) < count:
        remaining = deadline - time.monotonic()
        need(remaining > 0, "whole client connection deadline")
        stream.settimeout(remaining)
        part = stream.recv(count - len(result))
        need(part, "incomplete response frame")
        capture.extend(part); result.extend(part)
        need(len(capture) <= 2 * MAX_RESPONSE + 4096, "complete response stream bound")
    return bytes(result)


def response_frame(stream, session, sequence, payload, deadline, capture):
    header = read_exact(stream, 12, deadline, capture)
    need(header[:8] == RESPONSE_MAGIC, "response magic")
    length, = struct.unpack(">I", header[8:])
    need(0 < length <= MAX_RESPONSE, "response length")
    raw = read_exact(stream, length, deadline, capture)
    mac = read_exact(stream, 32, deadline, capture)
    expected = hmac.digest(bytes.fromhex(session["key_hex"]), RESPONSE_DOMAIN + header + raw, "sha256")
    need(hmac.compare_digest(mac, expected), "response authentication")
    value = strict_json(raw)
    common = {"schema", "phase", "session", "sequence", "request_sha256"}
    phase = value.get("phase")
    extra = {"TRANSPORT_ACCEPTED": set(), "RESULT": {"result"}, "REFUSED": {"error"}}.get(phase)
    need(extra is not None and set(value) == common | extra
         and value["schema"] == "hepta.hia.android-lan-response.v1"
         and value["session"] == session["session"] and type(value["sequence"]) is int
         and value["sequence"] == sequence and value["request_sha256"] == sha256(payload).hexdigest(),
         "response does not bind the exact selected request")
    return value, header + raw + mac


def verify_execution(receipt, manifest, manifest_pin):
    need(receipt.get("status") == "EXECUTED" and receipt.get("cached") is False
         and receipt.get("operation") == "run" and receipt.get("bundle_sha256") == manifest_pin["sha256"],
         "original execution receipt authority")
    version = receipt["version"]; image = manifest["images"][str(version)]
    child, owner = receipt["child"], receipt["owner"]
    native_raw = receipt["native_stdout_utf8"].encode("utf-8")
    need(sha256(native_raw).hexdigest() == receipt["native_stdout_sha256"], "original native stdout bytes")
    native_lines = native_raw.splitlines()
    need(len(native_lines) == 2 and strict_json(native_lines[0]) == child
         and strict_json(native_lines[1]) == owner, "parsed custody differs from original child and owner records")
    need(child["kind"] == "child" and child["machine"] == "aarch64" and owner["kind"] == "owner"
         and owner["status"] == "PASS_CHILD" and child["pid"] == owner["child_pid"]
         and child["ppid"] == owner["pid"] and child["parent_death_signal"] == 9,
         "actual child/owner process custody")
    for key, expected in (("cpu_limit_seconds", 2), ("address_space_limit_bytes", 268435456), ("core_limit_bytes", 0)):
        need(child[key] == [expected, expected], "original hard and soft native limits")
    need(owner["returncode"] == 0 and owner["timed_out"] is False
         and owner["wall_limit_ns"] == 3_000_000_000 and 0 <= owner["wall_ns"] <= 3_000_000_000
         and owner["work_limit_ns"] == 2_750_000_000 and owner["cleanup_reserve_ns"] == 250_000_000
         and owner["work_deadline_ns"] - owner["started_ns"] == 2_750_000_000
         and owner["overall_deadline_ns"] - owner["started_ns"] == 3_000_000_000
         and all(owner[key] is True for key in ("child_reaped", "observed_echild", "process_group_empty",
             "cleanup_complete", "cleanup_within_deadline")), "native deadline and actual cleanup")
    need(child["byte"] == receipt["byte"] and child["size"] == receipt["size"]
         and child["readback_before_entry"] is True and child["readback_after_entry"] is True
         and child["protection"] == "r-xp" and child["payload_bytes"] == image["payload_bytes"]
         and child["payload_vaddr"] == image["payload_vaddr"]
         and child["payload_file_offset"] == image["payload_file_offset"]
         and child["payload_address"] == child["load_bias"] + image["payload_vaddr"]
         and child["entry_address"] == child["load_bias"] + image["public_entry_vaddrs"]["digest"]
         and child["file_bytes"] == image["final_bytes"] and child["inode"] > 0
         and child["payload_file_offset"] == child["mapping_file_offset"] + child["payload_address"] - child["mapping_start"]
         and child["mapped_address_space_bytes_before_readback"] <= 268435456
         and child["mapping_start"] <= child["payload_address"]
         and child["payload_address"] + image["payload_bytes"] <= child["mapping_end"],
         "installed ELF and complete loaded business range")
    before, after = bytes.fromhex(child["payload_before_hex"]), bytes.fromhex(child["payload_after_hex"])
    need(before == after and len(before) == image["payload_bytes"]
         and sha256(before).hexdigest() == image["payload_sha256"], "complete loaded machine bytes changed")
    expected_digest = sha256(bytes([receipt["byte"]]) * receipt["size"]).hexdigest()
    need(receipt["digest"] == child["digest"] == expected_digest, "independent complete SHA oracle")
    return {"version": version, "request_id": receipt["request_id"], "digest": expected_digest,
            "actual_child_pid": child["pid"], "payload": pin(before), "native_wall_ns": owner["wall_ns"]}


def exchange(session, session_pin, sequence, command, output, *, discard_result=False, manifest_raw=None):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    payload = request_payload(session, sequence, command); frame = request_frame(session, payload)
    (output / "request.frame").write_bytes(frame)
    capture = bytearray(); started = time.monotonic(); stream = None
    report = {"schema": "hepta.hia.android-lan-client-exchange.v1", "status": "FAIL",
              "session": session["session"], "sequence": sequence, "command": command,
              "selected_address": session["address"], "selected_port": session["port"],
              "private_session_pin": session_pin, "key_disclosed": False, "request": pin(payload),
              "stream_eof_observed": False,
              "request_frame": pin(frame), "client_connection_limit_seconds": 10,
              "claims": {"physical_device_identity_qualified": False, "whole_delivery_qualified": False}}
    try:
        stream = socket.socket(socket.AF_INET, socket.SOCK_STREAM); stream.settimeout(10)
        stream.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        stream.connect((session["address"], session["port"]))
        report["actual_peer"] = list(stream.getpeername()); report["actual_local"] = list(stream.getsockname())
        deadline = started + 10
        need(deadline > time.monotonic(), "whole client connect deadline")
        stream.settimeout(deadline - time.monotonic())
        stream.sendall(frame); stream.shutdown(socket.SHUT_WR)
        accepted, raw = response_frame(stream, session, sequence, payload, deadline, capture)
        (output / "accepted.frame").write_bytes(raw); report["accepted"] = accepted
        need(accepted["phase"] == "TRANSPORT_ACCEPTED", "request was not accepted by the selected server")
        if discard_result:
            stream.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            stream.close(); stream = None
            report.update(status="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT", business_outcome="UNKNOWN",
                          disconnect="actual selected LAN TCP socket closed with zero linger",
                          final_response_bytes_read=0)
        else:
            value, raw = response_frame(stream, session, sequence, payload, deadline, capture)
            (output / "result.frame").write_bytes(raw); report["response"] = value
            remaining = deadline - time.monotonic()
            need(remaining > 0, "response EOF deadline")
            stream.settimeout(remaining)
            trailing = stream.recv(1); capture.extend(trailing)
            need(not trailing, "unexpected trailing response bytes")
            report["stream_eof_observed"] = True
            need(value["phase"] == "RESULT", "request refused after transport acceptance")
            result = value["result"]
            allowed = {"status": {"READY"}, "select": {"SELECTED"}, "run": {"EXECUTED", "REPLAYED"},
                       "receipt": {"RETAINED_RECEIPT"}}[command[0]]
            need(result.get("status") in allowed, "business operation refused or returned another scope")
            if command[0] == "select":
                need(result["version"] == int(command[1]) and result["generation"] == int(command[2]) + 1,
                     "selection did not bind the requested generation")
            if command[0] == "run":
                need(result["cached"] is (result["status"] == "REPLAYED"), "cached execution scope differs")
            if manifest_raw is not None:
                manifest = strict_json(manifest_raw); manifest_pin = pin(manifest_raw)
                need(manifest["schema"] == "hepta.hia.direct-android-apk-input.v1"
                     and result["bundle_sha256"] == manifest_pin["sha256"], "exact APK asset manifest differs")
                report["apk_input"] = manifest_pin
                if result["status"] == "EXECUTED":
                    report["native_readback"] = verify_execution(result, manifest, manifest_pin)
                elif result["status"] == "RETAINED_RECEIPT":
                    retained = result["receipt_utf8"].encode("utf-8")
                    need(pin(retained) == {"bytes": result["receipt_bytes"], "sha256": result["receipt_sha256"]},
                         "retained original receipt bytes differ")
                    (output / "original-execution-receipt.json").write_bytes(retained)
                    original = strict_json(retained)
                    need(original["request_id"] == command[1] == result["request_id"], "retained request identity")
                    report["native_readback"] = verify_execution(original, manifest, manifest_pin)
            if command[0] == "run":
                need(result["request_id"] == command[1] and result["digest"]
                     == sha256(bytes([int(command[2])]) * int(command[3])).hexdigest(), "requested SHA result")
            report["status"] = "PASS_AUTHENTICATED_LAN_EXCHANGE"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    finally:
        if stream is not None:
            stream.close()
        report["wall_seconds"] = time.monotonic() - started
        report["received_stream"] = pin(bytes(capture))
        report["received_stream_kind"] = ("ENTIRE_STREAM_THROUGH_EOF" if report["stream_eof_observed"]
                                          else "READ_PREFIX_UNTIL_LOCAL_CLOSE_OR_FAILURE")
        (output / "response-stream.bin").write_bytes(capture)
        (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-file", type=Path, required=True)
    parser.add_argument("--sequence", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--apk-manifest", type=Path, required=True)
    parser.add_argument("--discard-result", action="store_true")
    parser.add_argument("command", nargs="+")
    args = parser.parse_args()
    session, session_pin = load_session(args.session_file)
    report = exchange(session, session_pin, args.sequence, args.command, args.output,
                      discard_result=args.discard_result, manifest_raw=args.apk_manifest.read_bytes())
    print(json.dumps({"status": report["status"], "report": str(args.output / "report.json"),
                      "error": report.get("error"), "wall_seconds": report["wall_seconds"]}, sort_keys=True))
    return 0 if report["status"].startswith("PASS_") else 1


if __name__ == "__main__":
    raise SystemExit(main())
