#!/usr/bin/env python3
"""Explicit v3 immutable publication and existing-receipt recovery observation.

All output is PRIVATE. Original session 24 remains UNKNOWN. This entry point
never invokes a finite/native test or creates a new business request. The nine
original full receipts are mandatory, including their original native owners.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha1, sha256
import hmac
from io import BytesIO
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
import time
import traceback
import types
import zipfile

ENTRY_NS = time.monotonic_ns()
WORK_NS, CLEANUP_NS = 600_000_000_000, 3_000_000_000
PACKAGE = "org.hepta.directarm64.v9"
PRODUCT = "de3cfa8693fafba5dc14f3d48ff0e49f20b28c9f"
BUILD_ARCHIVE = (550983, "b0ed7cfa6361a1fda60c0519fe96aed5380c167e81deb0bdc1fc6807fa21bad4")
NEW_APK = (66240, "8c53a3c28b7f53a428a01198286b8fc0f1085360ae0fa3a0f10d337558c30411")
SOURCE_MANIFEST = "d82b0109ea3849c1b5f9499932761250237f1073b7e7b7dcecf4c9d4c86cd2e3"
FAILED_GATE_INVENTORY = (169725,"748e7eff3394545271bae1e43b082c24240f26c804df5ad82857ce14d3df553d")
FAILED_EFFECT_INVENTORY = (29930,"58da94d86ca2b57747ae8e065435bd93b304f36b6b7af667b69455ff50611a29")
PUBLICATION_FAILURE = b'{"status":"FAIL","error":"ErrnoException: link failed: EACCES (Permission denied)"}\n' 
ORIGINAL_INVENTORY = (209039, "e7abad1335d2a2655728eaee625beb3f47a1e8febf84239e5d3f5cf77d8191e9")
ORIGINAL_INVENTORY_PATH = Path("/home/qq/HeptaRuntimeTasks/hia-android-original-lan-prefix-audit-20261204-b1359-v1/PRIVATE-INVENTORY.json")
FIELDS = ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
SOURCE_PATHS = (
 "tools/hia_android_aarch64_bridge.py", "tools/hia_android_lan_client.py",
 "tools/hia_android_aarch64_device_receipts.py", "tools/qualify_hia_android_aarch64_device.py",
 "tools/hia_android_listener_recovery.py", "tools/hia_android_original_lan_prefix.py",
 "tools/qualify_hia_android_listener_publication.py",
 "examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json",
 "examples/hia_android_aarch64/listener_v3/RECOVERY_GATE.json",
 "tools/hia_android_listener_publication.py")
ORIGINAL_HELPERS = {
 "tools/hia_android_aarch64_bridge.py":"c152c2bfdebc22cc8db577a9fab71cdc25834a02",
 "tools/hia_android_lan_client.py":"09b3874aa21cc7076ae3193392adbecee4bc587e",
 "tools/hia_android_aarch64_device_receipts.py":"766d3ff1ee4496a3fc56b61f28afb305017cc4b1",
 "tools/qualify_hia_android_aarch64_device.py":"0142cda631c84b66af77a5ca4db2629c73f5fada",
 "tools/hia_android_original_lan_prefix.py":"591882a9830dcdfdce98a8e35ee60fae25537a2c",
 "tools/hia_android_listener_recovery.py":"01532ac99a96858ff2288e94888cbd354a695ed5",
 "tools/hia_android_listener_publication.py":"8b70ba43ed24543ea5456c8e9c8ea5a10a8df0d6"}
RECORD = re.compile(r"lan-listener-([0-9a-f]{32})-(origin|stop|terminal)\.json")
COMMAND_LABELS = ("preprocess-observer","compile-observer","preprocess-runtime","compile-runtime","link","readelf",
                  "javac","d8","aapt2","zipalign","verify-original-apk","apksigner","verify-apk")

def need(ok, reason):
 if not ok:raise ValueError(reason)

def integer(x, low=0, high=(1<<63)-1):
 need(type(x) is int and low<=x<=high,"exact integer range")
 return x

def canonical(x):
 return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def pin(raw):
 need(type(raw) is bytes,"complete byte input")
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def git(raw):
 return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def stamp(st):
 return {key:getattr(st,key) for key in FIELDS}

def read_file(path, maximum):
 fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  first=os.fstat(fd)
  need(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and 0<=first.st_size<=maximum,"bounded single-link ordinary file")
  parts=[];size=0
  while True:
   part=os.read(fd,min(65536,maximum+1-size))
   if not part:break
   size+=len(part);need(size<=maximum,"complete file bound");parts.append(part)
  raw=b"".join(parts)
  need(len(raw)==first.st_size and stamp(first)==stamp(os.fstat(fd))==stamp(Path(path).lstat()),"full fd/path physical binding")
  return raw,{**pin(raw),"git_blob":git(raw),"mode":stat.S_IMODE(first.st_mode),"physical":stamp(first)}
 finally:os.close(fd)

def document(raw, maximum=4<<20):
 need(type(raw) is bytes and len(raw)<=maximum,"complete bounded JSON")
 def pairs(items):
  out={}
  for key,value in items:
   need(key not in out,"duplicate JSON member");out[key]=value
  return out
 def constant(_):raise ValueError("nonfinite JSON")
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)

def source_inputs(root, manifest_path, expected_sha256):
 need(root.is_absolute() and root.resolve(strict=True)==root,"ordinary absolute source root")
 raw,manifest_pin=read_file(manifest_path,1<<20)
 need(type(expected_sha256) is str and re.fullmatch("[0-9a-f]{64}",expected_sha256) and
      sha256(raw).hexdigest()==expected_sha256,"complete frozen device source manifest")
 manifest=document(raw)
 need(type(manifest) is dict and set(manifest)=={"schema","apk_product_source","original_device_observer","build_archive","files",
         "retained_failed_gate","retained_failed_effect"} and
      manifest["schema"]=="hepta.hia.android-listener-publication-device-source.v3" and
      manifest["apk_product_source"]==PRODUCT and manifest["original_device_observer"]=="9ff5abc56614b7b12e81bf90bcd05a7806463a7e" and
      manifest["build_archive"]==dict(zip(("bytes","sha256"),BUILD_ARCHIVE)) and
      manifest["retained_failed_gate"]==dict(zip(("bytes","sha256"),FAILED_GATE_INVENTORY)) and
      manifest["retained_failed_effect"]==dict(zip(("bytes","sha256"),FAILED_EFFECT_INVENTORY)) and
      set(manifest["files"])==set(SOURCE_PATHS),"closed exact source/profile domain")
 directories={str(root):stamp(root.lstat())};texts={};files={}
 for name in SOURCE_PATHS:
  current=root
  for part in PurePosixPath(name).parts[:-1]:
   current/=part;need(stat.S_ISDIR(current.lstat().st_mode),"ordinary source directory")
   directories.setdefault(str(current),stamp(current.lstat()))
  data,row=read_file(root/name,1<<20);expected=manifest["files"][name]
  need(type(expected) is dict and set(expected)=={"bytes","sha256","git_blob","mode"} and
       type(expected["bytes"]) is int and type(expected["mode"]) is int and expected["mode"]==0o644 and
       {k:row[k] for k in expected}==expected,"whole selected source bytes/Git/mode")
  if name in ORIGINAL_HELPERS:need(row["git_blob"]==ORIGINAL_HELPERS[name],"unchanged original owner/transport/reader body")
  texts[name]=data;files[name]=row
 for name,expected in directories.items():need(stamp(Path(name).lstat())==expected,"source directory stability")
 return {"manifest":manifest_pin,"files":files,"directories":directories},texts

def captured_module(raw, name, path):
 module=types.ModuleType(name);module.__file__=str(path);sys.modules[name]=module
 exec(compile(raw,str(path),"exec"),module.__dict__)
 return module

def zip_members(raw, maximum, count):
 need(len(raw)<=maximum,"complete ZIP bound")
 with zipfile.ZipFile(BytesIO(raw)) as z:
  infos=z.infolist()
  need(len(infos)<=count and len(infos)==len({x.filename for x in infos}),"unique complete ZIP members")
  result={}
  for row in infos:
   name=PurePosixPath(row.filename)
   need(not name.is_absolute() and ".." not in name.parts and str(name)==row.filename and
        not row.is_dir() and 0<=row.file_size<=8<<20,"ordinary bounded ZIP member")
   data=z.read(row);need(len(data)==row.file_size,"full CRC member")
   result[row.filename]=data
  return result

def build_inputs(raw, recovery):
 need((len(raw),sha256(raw).hexdigest())==BUILD_ARCHIVE,'exact original v3 normal build collection')
 files=zip_members(raw,2<<20,256)
 need(len(files)==110 and 'COLLECTION-MANIFEST.json' in files,'whole 110-member original collection')
 inventory=document(files['COLLECTION-MANIFEST.json'])
 need(canonical(inventory)==files['COLLECTION-MANIFEST.json'] and len(inventory['files'])==109 and
      set(inventory['files'])==set(files)-{'COLLECTION-MANIFEST.json'} and inventory['total_bytes']==1509787 and
      sum(r['bytes'] for r in inventory['files'].values())==1509787,'complete fixed original file domain')
 need(inventory['source']==PRODUCT and inventory['tree']=='5c3ba6e9dd94e6c9d5e44392f1ca2e748b8bb47e' and
      inventory['original_build_job']=='1a243567137-e37d-bf36','same actual original build source/job')
 for name,row in inventory['files'].items():
  need(pin(files[name])=={k:row[k] for k in ('bytes','sha256')} and git(files[name])==row['git_blob'] and
       row['physical']['st_size']==len(files[name]) and row['physical']['st_nlink']==1 and
       stat.S_IMODE(row['physical']['st_mode'])==row['mode'],'every complete original file/physical pin')
 report=document(files['build-v1/REPORT.json'])
 need(pin(files['build-v1/REPORT.json'])=={'bytes':206126,'sha256':'ce124fcac9a9c8014492b283b298cc41313d944d7eabc6a314746ae700d9d49a'} and
      report['schema']=='hepta.hia.android-listener-publication-apk-build.v3' and report['status']=='PASS_BUILD' and
      len(report['commands'])==13,'actual original 13-command build')
 costs=[]
 for i,command in enumerate(COMMAND_LABELS):
  sub='build-v1/commands/'+str(i).zfill(3)+'-'+command+'/'
  actual=document(files[sub+'RESULT.json']);intent=document(files[sub+'INTENT.json'])
  need(actual==report['commands'][i] and {k:actual[k] for k in intent}==intent,'full original owner intent/result')
  need(type(actual['seconds']) is int and actual['seconds']==120 and type(actual['cleanup_seconds']) is int and
       actual['cleanup_seconds']==3 and type(actual['returncode']) is int and actual['returncode']==0 and
       actual['terminal_echild'] is True and actual['timed_out'] is False and actual['cleanup_error'] is None,
       'all original command budgets and owner closure')
  need(integer(actual['elapsed_ns'],1)==actual['ended_ns']-actual['started_ns'] and actual['elapsed_ns']<=120_000_000_000,
       'complete original command interval')
  for stream in ('stdout','stderr'):need(pin(files[sub+stream])==actual[stream],'full original command stream')
  costs.append({'source':PRODUCT,'ordinal':i,'record':pin(files[sub+'RESULT.json']),
                'started_ns':actual['started_ns'],'ended_ns':actual['ended_ns'],'elapsed_ns':actual['elapsed_ns']})
 manifest_raw=files['source/examples/hia_android_aarch64/listener_v3/APP_SOURCE_PINS.json']
 manifest=document(manifest_raw)
 need(sha256(manifest_raw).hexdigest()==SOURCE_MANIFEST and manifest==report['source_manifest'] and
      len(manifest['files'])==13,'complete fixed current source manifest')
 for name,row in manifest['files'].items():
  data=files['source/'+name]
  need(pin(data)=={k:row[k] for k in ('bytes','sha256')} and git(data)==row['git_blob'] and row['mode']==0o644 and
       report['source']['files'][name]==inventory['files']['source/'+name],'all actual current source bytes/physical')
 for name,row in report['generated'].items():need(pin(files['build-v1/'+name])==row,'complete generated source/object')
 for flag in ('passed','built','debug_signed','sources_unchanged','tools_unchanged','complete_original_native_bytes_equal',
              'original_certificate_equal','original_key_unchanged','original_nine_recovery_only'):
  need(report[flag] is True,'actual original build qualification')
 need(all(v is False for v in report['claims'].values()) and report['historical_authority_source_is_current'] is False,
      'no inherited physical device qualification')
 apk=files['build-v1/hia-android-listener-recovery-v3.apk'];elf=files['build-v1/libhia_sha_v9.so']
 need((len(apk),sha256(apk).hexdigest())==NEW_APK and (len(elf),sha256(elf).hexdigest())==recovery.ORIGINAL_ELF,
      'complete current APK and unchanged original ELF')
 packaged=zip_members(apk,2<<20,64)
 need({k:pin(v) for k,v in packaged.items()}==report['apk_members'] and
      packaged['lib/arm64-v8a/libhia_sha_v9.so']==elf,'complete actual APK members/CRC')
 for name in ('android-manifest.json','listener-observer.json','recovery-inventory.json'):
  need(packaged['assets/'+name]==files['build-v1/assets/'+name],'whole original packaged asset')
 app=packaged['assets/android-manifest.json'];observer_raw=packaged['assets/listener-observer.json']
 need((len(app),sha256(app).hexdigest())==recovery.AUTHORITY,'whole historical authority unchanged')
 observer=document(observer_raw)
 need(observer['schema']=='hepta.hia.android-listener-observer.v3' and observer['android_version_code']==3 and
      observer['current_source_manifest_sha256']==SOURCE_MANIFEST and observer['native_reexecution_enabled'] is False and
      observer['original_sequence_24']=='UNKNOWN' and observer['record_publication_profile']==recovery.PROFILE and
      observer['full_frame_is_durability_receipt'] is False and observer['partial_record_retry_permitted'] is False and
      observer['separate_same_inode_sync_readback_required'] is True,'explicit separate v3 observer authority')
 need(observer['current_main_activity']==pin(files['build-v1/MainActivity.java']) and
      observer['current_listener_state']==pin(files['build-v1/HiaListenerState.java']) and
      observer['current_publication_source']==pin(files['build-v1/HiaListenerPublication.java']),
      'whole current three Java source declarations')
 need(git(files['source/tools/hia_android_listener_publication.py'])=='8b70ba43ed24543ea5456c8e9c8ea5a10a8df0d6' and
      git(files['build-v1/MainActivity.java'])=='b9cf309c9ba8ab0b9768338b900645da81801fad','exact published v3 implementation')
 for i,label in ((10,'verify-original-apk'),(12,'verify-apk')):
  need(recovery.signature(files['build-v1/commands/'+str(i).zfill(3)+'-'+label+'/stdout'])==recovery.CERTIFICATE_SHA256,
       'actual original and current signer verification')
 need(report['signature']['new_key_created'] is False and report['signature']['version_code']==3,'same original key, explicit version')
 recovery_raw=packaged['assets/recovery-inventory.json'];declaration=recovery.recovery_inventory(recovery_raw)
 return {'apk':apk,'elf':elf,'app_raw':app,'observer_raw':observer_raw,'observer':observer,
         'recovery_raw':recovery_raw,'declaration':declaration,
         'binding':{'archive':pin(raw),'apk':pin(apk),'elf':pin(elf),'historical_authority':pin(app),
                    'listener_observer':pin(observer_raw),'product_source':PRODUCT,
                    'certificate_sha256':recovery.CERTIFICATE_SHA256,'original_commands':costs,
                    'actual_version_code':3,'record_publication_profile':recovery.PROFILE,
                    'historical_failure_readback_required':True,'old_sequence_24':'UNKNOWN'}}


def publication_reader(texts, root):
 package=types.ModuleType('_hia_frozen_publication_capsule');package.__path__=[]
 sys.modules[package.__name__]=package
 for stem in ('hia_android_listener_recovery','hia_android_listener_publication'):
  name='tools/'+stem+'.py';qualified=package.__name__+'.'+stem
  module=types.ModuleType(qualified);module.__package__=package.__name__;module.__file__=str(root/name)
  sys.modules[qualified]=module;setattr(package,stem,module)
  exec(compile(texts[name],str(root/name),'exec'),module.__dict__)
 return package.hia_android_listener_publication

def captured_predecessor(prefix_raw, path, inventory_path, expected, count, byte_count, gate, name):
 """Current full physical read of a fixed prior inventory, never an execution."""
 started=time.monotonic_ns();deadline=min(gate.deadline,started+55_000_000_000)
 need(started<deadline,'new gate read interval remains')
 raw,reference=read_file(inventory_path,1<<20)
 need((len(raw),sha256(raw).hexdigest())==expected,'exact original predecessor inventory')
 inventory=document(raw)
 need(type(inventory) is dict and set(inventory)=={'files','directories'} and
      len(inventory['files'])==count and sum(r['bytes'] for r in inventory['files'].values())==byte_count,
      'all original predecessor files and bytes')
 p=captured_module(prefix_raw,name,path);p.START=started;p.END=deadline
 for directory,row in inventory['directories'].items():
  need(p.directory(Path(directory))==row['names'] and p.DIRS[directory]==row,
       'complete original predecessor directory identity')
 for label,row in inventory['files'].items():
  p.capture(Path(row['original_path']),label,{k:row[k] for k in ('bytes','sha256')})
  need(p.META[label]==row,'original complete predecessor physical file')
 need(p.META==inventory['files'] and p.DIRS==inventory['directories'],'closed complete predecessor domain')
 p.deadline()
 return {'reader':p,'inventory_path':inventory_path,'inventory_raw':raw,'inventory_pin':reference,
         'read_started_ns':started,'read_ended_ns':time.monotonic_ns(),'read_deadline_ns':deadline}

def retained_publication_failure(prefix_raw, path, gate, recovery, originals):
 base=Path('/home/qq/HeptaRuntimeTasks/hia-android-listener-device-recovery-fabdfa-20261204-b1359-v1')
 failed=captured_predecessor(prefix_raw,path,
  Path('/home/qq/HeptaRuntimeTasks/hia-android-listener-failed-prefix-readback-20261204-b1359-v1/PRIVATE-INVENTORY.json'),
  FAILED_GATE_INVENTORY,217,7618379,gate,'_hia_retained_original_failed_publication')
 p=failed['reader'];r=p.doc('gate/RESULT.json')
 need(pin(p.DATA['gate/RESULT.json'])=={'bytes':81849,'sha256':'5701602fbefe3f6bd1fa74d327e9702b616bdf8708fe5be42fa9a8842b3891da'},
      'whole original failed gate result')
 need(r['status']=='UNKNOWN' and r['error']=='UnknownOutcome: new activity operation reported failure; no replay' and
      len(r['commands'])==48 and r['lan_exchanges']==[] and r['old_sequence_24']=='UNKNOWN',
      'only exact already failed publication prefix')
 need(r['original_work_ns']==600_000_000_000 and r['cleanup_ns']==3_000_000_000 and
      r['entry_ns']==3447824747140768 and r['ended_ns']==3447828416140607 and
      r['original_deadline_ns']==3448424747140768,'old work interval never extended')
 need(r['claims']['new_version_installed'] is True and sum(x is True for x in r['claims'].values())==1,
      'only original completed upgrade is observed')
 need(r['adb_server']==gate.server and r['adb_binary']==gate.adb_binary,
      'same original existing ADB server and complete binary')
 outputs=p.command_rows(r,'gate')
 need([i for i,row in enumerate(r['commands']) if row['mutation']]==[22,37,44],
      'one original upgrade and two prior activities')
 need(outputs[22].splitlines()[-1:]==[b'Success'] and outputs[24]==p.DATA['gate/exact-recovery.apk'],
      'original installed APK full bytes')
 need(pin(outputs[24])=={'bytes':62144,'sha256':'6317ab0206d80dc253d15f328646b42160009521c81f2c3552b9004c02f1afca'} and
      (len(outputs[25]),sha256(outputs[25]).hexdigest())==recovery.ORIGINAL_ELF,'same old APK and complete HIA ELF')
 need(outputs[10]==outputs[26] and all(outputs[11+i]==outputs[27+i] for i in range(9)),
      'original upgrade retained whole state and nine receipts')
 for i,row in enumerate(recovery.recovery_inventory(p.DATA['source/examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json'])['requests']):
  need(outputs[11+i]==originals[row['request_id']],'same original known request receipts')
 need(outputs[46]==PUBLICATION_FAILURE and outputs[43]!=outputs[45] and outputs[45]==outputs[47],
      'original fresh exact EACCES response and physical delivery')
 req=p.owner(Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a243194c53-e37d-b908'),'owner',1)
 need(req['job_id']=='1a243194c53-e37d-b908' and req['request_digest']=='19698ca9dbd1ab74e7bcc8f77e5985d2838ba07d640a57cd23c62feb6e57a557',
      'exact original failed outer request identity')
 legacy_path=base/'source/tools/qualify_hia_android_listener_recovery.py'
 legacy_raw=p.DATA['source/tools/qualify_hia_android_listener_recovery.py']
 need(git(legacy_raw)=='e6f76f0b72a8de614bbb9941b0b7f5a200a371f6','whole frozen original reader source')
 legacy=captured_module(legacy_raw,'_hia_original_failed_listener_reader',legacy_path)
 source,texts=legacy.source_inputs(base/'source',base/'source/examples/hia_android_aarch64/listener_v2/DEVICE_SOURCE_PINS.json',
  '6ecdd21bcc17ea1c505616daa3e7e22ff9a9dba5d5c043361271ae6414a2e7e5')
 need(source==r['source'],'whole original failed source physical binding')
 old_built=legacy.build_inputs(p.DATA['inputs/original-builds.zip'],recovery.prior)
 need(old_built['binding']==r['build_binding'] and old_built['apk']==outputs[24],
      'whole original 20-command build/source/archive binding')
 legacy.ready(document(outputs[39]));p.deadline();failed['read_ended_ns']=time.monotonic_ns()
 effect=captured_predecessor(prefix_raw,path,
  Path('/home/qq/HeptaRuntimeTasks/hia-android-listener-failed-effect-readback-20261204-b1359-v1/PRIVATE-INVENTORY.json'),
  FAILED_EFFECT_INVENTORY,42,126530,gate,'_hia_retained_failed_publication_effect')
 q=effect['reader'];e=q.doc('effect/RESULT.json');summary=q.doc('effect/SUMMARY.json')
 need(pin(q.DATA['effect/RESULT.json'])=={'bytes':16105,'sha256':'78c99a09e71e72dfba32444dc4fe2956dca04a83a987b865b069b87420344e58'} and
      len(e['commands'])==7 and e['new_business_dispatch'] is False and e['business_deadline_renewed'] is False and
      summary['passed_read_only_capture'] is False,'retain actual read-only projection failure')
 need(e['entry_ns']==3449951809562401 and e['ended_ns']==3449952146983702 and
      e['original_deadline_ns']==3449963809562401 and e['original_work_ns']==12_000_000_000 and e['cleanup_ns']==3_000_000_000,
      'original read-only interval unchanged')
 need(e['adb_server']==gate.server and e['adb_binary']==gate.adb_binary,
      'same actual existing-server read-only observation')
 effects=q.command_rows(e,'effect');need(all(row['mutation'] is False for row in e['commands']),'seven old pure observations')
 effect_request=q.owner(Path('/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a24339c63e-e37d-bc83'),'owner',1)
 need(effect_request['job_id']=='1a24339c63e-e37d-bc83' and effect_request['request_digest']=='9412daca6ad1cd1bc9b6a9d3e3d97dbc7c007525244dafc3a7e39c59031c728f' and
      pin(effect_request['args'][3].encode())=={'bytes':8486,'sha256':'4d96dcbdf484d00e3d8a6b4421cd741be9a50cec63e114eae3e334b8514b2510'} and
      b"KeyError: 'session'" in q.DATA['owner/stderr.log'],'actual original failed read-only owner/source')
 need(effects[2]==PUBLICATION_FAILURE and effects[3]==outputs[10] and
      document(effects[5])=={'schema':'hepta.hia.android-lan-session.v1','status':'HOLD',
       'error':'IOException: LAN session authority expired or changed'},'exact actual failure, state and public HOLD')
 private=document(effects[4],8192)
 need(pin(effects[4])=={'bytes':431,'sha256':'8b7a919105a8a29fb58e528236bcb87dd9ee5ab056341283cef9dacf7326a79a'} and
      type(private['connections']) is int and private['connections']==0 and type(private['last_sequence']) is int and
      private['last_sequence']==-1 and private['deadline_elapsed_ns']-private['started_elapsed_ns']==600_000_000_000,
      'observed failed-session zero-connection identity')
 need(not any(n.startswith('lan-listener-') for n in effects[6].decode('ascii').splitlines()),'no previously observed origin record')
 q.deadline();gate.remaining();effect['read_ended_ns']=time.monotonic_ns()
 binding={'old_gate_status':'UNKNOWN','old_gate_job':req['job_id'],'old_readonly_job':effect_request['job_id'],
  'old_readonly_exit_code':1,'old_gate_result':pin(p.DATA['gate/RESULT.json']),
  'old_effect_result':pin(q.DATA['effect/RESULT.json']),
  'old_gate_interval':{k:r[k] for k in ('entry_ns','ended_ns','original_deadline_ns')},
  'old_readonly_interval':{k:e[k] for k in ('entry_ns','ended_ns','original_deadline_ns')},
  'old_gate_inventory':failed['inventory_pin'],'old_effect_inventory':effect['inventory_pin'],
  'current_reader_intervals':[{k:c[k] for k in ('read_started_ns','read_ended_ns','read_deadline_ns')} for c in (failed,effect)],
  'whole_original_build':old_built['binding'],'original_commands':r['commands'],'readonly_commands':e['commands'],
  'previous_failed_session':pin(effects[4]),'all_original_costs_retained':True,
  'original_business_reclassified':False,'original_sequence_24':'UNKNOWN'}
 output=gate.output/'retained-v2-publication';output.mkdir(mode=0o700)
 for name,raw in (('FAILED-INVENTORY.json',failed['inventory_raw']),('EFFECT-INVENTORY.json',effect['inventory_raw']),
                  ('READBACK.json',canonical(binding))):
  with (output/name).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return {'failed':failed,'effect':effect,'apk':old_built['apk'],'private_raw':effects[4],'state':effects[3],
         'binding':binding,'original_gate':r,'original_effect':e}

def check_predecessor(retained, deadline):
 started=time.monotonic_ns();end=min(deadline,started+55_000_000_000)
 need(started<end,'terminal predecessor read allowance remains')
 files=total=0
 for key in ('failed','effect'):
  item=retained[key];p=item['reader'];p.END=end
  raw,reference=read_file(item['inventory_path'],1<<20)
  need(raw==item['inventory_raw'] and reference==item['inventory_pin'],'fixed predecessor inventory unchanged')
  for label,row in p.META.items():
   data,physical=p.read(Path(row['original_path']))
   need(data==p.DATA[label] and physical==row['physical'],'whole original predecessor bytes/identity unchanged')
   files+=1;total+=len(data)
  for path,row in p.DIRS.items():need(p.directory(Path(path))==row['names'],'whole original predecessor directory unchanged')
  p.deadline()
 return {'started_ns':started,'ended_ns':time.monotonic_ns(),'deadline_ns':end,'files':files,'bytes':total,
         'old_business_deadlines_renewed':False,'old_outcomes_reclassified':False,'device_dispatched':False}

def record_observation(gate, old, recovery, name, raw, observer_pin, pid, boot):
 """A distinct actual app read/sync receipt; a parsed marker alone grants nothing."""
 need(RECORD.fullmatch(name) is not None and gate.file(name)==raw,'whole raw frame before current observation')
 _,result=activity_result(gate,old,'listener_record_observe','LISTENER_RECORD_OBSERVED',['--es','record_name',name])
 checked=recovery.read_record_observation(raw,result,record_name=name,observer_sha256=observer_pin['sha256'],
                                         process_id=pid,boot_count=boot)
 need(gate.file(name)==raw and physical_pid(gate)==pid,'same whole frame and actual process after current observation')
 checked['actual_original_adb_receipt_chain_required']=True
 gate.report.setdefault('listener_record_readbacks',[]).append(checked);gate.save()
 return checked


def history_inputs(prefix, gate, reader, built):
 # Original pure reader body is exact. Only its private output and observation
 # interval are selected; the existing 55-second read bound remains inside the
 # enclosing new 600-second interval. It has no subprocess or network dispatch.
 raw,original_inventory_pin=read_file(ORIGINAL_INVENTORY_PATH,4<<20)
 need((len(raw),sha256(raw).hexdigest())==ORIGINAL_INVENTORY,"complete original custody inventory")
 original_inventory=document(raw)
 prefix.START=time.monotonic_ns();prefix.END=min(gate.deadline,prefix.START+55_000_000_000)
 prefix.OUTPUT=gate.output/"retained-original-readback"
 prefix.main()
 need(prefix.META==original_inventory["files"] and prefix.DIRS==original_inventory["directories"],
      "all 369 original complete bytes, paths and physical identities")
 report=document((prefix.OUTPUT/"READBACK.json").read_bytes())
 need(report["whole_original_gate_status"]=="UNKNOWN" and report["unsettled_connection"]["reissued"] is False and
      report["full_original_files"]==369 and report["full_original_bytes"]==31106879,"original unknown and full denominator")
 req=prefix.doc("gate-owner/request.json")
 need(req["job_id"]=="1a2427aa05f-e37d-b0af","one original failed owner")
 args=req["args"];need(args.count("--device-inventory")==1,"original selected device inventory")
 inventory_path=Path(args[args.index("--device-inventory")+1]);device_raw,device_pin=read_file(inventory_path,8192)
 old=prefix.doc("gate/RESULT.json")
 need(device_pin==old["device_inventory"],"complete original physical device selection")
 originals={}
 for row in built["declaration"]["requests"]:
  name=row["request_id"];data=prefix.DATA["gate/original-"+name+".json"]
  need(pin(data)=={"bytes":row["receipt_bytes"],"sha256":row["receipt_sha256"]},"all original commitment bytes")
  reader.execution(data,built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"]);originals[name]=data
 return {"prefix":prefix,"original_inventory_pin":original_inventory_pin,"original_inventory_raw":raw,
         "device_inventory_path":inventory_path,"device_inventory_raw":device_raw,"device_inventory_pin":device_pin,
         "originals":originals,"report":report,"old_gate":old,
         "binding":{"report":pin((prefix.OUTPUT/"READBACK.json").read_bytes()),"original_inventory":original_inventory_pin,
                    "gate":pin(prefix.DATA["gate/RESULT.json"]),"original_whole_status":"UNKNOWN",
                    "original_deadline_ns":old["original_deadline_ns"],"original_ended_ns":old["ended_ns"],
                    "all_historical_costs_retained":True,"new_native_executions":0}}

def check_history(history, deadline):
 started=time.monotonic_ns()
 need(started<deadline,"original new gate interval not renewed")
 read_deadline=min(deadline,started+55_000_000_000)
 def remaining():
  need(time.monotonic_ns()<read_deadline,"terminal read-only interval exhausted")
 remaining();files=0;total=0
 prefix=history["prefix"]
 for label,row in prefix.META.items():
  remaining();raw,physical=read_file(Path(row["original_path"]),4<<20);remaining()
  need(raw==prefix.DATA[label] and physical["physical"]==row["physical"],"terminal complete historical file")
  files+=1;total+=len(raw)
 for path,row in prefix.DIRS.items():
  remaining()
  need(stamp(Path(path).lstat())==row["physical"] and sorted(os.listdir(path))==row["names"],"terminal historical directories")
  remaining()
 remaining();raw,p=read_file(ORIGINAL_INVENTORY_PATH,4<<20);remaining()
 need(raw==history["original_inventory_raw"] and p==history["original_inventory_pin"],"original custody inventory unchanged")
 files+=1;total+=len(raw)
 remaining();device=read_file(history["device_inventory_path"],8192);remaining()
 need(device==(history["device_inventory_raw"],history["device_inventory_pin"]),
      "original device inventory unchanged")
 files+=1;total+=len(device[0]);ended=time.monotonic_ns()
 need(ended<read_deadline,"terminal full read did not overrun its original interval")
 return {"started_ns":started,"ended_ns":ended,"deadline_ns":read_deadline,
         "original_gate_deadline_ns":deadline,"files":files,"bytes":total,
         "initial_read_interval_unchanged":True,"business_dispatched":False}

def selected_device(gate, history, reader):
 rows=document(history["device_inventory_raw"],8192)
 need(type(rows) is list and len(rows)==1 and type(rows[0]) is list and len(rows[0])>=2 and
      rows[0][1]=="device" and not rows[0][0].startswith("emulator-") and
      "model:XT2551_3" in rows[0] and "device:leap" in rows[0],"one original physical Motorola")
 gate.serial=rows[0][0]
 need(type(gate.serial) is str and re.fullmatch("[A-Za-z0-9._:-]{1,128}",gate.serial),"closed selected serial")
 out,err,_=gate.adb("existing-devices",["devices","-l"],selected=False)
 need(err==b"" and [line.split() for line in out.decode().splitlines()[1:] if line.strip()]==rows,"same current original device")
 meta={}
 for prop in ("ro.product.cpu.abi","ro.product.model","ro.product.device","ro.build.version.sdk","ro.kernel.qemu"):
  out,err,_=gate.adb("property-"+prop.replace(".","-"),["exec-out","getprop",prop]);need(err==b"","complete property")
  meta[prop]=out.decode().strip()
 enforcing,err,_=gate.adb("selinux",["exec-out","getenforce"])
 need(meta==history["old_gate"]["device"] and err==b"" and enforcing.strip()==b"Enforcing","same original actual device ABI/settings")
 gate.report["device_inventory"]=history["device_inventory_pin"];gate.report["device"]=meta

def installed(gate, old, apk, elf, label):
 raw,err,_=gate.adb(label+"-package-path",["exec-out","pm","path",PACKAGE]);need(err==b"","installed base path")
 apk_path,elf_path=old.installed_package_paths(raw)
 data,err,_=gate.adb(label+"-apk",["exec-out","cat",apk_path]);need(err==b"" and data==apk,"whole installed APK")
 native,err,_=gate.adb(label+"-elf",["exec-out","run-as",PACKAGE,"cat",elf_path])
 need(err==b"" and native==elf,"whole installed native ELF")
 return {"apk_path":apk_path,"elf_path":elf_path,"apk":pin(data),"elf":pin(native)}

def disk_originals(gate, recovery, reader, built, originals, label):
 state_raw=gate.file("state.json")
 data={}
 for row in built["declaration"]["requests"]:
  name=row["request_id"];raw=gate.file("request-"+name+".json")
  need(raw==originals[name],"full unchanged original device receipt")
  data[name]=raw
 recovery.recovery_state(document(state_raw),data,built["recovery_raw"])
 reader.state(state_raw,built["app_raw"],data,generation=1)
 gate.report.setdefault("original_storage",{})[label]={"state":pin(state_raw),"receipts":{k:pin(v) for k,v in data.items()}}
 gate.save()
 return state_raw

def latest_stamp(gate, seconds=15):
 out,err,_=gate.adb("latest-physical",["exec-out","run-as",PACKAGE,"stat","-c","%d:%i:%s:%Y:%Z","files/latest.json"],seconds=seconds)
 need(err==b"" and re.fullmatch(rb"[0-9]+:[0-9]+:[0-9]+:[0-9]+:[0-9]+\n",out),"actual latest ordinary file tuple")
 return tuple(map(int,out.strip().split(b":")))

def activity_result(gate, old, operation, status, extra=()):
 before=latest_stamp(gate)
 gate.activity(operation,extra)
 deadline=min(gate.deadline,time.monotonic_ns()+15_000_000_000)
 while time.monotonic_ns()<deadline:
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:break
  first=latest_stamp(gate,remaining)
  if first!=before:
   remaining=(deadline-time.monotonic_ns())/1e9
   if remaining<=0:break
   raw,err,_=gate.adb("read-fresh-latest",["exec-out","run-as",PACKAGE,"cat","files/latest.json"],seconds=remaining)
   need(err==b"","complete fresh result")
   remaining=(deadline-time.monotonic_ns())/1e9
   if remaining<=0:break
   after=latest_stamp(gate,remaining)
   if first!=after:raise old.UnknownOutcome("activity result changed during complete observation")
   row=document(raw)
   if row.get("status")=="FAIL":raise old.UnknownOutcome("new activity operation reported failure; no replay")
   if row.get("operation")==operation and row.get("status")==status:return row,raw
  time.sleep(min(0.05,max(0,(deadline-time.monotonic_ns())/1e9)))
 raise old.UnknownOutcome("new activity delivery has no fresh complete result; preserve original intent")

def ready(row):
 fields={"operation","status","bundle_sha256","version","generation","completed_requests"}
 need(type(row) is dict and set(row) in (fields,fields|{"pending"}) and
      row["bundle_sha256"]=="aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc" and
      row.get("operation")=="status" and row.get("status")=="READY" and
      integer(row.get("version"))==9 and integer(row.get("generation"))==1 and
      integer(row.get("completed_requests"))==9 and row.get("pending") is None,"same nine originals and no pending outcome")

def record_names(gate):
 raw,err,_=gate.adb("listener-record-inventory",["exec-out","run-as",PACKAGE,"ls","-1","files"])
 need(err==b"" and len(raw)<=65536,"complete bounded app file names")
 names=raw.decode("ascii").splitlines()
 need(len(names)==len(set(names))<=256 and all(re.fullmatch("[A-Za-z0-9_.-]+",n) for n in names),"ordinary app file names")
 return {name for name in names if name.startswith("lan-listener-")}

def origin_record(raw, session, observer_pin, pid, count, sequence):
 value=document(raw,16384)
 fixed={"instance","session_sha256","key_sha256","bundle_sha256","listener_observer_sha256","process_id","boot_count",
        "session_started_elapsed_ns","session_deadline_elapsed_ns","session_limit_ns","connection_limit_ns","max_connections"}
 need(type(value) is dict and set(value)==fixed|{"schema","origin_elapsed_ns","initial_connections","initial_last_accepted_sequence",
                                             "terminal","delivery_qualified"},"closed current listener origin")
 need(value["schema"]=="hepta.hia.android-listener-origin.v2" and type(value["instance"]) is str and
      re.fullmatch("[0-9a-f]{32}",value["instance"]) and value["terminal"] is False and value["delivery_qualified"] is False,
      "reported origin, not terminal qualification")
 need(value["session_sha256"]==sha256(session["session"].encode("ascii")).hexdigest() and
      value["key_sha256"]==sha256(bytes.fromhex(session["key_hex"])).hexdigest() and
      value["bundle_sha256"]==session["bundle_sha256"] and value["listener_observer_sha256"]==observer_pin["sha256"],
      "current physical instance and exact key/source identity")
 for key,want in (("process_id",pid),("boot_count",session["boot_count"]),
       ("session_started_elapsed_ns",session["started_elapsed_ns"]),("session_deadline_elapsed_ns",session["deadline_elapsed_ns"]),
       ("session_limit_ns",600_000_000_000),("connection_limit_ns",8_000_000_000),("max_connections",96),
       ("initial_connections",count),("initial_last_accepted_sequence",sequence)):
  need(type(value[key]) is int and value[key]==want,"original clock/counter field "+key)
 need(session["deadline_elapsed_ns"]-session["started_elapsed_ns"]==600_000_000_000 and
      session["started_elapsed_ns"]<=integer(value["origin_elapsed_ns"])<session["deadline_elapsed_ns"],"same original session window")
 return value

def new_origin(gate, baseline, session, observer_pin, pid, count, sequence, recovery):
 names=record_names(gate);new=names-baseline
 need(len(new)==1 and next(iter(new)).endswith("-origin.json"),"one new live listener origin")
 name=next(iter(new));match=RECORD.fullmatch(name);need(match is not None,"closed record file")
 raw=gate.file(name);value=origin_record(recovery.record_payload(raw),session,observer_pin,pid,count,sequence)
 need(value["instance"]==match[1],"record filename binds its exact instance")
 return value,raw,names

def physical_pid(gate):
 raw,err,_=gate.adb("actual-own-pid",["exec-out","pidof",PACKAGE])
 need(err==b"" and re.fullmatch(rb"[1-9][0-9]*\n",raw),"one physical app process")
 return integer(int(raw),1,(1<<31)-1)

def fixed_commands(declaration):
 rows=declaration["requests"];need(len(rows)==9,"nine original commands")
 commands=[["status"],["run",rows[0]["request_id"],str(rows[0]["byte"]),str(rows[0]["size"])],
           ["receipt",rows[0]["request_id"]],["status"]]
 for row in rows:commands.extend([["run",row["request_id"],str(row["byte"]),str(row["size"])],["receipt",row["request_id"]]])
 altered=(rows[1]["byte"]+1)%256
 commands.extend([["run",rows[1]["request_id"],str(altered),str(rows[1]["size"])],["receipt",rows[1]["request_id"]]])
 need(len(commands)==24,"fixed complete connection denominator")
 return commands

def decode_reply(raw, session, sequence, request_sha):
 need(len(raw)>=44,"complete response frame")
 magic,size=struct.unpack("!8sI",raw[:12])
 need(magic==b"HIADLAR1" and 0<size<=4<<20 and len(raw)==44+size,"whole exact response framing")
 payload=raw[12:-32]
 expected=hmac.digest(bytes.fromhex(session["key_hex"]),b"hepta.hia.android-lan.response.v1\0"+raw[:12]+payload,"sha256")
 need(hmac.compare_digest(expected,raw[-32:]),"complete response HMAC")
 value=document(payload)
 phase=value.get("phase");extra={"TRANSPORT_ACCEPTED":set(),"RESULT":{"result"},"REFUSED":{"error"}}.get(phase)
 need(extra is not None and set(value)=={"schema","phase","session","sequence","request_sha256"}|extra and
      value["schema"]=="hepta.hia.android-lan-response.v1" and value["session"]==session["session"] and
      type(value["sequence"]) is int and value["sequence"]==sequence and value["request_sha256"]==request_sha,
      "same actual response authority")
 return value

def validate_events(raw, exchanges):
 wrapped=document(b'{"events":'+raw+b'}')
 need(set(wrapped)=={"events"} and type(wrapped["events"]) is list and
      len(wrapped["events"])==len(exchanges)==24,"all 24 current server events")
 for index,(event,q) in enumerate(zip(wrapped["events"],exchanges)):
  need(type(event) is dict and integer(event["sequence"])==index and event["authenticated"] is True and
       event["request_sha256"]==q["request"]["sha256"] and integer(event["request_bytes"])==q["request"]["bytes"],
       "same exact current request/event")
  need(integer(event["connection_limit_ns"])==8_000_000_000 and event["within_connection_deadline"] is True and
       integer(event["elapsed_ns"])<=8_000_000_000 and integer(event["started_elapsed_ns"],1)>0 and
       event["response_delivery_claimed"] is False,"same original server work budget")
  need([event["peer_address"],integer(event["peer_port"],1,65535)]==q["actual_local"] and
       [event["local_address"],integer(event["local_port"],1,65535)]==q["actual_peer"],"actual opposite TCP endpoints")
  need(integer(event["accepted_bytes_written"],1)>0,"actual transport acceptance")
  if index==1:
   need(q["business_outcome"]=="UNKNOWN" and q["final_response_bytes_read"]==0 and
        event.get("result_status")=="REPLAYED","RST only observes an existing original replay")
  else:
   need(q["stream_eof_observed"] is True and event.get("result_status")==q["response"]["result"]["status"] and
        integer(event["final_bytes_written"],1)>0,"complete delivered response")
   if index==22:need(event["result_status"]=="FAIL","known changed-body conflict")
   else:need("error" not in event,"no unexpected current server failure")
 return {"server_events":pin(raw),"connections":24,"discarded_sequence":1,"conflict_sequence":22,
         "no_new_business_execution":True,"all_original_server_budgets_preserved":True}

def read_exchanges(gate, lan, session, commands):
 result=[]
 need(len(gate.report["lan_exchanges"])==24,"all current attempts retained")
 for i,(row,command) in enumerate(zip(gate.report["lan_exchanges"],commands)):
  need(row["sequence"]==i and row["command"]==command,"exact fixed original-ID order")
  folder=gate.output/"lan"/(str(i).zfill(3)+"-"+command[0])
  need(row["path"]==str(folder),"exact private connection output")
  raw,_=read_file(folder/"report.json",8<<20);q=document(raw,8<<20)
  need(pin(raw)==row["report"] and q["sequence"]==i and q["command"]==command and
       q["session"]==session["session"] and q["client_connection_limit_seconds"]==10,"whole current report")
  payload=lan.request_payload(session,i,command);request,_=read_file(folder/"request.frame",4096)
  need(request==lan.request_frame(session,payload) and q["request"]==pin(payload) and q["request_frame"]==pin(request),
       "original exact request bytes, key and sequence")
  accepted,_=read_file(folder/"accepted.frame",4<<20);stream,_=read_file(folder/"response-stream.bin",8<<20)
  need(decode_reply(accepted,session,i,pin(payload)["sha256"])==q["accepted"] and
       q["accepted"]["phase"]=="TRANSPORT_ACCEPTED" and pin(stream)==q["received_stream"],"actual accepted/frame stream")
  if i==1:
   need(q["status"]=="PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT" and stream==accepted and
        q["business_outcome"]=="UNKNOWN" and q["final_response_bytes_read"]==0,"actual discarded delivery")
   need(not (folder/"result.frame").exists(),"no invented discarded final frame")
  else:
   final,_=read_file(folder/"result.frame",4<<20)
   need(decode_reply(final,session,i,pin(payload)["sha256"])==q["response"] and
        q["response"]["phase"]=="RESULT" and stream==accepted+final and q["stream_eof_observed"] is True,
        "complete original authenticated final response")
  result.append(q)
 return result

def stopped_record(gate, old, recovery, origin, origin_raw):
 name="lan-listener-"+origin["instance"]
 deadline=min(gate.deadline,time.monotonic_ns()+15_000_000_000)
 def read_record(suffix,missing=False):
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:raise old.UnknownOutcome("listener record read interval exhausted")
  out,err,result=gate.adb("read-"+name+suffix,["exec-out","run-as",PACKAGE,"cat","files/"+name+suffix],
                        seconds=remaining,allowed=(0,1) if missing else (0,))
  if time.monotonic_ns()>=deadline:raise old.UnknownOutcome("listener record read interval exhausted")
  if result["returncode"]==1 and missing:
   need(b"No such file" in err or b"No such file" in out,"only explicit absent current record")
   return None
  need(err==b"","complete current listener record")
  return out
 terminal=None
 while time.monotonic_ns()<deadline:
  terminal=read_record("-terminal.json",missing=True)
  if terminal is not None:break
  time.sleep(min(0.05,max(0,(deadline-time.monotonic_ns())/1e9)))
 if terminal is None:raise old.UnknownOutcome("current listener terminal absent; stop is not terminal qualification")
 stop=read_record("-stop.json")
 checked=recovery.read_listener_terminal(origin_raw,terminal,stop)
 row=checked["reported_terminal"]
 need(row["reason"]=="lan_stop" and row["last_accepted_sequence"]==23 and row["connections"]==24 and
      row["final_config_verified"] is True and row["earlier_record_publication_failed"] is False and
      row["ended_elapsed_ns"]<=origin["session_deadline_elapsed_ns"],"same complete bounded controlled-stop observation")
 need(read_record("-origin.json")==origin_raw and read_record("-stop.json")==stop and
      read_record("-terminal.json")==terminal,"whole original listener record bytes stable")
 return checked

def run(args):
 need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0,"isolated -I -B observer")
 need(type(args.episode) is str and re.fullmatch("[a-z0-9][a-z0-9_-]{0,35}",args.episode),"new immutable episode")
 root=Path(__file__).resolve().parents[1]
 need(args.output.is_absolute() and args.output!=root and root not in args.output.parents,"independent private output")
 os.umask(0o077);args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
 libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"one original child subreaper")
 gate=old=history=retained_failure=None
 try:
  source,texts=source_inputs(root,args.source_manifest,args.source_manifest_sha256)
  old=captured_module(texts[SOURCE_PATHS[3]],"_hia_original_android_owner",root/SOURCE_PATHS[3])
  # All admission/history costs belong to this entry's original interval.
  old.ENTRY_NS=ENTRY_NS
  bridge,lan,reader=old.load_helpers(texts)
  recovery=publication_reader(texts,root)
  prefix=captured_module(texts[SOURCE_PATHS[5]],"_hia_original_lan_readback",root/SOURCE_PATHS[5])
  gate=old.Gate(args.output,ENTRY_NS+WORK_NS,args.adb_server_pid,args.adb_server_start)
  gate.report.update(schema="hepta.hia.android-listener-publication-device-observation.v3",episode=args.episode,
    source=source,product_source=PRODUCT,old_sequence_24="UNKNOWN",
    claims={"new_version_installed":False,"all_nine_original_receipts":False,"app_restart_same_session":False,
            "rst_original_receipt_recovered":False,"listener_terminal_observed":False,
            "new_native_executions":False,"old_sequence_24_settled":False,"old_41_connection_gate_passed":False,
            "device_os_reboot":False,"whole_runtime_pair":False})
  gate.save()
  raw,build_pin=read_file(args.build_archive,2<<20);built=build_inputs(raw,recovery)
  need(texts[SOURCE_PATHS[7]]==recovery.exact(texts[SOURCE_PATHS[7]],recovery.prior.RECOVERY,"frozen recovery") and
       texts[SOURCE_PATHS[7]]==built["recovery_raw"],"same actual packaged recovery inventory")
  plan=document(texts[SOURCE_PATHS[8]])
  need(plan["schema"]=="hepta.hia.android-listener-publication-gate-plan.v3" and
       plan["new_listener_product"]==PRODUCT and plan["record_publication_profile"]==recovery.PROFILE and
       plan["record_readbacks"]==["first-origin","restarted-origin","controlled-stop","controlled-terminal"] and
       plan["transport_attempts"]==24 and plan["target_native_executions_permitted"]==0 and
       plan["budgets"]=={"client_connection_seconds":10,"command_deadlines_never_restarted":True,
       "gate_cleanup_seconds":3,"gate_work_seconds":600,"original_adb_nproc":0,
       "server_connection_ns":8_000_000_000,"server_connections":96,"server_session_ns":600_000_000_000},
       "frozen complete recovery gate budgets")
  gate.report["build_binding"]=built["binding"];gate.report["build_archive"]=build_pin;gate.save()
  history=history_inputs(prefix,gate,reader,built)
  gate.report["retained_originals"]=history["binding"];gate.save()
  retained_failure=retained_publication_failure(texts[SOURCE_PATHS[5]],root/SOURCE_PATHS[5],gate,recovery,history["originals"])
  gate.report["retained_publication_failure"]=retained_failure["binding"];gate.save()
  selected_device(gate,history,reader)
  originals=history["originals"]
  original_apk=retained_failure["apk"]
  before=installed(gate,old,original_apk,built["elf"],"original")
  stable=disk_originals(gate,recovery,reader,built,originals,"before_upgrade")
  original_private=gate.file("lan-session-private.json")
  original_session=document(original_private,8192)
  need(original_private==retained_failure["private_raw"] and stable==retained_failure["state"],
       "preserve the actual failed v2 session and whole old state; never renew it")
  baseline_names=record_names(gate);need(not baseline_names,"first named current-version listener qualification")
  apk_path=args.output/"exact-recovery.apk";old.save_new(apk_path,built["apk"])
  installed_stdout,install_stderr,_=gate.adb("upgrade-exact-recovery-apk",["install","-r",str(apk_path)],seconds=60,mutation=True)
  need(installed_stdout.splitlines()[-1:]==[b"Success"] and install_stderr==b"","one actual same-signer upgrade")
  now=installed(gate,old,built["apk"],built["elf"],"upgraded")
  need(disk_originals(gate,recovery,reader,built,originals,"after_upgrade")==stable,"upgrade retained all original state bytes")
  gate.report["installed"]={"before":before,"current":now};gate.report["claims"]["new_version_installed"]=True;gate.save()
  status,_=activity_result(gate,old,"status","READY");ready(status)
  need(gate.file("lan-session-private.json")==original_private,"status did not renew the old session")
  address_raw,err,_=gate.adb("existing-wlan-address",["exec-out","ip","-4","-o","addr","show","dev","wlan0","scope","global"])
  addresses=re.findall(rb"\binet ([0-9.]+)/[0-9]+",address_raw)
  need(err==b"" and len(addresses)==1,"one existing WLAN address")
  address=str(ipaddress.ip_address(addresses[0].decode()))
  need(ipaddress.ip_address(address).is_private and not ipaddress.ip_address(address).is_loopback,"existing private LAN")
  started,_=activity_result(gate,old,"lan_start","LAN_READY",["--es","bind_address",address,"--ei","port","0"])
  first_pid=physical_pid(gate);need(integer(started["lan"]["process_id"],1)==first_pid,"actual first current app")
  private_raw=gate.file("lan-session-private.json");session_file=args.output/"new-lan-session-private.json"
  old.save_new(session_file,private_raw);session,session_pin=lan.load_session(session_file)
  need(session["session"]!=original_session["session"] and session["key_hex"]!=original_session["key_hex"] and
       session["address"]==address and session["bundle_sha256"]==sha256(built["app_raw"]).hexdigest() and
       integer(session["connections"])==0 and integer(session["last_sequence"],-1)==-1,"one distinct declared new session")
  origin1,raw_origin1,names1=new_origin(gate,baseline_names,session,pin(built["observer_raw"]),first_pid,0,-1,recovery)
  gate.report["listener_origins"]=[{"record":pin(raw_origin1),"value":origin1}];gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin1["instance"]+"-origin.json",raw_origin1,
                     pin(built["observer_raw"]),first_pid,session["boot_count"])
  commands=fixed_commands(built["declaration"]);ready(gate.exchange(lan,session,session_pin,commands[0]))
  gate.exchange(lan,session,session_pin,commands[1],drop=True)
  first_retained=gate.exchange(lan,session,session_pin,commands[2]);row=built["declaration"]["requests"][0]
  retained,_=reader.retained(first_retained,built["app_raw"],request_id=row["request_id"],byte_value=row["byte"],size=row["size"])
  need(retained==originals[row["request_id"]],"first RST resolved only by the exact original receipt")
  config_before=gate.file("lan-session-private.json")
  need(document(config_before)["connections"]==3 and document(config_before)["last_sequence"]==2,"exact first three connections")
  gate.adb("stop-own-app",["exec-out","am","force-stop",PACKAGE],mutation=True)
  stopped,err,_=gate.adb("stopped-own-pid",["exec-out","pidof",PACKAGE],allowed=(0,1))
  need(not stopped.strip() and not err,"actual app process termination")
  # A force-stop need not execute Java onDestroy. Missing records remain missing.
  old_terminal=gate.file("lan-listener-"+origin1["instance"]+"-terminal.json",missing=True)
  old_stop=gate.file("lan-listener-"+origin1["instance"]+"-stop.json",missing=True)
  if old_terminal is not None:recovery.read_listener_terminal(raw_origin1,old_terminal,old_stop)
  gate.report["forced_stop_record"]={"origin":pin(raw_origin1),"terminal":None if old_terminal is None else pin(old_terminal),
     "stop":None if old_stop is None else pin(old_stop),"missing_terminal_is_not_fabricated":True}
  names_after_stop=record_names(gate)
  status,_=activity_result(gate,old,"status","READY");ready(status)
  next_pid=physical_pid(gate);need(next_pid!=first_pid,"actual distinct app process after force-stop")
  public=document(gate.file("lan-session.json"),8192)
  need(public.get("resumed_without_extending_deadline") is True and integer(public["process_id"],1)==next_pid,"actual same-session resume")
  after_private=gate.file("lan-session-private.json")
  need(after_private==config_before,"same full new session key/deadline/counters before the next request")
  reader.session_recovery(config_before,after_private,first_pid=first_pid,next_pid=next_pid,completed_connections=3)
  origin2,raw_origin2,names2=new_origin(gate,names_after_stop,session,pin(built["observer_raw"]),next_pid,3,2,recovery)
  need(origin2["instance"]!=origin1["instance"],"distinct current listener instance")
  gate.report["listener_origins"].append({"record":pin(raw_origin2),"value":origin2});gate.save()
  record_observation(gate,old,recovery,"lan-listener-"+origin2["instance"]+"-origin.json",raw_origin2,
                     pin(built["observer_raw"]),next_pid,session["boot_count"])
  need(disk_originals(gate,recovery,reader,built,originals,"after_restart")==stable,"same whole state after restart")
  ready(gate.exchange(lan,session,session_pin,commands[3]))
  replayed=[]
  for i,row in enumerate(built["declaration"]["requests"]):
   name=row["request_id"]
   response=gate.exchange(lan,session,session_pin,commands[4+2*i])
   replayed.append(reader.replay(response,originals[name],built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"]))
   retained=gate.exchange(lan,session,session_pin,commands[5+2*i])
   original,_=reader.retained(retained,built["app_raw"],request_id=name,byte_value=row["byte"],size=row["size"])
   need(original==originals[name],"all nine post-restart exact original receipts")
  gate.exchange(lan,session,session_pin,commands[22],known_conflict=True)
  retained=gate.exchange(lan,session,session_pin,commands[23]);row=built["declaration"]["requests"][1]
  original,_=reader.retained(retained,built["app_raw"],request_id=row["request_id"],byte_value=row["byte"],size=row["size"])
  need(original==originals[row["request_id"]] and gate.sequence==24,"known conflict preserved original data and denominator")
  exchanges=read_exchanges(gate,lan,session,commands)
  events_raw=gate.file("lan-events-"+session["session"]+".json");events=validate_events(events_raw,exchanges)
  before_stop=gate.file("lan-session-private.json")
  reader.session_recovery(config_before,before_stop,first_pid=first_pid,next_pid=next_pid,completed_connections=24)
  activity_result(gate,old,"lan_stop","LAN_STOPPED")
  terminal=stopped_record(gate,old,recovery,origin2,raw_origin2)
  for suffix in ("stop","terminal"):
   name="lan-listener-"+origin2["instance"]+"-"+suffix+".json";frame=gate.file(name)
   need(pin(frame)==terminal[suffix],"same original stopped record frame")
   record_observation(gate,old,recovery,name,frame,pin(built["observer_raw"]),next_pid,session["boot_count"])
  need(len(gate.report["listener_record_readbacks"])==4,"all four distinct same-inode sync observations")
  final_private=document(gate.file("lan-session-private.json"),8192)
  want=document(before_stop,8192);want["enabled"]=False
  need(final_private==want,"controlled stop only disables the same session")
  need(physical_pid(gate)==next_pid,"same app process delivered the final stop observation")
  need(disk_originals(gate,recovery,reader,built,originals,"terminal")==stable,"all original state/receipts terminal unchanged")
  final=installed(gate,old,built["apk"],built["elf"],"terminal");need(final==now,"same complete installed package")
  gate.report["historical_terminal_read"]=check_history(history,gate.deadline)
  gate.report["failed_publication_terminal_read"]=check_predecessor(retained_failure,gate.deadline)
  need(source_inputs(root,args.source_manifest,args.source_manifest_sha256)[0]==source,"terminal full source custody")
  need(read_file(args.build_archive,2<<20)[1]==build_pin and
       old.server_identity(args.adb_server_pid,args.adb_server_start)==gate.server and
       old.read_file(Path(gate.server["executable"]),128<<20,retain=False)[1]==gate.adb_binary,"whole original build and existing ADB stable")
  gate.remaining()
  gate.report["checks"]={"replayed":replayed,"server_events":events,"terminal":terminal,
    "actual_app_processes":[first_pid,next_pid],"connections":24,"native_children_this_observation":0,
    "original_business_receipts":9,"original_business_version":9,"same_original_generation":1,
    "old_sequence_24":"UNKNOWN","historical_intervals_and_costs_retained":True}
  for flag in ("all_nine_original_receipts","app_restart_same_session","rst_original_receipt_recovered","listener_terminal_observed"):
   gate.report["claims"][flag]=True
  gate.report["status"]="PASS_NEW_ANDROID_PUBLICATION_RECOVERY_GATE"
 except BaseException as failure:
  if gate is not None:
   gate.report.update(status="UNKNOWN" if old is not None and isinstance(failure,old.UnknownOutcome) else "FAIL",
       error=type(failure).__name__+": "+str(failure),traceback=traceback.format_exc())
  else:
   (args.output/"ADMISSION-FAILURE.json").write_bytes(canonical({"status":"FAIL","error":type(failure).__name__+": "+str(failure)}))
  raise
 finally:
  if gate is not None:
   gate.report["ended_ns"]=time.monotonic_ns();gate.save()
   print(json.dumps({"status":gate.report["status"],"report":str(args.output/"RESULT.json"),
      "command_count":len(gate.report["commands"]),"lan_connections":len(gate.report["lan_exchanges"]),
      "claims":gate.report["claims"],"old_sequence_24":"UNKNOWN"},sort_keys=True))

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--source-manifest",type=Path,required=True)
 parser.add_argument("--source-manifest-sha256",required=True)
 parser.add_argument("--build-archive",type=Path,required=True)
 parser.add_argument("--adb-server-pid",type=int,required=True)
 parser.add_argument("--adb-server-start",type=int,required=True)
 parser.add_argument("--episode",required=True)
 parser.add_argument("--output",type=Path,required=True)
 run(parser.parse_args(argv))

if __name__=="__main__":main()
