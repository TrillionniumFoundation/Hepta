"""Finite source/record controls only. No ADB, target ELF, model or sockets."""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools import hia_android_listener_recovery as subject
from tools import build_hia_android_listener_recovery as builder
from tools import build_hia_android_aarch64_app as original_builder

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"tests/fixtures/hia_android_aarch64/original-builds-a0fc.zip"
RECOVERY=ROOT/"examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json"
HELPER=ROOT/"examples/hia_android_aarch64/listener_v2/HiaListenerState.java"

def records(reason="deadline_expired"):
    base={"instance":"a"*32,"session_sha256":"b"*64,"key_sha256":"c"*64,
          "bundle_sha256":subject.AUTHORITY[1],"listener_observer_sha256":"d"*64,
          "process_id":123,"boot_count":4,"session_started_elapsed_ns":100,
          "session_deadline_elapsed_ns":100+subject.SESSION_NS,
          "session_limit_ns":subject.SESSION_NS,"connection_limit_ns":subject.CONNECTION_NS,
          "max_connections":96}
    origin={**base,"schema":"hepta.hia.android-listener-origin.v2","origin_elapsed_ns":200,
            "initial_connections":24,"initial_last_accepted_sequence":23,"terminal":False,
            "delivery_qualified":False}
    end={**base,"schema":"hepta.hia.android-listener-terminal.v2","reason":reason,
         "observed_cause":"deadline_expired","stage":"check_session","exception_class":"",
         "exception_message_sha256":None,"origin_elapsed_ns":200,"loop_started_elapsed_ns":201,
         "stop_requested_elapsed_ns":-1,"ended_elapsed_ns":100+subject.SESSION_NS,
         "last_accepted_sequence":23,"connections":24,
         "accepted_sequence_semantics":"persisted_before_transport_accepted_reply",
         "final_config_verified":True,"listener_socket_closed":True,"active_socket_closed":True,
         "earlier_record_publication_failed":False,"terminal":True,"thread_return_claimed":False,
         "process_exit_claimed":False,"delivery_qualified":False}
    return origin,end

def parse(origin,end,stop=None):
    return subject.read_listener_terminal(subject.canonical(origin),subject.canonical(end),
                                          subject.canonical(stop) if stop is not None else None)

class WholeOriginalControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=FIXTURE.read_bytes()
        cls.original,cls.binding=subject.original_build(cls.archive)
        cls.recovery=RECOVERY.read_bytes()
        cls.java=subject.java_source(cls.original["MainActivity.java"],cls.recovery)
    def test_actual_original_archive_full_members(self):
        self.assertEqual(self.binding["apk"],{"bytes":53801,"sha256":subject.ORIGINAL_APK[1]})
        self.assertEqual(self.binding["elf"],{"bytes":67992,"sha256":subject.ORIGINAL_ELF[1]})
        self.assertFalse(self.binding["current_source_claimed"])
        self.assertFalse(self.binding["new_target_execution"])
    def test_archive_one_byte_change_refused(self):
        raw=self.archive[:-1]+bytes([self.archive[-1]^1])
        with self.assertRaises(ValueError):subject.original_build(raw)
    def test_old_java_full_inverse(self):
        changes=[(a.encode(),b.encode(),1) for a,b in subject.JAVA_CHANGES]
        self.assertEqual(subject.inverse(self.java,self.original["MainActivity.java"],changes),
                         self.original["MainActivity.java"])
    def test_changed_parent_java_refused(self):
        raw=self.original["MainActivity.java"].replace(b"LAN_MAX_CONNECTIONS = 96",b"LAN_MAX_CONNECTIONS = 97")
        with self.assertRaises(ValueError):subject.java_source(raw,self.recovery)
    def test_native_verifier_and_actual_native_body_unchanged(self):
        old=self.original["MainActivity.java"]
        for start,end in [
            (b"    private static String verifyNativeRecords(",b"    private static boolean sameJson("),
            (b"    private void recoverCommittedReceipt(",b"    private int bootCount("),
        ]:
            body=old[old.index(start):old.index(end)]
            self.assertIn(body,self.java)
        start=b'        require(!state.has("pending"),"PENDING_EXECUTION_OUTCOME_UNKNOWN");'
        self.assertEqual(self.java[self.java.index(start):],old[old.index(start):])
    def test_recovery_is_before_native_and_cannot_initialize_state(self):
        guard=b'        require(requests.has(id),"recovery candidate never reexecutes a missing original ID");'
        self.assertLess(self.java.index(guard),self.java.index(b"new ProcessBuilder("))
        self.assertIn(b"recovery candidate requires the original committed state",self.java)
        self.assertNotIn(b'recoverCommittedReceipt(state,manifest,bundleHash);',self.java)
        self.assertIn(b'recoveryState(state,bundleHash);',self.java)
    def test_original_numeric_limits_all_retained(self):
        for line in (b"private static final int LAN_MAX_CONNECTIONS = 96;",
                     b"private static final long LAN_SESSION_NS = 600000000000L;",
                     b"private static final long LAN_CONNECTION_NS = 8000000000L;"):
            self.assertIn(line,self.java)
    def test_same_key_no_generation_command(self):
        source=Path(builder.__file__).read_text()
        self.assertNotIn('gate.run("keytool"',source)
        self.assertNotIn('"-genkeypair"',source)
        self.assertIn("read_file(key,1<<20,retain=False)[1]==key_pin",source)
        self.assertIn('recovery.signature(current_signature)==recovery.signature(original_signature)',source)
    def test_original_gate_command_deadlines_unchanged(self):
        def block(module):
            raw=Path(module.__file__).read_text();tree=ast.parse(raw)
            node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Gate")
            method=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name=="run")
            return ast.get_source_segment(raw,method)
        self.assertEqual(block(builder),block(original_builder))
    def test_version_upgrade_preserves_package(self):
        raw=subject.android_manifest(self.original["AndroidManifest.xml"])
        self.assertIn(b'android:versionCode="2"',raw)
        self.assertIn(b'package="org.hepta.directarm64.v9"',raw)
        self.assertEqual(raw.replace(b'android:versionCode="2"',b'android:versionCode="1"')
                         .replace(b'android:versionName="2.0-listener-recovery"',b'android:versionName="1.0"'),
                         self.original["AndroidManifest.xml"])
    def test_distinct_current_and_historical_assets(self):
        helper=HELPER.read_bytes();old=self.original["assets/android-manifest.json"]
        raw=subject.application(old,self.java,helper,self.recovery,"9"*64);doc=subject.unique(raw)
        self.assertEqual(subject.pin(old),{"bytes":13463,"sha256":subject.AUTHORITY[1]})
        self.assertEqual(doc["historical_business_authority_sha256"],subject.AUTHORITY[1])
        self.assertEqual(doc["current_main_activity"],subject.pin(self.java))
        self.assertFalse(doc["historical_authority_is_current_source"])
        self.assertFalse(doc["native_reexecution_enabled"])
        self.assertEqual(doc["original_sequence_24"],"UNKNOWN")
    def test_original_signer_and_changed_certificate(self):
        raw=self.original["commands/012-verify-apk/stdout"]
        self.assertEqual(subject.signature(raw),subject.CERTIFICATE_SHA256)
        for bad in [raw.replace(subject.CERTIFICATE_SHA256.encode(),b"0"*64),
                    raw.replace(b"Number of signers: 1",b"Number of signers: 2"),
                    raw.replace(b"(APK Signature Scheme v2): true",b"(APK Signature Scheme v2): false"),
                    raw+b"Signer #2 certificate SHA-256 digest: "+b"0"*64+b"\n"]:
            with self.subTest(case=subject.pin(bad)):
                with self.assertRaises(ValueError):subject.signature(bad)
    def test_nine_originals_fixed_and_missing_rejected(self):
        doc=subject.recovery_inventory(self.recovery);self.assertEqual(len(doc["requests"]),9)
        state={"version":9,"generation":1,"bundle_sha256":subject.AUTHORITY[1],"requests":{}}
        with self.assertRaises(ValueError):subject.recovery_state(state,{},self.recovery)
        with self.assertRaises(ValueError):subject.recovery_inventory(self.recovery.replace(b'"generation":1',b'"generation":true'))
    def test_source_envelope_rejects_wrong_scope(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);manifest=p/"pins.json"
            manifest.write_bytes(subject.canonical({"schema":"wrong"}))
            with self.assertRaises(ValueError):
                builder.source_admission(p,manifest,sha256(manifest.read_bytes()).hexdigest())
    def test_atomic_terminal_records_no_overwrite_and_parent_sync(self):
        java=self.java.decode()
        body=java[java.index("    private void listenerRecord("):java.index("    private int bootCount(")]
        self.assertIn("android.system.OsConstants.O_EXCL",body)
        self.assertIn("android.system.Os.link(temp.getAbsolutePath(),target.getAbsolutePath())",body)
        self.assertIn("out.getFD().sync()",body)
        self.assertIn("android.system.Os.fsync(directory)",body)
        self.assertLess(body.index("out.getFD().sync()"),body.index("android.system.Os.link("))
        self.assertLess(body.index("android.system.Os.link("),body.index("android.system.Os.fsync(directory)"))
        self.assertNotIn("target.delete()",body)
    def test_original_handle_preserved_except_persisted_observation(self):
        old=self.original["MainActivity.java"]
        start=b"        private void handle(Socket socket)"
        finish=b"    private synchronized JSONObject execute("
        a=old[old.index(start):old.index(finish)]
        b=self.java[self.java.index(start):self.java.index(finish)]
        addition=b"                    accounting.observedPersisted(config.getInt(\"connections\"),sequence,SystemClock.elapsedRealtimeNanos());\n"
        self.assertEqual(b.count(addition),1)
        self.assertEqual(b.replace(addition,b""),a)

