#!/usr/bin/env python3
"""Read only the frozen failed/successful Android build archive; execute no tool."""
from pathlib import Path
from hashlib import sha1,sha256
import base64,io,json,struct,zipfile
ROOT=Path(__file__).resolve().parent
def check(ok, why):
 if not ok:raise AssertionError(why)
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def git(raw):return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
raw=base64.b64decode((ROOT/"original-builds.b64").read_bytes(),validate=False)
check(pin(raw)=={"bytes":754695,"sha256":"27c6450fd0d596550652cee92e7bfdc38dc5a097173a3daacddbec320e3da055"},"whole archive")
check(git(raw)=="eb65a226b9c9dd78b4171be84e0380275d240b79","whole Git blob")
(ROOT/"original-builds.zip").write_bytes(raw)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 infos=z.infolist();check(len(infos)==161 and len({i.filename for i in infos})==len(infos),"complete unique 161 members")
 members={}
 for row in infos:
  check(not row.is_dir() and not row.filename.startswith("/") and ".." not in row.filename.split("/"),"ordinary archive path")
  data=z.read(row);check(len(data)==row.file_size,"complete member and CRC")
  members[row.filename]=data
manifest=json.loads(members["COLLECTION-MANIFEST.json"])
check(canonical(manifest)==members["COLLECTION-MANIFEST.json"],"canonical original collection")
check(set(members)-{"COLLECTION-MANIFEST.json"}==set(manifest["files"]) and len(manifest["files"])==160,"complete original inventory")
check(sum(r["bytes"] for r in manifest["files"].values())==2518069,"complete original bytes")
for name,row in manifest["files"].items():
 data=members[name];check(pin(data)=={k:row[k] for k in ("bytes","sha256")} and git(data)==row["git_blob"],name+" complete pins")
 check(row["physical"]["st_size"]==len(data) and row["physical"]["st_nlink"]==1 and
       row["physical"]["st_mode"]&4095==row["mode"],name+" original physical tuple")
labels=["preprocess-observer","compile-observer","preprocess-runtime","compile-runtime","link","readelf",
        "javac","d8","aapt2","zipalign","verify-original-apk","apksigner","verify-apk"]
builds={}
for prefix,count in (("failed-5544",7),("public-sdk-7d8",13)):
 root=prefix+"/build-v1/";report=json.loads(members[root+"REPORT.json"])
 check(len(report["commands"])==count,"original command denominator")
 check(report["status"]==("FAIL" if count==7 else "PASS_BUILD"),"original status retained")
 command_summaries=[]
 for index,label in enumerate(labels[:count]):
  sub=root+"commands/"+str(index).zfill(3)+"-"+label+"/"
  cmd=json.loads(members[sub+"RESULT.json"]);intent=json.loads(members[sub+"INTENT.json"])
  check(cmd==report["commands"][index] and {k:cmd[k] for k in intent}==intent,"complete original command/intent join")
  check(type(cmd["seconds"]) is int and cmd["seconds"]==120 and type(cmd["cleanup_seconds"]) is int and cmd["cleanup_seconds"]==3,"original command budget")
  check(cmd["terminal_echild"] is True and cmd["timed_out"] is False and cmd["cleanup_error"] is None,"actual owner closure")
  code=1 if count==7 and index==6 else 0;check(cmd["returncode"]==code,"actual returncode")
  check(type(cmd["elapsed_ns"]) is int and cmd["elapsed_ns"]==cmd["ended_ns"]-cmd["started_ns"] and 0<cmd["elapsed_ns"]<120000000000,"actual bounded elapsed")
  for stream in ("stdout","stderr"):
   check(pin(members[sub+stream])==cmd[stream],"full original "+stream)
  check(cmd["argv"] and cmd["cwd"].endswith("/build-v1"),"actual original argv/cwd")
  command_summaries.append({"label":label,"returncode":code,"elapsed_ns":cmd["elapsed_ns"],"echild":True,
                            "stdout":cmd["stdout"],"stderr":cmd["stderr"]})
 source=json.loads(members[prefix+"/source/examples/hia_android_aarch64/listener_v2/APP_SOURCE_PINS.json"])
 check(len(source["files"])==11,"same full selected source")
 for name,p in source["files"].items():
  data=members[prefix+"/source/"+name]
  check(pin(data)=={k:p[k] for k in ("bytes","sha256")} and git(data)==p["git_blob"] and p["mode"]==420,"source full Git/blob pin")
  collection=manifest["files"][prefix+"/source/"+name]
  check(report["source"]["files"][name]==collection,"builder source and original physical collection")
 builds[prefix]={"report":pin(members[root+"REPORT.json"]),"commands":command_summaries,
    "sum_original_command_elapsed_ns":sum(r["elapsed_ns"] for r in command_summaries),
    "sum_elapsed_is_whole_build_wall":False,"source_files":11}
new="public-sdk-7d8/build-v1/";report=json.loads(members[new+"REPORT.json"])
check(all(report[k] is True for k in ("passed","built","debug_signed","sources_unchanged","tools_unchanged",
 "complete_original_native_bytes_equal","original_certificate_equal","original_key_unchanged","original_nine_recovery_only")),"new whole build outcome")
