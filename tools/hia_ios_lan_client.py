#!/usr/bin/env python3
"""One authenticated finite iOS LAN exchange, with original receipt verification.

No connection or business request is retried. A deliberate reset after the
authenticated acceptance frame is UNKNOWN until its original receipt is read.
The explicit loopback option is for the Mac component fixture only.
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

REQUEST_MAGIC=b"HIAILAN1"
RESPONSE_MAGIC=b"HIAILAR1"
REQUEST_DOMAIN=b"hepta.hia.ios-lan.request.v1\0"
RESPONSE_DOMAIN=b"hepta.hia.ios-lan.response.v1\0"
MAX_RESPONSE=4<<20

def need(ok, why):
    if not ok: raise ValueError(why)

def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def strict_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,"duplicate JSON member")
            result[key]=value
        return result
    def constant(_): raise ValueError("nonfinite JSON value")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)

def integer(value, maximum):
    return type(value) is int and 0<=value<=maximum

def private_read(path, limit=1<<20):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()
             and stat.S_IMODE(before.st_mode)==0o600 and 0<before.st_size<=limit,"private owned input")
        raw=stream.read(limit+1);after=os.fstat(stream.fileno())
    named=os.stat(path,follow_symlinks=False)
    fields=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    need(fields(before)==fields(after)==fields(named) and len(raw)==before.st_size,"unchanged complete input")
    return raw

def load_session(path, *, component_loopback=False):
    raw=private_read(path,8192);value=strict_json(raw)
    expected={"schema","app_sha256","enabled","session","key_hex","address","port","started_ns",
              "deadline_ns","boot","last_sequence","connections","mode"}
    need(type(value) is dict and set(value)==expected
         and value["schema"]=="hepta.hia.ios-lan-private.v1" and value["enabled"] is True,"closed session authority")
    for key,count in (("session",32),("key_hex",64),("app_sha256",64)):
        need(type(value[key]) is str and re.fullmatch("[0-9a-f]{"+str(count)+"}",value[key]),"canonical session field")
    address=ipaddress.IPv4Address(value["address"])
    need(str(address)==value["address"] and integer(value["port"],65535) and value["port"]>=1024,"endpoint")
    if component_loopback:
        need(str(address)=="127.0.0.1" and value["mode"]=="MAC_COMPONENT_LOOPBACK","explicit Mac loopback scope")
    else:
        need(any(address in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
             and value["mode"]=="PRIVATE_IPV4_LAN","selected private IPv4 LAN")
    need(integer(value["started_ns"],(1<<63)-1) and value["started_ns"]>0
         and integer(value["deadline_ns"],(1<<63)-1)
         and value["deadline_ns"]-value["started_ns"]==600_000_000_000
         and integer(value["last_sequence"],1_000_000_000) and integer(value["connections"],96),"original finite session")
    boot=value["boot"]
    need(type(boot) is dict and set(boot)=={"seconds","microseconds"} and integer(boot["seconds"],(1<<63)-1)
         and boot["seconds"]>0 and integer(boot["microseconds"],999999),"original boot identity")
    return value,pin(raw)

def request_payload(session, sequence, command):
    need(integer(sequence,1_000_000_000),"sequence")
    need(command and all(type(word) is str and word.isascii() and all(32<=ord(c)<=126 for c in word)
                         for word in command),"ASCII command")
    def number(word, maximum):
        need(re.fullmatch(r"0|[1-9][0-9]{0,18}",word) and int(word)<=maximum,"canonical command number")
    op=command[0]
    if op=="status": need(len(command)==1,"status arity")
    elif op=="receipt":
        need(len(command)==2 and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",command[1]),"receipt identifier")
    elif op=="run":
        need(len(command)==4 and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",command[1]),"run identifier")
        number(command[2],255);number(command[3],1024)
    elif op=="select":
        need(len(command)==3 and command[1]=="1","only the same packaged image")
        number(command[2],1_000_000_000)
    else: raise ValueError("unreviewed operation")
    raw=("\t".join([session["session"],str(sequence),*command])+"\n").encode("ascii")
    need(0<len(raw)<=1024,"request length")
    return raw

def request_frame(session,payload):
    header=REQUEST_MAGIC+struct.pack(">I",len(payload))
    return header+payload+hmac.digest(bytes.fromhex(session["key_hex"]),REQUEST_DOMAIN+header+payload,"sha256")

def read_exact(stream,count,deadline,capture):
    result=bytearray()
    while len(result)<count:
        remaining=deadline-time.monotonic();need(remaining>0,"whole client deadline")
        stream.settimeout(remaining);part=stream.recv(count-len(result));need(part,"incomplete frame")
        result.extend(part);capture.extend(part)
        need(len(capture)<=2*MAX_RESPONSE+4096,"bounded complete response stream")
    return bytes(result)

def response_frame(stream,session,sequence,payload,deadline,capture):
    header=read_exact(stream,12,deadline,capture);need(header[:8]==RESPONSE_MAGIC,"response magic")
    length,=struct.unpack(">I",header[8:]);need(0<length<=MAX_RESPONSE,"response length")
    raw=read_exact(stream,length,deadline,capture);mac=read_exact(stream,32,deadline,capture)
    expected=hmac.digest(bytes.fromhex(session["key_hex"]),RESPONSE_DOMAIN+header+raw,"sha256")
    need(hmac.compare_digest(mac,expected),"response authentication")
    value=strict_json(raw)
    need(type(value) is dict,"response object")
    extra={"TRANSPORT_ACCEPTED":set(),"RESULT":{"result"},"REFUSED":{"error"}}.get(value.get("phase"))
    need(extra is not None and set(value)=={"schema","phase","session","sequence","request_sha256"}|extra
         and value["schema"]=="hepta.hia.ios-lan-response.v1" and value["session"]==session["session"]
         and type(value["sequence"]) is int and value["sequence"]==sequence
         and value["request_sha256"]==sha256(payload).hexdigest(),"exact original request binding")
    return value,header+raw+mac

def verify_receipt(raw, manifest_raw, request_id):
    value=strict_json(raw);manifest=strict_json(manifest_raw)
    need(type(manifest) is dict and manifest["schema"]=="hepta.hia.ios-lan-app-input.v1"
         and manifest["native_workspace_scope"]=="DEVELOPMENT_NOT_COLD_QUALIFICATION","development application input")
    need(type(value) is dict and set(value)=={"schema","status","operation","request_id","byte","size","version",
         "generation","app_sha256","nonce","digest","native"} and value["schema"]=="hepta.hia.ios-lan-receipt.v1"
         and value["status"]=="EXECUTED" and value["operation"]=="run" and value["request_id"]==request_id
         and value["app_sha256"]==sha256(manifest_raw).hexdigest(),"original receipt scope")
    need(integer(value["byte"],255) and integer(value["size"],1024) and type(value["version"]) is int
         and value["version"]==1 and integer(value["generation"],1_000_000_000)
         and type(value["nonce"]) is str and re.fullmatch(r"[0-9a-f]{32}",value["nonce"]),"original request body")
    expected_digest=sha256(bytes([value["byte"]])*value["size"]).hexdigest()
    need(value["digest"]==expected_digest,"independent SHA-256 oracle")
    native=value["native"];image=manifest["loaded_payload"]
    expected={"schema","pid","word_calls","calls_before","calls_after","started_ns","ended_ns","elapsed_ns","boot",
              "payload_bytes","entry_offset","address","entry_address","protection_before","protection_after",
              "payload_before_hex","payload_after_hex"}
    need(type(native) is dict and set(native)==expected and native["schema"]=="hepta.hia.apple-in-process-native.v1",
         "Apple in-process observation; no Linux child guarantees")
    for key in expected-{"schema","boot","payload_before_hex","payload_after_hex"}:
        need(integer(native[key],(1<<63)-1),"strict native observation integer")
    need(native["pid"]>0 and native["word_calls"]==4 and native["calls_after"]==native["calls_before"]+4
         and 0<native["started_ns"]<=native["ended_ns"] and native["elapsed_ns"]==native["ended_ns"]-native["started_ns"]
         and native["payload_bytes"]==image["bytes"] and native["entry_offset"]==image["entry_offset"]
         and native["address"]>0 and native["entry_address"]==native["address"]+image["entry_offset"]
         and native["protection_before"]==native["protection_after"]==5,"exact native entry, calls, time and RX observation")
    boot=native["boot"]
    need(type(boot) is dict and set(boot)=={"seconds","microseconds"} and integer(boot["seconds"],(1<<63)-1)
         and boot["seconds"]>0 and integer(boot["microseconds"],999999),"native boot observation")
    for key in ("payload_before_hex","payload_after_hex"):
        need(type(native[key]) is str and re.fullmatch("[0-9a-f]{"+str(image["bytes"]*2)+"}",native[key]),"complete native byte encoding")
    before=bytes.fromhex(native["payload_before_hex"]);after=bytes.fromhex(native["payload_after_hex"])
    need(before==after and pin(before)=={"bytes":image["bytes"],"sha256":image["sha256"]},"complete original loaded bytes")
    return {"request_id":request_id,"byte":value["byte"],"size":value["size"],"digest":expected_digest,
            "pid":native["pid"],"word_calls":native["word_calls"],"native_elapsed_ns":native["elapsed_ns"],"payload":pin(before)}

def exchange(session,session_pin,sequence,command,output,*,manifest_raw,discard_result=False,expect_refusal=False):
    output=Path(output);output.mkdir(mode=0o700,parents=True,exist_ok=False)
    payload=request_payload(session,sequence,command);frame=request_frame(session,payload)
    (output/"request.frame").write_bytes(frame)
    started=time.monotonic_ns();deadline=time.monotonic()+10;capture=bytearray();stream=None;frame_sent=False
    report={"schema":"hepta.hia.ios-lan-client-exchange.v1","status":"FAIL","session":session["session"],
            "sequence":sequence,"command":command,"mode":session["mode"],"private_session_pin":session_pin,
            "key_disclosed":False,"request":pin(payload),"request_frame":pin(frame),"stream_eof_observed":False,
            "client_connection_limit_ns":10_000_000_000,"automatic_retry":False,
            "claims":{"physical_ios_qualified":False,"common_installed_producer_qualified":False}}
    try:
        stream=socket.socket(socket.AF_INET,socket.SOCK_STREAM);stream.settimeout(max(0.001,deadline-time.monotonic()))
        stream.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);stream.connect((session["address"],session["port"]))
        remaining=deadline-time.monotonic();need(remaining>0,"whole client connect deadline")
        stream.settimeout(remaining);stream.sendall(frame);frame_sent=True;stream.shutdown(socket.SHUT_WR)
        accepted,raw=response_frame(stream,session,sequence,payload,deadline,capture)
        (output/"accepted.frame").write_bytes(raw);report["accepted"]=accepted
        if accepted["phase"]=="REFUSED":
            need(expect_refusal,"request refused before acceptance")
            value=accepted
        else:
            need(accepted["phase"]=="TRANSPORT_ACCEPTED","request was not accepted")
            if discard_result:
                need(not expect_refusal,"discard is not refusal")
                stream.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack("ii",1,0));stream.close();stream=None
                report.update(status="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT",business_outcome="UNKNOWN",
                              disconnect="actual selected TCP socket reset with zero linger",final_response_bytes_read=0)
                return report
            value,raw=response_frame(stream,session,sequence,payload,deadline,capture)
            (output/"result.frame").write_bytes(raw)
        report["response"]=value
        stream.settimeout(max(0.001,deadline-time.monotonic()))
        trailing=stream.recv(1);capture.extend(trailing);need(not trailing,"trailing response byte")
        report["stream_eof_observed"]=True
        if expect_refusal:
            need(value["phase"]=="REFUSED" and type(value["error"]) is str,"authenticated explicit refusal")
            report["status"]="PASS_AUTHENTICATED_REFUSAL";return report
        need(value["phase"]=="RESULT","operation refused")
        result=value["result"];need(type(result) is dict and result.get("app_sha256")==sha256(manifest_raw).hexdigest(),"application binding")
        op=command[0];allowed={"status":{"READY","READY_WITH_UNKNOWN"},"run":{"EXECUTED","REPLAYED"},
                             "receipt":{"RETAINED_RECEIPT"},"select":{"SELECTED"}}
        need(result.get("status") in allowed[op],"operation scope")
        if op=="run":
            need(result["request_id"]==command[1] and type(result["cached"]) is bool and
                 result["cached"] is (result["status"]=="REPLAYED") and type(result["byte"]) is int and
                 result["byte"]==int(command[2]) and type(result["size"]) is int and result["size"]==int(command[3]) and
                 result["digest"]==sha256(bytes([int(command[2])])*int(command[3])).hexdigest(),"same original request body and result")
        elif op=="receipt":
            need(result["request_id"]==command[1] and type(result["receipt_utf8"]) is str,"original receipt string")
            original=result["receipt_utf8"].encode("utf-8")
            need(type(result["receipt_bytes"]) is int and pin(original)=={"bytes":result["receipt_bytes"],"sha256":result["receipt_sha256"]},
                 "original immutable receipt bytes")
            (output/"original-receipt.json").write_bytes(original)
            report["native_readback"]=verify_receipt(original,manifest_raw,command[1])
        elif op=="select":
            need(type(result["version"]) is int and result["version"]==1 and type(result["generation"]) is int
                 and result["generation"]==int(command[2])+1 and result["selection_scope"]=="SAME_PACKAGED_IMAGE_ONLY","same-image generation")
        report["status"]="PASS_AUTHENTICATED_EXCHANGE"
    except Exception as error:
        report["error"]=type(error).__name__+": "+str(error)
        if frame_sent: report["business_outcome"]="UNKNOWN"
    finally:
        if stream is not None: stream.close()
        report["elapsed_ns"]=time.monotonic_ns()-started
        report["received_stream"]=pin(bytes(capture))
        report["received_stream_kind"]="ENTIRE_STREAM_THROUGH_EOF" if report["stream_eof_observed"] else "READ_PREFIX_UNTIL_CLOSE_OR_FAILURE"
        (output/"response-stream.bin").write_bytes(capture)
        (output/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-file",type=Path,required=True);parser.add_argument("--app-input",type=Path,required=True)
    parser.add_argument("--sequence",type=int,required=True);parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--component-loopback",action="store_true");parser.add_argument("--discard-result",action="store_true")
    parser.add_argument("command",nargs="+");args=parser.parse_args()
    session,identity=load_session(args.session_file,component_loopback=args.component_loopback)
    result=exchange(session,identity,args.sequence,args.command,args.output,manifest_raw=args.app_input.read_bytes(),discard_result=args.discard_result)
    print(json.dumps({"status":result["status"],"report":str(args.output/"report.json"),"error":result.get("error")},sort_keys=True))
    return 0 if result["status"].startswith("PASS_") else 1

if __name__=="__main__": raise SystemExit(main())
