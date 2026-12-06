#!/usr/bin/env python3
"""Independent no-business expiry observation for the immutable 0aa5 APK.

PRIVATE output. Prepare starts one new zero-request session only after the
41-connection gate has stopped its own session. Watch performs only ADB reads;
it never extends, restarts, reconnects to, or stops that new session.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback

MANIFEST = "03fa5617aad6d60da43bd867638051897256e0606909160b64879ea0b1773dfd"
MAIN = "5a2379bc084b7776a739dd46e560ab43c3a415e4408ee29cddd379c7ec263e56"
SOURCE = "0aa5af6aaf98243efed4878e670402d3b8d89354"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "watch"))
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    entry = time.monotonic_ns()
    assert sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0
    os.umask(0o077)
    root = args.root.resolve(strict=True); source = root / "source-visible-0aa5"
    sys.path.insert(0, str(source))
    from tools.hia_android_aarch64_current import (
        PACKAGE, PROFILE, canonical, load_helpers, need, pin, read_file, source_admission)
    from tools.qualify_hia_android_aarch64_current import current_gate_type, visible_session
    manifest, source_identity, texts = source_admission(source, root / "SOURCE-visible-final.json", MANIFEST)
    need(manifest["source_commit"] == SOURCE, "exact frozen source")
    helpers = load_helpers(source, texts); old = helpers["qualify_hia_android_aarch64_device"]
    reader = helpers["hia_android_aarch64_device_receipts"]
    Gate = current_gate_type(old, helpers["hia_android_app_file_observation"])
    main_raw, main_identity = read_file(root / "qualification-visible-0aa5/RESULT.json", 4 << 20)
    need(pin(main_raw)["sha256"] == MAIN, "unchanged original completed gate")
    previous = reader.document(main_raw, 4 << 20)
    need(previous["status"] == "PASS_CURRENT_DIRECT_ANDROID_FINITE_LAN_APP_RESTART"
         and len(previous["lan_exchanges"]) == 41
         and previous["checks"]["visible_stopped"]["active"] is False, "original session already stopped")
    libc = ctypes.CDLL(None, use_errno=True)
    need(libc.prctl(36, 1, 0, 0, 0) == 0, "observer owns its ADB children")
    output = root / ("expiry-" + args.phase + "-0aa5")
    output.mkdir(mode=0o700)
    stage_ns = (60 if args.phase == "prepare" else 600) * 1000000000
    gate = Gate(output, entry + stage_ns, 679857, 280492764)
    gate.report.update(schema=PROFILE + ".visible-expiry." + args.phase,
        entry_ns=entry, original_work_ns=stage_ns, source=source_identity,
        original_main_report=pin(main_raw), no_business=True, no_lan_connections=True,
        immutable_app_session_ns=600000000000)
    try:
        inventory_raw, inventory_identity = read_file(root / "device-inventory.json", 8192)
        rows = json.loads(inventory_raw)
        need(len(rows) == 1 and rows[0][1] == "device" and "model:XT2551_3" in rows[0]
             and "device:leap" in rows[0], "same named physical device")
        gate.serial = rows[0][0]
        observed, err, _ = gate.adb("same-device-inventory", ["devices", "-l"], selected=False)
        need(err == b"" and [line.split() for line in observed.decode().splitlines()[1:] if line.strip()] == rows,
             "same exact selected device")
        gate.report["device_inventory"] = inventory_identity
        for name, remote in (("apk", previous["installed"]["apk_path"]), ("elf", previous["installed"]["elf_path"])):
            argv = ["exec-out", "cat", remote] if name == "apk" else ["exec-out", "run-as", PACKAGE, "cat", remote]
            raw, err, _ = gate.adb("same-installed-" + name, argv)
            need(err == b"" and pin(raw) == previous["installed"][name], "same complete installed " + name)
        if args.phase == "prepare":
            previous_config = gate.file("lan-session-private.json")
            previous_session = reader.document(previous_config, 8192)
            need(previous_session["enabled"] is False and previous_session["connections"] == 41,
                 "no active original qualification session")
            state = gate.file("state.json"); old.save_new(output / "business-state-before.json", state)
            gate.activity("lan_start", ["--es", "bind_address", previous_session["address"], "--ei", "port", "0"])
            started, _ = gate.latest("lan_start", "LAN_READY", reader)
            session_raw = gate.file("lan-session-private.json")
            session = reader.document(session_raw, 8192)
            need(session["session"] != previous_session["session"] and session["enabled"] is True
                 and session["connections"] == 0 and session["last_sequence"] == -1
                 and session["deadline_elapsed_ns"] - session["started_elapsed_ns"] == 600000000000,
                 "new independent exact original 600-second zero-request session")
            pid = reader.integer(started["lan"]["process_id"], 1)
            uid = reader.integer(started["lan"]["process_uid"], 1)
            gate.report["checks"]["active"] = visible_session(gate, reader, session,
                active=True, process_id=pid, process_uid=uid)
            need(gate.file("state.json") == state, "session start executes no business")
            old.save_new(output / "session-private.json", session_raw)
            ticket = {"schema": PROFILE + ".visible-expiry-ticket", "source_commit": SOURCE,
                "main_report": pin(main_raw), "session": pin(session_raw), "state": pin(state),
                "process_id": pid, "process_uid": uid,
                "started_elapsed_ns": session["started_elapsed_ns"],
                "deadline_elapsed_ns": session["deadline_elapsed_ns"],
                "session_sha256": sha256(session["session"].encode("ascii")).hexdigest()}
            old.save_new(output / "TICKET.json", canonical(ticket))
            gate.report.update(status="PASS_PREPARED_ZERO_BUSINESS_EXPIRY_SESSION", ticket=ticket)
        else:
            prepare = root / "expiry-prepare-0aa5"
            prepared_raw, prepared_identity = read_file(prepare / "RESULT.json", 4 << 20)
            prepared = reader.document(prepared_raw, 4 << 20)
            need(prepared["status"] == "PASS_PREPARED_ZERO_BUSINESS_EXPIRY_SESSION"
                 and prepared["no_business"] is True and prepared["no_lan_connections"] is True,
                 "completed independently bounded preparation")
            ticket_raw, ticket_identity = read_file(prepare / "TICKET.json", 8192)
            ticket = reader.document(ticket_raw, 8192)
            session_raw, session_identity = read_file(prepare / "session-private.json", 8192)
            session = reader.document(session_raw, 8192)
            state, state_identity = read_file(prepare / "business-state-before.json", 1 << 20)
            need(ticket == prepared["ticket"] and ticket["main_report"] == pin(main_raw)
                 and ticket["source_commit"] == SOURCE and ticket["session"] == pin(session_raw)
                 and ticket["state"] == pin(state) and session["connections"] == 0 and session["last_sequence"] == -1,
                 "complete original independent preparation binding")
            need(gate.file("lan-session-private.json") == session_raw and gate.file("state.json") == state,
                 "same unchanged zero-request session and business state")
            gate.report["preparation"] = pin(prepared_raw)
            gate.report["ticket"] = ticket
            uptime, err, _ = gate.adb("device-boot-elapsed-time", ["exec-out", "cat", "/proc/uptime"])
            match = re.fullmatch(rb"([0-9]+)\.([0-9]{2}) [0-9]+\.[0-9]{2}\n", uptime)
            need(err == b"" and match is not None, "actual device elapsed clock")
            device_ns = int(match[1]) * 1000000000 + int(match[2]) * 10000000
            need(session["started_elapsed_ns"] <= device_ns < session["deadline_elapsed_ns"],
                 "watch begins inside the unchanged original app interval")
            target = time.monotonic_ns() + session["deadline_elapsed_ns"] - device_ns + 200000000
            need(target + 3000000000 < gate.deadline, "natural expiry observation fits independent original watch budget")
            gate.report["planned_watch_ns"] = target - time.monotonic_ns(); gate.save()
            while time.monotonic_ns() < target:
                time.sleep(min(10, (target - time.monotonic_ns()) / 1000000000))
            expiry_check_end = min(gate.deadline, time.monotonic_ns() + 3000000000)
            row = None; visibility_raw = None
            while time.monotonic_ns() < expiry_check_end:
                visibility_raw = gate.file("activity-visibility.json", seconds=3)
                row = reader.document(visibility_raw, 8192)
                if row.get("active") is False and row.get("observed_elapsed_ns", -1) >= session["deadline_elapsed_ns"]:
                    break
                time.sleep(0.05)
            need(row is not None and set(row) == set(("schema process_id process_uid session_sha256 original_deadline_elapsed_ns "
                 "observed_elapsed_ns active keep_screen_on show_when_locked_requested turn_screen_on_requested "
                 "keyguard_dismissed reason").split())
                 and row["schema"] == "hepta.hia.android-visible-session.v1"
                 and row["process_id"] == ticket["process_id"] and row["process_uid"] == ticket["process_uid"]
                 and row["session_sha256"] == ticket["session_sha256"]
                 and row["original_deadline_elapsed_ns"] == session["deadline_elapsed_ns"]
                 and row["observed_elapsed_ns"] >= session["deadline_elapsed_ns"]
                 and row["reason"] in ("expiry", "listener_closed")
                 and all(row[key] is False for key in ("active", "keep_screen_on", "show_when_locked_requested",
                     "turn_screen_on_requested", "keyguard_dismissed")), "natural original-deadline flag cleanup")
            for label, argv, value in (("same-uid", ["exec-out", "run-as", PACKAGE, "id", "-u"], ticket["process_uid"]),
                    ("same-pid", ["exec-out", "pidof", PACKAGE], ticket["process_id"])):
                raw, err, _ = gate.adb(label, argv, seconds=3)
                need(err == b"" and raw == (str(value) + "\n").encode(), "same unchanged application owner")
            need(gate.file("state.json") == state and gate.file("lan-session-private.json") == session_raw,
                 "zero business, zero connections, original deadline and receipts unchanged")
            for path, identity, limit in ((prepare / "RESULT.json", prepared_identity, 4 << 20),
                    (prepare / "TICKET.json", ticket_identity, 8192), (prepare / "session-private.json", session_identity, 8192),
                    (prepare / "business-state-before.json", state_identity, 1 << 20)):
                need(read_file(path, limit)[1] == identity, "immutable preparation physical binding")
            gate.report["checks"]["natural_expiry"] = row
            gate.report["checks"]["visibility_record"] = pin(visibility_raw)
            gate.report.update(status="PASS_NATURAL_600_SECOND_VISIBLE_EXPIRY", business_state_unchanged=True,
                original_session_deadline_unchanged=True, zero_request_session_unchanged=True)
        need(read_file(root / "qualification-visible-0aa5/RESULT.json", 4 << 20)[1] == main_identity,
             "original successful main gate retained")
        need(source_admission(source, root / "SOURCE-visible-final.json", MANIFEST)[1] == source_identity,
             "same immutable candidate source")
        need(len(gate.report["lan_exchanges"]) == 0, "no LAN business or transport attempts")
        if args.phase == "watch":
            need(not any(command["mutation"] for command in gate.report["commands"]), "watch performs read-only ADB")
        gate.remaining()
    except BaseException as error:
        gate.report.update(status="UNKNOWN" if isinstance(error, old.UnknownOutcome) else "FAIL",
            error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        gate.report["ended_ns"] = time.monotonic_ns(); gate.save()
        print(json.dumps({"status": gate.report["status"], "phase": args.phase,
            "commands": len(gate.report["commands"]), "lan_connections": len(gate.report["lan_exchanges"]),
            "business_requests": 0, "report": str(output / "RESULT.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
