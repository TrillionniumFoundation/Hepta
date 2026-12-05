#!/usr/bin/env python3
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
import json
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
    need(err == b"" and re.fullmatch(rb"(0|[1-9][0-9]*)\n", boot) and
         int(boot) == retained["origin"]["boot_count"] == session["boot_count"], "same actual Android boot")
    uptime, err, unused = gate.adb("retained-expired-session-clock", ["exec-out", "cat", "/proc/uptime"])
    need(err == b"" and re.fullmatch(rb"[0-9]+\.[0-9]{1,9} [0-9]+\.[0-9]{1,9}\n", uptime),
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

def terminal_listener_records(gate, retained, recovery, terminal, names_after_stop, current_pid):
    """Reread every actual named record and both force-stop absences."""
    origins = gate.report["listener_origins"]
    need(len(origins) == 2, "exact two current instances")
    old_name = "lan-listener-" + retained["origin"]["instance"] + "-origin.json"
    expected = {old_name: pin(retained["origin_raw"])}
    for row in origins:
        name = "lan-listener-" + row["value"]["instance"] + "-origin.json"
        need(name not in expected, "distinct original and new listener instances")
        expected[name] = row["record"]
    forced = gate.report["forced_stop_record"]
    need(forced["origin"] == origins[0]["record"] and forced["missing_terminal_is_not_fabricated"] is True,
         "original force-stop capture retained")
    first = "lan-listener-" + origins[0]["value"]["instance"]
    final = "lan-listener-" + origins[1]["value"]["instance"]
    previous = "lan-listener-" + retained["origin"]["instance"]
    for suffix in ("stop", "terminal"):
        expected[previous + "-" + suffix + ".json"] = None
        expected[first + "-" + suffix + ".json"] = forced[suffix]
        expected[final + "-" + suffix + ".json"] = terminal[suffix]
    present = {name for name, value in expected.items() if value is not None}
    need(record_names(gate) == present and retained["baseline_names"] <= names_after_stop,
         "complete terminal record domain contains exactly observed original instances")
    observed = {}
    for name, wanted in sorted(expected.items()):
        raw = gate.file(name, missing=wanted is None)
        if wanted is None:
            need(raw is None, "original missing record cannot acquire a later invented outcome")
            observed[name] = None
        else:
            need(pin(raw) == wanted, "whole original record bytes unchanged at terminal")
            recovery.record_payload(raw)
            observed[name] = pin(raw)
    need(record_names(gate) == present and physical_pid(gate) == current_pid,
         "same complete record domain and app process after terminal read")
    gate.report["terminal_listener_record_custody"] = {
        "records": observed, "present_records": len(present),
        "missing_records_preserved": sum(value is None for value in expected.values()),
        "full_initial_and_terminal_bytes_equal": True, "original_outcomes_reclassified": False}
    gate.save()

def stopped_record(gate, old, recovery, origin, origin_raw):
 name="lan-listener-"+origin["instance"]
 deadline=min(gate.deadline,time.monotonic_ns()+15_000_000_000)
 def read_record(suffix,missing=False):
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:raise old.UnknownOutcome("listener record read interval exhausted")
  out=gate.file(name+suffix,missing=missing,seconds=remaining)
  if time.monotonic_ns()>=deadline:raise old.UnknownOutcome("listener record read interval exhausted")
  return out
 terminal=None
 while time.monotonic_ns()<deadline:
  terminal=read_record("-terminal.json",missing=True)
  if terminal is not None:break
  time.sleep(min(0.05,max(0,(deadline-time.monotonic_ns())/1e9)))
 if terminal is None:raise old.UnknownOutcome("current listener terminal absent; stop is not terminal qualification")
 stop=read_record("-stop.json")
 checked=recovery.read_listener_terminal(origin_raw,terminal,stop)
 row=checked["reported_terminal"]
 need(row["reason"]=="lan_stop" and row["last_accepted_sequence"]==23 and row["connections"]==24 and
      row["final_config_verified"] is True and row["earlier_record_publication_failed"] is False and
      row["ended_elapsed_ns"]<=origin["session_deadline_elapsed_ns"],"same complete bounded controlled-stop observation")
 need(read_record("-origin.json")==origin_raw and read_record("-stop.json")==stop and
      read_record("-terminal.json")==terminal,"whole original listener record bytes stable")
 return checked

def run(args):
 need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated -I -B observer")
 need(type(args.episode) is str and re.fullmatch("[a-z0-9][a-z0-9_-]{0,35}",args.episode),"new immutable episode")
 root=Path(__file__).resolve().parents[1]
 need(args.output.is_absolute() and args.output!=root and root not in args.output.parents,"independent private output")
 for fixed in (root,args.failed_gate,args.failed_owner,args.source_manifest.parent,args.build_archive.parent):
  need(not args.output.is_relative_to(fixed) and not fixed.is_relative_to(args.output),
       "new output cannot alter any original input namespace")
 os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
 libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"one original child subreaper")
 gate=old=history=retained_failure=retained_v3=None
 try:
  source,texts=source_inputs(root,args.source_manifest,args.source_manifest_sha256)
  observation=captured_module(texts[OBSERVATION],"_hia_exact_app_file_observation",root/OBSERVATION)
  retained_reader=captured_module(texts[RETAINED],"_hia_retained_v3_prefix_reader",root/RETAINED)
  old=captured_module(texts[SOURCE_PATHS[3]],"_hia_original_android_owner",root/SOURCE_PATHS[3])
  # All admission/history costs belong to this entry's original interval.
  old.ENTRY_NS=ENTRY_NS
  bridge,lan,reader=old.load_helpers(texts)
  recovery=publication_reader(texts,root)
  prefix=captured_module(texts[SOURCE_PATHS[5]],"_hia_original_lan_readback",root/SOURCE_PATHS[5])
  gate=observation.gate_type(old)(args.output,ENTRY_NS+WORK_NS,args.adb_server_pid,args.adb_server_start)
  gate.report.update(schema="hepta.hia.android-retained-v3-device-observation.v1",episode=args.episode,
    source=source,product_source=PRODUCT,old_sequence_24="UNKNOWN",
    claims={"new_version_installed":False,"same_previously_installed_v3":False,"all_nine_original_receipts":False,"app_restart_same_session":False,
            "rst_original_receipt_recovered":False,"listener_terminal_observed":False,
            "new_native_executions":False,"old_sequence_24_settled":False,"old_41_connection_gate_passed":False,
            "device_os_reboot":False,"whole_runtime_pair":False})
  gate.save()
  raw,build_pin=read_file(args.build_archive,2<<20);built=build_inputs(raw,recovery)
  need(texts[SOURCE_PATHS[7]]==recovery.exact(texts[SOURCE_PATHS[7]],recovery.prior.RECOVERY,"frozen recovery") and
       texts[SOURCE_PATHS[7]]==built["recovery_raw"],"same actual packaged recovery inventory")
  plan=document(texts[SOURCE_PATHS[8]])
  need(plan["schema"]=="hepta.hia.android-listener-publication-gate-plan.v3" and
       plan["new_listener_product"]==PRODUCT and plan["record_publication_profile"]==recovery.PROFILE and
       plan["record_readbacks"]==["first-origin","restarted-origin","controlled-stop","controlled-terminal"] and
       plan["transport_attempts"]==24 and plan["target_native_executions_permitted"]==0 and
       plan["budgets"]=={"client_connection_seconds":10,"command_deadlines_never_restarted":True,
       "gate_cleanup_seconds":3,"gate_work_seconds":600,"original_adb_nproc":0,
       "server_connection_ns":8_000_000_000,"server_connections":96,"server_session_ns":600_000_000_000},
       "frozen complete recovery gate budgets")
  current_plan=document(texts[PLAN])
  need(current_plan=={"schema":"hepta.hia.android-retained-v3-recovery-plan.v1",
       "previous_source":"229b08c005f2e6bb27138f703eeea210fcb91273",
       "previous_failed_report":retained_reader.FAILED_REPORT,
       "previous_failed_content_index":retained_reader.FAILED_CONTENT_INDEX,
       "previous_installation_retained":True,"repeat_installation":False,
       "old_session_must_be_expired":True,"old_failure_reclassified":False,
       "old_sequence_24":"UNKNOWN","transport_attempts":24,"new_native_executions":0,
       "budgets":plan["budgets"],"record_readbacks":plan["record_readbacks"]},
       "explicit new current-install baseline and unchanged original gate budget")
  gate.report["build_binding"]=built["binding"];gate.report["build_archive"]=build_pin;gate.save()
  history=history_inputs(prefix,gate,reader,built)
  gate.report["retained_originals"]=history["binding"];gate.save()
  retained_failure=retained_publication_failure(texts[SOURCE_PATHS[5]],root/SOURCE_PATHS[5],gate,recovery,history["originals"])
  gate.report["retained_publication_failure"]=retained_failure["binding"];gate.save()
  originals=history["originals"]
  retained_v3=retained_reader.read_failed_v3(parent,observation,args.failed_gate,args.failed_owner,
       texts[SOURCE_PATHS[5]],root/SOURCE_PATHS[5],gate,recovery,lan,reader,built,originals)
  gate.report["retained_v3_failure"]=retained_v3["binding"];gate.save()
  selected_device(gate,history,reader)
  now,stable,original_private,original_session,baseline_names=installed_failed_baseline(
       gate,old,recovery,reader,built,retained_v3,originals)
  address_raw,err,_=gate.adb("existing-wlan-address",["exec-out","ip","-4","-o","addr","show","dev","wlan0","scope","global"])
  addresses=re.findall(rb"\binet ([0-9.]+)/[0-9]+",address_raw)
  need(err==b"" and len(addresses)==1,"one existing WLAN address")
  address=str(ipaddress.ip_address(addresses[0].decode()))
  need(ipaddress.ip_address(address).is_private and not ipaddress.ip_address(address).is_loopback,"existing private LAN")
  started,_=activity_result(gate,old,"lan_start","LAN_READY",["--es","bind_address",address,"--ei","port","0"])
  first_pid=physical_pid(gate);need(integer(started["lan"]["process_id"],1)==first_pid,"actual first current app")
  private_raw=gate.file("lan-session-private.json");session_file=args.output/"new-lan-session-private.json"
  old.save_new(session_file,private_raw);session,session_pin=lan.load_session(session_file)
  need(session["session"]!=original_session["session"] and session["key_hex"]!=original_session["key_hex"] and
       session["address"]==address and session["bundle_sha256"]==sha256(built["app_raw"]).hexdigest() and
       integer(session["connections"])==0 and integer(session["last_sequence"],-1)==-1,"one distinct declared new session")
  origin1,raw_origin1,names1=new_origin(gate,baseline_names,session,pin(built["observer_raw"]),first_pid,0,-1,recovery)
  gate.report["listener_origins"]=[{"record":pin(raw_origin1),"value":origin1}];gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin1["instance"]+"-origin.json",raw_origin1,
                     pin(built["observer_raw"]),first_pid,session["boot_count"])
  commands=fixed_commands(built["declaration"]);ready(gate.exchange(lan,session,session_pin,commands[0]))
  gate.exchange(lan,session,session_pin,commands[1],drop=True)
  first_retained=gate.exchange(lan,session,session_pin,commands[2]);row=built["declaration"]["requests"][0]
  retained,_=reader.retained(first_retained,built["app_raw"],request_id=row["request_id"],byte_value=row["byte"],size=row["size"])
  need(retained==originals[row["request_id"]],"first RST resolved only by the exact original receipt")
  config_before=gate.file("lan-session-private.json")
  need(document(config_before)["connections"]==3 and document(config_before)["last_sequence"]==2,"exact first three connections")
  gate.adb("stop-own-app",["exec-out","am","force-stop",PACKAGE],mutation=True)
  stopped,err,_=gate.adb("stopped-own-pid",["exec-out","pidof",PACKAGE],allowed=(0,1))
  need(not stopped.strip() and not err,"actual app process termination")
  # A force-stop need not execute Java onDestroy. Missing records remain missing.
  old_terminal=gate.file("lan-listener-"+origin1["instance"]+"-terminal.json",missing=True)
  old_stop=gate.file("lan-listener-"+origin1["instance"]+"-stop.json",missing=True)
  if old_terminal is not None:recovery.read_listener_terminal(raw_origin1,old_terminal,old_stop)
  gate.report["forced_stop_record"]={"origin":pin(raw_origin1),"terminal":None if old_terminal is None else pin(old_terminal),
     "stop":None if old_stop is None else pin(old_stop),"missing_terminal_is_not_fabricated":True}
  names_after_stop=record_names(gate)
  status,_=activity_result(gate,old,"status","READY");ready(status)
  next_pid=physical_pid(gate);need(next_pid!=first_pid,"actual distinct app process after force-stop")
  public=document(gate.file("lan-session.json"),8192)
  need(public.get("resumed_without_extending_deadline") is True and integer(public["process_id"],1)==next_pid,"actual same-session resume")
  after_private=gate.file("lan-session-private.json")
  need(after_private==config_before,"same full new session key/deadline/counters before the next request")
  reader.session_recovery(config_before,after_private,first_pid=first_pid,next_pid=next_pid,completed_connections=3)
  origin2,raw_origin2,names2=new_origin(gate,names_after_stop,session,pin(built["observer_raw"]),next_pid,3,2,recovery)
  need(origin2["instance"]!=origin1["instance"],"distinct current listener instance")
  gate.report["listener_origins"].append({"record":pin(raw_origin2),"value":origin2});gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin2["instance"]+"-origin.json",raw_origin2,
                     pin(built["observer_raw"]),next_pid,session["boot_count"])
  need(disk_originals(gate,recovery,reader,built,originals,"after_restart")==stable,"same whole state after restart")
  ready(gate.exchange(lan,session,session_pin,commands[3]))
  replayed=[]
  for i,row in enumerate(built["declaration"]["requests"]):
   name=row["request_id"]
   response=gate.exchange(lan,session,session_pin,commands[4+2*i])
   replayed.append(reader.replay(response,originals[name],built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"]))
   retained=gate.exchange(lan,session,session_pin,commands[5+2*i])
   original,_=reader.retained(retained,built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"])
   need(original==originals[name],"all nine post-restart exact original receipts")
  gate.exchange(lan,session,session_pin,commands[22],known_conflict=True)
  retained=gate.exchange(lan,session,session_pin,commands[23]);row=built["declaration"]["requests"][1]
  original,_=reader.retained(retained,built["app_raw"],request_id=row["request_id"],byte_value=row["byte"],size=row["size"])
  need(original==originals[row["request_id"]] and gate.sequence==24,"known conflict preserved original data and denominator")
  exchanges=read_exchanges(gate,lan,session,commands)
  events_raw=gate.file("lan-events-"+session["session"]+".json");events=validate_events(events_raw,exchanges)
  before_stop=gate.file("lan-session-private.json")
  reader.session_recovery(config_before,before_stop,first_pid=first_pid,next_pid=next_pid,completed_connections=24)
  activity_result(gate,old,"lan_stop","LAN_STOPPED")
  terminal=stopped_record(gate,old,recovery,origin2,raw_origin2)
  for suffix in ("stop","terminal"):
   name="lan-listener-"+origin2["instance"]+"-"+suffix+".json";frame=gate.file(name)
   need(pin(frame)==terminal[suffix],"same original stopped record frame")
   record_observation(gate,old,recovery,name,frame,pin(built["observer_raw"]),next_pid,session["boot_count"])
  need(len(gate.report["listener_record_readbacks"])==4,"all four distinct same-inode sync observations")
  final_private=document(gate.file("lan-session-private.json"),8192)
  want=document(before_stop,8192);want["enabled"]=False
  need(final_private==want,"controlled stop only disables the same session")
  need(physical_pid(gate)==next_pid,"same app process delivered the final stop observation")
  need(disk_originals(gate,recovery,reader,built,originals,"terminal")==stable,"all original state/receipts terminal unchanged")
  final=installed(gate,old,built["apk"],built["elf"],"terminal");need(final==now,"same complete installed package")
  terminal_listener_records(gate,retained_v3,recovery,terminal,names_after_stop,next_pid)
  gate.report["failed_v3_terminal_read"]=retained_reader.check_failed_v3(parent,retained_v3,gate.deadline)
  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)
  gate.report["failed_publication_terminal_read"]=check_predecessor(retained_failure,gate.deadline)
  need(source_inputs(root,args.source_manifest,args.source_manifest_sha256)[0]==source,"terminal full source custody")
  need(read_file(args.build_archive,2<<20)[1]==build_pin and
       old.server_identity(args.adb_server_pid,args.adb_server_start)==gate.server and
       old.read_file(Path(gate.server["executable"]),128<<20,retain=False)[1]==gate.adb_binary,"whole original build and existing ADB stable")
  gate.remaining()
  gate.report["checks"]={"replayed":replayed,"server_events":events,"terminal":terminal,
    "actual_app_processes":[first_pid,next_pid],"connections":24,"native_children_this_observation":0,
    "original_business_receipts":9,"original_business_version":9,"same_original_generation":1,
    "old_sequence_24":"UNKNOWN","historical_intervals_and_costs_retained":True}
  for flag in ("all_nine_original_receipts","app_restart_same_session","rst_original_receipt_recovered","listener_terminal_observed"):
   gate.report["claims"][flag]=True
  gate.report["status"]="PASS_NEW_ANDROID_RETAINED_V3_RECOVERY_GATE"
 except BaseException as failure:
  if gate is not None:
   gate.report.update(status="UNKNOWN" if old is not None and isinstance(failure,old.UnknownOutcome) else "FAIL",
       error=type(failure).__name__+": "+str(failure),traceback=traceback.format_exc())
  else:
   (args.output/"ADMISSION-FAILURE.json").write_bytes(canonical({"status":"FAIL","error":type(failure).__name__+": "+str(failure)}))
  raise
 finally:
  if gate is not None:
   gate.report["ended_ns"]=time.monotonic_ns();gate.save()
   print(json.dumps({"status":gate.report["status"],"report":str(args.output/"RESULT.json"),
      "command_count":len(gate.report["commands"]),"lan_connections":len(gate.report["lan_exchanges"]),
      "claims":gate.report["claims"],"old_sequence_24":"UNKNOWN"},sort_keys=True))

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--source-manifest",type=Path,required=True)
 parser.add_argument("--source-manifest-sha256",required=True)
 parser.add_argument("--build-archive",type=Path,required=True)
 parser.add_argument("--adb-server-pid",type=int,required=True)
 parser.add_argument("--adb-server-start",type=int,required=True)
 parser.add_argument("--failed-gate",type=Path,required=True)
 parser.add_argument("--failed-owner",type=Path,required=True)
 parser.add_argument("--episode",required=True)
 parser.add_argument("--output",type=Path,required=True)
 run(parser.parse_args(argv))

if __name__=="__main__":main()
