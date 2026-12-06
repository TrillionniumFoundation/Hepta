#!/usr/bin/env python3
"""Project completed, immutable M5 observations and collect reproducible artifacts."""
from pathlib import Path
from hashlib import sha256
import json
import stat
import zipfile

BASE=Path('/Users/qianqi/HeptaRuntimeTasks/hia-darwin-direct-3b9a3c44-v1')
BUILD=BASE/'build-public-a4bc'

def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()

raw=(BUILD/'RESULT.json').read_bytes();r=json.loads(raw)
assert r['status']=='PASS_MACOS_DIRECT_EXECUTION_AND_UNSIGNED_IOS_BUILD'
assert r['source_manifest']['source_commit']=='a4bc3058714120355fa18611cf9f041c92edc416'
assert r['source_manifest']['source_tree']=='4381f0713066d369d15a28dee47aa5cbbced4093'
commands=[]
for i,row in enumerate(r['commands']):
 folder=BUILD/'commands'/(str(i).zfill(3)+'-'+row['label'])
 result=(folder/'RESULT.json').read_bytes();assert json.loads(result)==row
 intent=json.loads((folder/'INTENT.json').read_bytes());assert all(row[k]==v for k,v in intent.items())
 for stream in ('stdout','stderr'):assert pin((folder/stream).read_bytes())==row[stream]
 assert row['timed_out'] is False and row['process_group_empty'] is True and row['direct_children_echild'] is True and row['cleanup_error'] is None
 assert row['returncode']==(1 if row['label']=='observe-ios-unsigned' else 0)
 commands.append({'owner_result':pin(result),**row})
assert len(commands)==13 and r['ended_ns']<=r['original_deadline_ns']
mac={}
for name,original in r['macos'].items():
 v=dict(original);observed=dict(v['observation'])
 before=bytes.fromhex(observed.pop('payload_before_hex'));after=bytes.fromhex(observed.pop('payload_after_hex'))
 assert before==after and pin(before)==v['payload']
 assert pin((BUILD/name).read_bytes())==v['final']
 v['observation']=observed;v['complete_loaded_before']=pin(before);v['complete_loaded_after']=pin(after)
 v['relocation_count']=len(v['calls']);v['internal_relocations']=sum(x['kind']=='internal' for x in v['calls']);v['runtime_relocations']=sum(x['kind']=='runtime' for x in v['calls'])
 mac[name]=v
assert mac['business']['observation']['business_word_calls']==36
assert mac['abi']['observation']['abi_calls']==57
for row in mac['business']['observation']['results']:
 assert row['digest']==sha256(bytes([row['byte']])*row['size']).hexdigest()
old_raw=(BASE/'build-v1/RESULT.json').read_bytes();old=json.loads(old_raw)
assert old['status']=='FAIL' and pin(old_raw)['sha256']=='6c8d6eea59fd172cc8ad7f46ae1e87737b2d622b36ae08c0bb387c45ba74b32c'
preflight_raw=(BASE/'ios-preflight-v2/PUBLIC_RESULT.json').read_bytes();preflight=json.loads(preflight_raw)
assert pin(preflight_raw)['sha256']=='6edad45ca4aff9f69fde70f939c4856ccbb01f1854bf9edadafc1cd5b9f62496'
source_raw=(BASE/'SOURCE-public-a4bc.json').read_bytes();assert pin(source_raw)['sha256']=='a0fd7d602af964e62449020cc669f6f6be2882000468dfaad6d0dca33031b59c'
files={};modes={}
for p in sorted(BUILD.rglob('*')):
 s=p.lstat()
 if stat.S_ISDIR(s.st_mode):continue
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 key='build/'+p.relative_to(BUILD).as_posix();files[key]=p.read_bytes();modes[key]=stat.S_IMODE(s.st_mode)
extra={'SOURCE.json':source_raw,'source-capsule.tar.gz':(BASE/'source-public-a4bc.tar.gz').read_bytes(),
 'native-workspace-input.zip':Path('/Users/qianqi/HeptaRuntimeTasks/hia-android-current-3b9a3c44-v1/native-workspace-input-public-f643.zip').read_bytes(),
 'NATIVE_SOURCE.json':Path('/Users/qianqi/HeptaRuntimeTasks/hia-android-current-3b9a3c44-v1/SOURCE-public-f643.json').read_bytes()}
