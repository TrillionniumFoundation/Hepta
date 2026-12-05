from pathlib import Path
import ast,hashlib,json
root=Path('p2-mobile-retained-v3/source')
old=(root/'tools/qualify_hia_android_listener_publication.py').read_text()
head='''#!/usr/bin/env python3
"""Independent recovery gate for the exact already-installed failed v3 prefix.

All output is PRIVATE. No install is repeated, no old session is continued, and
no previous FAIL or UNKNOWN is reclassified. Original 600+3, 24 exchanges,
nine business receipts, seven owner/transport helpers and strict frames remain.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import ipaddress
import os
from pathlib import Path
import re
import stat
import sys
import time
import traceback
import types

ENTRY_NS = time.monotonic_ns()
WORK_NS, CLEANUP_NS = 600_000_000_000, 3_000_000_000
SELF = "tools/qualify_hia_android_listener_retained_v3.py"
PARENT = "tools/qualify_hia_android_listener_publication.py"
PARENT_SHA256 = "3e9c294af44c6d65b8e7ecef03c27723f2a7a0bf26887aa8f2cb2babff8ed863"
PARENT_MANIFEST = "examples/hia_android_aarch64/listener_v3/DEVICE_SOURCE_PINS.json"
PARENT_MANIFEST_SHA256 = "06f4c25aa578bf7e39622ea28221af2cb2b854484b169b3117e5cecb70e250b0"
OBSERVATION = "tools/hia_android_app_file_observation.py"
RETAINED = "tools/hia_android_retained_publication.py"
PLAN = "examples/hia_android_aarch64/listener_v3/RETAINED_RECOVERY_GATE.json"
CURRENT_PATHS = (SELF, OBSERVATION, RETAINED, PLAN)

def _bootstrap_parent():
    path = Path(__file__).resolve().parents[1] / PARENT
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
                  "st_size", "st_mtime_ns", "st_ctime_ns")
        stamp = lambda st: tuple(getattr(st, k) for k in fields)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != 59982:
            raise ValueError("whole original parent source extent")
        pieces, size = [], 0
        while True:
            chunk = os.read(fd, min(65536, 59983-size))
            if not chunk: break
            size += len(chunk)
            if size > 59982: raise ValueError("complete original parent source bound")
            pieces.append(chunk)
        raw = b"".join(pieces)
        if (len(raw) != 59982 or sha256(raw).hexdigest() != PARENT_SHA256 or
                stamp(before) != stamp(os.fstat(fd)) or stamp(before) != stamp(path.lstat())):
            raise ValueError("whole original parent source and physical identity")
    finally:
        os.close(fd)
    module = types.ModuleType("_hia_retained_v3_fixed_parent")
    module.__file__ = str(path); sys.modules[module.__name__] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module

parent = _bootstrap_parent()
# Only fixed parent pure operations are shared. The old module is not rewritten.
for _name in ("need", "integer", "canonical", "pin", "read_file", "document",
    "captured_module", "build_inputs", "publication_reader", "history_inputs",
    "retained_publication_failure", "selected_device", "installed", "disk_originals",
    "activity_result", "ready", "record_names", "physical_pid", "new_origin",
    "record_observation", "fixed_commands", "read_exchanges", "validate_events",
    "check_history", "check_predecessor"):
    globals()[_name] = getattr(parent, _name)
PACKAGE, PRODUCT, SOURCE_PATHS = parent.PACKAGE, parent.PRODUCT, parent.SOURCE_PATHS

def source_inputs(root, manifest_path, expected_sha256):
    raw, manifest_pin = read_file(manifest_path, 1 << 20)
    need(type(expected_sha256) is str and re.fullmatch("[0-9a-f]{64}", expected_sha256) and
         sha256(raw).hexdigest() == expected_sha256, "whole new source manifest commitment")
    manifest = document(raw)
    paths = set(SOURCE_PATHS) | {PARENT_MANIFEST} | set(CURRENT_PATHS)
    need(type(manifest) is dict and set(manifest) == {"schema", "parent_source", "parent_manifest_sha256", "files"}
         and manifest["schema"] == "hepta.hia.android-retained-v3-device-source.v1"
         and manifest["parent_source"] == "229b08c005f2e6bb27138f703eeea210fcb91273"
         and manifest["parent_manifest_sha256"] == PARENT_MANIFEST_SHA256
         and set(manifest["files"]) == paths, "closed explicit retained-v3 source domain")
    inherited, texts = parent.source_inputs(root, root / PARENT_MANIFEST, PARENT_MANIFEST_SHA256)
    rows, directories = {}, dict(inherited["directories"])
    for name in sorted(paths):
        current = root
        for part in Path(name).parts[:-1]:
            current /= part
            need(stat.S_ISDIR(current.lstat().st_mode), "ordinary retained-v3 source directory")
            directories.setdefault(str(current), parent.stamp(current.lstat()))
        data, row = read_file(root / name, 1 << 20)
        want = manifest["files"][name]
        need(type(want) is dict and set(want) == {"bytes", "sha256", "git_blob", "mode"} and
             type(want["bytes"]) is int and type(want["mode"]) is int and want["mode"] == 0o644 and
             {k: row[k] for k in want} == want, "complete current source bytes/Git/mode")
        if name in texts: need(data == texts[name], "same complete unchanged parent source")
        texts[name], rows[name] = data, row
    for name, expected in directories.items():
        need(parent.stamp(Path(name).lstat()) == expected, "complete current source directories stable")
    return {"manifest": manifest_pin, "files": rows, "directories": directories,
            "complete_original_parent": inherited}, texts

def installed_failed_baseline(gate, old, recovery, reader, built, retained, originals):
    now = installed(gate, old, built["apk"], built["elf"], "retained-v3")
    need(now == retained["report"]["installed"]["current"], "same actual previously installed v3 APK and ELF")
    stable = disk_originals(gate, recovery, reader, built, originals, "retained_v3_baseline")
    need(stable == retained["state"], "complete original state retained after prior failure")
    private_raw = gate.file("lan-session-private.json")
    need(private_raw == retained["private_raw"], "same stopped failed-session bytes/counters/deadline")
    session = document(private_raw, 8192)
    stopped, err, unused = gate.adb("retained-stopped-own-pid", ["exec-out", "pidof", PACKAGE], allowed=(0, 1))
    need(stopped == err == b"", "prior force-stopped process remains absent before new mutation")
    baseline = record_names(gate)
    need(baseline == retained["baseline_names"], "exact already-existing v3 record baseline")
    origin_name = "lan-listener-" + retained["origin"]["instance"]
    need(gate.file(origin_name + "-origin.json") == retained["origin_raw"] and
         gate.file(origin_name + "-terminal.json", missing=True) is None and
         gate.file(origin_name + "-stop.json", missing=True) is None,
         "old origin unchanged and actual force-stop records remain absent")
    boot, err, unused = gate.adb("retained-current-boot", ["exec-out", "settings", "get", "global", "boot_count"])
    need(err == b"" and re.fullmatch(rb"(0|[1-9][0-9]*)\\n", boot) and
         int(boot) == retained["origin"]["boot_count"] == session["boot_count"], "same actual Android boot")
    uptime, err, unused = gate.adb("retained-expired-session-clock", ["exec-out", "cat", "/proc/uptime"])
    need(err == b"" and re.fullmatch(rb"[0-9]+\\.[0-9]{1,9} [0-9]+\\.[0-9]{1,9}\\n", uptime),
         "complete actual Android boot elapsed clock")
    seconds, fraction = uptime.split()[0].split(b".")
    elapsed = int(seconds) * 1_000_000_000 + int(fraction.ljust(9, b"0"))
    need(elapsed >= session["deadline_elapsed_ns"], "old session expired; never renew or resume its allowance")
    gate.report["retained_v3_live_baseline"] = {"installed": now, "state": pin(stable), "private": pin(private_raw),
        "origin": pin(retained["origin_raw"]), "old_terminal": None, "old_stop": None,
        "boot_observation": pin(boot), "boot_elapsed_observation": pin(uptime), "old_session_expired": True,
        "old_outcome_reclassified": False, "old_native_executions": 0}
    gate.report["installed"] = {"current": now, "retained_previous_upgrade": True}
    gate.report["claims"]["same_previously_installed_v3"] = True; gate.save()
    status, unused = activity_result(gate, old, "status", "READY"); ready(status)
    need(gate.file("lan-session-private.json") == private_raw and record_names(gate) == baseline,
         "status cannot renew the old expired session or append an old-instance origin")
    return now, stable, private_raw, session, baseline

def baseline_terminal(gate, retained, names_after_stop):
    name = "lan-listener-" + retained["origin"]["instance"]
    need(gate.file(name + "-origin.json") == retained["origin_raw"] and
         gate.file(name + "-terminal.json", missing=True) is None and
         gate.file(name + "-stop.json", missing=True) is None,
         "terminal observation retains old failed-instance bytes and missing records")
    need(retained["baseline_names"] <= record_names(gate) and retained["baseline_names"] <= names_after_stop,
         "new episode never erases original instance inventory")
'''
start=old.index('def stopped_record(')
end=old.index('\ndef run(',start)
stopped=old[start:end]
a=stopped.index('  out,err,result=gate.adb(')
b=stopped.index('\n  return out',a)+len('\n  return out')
stopped=stopped[:a]+'''  out=gate.file(name+suffix,missing=missing,seconds=remaining)
  if time.monotonic_ns()>=deadline:raise old.UnknownOutcome("listener record read interval exhausted")
  return out'''+stopped[b:]