class TerminalRecordControls(unittest.TestCase):
    def test_reported_only_deadline_terminal(self):
        origin,end=records();out=parse(origin,end)
        self.assertTrue(out["reported_only"]);self.assertTrue(out["physical_authentication_required"])
        self.assertFalse(out["device_qualified"])
    def test_absent_terminal_is_not_success(self):
        origin,_=records()
        with self.assertRaises((ValueError,TypeError)):subject.read_listener_terminal(subject.canonical(origin),None)
    def test_same_session_key_and_boot_required(self):
        for key,value in [("session_sha256","e"*64),("key_sha256","f"*64),("boot_count",5),
                          ("process_id",124),("listener_observer_sha256","0"*64),("instance","b"*32)]:
            origin,end=records();end[key]=value
            with self.subTest(key=key):
                with self.assertRaises(ValueError):parse(origin,end)
    def test_deadline_cannot_restart_after_instance_origin(self):
        origin,end=records()
        for row in (origin,end):row["session_deadline_elapsed_ns"]+=100
        with self.assertRaises(ValueError):parse(origin,end)
    def test_late_deadline_cause_needs_actual_expiry(self):
        origin,end=records();end["ended_elapsed_ns"]-=1
        with self.assertRaises(ValueError):parse(origin,end)
    def test_connections_full_denominator(self):
        origin,end=records("connection_limit");end["observed_cause"]="connection_limit"
        with self.assertRaises(ValueError):parse(origin,end)
        end["connections"]=96;self.assertTrue(parse(origin,end)["reported_only"])
        end["connections"]=97
        with self.assertRaises(ValueError):parse(origin,end)
    def test_open_socket_not_terminal(self):
        for key in ["listener_socket_closed","active_socket_closed"]:
            origin,end=records();end[key]=False
            with self.assertRaises(ValueError):parse(origin,end)
    def test_boolean_numeric_coercion_refused(self):
        for key in ["connections","ended_elapsed_ns","process_id","boot_count","max_connections"]:
            origin,end=records();end[key]=True
            if key in origin:origin[key]=True
            with self.subTest(key=key):
                with self.assertRaises(ValueError):parse(origin,end)
    def test_numeric_boolean_flag_refused(self):
        for key in ["terminal","final_config_verified","listener_socket_closed","delivery_qualified"]:
            origin,end=records();end[key]=1
            with self.subTest(key=key):
                with self.assertRaises(ValueError):parse(origin,end)
    def test_extra_secret_or_qualification_field_refused(self):
        for key in ["key_hex","session","whole_device_passed"]:
            origin,end=records();end[key]="unexpected"
            with self.assertRaises(ValueError):parse(origin,end)
    def test_unknown_or_replaced_configuration_stays_explicit(self):
        origin,end=records();end["final_config_verified"]=False
        out=parse(origin,end);self.assertFalse(out["reported_terminal"]["final_config_verified"])
        self.assertFalse(out["device_qualified"])
    def test_publication_error_remains_explicit(self):
        origin,end=records();end["earlier_record_publication_failed"]=True
        out=parse(origin,end);self.assertTrue(out["reported_terminal"]["earlier_record_publication_failed"])
    def test_lifecycle_stop_needs_its_original_record(self):
        origin,end=records("on_destroy");end["stop_requested_elapsed_ns"]=250
        with self.assertRaises(ValueError):parse(origin,end)
        fields={key:origin[key] for key in ("instance","session_sha256","key_sha256","bundle_sha256",
           "listener_observer_sha256","process_id","boot_count","session_started_elapsed_ns",
           "session_deadline_elapsed_ns","session_limit_ns","connection_limit_ns","max_connections")}
        stop={**fields,"schema":"hepta.hia.android-listener-stop.v2","reason":"on_destroy",
              "requested_elapsed_ns":250,"terminal":False,"delivery_qualified":False}
        self.assertEqual(parse(origin,end,stop)["reported_terminal"]["reason"],"on_destroy")
        stop["requested_elapsed_ns"]=251
        with self.assertRaises(ValueError):parse(origin,end,stop)
    def test_backwards_or_missing_loop_clock(self):
        origin,end=records();end["loop_started_elapsed_ns"]=199
        with self.assertRaises(ValueError):parse(origin,end)
        end["loop_started_elapsed_ns"]=201;end["ended_elapsed_ns"]=199
        with self.assertRaises(ValueError):parse(origin,end)
    def test_duplicate_json_members_refused(self):
        origin,end=records();raw=subject.canonical(end)
        raw=raw[:-2]+b',"terminal":true}\n'
        with self.assertRaises(ValueError):subject.read_listener_terminal(subject.canonical(origin),raw)

