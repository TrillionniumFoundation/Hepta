#!/usr/bin/env python3
"""Read-only settlement of one completed Android body and failed summary owner.

No device, network, subprocess or business request is dispatched. The original
producer and owner keep their exact status: body report PASS, owner exit 1.
"""
from __future__ import annotations
import time
ENTRY_NS = time.monotonic_ns()
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import types

DEADLINE_NS = ENTRY_NS + 55_000_000_000
REPORT = {"bytes":404217,"sha256":"421ab17c7d53a7690ed717d36e75b35e778baba588583a4fc5c8a56d11591197"}
CONTENT_INDEX = {"bytes":101494,"sha256":"5b46754e3c7320ec80196a32823ff704bd45318e34aec364824eeffda1ede909"}
GATE_FILES, GATE_BYTES = 705, 26830635
PRODUCER = (27146,"83550a9bd0901e36ba9b98746e1d2e4456a19e7ef24a2f51a7bac268d76b29f8")
PRODUCER_MANIFEST = "4fdbe9dd65d30bf9679f0a0489e2efb0a30ddda2d75242e10bcfed1117f51d5f"
OWNER_JOB = "1a2472d5a06-e37d-10c5e"
OWNER_REQUEST = {"bytes":1605,"sha256":"10a310849eb12a18f0123486854b41d89696433f2874422661a1a819540c8981"}
OWNER_DIGEST = "92cd0fef81d55a0eb90f9e88418edb42092d92c50824f83348b62b71873c3ed7"
OWNER_STDERR = {"bytes":748,"sha256":"44e1a3fffa44f78926021c89307aba2f2c7abea613eb5fbe3b09766993398a11"}
FIELDS = ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")


def need(ok, reason):
    if not ok:raise ValueError(reason)


def clock():
    need(time.monotonic_ns()<DEADLINE_NS,"original readonly 55-second allowance")
    return time.monotonic_ns()


def stamp(info):
    return {key:getattr(info,key) for key in FIELDS}


def read(path, maximum=8<<20):
    clock()
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<=before.st_size<=maximum,
             "bounded complete readonly ordinary file")
        parts=[];size=0
        while True:
            chunk=os.read(fd,min(65536,maximum+1-size))
            if not chunk:break
            size+=len(chunk);need(size<=maximum,"whole file bound");parts.append(chunk)
        raw=b"".join(parts)
        need(len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat()),
             "same full original descriptor/path physical identity")
        clock()
        return raw,{"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":stamp(before)}
    finally:os.close(fd)


def load(raw,name,path):
    module=types.ModuleType(name);module.__file__=str(path);sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def no_dispatch(event,args):
    if event in {"subprocess.Popen","os.system","os.exec","os.posix_spawn","os.spawn",
                 "socket.connect","socket.bind","socket.sendto","pty.spawn"}:
        raise RuntimeError("readonly original-body observer forbids process/network dispatch")


def capture_type(previous):
    # Explicit current completed-body input domain: 705 gate files and 144 ADB
    # directories exceed the earlier 283-file prefix domain. Its own limits are
    # unchanged. This reader keeps the same 32-MiB total and 8-MiB per-file cap.
    class CompleteCapture(previous.Capture):
        def file(self,path,label):
            self.remaining()
            raw,row=self.p.read_file(path,8<<20)
            meta={"original_path":str(path),**self.p.pin(raw),"physical":row["physical"]}
            self.remaining()
            if label in self.data:
                self.p.need(self.data[label]==raw and self.meta[label]==meta,"complete original file identity")
            else:self.data[label],self.meta[label]=raw,meta
            self.p.need(len(self.data)<=1024 and sum(x["bytes"] for x in self.meta.values())<=32<<20,
                        "complete bounded current body file domain")
            return raw
        def directory(self,path):
            self.remaining();before=path.lstat()
            self.p.need(stat.S_ISDIR(before.st_mode),"ordinary completed-body directory")
            names=sorted(os.listdir(path))
            self.p.need(len(names)<=1024 and self.p.stamp(before)==self.p.stamp(path.lstat()),
                        "same full completed-body directory")
            row={"physical":self.p.stamp(before),"names":names}
            if str(path) in self.dirs:self.p.need(self.dirs[str(path)]==row,"original completed-body namespace")
            self.dirs[str(path)]=row
            self.p.need(len(self.dirs)<=256,"bounded complete body directories")
            return names
    return CompleteCapture