check(all(x is False for x in report["claims"].values()),"no device/old-unknown qualification")
elf=members[new+"libhia_sha_v9.so"]
check(pin(elf)=={"bytes":67992,"sha256":"275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0"},"full original native ELF")
check(elf==members["failed-5544/build-v1/libhia_sha_v9.so"],"both rebuilt ELF bytes equal")
check(elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==183,"actual AArch64 ELF")
image=report["image"]
start=image["payload_file_offset"];size=image["payload_bytes"];payload=elf[start:start+size]
check(len(payload)==40472 and sha256(payload).hexdigest()=="697a9eb3e8d951e817b2bdb44bb4e8e2676fdf2df2da70c573ca7286928f8fe2","complete original HIA payload")
apk=members[new+"hia-android-listener-recovery-v2.apk"]
check(pin(apk)=={"bytes":62144,"sha256":"6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca"},"full signed APK")
with zipfile.ZipFile(io.BytesIO(apk)) as z:
 infos=z.infolist();check(len(infos)==len({x.filename for x in infos}),"unique APK members")
 apk_members={x.filename:z.read(x) for x in infos}
check({n:pin(x) for n,x in apk_members.items()}==report["apk_members"],"all full APK member CRC/bytes")
check(apk_members["lib/arm64-v8a/libhia_sha_v9.so"]==elf,"packaged full ELF")
for name in ("android-manifest.json","listener-observer.json","recovery-inventory.json"):
 check(apk_members["assets/"+name]==members[new+"assets/"+name],"complete APK asset "+name)
check(pin(apk_members["assets/android-manifest.json"])=={"bytes":13463,"sha256":"aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc"},"unchanged historical authority")
observer=json.loads(apk_members["assets/listener-observer.json"])
check(observer["native_reexecution_enabled"] is False and observer["android_version_code"]==2 and
 observer["current_source_manifest_sha256"]=="18877c0bab14473baa8ff876099ec38498378f54d7070c4cbfba04ad2332b6b1","actual separate current listener authority")
check(observer["current_main_activity"]==pin(members[new+"MainActivity.java"]) and
 observer["current_listener_state"]==pin(members[new+"HiaListenerState.java"]),"complete Java origin")
cert="2a11172073c86d820df94b00c87fe0b2795471082acc5b100b5ea14e60fe801c"
for index,label in ((10,"verify-original-apk"),(12,"verify-apk")):
 out=members[new+"commands/"+str(index).zfill(3)+"-"+label+"/stdout"].decode()
 check(out.startswith("Verifies\n") and out.count("Signer #1 certificate SHA-256 digest: "+cert)==1 and
 "Number of signers: 1\n" in out and "Verified using v2 scheme (APK Signature Scheme v2): true\n" in out and
 "Verified using v3 scheme (APK Signature Scheme v3): true\n" in out,"actual complete old/new signature verification")
check(report["signature"]["certificate_sha256"]==cert and report["signature"]["new_key_created"] is False,"same signer and original key")
check(git(members["public-sdk-7d8/source/tools/hia_android_listener_recovery.py"])=="01532ac99a96858ff2288e94888cbd354a695ed5" and
 git(members[new+"MainActivity.java"])=="953cce3055e0a41a9b5686e9abab95801a6f6b17","exact published module and produced Java")
out={"schema":"hepta.hia.android-listener-original-build-independent-readback.v1","passed":True,
 "source":"7d8c1a077bc055b01d11e89507b6e7f0998d2487","tree":"27e33e188876f20e06bb0d54b27ff80df9f08a8d",
 "archive":{**pin(raw),"git_blob":git(raw)},"original_files":160,"original_bytes":2518069,
 "whole_zip_members":161,"all_zip_crc_and_full_bytes":True,"all_20_original_commands_closed":True,
 "builds":builds,"apk":{**pin(apk),"git_blob":git(apk)},"native_elf":pin(elf),"payload":pin(payload),
 "same_original_certificate":cert,"historical_business_authority":pin(apk_members["assets/android-manifest.json"]),
 "listener_observer":pin(apk_members["assets/listener-observer.json"]),
 "source_and_generated_java_pins_exact":True,"reviewer_native_or_compiler_calls":0,"device_calls":0,
 "original_failed_build_preserved":True,"old_sequence_24":"UNKNOWN","device_qualification":False}
(ROOT/"READBACK.json").write_bytes(json.dumps(out,sort_keys=True,indent=2).encode()+b"\n")
# The original successful report and product bytes remain available for the
# explicit device runner; they are not rewritten into a fabricated success.
for name,content in [("BUILD-REPORT.json",members[new+"REPORT.json"]),("hia-android-listener-recovery-v2.apk",apk),
                     ("libhia_sha_v9.so",elf),("listener-observer.json",apk_members["assets/listener-observer.json"])]:
 (ROOT/name).write_bytes(content)
print(json.dumps({"passed":True,"report":str(ROOT/"READBACK.json"),"files":160,"commands":20,
 "apk":pin(apk),"old_sequence_24":"UNKNOWN","device_qualification":False},sort_keys=True))
