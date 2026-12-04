"""Explicit v3 controls: pure records and JVM file/fault cases, never Android execution."""
from __future__ import annotations
import ast
import base64
from copy import deepcopy
from hashlib import sha1,sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools import hia_android_listener_publication as subject
from tools import hia_android_listener_recovery as prior
from tools import build_hia_android_listener_publication as builder
from tools import build_hia_android_listener_recovery as old_builder

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/hia_android_aarch64/original-builds-a0fc.zip'
INVENTORY=ROOT/'examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json'
PUBLICATION=ROOT/'examples/hia_android_aarch64/listener_v3/HiaListenerPublication.java'
STATE=ROOT/'examples/hia_android_aarch64/listener_v2/HiaListenerState.java'
NAME='lan-listener-'+'a'*32+'-origin.json'

def frame(body):
    return body+b'HIALISTENER03:'+format(len(body),'08x').encode()+b':'+sha256(body).hexdigest().encode()+b'\n'

def origin():
    return {'schema':'hepta.hia.android-listener-origin.v2','instance':'a'*32,
        'session_sha256':'b'*64,'key_sha256':'c'*64,'bundle_sha256':subject.AUTHORITY[1],
        'listener_observer_sha256':'d'*64,'process_id':123,'boot_count':4,
        'session_started_elapsed_ns':100,'session_deadline_elapsed_ns':100+subject.SESSION_NS,
        'session_limit_ns':subject.SESSION_NS,'connection_limit_ns':subject.CONNECTION_NS,
        'max_connections':96,'origin_elapsed_ns':200,'initial_connections':0,
        'initial_last_accepted_sequence':-1,'terminal':False,'delivery_qualified':False}

def observation(raw):
    body=subject.record_payload(raw)
    return {'operation':'listener_record_observe','bundle_sha256':subject.AUTHORITY[1],
        'status':'LISTENER_RECORD_OBSERVED','record_readback':{
        'schema':'hepta.hia.android-listener-record-readback.v3','record_name':NAME,
        'record_profile':subject.PROFILE,'raw_bytes':len(raw),'raw_sha256':sha256(raw).hexdigest(),
        'payload_bytes':len(body),'payload_sha256':sha256(body).hexdigest(),
        'reader_process_id':123,'reader_boot_count':4,'started_elapsed_ns':201,
        'ended_elapsed_ns':301,'read_limit_ns':subject.CONNECTION_NS,
        'same_inode_full_read':True,'record_fsync_complete':True,'parent_fsync_complete':True,
        'descriptor_closed':True,'original_writer_outcome_reclassified':False,
        'native_reexecuted':False,'business_state_written':False,'listener_observer_sha256':'d'*64}}

def parse_observation(raw,doc):
    return subject.read_record_observation(raw,subject.canonical(doc),record_name=NAME,
        observer_sha256='d'*64,process_id=123,boot_count=4)

class WholeSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original,cls.original_binding=prior.original_build(FIXTURE.read_bytes())
        cls.inventory=INVENTORY.read_bytes()
        cls.v2=prior.java_source(cls.original['MainActivity.java'],cls.inventory)
        cls.v3=subject.java_source(cls.original['MainActivity.java'],cls.inventory)
    def test_complete_original_java_and_five_whole_inverse_changes(self):
        self.assertEqual((len(self.v2),sha256(self.v2).hexdigest()),subject.V2_JAVA)
        changes=[(a,b,1) for a,b in subject.java_changes(self.v2)]
        self.assertEqual(len(changes),5)
        self.assertEqual(prior.inverse(self.v3,self.v2,changes),self.v2)
    def test_original_v2_source_is_byte_identical(self):
        raw=Path(prior.__file__).read_bytes()
        self.assertEqual(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
                         '01532ac99a96858ff2288e94888cbd354a695ed5')
    def test_no_hardlink_or_remove_in_new_record_path(self):
        body=self.v3[self.v3.index(b'    private HiaListenerPublication.Storage listenerStorage('):
                     self.v3.index(b'    private int bootCount(')]
        for forbidden in (b'Os.link(',b'Os.remove(',b'Os.rename(',b'.delete(',b'O_TRUNC',b'chmod'):
            self.assertNotIn(forbidden,body)
        for required in (b'O_EXCL',b'O_NOFOLLOW',b'O_CLOEXEC',b'O_RDONLY',b'O_RDWR',b'S_ISREG',b'S_ISDIR'):
            self.assertIn(required,body)
    def test_actual_readback_returns_before_any_resume_or_native_entry(self):
        body=self.v3[self.v3.index(b'    private synchronized JSONObject execute('):]
        read=body.index(b'if ("listener_record_observe".equals(operation))')
        self.assertLess(read,body.index(b'resumeLan(bundleHash);'))
        self.assertLess(read,body.index(b'new ProcessBuilder('))
        self.assertIn(b'return answer.put("status","LISTENER_RECORD_OBSERVED")',body[read:])
    def test_original_lan_and_business_methods_whole_bytes_unchanged(self):
        for first,last in ((b'    private JSONObject startLan(',b'    private final class LanServer'),
                           (b'    private final class LanServer',b'    private synchronized JSONObject execute(')):
            self.assertEqual(self.v2[self.v2.index(first):self.v2.index(last)],
                             self.v3[self.v3.index(first):self.v3.index(last)])
        first=b'        require(requests.has(id),"recovery candidate never reexecutes a missing original ID");'
        self.assertEqual(self.v2[self.v2.index(first):],self.v3[self.v3.index(first):])
    def test_same_original_budget_and_nine_recovery_only(self):
        for line in (b'LAN_MAX_CONNECTIONS = 96;',b'LAN_SESSION_NS = 600000000000L;',
                     b'LAN_CONNECTION_NS = 8000000000L;',b'recoveryState(state,bundleHash);'):
            self.assertIn(line,self.v3)
        self.assertEqual(subject.recovery_inventory(self.inventory)['claims']['old_sequence_24'],'UNKNOWN')
    def test_manifest_only_changes_version_two_to_three(self):
        old=prior.android_manifest(self.original['AndroidManifest.xml'])
        new=subject.android_manifest(self.original['AndroidManifest.xml'])
        self.assertEqual(new.replace(b'android:versionCode="3"',b'android:versionCode="2"')
            .replace(b'3.0-exclusive-listener-records',b'2.0-listener-recovery'),old)
    def test_new_profile_explicit_without_claiming_original_writer_or_native(self):
        raw=subject.application(self.original['assets/android-manifest.json'],self.v3,STATE.read_bytes(),
            self.inventory,'e'*64,PUBLICATION.read_bytes())
        row=subject.unique(raw)
        self.assertEqual(row['android_version_code'],3)
        self.assertEqual(row['record_publication_profile'],subject.PROFILE)
        self.assertEqual(row['current_publication_source'],subject.pin(PUBLICATION.read_bytes()))
        self.assertEqual(row['original_publication_failure'],'UNKNOWN')
        for key in ('full_frame_is_durability_receipt','native_reexecution_enabled','partial_record_retry_permitted'):
            self.assertIs(row[key],False)
        self.assertIs(row['separate_same_inode_sync_readback_required'],True)
    def test_original_build_gate_command_and_cleanup_body_exact(self):
        def method(module,name):
            text=Path(module.__file__).read_text();tree=ast.parse(text)
            gate=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Gate')
            return ast.get_source_segment(text,next(n for n in gate.body if isinstance(n,ast.FunctionDef) and n.name==name))
        for name in ('run','save'):self.assertEqual(method(builder,name),method(old_builder,name))
    def test_complete_thirteen_source_admission(self):
        manifest=ROOT/'examples/hia_android_aarch64/listener_v3/APP_SOURCE_PINS.json'
        doc,read=builder.source_admission(ROOT,manifest,sha256(manifest.read_bytes()).hexdigest())
        self.assertEqual(len(read['files']),13)
        self.assertEqual(set(read['files']),set(builder.SOURCE_PATHS))
        self.assertEqual(doc['schema'],'hepta.hia.android-listener-publication-source.v3')