def read_business(p,cap,r,outputs,built,lan,reader,history,old_failed):
    originals=history["originals"]
    commands=p.fixed_commands(built["declaration"])
    original_root=Path(cap.meta["gate/RESULT.json"]["original_path"]).parent
    session_raw=cap.data["gate/new-lan-session-private.json"]
    session,unused=lan.load_session(original_root/"new-lan-session-private.json")
    need(p.document(session_raw)==session,"whole original current session")
    raw_gate=types.SimpleNamespace(output=original_root,report=r)
    exchanges=p.read_exchanges(raw_gate,lan,session,commands)
    p.ready(exchanges[0]["response"]["result"]);p.ready(exchanges[3]["response"]["result"])
    replayed=[]
    for i,row in enumerate(built["declaration"]["requests"]):
        name=row["request_id"]
        replayed.append(reader.replay(exchanges[4+2*i]["response"]["result"],originals[name],built["app_raw"],
            request_id=name,byte_value=row["byte"],size=row["size"]))
        raw,unused=reader.retained(exchanges[5+2*i]["response"]["result"],built["app_raw"],
            request_id=name,byte_value=row["byte"],size=row["size"])
        need(raw==originals[name],"all nine complete original post-restart receipts")
    for index,which in ((2,0),(23,1)):
        row=built["declaration"]["requests"][which]
        raw,unused=reader.retained(exchanges[index]["response"]["result"],built["app_raw"],
            request_id=row["request_id"],byte_value=row["byte"],size=row["size"])
        need(raw==originals[row["request_id"]],"RST and conflict resolved only by original full receipt")
    conflict=exchanges[22]["response"]["result"]
    need(conflict["status"]=="FAIL" and conflict["error"]=="IOException: old request conflict",
         "known original-body conflict is a real authenticated refusal")
    need(replayed==r["checks"]["replayed"],"original complete replay projections")
    rows=r["commands"]
    def indexes(suffix):return [i for i,q in enumerate(rows) if q["argv"][-len(suffix):]==suffix]
    prefix=["exec-out","run-as",p.PACKAGE,"cat"]
    state_indexes=indexes(prefix+["files/state.json"])
    labels=("retained_v3_baseline","after_restart","terminal")
    need(len(state_indexes)==len(labels)==len(r["original_storage"]),"all original state snapshots")
    for at,label in zip(state_indexes,labels):
        state=outputs[at]
        need(state==old_failed["state"],"complete original state unchanged through actual restart and stop")
        reader.state(state,built["app_raw"],originals,generation=1)
        refs={}
        for i,row in enumerate(built["declaration"]["requests"]):
            name=row["request_id"]
            need(rows[at+1+i]["argv"][-5:]==prefix+["files/request-"+name+".json"] and
                 outputs[at+1+i]==originals[name],"complete original on-device receipt snapshot")
            refs[name]=p.pin(outputs[at+1+i])
        need(r["original_storage"][label]=={"state":p.pin(state),"receipts":refs},
             "whole original storage report joins raw owner streams")
    private=[outputs[i] for i in indexes(prefix+["files/lan-session-private.json"])]
    need(len(private)==7 and private[0]==private[1]==old_failed["private_raw"] and
         private[2]==session_raw and private[3]==private[4],"exact old and new session sequence")
    first,next_pid=r["checks"]["actual_app_processes"]
    need(type(first) is int and type(next_pid) is int and first!=next_pid,"actual distinct original app processes")
    reader.session_recovery(private[3],private[4],first_pid=first,next_pid=next_pid,completed_connections=3)
    reader.session_recovery(private[3],private[5],first_pid=first,next_pid=next_pid,completed_connections=24)
    want=p.document(private[5]);want["enabled"]=False
    need(p.document(private[6])==want,"controlled stop changes only enabled on same current session")
    event_indexes=indexes(prefix+["files/lan-events-"+session["session"]+".json"])
    need(len(event_indexes)==1,"one complete original server-event file")
    events=p.validate_events(outputs[event_indexes[0]],exchanges)
    need(events==r["checks"]["server_events"],"all 24 actual server event/frame joins")
    need(r["checks"]["connections"]==24 and r["checks"]["native_children_this_observation"]==0 and
         r["checks"]["original_business_receipts"]==9 and r["checks"]["old_sequence_24"]=="UNKNOWN",
         "original fixed business/native scope")
    return session,(first,next_pid),indexes


