"""Finite source/reader controls; never dispatch ADB, TCP or native code."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import hmac
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
import types
import unittest
from unittest import mock
import zipfile

SOURCE = Path(__file__).resolve().parents[1]
TARGET = Path(os.environ.get("HIA_LISTENER_READER_UNDER_TEST", str(SOURCE / "tools/qualify_hia_android_listener_recovery.py")))
def load(path, name):
    result = types.ModuleType(name); result.__file__ = str(path); sys.modules[name] = result
    exec(compile(path.read_bytes(), str(path), "exec"), result.__dict__)
    return result
m = load(TARGET, "_listener_device_control")
recovery = load(SOURCE / "tools/hia_android_listener_recovery.py", "_listener_recovery_control")
old = load(SOURCE / "tools/qualify_hia_android_aarch64_device.py", "_listener_original_owner_control")
lan = load(SOURCE / "tools/hia_android_lan_client.py", "_listener_lan_control")
ARCHIVE = Path(os.environ.get("HIA_LISTENER_BUILD_ARCHIVE", "/tmp/hia-android-listener-readback-7d8c-b1359-v1/original-builds.zip"))

def ready():
    return {"operation":"status", "status":"READY", "bundle_sha256":recovery.AUTHORITY[1],
            "version":9, "generation":1, "completed_requests":9}

class Clock:
    def __init__(self, now=1_000_000_000): self.now = now
    def read(self): return self.now
    def sleep(self, amount): self.now += max(1, int(amount * 1e9))

class ActivityGate:
    """Synthetic delivery only. No process/client/server capability."""
    def __init__(self, clock, records, data):
        self.deadline = clock.now + 600_000_000_000; self.clock = clock
        self.records = list(records); self.data = data; self.calls = []; self.activities = []
    def activity(self, operation, extra=()): self.activities.append((operation, tuple(extra)))
    def adb(self, label, argv, *, seconds=15, **kwargs):
        self.calls.append((label, tuple(argv), seconds)); self.clock.now += 1_000_000
        if label == "latest-physical":
            value = self.records.pop(0) if len(self.records) > 1 else self.records[0]
            return value, b"", {}
        if label == "read-fresh-latest": return self.data, b"", {}
        raise AssertionError("unregistered synthetic read: " + label)

def session():
    return {"session":"1"*32,"key_hex":"2"*64,"bundle_sha256":recovery.AUTHORITY[1],
            "boot_count":7,"started_elapsed_ns":100,"deadline_elapsed_ns":600_000_000_100}

def origin(s=None, *, pid=123, count=3, sequence=2):
    s = session() if s is None else s
    return {"schema":"hepta.hia.android-listener-origin.v2","instance":"3"*32,
      "session_sha256":sha256(s["session"].encode("ascii")).hexdigest(),
      "key_sha256":sha256(bytes.fromhex(s["key_hex"])).hexdigest(),
      "bundle_sha256":s["bundle_sha256"],"listener_observer_sha256":"4"*64,
      "process_id":pid,"boot_count":s["boot_count"],"session_started_elapsed_ns":s["started_elapsed_ns"],
      "session_deadline_elapsed_ns":s["deadline_elapsed_ns"],"session_limit_ns":600_000_000_000,
      "connection_limit_ns":8_000_000_000,"max_connections":96,"origin_elapsed_ns":101,
      "initial_connections":count,"initial_last_accepted_sequence":sequence,
      "terminal":False,"delivery_qualified":False}

def terminal_records():
    o = origin(); common = {k:v for k,v in o.items() if k not in
        {"schema","origin_elapsed_ns","initial_connections","initial_last_accepted_sequence","terminal","delivery_qualified"}}
    stop = dict(common, schema="hepta.hia.android-listener-stop.v2",reason="lan_stop",
                requested_elapsed_ns=200,terminal=False,delivery_qualified=False)
    t = dict(common,schema="hepta.hia.android-listener-terminal.v2",reason="lan_stop",observed_cause="listener_exception",
             stage="accept",exception_class="java.net.SocketException",exception_message_sha256="5"*64,
             origin_elapsed_ns=101,loop_started_elapsed_ns=102,stop_requested_elapsed_ns=200,ended_elapsed_ns=201,
             last_accepted_sequence=23,connections=24,accepted_sequence_semantics="persisted_before_transport_accepted_reply",
             final_config_verified=True,listener_socket_closed=True,active_socket_closed=True,
             earlier_record_publication_failed=False,terminal=True,thread_return_claimed=False,
             process_exit_claimed=False,delivery_qualified=False)
    return o, stop, t

class TerminalGate:
    def __init__(self, clock, records, *, absent=False):
        self.deadline = clock.now + 600_000_000_000; self.clock = clock
        self.records = records; self.absent = absent; self.calls = []
    def file(self, name, *, missing=False):
        self.calls.append((name, None)); self.clock.now += 1_000_000
        return None if self.absent and name.endswith("-terminal.json") else self.records[name]
    def adb(self, label, argv, *, seconds=15, allowed=(0,), **kwargs):
        self.calls.append((label,seconds)); self.clock.now += 1_000_000
        name = argv[-1].removeprefix("files/")
        if self.absent and name.endswith("-terminal.json"): return b"",b"cat: No such file or directory\n",{"returncode":1}
        return self.records[name],b"",{"returncode":0}

class ReaderControls(unittest.TestCase):
    def test_exact_integer_rejects_boolean_float_and_range(self):
        for value in (True, False, 1.0, "1", None, -1):
            with self.subTest(value=value), self.assertRaises(ValueError): m.integer(value)

    def test_json_rejects_duplicates_and_nonfinite(self):
        for raw in (b'{"a":1,"a":2}', b'{"n":NaN}', b'{"n":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): m.document(raw)

    def test_ready_accepts_only_exact_old_authority(self):
        self.assertIsNone(m.ready(ready()))
        value=ready();value["pending"]=None;self.assertIsNone(m.ready(value))

    def test_ready_rejects_wrong_or_missing_authority(self):
        for update in ({"bundle_sha256":"0"*64},{"extra":"unregistered"}):
            value=ready();value.update(update)
            with self.subTest(update=update),self.assertRaises(ValueError):m.ready(value)
        value=ready();del value["bundle_sha256"]
        with self.assertRaises(ValueError):m.ready(value)

    def test_ready_rejects_pending_unknown_or_coerced_counts(self):
        for key,value in (("pending",{}),("generation",True),("version",9.0),("completed_requests",8),("status","UNKNOWN")):
            row=ready();row[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.ready(row)

    def test_fresh_activity_delivery_requires_new_physical_file(self):
        c=Clock();g=ActivityGate(c,[b"1:2:3:4:5\n",b"1:6:3:4:6\n"],m.canonical(ready()))
        with mock.patch.object(m.time,"monotonic_ns",c.read),mock.patch.object(m.time,"sleep",c.sleep):
            row,raw=m.activity_result(g,old,"status","READY")
        self.assertEqual(row,ready());self.assertEqual(g.activities,[("status",())])
        self.assertTrue(all(x[2]<=15 for x in g.calls));self.assertEqual(raw,m.canonical(ready()))

    def test_stale_ready_never_becomes_this_activity_delivery(self):
        c=Clock();g=ActivityGate(c,[b"1:2:3:4:5\n"],m.canonical(ready()))
        with mock.patch.object(m.time,"monotonic_ns",c.read),mock.patch.object(m.time,"sleep",c.sleep),self.assertRaises(old.UnknownOutcome):
            m.activity_result(g,old,"status","READY")
        self.assertEqual(g.activities,[("status",())]);self.assertFalse(any(x[0]=="read-fresh-latest" for x in g.calls))
        self.assertLessEqual(c.now,16_002_000_000)

    def test_latest_changes_during_read_preserves_unknown(self):
        c=Clock();g=ActivityGate(c,[b"1:2:3:4:5\n",b"1:6:3:4:6\n",b"1:7:3:4:7\n"],m.canonical(ready()))
        with mock.patch.object(m.time,"monotonic_ns",c.read),self.assertRaises(old.UnknownOutcome):m.activity_result(g,old,"status","READY")
        self.assertEqual(len(g.activities),1)

    def test_activity_failure_is_not_reissued(self):
        c=Clock();g=ActivityGate(c,[b"1:2:3:4:5\n",b"1:6:3:4:6\n"],m.canonical({"operation":"status","status":"FAIL"}))
        with mock.patch.object(m.time,"monotonic_ns",c.read),self.assertRaises(old.UnknownOutcome):m.activity_result(g,old,"status","READY")
        self.assertEqual(len(g.activities),1)

    def test_activity_observation_clips_original_whole_deadline(self):
        c=Clock();g=ActivityGate(c,[b"1:2:3:4:5\n"],m.canonical(ready()));g.deadline=c.now+100_000_000
        with mock.patch.object(m.time,"monotonic_ns",c.read),mock.patch.object(m.time,"sleep",c.sleep),self.assertRaises(old.UnknownOutcome):
            m.activity_result(g,old,"status","READY")
        self.assertLessEqual(c.now,g.deadline+1_000_000)
        self.assertTrue(all(x[2]<=0.1 for x in g.calls[1:]))

    def test_actual_build_archive_all_160_files_and_20_commands(self):
        b=m.build_inputs(ARCHIVE.read_bytes(),recovery)
        self.assertEqual(m.pin(b["apk"]),{"bytes":62144,"sha256":"6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca"})
        self.assertEqual(len(b["binding"]["original_commands"]),20)
        self.assertEqual([r["source"] for r in b["binding"]["original_commands"]].count("failed-5544"),7)
        self.assertEqual(b["binding"]["old_sequence_24"],"UNKNOWN")
        self.assertEqual(b["elf"],(ARCHIVE.parent/"libhia_sha_v9.so").read_bytes())

    def test_build_archive_rejects_changed_byte_or_incomplete_archive(self):
        raw=ARCHIVE.read_bytes()
        for data in (raw[:-1],raw[:10]+bytes([raw[10]^1])+raw[11:]):
            with self.assertRaises(ValueError):m.build_inputs(data,recovery)

    def test_zip_rejects_duplicate_traversal_and_directory(self):
        for names in (("../member",),("/member",),("dir/",),("x","x")):
            output=BytesIO()
            with zipfile.ZipFile(output,"w") as z:
                for name in names:z.writestr(name,b"neutral")
            with self.subTest(names=names),self.assertRaises(ValueError):m.zip_members(output.getvalue(),4096,8)

    def test_fixed_24_connections_only_original_nine_ids(self):
        declaration=recovery.recovery_inventory((SOURCE/m.SOURCE_PATHS[7]).read_bytes())
        result=m.fixed_commands(declaration);rows=declaration["requests"]
        self.assertEqual(len(result),24);self.assertEqual(result[0],result[3]);self.assertEqual(result[0],["status"])
        self.assertEqual(result[1],["run",rows[0]["request_id"],"0","0"])
        for command in result:
            self.assertIn(command[0],("status","receipt","run"))
            if len(command)>1:self.assertIn(command[1],{r["request_id"] for r in rows})
        for i,row in enumerate(rows):
            self.assertEqual(result[4+2*i],["run",row["request_id"],str(row["byte"]),str(row["size"])])
            self.assertEqual(result[5+2*i],["receipt",row["request_id"]])
        self.assertEqual(result[22],["run",rows[1]["request_id"],"1","1"])
        self.assertEqual(result[23],["receipt",rows[1]["request_id"]])

    def test_origin_exact_current_session_clock_and_restart_counters(self):
        self.assertEqual(m.origin_record(m.canonical(origin()),session(),{"sha256":"4"*64},123,3,2),origin())

    def test_origin_rejects_wrong_machine_instance_and_clock(self):
        for key,value in (("process_id",124),("process_id",True),("boot_count",8),("key_sha256","0"*64),
                          ("session_sha256","0"*64),("listener_observer_sha256","0"*64),
                          ("session_deadline_elapsed_ns",600_000_000_101),("initial_connections",4),
                          ("initial_last_accepted_sequence",3),("terminal",True),("delivery_qualified",True)):
            row=origin();row[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.origin_record(m.canonical(row),session(),{"sha256":"4"*64},123,3,2)

    def test_origin_rejects_unregistered_fields_and_resumed_new_deadline(self):
        row=origin();row["new"]=0
        with self.assertRaises(ValueError):m.origin_record(m.canonical(row),session(),{"sha256":"4"*64},123,3,2)
        s=session();s["deadline_elapsed_ns"]+=1;row=origin(s)
        with self.assertRaises(ValueError):m.origin_record(m.canonical(row),s,{"sha256":"4"*64},123,3,2)

    def test_origin_filename_must_bind_same_instance(self):
        s=session();row=origin();name="lan-listener-"+"9"*32+"-origin.json"
        g=types.SimpleNamespace(file=lambda n:m.canonical(row))
        with mock.patch.object(m,"record_names",return_value={name}),self.assertRaises(ValueError):
            m.new_origin(g,set(),s,{"sha256":"4"*64},123,3,2)

    def test_multiple_new_origins_are_not_selected_arbitrarily(self):
        names={"lan-listener-"+x*32+"-origin.json" for x in ("3","4")}
        with mock.patch.object(m,"record_names",return_value=names),self.assertRaises(ValueError):
            m.new_origin(None,set(),session(),{"sha256":"4"*64},123,3,2)

    def test_response_frame_hmac_and_same_request_binding(self):
        s=session();payload=m.canonical({"schema":"hepta.hia.android-lan-response.v1","phase":"TRANSPORT_ACCEPTED",
                                        "session":s["session"],"sequence":1,"request_sha256":"5"*64})
        header=struct.pack("!8sI",b"HIADLAR1",len(payload))
        frame=header+payload+hmac.digest(bytes.fromhex(s["key_hex"]),b"hepta.hia.android-lan.response.v1\0"+header+payload,"sha256")
        self.assertEqual(m.decode_reply(frame,s,1,"5"*64)["phase"],"TRANSPORT_ACCEPTED")
        for raw,seq,digest in ((frame[:-1],1,"5"*64),(frame+b"x",1,"5"*64),(frame[:-1]+bytes([frame[-1]^1]),1,"5"*64),
                                (frame,2,"5"*64),(frame,1,"6"*64)):
            with self.assertRaises(ValueError):m.decode_reply(raw,s,seq,digest)

    def test_terminal_current_origin_stop_and_sockets(self):
        o,s,t=terminal_records();base="lan-listener-"+o["instance"]
        records={base+"-"+kind+".json":m.canonical(row) for kind,row in (("origin",o),("stop",s),("terminal",t))}
        c=Clock();g=TerminalGate(c,records)
        with mock.patch.object(m.time,"monotonic_ns",c.read):result=m.stopped_record(g,old,recovery,o,records[base+"-origin.json"])
        self.assertEqual(result["reported_terminal"],t)
        self.assertFalse(result["reported_terminal"]["thread_return_claimed"])

    def test_terminal_incomplete_records_cannot_be_qualified(self):
        for key,value in (("active_socket_closed",False),("listener_socket_closed",False),("final_config_verified",False),
                          ("connections",23),("last_accepted_sequence",22),("process_id",124),
                          ("earlier_record_publication_failed",True),("ended_elapsed_ns",600_000_000_101)):
            o,s,t=terminal_records();t[key]=value;base="lan-listener-"+o["instance"]
            records={base+"-"+kind+".json":m.canonical(row) for kind,row in (("origin",o),("stop",s),("terminal",t))}
            c=Clock();g=TerminalGate(c,records)
            with self.subTest(key=key),mock.patch.object(m.time,"monotonic_ns",c.read),self.assertRaises(ValueError):
                m.stopped_record(g,old,recovery,o,records[base+"-origin.json"])

    def test_absent_terminal_does_not_reissue_stop_and_clips_deadline(self):
        o,_,_=terminal_records();c=Clock();g=TerminalGate(c,{},absent=True);g.deadline=c.now+100_000_000
        with mock.patch.object(m.time,"monotonic_ns",c.read),mock.patch.object(m.time,"sleep",c.sleep),self.assertRaises(old.UnknownOutcome):
            m.stopped_record(g,old,recovery,o,m.canonical(o))
        self.assertLessEqual(c.now,g.deadline+1_000_000)
        self.assertTrue(all(v is not None and 0<v<=0.1 for _,v in g.calls))

    def test_full_file_reader_refuses_symlink_hardlink_and_nonregular(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/"data";p.write_bytes(b"neutral")
            raw,row=m.read_file(p,32);self.assertEqual(raw,b"neutral");self.assertEqual(row["physical"],m.stamp(p.lstat()))
            link=root/"link";link.symlink_to(p)
            with self.assertRaises(OSError):m.read_file(link,32)
            alias=root/"alias";os.link(p,alias)
            with self.assertRaises(ValueError):m.read_file(p,32)
            with self.assertRaises(ValueError):m.read_file(root,32)

    def test_full_file_reader_detects_path_replacement_during_fd_read(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"data";p.write_bytes(b"neutral");real=m.os.read;changed=False
            def reading(fd,count):
                nonlocal changed
                raw=real(fd,count)
                if not changed:
                    p.rename(p.with_name("moved"));p.write_bytes(b"neutral");changed=True
                return raw
            with mock.patch.object(m.os,"read",side_effect=reading),self.assertRaises(ValueError):m.read_file(p,32)

class HistoricalControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        originals=self.root/"originals";originals.mkdir();p=originals/"receipt.json";p.write_bytes(b"original bytes\n")
        raw,pin=m.read_file(p,1024)
        self.prefix=types.SimpleNamespace(META={"original":{"original_path":str(p),"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":pin["physical"]}},
            DATA={"original":raw},DIRS={str(originals):{"physical":m.stamp(originals.lstat()),"names":[p.name]}},END=55)
        def original_read(path):
            m.need(m.time.monotonic_ns()<self.prefix.END,"original read-only bound")
            b,r=m.read_file(path,1024);return b,r["physical"]
        self.prefix.read=original_read
        self.inventory=self.root/"PRIVATE-INVENTORY.json";self.inventory.write_bytes(b"{}\n")
        device=self.root/"device.json";device.write_bytes(b"[]\n")
        self.history={"prefix":self.prefix,"original_inventory_raw":self.inventory.read_bytes(),
          "original_inventory_pin":m.read_file(self.inventory,1024)[1],"device_inventory_path":device,
          "device_inventory_raw":device.read_bytes(),"device_inventory_pin":m.read_file(device,1024)[1]}

    def test_late_terminal_observation_uses_current_remaining_not_initial_55(self):
        with mock.patch.object(m,"ORIGINAL_INVENTORY_PATH",self.inventory),mock.patch.object(m.time,"monotonic_ns",return_value=100):
            result=m.check_history(self.history,600)
        self.assertEqual(self.prefix.END,55)
        self.assertEqual(result["original_gate_deadline_ns"],600)
        self.assertEqual(result["deadline_ns"],600)
        self.assertEqual(result["files"],3)
        self.assertFalse(result["business_dispatched"])

    def test_terminal_history_never_renews_an_expired_gate(self):
        with mock.patch.object(m,"ORIGINAL_INVENTORY_PATH",self.inventory),mock.patch.object(m.time,"monotonic_ns",return_value=600),self.assertRaises(ValueError):
            m.check_history(self.history,600)

    def test_terminal_history_byte_inode_mode_and_directory_change_refused(self):
        p=Path(self.prefix.META["original"]["original_path"])
        for mutation in (lambda:p.write_bytes(b"changed bytes\n"),lambda:p.chmod(0o400),lambda:(p.rename(p.with_name("old")),p.write_bytes(b"original bytes\n"))):
            with self.subTest(mutation=mutation):
                mutation()
                with mock.patch.object(m,"ORIGINAL_INVENTORY_PATH",self.inventory),mock.patch.object(m.time,"monotonic_ns",return_value=10),self.assertRaises(ValueError):m.check_history(self.history,600)

    def test_terminal_history_rechecks_deadline_after_reads(self):
        clock=Clock(10);actual=m.read_file
        def slow(path,limit):
            result=actual(path,limit);clock.now=601;return result
        with mock.patch.object(m,"ORIGINAL_INVENTORY_PATH",self.inventory),mock.patch.object(m.time,"monotonic_ns",clock.read),mock.patch.object(m,"read_file",side_effect=slow),self.assertRaises(ValueError):
            m.check_history(self.history,600)

    def test_terminal_history_sidecar_swap_refused(self):
        self.inventory.rename(self.inventory.with_name("old-inventory"));self.inventory.write_bytes(b"{}\n")
        with mock.patch.object(m,"ORIGINAL_INVENTORY_PATH",self.inventory),mock.patch.object(m.time,"monotonic_ns",return_value=10),self.assertRaises(ValueError):
            m.check_history(self.history,600)

def neutral_events():
    exchanges=[];events=[]
    for i in range(24):
        request={"bytes":100+i,"sha256":sha256(str(i).encode()).hexdigest()}
        status="FAIL" if i==22 else "REPLAYED"
        q={"request":request,"actual_local":["192.0.2.1",1000+i],"actual_peer":["192.0.2.2",9000],
           "stream_eof_observed":True,"response":{"result":{"status":status}}}
        event={"sequence":i,"authenticated":True,"request_sha256":request["sha256"],"request_bytes":request["bytes"],
               "connection_limit_ns":8_000_000_000,"within_connection_deadline":True,"elapsed_ns":100,
               "started_elapsed_ns":1000+i,"response_delivery_claimed":False,
               "peer_address":"192.0.2.1","peer_port":1000+i,"local_address":"192.0.2.2","local_port":9000,
               "accepted_bytes_written":200,"final_bytes_written":300,"result_status":status}
        if i==1:q.update(business_outcome="UNKNOWN",final_response_bytes_read=0,stream_eof_observed=False)
        exchanges.append(q);events.append(event)
    return events,exchanges

class EventControls(unittest.TestCase):
    def test_full_neutral_24_event_relation(self):
        events,q=neutral_events();r=m.validate_events(m.canonical(events),q)
        self.assertEqual(r["connections"],24);self.assertEqual(r["conflict_sequence"],22)

    def test_missing_event_or_exchange_is_not_completed_gate(self):
        events,q=neutral_events()
        for e,x in ((events[:-1],q),(events,q[:-1]),(events+events[:1],q)):
            with self.assertRaises(ValueError):m.validate_events(m.canonical(e),x)

    def test_wrong_endpoint_sequence_request_or_budget_refused(self):
        for key,value in (("sequence",True),("sequence",5),("request_sha256","0"*64),("authenticated",1),
                          ("peer_port",99),("local_address","192.0.2.3"),("elapsed_ns",8_000_000_001),
                          ("connection_limit_ns",9_000_000_000),("within_connection_deadline",False),
                          ("response_delivery_claimed",True),("accepted_bytes_written",0)):
            events,q=neutral_events();events[0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.validate_events(m.canonical(events),q)

    def test_rst_cannot_hide_new_native_execution(self):
        events,q=neutral_events();events[1]["result_status"]="EXECUTED"
        with self.assertRaises(ValueError):m.validate_events(m.canonical(events),q)

    def test_unread_or_unknown_delivery_is_not_conflict(self):
        events,q=neutral_events();q[22]["stream_eof_observed"]=False
        with self.assertRaises(ValueError):m.validate_events(m.canonical(events),q)

    def test_unexpected_server_error_is_not_closed_replay(self):
        events,q=neutral_events();events[2]["error"]="unknown"
        with self.assertRaises(ValueError):m.validate_events(m.canonical(events),q)

class SourceControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"source";self.root.mkdir();files={}
        for name in m.SOURCE_PATHS:
            raw=(SOURCE/name).read_bytes();path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw);path.chmod(0o644);files[name]={**m.pin(raw),"git_blob":m.git(raw),"mode":0o644}
        self.manifest={"schema":"hepta.hia.android-listener-recovery-device-source.v1","apk_product_source":m.PRODUCT,
                       "original_device_observer":"9ff5abc56614b7b12e81bf90bcd05a7806463a7e",
                       "build_archive":dict(zip(("bytes","sha256"),m.BUILD_ARCHIVE)),"files":files}
        self.path=self.root/"DEVICE_SOURCE_PINS.json";self.publish()
    def publish(self):
        self.raw=m.canonical(self.manifest);self.path.write_bytes(self.raw);self.digest=sha256(self.raw).hexdigest()
    def read(self): return m.source_inputs(self.root,self.path,self.digest)

    def test_complete_selected_sources_and_original_helper_bytes(self):
        binding,texts=self.read();self.assertEqual(set(texts),set(m.SOURCE_PATHS))
        for name,blob in m.ORIGINAL_HELPERS.items():self.assertEqual(m.git(texts[name]),blob)
        self.assertEqual(binding,self.read()[0])

    def test_source_byte_or_mode_change_refused(self):
        path=self.root/m.SOURCE_PATHS[0];raw=path.read_bytes();path.write_bytes(raw+b"\n")
        with self.assertRaises(ValueError):self.read()
        path.write_bytes(raw);path.chmod(0o600)
        with self.assertRaises(ValueError):self.read()

    def test_manifest_cannot_replace_original_owner_even_with_updated_hash(self):
        name=m.SOURCE_PATHS[3];path=self.root/name;raw=path.read_bytes()+b"\n";path.write_bytes(raw)
        self.manifest["files"][name]={**m.pin(raw),"git_blob":m.git(raw),"mode":0o644};self.publish()
        with self.assertRaises(ValueError):self.read()

    def test_source_directory_symlink_refused(self):
        tools=self.root/"tools";tools.rename(self.root/"original-tools");tools.symlink_to(self.root/"original-tools",target_is_directory=True)
        with self.assertRaises(ValueError):self.read()

    def test_manifest_missing_extra_or_boolean_pin_refused(self):
        initial=deepcopy(self.manifest)
        for kind in ("missing","extra","bool"):
            self.manifest=deepcopy(initial)
            if kind=="missing":del self.manifest["files"][m.SOURCE_PATHS[0]]
            elif kind=="extra":self.manifest["files"]["extra.py"]={}
            else:self.manifest["files"][m.SOURCE_PATHS[0]]["bytes"]=True
            self.publish()
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.read()

    def test_new_product_or_build_archive_metadata_refused(self):
        for key,value in (("apk_product_source","0"*40),("build_archive",{"bytes":1,"sha256":"0"*64})):
            initial=deepcopy(self.manifest);self.manifest[key]=value;self.publish()
            with self.subTest(key=key),self.assertRaises(ValueError):self.read()
            self.manifest=initial

    def test_loaded_original_owner_retains_600_3_and_nproc_zero(self):
        _,texts=self.read();bridge,client,reader=old.load_helpers(texts)
        self.assertEqual(old.WORK_NS,600_000_000_000);self.assertEqual(old.CLEANUP_NS,3_000_000_000)
        calls=[]
        with mock.patch.object(old.resource,"setrlimit",side_effect=lambda name,value:calls.append((name,value))):old.client_limits()
        self.assertIn((old.resource.RLIMIT_NPROC,(0,0)),calls)
        self.assertIn((old.resource.RLIMIT_CPU,(10,10)),calls)
        self.assertEqual(client.request_frame(session(),b"x"),lan.request_frame(session(),b"x"))

class ExchangeFileControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.session=session();self.declaration=recovery.recovery_inventory((SOURCE/m.SOURCE_PATHS[7]).read_bytes())
        self.commands=m.fixed_commands(self.declaration);self.rows=[]
        for i,command in enumerate(self.commands):
            folder=self.root/"lan"/(str(i).zfill(3)+"-"+command[0]);folder.mkdir(parents=True)
            payload=lan.request_payload(self.session,i,command);frame=lan.request_frame(self.session,payload)
            base={"schema":"hepta.hia.android-lan-response.v1","session":self.session["session"],"sequence":i,
                  "request_sha256":sha256(payload).hexdigest()}
            accept=dict(base,phase="TRANSPORT_ACCEPTED");a=self.frame(accept)
            (folder/"request.frame").write_bytes(frame);(folder/"accepted.frame").write_bytes(a)
            q={"sequence":i,"command":command,"session":self.session["session"],"client_connection_limit_seconds":10,
               "request":m.pin(payload),"request_frame":m.pin(frame),"accepted":accept}
            if i==1:
                stream=a;q.update(status="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT",business_outcome="UNKNOWN",final_response_bytes_read=0)
            else:
                response=dict(base,phase="RESULT",result={"status":"FAIL" if i==22 else "REPLAYED"})
                f=self.frame(response);(folder/"result.frame").write_bytes(f);stream=a+f
                q.update(response=response,stream_eof_observed=True)
            (folder/"response-stream.bin").write_bytes(stream);q["received_stream"]=m.pin(stream)
            raw=m.canonical(q);(folder/"report.json").write_bytes(raw)
            self.rows.append({"sequence":i,"command":command,"path":str(folder),"report":m.pin(raw)})
        self.gate=types.SimpleNamespace(output=self.root,report={"lan_exchanges":self.rows})
    def frame(self,row):
        raw=m.canonical(row);header=struct.pack("!8sI",b"HIADLAR1",len(raw))
        return header+raw+hmac.digest(bytes.fromhex(self.session["key_hex"]),b"hepta.hia.android-lan.response.v1\0"+header+raw,"sha256")
    def read(self):return m.read_exchanges(self.gate,lan,self.session,self.commands)

    def test_complete_24_neutral_authenticated_frame_files(self):
        self.assertEqual(len(self.read()),24)

    def test_response_stream_changed_after_report_refused(self):
        path=self.root/"lan/000-status/response-stream.bin";path.write_bytes(path.read_bytes()+b"x")
        with self.assertRaises(ValueError):self.read()

    def test_result_frame_cannot_be_added_to_discarded_delivery(self):
        (self.root/"lan/001-run/result.frame").write_bytes(b"unobserved")
        with self.assertRaises(ValueError):self.read()

    def test_original_key_sequence_and_request_body_cannot_be_substituted(self):
        self.session["key_hex"]="8"*64
        with self.assertRaises(ValueError):self.read()

    def test_report_physical_replacement_requires_original_pin(self):
        path=self.root/"lan/023-receipt/report.json";row=m.document(path.read_bytes());row["client_connection_limit_seconds"]=11
        raw=m.canonical(row);path.write_bytes(raw);self.rows[-1]["report"]=m.pin(raw)
        with self.assertRaises(ValueError):self.read()

if __name__ == "__main__": unittest.main(verbosity=2)
