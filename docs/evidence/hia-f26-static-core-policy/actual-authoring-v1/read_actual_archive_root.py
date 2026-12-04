"""Root complete data-only read of F26 native source authoring; execute no artifact."""
from pathlib import Path, PurePosixPath
import argparse
import base64
import hashlib
import json
import struct
import time
import zipfile

ROOT=Path(__file__).absolute().parent
WORK=ROOT.parent
BASE='524da27dc40a5f88911699710be27be7696259ab'
BEFORE_TREE='298381dd3d654ec436f9527eabde6d0d75fcec6b'
AFTER_TREE='a1e9a0546f6a5a4c5932a4d1535f991f50087266'
CONTRACT='docs/HIA_SELFHOST_CORE_SUPPORT.json'
POLICY='examples/hia_bootstrap/source_core_application.hepta'
EXPECTED={CONTRACT:'28a90515d3208c31697be71b426c9fb04d2935e6',
 POLICY:'a3010fca69aaba312dd155d68e7e10c16e35eaaa',
 'tests/test_hia_core_static_policy.py':'c5ff1cddc81431ff33faf1d15f0fc28124480f23',
 'tools/generate_hia_core_edit_templates.py':'f0205dfa0089d081767beb2009a897028f2b2d4a',
 'tools/hia_core_static_policy.py':'9d01648ee656bb8151c7d84ef50259e1a046d3c4',
 'tools/hia_selfhost_contract.py':'d4a5426ff6944b4528dcb584411bee31f484901b'}
NEW={'tests/test_hia_core_static_policy.py','tools/hia_core_static_policy.py'}

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
         'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def unique(pairs):
 result={}
 for k,v in pairs:
  assert k not in result,k
  result[k]=v
 return result

def parse(raw):
 return json.loads(raw,object_pairs_hook=unique,
                   parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))

