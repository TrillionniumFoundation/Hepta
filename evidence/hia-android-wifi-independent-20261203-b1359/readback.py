#!/usr/bin/env python3
"""Independently reread the frozen physical Android Wi-Fi observation.

No device, network, subprocess, original observer import, or business execution
is performed. Private key material is used in memory only and never exported.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import hmac
import io
import json
import os
import re
import stat
import struct
import sys
import tarfile
import time
import traceback
import zipfile

BASE = None
ATTEMPT = None
REPORT_SHA = "1187460b9cc6e6388fcb9a87657cd0b54985bd4ec4734307d93016362cc3f0e7"
ARCHIVE_SHA = "4e047dbe66dd7ee8edc2a8ef950972c8e39a782b318d908fd1dfa7601c9c764d"
SOURCE_PINS = {
    "docs/HIA_ANDROID_WIFI_COLD_RECOVERY.md": (3795, "c25bfd4ecf571704b89c5ffda07c2d70a89bda10e5f0c9bbb9d8364a9118ea9c", "e80a3ea0d149548c46f9c15bb327fd6ad6c676df"),
    "tools/qualify_hia_android_wifi_recovery.py": (46818, "3869a6f57a192c04e4646c4d26d8c0672dc32a2adc1a3088cd95becdbbe3eee4", "659d124faa8022c547c0a87811c047cfbd7e247d"),
    "tools/test_hia_android_wifi_observer.py": (6734, "2619e1978311237b2ddcaaeebfff82d2ffc5272c9a9e1f48ef09a7f8f130a646", "372dc21ae62127813ff4016b6713465430504a1a"),
}
READS = {}
def need(value, message):
    if not value:
        raise AssertionError(message)
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def pin(raw):
    return {"bytes":len(raw), "sha256":digest(raw)}
def pairs(items):
    result={}
    for key, value in items:
        need(key not in result, "duplicate JSON key")
        result[key]=value
    return result
def strict(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def read(path):
    path=Path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode), "non-regular evidence input")
        raw=stream.read()
        after=os.fstat(stream.fileno())
    identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    need(identity(before)==identity(after) and len(raw)==before.st_size,"evidence changed during read")
    value=pin(raw)
    prior=READS.setdefault(str(path),value)
    need(prior==value,"evidence changed between observations")
    return raw
def elf(raw, expected_type):
    need(len(raw)>=64,"short ELF")
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    need(h[0][:7]==b"\x7fELF\x02\x01\x01" and h[1]==expected_type and h[2]==183 and h[3]==1,
         "unexpected AArch64 ELF")
    need(h[8]==64 and h[11]==64 and h[6]+64*h[12]<=len(raw),"section table bounds")
    sections=[struct.unpack_from("<IIQQQQIIQQ",raw,h[6]+64*i) for i in range(h[12])]
    names_header=sections[h[13]]
    names=raw[names_header[4]:names_header[4]+names_header[5]]
    found={}
    for s in sections:
        name=names[s[0]:].split(b"\0",1)[0].decode("ascii")
        need(s[1]==8 or s[4]+s[5]<=len(raw),"section file bounds")
        found[name]=(s,raw[s[4]:s[4]+s[5]])
    return h,found
def response_frames(raw,key,payload,session,sequence):
    values=[]; at=0
    while at<len(raw):
        need(len(raw)-at>=44,"truncated response frame")
        header=raw[at:at+12]
        need(header[:8]==b"HIADLAR1","response magic")
        length=struct.unpack(">I",header[8:])[0]
        need(0<length<=4<<20 and at+44+length<=len(raw),"response length")
        body=raw[at+12:at+12+length]
        tag=raw[at+12+length:at+44+length]
        need(hmac.compare_digest(tag,hmac.digest(key,b"hepta.hia.android-lan.response.v1\0"+header+body,"sha256")),
             "response HMAC")
        value=strict(body)
        need(value["session"]==session and type(value["sequence"]) is int and value["sequence"]==sequence
             and value["request_sha256"]==digest(payload),"response original identity")
        need(value["schema"]=="hepta.hia.android-lan-response.v1","response schema")
        values.append(value); at+=44+length
    need(at==len(raw),"response trailer")
    return values

def run():
    started=time.monotonic_ns()
    raw=read(ATTEMPT/"public/REPORT.json")
    need(digest(raw)==REPORT_SHA,"frozen original report changed")
    report=strict(raw)
    need(report["status"]=="PASS_PHYSICAL_ANDROID_WIFI_COLD_RECOVERY" and not report["cleanup_errors"],
         "original physical gate did not pass")
    need(report["source_commit"]=="0c58990a73875458c913a6639da910e5dac33af9","APK source identity")
    need(report["observer_source"]=={"bytes":46818,"sha256":SOURCE_PINS["tools/qualify_hia_android_wifi_recovery.py"][1]},
         "executed observer source identity")
    prep=strict(read(BASE/"PREPARATION.json"))
    need(prep["commit"]=="4a9955d9ef504fa67ebdef5a442fc88641462c82" and prep["exact_three_files_verified"] is True,
         "frozen observer subset")
    for name,(size,sha,blob) in SOURCE_PINS.items():
        item=read(BASE/"source"/name)
        need(len(item)==size and digest(item)==sha and hashlib.sha1(
            b"blob "+str(len(item)).encode()+b"\0"+item).hexdigest()==blob,"Git source bytes differ")
    need(prep["controls"]["returncode"]==0,"original guard controls")
    for stream in ("stdout","stderr"):
        need(pin(read(BASE/("guard-controls."+stream)))==prep["controls"][stream],"guard-control original stream")
    need(b"Ran 3 tests" in read(BASE/"guard-controls.stderr") and b"OK" in read(BASE/"guard-controls.stderr"),
         "original three guard controls not observed")
    manifest_raw=read(ATTEMPT/"public/inputs/android-manifest.json")
    manifest=strict(manifest_raw)
    apk=read(ATTEMPT/"public/inputs/hia-direct-arm64-debug.apk")
    transfer=strict(read(ATTEMPT/"public/inputs/transfer-RESULT.json"))
    need(pin(apk)==transfer["files"]["hia-direct-arm64-debug.apk"],"APK transfer identity")
    with zipfile.ZipFile(io.BytesIO(apk)) as z:
        need(z.testzip() is None,"whole APK CRC")
        need(z.read("assets/android-manifest.json")==manifest_raw,"APK exact manifest")
        images={v:z.read("lib/arm64-v8a/libhia_sha_v%d.so"%v) for v in (8,9)}
    payloads={}
    for v,image in images.items():
        m=manifest["images"][str(v)]
        need(pin(image)=={"bytes":m["final_bytes"],"sha256":m["final_elf_sha256"]},"final ELF bytes")
        hdr,sections=elf(image,3)
        need(hdr[9]==56 and hdr[5]+56*hdr[10]<=len(image),"program table")
        ph=[struct.unpack_from("<IIQQQQQQ",image,hdr[5]+56*i) for i in range(hdr[10])]
        need(not any(p[0]==3 for p in ph),"unexpected ELF interpreter")
        f=m["payload_file_offset"]; n=m["payload_bytes"]; a=m["payload_vaddr"]
        matching=[p for p in ph if p[0]==1 and p[1]&1 and not p[1]&2 and p[2]<=f
                  and f+n<=p[2]+p[5] and a==p[3]+f-p[2]]
        need(len(matching)==1,"complete business payload not in one RX load segment")
        payload=image[f:f+n]
        need(pin(payload)=={"bytes":n,"sha256":m["payload_sha256"]},"full final-image business payload")
        obj=read(ATTEMPT/("public/inputs/sha-v%d.o"%v))
        need(pin(obj)=={"bytes":m["object_bytes"],"sha256":m["object_sha256"]},"original business object")
        oh,osx=elf(obj,1)
        need(".text" in osx and osx[".text"][1]==payload,"original object and final payload differ")
        payloads[v]=payload
    command_by_label={}
    receipts={}
    command_bytes=0
    for command in report["commands"]:
        need(command["label"] not in command_by_label,"duplicate command label")
        command_by_label[command["label"]]=command
        need(command["timed_out"] is False,"timed-out original command")
        for stream in ("stdout","stderr"):
            info=command[stream]; p=Path(info["path"])
            need(not p.is_absolute() and ".." not in p.parts and p.parts[0] in ("public","private"),"command path")
            data=read(ATTEMPT/p); command_bytes+=len(data)
            need(pin(data)=={"bytes":info["bytes"],"sha256":info["sha256"]},"raw command custody")
            if stream=="stdout":
                try: value=strict(data)
                except (ValueError,UnicodeError): continue
                if isinstance(value,dict) and value.get("status")=="EXECUTED":
                    prior=receipts.setdefault(value["request_id"],value)
                    need(prior==value,"original receipt changed")
    def command_output(suffix):
        rows=[x for x in report["commands"] if x["label"].split("-",1)[1]==suffix]
        need(len(rows)==1,"ambiguous required command: "+suffix)
        return read(ATTEMPT/rows[0]["stdout"]["path"])
    sessions={}
    for p in sorted((ATTEMPT/"private").glob("session-*.json")):
        value=strict(read(p))
        sessions[p.stem]=value
    need(len(sessions)==6,"original session inventory")
    session=sessions["session-original"]; key=bytes.fromhex(session["key_hex"])
    need(len(key)==32,"key length")
    fields=("session","key_hex","address","port","bundle_sha256","boot_count","started_elapsed_ns","deadline_elapsed_ns")
    for value in sessions.values():
        need(all(value[k]==session[k] for k in fields),"session authority renewed")
    need(session["deadline_elapsed_ns"]-session["started_elapsed_ns"]==600000000000,"original session deadline")
    baseline=sessions["session-before-radio-loss"]
    for name in ("session-offline","session-offline-after-cold","session-restored"):
        need(all(sessions[name][k]==baseline[k] for k in ("last_sequence","connections")),"offline authority changed")
    need(command_output("before-radio-loss")==command_output("offline-state")==command_output("offline-cold-state")
         ==command_output("after-network-recovery"),"offline or restart changed committed state")
    wire=[]
    for expected_seq,row in enumerate(report["exchanges"]):
        need(row["sequence"]==expected_seq,"complete original sequence inventory")
        root=ATTEMPT/"public"/row["directory"]
        raw_report=read(root/"report.json"); exchange=strict(raw_report)
        need(pin(raw_report)==row["report"],"exchange report bytes")
        request=read(root/"request.frame"); stream=read(root/"response-stream.bin")
        need(request[:8]==b"HIADLAN1" and len(request)>=44,"request framing")
        length=struct.unpack(">I",request[8:12])[0]
        need(len(request)==44+length,"exact request frame length")
        payload=request[12:12+length]
        expected_payload=("\t".join([session["session"],str(expected_seq),*row["command"]])+"\n").encode("ascii")
        need(payload==expected_payload,"actual request does not match declared command")
        need(hmac.compare_digest(request[-32:],hmac.digest(
            key,b"hepta.hia.android-lan.request.v1\0"+request[:-32],"sha256")),"request HMAC")
        need(pin(request)==exchange["request_frame"] and pin(stream)==exchange["received_stream"],"wire custody")
        if row["label"]=="offline-old-request":
            need(expected_seq==3 and not stream and exchange["status"]=="FAIL" and
                 "actual_peer" not in exchange and "accepted" not in exchange,"offline request accepted")
            wire.append({"sequence":expected_seq,"status":"NOT_ACCEPTED"});continue
        parsed=response_frames(stream,key,payload,session["session"],expected_seq)
        need(len(parsed)==2 and [x["phase"] for x in parsed]==["TRANSPORT_ACCEPTED","RESULT"],"entire response phases")
        need(parsed==[exchange["accepted"],exchange["response"]],"parsed response differs")
        need(exchange["stream_eof_observed"] is True and exchange["wall_seconds"]<=10,"original EOF/client deadline")
        result=parsed[1]["result"]
        if result["status"]=="EXECUTED":
            need(result["request_id"]==row["command"][1],"new exact request id")
            need(receipts[result["request_id"]]==result,"native result and durable receipt differ")
        if result["status"]=="RETAINED_RECEIPT":
            retained=result["receipt_utf8"].encode()
            need(pin(retained)=={"bytes":result["receipt_bytes"],"sha256":result["receipt_sha256"]},"retained bytes")
            need(strict(retained)==receipts[result["request_id"]],"retained execution changed")
        if result["status"]=="REPLAYED":
            original=receipts[result["request_id"]]
            need(result["version"]==original["version"] and result["digest"]==original["digest"],"replay original identity")
        wire.append({"sequence":expected_seq,"status":result["status"]})
    need(len(wire)==20 and sum(x["status"]=="EXECUTED" for x in wire)==2,"actual wire/native inventory")
    need(len(receipts)==6,"all original and new receipt inventory")
    native=[]
    for request_id,receipt in sorted(receipts.items()):
        child=receipt["child"]; owner=receipt["owner"]; version=receipt["version"]; m=manifest["images"][str(version)]
        need(receipt["status"]=="EXECUTED" and receipt["cached"] is False,"original native receipt status")
        native_raw=receipt["native_stdout_utf8"].encode()
        need(digest(native_raw)==receipt["native_stdout_sha256"] and
             list(map(strict,native_raw.splitlines()))==[child,owner],"actual child/owner raw output")
        need(child["pid"]==owner["child_pid"] and child["ppid"]==owner["pid"] and child["parent_death_signal"]==9,
             "original process relationship")
        for k,v in (("cpu_limit_seconds",2),("address_space_limit_bytes",268435456),("core_limit_bytes",0)):
            need(child[k]==[v,v],"native hard/soft limit")
        need(owner["status"]=="PASS_CHILD" and owner["returncode"]==0 and owner["timed_out"] is False
             and owner["wall_limit_ns"]==3000000000 and 0<=owner["wall_ns"]<=3000000000
             and owner["work_limit_ns"]==2750000000 and owner["cleanup_reserve_ns"]==250000000
             and owner["work_deadline_ns"]-owner["started_ns"]==2750000000
             and owner["overall_deadline_ns"]-owner["started_ns"]==3000000000,"native owner deadline")
        need(all(owner[k] is True for k in ("child_reaped","observed_echild","process_group_empty",
             "cleanup_complete","cleanup_within_deadline")) and owner["wait_errno"]==0
             and owner["group_probe_result"]==-3,"native owner cleanup")
        need(bytes.fromhex(child["payload_before_hex"])==bytes.fromhex(child["payload_after_hex"])
             ==payloads[version],"complete before/after RX bytes and original object")
        need(child["readback_before_entry"] is True and child["readback_after_entry"] is True
             and child["protection"]=="r-xp" and child["payload_bytes"]==m["payload_bytes"]
             and child["payload_file_offset"]==m["payload_file_offset"]
             and child["payload_vaddr"]==m["payload_vaddr"]
             and child["payload_address"]==child["load_bias"]+m["payload_vaddr"]
             and child["entry_address"]==child["load_bias"]+m["public_entry_vaddrs"]["digest"]
             and child["mapping_start"]<=child["payload_address"]
             and child["payload_address"]+m["payload_bytes"]<=child["mapping_end"]
             and child["payload_file_offset"]==child["mapping_file_offset"]+child["payload_address"]-child["mapping_start"]
             and child["file_bytes"]==m["final_bytes"] and child["inode"]>0
             and child["mapped_address_space_bytes_before_readback"]<=268435456,"actual ELF mapping")
        expected=digest(bytes([receipt["byte"]])*receipt["size"])
        need(receipt["digest"]==child["digest"]==expected and child["byte"]==receipt["byte"]
             and child["size"]==receipt["size"],"independent full SHA-256")
        native.append({"request_id":request_id,"version":version,"digest":expected,"payload":pin(payloads[version]),
                       "native_wall_ns":owner["wall_ns"]})
    radio_rows=[x for x in report["commands"] if x["label"].split("-",1)[1]=="observe-radio-disabled"]
    wlan_rows=[x for x in report["commands"] if x["label"].split("-",1)[1]=="observe-wlan-address-absent"]
    need(radio_rows and len(radio_rows)==len(wlan_rows),"complete radio polling inventory")
    observed=[]
    for radio,wlan in zip(radio_rows,wlan_rows):
        need(int(wlan["label"].split("-",1)[0])==int(radio["label"].split("-",1)[0])+1,
             "radio and WLAN observations not adjacent")
        off=read(ATTEMPT/radio["stdout"]["path"]).strip()==b"0"
        absent=not re.search(rb"\binet [0-9.]+/",read(ATTEMPT/wlan["stdout"]["path"]))
        observed.append(bool(off and absent))
    need(observed[-1] and not any(observed[:-1]),"physical radio-off/WLAN-absent termination pair")
    def network_fields(raw):
        text=raw.decode(); out={}
        need("Wifi is enabled" in text and "Supplicant state: COMPLETED" in text,"WLAN not connected")
        for name in ("SSID","BSSID","Net ID","Security type"):
            m=re.search(r"(?<![A-Za-z])"+re.escape(name)+r": ([^,\r\n]+)",text)
            need(m is not None,"incomplete WLAN identity"); out[name]=m.group(1)
        return out
    need(network_fields(command_output("network-original"))==network_fields(command_output("network-restored")),
         "original private WLAN identity changed")
    need(re.findall(rb"\binet ([0-9.]+)/([0-9]+)",command_output("wlan-original"))==
         re.findall(rb"\binet ([0-9.]+)/([0-9]+)",command_output("wlan-final")),"original WLAN address changed")
    need(command_output("boot-before")==command_output("boot-after"),"phone rebooted")
    need(command_output("wifi-final-enabled").strip()==b"1","radio restoration")
    need(command_output("old-app-pid").strip()!=command_output("new-app-pid").strip()
         and not command_output("old-app-absent").strip(),"actual cold process")
    state=strict(command_output("final-state"))
    need(pin(command_output("final-state"))==report["final_state"]["pin"] and state["version"]==8
         and state["generation"]==4 and len(state["requests"])==6 and "pending" not in state,"final business state")
    for request_id,pinned in report["original_retained_receipts"].items():
        before=command_output("original-"+request_id); after=command_output("final-original-"+request_id)
        need(before==after and pin(before)==pinned,"historical receipt changed")
    events_raw=command_output("complete-server-events"); events=strict(events_raw)
    need(pin(events_raw)==report["connection_inventory"]["events"] and len(events)==19,"server events custody")
    need(sessions["session-final"]["connections"]==19 and sessions["session-final"]["last_sequence"]==19,"session counters")
    need(sorted(e["sequence"] for e in events)==[n for n in range(20) if n!=3],"server accepted sequence inventory")
    for event in events:
        row=report["exchanges"][event["sequence"]]
        need([event["local_address"],event["local_port"]]==row["actual_peer"]
             and [event["peer_address"],event["peer_port"]]==row["actual_local"]
             and event["accepted_bytes_written"]>0 and event["response_delivery_claimed"] is False
             and event["within_connection_deadline"] is True and event["elapsed_ns"]<=8000000000,"actual server event")
    guard_raw=read(ATTEMPT/"public/guard-result.json"); guard=strict(guard_raw)
    ready_raw=read(ATTEMPT/"public/guard-ready.json"); ready=strict(ready_raw)
    need(pin(guard_raw)==report["restoration_guard"]["report"] and pin(ready_raw)==report["restoration_guard"]["ready"],
         "guard raw custody")
    need(guard["status"]=="DISARMED_AFTER_PARENT_RESTORATION" and not guard["commands"]
         and guard["wall_ns"]<=60000000000 and ready["pid"]==report["restoration_guard"]["pid"],
         "guard triggered or exceeded original bounds")
    need(strict(command_output("stop-only-owned-lan-listener-latest"))["status"]=="LAN_STOPPED","owned listener stop response")
    # Read and hash every archived byte. No archive member is executed or extracted.
    index=strict(read(BASE/"export-v1/INDEX.json"))
    archive_raw=read(BASE/"export-v1/android-wifi-originals.tar.gz")
    need(digest(archive_raw)==ARCHIVE_SHA and pin(archive_raw)==
         {"bytes":index["archive"]["bytes"],"sha256":index["archive"]["sha256"]},"entire original archive")
    need(hashlib.sha1(b"blob "+str(len(archive_raw)).encode()+b"\0"+archive_raw).hexdigest()
         ==index["archive"]["git_blob_sha1"],"archive Git object")
    decoded=gzip.decompress(archive_raw)
    declared={x["path"]:{"bytes":x["bytes"],"sha256":x["sha256"]} for x in index["members"]}
    need(len(declared)==len(index["members"])==294,"archive member inventory")
    seen={}
    with tarfile.open(fileobj=io.BytesIO(decoded),mode="r:") as t:
        for member in t.getmembers():
            need(member.isfile() and member.name not in seen and not Path(member.name).is_absolute()
                 and ".." not in Path(member.name).parts,"nonregular or repeated archive member")
            data=t.extractfile(member).read()
            need(pin(data)==declared[member.name],"archive complete member hash")
            seen[member.name]=pin(data)
            if member.name.startswith("public/"):
                need(data==read(ATTEMPT/member.name),"archive differs from original physical file")
    need(seen==declared,"archive members differ")
    # Verify observed source/stream bytes remained unchanged through the whole readback.
    before=dict(READS)
    for path,pinned in before.items():
        need(pin(read(Path(path)))==pinned,"evidence mutated during independent readback")
    return {
      "schema":"hepta.android.wifi.independent-elf-wire-readback.v1",
      "status":"PASS_INDEPENDENT_COMPLETE_READBACK",
      "observer_commit":"4a9955d9ef504fa67ebdef5a442fc88641462c82",
      "business_source_commit":report["source_commit"],
      "original_report":{"bytes":len(raw),"sha256":REPORT_SHA},
      "archive":{"bytes":len(archive_raw),"sha256":ARCHIVE_SHA,"members":len(seen),
                 "member_bytes":sum(v["bytes"] for v in seen.values()),"git_blob_sha1":index["archive"]["git_blob_sha1"]},
      "physical_device":report["device"]["model"],
      "command_count":len(report["commands"]),"command_streams":2*len(report["commands"]),
      "command_stream_bytes":command_bytes,"network_attempts":len(wire),"authenticated_connections":19,
      "request_hmacs_verified":20,"response_hmacs_verified":38,"offline_sequence":3,
      "new_native_executions":2,"distinct_original_receipts":len(receipts),"native_receipts":native,
      "final_state":{"version":8,"generation":4,"requests":6,"pending":False},
      "physical_observation_wall_ns":report["wall_ns"],
      "radio_disable_to_enable_ns":report["radio_disable_to_enable_ns"],
      "restoration_guard_status":guard["status"],
      "source_files":len(SOURCE_PINS),"read_files":len(READS),
      "read_bytes":sum(x["bytes"] for x in READS.values()),"source_and_evidence_unchanged_after_readback":True,
      "executed_original_observer":False,"executed_business_program":False,"device_commands_run":0,
      "original_observer_imported":False,"private_key_exported":False,
      "scope":{"physical_wifi_recovery":True,"phone_reboot":False,"inflight_radio_cut":False,
               "common_delivery_qualified":False,"physical_linux_distribution":False,"ios_device":False},
      "reader_wall_ns":time.monotonic_ns()-started,
    }

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    BASE=args.input_dir.resolve(strict=True)
    ATTEMPT=BASE/"attempt-v1"
    output=args.output.absolute()
    need(not output.resolve(strict=False).is_relative_to(BASE),"output must be outside the original evidence")
    need(not output.exists(),"create-only independent result")
    result={"schema":"hepta.android.wifi.independent-elf-wire-readback.v1","status":"HOLD"}
    try:
        result=run()
    except Exception as error:
        result.update(error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
    result["reader_source"]=pin(Path(__file__).read_bytes())
    blob=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(blob);stream.flush();os.fsync(stream.fileno())
    print(json.dumps({"status":result["status"],"report":str(output),"pin":pin(blob),
                      "error":result.get("error")},sort_keys=True))
    raise SystemExit(0 if result["status"]=="PASS_INDEPENDENT_COMPLETE_READBACK" else 1)
