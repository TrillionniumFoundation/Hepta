#!/usr/bin/env python3
"""One new same-signer Android upgrade and existing-receipt recovery observation.

All output is PRIVATE. Original session 24 remains UNKNOWN. This entry point
never invokes a finite/native test or creates a new business request. The nine
original full receipts are mandatory, including their original native owners.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha1, sha256
import hmac
from io import BytesIO
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
import time
import traceback
import types
import zipfile

ENTRY_NS = time.monotonic_ns()
WORK_NS, CLEANUP_NS = 600_000_000_000, 3_000_000_000
PACKAGE = "org.hepta.directarm64.v9"
PRODUCT = "7d8c1a077bc055b01d11e89507b6e7f0998d2487"
BUILD_ARCHIVE = (754695, "27c6450fd0d596550652cee92e7bfdc38dc5a097173a3daacddbec320e3da055")
NEW_APK = (62144, "6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca")
SOURCE_MANIFEST = "18877c0bab14473baa8ff876099ec38498378f54d7070c4cbfba04ad2332b6b1"
ORIGINAL_INVENTORY = (209039, "e7abad1335d2a2655728eaee625beb3f47a1e8febf84239e5d3f5cf77d8191e9")
ORIGINAL_INVENTORY_PATH = Path("/home/qq/HeptaRuntimeTasks/hia-android-original-lan-prefix-audit-20261204-b1359-v1/PRIVATE-INVENTORY.json")
FIELDS = ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
SOURCE_PATHS = (
 "tools/hia_android_aarch64_bridge.py", "tools/hia_android_lan_client.py",
 "tools/hia_android_aarch64_device_receipts.py", "tools/qualify_hia_android_aarch64_device.py",
 "tools/hia_android_listener_recovery.py", "tools/hia_android_original_lan_prefix.py",
 "tools/qualify_hia_android_listener_recovery.py",
 "examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json",
 "examples/hia_android_aarch64/listener_v2/RECOVERY_GATE.json")
ORIGINAL_HELPERS = {
 "tools/hia_android_aarch64_bridge.py":"c152c2bfdebc22cc8db577a9fab71cdc25834a02",
 "tools/hia_android_lan_client.py":"09b3874aa21cc7076ae3193392adbecee4bc587e",
 "tools/hia_android_aarch64_device_receipts.py":"766d3ff1ee4496a3fc56b61f28afb305017cc4b1",
 "tools/qualify_hia_android_aarch64_device.py":"0142cda631c84b66af77a5ca4db2629c73f5fada",
 "tools/hia_android_original_lan_prefix.py":"591882a9830dcdfdce98a8e35ee60fae25537a2c",
 "tools/hia_android_listener_recovery.py":"01532ac99a96858ff2288e94888cbd354a695ed5"}
RECORD = re.compile(r"lan-listener-([0-9a-f]{32})-(origin|stop|terminal)\.json")
COMMAND_LABELS = ("preprocess-observer","compile-observer","preprocess-runtime","compile-runtime","link","readelf",
                  "javac","d8","aapt2","zipalign","verify-original-apk","apksigner","verify-apk")

def need(ok, reason):
 if not ok:raise ValueError(reason)

def integer(x, low=0, high=(1<<63)-1):
 need(type(x) is int and low<=x<=high,"exact integer range")
 return x

def canonical(x):
 return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def pin(raw):
 need(type(raw) is bytes,"complete byte input")
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def git(raw):
 return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def stamp(st):
 return {key:getattr(st,key) for key in FIELDS}

def read_file(path, maximum):
 fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  first=os.fstat(fd)
  need(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and 0<=first.st_size<=maximum,"bounded single-link ordinary file")
  parts=[];size=0
  while True:
   part=os.read(fd,min(65536,maximum+1-size))
   if not part:break
   size+=len(part);need(size<=maximum,"complete file bound");parts.append(part)
  raw=b"".join(parts)
  need(len(raw)==first.st_size and stamp(first)==stamp(os.fstat(fd))==stamp(Path(path).lstat()),"full fd/path physical binding")
  return raw,{**pin(raw),"git_blob":git(raw),"mode":stat.S_IMODE(first.st_mode),"physical":stamp(first)}
 finally:os.close(fd)

def document(raw, maximum=4<<20):
 need(type(raw) is bytes and len(raw)<=maximum,"complete bounded JSON")
 def pairs(items):
  out={}
  for key,value in items:
   need(key not in out,"duplicate JSON member");out[key]=value
  return out
 def constant(_):raise ValueError("nonfinite JSON")
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)

def source_inputs(root, manifest_path, expected_sha256):
 need(root.is_absolute() and root.resolve(strict=True)==root,"ordinary absolute source root")
 raw,manifest_pin=read_file(manifest_path,1<<20)
 need(type(expected_sha256) is str and re.fullmatch("[0-9a-f]{64}",expected_sha256) and
      sha256(raw).hexdigest()==expected_sha256,"complete frozen device source manifest")
 manifest=document(raw)
 need(type(manifest) is dict and set(manifest)=={"schema","apk_product_source","original_device_observer","build_archive","files"} and
      manifest["schema"]=="hepta.hia.android-listener-recovery-device-source.v1" and
      manifest["apk_product_source"]==PRODUCT and manifest["original_device_observer"]=="9ff5abc56614b7b12e81bf90bcd05a7806463a7e" and
      manifest["build_archive"]==dict(zip(("bytes","sha256"),BUILD_ARCHIVE)) and
      set(manifest["files"])==set(SOURCE_PATHS),"closed exact source/profile domain")
 directories={str(root):stamp(root.lstat())};texts={};files={}
 for name in SOURCE_PATHS:
  current=root
  for part in PurePosixPath(name).parts[:-1]:
   current/=part;need(stat.S_ISDIR(current.lstat().st_mode),"ordinary source directory")
   directories.setdefault(str(current),stamp(current.lstat()))
  data,row=read_file(root/name,1<<20);expected=manifest["files"][name]
  need(type(expected) is dict and set(expected)=={"bytes","sha256","git_blob","mode"} and
       type(expected["bytes"]) is int and type(expected["mode"]) is int and expected["mode"]==0o644 and
       {k:row[k] for k in expected}==expected,"whole selected source bytes/Git/mode")
  if name in ORIGINAL_HELPERS:need(row["git_blob"]==ORIGINAL_HELPERS[name],"unchanged original owner/transport/reader body")
  texts[name]=data;files[name]=row
 for name,expected in directories.items():need(stamp(Path(name).lstat())==expected,"source directory stability")
 return {"manifest":manifest_pin,"files":files,"directories":directories},texts

def captured_module(raw, name, path):
 module=types.ModuleType(name);module.__file__=str(path);sys.modules[name]=module
 exec(compile(raw,str(path),"exec"),module.__dict__)
 return module

def zip_members(raw, maximum, count):
 need(len(raw)<=maximum,"complete ZIP bound")
 with zipfile.ZipFile(BytesIO(raw)) as z:
  infos=z.infolist()
  need(len(infos)<=count and len(infos)==len({x.filename for x in infos}),"unique complete ZIP members")
  result={}
  for row in infos:
   name=PurePosixPath(row.filename)
   need(not name.is_absolute() and ".." not in name.parts and str(name)==row.filename and
        not row.is_dir() and 0<=row.file_size<=8<<20,"ordinary bounded ZIP member")
   data=z.read(row);need(len(data)==row.file_size,"full CRC member")
   result[row.filename]=data
  return result

def build_inputs(raw, recovery):
 need((len(raw),sha256(raw).hexdigest())==BUILD_ARCHIVE,"exact original successful/failed build archive")
 files=zip_members(raw,2<<20,256)
 need(len(files)==161 and "COLLECTION-MANIFEST.json" in files,"whole original build collection")
 inventory=document(files["COLLECTION-MANIFEST.json"])
 need(canonical(inventory)==files["COLLECTION-MANIFEST.json"] and
      set(inventory["files"])==set(files)-{"COLLECTION-MANIFEST.json"} and len(inventory["files"])==160,
      "exact original file denominator")
 for name,row in inventory["files"].items():
  need(pin(files[name])=={k:row[k] for k in ("bytes","sha256")} and git(files[name])==row["git_blob"],"whole original build member pin")
 reports={};costs=[]
 for label,count in (("failed-5544",7),("public-sdk-7d8",13)):
  prefix=label+"/build-v1/";report=document(files[prefix+"REPORT.json"])
  need(report["status"]==("FAIL" if count==7 else "PASS_BUILD") and len(report["commands"])==count,"retained failed/new build outcomes")
  for i,command in enumerate(COMMAND_LABELS[:count]):
   sub=prefix+"commands/"+str(i).zfill(3)+"-"+command+"/"
   actual=document(files[sub+"RESULT.json"]);intent=document(files[sub+"INTENT.json"])
   need(actual==report["commands"][i] and {k:actual[k] for k in intent}==intent,"full original owner intent/result")
   need(integer(actual["seconds"])==120 and integer(actual["cleanup_seconds"])==3 and
        actual["terminal_echild"] is True and actual["timed_out"] is False and actual["cleanup_error"] is None,
        "all original command bounds and closure")
   need(type(actual["returncode"]) is int and actual["returncode"]==(1 if count==7 and i==6 else 0),"retained original returncode")
   need(integer(actual["elapsed_ns"],1)==actual["ended_ns"]-actual["started_ns"] and actual["elapsed_ns"]<=120_000_000_000,
        "original full elapsed")
   for stream in ("stdout","stderr"):need(pin(files[sub+stream])==actual[stream],"complete original command stream")
   costs.append({"source":label,"ordinal":i,"record":pin(files[sub+"RESULT.json"]),
                "started_ns":actual["started_ns"],"ended_ns":actual["ended_ns"],"elapsed_ns":actual["elapsed_ns"]})
  source=document(files[label+"/source/examples/hia_android_aarch64/listener_v2/APP_SOURCE_PINS.json"])
  need(len(source["files"])==11,"complete builder source selection")
  for name,row in source["files"].items():
   data=files[label+"/source/"+name]
   need(pin(data)=={k:row[k] for k in ("bytes","sha256")} and git(data)==row["git_blob"] and row["mode"]==0o644,
        "normal builder complete source closure")
   need(report["source"]["files"][name]==inventory["files"][label+"/source/"+name],"source and original physical collection")
  reports[label]=report
 prefix="public-sdk-7d8/build-v1/";report=reports["public-sdk-7d8"]
 for flag in ("passed","built","debug_signed","sources_unchanged","tools_unchanged","complete_original_native_bytes_equal",
              "original_certificate_equal","original_key_unchanged","original_nine_recovery_only"):
  need(report[flag] is True,"actual completed normal build")
 need(all(v is False for v in report["claims"].values()),"no inherited device qualification")
 apk=files[prefix+"hia-android-listener-recovery-v2.apk"];elf=files[prefix+"libhia_sha_v9.so"]
 need((len(apk),sha256(apk).hexdigest())==NEW_APK and (len(elf),sha256(elf).hexdigest())==recovery.ORIGINAL_ELF,
      "whole new APK and unchanged original native ELF")
 packaged=zip_members(apk,2<<20,64)
 need({k:pin(v) for k,v in packaged.items()}==report["apk_members"] and
      packaged["lib/arm64-v8a/libhia_sha_v9.so"]==elf,"complete packaged native/member relation")
 for name in ("android-manifest.json","listener-observer.json","recovery-inventory.json"):
  need(packaged["assets/"+name]==files[prefix+"assets/"+name],"complete original packaged asset")
 app=packaged["assets/android-manifest.json"];observer_raw=packaged["assets/listener-observer.json"]
 need((len(app),sha256(app).hexdigest())==recovery.AUTHORITY,"unchanged historical authority")
 observer=document(observer_raw)
 need(observer["android_version_code"]==2 and observer["current_source_manifest_sha256"]==SOURCE_MANIFEST and
      observer["native_reexecution_enabled"] is False and observer["original_sequence_24"]=="UNKNOWN" and
      observer["current_main_activity"]==pin(files[prefix+"MainActivity.java"]) and
      observer["current_listener_state"]==pin(files[prefix+"HiaListenerState.java"]),"actual current listener authority")
 for i,label in ((10,"verify-original-apk"),(12,"verify-apk")):
  need(recovery.signature(files[prefix+"commands/"+str(i).zfill(3)+"-"+label+"/stdout"])==recovery.CERTIFICATE_SHA256,
       "actual old/new signature verification")
 recovery_raw=packaged["assets/recovery-inventory.json"]
 declaration=recovery.recovery_inventory(recovery_raw)
 return {"apk":apk,"elf":elf,"app_raw":app,"observer_raw":observer_raw,"observer":observer,
         "recovery_raw":recovery_raw,"declaration":declaration,
         "binding":{"archive":pin(raw),"apk":pin(apk),"elf":pin(elf),"historical_authority":pin(app),
                    "listener_observer":pin(observer_raw),"product_source":PRODUCT,
                    "certificate_sha256":recovery.CERTIFICATE_SHA256,"original_commands":costs,
                    "old_failed_build_retained":True,"old_sequence_24":"UNKNOWN"}}

def history_inputs(prefix, gate, reader, built):
 # Original pure reader body is exact. Only its private output and observation
 # interval are selected; the existing 55-second read bound remains inside the
 # enclosing new 600-second interval. It has no subprocess or network dispatch.
 raw,original_inventory_pin=read_file(ORIGINAL_INVENTORY_PATH,4<<20)
 need((len(raw),sha256(raw).hexdigest())==ORIGINAL_INVENTORY,"complete original custody inventory")
 original_inventory=document(raw)
 prefix.START=time.monotonic_ns();prefix.END=min(gate.deadline,prefix.START+55_000_000_000)
 prefix.OUTPUT=gate.output/"retained-original-readback"
 prefix.main()
 need(prefix.META==original_inventory["files"] and prefix.DIRS==original_inventory["directories"],
      "all 369 original complete bytes, paths and physical identities")
 report=document((prefix.OUTPUT/"READBACK.json").read_bytes())
 need(report["whole_original_gate_status"]=="UNKNOWN" and report["unsettled_connection"]["reissued"] is False and
      report["full_original_files"]==369 and report["full_original_bytes"]==31106879,"original unknown and full denominator")
 req=prefix.doc("gate-owner/request.json")
 need(req["job_id"]=="1a2427aa05f-e37d-b0af","one original failed owner")
 args=req["args"];need(args.count("--device-inventory")==1,"original selected device inventory")
 inventory_path=Path(args[args.index("--device-inventory")+1]);device_raw,device_pin=read_file(inventory_path,8192)
 old=prefix.doc("gate/RESULT.json")
 need(device_pin==old["device_inventory"],"complete original physical device selection")
 originals={}
 for row in built["declaration"]["requests"]:
  name=row["request_id"];data=prefix.DATA["gate/original-"+name+".json"]
  need(pin(data)=={"bytes":row["receipt_bytes"],"sha256":row["receipt_sha256"]},"all original commitment bytes")
  reader.execution(data,built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"]);originals[name]=data
 return {"prefix":prefix,"original_inventory_pin":original_inventory_pin,"original_inventory_raw":raw,
         "device_inventory_path":inventory_path,"device_inventory_raw":device_raw,"device_inventory_pin":device_pin,
         "originals":originals,"report":report,"old_gate":old,
         "binding":{"report":pin((prefix.OUTPUT/"READBACK.json").read_bytes()),"original_inventory":original_inventory_pin,
                    "gate":pin(prefix.DATA["gate/RESULT.json"]),"original_whole_status":"UNKNOWN",
                    "original_deadline_ns":old["original_deadline_ns"],"original_ended_ns":old["ended_ns"],
                    "all_historical_costs_retained":True,"new_native_executions":0}}

def check_history(history, deadline):
 started=time.monotonic_ns()
 need(started<deadline,"original new gate interval not renewed")
 read_deadline=min(deadline,started+55_000_000_000)
 def remaining():
  need(time.monotonic_ns()<read_deadline,"terminal read-only interval exhausted")
 remaining();files=0;total=0
 prefix=history["prefix"]
 for label,row in prefix.META.items():
  remaining();raw,physical=read_file(Path(row["original_path"]),4<<20);remaining()
  need(raw==prefix.DATA[label] and physical["physical"]==row["physical"],"terminal complete historical file")
  files+=1;total+=len(raw)
 for path,row in prefix.DIRS.items():
  remaining()
  need(stamp(Path(path).lstat())==row["physical"] and sorted(os.listdir(path))==row["names"],"terminal historical directories")
  remaining()
 remaining();raw,p=read_file(ORIGINAL_INVENTORY_PATH,4<<20);remaining()
 need(raw==history["original_inventory_raw"] and p==history["original_inventory_pin"],"original custody inventory unchanged")
 files+=1;total+=len(raw)
 remaining();device=read_file(history["device_inventory_path"],8192);remaining()
 need(device==(history["device_inventory_raw"],history["device_inventory_pin"]),
      "original device inventory unchanged")
 files+=1;total+=len(device[0]);ended=time.monotonic_ns()
 need(ended<read_deadline,"terminal full read did not overrun its original interval")
 return {"started_ns":started,"ended_ns":ended,"deadline_ns":read_deadline,
         "original_gate_deadline_ns":deadline,"files":files,"bytes":total,
         "initial_read_interval_unchanged":True,"business_dispatched":False}

def selected_device(gate, history, reader):
 rows=document(history["device_inventory_raw"],8192)
 need(type(rows) is list and len(rows)==1 and type(rows[0]) is list and len(rows[0])>=2 and
      rows[0][1]=="device" and not rows[0][0].startswith("emulator-") and
      "model:XT2551_3" in rows[0] and "device:leap" in rows[0],"one original physical Motorola")
 gate.serial=rows[0][0]
 need(type(gate.serial) is str and re.fullmatch("[A-Za-z0-9._:-]{1,128}",gate.serial),"closed selected serial")
 out,err,_=gate.adb("existing-devices",["devices","-l"],selected=False)
 need(err==b"" and [line.split() for line in out.decode().splitlines()[1:] if line.strip()]==rows,"same current original device")
 meta={}
 for prop in ("ro.product.cpu.abi","ro.product.model","ro.product.device","ro.build.version.sdk","ro.kernel.qemu"):
  out,err,_=gate.adb("property-"+prop.replace(".","-"),["exec-out","getprop",prop]);need(err==b"","complete property")
  meta[prop]=out.decode().strip()
 enforcing,err,_=gate.adb("selinux",["exec-out","getenforce"])
 need(meta==history["old_gate"]["device"] and err==b"" and enforcing.strip()==b"Enforcing","same original actual device ABI/settings")
 gate.report["device_inventory"]=history["device_inventory_pin"];gate.report["device"]=meta

def installed(gate, old, apk, elf, label):
 raw,err,_=gate.adb(label+"-package-path",["exec-out","pm","path",PACKAGE]);need(err==b"","installed base path")
 apk_path,elf_path=old.installed_package_paths(raw)
 data,err,_=gate.adb(label+"-apk",["exec-out","cat",apk_path]);need(err==b"" and data==apk,"whole installed APK")
 native,err,_=gate.adb(label+"-elf",["exec-out","run-as",PACKAGE,"cat",elf_path])
 need(err==b"" and native==elf,"whole installed native ELF")
 return {"apk_path":apk_path,"elf_path":elf_path,"apk":pin(data),"elf":pin(native)}

def disk_originals(gate, recovery, reader, built, originals, label):
 state_raw=gate.file("state.json")
 data={}
 for row in built["declaration"]["requests"]:
  name=row["request_id"];raw=gate.file("request-"+name+".json")
  need(raw==originals[name],"full unchanged original device receipt")
  data[name]=raw
 recovery.recovery_state(document(state_raw),data,built["recovery_raw"])
 reader.state(state_raw,built["app_raw"],data,generation=1)
 gate.report.setdefault("original_storage",{})[label]={"state":pin(state_raw),"receipts":{k:pin(v) for k,v in data.items()}}
 gate.save()
 return state_raw

def latest_stamp(gate, seconds=15):
 out,err,_=gate.adb("latest-physical",["exec-out","run-as",PACKAGE,"stat","-c","%d:%i:%s:%Y:%Z","files/latest.json"],seconds=seconds)
 need(err==b"" and re.fullmatch(rb"[0-9]+:[0-9]+:[0-9]+:[0-9]+:[0-9]+\n",out),"actual latest ordinary file tuple")
 return tuple(map(int,out.strip().split(b":")))

def activity_result(gate, old, operation, status, extra=()):
 before=latest_stamp(gate)
 gate.activity(operation,extra)
 deadline=min(gate.deadline,time.monotonic_ns()+15_000_000_000)
 while time.monotonic_ns()<deadline:
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:break
  first=latest_stamp(gate,remaining)
  if first!=before:
   remaining=(deadline-time.monotonic_ns())/1e9
   if remaining<=0:break
   raw,err,_=gate.adb("read-fresh-latest",["exec-out","run-as",PACKAGE,"cat","files/latest.json"],seconds=remaining)
   need(err==b"","complete fresh result")
   remaining=(deadline-time.monotonic_ns())/1e9
   if remaining<=0:break
   after=latest_stamp(gate,remaining)
   if first!=after:raise old.UnknownOutcome("activity result changed during complete observation")
   row=document(raw)
   if row.get("status")=="FAIL":raise old.UnknownOutcome("new activity operation reported failure; no replay")
   if row.get("operation")==operation and row.get("status")==status:return row,raw
  time.sleep(min(0.05,max(0,(deadline-time.monotonic_ns())/1e9)))
 raise old.UnknownOutcome("new activity delivery has no fresh complete result; preserve original intent")

def ready(row):
 fields={"operation","status","bundle_sha256","version","generation","completed_requests"}
 need(type(row) is dict and set(row) in (fields,fields|{"pending"}) and
      row["bundle_sha256"]=="aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc" and
      row.get("operation")=="status" and row.get("status")=="READY" and
      integer(row.get("version"))==9 and integer(row.get("generation"))==1 and
      integer(row.get("completed_requests"))==9 and row.get("pending") is None,"same nine originals and no pending outcome")

def record_names(gate):
 raw,err,_=gate.adb("listener-record-inventory",["exec-out","run-as",PACKAGE,"ls","-1","files"])
 need(err==b"" and len(raw)<=65536,"complete bounded app file names")
 names=raw.decode("ascii").splitlines()
 need(len(names)==len(set(names))<=256 and all(re.fullmatch("[A-Za-z0-9_.-]+",n) for n in names),"ordinary app file names")
 return {name for name in names if name.startswith("lan-listener-")}

def origin_record(raw, session, observer_pin, pid, count, sequence):
 value=document(raw,16384)
 fixed={"instance","session_sha256","key_sha256","bundle_sha256","listener_observer_sha256","process_id","boot_count",
        "session_started_elapsed_ns","session_deadline_elapsed_ns","session_limit_ns","connection_limit_ns","max_connections"}
 need(type(value) is dict and set(value)==fixed|{"schema","origin_elapsed_ns","initial_connections","initial_last_accepted_sequence",
                                             "terminal","delivery_qualified"},"closed current listener origin")
 need(value["schema"]=="hepta.hia.android-listener-origin.v2" and type(value["instance"]) is str and
      re.fullmatch("[0-9a-f]{32}",value["instance"]) and value["terminal"] is False and value["delivery_qualified"] is False,
      "reported origin, not terminal qualification")
 need(value["session_sha256"]==sha256(session["session"].encode("ascii")).hexdigest() and
      value["key_sha256"]==sha256(bytes.fromhex(session["key_hex"])).hexdigest() and
      value["bundle_sha256"]==session["bundle_sha256"] and value["listener_observer_sha256"]==observer_pin["sha256"],
      "current physical instance and exact key/source identity")
 for key,want in (("process_id",pid),("boot_count",session["boot_count"]),
       ("session_started_elapsed_ns",session["started_elapsed_ns"]),("session_deadline_elapsed_ns",session["deadline_elapsed_ns"]),
       ("session_limit_ns",600_000_000_000),("connection_limit_ns",8_000_000_000),("max_connections",96),
       ("initial_connections",count),("initial_last_accepted_sequence",sequence)):
  need(type(value[key]) is int and value[key]==want,"original clock/counter field "+key)
 need(session["deadline_elapsed_ns"]-session["started_elapsed_ns"]==600_000_000_000 and
      session["started_elapsed_ns"]<=integer(value["origin_elapsed_ns"])<session["deadline_elapsed_ns"],"same original session window")
 return value

def new_origin(gate, baseline, session, observer_pin, pid, count, sequence):
 names=record_names(gate);new=names-baseline
 need(len(new)==1 and next(iter(new)).endswith("-origin.json"),"one new live listener origin")
 name=next(iter(new));match=RECORD.fullmatch(name);need(match is not None,"closed record file")
 raw=gate.file(name);value=origin_record(raw,session,observer_pin,pid,count,sequence)
 need(value["instance"]==match[1],"record filename binds its exact instance")
 return value,raw,names

def physical_pid(gate):
 raw,err,_=gate.adb("actual-own-pid",["exec-out","pidof",PACKAGE])
 need(err==b"" and re.fullmatch(rb"[1-9][0-9]*\n",raw),"one physical app process")
 return integer(int(raw),1,(1<<31)-1)

def fixed_commands(declaration):
 rows=declaration["requests"];need(len(rows)==9,"nine original commands")
 commands=[["status"],["run",rows[0]["request_id"],str(rows[0]["byte"]),str(rows[0]["size"])],
           ["receipt",rows[0]["request_id"]],["status"]]
 for row in rows:commands.extend([["run",row["request_id"],str(row["byte"]),str(row["size"])],["receipt",row["request_id"]]])
 altered=(rows[1]["byte"]+1)%256
 commands.extend([["run",rows[1]["request_id"],str(altered),str(rows[1]["size"])],["receipt",rows[1]["request_id"]]])
 need(len(commands)==24,"fixed complete connection denominator")
 return commands

def decode_reply(raw, session, sequence, request_sha):
 need(len(raw)>=44,"complete response frame")
 magic,size=struct.unpack("!8sI",raw[:12])
 need(magic==b"HIADLAR1" and 0<size<=4<<20 and len(raw)==44+size,"whole exact response framing")
 payload=raw[12:-32]
 expected=hmac.digest(bytes.fromhex(session["key_hex"]),b"hepta.hia.android-lan.response.v1\0"+raw[:12]+payload,"sha256")
 need(hmac.compare_digest(expected,raw[-32:]),"complete response HMAC")
 value=document(payload)
 phase=value.get("phase");extra={"TRANSPORT_ACCEPTED":set(),"RESULT":{"result"},"REFUSED":{"error"}}.get(phase)
 need(extra is not None and set(value)=={"schema","phase","session","sequence","request_sha256"}|extra and
      value["schema"]=="hepta.hia.android-lan-response.v1" and value["session"]==session["session"] and
      type(value["sequence"]) is int and value["sequence"]==sequence and value["request_sha256"]==request_sha,
      "same actual response authority")
 return value

def validate_events(raw, exchanges):
 wrapped=document(b'{"events":'+raw+b'}')
 need(set(wrapped)=={"events"} and type(wrapped["events"]) is list and
      len(wrapped["events"])==len(exchanges)==24,"all 24 current server events")
 for index,(event,q) in enumerate(zip(wrapped["events"],exchanges)):
  need(type(event) is dict and integer(event["sequence"])==index and event["authenticated"] is True and
       event["request_sha256"]==q["request"]["sha256"] and integer(event["request_bytes"])==q["request"]["bytes"],
       "same exact current request/event")
  need(integer(event["connection_limit_ns"])==8_000_000_000 and event["within_connection_deadline"] is True and
       integer(event["elapsed_ns"])<=8_000_000_000 and integer(event["started_elapsed_ns"],1)>0 and
       event["response_delivery_claimed"] is False,"same original server work budget")
  need([event["peer_address"],integer(event["peer_port"],1,65535)]==q["actual_local"] and
       [event["local_address"],integer(event["local_port"],1,65535)]==q["actual_peer"],"actual opposite TCP endpoints")
  need(integer(event["accepted_bytes_written"],1)>0,"actual transport acceptance")
  if index==1:
   need(q["business_outcome"]=="UNKNOWN" and q["final_response_bytes_read"]==0 and
        event.get("result_status")=="REPLAYED","RST only observes an existing original replay")
  else:
   need(q["stream_eof_observed"] is True and event.get("result_status")==q["response"]["result"]["status"] and
        integer(event["final_bytes_written"],1)>0,"complete delivered response")
   if index==22:need(event["result_status"]=="FAIL","known changed-body conflict")
   else:need("error" not in event,"no unexpected current server failure")
 return {"server_events":pin(raw),"connections":24,"discarded_sequence":1,"conflict_sequence":22,
         "no_new_business_execution":True,"all_original_server_budgets_preserved":True}

def read_exchanges(gate, lan, session, commands):
 result=[]
 need(len(gate.report["lan_exchanges"])==24,"all current attempts retained")
 for i,(row,command) in enumerate(zip(gate.report["lan_exchanges"],commands)):
  need(row["sequence"]==i and row["command"]==command,"exact fixed original-ID order")
  folder=gate.output/"lan"/(str(i).zfill(3)+"-"+command[0])
  need(row["path"]==str(folder),"exact private connection output")
  raw,_=read_file(folder/"report.json",8<<20);q=document(raw,8<<20)
  need(pin(raw)==row["report"] and q["sequence"]==i and q["command"]==command and
       q["session"]==session["session"] and q["client_connection_limit_seconds"]==10,"whole current report")
  payload=lan.request_payload(session,i,command);request,_=read_file(folder/"request.frame",4096)
  need(request==lan.request_frame(session,payload) and q["request"]==pin(payload) and q["request_frame"]==pin(request),
       "original exact request bytes, key and sequence")
  accepted,_=read_file(folder/"accepted.frame",4<<20);stream,_=read_file(folder/"response-stream.bin",8<<20)
  need(decode_reply(accepted,session,i,pin(payload)["sha256"])==q["accepted"] and
       q["accepted"]["phase"]=="TRANSPORT_ACCEPTED" and pin(stream)==q["received_stream"],"actual accepted/frame stream")
  if i==1:
   need(q["status"]=="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT" and stream==accepted and
        q["business_outcome"]=="UNKNOWN" and q["final_response_bytes_read"]==0,"actual discarded delivery")
   need(not (folder/"result.frame").exists(),"no invented discarded final frame")
  else:
   final,_=read_file(folder/"result.frame",4<<20)
   need(decode_reply(final,session,i,pin(payload)["sha256"])==q["response"] and
        q["response"]["phase"]=="RESULT" and stream==accepted+final and q["stream_eof_observed"] is True,
        "complete original authenticated final response")
  result.append(q)
 return result

def stopped_record(gate, old, recovery, origin, origin_raw):
 name="lan-listener-"+origin["instance"]
 deadline=min(gate.deadline,time.monotonic_ns()+15_000_000_000)
 def read_record(suffix,missing=False):
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:raise old.UnknownOutcome("listener record read interval exhausted")
  out,err,result=gate.adb("read-"+name+suffix,["exec-out","run-as",PACKAGE,"cat","files/"+name+suffix],
                        seconds=remaining,allowed=(0,1) if missing else (0,))
  if time.monotonic_ns()>=deadline:raise old.UnknownOutcome("listener record read interval exhausted")
  if result["returncode"]==1 and missing:
   need(b"No such file" in err or b"No such file" in out,"only explicit absent current record")
   return None
  need(err==b"","complete current listener record")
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
 os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
 libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"one original child subreaper")
 gate=old=history=None
 try:
  source,texts=source_inputs(root,args.source_manifest,args.source_manifest_sha256)
  old=captured_module(texts[SOURCE_PATHS[3]],"_hia_original_android_owner",root/SOURCE_PATHS[3])
  # All admission/history costs belong to this entry's original interval.
  old.ENTRY_NS=ENTRY_NS
  bridge,lan,reader=old.load_helpers(texts)
  recovery=captured_module(texts[SOURCE_PATHS[4]],"_hia_listener_recovery_reader",root/SOURCE_PATHS[4])
  prefix=captured_module(texts[SOURCE_PATHS[5]],"_hia_original_lan_readback",root/SOURCE_PATHS[5])
  gate=old.Gate(args.output,ENTRY_NS+WORK_NS,args.adb_server_pid,args.adb_server_start)
  gate.report.update(schema="hepta.hia.android-listener-recovery-device-observation.v1",episode=args.episode,
    source=source,product_source=PRODUCT,old_sequence_24="UNKNOWN",
    claims={"new_version_installed":False,"all_nine_original_receipts":False,"app_restart_same_session":False,
            "rst_original_receipt_recovered":False,"listener_terminal_observed":False,
            "new_native_executions":False,"old_sequence_24_settled":False,"old_41_connection_gate_passed":False,
            "device_os_reboot":False,"whole_runtime_pair":False})
  gate.save()
  raw,build_pin=read_file(args.build_archive,2<<20);built=build_inputs(raw,recovery)
  need(texts[SOURCE_PATHS[7]]==recovery.exact(texts[SOURCE_PATHS[7]],recovery.RECOVERY,"frozen recovery") and
       texts[SOURCE_PATHS[7]]==built["recovery_raw"],"same actual packaged recovery inventory")
  plan=document(texts[SOURCE_PATHS[8]])
  need(plan["transport_attempts"]==24 and plan["target_native_executions_permitted"]==0 and
       plan["budgets"]=={"client_connection_seconds":10,"command_deadlines_never_restarted":True,
       "gate_cleanup_seconds":3,"gate_work_seconds":600,"original_adb_nproc":0,
       "server_connection_ns":8_000_000_000,"server_connections":96,"server_session_ns":600_000_000_000},
       "frozen complete recovery gate budgets")
  gate.report["build_binding"]=built["binding"];gate.report["build_archive"]=build_pin;gate.save()
  history=history_inputs(prefix,gate,reader,built)
  gate.report["retained_originals"]=history["binding"];gate.save()
  selected_device(gate,history,reader)
  originals=history["originals"]
  original_apk=recovery.original_build(prefix.DATA["inputs/original-builds-a0fc.zip"])[0]["hia-android-v9.apk"]
  before=installed(gate,old,original_apk,built["elf"],"original")
  stable=disk_originals(gate,recovery,reader,built,originals,"before_upgrade")
  original_private=gate.file("lan-session-private.json")
  original_session=document(original_private,8192)
  need(original_session["session"]==prefix.doc("gate/lan-session-private.json")["session"] and
       original_session["deadline_elapsed_ns"]==prefix.doc("gate/lan-session-private.json")["deadline_elapsed_ns"],
       "preserve the old actual expired session, never renew it")
  baseline_names=record_names(gate);need(not baseline_names,"first named current-version listener qualification")
  apk_path=args.output/"exact-recovery.apk";old.save_new(apk_path,built["apk"])
  installed_stdout,install_stderr,_=gate.adb("upgrade-exact-recovery-apk",["install","-r",str(apk_path)],seconds=60,mutation=True)
  need(installed_stdout.splitlines()[-1:]==[b"Success"] and install_stderr==b"","one actual same-signer upgrade")
  now=installed(gate,old,built["apk"],built["elf"],"upgraded")
  need(disk_originals(gate,recovery,reader,built,originals,"after_upgrade")==stable,"upgrade retained all original state bytes")
  gate.report["installed"]={"before":before,"current":now};gate.report["claims"]["new_version_installed"]=True;gate.save()
  status,_=activity_result(gate,old,"status","READY");ready(status)
  need(gate.file("lan-session-private.json")==original_private,"status did not renew the old session")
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
  origin1,raw_origin1,names1=new_origin(gate,baseline_names,session,pin(built["observer_raw"]),first_pid,0,-1)
  gate.report["listener_origins"]=[{"record":pin(raw_origin1),"value":origin1}];gate.save()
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
  origin2,raw_origin2,names2=new_origin(gate,names_after_stop,session,pin(built["observer_raw"]),next_pid,3,2)
  need(origin2["instance"]!=origin1["instance"],"distinct current listener instance")
  gate.report["listener_origins"].append({"record":pin(raw_origin2),"value":origin2});gate.save()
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
  final_private=document(gate.file("lan-session-private.json"),8192)
  want=document(before_stop,8192);want["enabled"]=False
  need(final_private==want,"controlled stop only disables the same session")
  need(physical_pid(gate)==next_pid,"same app process delivered the final stop observation")
  need(disk_originals(gate,recovery,reader,built,originals,"terminal")==stable,"all original state/receipts terminal unchanged")
  final=installed(gate,old,built["apk"],built["elf"],"terminal");need(final==now,"same complete installed package")
  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)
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
  gate.report["status"]="PASS_NEW_ANDROID_RECOVERY_GATE"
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
 parser.add_argument("--episode",required=True)
 parser.add_argument("--output",type=Path,required=True)
 run(parser.parse_args(argv))

if __name__=="__main__":main()