JAVA_TEST = r'''
package org.hepta.directarm64.v9;
public final class ListenerStateControl {
    interface Action { void run(); }
    static int assertions;
    static void yes(boolean value) { assertions++;if(!value)throw new AssertionError("control "+assertions); }
    static void refused(Action action) {
        assertions++;try { action.run(); } catch(IllegalArgumentException expected) { return; }
        throw new AssertionError("accepted negative control "+assertions);
    }
    static HiaListenerState state() {
        return new HiaListenerState("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            repeat('b',64),repeat('c',64),repeat('d',64),repeat('e',64),100,600000000100L,200,4,123,24,23);
    }
    static String repeat(char c,int n) { char[] b=new char[n];java.util.Arrays.fill(b,c);return new String(b); }
    public static void main(String[] ignored) {
        HiaListenerState s=state();s.beginLoop(201);s.observedPersisted(25,24,202);
        HiaListenerState.Terminal t=s.finish("deadline_expired","check_session","",600000000100L,true,true,true);
        yes(t.connections==25&&t.sequence==24&&t.endedNs==600000000100L&&t.reason.equals("deadline_expired"));
        refused(()->s.finish("deadline_expired","check_session","",600000000101L,true,true,true));
        HiaListenerState stopped=state();stopped.beginLoop(201);
        yes(stopped.requestStop("on_destroy",210));yes(!stopped.requestStop("lan_stop",211));
        HiaListenerState.Terminal stop=stopped.finish("listener_exception","accept","java.net.SocketException",220,true,true,true);
        yes(stop.reason.equals("on_destroy")&&stop.stopRequestedNs==210&&stop.observedCause.equals("listener_exception"));
        HiaListenerState allowance=state();allowance.beginLoop(201);
        refused(()->allowance.finish("connection_limit","check_session","",202,true,true,true));
        allowance.observedPersisted(96,95,202);
        yes(allowance.finish("connection_limit","check_session","",203,true,true,true).connections==96);
        HiaListenerState typed=state();refused(()->typed.beginLoop(199));typed.beginLoop(201);
        refused(()->typed.observedPersisted(23,23,1000));typed.observedPersisted(25,24,202);
        refused(()->typed.observedPersisted(25,22,1000));
        refused(()->typed.observedPersisted(97,25,1000));
        refused(()->typed.finish("deadline_expired","check_session","",203,true,true,true));
        refused(()->typed.finish("listener_exception","accept","java.io.IOException",204,false,true,true));
        refused(()->typed.finish("loop_stopped","accept","",204,true,true,true));
        yes(typed.requestStop("lan_stop",203));
        yes(typed.finish("loop_stopped","accept","",204,true,true,false).finalConfigVerified==false);
        refused(()->new HiaListenerState("bad",repeat('b',64),repeat('c',64),repeat('d',64),repeat('e',64),
                100,600000000100L,200,4,123,24,23));
        refused(()->new HiaListenerState(repeat('a',32),repeat('b',64),repeat('c',64),repeat('d',64),repeat('e',64),
                100,600000000101L,200,4,123,24,23));
        refused(()->new HiaListenerState(repeat('a',32),repeat('b',64),repeat('c',64),repeat('d',64),repeat('e',64),
                100,600000000100L,600000000100L,4,123,24,23));
        refused(()->new HiaListenerState(repeat('a',32),repeat('b',64),repeat('c',64),repeat('d',64),repeat('e',64),
                100,600000000100L,200,4,123,96,23));
        System.out.println("PURE_LISTENER_STATE_PASS "+assertions);
    }
}
'''
class ActualPureJavaControls(unittest.TestCase):
    def test_actual_pure_state_class(self):
        javac=shutil.which("javac");java=shutil.which("java")
        self.assertIsNotNone(javac,"this registered source gate requires an existing JDK")
        self.assertIsNotNone(java)
        with tempfile.TemporaryDirectory(prefix="hia-listener-state-") as raw:
            folder=Path(raw);(folder/"HiaListenerState.java").write_bytes(HELPER.read_bytes())
            (folder/"ListenerStateControl.java").write_text(JAVA_TEST)
            first=subprocess.run([javac,"-J-Xmx128m","-source","8","-target","8","-d",str(folder),
                     str(folder/"HiaListenerState.java"),str(folder/"ListenerStateControl.java")],
                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=False)
            self.assertEqual(first.returncode,0,first.stderr.decode())
            second=subprocess.run([java,"-Xmx128m","-cp",str(folder),
                    "org.hepta.directarm64.v9.ListenerStateControl"],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=False)
            self.assertEqual(second.returncode,0,second.stderr.decode())
            self.assertEqual(second.stdout,b"PURE_LISTENER_STATE_PASS 20\n")
            self.assertEqual(second.stderr,b"")

if __name__=="__main__":
    unittest.main()