start=old.index('def run(');end=old.index('\ndef main(',start)
run=old[start:end]
run=run.replace('gate=old=history=retained_failure=None','gate=old=history=retained_failure=retained_v3=None')
run=run.replace('  old=captured_module(','''  observation=captured_module(texts[OBSERVATION],"_hia_exact_app_file_observation",root/OBSERVATION)
  retained_reader=captured_module(texts[RETAINED],"_hia_retained_v3_prefix_reader",root/RETAINED)
  old=captured_module(''',1)
run=run.replace('gate=old.Gate(', 'gate=observation.gate_type(old)(')
run=run.replace('schema="hepta.hia.android-listener-publication-device-observation.v3"','schema="hepta.hia.android-retained-v3-device-observation.v1"')
run=run.replace('claims={"new_version_installed":False,','claims={"new_version_installed":False,"same_previously_installed_v3":False,')
marker='  gate.report["build_binding"]=built["binding"];gate.report["build_archive"]=build_pin;gate.save()'
insert='''  current_plan=document(texts[PLAN])
  need(current_plan=={"schema":"hepta.hia.android-retained-v3-recovery-plan.v1",
       "previous_source":"229b08c005f2e6bb27138f703eeea210fcb91273",
       "previous_failed_report":retained_reader.FAILED_REPORT,
       "previous_failed_content_index":retained_reader.FAILED_CONTENT_INDEX,
       "previous_installation_retained":True,"repeat_installation":False,
       "old_session_must_be_expired":True,"old_failure_reclassified":False,
       "old_sequence_24":"UNKNOWN","transport_attempts":24,"new_native_executions":0,
       "budgets":plan["budgets"],"record_readbacks":plan["record_readbacks"]},
       "explicit new current-install baseline and unchanged original gate budget")\n'''
