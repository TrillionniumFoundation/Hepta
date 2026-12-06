#!/usr/bin/env python3
"""Actual Mac component: TCP, same-ID receipts, process restart and crash windows.

The parent build owner owns one process group. Every native fixture remains in
that group, is a held direct child, and is reaped. No detached Apple child,
Linux subreaper, physical iOS execution or OS-reboot claim is made.
"""
from __future__ import annotations
import argparse
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import select
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import hia_ios_lan_client as client

PAIRS=((0,0),(0,1),(165,55),(165,56),(255,63),(97,64),(97,65),(127,127),(49,128))
def canonical(value): return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
need=client.need
pin=client.pin

class Fixture:
    def __init__(self, owner, name, directory, mode="new", fault=None, asset=None):
        self.owner=owner;self.name=name;self.folder=owner.output/"processes"/name
        self.folder.mkdir(mode=0o700,parents=True)
        self.directory=directory;self.buffer=bytearray();self.stdout=bytearray();self.done=False
        self.error_stream=(self.folder/"stderr").open("xb")
        argv=[str(owner.binary),str(directory),str(asset or owner.asset),mode,"127.0.0.1" if mode=="new" else "-"]
        if fault: argv.append(fault)
        self.started=time.monotonic_ns()
        self.intent={"name":name,"argv":argv,"started_ns":self.started,"deadline_ns":owner.deadline,
                     "cpu_limit_seconds":[10,10],"core_limit_bytes":[0,0],"file_limit_bytes":[4<<20,4<<20],
                     "address_space_limit_enforced":False,"new_process_group":False,"automatic_retry":False}
        (self.folder/"INTENT.json").write_bytes(canonical(self.intent))
        def limits():
            resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
            resource.setrlimit(resource.RLIMIT_FSIZE,(4<<20,4<<20))
        self.process=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.error_stream,
                                      cwd=owner.output,preexec_fn=limits)
        self.intent["pid"]=self.process.pid
        self.intent["observed_group"]=os.getpgid(self.process.pid)
        need(self.intent["observed_group"]==os.getpgrp(),"fixture remains in original owner process group")
        owner.fixtures.append(self)
    def remaining(self, maximum=10):
        remaining=(self.owner.deadline-time.monotonic_ns())/1e9
        need(remaining>0,"original component work deadline")
        return min(maximum,remaining)
    def line(self):
        deadline=time.monotonic()+self.remaining()
        while b"\n" not in self.buffer:
            remaining=deadline-time.monotonic();need(remaining>0,"finite native control response")
            ready,_,_=select.select([self.process.stdout],[],[],remaining);need(ready,"native control response timeout")
            part=os.read(self.process.stdout.fileno(),65536)
            if not part: return None
            self.stdout.extend(part);self.buffer.extend(part);need(len(self.stdout)<=1<<20,"bounded native control stdout")
        raw,_,rest=self.buffer.partition(b"\n");self.buffer=bytearray(rest)
        return client.strict_json(raw)
    def opened(self):
        row=self.line();need(row is not None and row["event"]=="OPENED" and row["status"]=="OK","actual native store opened")
        return row["snapshot"]
    def control(self, command):
        self.process.stdin.write((command+"\n").encode());self.process.stdin.flush()
        row=self.line();need(row is not None,"complete native control event");return row
    def finish(self, expected=(0,), *, send_quit=True):
        if self.done: return self.record
        if self.process.poll() is None and send_quit:
            row=self.control("quit");need(row["event"]=="CLOSED" and row["status"]=="OK","owned fixture closes")
        if self.process.poll() is None:self.process.wait(timeout=self.remaining())
        remaining=self.process.stdout.read(1<<20);self.stdout.extend(remaining)
        self.process.stdin.close();self.process.stdout.close();self.error_stream.close()
        try: os.waitpid(self.process.pid,os.WNOHANG);reaped=False
        except ChildProcessError: reaped=True
        ended=time.monotonic_ns()
        self.record={**self.intent,"ended_ns":ended,"elapsed_ns":ended-self.started,"returncode":self.process.returncode,
                     "held_direct_child_reaped":reaped,"stdout":pin(bytes(self.stdout)),
                     "stderr":pin((self.folder/"stderr").read_bytes()),"forced_cleanup":False}
        (self.folder/"stdout").write_bytes(self.stdout);(self.folder/"RESULT.json").write_bytes(canonical(self.record))
        self.done=True;need(reaped and self.process.returncode in expected,"actual selected native terminal state")
        return self.record
    def cleanup(self):
        if self.done:return
        if self.process.poll() is None:self.process.kill()
        try:self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:return
        try:self.finish(expected=(self.process.returncode,),send_quit=False)
        finally:
            if self.done:
                self.record["forced_cleanup"]=True
                (self.folder/"RESULT.json").write_bytes(canonical(self.record))

