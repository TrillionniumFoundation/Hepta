"""Observe finite iOS TCP disconnect/replay and a separately requested restart.

This command opens only the explicitly supplied local IPv4 endpoint. It never
installs, signs, launches, kills or configures the phone. Each connection retains
its original intent, all sent/received bytes and terminal/error observation.
An incomplete or unknown reply stops the finite campaign without a replacement
request. App-instance nonces are observations, not independent OS attestation.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import select
import socket
import stat
import struct
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("_hia_ios_wire", ROOT / "tools/hia_ios_app_protocol.py")
wire = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(wire)
PROFILE = "hepta.hia.ios-finite-lan-observation.v1"
MAX_CONNECTIONS = {"disconnect": 19, "after-restart": 9}


def read(path, maximum=1 << 20):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        wire.require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= maximum,
                     "not a complete bounded ordinary observation")
        parts, left = [], before.st_size + 1
        while left:
            part = os.read(fd, min(left, 65536))
            if not part: break
            parts.append(part); left -= len(part)
        raw = b"".join(parts)
        keys = ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
        pin = {key:getattr(before,key) for key in keys}
        wire.require(len(raw) == before.st_size and all(pin[k] == getattr(os.fstat(fd),k) == getattr(path.lstat(),k)
                                                        for k in keys), "observation changed while read")
        return raw, {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":pin}
    finally:
        os.close(fd)


def save_once(path, raw):
    path = Path(path)
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o600)
    try:
        used = 0
        while used < len(raw):
            used += os.write(fd,raw[used:])
        os.fsync(fd)
    finally:
        os.close(fd)
    wire.require(read(path, 2 << 20)[0] == raw, "saved observation full bytes differ")


def store_json(path, value):
    save_once(path, wire.canonical(value))


def identity(path, expected):
    raw, pin = read(path)
    wire.require(pin["sha256"] == wire.digest(expected), "unsigned-build input identity differs")
    value = wire.parse(raw, maximum=1 << 20)
    wire.require(value.get("schema") == wire.IDENTITY_SCHEMA and value.get("parent") ==
                 "7a6cb89c4693261be7b1583f16c5b370b7bff7f3"
                 and value.get("case") == "shipping-sha256-word"
                 and value.get("request_pairs") == [list(x) for x in wire.INPUT_PAIRS]
                 and type(value.get("original_case_denominator")) is int and value["original_case_denominator"] == 36
                 and type(value.get("request_native_calls")) is int and value["request_native_calls"] == 4
                 and type(value.get("connection_seconds")) is int and value["connection_seconds"] == 25
                 and value.get("business_source_compiled_by_clang") is False
                 and value.get("actual_mapped_bytes_proved") is False,
                 "identity does not describe the frozen finite app")
    return value, pin


def read_previous(path, expected, expected_identity):
    raw, pin = read(path, 2 << 20)
    wire.require(pin["sha256"] == wire.digest(expected), "original disconnect report differs")
    report = wire.parse(raw, maximum=2 << 20)
    wire.require(report.get("schema") == PROFILE and report.get("phase") == "disconnect"
                 and report.get("status") == "disconnect-and-replay-observed"
                 and report.get("identity_sha256") == expected_identity
                 and report.get("complete") is True and type(report.get("native_request_count")) is int
                 and report["native_request_count"] == 9 and report.get("connection_count") == 19,
                 "original phase is incomplete/unknown or has another scope")
    parent = Path(path).parent
    files = report.get("files")
    wire.require(type(files) is list and 1 <= len(files) <= 200, "complete original observations required")
    seen, captured = set(), {}
    for row in files:
        wire.require(type(row) is dict and set(row) == {"path","bytes","sha256"} and type(row["path"]) is str,
                     "original observation pin shape differs")
        name = row["path"]
        wire.require(name not in seen and not name.startswith("/") and all(x not in ("",".","..") for x in name.split("/"))
                     and "\\" not in name, "unsafe original observation path")
        seen.add(name)
        body, body_pin = read(parent/name, 2 << 20)
        wire.require(type(row["bytes"]) is int and body_pin["bytes"] == row["bytes"]
                     and body_pin["sha256"] == row["sha256"], "complete original observation bytes differ")
        captured[name] = (body, body_pin)
    actual = set()
    for base, directories, leaves in os.walk(parent, followlinks=False):
        folder = Path(base)
        wire.require(not folder.is_symlink() and all(not (folder/n).is_symlink() for n in directories+leaves),
                     "original observation directory contains a symlink")
        actual.update(str((folder/n).relative_to(parent)) for n in leaves)
    wire.require(actual == seen | {Path(path).name}, "original phase file inventory changed")
    results = report.get("results")
    wire.require(type(results) is list and len(results) == 9, "all nine original terminal records required")
    expected_requests = [wire.make_request(expected_identity,report["namespace"],i) for i in range(9)]
    values = []
    for index, row in enumerate(results):
        wire.require(type(row) is dict and set(row) == {"request","result_path","result_sha256"}
                     and row["request"] == expected_requests[index] and row["result_path"] in seen,
                     "original request/result inventory differs")
        body, body_pin = captured[row["result_path"]]
        wire.require(body_pin["sha256"] == row["result_sha256"], "original terminal bytes differ")
        value = wire.result_bytes(body,row["request"])
        values.append((body,value))
    wire.nonce(report["process_instance"])
    # Reconstruct the entire 19-connection original exchange from raw files.
    layout = [(i,"accepted",False) for i in range(4)] + [(4,"accepted",True),(4,"replayed",False)]
    layout += [(i,"accepted",False) for i in range(5,9)] + [(i,"replayed",False) for i in range(9)]
    original_rows = report.get("connections")
    wire.require(type(original_rows) is list and len(original_rows) == 19, "complete original connection receipts required")
    expected_names = set()
    first_raw = {}
    for number,(index,state,dropped) in enumerate(layout):
        folder = "connection-" + str(number).zfill(2)
        mandatory = ["INTENT.json","SENT.frame","ACK.json","RECEIVED.stream","OBSERVATION.json"]
        if not dropped: mandatory.append("RESULT.json")
        names = {name:folder+"/"+name for name in mandatory}
        expected_names.update(names.values())
        wire.require(set(names.values()) <= seen, "an original connection raw file is missing")
        req = expected_requests[index]
        intent = wire.parse(captured[names["INTENT.json"]][0])
        original = wire.parse(captured[names["OBSERVATION.json"]][0])
        ack_raw = captured[names["ACK.json"]][0]
        ack = wire.ack_document(wire.parse(ack_raw),req)
        sent_raw = wire.unframe(captured[names["SENT.frame"]][0],maximum=wire.MAX_REQUEST_BYTES)
        envelope = wire.envelope_bytes(sent_raw,identity_sha256=expected_identity)
        start = wire.integer(intent.get("original_start_ns"),1,(1<<64)-1,"missing original connection start")
        deadline = wire.integer(intent.get("original_deadline_ns"),start,(1<<64)-1,"missing original connection deadline")
        work_end = wire.integer(original.get("work_completed_ns"),start,deadline,"original work exceeded its fixed interval")
        wire.integer(original.get("observer_end_ns"),work_end,(1<<64)-1,"missing original cleanup endpoint")
        wire.require(deadline-start == 25_000_000_000 and type(intent.get("number")) is int and intent["number"] == number
                     and intent.get("request") == req and intent.get("deliberate_disconnect_after_ack") is dropped
                     and intent.get("envelope_sha256") == sha256(sent_raw).hexdigest()
                     and envelope["request"] == req and original == original_rows[number]
                     and original.get("request") == req and original.get("original_start_ns") == start
                     and original.get("original_deadline_ns") == deadline and original.get("ack") == ack
                     and original.get("complete") is True and ack["state"] == state
                     and ack["process_instance"] == report["process_instance"], "original complete connection identity differs")
        wire.endpoint(intent.get("host"),intent.get("port"))
        receive = wire.frame(ack_raw)
        if dropped:
            wire.require(original.get("status") == "deliberate-disconnect-after-accepted", "original TCP drop not recorded")
        else:
            body = captured[names["RESULT.json"]][0]
            wire.result_bytes(body,req)
            receive += wire.frame(body)
            wire.require(original.get("status") == "complete-response-observed"
                         and original.get("result_path") == names["RESULT.json"]
                         and original.get("result_sha256") == sha256(body).hexdigest(), "original terminal receipt differs")
            if index not in first_raw: first_raw[index] = body
            wire.require(body == first_raw[index] == values[index][0], "original replay changed exact response bytes")
        wire.require(captured[names["RECEIVED.stream"]][0] == receive, "original TCP stream differs from its complete frames")
    wire.require(expected_names == seen, "unregistered original observation member")
    counter = list(wire.STARTUP_COUNTERS)
    for _,value in values:
        wire.require(value["counters_before"] == counter, "original cumulative workload has a gap/reset")
        counter = value["counters_after"]
    pin = {**pin,"files":{name:value[1] for name,value in sorted(captured.items())}}
    return report, pin, values


class Observation:
    def __init__(self, output, *, host, port, session, maximum_connections):
        wire.endpoint(host,port); wire.nonce(session)
        self.root = Path(output).absolute()
        self.root.mkdir(mode=0o700,parents=True,exist_ok=False)
        self.host,self.port,self.session = host,port,session
        self.maximum_connections = maximum_connections
        self.connections = []

    def exchange(self, request, *, disconnect_after_ack=False):
        wire.require(len(self.connections) < self.maximum_connections, "finite connection inventory exhausted")
        number = len(self.connections)
        folder = self.root / ("connection-" + str(number).zfill(2))
        folder.mkdir(mode=0o700)
        raw = wire.envelope(request,self.session)
        outgoing = wire.frame(raw,maximum=wire.MAX_REQUEST_BYTES)
        started = time.monotonic_ns(); deadline = started + wire.CONNECTION_SECONDS*1_000_000_000
        intent = {"number":number,"host":self.host,"port":self.port,"request":request,
                  "envelope_sha256":sha256(raw).hexdigest(),"original_start_ns":started,
                  "original_deadline_ns":deadline,"deliberate_disconnect_after_ack":disconnect_after_ack}
        store_json(folder/"INTENT.json",intent)
        save_once(folder/"SENT.frame",outgoing)
        received = bytearray(); response = None; ack = None
        result = {"number":number,"status":"unknown","complete":False,"request":request,
                  "original_start_ns":started,"original_deadline_ns":deadline}
        self.connections.append(result)
        connection = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        try:
            connection.setblocking(False)
            error = connection.connect_ex((self.host,self.port))
            wire.require(error in (0, __import__("errno").EINPROGRESS, __import__("errno").EWOULDBLOCK),
                         "original TCP connect failed")
            def wait(write=False):
                remaining = (deadline-time.monotonic_ns())/1_000_000_000
                wire.require(remaining > 0,"original connection deadline expired")
                reads,writes,_ = select.select([] if write else [connection],[connection] if write else [],[],remaining)
                wire.require(bool(writes if write else reads),"original connection deadline expired")
            wait(True)
            wire.require(connection.getsockopt(socket.SOL_SOCKET,socket.SO_ERROR) == 0,"original TCP connect did not complete")
            used = 0
            while used < len(outgoing):
                wire.require(time.monotonic_ns() < deadline,"original write deadline expired")
                try: amount = connection.send(outgoing[used:])
                except BlockingIOError: wait(True); continue
                wire.require(amount > 0,"TCP write did not advance")
                used += amount
            def exact(count):
                output = bytearray()
                while len(output) < count:
                    wire.require(time.monotonic_ns() < deadline,"original read deadline expired")
                    try: part = connection.recv(count-len(output))
                    except BlockingIOError: wait(); continue
                    wire.require(part,"TCP reply ended before complete frame")
                    output.extend(part); received.extend(part)
                return bytes(output)
            def frame():
                head = exact(4); size = struct.unpack(">I",head)[0]
                wire.require(0 < size <= wire.MAX_RESPONSE_BYTES,"TCP reply frame exceeds bound")
                return exact(size)
            ack_raw = frame()
            save_once(folder/"ACK.json",ack_raw)
            ack = wire.ack_document(wire.parse(ack_raw),request)
            result["ack"] = ack
            if disconnect_after_ack:
                wire.require(ack["state"] == "accepted" and ack["new_execution"] is True,
                             "deliberate disconnect requires a newly durable accepted request")
                # The peer has already committed this exact request. A TCP reset
                # exercises recovery; it is not cancellation or a new business key.
                connection.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack("ii",1,0))
                result.update(status="deliberate-disconnect-after-accepted",complete=True,work_completed_ns=time.monotonic_ns())
                wire.require(result["work_completed_ns"] <= deadline,"original deliberate-disconnect interval expired")
                return ack,None,None
            response_raw = frame()
            save_once(folder/"RESULT.json",response_raw)
            response = wire.result_bytes(response_raw,request)
            wire.require(ack["state"] in ("accepted","replayed"),"request outcome is unknown/refused/conflicting")
            # Require the peer's EOF; trailing frames are never silently dropped.
            wait()
            tail = connection.recv(1)
            if tail: received.extend(tail)
            wire.require(tail == b"","unexpected trailing TCP bytes")
            work_end = time.monotonic_ns()
            wire.require(work_end <= deadline,"original completed-response interval expired")
            result.update(status="complete-response-observed",complete=True,result_sha256=sha256(response_raw).hexdigest(),
                          result_path=str((folder/"RESULT.json").relative_to(self.root)),work_completed_ns=work_end)
            return ack,response_raw,response
        except BaseException as error:
            result.update(status="unknown",error=repr(error),traceback=traceback.format_exc())
            raise
        finally:
            connection.close()
            result["observer_end_ns"] = time.monotonic_ns()
            save_once(folder/"RECEIVED.stream",bytes(received))
            store_json(folder/"OBSERVATION.json",result)

    def inventory(self):
        rows = []
        for path in sorted(self.root.rglob("*")):
            if path.is_dir(): continue
            wire.require(not path.is_symlink(),"observation symlink appeared")
            raw,pin = read(path,2<<20)
            rows.append({"path":str(path.relative_to(self.root)),"bytes":len(raw),"sha256":pin["sha256"]})
        return rows


def run(args):
    value,pin = identity(args.identity,args.identity_sha256)
    wire.nonce(args.namespace); wire.nonce(args.session)
    previous, previous_pin, original_results = None,None,None
    if args.phase == "after-restart":
        wire.require(args.before_report is not None and args.before_report_sha256 is not None,
                     "restart observation requires complete pinned original phase")
        previous,previous_pin,original_results = read_previous(args.before_report,args.before_report_sha256,args.identity_sha256)
        wire.require(previous["namespace"] == args.namespace,"restart must keep all original request IDs")
    else:
        wire.require(args.before_report is None and args.before_report_sha256 is None,
                     "first phase cannot replace a previous report")
    observation = Observation(args.output,host=args.host,port=args.port,session=args.session,
                              maximum_connections=MAX_CONNECTIONS[args.phase])
    report = {"schema":PROFILE,"phase":args.phase,"status":"unknown","complete":False,
              "identity_sha256":args.identity_sha256,"identity":pin,"namespace":args.namespace,
              "before_report":previous_pin,"connections":observation.connections,
              "results":[],"native_request_count":0,"connection_count":0,
              "device_installation_verified":False,"os_restart_independently_verified":False,
              "actual_mapped_bytes_proved":False,"whole_backend_qualified":False,"whole_runtime_qualified":False}
    requests = [wire.make_request(args.identity_sha256,args.namespace,index) for index in range(9)]
    instances = set(); completed = []
    try:
        if args.phase == "disconnect":
            expected_before = list(wire.STARTUP_COUNTERS)
            for index,request in enumerate(requests):
                if index == 4:
                    ack,_,_ = observation.exchange(request,disconnect_after_ack=True)
                    instances.add(ack["process_instance"])
                    ack,raw,result = observation.exchange(request)
                    wire.require(ack["state"] == "replayed" and ack["new_execution"] is False,
                                 "original disconnected request was executed again or remained unknown")
                else:
                    ack,raw,result = observation.exchange(request)
                    wire.require(ack["state"] == "accepted" and ack["new_execution"] is True,
                                 "first phase namespace was already consumed")
                instances.add(ack["process_instance"])
                wire.require(len(instances) == 1,"app instance changed during initial finite workload")
                wire.require(result["counters_before"] == expected_before,
                             "unobserved HIA work or counter reset appeared between original requests")
                expected_before = result["counters_after"]
                completed.append((raw,result))
                report["results"].append({"request":request,"result_path":observation.connections[-1]["result_path"],
                                          "result_sha256":sha256(raw).hexdigest()})
                report["native_request_count"] += 1
            for request,(original_raw,_) in zip(requests,completed):
                ack,raw,_ = observation.exchange(request)
                instances.add(ack["process_instance"])
                wire.require(len(instances) == 1 and ack["state"] == "replayed"
                             and ack["new_execution"] is False and raw == original_raw,
                             "same-process replay changed original bytes or re-executed")
            report.update(status="disconnect-and-replay-observed",complete=True,
                          process_instance=next(iter(instances)),deliberate_tcp_disconnects=1,
                          original_request_bodies_unchanged=True,actual_result_bytes_unchanged=True)
        else:
            for request,(original_raw,_) in zip(requests,original_results):
                ack,raw,result = observation.exchange(request)
                instances.add(ack["process_instance"])
                wire.require(len(instances) == 1 and ack["process_instance"] != previous["process_instance"]
                             and ack["state"] == "replayed" and ack["new_execution"] is False
                             and raw == original_raw,"new app-instance replay did not preserve original response bytes")
                report["results"].append({"request":request,"result_path":observation.connections[-1]["result_path"],
                                          "result_sha256":sha256(raw).hexdigest()})
            report.update(status="same-bytes-after-new-app-instance-observed",complete=True,
                          process_instance=next(iter(instances)),original_process_instance=previous["process_instance"],
                          original_request_bodies_unchanged=True,actual_result_bytes_unchanged=True,
                          native_request_count=0)
        wire.require(len(observation.connections) == MAX_CONNECTIONS[args.phase],
                     "finite connection denominator differs")
        wire.require(read(args.identity)[1] == pin,"identity changed during observation")
        if previous is not None:
            reread,pin2,results2 = read_previous(args.before_report,args.before_report_sha256,args.identity_sha256)
            wire.require(reread == previous and pin2 == previous_pin and results2 == original_results,
                         "original phase changed during after-restart replay")
    except BaseException as error:
        report.update(status="unknown",complete=False,error=repr(error),traceback=traceback.format_exc())
        raise
    finally:
        report["connection_count"] = len(observation.connections)
        report["files"] = observation.inventory()
        store_json(observation.root/"REPORT.json",report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase",choices=("disconnect","after-restart"),required=True)
    parser.add_argument("--host",required=True)
    parser.add_argument("--port",type=int,required=True)
    parser.add_argument("--session",required=True)
    parser.add_argument("--namespace",required=True)
    parser.add_argument("--identity",required=True)
    parser.add_argument("--identity-sha256",required=True)
    parser.add_argument("--before-report")
    parser.add_argument("--before-report-sha256")
    parser.add_argument("--output",required=True)
    args = parser.parse_args(argv)
    result = run(args)
    print(json.dumps({"status":result["status"],"connections":result["connection_count"],
                      "device_installation_verified":False,"os_restart_independently_verified":False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