files.update(extra)
for k in extra:modes[k]=0o600
files['COLLECTION.json']=canonical({'schema':'hepta.hia.darwin-direct-build-collection.v1','files':{k:{**pin(v),'mode':modes[k]} for k,v in files.items()}});modes['COLLECTION.json']=0o600
archive=BASE/'darwin-a4bc-public-build.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for name,data in sorted(files.items()):
  info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.external_attr=(stat.S_IFREG|modes[name])<<16;info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
archive_raw=archive.read_bytes()
prior_raw=(BASE/'build-v2/RESULT.json').read_bytes();prior=json.loads(prior_raw)
assert prior['status']=='PASS_MACOS_DIRECT_EXECUTION_AND_UNSIGNED_IOS_BUILD' and pin(prior_raw)['sha256']=='711bb8ae36cd0744958500904594b300068a3d5245785d0ae4663ead56663bc0'
public={'prior_private_source_pass':{'source_commit':'e0a2e1f5dadd174be5feabb741165b3fc22e9748','owner_job':'1a24ca262c2-e37d-14a89','report':pin(prior_raw),'scope_retained':True},'schema':'hepta.hia.darwin-direct-exact-public-source-evidence.v1',
 'source_commit':r['source_manifest']['source_commit'],'source_tree':r['source_manifest']['source_tree'],
 'qualification_scope':'exact-public-source direct Apple arm64 hosted reference; actual named M5 execution and unsigned iOS AOT artifact',
 'public_source_execution_performed':True,'source_manifest':pin(source_raw),'whole_private_report':pin(raw),
 'report_path':str(BUILD/'RESULT.json'),'owner_job':'1a24caa1f9f-e37d-14adf','host':r['host'],
 'original_work_ns':r['original_work_ns'],'cleanup_ns':r['cleanup_ns'],'elapsed_ns':r['ended_ns']-r['entry_ns'],
 'commands':commands,'command_elapsed_sum_ns':sum(x['elapsed_ns'] for x in commands),
 'command_span_ns':commands[-1]['ended_ns']-commands[0]['started_ns'],
 'native_workspace':r['native_workspace'],'emission':r['emission'],'emitted_objects':r['emitted']['objects'],
 'tools':r['tools'],'macos':mac,'ios':r['ios'],'claims':r['claims'],
 'complete_artifact_archive':{'path':str(archive),**pin(archive_raw),'members':len(files)},
 'preserved_first_failure':{'owner_job':'1a24c9ff9dd-e37d-14a78','source_commit':'f6828ffb156dc228be30019b058cdcec7eab5751','report':pin(old_raw),'status':old['status'],'cause':'new caller printed each 64-bit digest word in numeric big-endian notation; original Core result bytes are little-endian within each word; original owner remains FAIL'},
 'ios_preconditions':{'report':pin(preflight_raw),'observation':preflight},
 'open':{'ios_physical_installation':True,'ios_physical_execution':True,'ios_lan_recovery':True,
   'self_hosted_apple_compiler':True,'whole_common_installation':True,'Darwin_address_space_limit':True,'Darwin_Linux_subreaper_semantics':True}}
public_raw=canonical(public);out=BASE/'PUBLIC_EVIDENCE-a4bc.json'
with out.open('xb') as f:f.write(public_raw)
print(json.dumps({'status':'PASS_DARWIN_COMPLETED_EVIDENCE_PROJECTION','public':{'path':str(out),**pin(public_raw)},
 'report':pin(raw),'elapsed_ns':public['elapsed_ns'],'command_elapsed_sum_ns':public['command_elapsed_sum_ns'],
 'host':public['host'],'macos':{k:{'object':v['object'],'final':v['final'],'payload':v['payload'],'relocations':v['relocation_count'],'internal':v['internal_relocations'],'runtime':v['runtime_relocations']} for k,v in mac.items()},
 'ios':{'binary':r['ios']['binary'],'info_plist':r['ios']['info_plist'],'object':r['ios']['linked_business']['object'],'payload':r['ios']['linked_business']['payload'],'relocations':len(r['ios']['linked_business']['calls']),'signed':r['ios']['code_signature_present']},'archive':public['complete_artifact_archive']},sort_keys=True))