class Campaign:
    def __init__(self,args):
        self.output=args.output.resolve();self.output.mkdir(mode=0o700)
        self.deadline=args.deadline_ns
        self.binary=args.binary.resolve(strict=True);self.asset=args.app_input.resolve(strict=True)
        self.asset_raw=self.asset.read_bytes();self.binary_pin=pin(self.binary.read_bytes())
        self.fixtures=[];self.exchanges=[];self.controls=[];self.started=time.monotonic_ns()
        self.report={"schema":"hepta.hia.ios-lan-mac-component.v1","status":"RUNNING","started_ns":self.started,
                     "original_deadline_ns":self.deadline,"binary":self.binary_pin,"app_input":pin(self.asset_raw),
                     "processes":[],"exchanges":self.exchanges,"controls":self.controls,
                     "claims":{"macos_tcp_component":False,"physical_ios_lan":False,"ios_installed":False,
                               "os_reboot":False,"alternative_image_adoption":False,
                               "common_installed_workspace_producer":False,"linux_child_guarantees":False}}
    def child(self,name,directory=None,mode="new",fault=None,asset=None):
        return Fixture(self,name,directory or self.output/("state-"+name),mode,fault,asset)
    def session(self,directory):
        return client.load_session(directory/"session.json",component_loopback=True)
    def exchange(self,label,directory,sequence,command,**kw):
        session,identity=self.session(directory)
        result=client.exchange(session,identity,sequence,command,self.output/"exchanges"/label,
                               manifest_raw=self.asset_raw,**kw)
        summary={"label":label,"status":result["status"],"sequence":sequence,"command":command,
                 "report":pin((self.output/"exchanges"/label/"report.json").read_bytes()),"elapsed_ns":result["elapsed_ns"]}
        if "native_readback" in result:summary["native_readback"]=result["native_readback"]
        if "business_outcome" in result:summary["business_outcome"]=result["business_outcome"]
        self.exchanges.append(summary);need(result["status"].startswith("PASS_"),"actual exchange "+label+": "+str(result.get("error")))
        return result
    def control(self,name,evidence):
        self.controls.append({"name":name,"status":"PASS",**evidence})
    def raw_refusal(self,fixture,name,raw,*,half_close=True):
        session,_=self.session(fixture.directory);started=time.monotonic_ns()
        capture=bytearray();kind=None
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as stream:
            stream.settimeout(10);stream.connect((session["address"],session["port"]));stream.sendall(raw)
            if half_close:stream.shutdown(socket.SHUT_WR)
            try:
                chunk=stream.recv(4096);capture.extend(chunk);kind="EOF" if not chunk else "UNEXPECTED_RESPONSE"
            except ConnectionResetError:kind="RESET"
        elapsed=time.monotonic_ns()-started
        need(not capture and kind in ("EOF","RESET"),"invalid frame is not admitted: "+name)
        folder=self.output/"invalid-frames"/name;folder.mkdir(mode=0o700,parents=True)
        (folder/"request.frame").write_bytes(raw);(folder/"response.bin").write_bytes(capture)
        self.control(name,{"request":pin(raw),"response":pin(bytes(capture)),"terminal":kind,"elapsed_ns":elapsed})
        return elapsed
    def clone(self,name,source):
        result=self.output/("negative-"+name);shutil.copytree(source,result);return result
    def rejected_store(self,name,directory,mode="inspect",asset=None):
        child=self.child(name,directory,mode,asset=asset);need(child.line() is None,"negative store cannot emit OPENED")
        record=child.finish(expected=(2,3),send_quit=False)
        need(record["stderr"]["bytes"]>0,"explicit native refusal diagnostic")
        self.control(name,{"returncode":record["returncode"],"process":name,"native_entry_granted":False})
    def main41(self):
        child=self.child("main-first");first=child.opened();directory=child.directory
        original,_=self.session(directory)
        paused=child.control("pause");need(paused["status"]=="OK" and not paused["snapshot"]["listener_running"],"pause owns listener cleanup")
        try:
            probe=socket.create_connection((original["address"],original["port"]),timeout=1)
        except ConnectionRefusedError:pass
        else:probe.close();raise ValueError("paused listener remained connectable")
        resumed=child.control("resume");need(resumed["status"]=="OK" and resumed["snapshot"]["listener_running"],"foreground resumes listener")
        now,_=self.session(directory)
        need(all(now[k]==original[k] for k in ("session","key_hex","started_ns","deadline_ns","port","address","connections","last_sequence")),
             "pause/resume preserves exact original session, deadline and counters")
        self.control("pause-resume-original-session",{"deadline_unchanged":True,"connection_count_unchanged":True,"no_business_frame_sent_while_paused":True})
        sequence=1;self.exchange("main-01-status",directory,sequence,["status"]);original_receipts={}
        for index,(byte,size) in enumerate(PAIRS):
            identifier="main-"+str(index+1);sequence+=1
            run=self.exchange("main-%02d-run"%sequence,directory,sequence,["run",identifier,str(byte),str(size)],discard_result=index==8)
            if index==8:need(run["business_outcome"]=="UNKNOWN","reset result stays UNKNOWN")
            sequence+=1;read=self.exchange("main-%02d-receipt"%sequence,directory,sequence,["receipt",identifier])
            receipt=read["response"]["result"]["receipt_utf8"].encode()
            need(client.verify_receipt(receipt,self.asset_raw,identifier)["digest"]==sha256(bytes([byte])*size).hexdigest(),"same nine independent results")
            if index!=8:need(run["response"]["result"]["receipt_sha256"]==sha256(receipt).hexdigest(),"run binds original receipt")
            original_receipts[identifier]=receipt
        sequence+=1;self.exchange("main-20-select",directory,sequence,["select","1","0"])
        sequence+=1;self.exchange("main-21-conflict",directory,sequence,["select","1","0"],expect_refusal=True)
        before=child.control("snapshot")["snapshot"];need(before["native_calls_in_process"]==36 and before["retained_requests"]==9,"original nine executions")
        child.finish()
        restarted=self.child("main-restarted",directory,"resume");second=restarted.opened();current,_=self.session(directory)
        need(first["pid"]!=second["pid"] and second["native_calls_in_process"]==0 and second["generation"]==1
             and all(current[k]==original[k] for k in ("session","key_hex","started_ns","deadline_ns","address","port")),"same original session after actual process restart")
        sequence+=1;self.exchange("main-22-restarted",directory,sequence,["status"])
        for index,(byte,size) in enumerate(PAIRS):
            identifier="main-"+str(index+1);sequence+=1
            replay=self.exchange("main-%02d-replay"%sequence,directory,sequence,["run",identifier,str(byte),str(size)])
            need(replay["response"]["result"]["status"]=="REPLAYED" and replay["response"]["result"]["native_calls_in_process"]==0,"no native entry on replay")
            sequence+=1;read=self.exchange("main-%02d-retained"%sequence,directory,sequence,["receipt",identifier])
            need(read["response"]["result"]["receipt_utf8"].encode()==original_receipts[identifier],"original receipt byte equality after restart")
        sequence+=1;final=self.exchange("main-41-final",directory,sequence,["status"])
        need(sequence==41 and final["response"]["result"]["native_calls_in_process"]==0 and final["response"]["result"]["connections"]==41,
             "exact 41-exchange denominator and no replay entry")
        stopped=restarted.control("stop");need(stopped["status"]=="OK" and not stopped["snapshot"]["session_enabled"] and
            not stopped["snapshot"]["listener_running"],"explicit stop owns terminal listener cleanup")
        refused=restarted.control("resume");need(refused["status"]=="REFUSED","stopped original session cannot restart")
        self.control("stop-is-terminal",{"listener_closed":True,"resume_refused":True})
        restarted.finish()
        self.report["main41"]={"exchanges":41,"business_inputs":9,"native_word_calls":36,"native_calls_after_restart":0,
            "same_id_receipts_byte_equal":9,"reset_sequence":18,"reset_outcome_preserved":"UNKNOWN",
            "original_receipts":[{"request_id":key,**pin(value)} for key,value in original_receipts.items()],
            "original_session_duration_ns":original["deadline_ns"]-original["started_ns"],
            "same_session_deadline_after_process_restart":True,"processes":[first["pid"],second["pid"]]}
    def transport_controls(self):
        child=self.child("transport-controls");child.opened();directory=child.directory;session,_=self.session(directory)
        payload=client.request_payload(session,1,["status"]);frame=client.request_frame(session,payload)
        damaged=bytearray(frame);damaged[-1]^=1
        cases=[
            ("wrong-hmac",bytes(damaged)),("wrong-magic",b"XXXXXXXX"+frame[8:]),
            ("oversized-length",client.REQUEST_MAGIC+(1025).to_bytes(4,"big")),
            ("truncated-frame",frame[:-1]),("trailing-byte",frame+b"x"),("second-frame",frame+frame),
            ("wrong-session",client.request_frame(session,b"0"*32+payload[32:])),
            ("noncanonical-integer",client.request_frame(session,(session["session"]+"\t01\tstatus\n").encode())),
            ("boolean-sequence",client.request_frame(session,(session["session"]+"\ttrue\tstatus\n").encode())),
            ("path-request-id",client.request_frame(session,(session["session"]+"\t1\trun\t../escape\t0\t0\n").encode())),
            ("alternative-image",client.request_frame(session,(session["session"]+"\t1\tselect\t2\t0\n").encode())),
            ("unknown-operation",client.request_frame(session,(session["session"]+"\t1\tunknown\n").encode())),
            ("non-ascii-payload",client.request_frame(session,(session["session"]+"\t1\tstatus").encode()+b"\xff\n")),
        ]
        for name,raw in cases:self.raw_refusal(child,name,raw)
        elapsed=self.raw_refusal(child,"absolute-eight-second-no-half-close",frame,half_close=False)
        need(7_500_000_000<=elapsed<=9_500_000_000,"actual original eight-second connection boundary")
        observed=child.control("snapshot")["snapshot"]
        need(observed["native_calls_in_process"]==0 and observed["last_sequence"]==0 and observed["connections"]==len(cases)+1,
             "invalid connections counted but never sequence-authorized or executed")
        self.control("invalid-frames-no-authority",{"connections":len(cases)+1,"sequence":0,"native_word_calls":0})
        self.exchange("control-valid-status",directory,1,["status"])
        self.exchange("control-duplicate-sequence",directory,1,["status"],expect_refusal=True)
        run=self.exchange("control-maximum-input",directory,2,["run","control-original","255","1024"])
        need(run["response"]["result"]["status"]=="EXECUTED","maximum finite input actually executed")
        self.exchange("control-conflicting-id",directory,3,["run","control-original","0","0"],expect_refusal=True)
        self.exchange("control-original-receipt",directory,4,["receipt","control-original"])
        self.rejected_store("exclusive-store-lock",directory)
        child.finish()
        self.report["control_native_word_calls"]=4
        return directory
    def storage_controls(self,template):
        receipt_name="receipt-control-original"
        def plain(value,path):path.write_bytes(canonical(value));path.chmod(0o600)
        def change_receipt(name,mutate):
            folder=self.clone(name,template);path=folder/receipt_name;value=client.strict_json(path.read_bytes());mutate(value)
            raw=canonical(value);path.write_bytes(raw)
            state_path=folder/"state.json";state=client.strict_json(state_path.read_bytes())
            state["requests"]["control-original"].update(receipt_bytes=len(raw),receipt_sha256=sha256(raw).hexdigest())
            plain(state,state_path);self.rejected_store(name,folder)
        change_receipt("receipt-elapsed-mismatch",lambda x:x["native"].__setitem__("elapsed_ns",x["native"]["elapsed_ns"]+1))
        change_receipt("receipt-entry-mismatch",lambda x:x["native"].__setitem__("entry_address",x["native"]["entry_address"]+4))
        change_receipt("receipt-writable-mapping",lambda x:x["native"].__setitem__("protection_before",7))
        change_receipt("receipt-boolean-version",lambda x:x.__setitem__("version",True))
        change_receipt("receipt-wrong-source",lambda x:x.__setitem__("app_sha256","0"*64))
        change_receipt("receipt-wrong-nonce",lambda x:x.__setitem__("nonce","0"*32))
        change_receipt("receipt-changed-byte",lambda x:x["native"].__setitem__("payload_after_hex",("01" if x["native"]["payload_after_hex"][:2]=="00" else "00")+x["native"]["payload_after_hex"][2:]))
        folder=self.clone("duplicate-json",template);path=folder/receipt_name;raw=path.read_bytes();path.write_bytes(b'{"status":"EXECUTED",'+raw[1:])
        self.rejected_store("duplicate-json",folder)
        folder=self.clone("receipt-hardlink",template);os.link(folder/receipt_name,folder/"extra-link")
        self.rejected_store("receipt-hardlink",folder)
        folder=self.clone("receipt-symlink",template);path=folder/receipt_name;path.rename(folder/"original-data");path.symlink_to("original-data")
        self.rejected_store("receipt-symlink",folder)
        folder=self.clone("weak-receipt-mode",template);(folder/receipt_name).chmod(0o644)
        self.rejected_store("weak-receipt-mode",folder)
        folder=self.clone("missing-state",template);(folder/"state.json").unlink();self.rejected_store("missing-state",folder)
        folder=self.clone("missing-session",template);(folder/"session.json").unlink();self.rejected_store("missing-session",folder,"resume")
        folder=self.clone("rolled-back-session-file",template);path=folder/"session.json";value=client.strict_json(path.read_bytes());value["last_sequence"]-=1
        plain(value,path);self.rejected_store("rolled-back-session-file",folder,"resume")
        for name,change in (
            ("expired-session",lambda x:(x.__setitem__("started_ns",x["started_ns"]-600_000_000_000),x.__setitem__("deadline_ns",x["deadline_ns"]-600_000_000_000))),
            ("other-boot-session",lambda x:x["boot"].__setitem__("seconds",x["boot"]["seconds"]-1)),
            ("excess-connections",lambda x:x.__setitem__("connections",97)),
            ("extended-deadline",lambda x:x.__setitem__("deadline_ns",x["deadline_ns"]+1)),
            ("boolean-session-counter",lambda x:x.__setitem__("connections",True)),
        ):
            folder=self.clone(name,template);value=client.strict_json((folder/"session.json").read_bytes());change(value)
            plain(value,folder/"session.json");state=client.strict_json((folder/"state.json").read_bytes());state["session"]=value;plain(state,folder/"state.json")
            self.rejected_store(name,folder,"resume")
        for name,change in (
            ("wrong-app-entry",lambda x:x["loaded_payload"].__setitem__("entry_offset",x["loaded_payload"]["entry_offset"]+4)),
            ("wrong-app-payload",lambda x:x["loaded_payload"].__setitem__("sha256","0"*64)),
            ("wrong-app-source",lambda x:x.__setitem__("source_commit","0"*40)),
        ):
            folder=self.clone(name,template);asset=self.output/(name+".json");value=client.strict_json(self.asset_raw);change(value);plain(value,asset)
            self.rejected_store(name,folder,asset=asset)
    def crash_controls(self):
        reserved=self.child("crash-before-accept",fault="before-accept");reserved.opened()
        session,identity=self.session(reserved.directory)
        result=client.exchange(session,identity,1,["run","reserved-original","97","64"],self.output/"crash-reserved-exchange",manifest_raw=self.asset_raw)
        need(result["status"]=="FAIL" and result.get("business_outcome")=="UNKNOWN" and "accepted" not in result,
             "durable reservation before acknowledgement remains an unknown client result")
        reserved.finish(expected=(85,),send_quit=False)
        restarted=self.child("reserved-restarted",reserved.directory,"resume");snapshot=restarted.opened()
        need(snapshot["pending"]=="reserved-original" and snapshot["native_calls_in_process"]==0,"pre-ack reservation survives actual process loss")
        self.exchange("reserved-same-id-refused",reserved.directory,2,["run","reserved-original","97","64"],expect_refusal=True)
        need(restarted.control("snapshot")["snapshot"]["native_calls_in_process"]==0,"no entry from restored reservation")
        restarted.finish();self.control("crash-before-accept-stays-unknown",{"native_calls_after_restart":0,"acceptance_frame_observed":False})
        pending=self.child("crash-after-pending",fault="after-pending");pending.opened()
        session,identity=self.session(pending.directory)
        result=client.exchange(session,identity,1,["run","pending-original","97","64"],self.output/"crash-pending-exchange",manifest_raw=self.asset_raw)
        need(result["status"]=="FAIL" and result.get("accepted",{}).get("phase")=="TRANSPORT_ACCEPTED","pending crash has an accepted unknown request")
        pending.finish(expected=(86,),send_quit=False)
        restarted=self.child("pending-restarted",pending.directory,"resume");snapshot=restarted.opened()
        need(snapshot["pending"]=="pending-original" and snapshot["status"]=="READY_WITH_UNKNOWN" and snapshot["native_calls_in_process"]==0,"pending result remains UNKNOWN on restart")
        self.exchange("pending-same-id-refused",pending.directory,2,["run","pending-original","97","64"],expect_refusal=True)
        self.exchange("pending-new-id-refused",pending.directory,3,["run","new-id","97","64"],expect_refusal=True)
        need(restarted.control("snapshot")["snapshot"]["native_calls_in_process"]==0,"pending recovery never repeats business")
        restarted.finish();self.control("crash-after-pending-stays-unknown",{"native_calls_after_restart":0,"same_id_refused":True,"new_id_refused":True})
        saved=self.child("crash-after-receipt",fault="after-receipt");saved.opened()
        session,identity=self.session(saved.directory)
        result=client.exchange(session,identity,1,["run","saved-original","97","65"],self.output/"crash-receipt-exchange",manifest_raw=self.asset_raw)
        need(result["status"]=="FAIL" and result.get("accepted",{}).get("phase")=="TRANSPORT_ACCEPTED","saved crash has accepted unknown client result")
        saved.finish(expected=(87,),send_quit=False)
        original=(saved.directory/"receipt-saved-original").read_bytes();client.verify_receipt(original,self.asset_raw,"saved-original")
        restarted=self.child("receipt-restarted",saved.directory,"resume");snapshot=restarted.opened()
        need(snapshot["pending"] is None and snapshot["native_calls_in_process"]==0 and snapshot["retained_requests"]==1,"durable original result recovered without entry")
        replay=self.exchange("saved-same-id-replay",saved.directory,2,["run","saved-original","97","65"])
        read=self.exchange("saved-original-receipt",saved.directory,3,["receipt","saved-original"])
        need(replay["response"]["result"]["status"]=="REPLAYED" and read["response"]["result"]["receipt_utf8"].encode()==original and
             read["response"]["result"]["native_calls_in_process"]==0,"pre-index crash recovery preserves exact original receipt bytes")
        restarted.finish();self.control("crash-after-receipt-recovers-original",{"native_calls_after_restart":0,"receipt":pin(original)})
    def session_transactions(self,template):
        initial=self.child("initial-session-checkpoint",fault="after-initial-session-checkpoint")
        need(initial.line() is None,"initial session interrupted before OPENED")
        initial.finish(expected=(89,),send_quit=False)
        checkpoint=(initial.directory/"state.json").read_bytes()
        value=client.strict_json(checkpoint)["session"]
        need(value["deadline_ns"]-value["started_ns"]==600_000_000_000 and value["connections"]==0 and
             not (initial.directory/"session.json").exists(),"original first-session checkpoint durably exists")
        for mode in ("resume","new"):
            self.rejected_store("initial-checkpoint-"+mode,initial.directory,mode)
            need((initial.directory/"state.json").read_bytes()==checkpoint and not (initial.directory/"session.json").exists(),
                 "initial interruption cannot replace authority or extend its deadline")
        self.control("actual-initial-session-publication-interruption",{"exit_code":89,"original_checkpoint":pin(checkpoint),
            "deadline_unchanged":True,"connections":0,"replacement_refused":True})
        active=self.child("active-session-checkpoint",fault="after-session-checkpoint");active.opened()
        original=client.private_read(active.directory/"session.json")
        session,identity=self.session(active.directory)
        result=client.exchange(session,identity,1,["status"],self.output/"active-checkpoint-exchange",manifest_raw=self.asset_raw)
        need(result["status"]=="FAIL" and "accepted" not in result,"connection checkpoint crash precedes request acceptance")
        active.finish(expected=(88,),send_quit=False)
        checkpoint=(active.directory/"state.json").read_bytes();committed=client.strict_json(checkpoint)["session"]
        need(committed["connections"]==1 and committed["last_sequence"]==0 and
             client.private_read(active.directory/"session.json")==original and
             all(committed[k]==session[k] for k in ("session","key_hex","started_ns","deadline_ns","address","port")),
             "new counted connection survives only in original checkpoint")
        for mode in ("resume","new"):
            self.rejected_store("active-checkpoint-"+mode,active.directory,mode)
            need((active.directory/"state.json").read_bytes()==checkpoint and client.private_read(active.directory/"session.json")==original,
                 "interrupted active checkpoint never rolls back counters or recreates the session")
        self.control("actual-active-session-publication-interruption",{"exit_code":88,"checkpoint":pin(checkpoint),
            "previous_pairing_file":pin(original),"retained_connection_count":1,"previous_exported_count":0,"deadline_unchanged":True})
        folder=self.clone("endpoint-conflict",template);session,_=self.session(folder)
        before={name:(folder/name).read_bytes() for name in ("state.json","session.json")}
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as occupied:
            occupied.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            occupied.bind((session["address"],session["port"]));occupied.listen(1)
            self.rejected_store("actual-endpoint-conflict",folder,"resume")
            failed=self.fixtures[-1]
            need(failed.record["returncode"]==3 and b"bind selected original private TCP endpoint" in (failed.folder/"stderr").read_bytes(),
                 "actual original endpoint bind failure")
            self.rejected_store("new-after-bind-failure",folder,"new")
            failed=self.fixtures[-1]
            need(failed.record["returncode"]==3 and b"retained session is never replaced" in (failed.folder/"stderr").read_bytes(),
                 "failed resumption cannot fall through to a new session")
        need(all((folder/name).read_bytes()==raw for name,raw in before.items()),"failed start leaves exact original session and counters")
        self.control("start-failure-retains-original-session",{"state":pin(before["state.json"]),"session":pin(before["session.json"]),
            "deadline_unchanged":True,"counter_unchanged":True,"replacement_refused":True})
    def in_process_write_failure(self):
        child=self.child("in-process-write-failure");child.opened()
        session,identity=self.session(child.directory);path=child.directory/"session.json"
        original=path.read_bytes();path.rename(child.directory/"session-before-write-failure.json");path.mkdir(mode=0o700)
        result=client.exchange(session,identity,1,["status"],self.output/"write-failure-exchange",manifest_raw=self.asset_raw)
        need(result["status"]=="FAIL" and "accepted" not in result,"real pairing-output refusal precedes authority")
        checkpoint=(child.directory/"state.json").read_bytes()
        need(client.strict_json(checkpoint)["session"]["connections"]==1 and path.is_dir(),"first fsynced checkpoint preserved after real second-file failure")
        snapshot=child.control("snapshot")["snapshot"]
        need(snapshot["state_poisoned"] is True and snapshot["status"]=="STORE_FAILED" and snapshot["native_calls_in_process"]==0,
             "live store is poisoned by actual durable write failure")
        for command in ("resume","start"):
            row=child.control(command)
            need(row["status"]=="REFUSED" and "requires reopening" in row["error"],"same-process poisoned state cannot grant a fresh listener")
        need((child.directory/"state.json").read_bytes()==checkpoint and path.is_dir() and
             (child.directory/"session-before-write-failure.json").read_bytes()==original,"no in-process repair, rollback or replacement")
        child.finish();self.control("actual-write-failure-poisons-live-store",{"checkpoint":pin(checkpoint),
            "original_pairing_file":pin(original),"retained_connection_count":1,"native_word_calls":0,"resume_and_start_refused":True})
    def connection_budget(self):
        child=self.child("connection-budget");child.opened();session,_=self.session(child.directory)
        for i in range(96):
            with socket.create_connection((session["address"],session["port"]),timeout=3) as stream:
                stream.settimeout(3);stream.shutdown(socket.SHUT_WR);need(stream.recv(1)==b"","bounded unauthenticated connection closed")
        observations=[]
        for _ in range(20):
            row=child.control("snapshot")["snapshot"];observations.append({"connections":row["connections"],"enabled":row["session_enabled"],"running":row["listener_running"]})
            if not row["listener_running"]:break
            time.sleep(0.01)
        need(row["connections"]==96 and not row["listener_running"] and not row["session_enabled"] and row["native_calls_in_process"]==0,"actual 96 accepted connection budget is terminal")
        need(child.control("resume")["status"]=="REFUSED","connection budget cannot be reset by resume")
        child.finish();self.control("actual-96-connection-budget",{"accepted_connections":96,"native_word_calls":0,"terminal_observations":observations})
    def run(self):
        try:
            self.main41();template=self.transport_controls();self.storage_controls(template);self.crash_controls();self.session_transactions(template);self.in_process_write_failure();self.connection_budget()
            need(pin(self.binary.read_bytes())==self.binary_pin and self.asset.read_bytes()==self.asset_raw,"unchanged exact native executable and asset")
            need(all(x.done and x.record["held_direct_child_reaped"] and not x.record["forced_cleanup"] for x in self.fixtures),"all fixture direct children actually closed")
            try:os.waitpid(-1,os.WNOHANG);echild=False
            except ChildProcessError:echild=True
            need(echild and time.monotonic_ns()<=self.deadline,"original owner deadline and actual ECHILD")
            self.report.update(status="PASS_MAC_COMPONENT_AND_RETAINED_TCP_RECOVERY",all_direct_children_echild=True)
            self.report["claims"]["macos_tcp_component"]=True
        except BaseException as error:
            self.report.update(status="FAIL",error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
            raise
        finally:
            for fixture in self.fixtures:fixture.cleanup()
            self.report["processes"]=[x.record for x in self.fixtures if x.done]
            self.report["ended_ns"]=time.monotonic_ns();self.report["elapsed_ns"]=self.report["ended_ns"]-self.started
            self.report["controls_passed"]=len(self.controls)
            (self.output/"RESULT.json").write_bytes(canonical(self.report))
            print(json.dumps({"status":self.report["status"],"report":str(self.output/"RESULT.json"),"controls":len(self.controls),
                              "processes":len(self.fixtures),"exchanges":len(self.exchanges)},sort_keys=True))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",type=Path,required=True);parser.add_argument("--app-input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True);parser.add_argument("--deadline-ns",type=int,required=True)
    args=parser.parse_args();need(sys.platform=="darwin" and sys.flags.isolated==1 and sys.dont_write_bytecode,"actual isolated Mac fixture")
    os.umask(0o077);Campaign(args).run();return 0
if __name__=="__main__":raise SystemExit(main())