class FramingAndObservationControls(unittest.TestCase):
    def test_complete_frame_is_only_reported_data(self):
        body=subject.canonical(origin());raw=frame(body)
        self.assertEqual(subject.record_payload(raw),body)
        self.assertEqual(subject.read_listener_record(raw),origin())
        with self.assertRaises((ValueError,TypeError)):
            subject.read_record_observation(raw,None,record_name=NAME,observer_sha256='d'*64,process_id=123,boot_count=4)
    def test_every_truncated_prefix_is_refused(self):
        raw=frame(subject.canonical(origin()))
        for n in range(len(raw)):
            with self.subTest(length=n),self.assertRaises(ValueError):subject.record_payload(raw[:n])
    def test_every_one_byte_change_in_complete_frame_is_refused(self):
        raw=frame(subject.canonical(origin()))
        for n in range(len(raw)):
            bad=raw[:n]+bytes([raw[n]^1])+raw[n+1:]
            with self.subTest(offset=n),self.assertRaises(ValueError):subject.record_payload(bad)
    def test_valid_hash_cannot_hide_duplicate_or_extra_line(self):
        for body in (b'{"terminal":true,"terminal":false}\n',b'{}\n{}\n',b'{}\r\n'):
            with self.assertRaises(ValueError):subject.record_payload(frame(body))
    def test_plain_old_v2_json_is_not_a_v3_commit(self):
        with self.assertRaises(ValueError):subject.record_payload(subject.canonical(origin()))
    def test_distinct_measured_sync_observation_does_not_reclassify_original(self):
        raw=frame(subject.canonical(origin()));out=parse_observation(raw,observation(raw))
        self.assertIs(out['reported_only'],True)
        self.assertIs(out['physical_authentication_required'],True)
        self.assertIs(out['old_writer_reclassified'],False)
        self.assertIs(out['device_qualified'],False)
    def test_missing_or_failed_sync_close_has_no_observation(self):
        raw=frame(subject.canonical(origin()))
        for key in ('same_inode_full_read','record_fsync_complete','parent_fsync_complete','descriptor_closed'):
            for value in (False,1,None):
                row=observation(raw);row['record_readback'][key]=value
                with self.subTest(field=key,value=value),self.assertRaises(ValueError):parse_observation(raw,row)
    def test_wrong_full_bytes_source_process_boot_are_rejected(self):
        raw=frame(subject.canonical(origin()))
        for key,value in (('raw_sha256','0'*64),('payload_sha256','0'*64),('listener_observer_sha256','0'*64),
                          ('reader_process_id',124),('reader_boot_count',5),('record_name',NAME.replace('origin','stop'))):
            row=observation(raw);row['record_readback'][key]=value
            with self.subTest(field=key),self.assertRaises(ValueError):parse_observation(raw,row)
    def test_bool_integer_deadline_unknown_and_scope_coercion_rejected(self):
        raw=frame(subject.canonical(origin()))
        for key in ('raw_bytes','payload_bytes','reader_process_id','reader_boot_count','started_elapsed_ns',
                    'ended_elapsed_ns','read_limit_ns'):
            row=observation(raw);row['record_readback'][key]=True
            with self.subTest(field=key),self.assertRaises(ValueError):parse_observation(raw,row)
        for key in ('original_writer_outcome_reclassified','native_reexecuted','business_state_written'):
            for value in (True,0,None):
                row=observation(raw);row['record_readback'][key]=value
                with self.subTest(field=key,value=value),self.assertRaises(ValueError):parse_observation(raw,row)
        row=observation(raw);row['record_readback']['ended_elapsed_ns']=201+subject.CONNECTION_NS
        with self.assertRaises(ValueError):parse_observation(raw,row)
    def test_extra_marker_or_unknown_result_not_accepted(self):
        raw=frame(subject.canonical(origin()))
        for bad in (raw+b'\n',raw+raw[-subject.MARKER_BYTES:],raw[:-1]+b'X'):
            with self.assertRaises(ValueError):subject.record_payload(bad)
        row=observation(raw);row['status']='UNKNOWN'
        with self.assertRaises(ValueError):parse_observation(raw,row)

class ActualJVMControls(unittest.TestCase):
    def test_actual_publication_helper_faults_and_ordinary_files(self):
        java=shutil.which('java');self.assertIsNotNone(java,'existing JVM required')
        with tempfile.TemporaryDirectory(prefix='hia-publication-neutral-') as name:
            root=Path(name);classes=root/'classes';classes.mkdir()
            first=subprocess.run([java,'-Xmx128m','--module','jdk.compiler/com.sun.tools.javac.Main',
                '-source','8','-target','8','-encoding','UTF-8','-d',str(classes),str(PUBLICATION),
                str(ROOT/'tests/fixtures/hia_android_aarch64/ListenerPublicationControl.java')],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=False)
            self.assertEqual(first.returncode,0,first.stderr.decode())
            second=subprocess.run([java,'-Xmx128m','-cp',str(classes),
                'org.hepta.directarm64.v9.ListenerPublicationControl',str(root)],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=False)
            self.assertEqual(second.returncode,0,second.stderr.decode())
            self.assertEqual(second.stderr,b'')
            lines=second.stdout.splitlines();self.assertEqual(len(lines),2)
            self.assertTrue(lines[0].startswith(b'PURE_PUBLICATION_PASS '))
            self.assertGreater(int(lines[0].split()[-1]),300)
            self.assertEqual(base64.b64decode(lines[1],validate=True),frame(b'{"kind":"neutral"}\n'))
            print(second.stdout.decode(),end='')

if __name__=='__main__':unittest.main()
