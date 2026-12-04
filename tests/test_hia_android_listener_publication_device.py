"""Finite data/file controls only: no ADB, TCP, target, compiler or device call."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

SOURCE=Path(__file__).resolve().parents[1]
def load(path,name):
    m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    exec(compile(path.read_bytes(),str(path),'exec'),m.__dict__);return m
m=load(SOURCE/'tools/qualify_hia_android_listener_publication.py','_publication_device_controls')
old=load(SOURCE/'tools/qualify_hia_android_aarch64_device.py','_publication_retained_owner')
legacy=load(SOURCE/'tools/qualify_hia_android_listener_recovery.py','_publication_previous_reader')
texts={n:(SOURCE/n).read_bytes() for n in m.SOURCE_PATHS}
publication=m.publication_reader(texts,SOURCE)
prefix_raw=texts['tools/hia_android_original_lan_prefix.py']
ARCHIVE=Path(os.environ.get('HIA_PUBLICATION_ORIGINAL_BUILD',
    '/tmp/hia-android-exclusive-build-readback-de3c-b1359-v1/original-build-de3c.zip'))

def framed(value):
    body=m.canonical(value)
    return body+b'HIALISTENER03:'+format(len(body),'08x').encode()+b':'+sha256(body).hexdigest().encode()+b'\n'

def origin():
    session={'session':'1'*32,'key_hex':'2'*64,'bundle_sha256':publication.AUTHORITY[1],
             'boot_count':7,'started_elapsed_ns':100,'deadline_elapsed_ns':600_000_000_100}
    row={'schema':'hepta.hia.android-listener-origin.v2','instance':'3'*32,
        'session_sha256':sha256(session['session'].encode()).hexdigest(),
        'key_sha256':sha256(bytes.fromhex(session['key_hex'])).hexdigest(),
        'bundle_sha256':session['bundle_sha256'],'listener_observer_sha256':'4'*64,
        'process_id':123,'boot_count':7,'session_started_elapsed_ns':100,
        'session_deadline_elapsed_ns':600_000_000_100,'session_limit_ns':600_000_000_000,
        'connection_limit_ns':8_000_000_000,'max_connections':96,'origin_elapsed_ns':101,
        'initial_connections':0,'initial_last_accepted_sequence':-1,'terminal':False,'delivery_qualified':False}
    return session,row

def observation(raw,name):
    body=publication.record_payload(raw)
    row={'schema':'hepta.hia.android-listener-record-readback.v3','record_name':name,
         'record_profile':publication.PROFILE,'raw_bytes':len(raw),'raw_sha256':sha256(raw).hexdigest(),
         'payload_bytes':len(body),'payload_sha256':sha256(body).hexdigest(),'reader_process_id':123,
         'reader_boot_count':7,'started_elapsed_ns':1000,'ended_elapsed_ns':1100,'read_limit_ns':8_000_000_000,
         'same_inode_full_read':True,'record_fsync_complete':True,'parent_fsync_complete':True,
         'descriptor_closed':True,'original_writer_outcome_reclassified':False,'native_reexecuted':False,
         'business_state_written':False,'listener_observer_sha256':'4'*64}
    outer={'operation':'listener_record_observe','bundle_sha256':publication.AUTHORITY[1],
           'status':'LISTENER_RECORD_OBSERVED','record_readback':row}
    return outer,m.canonical(outer)

class DataGate:
    """Only a neutral finite reader fixture. No server/process capability."""
    def __init__(self,raw):self.raw=raw;self.report={};self.reads=[];self.saves=0
    def file(self,name):self.reads.append(name);return self.raw
    def save(self):self.saves+=1

class PublicationDeviceControls(unittest.TestCase):
    def test_actual_normal_build_all_109_files_13_commands(self):
        built=m.build_inputs(ARCHIVE.read_bytes(),publication)
        self.assertEqual(m.pin(built['apk']),dict(zip(('bytes','sha256'),m.NEW_APK)))
        self.assertEqual(len(built['binding']['original_commands']),13)
        self.assertEqual(built['binding']['actual_version_code'],3)
        self.assertEqual(built['binding']['old_sequence_24'],'UNKNOWN')
        self.assertTrue(built['binding']['historical_failure_readback_required'])
        self.assertEqual(built['elf'],(ARCHIVE.parent/'libhia_sha_v9.so').read_bytes())

    def test_actual_archive_mutation_truncation_and_old_archive_rejected(self):
        raw=ARCHIVE.read_bytes()
        oldraw=Path('/tmp/hia-android-listener-readback-7d8c-b1359-v1/original-builds.zip').read_bytes()
        for changed in (raw[:-1],raw[:-1]+bytes([raw[-1]^1]),oldraw):
            with self.subTest(size=len(changed)),self.assertRaises(ValueError):m.build_inputs(changed,publication)

    def test_new_actual_build_is_not_accepted_by_original_v2_reader(self):
        with self.assertRaises(ValueError):legacy.build_inputs(ARCHIVE.read_bytes(),publication.prior)

    def test_fixed_24_commands_and_all_nine_ids_exactly_original(self):
        declaration=publication.recovery_inventory(texts[m.SOURCE_PATHS[7]])
        self.assertEqual(m.fixed_commands(declaration),legacy.fixed_commands(declaration))
        self.assertEqual(len(m.fixed_commands(declaration)),24)
        known={r['request_id'] for r in declaration['requests']}
        self.assertTrue(all(len(c)==1 or c[1] in known for c in m.fixed_commands(declaration)))

    def test_source_admits_only_full_explicit_current_profile(self):
        path=SOURCE/'examples/hia_android_aarch64/listener_v3/DEVICE_SOURCE_PINS.json'
        result,_=m.source_inputs(SOURCE,path,sha256(path.read_bytes()).hexdigest())
        self.assertEqual(set(result['files']),set(m.SOURCE_PATHS));self.assertEqual(len(result['files']),10)
        with self.assertRaises(ValueError):legacy.source_inputs(SOURCE,path,sha256(path.read_bytes()).hexdigest())

    def test_source_rejects_missing_predecessor_inventory_or_wrong_profile(self):
        raw=json.loads((SOURCE/'examples/hia_android_aarch64/listener_v3/DEVICE_SOURCE_PINS.json').read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'manifest.json'
            for field,value in (('schema','hepta.hia.android-listener-recovery-device-source.v1'),
                                ('retained_failed_gate',{}),('retained_failed_effect',None)):
                row=deepcopy(raw);row[field]=value;b=m.canonical(row);p.write_bytes(b)
                with self.subTest(field=field),self.assertRaises(ValueError):m.source_inputs(SOURCE,p,sha256(b).hexdigest())
            row=deepcopy(raw);del row['retained_failed_gate'];b=m.canonical(row);p.write_bytes(b)
            with self.assertRaises(ValueError):m.source_inputs(SOURCE,p,sha256(b).hexdigest())

    def test_current_origin_uses_exact_framed_payload(self):
        session,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json'
        gate=DataGate(raw)
        with mock.patch.object(m,'record_names',return_value={name}):
            value,captured,_=m.new_origin(gate,set(),session,{'sha256':'4'*64},123,0,-1,publication)
        self.assertEqual(value,row);self.assertEqual(captured,raw)
        with mock.patch.object(m,'record_names',return_value={name}),self.assertRaises(ValueError):
            m.new_origin(DataGate(m.canonical(row)),set(),session,{'sha256':'4'*64},123,0,-1,publication)

    def test_origin_frame_alone_is_not_a_durability_observation(self):
        _,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json'
        gate=DataGate(raw)
        with mock.patch.object(m,'activity_result',side_effect=old.UnknownOutcome('actual observation unknown')) as dispatch, \
             mock.patch.object(m,'physical_pid',return_value=123),self.assertRaises(old.UnknownOutcome):
            m.record_observation(gate,old,publication,name,raw,{'sha256':'4'*64},123,7)
        self.assertEqual(dispatch.call_count,1);self.assertEqual(gate.report,{})

    def test_separate_observation_binds_whole_frame_current_reader_and_source(self):
        _,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json'
        gate=DataGate(raw);response=observation(raw,name)
        with mock.patch.object(m,'activity_result',return_value=response) as dispatch, \
             mock.patch.object(m,'physical_pid',return_value=123):
            result=m.record_observation(gate,old,publication,name,raw,{'sha256':'4'*64},123,7)
        self.assertEqual(dispatch.call_count,1)
        self.assertEqual(dispatch.call_args.args[2:4],('listener_record_observe','LISTENER_RECORD_OBSERVED'))
        self.assertEqual(gate.reads,[name,name]);self.assertEqual(gate.saves,1)
        self.assertTrue(result['reported_only']);self.assertTrue(result['physical_authentication_required'])
        self.assertFalse(result['old_writer_reclassified']);self.assertFalse(result['device_qualified'])

    def test_changed_frame_after_observation_does_not_append_claim(self):
        _,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json';gate=DataGate(raw)
        with mock.patch.object(gate,'file',side_effect=[raw,raw[:-1]+b'!']), \
             mock.patch.object(m,'activity_result',return_value=observation(raw,name)), \
             mock.patch.object(m,'physical_pid',return_value=123),self.assertRaises(ValueError):
            m.record_observation(gate,old,publication,name,raw,{'sha256':'4'*64},123,7)
        self.assertEqual(gate.report,{})

    def test_changed_actual_process_after_observation_rejects(self):
        _,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json';gate=DataGate(raw)
        with mock.patch.object(m,'activity_result',return_value=observation(raw,name)), \
             mock.patch.object(m,'physical_pid',return_value=124),self.assertRaises(ValueError):
            m.record_observation(gate,old,publication,name,raw,{'sha256':'4'*64},123,7)
        self.assertEqual(gate.report,{})

    def test_reported_sync_requires_true_flags_exact_type_and_no_reclassification(self):
        _,row=origin();raw=framed(row);name='lan-listener-'+row['instance']+'-origin.json'
        for key,value in (('record_fsync_complete',False),('record_fsync_complete',1),('parent_fsync_complete',None),
                          ('descriptor_closed',False),('raw_bytes',True),('reader_process_id',123.0),
                          ('original_writer_outcome_reclassified',True),('business_state_written',True)):
            response,_=observation(raw,name);response['record_readback'][key]=value;gate=DataGate(raw)
            with self.subTest(key=key,value=value),mock.patch.object(m,'activity_result',return_value=(response,m.canonical(response))), \
                 mock.patch.object(m,'physical_pid',return_value=123),self.assertRaises(ValueError):
                m.record_observation(gate,old,publication,name,raw,{'sha256':'4'*64},123,7)
            self.assertEqual(gate.report,{})

class PredecessorFileControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.source=self.root/'originals';self.source.mkdir()
        self.file=self.source/'data';self.file.write_bytes(b'neutral full original')
        raw,record=m.read_file(self.file,4096)
        self.inventory={'files':{'neutral':{'original_path':str(self.file),**m.pin(raw),'physical':record['physical']}},
          'directories':{str(self.source):{'physical':m.stamp(self.source.lstat()),'names':['data']}}}
        self.path=self.root/'inventory.json';self.raw=m.canonical(self.inventory);self.path.write_bytes(self.raw)
        self.expected=(len(self.raw),sha256(self.raw).hexdigest())
        self.gate=types.SimpleNamespace(deadline=time.monotonic_ns()+600_000_000_000)
    def tearDown(self):self.temp.cleanup()
    def capture(self):
        return m.captured_predecessor(prefix_raw,SOURCE/'tools/hia_android_original_lan_prefix.py',
          self.path,self.expected,1,len(b'neutral full original'),self.gate,'_neutral_captured_predecessor')

    def test_complete_fresh_file_and_directory_capture(self):
        result=self.capture();self.assertEqual(result['reader'].DATA['neutral'],b'neutral full original')
        self.assertEqual(result['reader'].META,self.inventory['files'])
        self.assertEqual(result['reader'].DIRS,self.inventory['directories'])

    def test_same_bytes_replacement_inode_rejected(self):
        replacement=self.root/'replacement';replacement.write_bytes(self.file.read_bytes());replacement.replace(self.file)
        with self.assertRaises((AssertionError,ValueError)):self.capture()

    def test_added_member_and_add_delete_aba_rejected(self):
        extra=self.source/'extra';extra.write_bytes(b'x')
        with self.assertRaises((AssertionError,ValueError)):self.capture()
        extra.unlink()
        with self.assertRaises((AssertionError,ValueError)):self.capture()

    def test_symlink_or_multiple_link_original_rejected(self):
        alias=self.root/'alias';os.link(self.file,alias)
        with self.assertRaises((AssertionError,ValueError)):self.capture()
        alias.unlink();self.file.unlink();self.file.symlink_to(self.path)
        with self.assertRaises((AssertionError,ValueError)):self.capture()

    def test_source_and_prior_directory_untouched_by_capture(self):
        before={p:p.stat() for p in (self.file,self.path,self.source)};self.capture()
        for p,row in before.items():self.assertEqual(m.stamp(p.stat()),m.stamp(row))

    def test_inventory_mutation_and_missing_domain_rejected(self):
        self.path.write_bytes(self.raw+b' ')
        with self.assertRaises(ValueError):self.capture()
        self.path.write_bytes(self.raw)
        with self.assertRaises(ValueError):
            m.captured_predecessor(prefix_raw,SOURCE/'tools/hia_android_original_lan_prefix.py',
              self.path,self.expected,2,len(b'neutral full original'),self.gate,'_neutral_missing')

    def test_expired_current_gate_does_not_open_another_read_window(self):
        self.gate.deadline=time.monotonic_ns()-1
        with mock.patch.object(m,'read_file',side_effect=AssertionError('must not read after expiry')), \
             self.assertRaises(ValueError):self.capture()

    def test_terminal_complete_reader_detects_mutation(self):
        result=self.capture();retained={'failed':result,'effect':result}
        self.assertEqual(m.check_predecessor(retained,self.gate.deadline)['files'],2)
        self.file.write_bytes(b'neutral changed bytes')
        with self.assertRaises((AssertionError,ValueError)):m.check_predecessor(retained,self.gate.deadline)

    def test_terminal_reader_never_changes_historical_deadline(self):
        result=self.capture();original=(result['read_started_ns'],result['read_ended_ns'],result['read_deadline_ns'])
        checked=m.check_predecessor({'failed':result,'effect':result},self.gate.deadline)
        self.assertEqual(original,(result['read_started_ns'],result['read_ended_ns'],result['read_deadline_ns']))
        self.assertFalse(checked['old_business_deadlines_renewed']);self.assertFalse(checked['old_outcomes_reclassified'])

if __name__=='__main__':unittest.main(verbosity=2)