run=run.replace(marker,insert+marker)
a=run.index('  original_apk=retained_failure["apk"]')
b=run.index('  address_raw,err,_=gate.adb(',a)
replacement='''  retained_v3=retained_reader.read_failed_v3(parent,observation,args.failed_gate,args.failed_owner,
       texts[SOURCE_PATHS[5]],root/SOURCE_PATHS[5],gate,recovery,lan,reader,built,originals)
  gate.report["retained_v3_failure"]=retained_v3["binding"];gate.save()
  now,stable,original_private,original_session,baseline_names=installed_failed_baseline(
       gate,old,recovery,reader,built,retained_v3,originals)
'''
run=run[:a]+replacement+run[b:]
marker='  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)'
run=run.replace(marker,'''  baseline_terminal(gate,retained_v3,names_after_stop)
  gate.report["failed_v3_terminal_read"]=retained_reader.check_failed_v3(parent,retained_v3,gate.deadline)
'''+marker)
run=run.replace('"PASS_NEW_ANDROID_PUBLICATION_RECOVERY_GATE"','"PASS_NEW_ANDROID_RETAINED_V3_RECOVERY_GATE"')
main=old[old.index('def main('):]
main=main.replace(' parser.add_argument("--episode",required=True)',' parser.add_argument("--failed-gate",type=Path,required=True)\n parser.add_argument("--failed-owner",type=Path,required=True)\n parser.add_argument("--episode",required=True)')
out=head+'\n'+stopped+'\n'+run+'\n'+main
ast.parse(out)
(root/'tools/qualify_hia_android_listener_retained_v3.py').write_text(out)
base=json.loads((root/'examples/hia_android_aarch64/listener_v3/RECOVERY_GATE.json').read_bytes())
plan={"schema":"hepta.hia.android-retained-v3-recovery-plan.v1",
 "previous_source":"229b08c005f2e6bb27138f703eeea210fcb91273",
 "previous_failed_report":{"bytes":185385,"sha256":"c59be577e1680c63d384550fecf9d7a83ba99baa7f3e4e699a8e7b337ce82b38"},
 "previous_failed_content_index":{"bytes":40539,"sha256":"6aaef5c4bc61d345f0af9bace3a08ceaab86e907d439c6c66b28737d9ef75eec"},
 "previous_installation_retained":True,"repeat_installation":False,"old_session_must_be_expired":True,
 "old_failure_reclassified":False,"old_sequence_24":"UNKNOWN","transport_attempts":24,"new_native_executions":0,
 "budgets":base["budgets"],"record_readbacks":base["record_readbacks"]}
(root/'examples/hia_android_aarch64/listener_v3/RETAINED_RECOVERY_GATE.json').write_text(json.dumps(plan,sort_keys=True,indent=2)+'\n')
print(json.dumps({"new_entry_bytes":len(out.encode()),"new_entry_sha256":hashlib.sha256(out.encode()).hexdigest(),"source_ast_valid":True}))