def tree(rows):
 root={}
 for row in rows:
  name=row['path'];parts=PurePosixPath(name).parts
  assert parts and name==str(PurePosixPath(name)) and not name.startswith('/') and '..' not in parts
  assert row['mode'] in ('100644','100755')
  node=root
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node
  node[parts[-1]]=(row['mode'],row['git_blob'])
 def encode(node):
  values=[]
  for name,value in node.items():
   mode,sha=('40000',encode(value)) if isinstance(value,dict) else value
   name=name.encode();key=name+(b'/' if mode=='40000' else b'')
   values.append((key,mode.encode()+b' '+name+b'\0'+bytes.fromhex(sha)))
  raw=b''.join(v for _,v in sorted(values))
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return encode(root)

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--zip',required=True,type=Path)
 parser.add_argument('--expected-zip-sha256',required=True)
 args=parser.parse_args();start=time.monotonic_ns()
 archive=args.zip.read_bytes()
 assert pin(archive)['sha256']==args.expected_zip_sha256
 members=[];files={}
 with zipfile.ZipFile(args.zip) as z:
  assert len(z.infolist())==len(set(z.namelist()))==266
  for info in z.infolist():
   name=info.filename;p=PurePosixPath(name)
   assert not info.is_dir() and str(p)==name and not p.is_absolute() and '..' not in p.parts
   raw=z.read(info);files[name]=raw
   members.append({'path':name,'crc32':info.CRC,'mode':(info.external_attr>>16)&0o7777,**pin(raw)})
 assert sum(r['bytes'] for r in members)==53367890
 index_raw=files['evidence-index.json']
 assert hashlib.sha256(index_raw).hexdigest()=='a41f8f1ebe6f9f74e4ac5eb78cac528fc18cdabc1dc4e6a69c6157203794b398'
 assert index_raw==(ROOT/'evidence-index.json').read_bytes()
 index=parse(index_raw);actual={r['path']:r for r in members}
 assert index['file_count']==265 and index['index_excludes_only_itself'] is True
 assert set(actual)=={r['path'] for r in index['files']}|{'evidence-index.json'}
 assert index['bytes']==sum(r['bytes'] for r in members if r['path']!='evidence-index.json')
 for row in index['files']:
  assert all(row[k]==actual[row['path']][k] for k in ('bytes','sha256','git_blob','mode'))
 before,after=(parse(files[n]) for n in ('source-before.json','source-after.json'))
 assert before==parse((WORK/'f25-cold-policy-history-v1/complete-artifact/files/source-after.json').read_bytes())
 assert len(before)==8600 and len(after)==8602
 assert sum(r['bytes'] for r in before)==563857282 and sum(r['bytes'] for r in after)==563875787
 assert tree(before)==BEFORE_TREE and tree(after)==AFTER_TREE
 b,a=({r['path']:r for r in v} for v in (before,after))
 assert set(a)-set(b)==NEW and set(b)<=set(a)
 assert {name for name in a if a[name]!=b.get(name)}==set(EXPECTED)
 packet=parse(files['candidate-source-changes.json'])
 assert len(packet['changed'])==6 and {r['path'] for r in packet['changed']}==set(EXPECTED)
 for row in packet['changed']:
  name=row['path'];raw=base64.b64decode(row['after_base64'],validate=True)
  assert pin(raw)['git_blob']==EXPECTED[name] and row['after']==a[name]
  assert all(pin(raw)[k]==a[name][k] for k in ('bytes','sha256','git_blob'))
  expected_path=ROOT/('expected' if name==CONTRACT else 'source')/name
  assert raw==expected_path.read_bytes()
  if name in NEW:assert row['before'] is row['before_base64'] is None
  else:
   old=base64.b64decode(row['before_base64'],validate=True)
   assert row['before']==b[name] and all(pin(old)[k]==b[name][k] for k in ('bytes','sha256','git_blob'))
 report=parse(files['report.json']);prepared=parse(files['preparation/report.json'])
 assert files['report.json']==(ROOT/'actual-report.json').read_bytes()
 assert report['passed'] and report['authoring_only'] and report['preparation']==prepared and prepared['passed']
 assert report['base_commit']==BASE and report['base_tree']==BEFORE_TREE
 assert report['actual_complete_source_tree']==AFTER_TREE
 assert report['reference_checkout_before']==report['reference_checkout_after']=={'head':BASE,'tree':BEFORE_TREE,'status':''}
 assert files['reference-source-before.json']==files['reference-source-after.json']
 references=parse(files['reference-source-before.json'])
 assert [{k:r[k] for k in ('path','mode','bytes','sha256','git_blob')} for r in references]==before
 assert all(len(r['stamp'])==9 for r in references)
 assert pin(files['reference-source-before.json'])==report['reference_source_before']==report['reference_source_after']
 assert all(report[k] is False for k in ('whole_cold_qualified','whole_native_delivery_qualified','installed_package_qualified','target_or_successor_compiler_used'))
 assert pin(files['inputs/native_source_author.py'])['git_blob']=='d22b48e90a080203f30fc8c5f4d93c5d8dbbb6e4'
 assert pin(files['inputs/payload-carrier.json'])['git_blob']=='372aae77df9dc075f9c450231a4b3e958989dc78'
 owners=[]
 for stage,label,seconds in zip(report['stages'],('static-core-policy-source-controls','native-preseed','native-source-prepare'),(60,180,180),strict=True):
  receipt_raw,request_raw=(files[label+s] for s in ('.owner.json','.owner.json.request.json'))
  receipt,request=parse(receipt_raw),parse(request_raw);result=stage['result']
  assert stage['label']==label and parse(files[label+'.stage.json'])==stage
  assert all(result[k]==v for k,v in receipt.items())
  assert result['receipt_sha256']==pin(receipt_raw)['sha256'] and result['request_sha256']==pin(request_raw)['sha256']
  assert result['status']=='OWNED_PROCESS_COMPLETED' and result['returncode']==result['supervisor_returncode']==0
  assert result['qualification_seconds']==request['qualification_seconds']==seconds
  assert result['cleanup_seconds']==request['cleanup_seconds']==3 and request['deadline_ns']-request['started_ns']==seconds*10**9
  assert result['exit_observed_before_deadline'] and not result['timed_out'] and not result['interrupted_signals']
  cleanup=result['cleanup'];assert cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped']
  assert not cleanup['deadline_exceeded'] and not cleanup['errors'] and not cleanup['remaining_direct_children']
  assert cleanup['elapsed_ns']<=3*10**9 and request['command']==stage['argv']
  assert result['implementation_sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
  owners.append({'label':label,'budget_seconds':seconds,'wrapper_elapsed_ns':stage['wrapper_elapsed_ns'],
                 'cleanup':cleanup,'request':pin(request_raw),'receipt':pin(receipt_raw),
                 'stdout':pin(files[label+'.stdout']),'stderr':pin(files[label+'.stderr'])})
 assert b'Ran 12 tests' in files['static-core-policy-source-controls.stderr'] and files['static-core-policy-source-controls.stderr'].rstrip().endswith(b'OK')
 assert (prepared['source_count'],prepared['phase_count'],prepared['qualification_nodes'])==(1897,60,479882)
 assert len(prepared['calls'])==9
 for call in prepared['calls']:
  assert call['returncode']==0
  for stream in ('stdout','stderr'):
   p=pin(files['preparation/'+call['label']+'.'+stream]);assert all(p[k]==call[stream][k] for k in ('bytes','sha256'))
 wire=files['preparation/contract-producer-input.hiascg']
 assert wire[:8]==b'HIASCG01';ml,il,reserved=struct.unpack_from('<QQQ',wire,8)
 assert reserved==0 and len(wire)==32+ml+il
 metadata,inventory=wire[32:32+ml],wire[32+ml:]
 assert len(metadata)==139986 and pin(metadata)['sha256']=='6b83f6206d4a6acb1fcf59b028ec6f702487fdf3dcdc171cf9a17ac2010adc8d'
 assert inventory[:8]==b'HIASPI01' and struct.unpack_from('<Q',inventory,8)[0]==1897
 cursor=16;native={}
 for _ in range(1897):
  length,=struct.unpack_from('<Q',inventory,cursor);sha=inventory[cursor+8:cursor+40].hex();cursor+=40
  name=inventory[cursor:cursor+length].decode('ascii');cursor+=length
  assert name not in native;native[name]=sha
 assert cursor==len(inventory) and list(native)==sorted(native)
 authority=parse((WORK/'nominal-publication-f24-authoring-v1/reference-inputs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
 assert set(native)==set(authority)
 for name,sha in native.items():assert sha==(b if name==CONTRACT else a)[name]['sha256']
 generated=files['preparation/native-contract-producer.stdout']
 assert pin(generated)==report['actual_generated_contract'] and pin(generated)['git_blob']==EXPECTED[CONTRACT]
 assert parse(generated)['source_identity']['files']=={k:v for k,v in native.items() if k!=CONTRACT}
 assert report['original_contract_preserved_until_native_prepare']
 assert report['contract_changed_leaves']==[['source_identity','files',POLICY]]
 assert report['actual_generated_policy']=={k:a[POLICY][k] for k in ('bytes','sha256','git_blob')}
 assert report['generated_policy_preserved_through_native_prepare'] and report['generated_policy_preserved_through_native_preseed']
 export=parse(files['hosted-source-export.json'])
 assert not export['hosted_contract_generated'] and not export['native_executed']
 assert NEW<=set(export['source_identity']['files'])&set(export['fixture_copy_names'])
 assert set(export['fixture_copy_names'])<=set(a)
 for name,digest in export['source_identity']['files'].items():assert digest==(b if name==CONTRACT else a)[name]['sha256']
 remote=PurePosixPath('/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1/source-authoring-v1/evidence')
 def relative(path):return str(PurePosixPath(path).relative_to(remote))
 producer=files[relative(report['actual_native_contract_producer']['path'])]
 assert all(pin(producer)[k]==report['actual_native_contract_producer'][k] for k in ('bytes','sha256','git_blob'))
 preseed=parse(files['preseed/report.json'])
 assert preseed['passed'] and not preseed['target_or_successor_compiler_used'] and len(preseed['invocations'])==53
 for n,call in enumerate(preseed['invocations']):
  assert call['returncode']==0
  for role in ('stdin','stdout','stderr'):
   raw=files[f"preseed/calls/{n:03d}-{call['label']}.{role}.bin"];key='input' if role=='stdin' else role
   assert all(pin(raw)[f]==call[key][f] for f in ('bytes','sha256'))
  assert all(pin(files[relative(call['executable'])])[f]==call['executable_pin'][f] for f in ('bytes','sha256'))
 assert len(report['development_metadata_relocations'])==2
 for row in report['development_metadata_relocations']:
  one,two=(files[relative(row[k])] for k in ('to','prepare_preserved_path'))
  assert one==two and all(pin(one)[k]==row[k] for k in ('bytes','sha256','git_blob')) and row['from'] not in a
 assert len(preseed['historical_bootstrap_inputs'])==len(preseed['initial_roots'])==7
 old_preseed=parse((WORK/'f25-cold-policy-history-v1/complete-artifact/files/preseed/report.json').read_bytes())
 def roots(values):return {v['name']:{k:v[k] for k in ('bytes','sha256')} for v in values}
 assert roots(preseed['historical_bootstrap_inputs'])==roots(old_preseed['historical_bootstrap_inputs'])
 for item in preseed['historical_bootstrap_inputs']+preseed['initial_roots']:
  assert all(pin(files[relative(item['path'])])[k]==item[k] for k in ('bytes','sha256'))
 for name,value in report['f25_nominal_and_history_source_pins_preserved'].items():assert value==b[name]==a[name]
 assert all(r['path'] not in EXPECTED for r in before if r['path'].startswith('.github/workflows/'))
 result={'schema':'hepta.f26.root-complete-native-authoring-readback.v1','status':'PASS_SOURCE_AUTHORING_SCOPE',
         'elapsed_ns':time.monotonic_ns()-start,'archive':pin(archive),'members':members,
         'all266_complete_members_crc_sha_git_and_mode_equal':True,'decoded_bytes':53367890,
         'before_tree':BEFORE_TREE,'after_tree':AFTER_TREE,'source_after':pin(files['source-after.json']),
         'exact_changed_paths':EXPECTED,'actual_author_report':pin(files['report.json']),
         'all8600_reference_nine_field_stamps_unchanged':True,'owners':owners,
         'actual_hosted_export_complete':pin(files['hosted-source-export.json']),
         'prepare_calls':9,'preseed_invocations':53,'unchanged_bootstrap_roots':7,
         'native_source_count':1897,'qualification_phases':60,'qualification_nodes':479882,
         'original_contract_preserved_until_native_generation':True,
         'whole_cold_qualified':False,'installed_qualified':False,'artifact_code_executed':False}
 out=ROOT/'root-complete-actual-readback.json'
 with out.open('x') as stream:stream.write(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print(json.dumps({'status':result['status'],'elapsed_ns':result['elapsed_ns'],'report':pin(out.read_bytes())}))

if __name__=='__main__':main()