def read_records(p,obs,recovery,r,outputs,built,session,pids,indexes,old_failed):
    prefix=["exec-out","run-as",p.PACKAGE,"cat"]
    observed={}
    for row,out in zip(r["commands"],outputs):
        argv=row["argv"]
        if argv[-5:-1]==prefix and argv[-1].startswith("files/lan-listener-"):
            name=argv[-1].removeprefix("files/")
            observed.setdefault(name,[]).append(obs.app_file_output(name,out,b"",row["returncode"],missing=True))
    table=r["terminal_listener_record_custody"]
    need(table["full_initial_and_terminal_bytes_equal"] is True and table["original_outcomes_reclassified"] is False,
         "original complete terminal record observation")
    need(set(observed)==set(table["records"]) and len(observed)==9,"all three original instance file domains")
    present=set()
    frames={}
    for name,want in table["records"].items():
        values=observed[name]
        if want is None:need(all(value is None for value in values),"every original absence remains absent")
        else:
            data=[value for value in values if value is not None]
            need(data and values[-1] is not None and all(p.pin(value)==want for value in data),
                 "all actual complete record observations agree")
            for value in data:recovery.record_payload(value)
            present.add(name);frames[name]=data[-1]
    need(table["present_records"]==len(present)==5 and table["missing_records_preserved"]==4,
         "actual five frames/four force-stop absences")
    inventory_indexes=indexes(["exec-out","run-as",p.PACKAGE,"ls","-1","files"])
    need(len(inventory_indexes)>=2,"original complete namespace snapshots")
    for i in inventory_indexes[-2:]:
        names=outputs[i].decode("ascii").splitlines()
        need(len(names)==len(set(names))<=256 and all(re.fullmatch("[A-Za-z0-9_.-]+",n) for n in names) and
             {n for n in names if n.startswith("lan-listener-")}==present,"complete terminal namespace before and after")
    origins=r["listener_origins"];need(len(origins)==2,"exact two current original instances")
    origin_frames=[]
    for i,row in enumerate(origins):
        name="lan-listener-"+row["value"]["instance"]+"-origin.json"
        raw=frames[name]
        value=p.origin_record(recovery.record_payload(raw),session,p.pin(built["observer_raw"]),pids[i],
                              (0,3)[i],(-1,2)[i])
        need(row=={"record":p.pin(raw),"value":value},"full actual source-bound origin")
        origin_frames.append(raw)
    previous="lan-listener-"+old_failed["origin"]["instance"]+"-origin.json"
    need(frames[previous]==old_failed["origin_raw"],"old failed v3 origin unchanged")
    final="lan-listener-"+origins[1]["value"]["instance"]
    terminal=recovery.read_listener_terminal(origin_frames[1],frames[final+"-terminal.json"],frames[final+"-stop.json"])
    need(terminal==r["checks"]["terminal"],"full original controlled stop/terminal semantic read")
    current=terminal["reported_terminal"]
    need(current["reason"]=="lan_stop" and current["connections"]==24 and current["last_accepted_sequence"]==23
         and current["final_config_verified"] is True and current["earlier_record_publication_failed"] is False,
         "complete original final controlled stop")
    readbacks=[]
    for i in indexes(prefix+["files/latest.json"]):
        value=p.document(outputs[i])
        if value.get("operation")=="listener_record_observe":
            row=value["record_readback"];name=row["record_name"]
            checked=recovery.read_record_observation(frames[name],outputs[i],record_name=name,
                observer_sha256=p.pin(built["observer_raw"])["sha256"],process_id=row["reader_process_id"],
                boot_count=session["boot_count"])
            expected_pid=pids[0] if name=="lan-listener-"+origins[0]["value"]["instance"]+"-origin.json" else pids[1]
            need(row["reader_process_id"]==expected_pid,"same original actual reader process")
            checked["actual_original_adb_receipt_chain_required"]=True;readbacks.append(checked)
    need(len(readbacks)==4 and readbacks==r["listener_record_readbacks"],"all four actual separate same-inode sync observations")
    need(outputs[indexes(["exec-out","pidof",p.PACKAGE])[-1]]==(str(pids[1])+"\n").encode(),
         "actual terminal process matches original current instance")
    return {"present_frames":5,"preserved_absences":4,"durability_observations":4,"complete_namespace_checked":True}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-gate",type=Path,required=True)
    parser.add_argument("--original-owner",type=Path,required=True)
    parser.add_argument("--reader-sha256",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(argv)
    need(sys.flags.isolated==1 and sys.dont_write_bytecode and not sys.flags.optimize,"isolated original readonly reader")
    sys.addaudithook(no_dispatch)
    own,own_pin=read(Path(__file__).resolve(),1<<20)
    need(sha256(own).hexdigest()==args.reader_sha256,"complete independent readonly source pin")
    for fixed in (args.original_gate,args.original_owner,Path(__file__).resolve().parents[1]):
        need(args.output.is_absolute() and not args.output.is_relative_to(fixed) and not fixed.is_relative_to(args.output),
             "new independent readonly output")
    os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
    request_raw,unused=read(args.original_owner/"request.json",1<<20)
    need({"bytes":len(request_raw),"sha256":sha256(request_raw).hexdigest()}==OWNER_REQUEST,"one exact original complete owner")
    request=json.loads(request_raw);arguments=request["args"]
    def arg(name):
        need(arguments.count(name)==1,"one original producer argument")
        return arguments[arguments.index(name)+1]
    source_root=Path(arg("--source-manifest")).parents[3]
    producer_path=source_root/"tools/qualify_hia_android_listener_retained_v3.py"
    producer_raw,producer_pin=read(producer_path,1<<20)
    need((len(producer_raw),sha256(producer_raw).hexdigest())==PRODUCER and
         arguments[:3]==["-I","-B",str(producer_path)] and Path(arg("--output"))==args.original_gate and
         arg("--source-manifest-sha256")==PRODUCER_MANIFEST,"whole actual 411b producer and original invocation")
    entry=load(producer_raw,"_hia_completed_original_v3_entry",producer_path);p=entry.parent
    source,texts=entry.source_inputs(source_root,Path(arg("--source-manifest")),PRODUCER_MANIFEST)
    prior=load(texts[entry.RETAINED],"_hia_completed_original_prefix_reader",source_root/entry.RETAINED)
    obs=load(texts[entry.OBSERVATION],"_hia_completed_original_file_reader",source_root/entry.OBSERVATION)
    cap=capture_type(prior)(p,DEADLINE_NS);cap.tree(args.original_gate,"gate")
    index={k.removeprefix("gate/"):p.pin(v) for k,v in cap.data.items()}
    need(len(index)==GATE_FILES and sum(x["bytes"] for x in index.values())==GATE_BYTES and
         p.pin(p.canonical(index))==CONTENT_INDEX and p.pin(cap.data["gate/RESULT.json"])==REPORT,
         "one complete immutable 705-file original completed body")
    r=p.document(cap.data["gate/RESULT.json"])
    need(source==r["source"] and r["status"]=="PASS_NEW_ANDROID_RETAINED_V3_RECOVERY_GATE" and
         "error" not in r and r["ended_ns"]<r["original_deadline_ns"]==r["entry_ns"]+600_000_000_000 and
         r["original_work_ns"]==600_000_000_000 and r["cleanup_ns"]==3_000_000_000,
         "completed original body under its unchanged whole interval")
    prefix=p.captured_module(texts[p.SOURCE_PATHS[5]],"_hia_completed_body_original_owners",source_root/p.SOURCE_PATHS[5])
    prefix.START,prefix.END=ENTRY_NS,DEADLINE_NS
    prefix.DATA,prefix.META,prefix.DIRS=cap.data,cap.meta,cap.dirs
    cap.directory(args.original_owner)
    actual_request=prefix.owner(args.original_owner,"owner",1)
    need(actual_request==request and request["job_id"]==OWNER_JOB and request["request_digest"]==OWNER_DIGEST and
         request["timeout_seconds"]==603 and p.pin(cap.data["owner/stderr.log"])==OWNER_STDERR and
         b"NameError: name 'json' is not defined." in cap.data["owner/stderr.log"],
         "original actual owner exit 1 and exact post-save summary failure remain")
    outputs=prefix.command_rows(r,"gate")
    need(len(outputs)==144 and len(r["lan_exchanges"])==24,"full actual original command/transport denominator")
    old=p.captured_module(texts[p.SOURCE_PATHS[3]],"_hia_completed_body_fixed_native_owner",source_root/p.SOURCE_PATHS[3])
    unused,lan,reader=old.load_helpers(texts);recovery=p.publication_reader(texts,source_root)
    archive,archive_pin=p.read_file(Path(arg("--build-archive")),2<<20)
    built=p.build_inputs(archive,recovery)
    need(archive_pin==r["build_archive"] and built["binding"]==r["build_binding"],"complete actual original normal build")
    class ReadOnly:
        output=args.output;deadline=DEADLINE_NS
        server=r["adb_server"];adb_binary=r["adb_binary"]
        def remaining(self,*unused):clock();return (DEADLINE_NS-time.monotonic_ns())/1e9
    readonly=ReadOnly()
    historical=p.captured_module(texts[p.SOURCE_PATHS[5]],"_hia_completed_body_history",source_root/p.SOURCE_PATHS[5])
    history=p.history_inputs(historical,readonly,reader,built)
    older=p.retained_publication_failure(texts[p.SOURCE_PATHS[5]],source_root/p.SOURCE_PATHS[5],readonly,recovery,history["originals"])
    previous=prior.read_failed_v3(p,obs,Path(arg("--failed-gate")),Path(arg("--failed-owner")),
        texts[p.SOURCE_PATHS[5]],source_root/p.SOURCE_PATHS[5],readonly,recovery,lan,reader,built,history["originals"])
    session,pids,indexes=read_business(p,cap,r,outputs,built,lan,reader,history,previous)
    records=read_records(p,obs,recovery,r,outputs,built,session,pids,indexes,previous)
    installed=r["installed"]["current"]
    for kind,wanted in (("apk",built["apk"]),("elf",built["elf"])):
        tail=["exec-out","cat",installed["apk_path"]] if kind=="apk" else [
            "exec-out","run-as",p.PACKAGE,"cat",installed["elf_path"]]
        selected=indexes(tail)
        need(len(selected)==2 and all(outputs[i]==wanted for i in selected),"whole actual installed APK/ELF before and after")
    need(r["retained_v3_live_baseline"]["old_session_expired"] is True and r["old_sequence_24"]=="UNKNOWN",
         "prior expired session and unresolved historical sequence preserved")
    expected_true={"same_previously_installed_v3","all_nine_original_receipts","app_restart_same_session",
                   "rst_original_receipt_recovered","listener_terminal_observed"}
    need({k for k,v in r["claims"].items() if v is True}==expected_true and
         all(type(v) is bool for v in r["claims"].values()),"closed original observed body claims")
    history_check=p.check_history(history,DEADLINE_NS)
    predecessor_check=p.check_predecessor(older,DEADLINE_NS)
    failed_check=prior.check_failed_v3(p,previous,DEADLINE_NS)
    complete_check=cap.check(DEADLINE_NS)
    need(entry.source_inputs(source_root,Path(arg("--source-manifest")),PRODUCER_MANIFEST)[0]==source and
         read(producer_path,1<<20)==(producer_raw,producer_pin) and
         read(Path(__file__).resolve(),1<<20)==(own,own_pin) and
         p.read_file(Path(arg("--build-archive")),2<<20)[1]==archive_pin,"full original/current source/build terminal custody")
    clock()
    private={"files":cap.meta,"directories":cap.dirs}
    (args.output/"PRIVATE-INVENTORY.json").write_bytes(p.canonical(private))
    result={"schema":"hepta.hia.android-retained-v3-completed-body-readback.v1",
        "status":"PASS_READONLY_COMPLETED_ANDROID_V3_BODY","original_report":REPORT,"original_content_index":CONTENT_INDEX,
        "original_owner_job":OWNER_JOB,"original_owner_request":OWNER_REQUEST,"original_owner_exit_code":1,
        "original_summary_failure":OWNER_STDERR,"original_owner_reclassified":False,"original_body_completed":True,
        "original_body_status":r["status"],"original_body_elapsed_ns":r["ended_ns"]-r["entry_ns"],
        "original_source_manifest":PRODUCER_MANIFEST,"independent_reader":{k:own_pin[k] for k in ("bytes","sha256")},
        "device":r["device"],"actual_original_ADB_commands":144,"actual_original_LAN_exchanges":24,
        "actual_original_receipts":9,"actual_original_record_checks":records,"actual_original_body_claims":r["claims"],
        "complete_current_files_with_owner":len(cap.data),"complete_current_bytes_with_owner":sum(len(x) for x in cap.data.values()),
        "complete_current_terminal_read":complete_check,"historical_terminal_read":history_check,
        "earlier_publication_terminal_read":predecessor_check,"prior_v3_terminal_read":failed_check,
        "entry_ns":ENTRY_NS,"ended_ns":time.monotonic_ns(),"deadline_ns":DEADLINE_NS,
        "old_sequence_24":"UNKNOWN","original_deadline_extended":False,"new_ADB_calls":0,"new_TCP_calls":0,
        "new_native_business_calls":0,"new_model_calls":0,"current_device_state_observed_here":False}
    with (args.output/"REPORT.json").open("xb") as stream:
        stream.write(p.canonical(result));stream.flush();os.fsync(stream.fileno())
    clock()
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
