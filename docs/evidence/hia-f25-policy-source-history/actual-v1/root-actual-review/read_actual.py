"""Root full-byte verification of the actual F25 native authoring archive; no code from artifacts runs."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import time
import zipfile

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ART=HERE.parent/'complete-artifact'
BASE='19770161b2589ff80457482f96f8006b3da81693'
TREE='2de877afbc69f2f5dd81028499aec3d63f68014c'
AFTER='298381dd3d654ec436f9527eabde6d0d75fcec6b'
EXPECTED={
 'docs/HIA_SELFHOST_CORE_SUPPORT.json':'d269d277757c62752839e5fbfbfdcb6cb55ea95d',
 'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases':'d29dc6c62164e2a22aa4296cfc437cdf08cd29f6',
 'tests/test_hia_cold_construction_front.py':'7aebe158ea54b8ccbd271f5eef432f9fd8c2c990',
 'tools/generate_hia_cold_toolchain_build.py':'4a2636650a3ecebb18883bc1e6c5809c762aa77c'}


def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
         'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def unique(pairs):
 d={}
 for k,v in pairs:
  assert k not in d,k
  d[k]=v
 return d

def parse(b):
 return json.loads(b,object_pairs_hook=unique)

def tree(rows):
 root={}
 for r in rows:
  parts=PurePosixPath(r['path']).parts
  assert parts and not r['path'].startswith('/') and '..' not in parts
  node=root
  for name in parts[:-1]:node=node.setdefault(name,{})
  assert parts[-1] not in node
  node[parts[-1]]=(r['mode'],r['git_blob'])
 def pack(node):
  entries=[]
  for name,item in node.items():
   mode,sha=('40000',pack(item)) if isinstance(item,dict) else item
   encoded=name.encode();key=encoded+(b'/' if mode=='40000' else b'')
   entries.append((key,mode.encode()+b' '+encoded+b'\0'+bytes.fromhex(sha)))
  raw=b''.join(v for _,v in sorted(entries))
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return pack(root)

def main():
 start=time.monotonic()
 raw=(ART/'complete-evidence.zip').read_bytes()
 assert len(raw)==8532235 and pin(raw)['sha256']=='9988af2f8e7f63a670724f2b2bbfe7ae33c4124995c640b904f1764fdafcbcf7'
 info=parse((ART/'file-info.json').read_bytes()); offset=0
 for n in range(131):
  response=parse((ART/'raw-chunks'/f'{n:04d}.json').read_bytes())
  block=base64.b64decode(response['data_base64'],validate=True)
  assert response['version']==info['version'] and response['offset']==offset
  assert pin(block)['sha256']==response['chunk_sha256'] and raw[offset:offset+len(block)]==block
  offset+=len(block);assert response['next_offset']==offset
 assert response['eof'] and offset==len(raw)==info['size'] and pin(raw)['sha256']==info['sha256']
 files={};members=[]
 with zipfile.ZipFile(ART/'complete-evidence.zip') as z:
  assert len(z.namelist())==len(set(z.namelist()))==289
  for item in z.infolist():
   assert not item.is_dir() and not item.filename.startswith('/') and '..' not in PurePosixPath(item.filename).parts
   body=z.read(item);files[item.filename]=body
   members.append({'path':item.filename,'crc32':item.CRC,'mode':(item.external_attr>>16)&0o7777,**pin(body)})
 assert sum(m['bytes'] for m in members)==47775742
 index=parse(files['evidence-index.json']);actual={m['path']:m for m in members}
 assert index['file_count']==288 and index['index_excludes_only_itself']
 assert set(actual)=={r['path'] for r in index['files']}|{'evidence-index.json'}
 assert index['bytes']==sum(m['bytes'] for m in members if m['path']!='evidence-index.json')
 for row in index['files']:
  assert all(actual[row['path']][k]==row[k] for k in ('bytes','sha256','git_blob','mode'))
 before,after=(parse(files[n]) for n in ('source-before.json','source-after.json'))
 assert before==parse((WORK/'f24-root/source-after.json').read_bytes())
 assert len(before)==8600 and len(after)==8600
 assert sum(r['bytes'] for r in before)==563788399 and sum(r['bytes'] for r in after)==563857282
 assert tree(before)==TREE and tree(after)==AFTER
 b,a=({r['path']:r for r in rows} for rows in (before,after))
 assert set(b)<=set(a) and {k for k,v in a.items() if b.get(k)!=v}==set(EXPECTED)
 packet=parse(files['candidate-source-changes.json'])
 assert len(packet['changed'])==4 and {r['path'] for r in packet['changed']}==set(EXPECTED)
 for row in packet['changed']:
  path=row['path']; current=base64.b64decode(row['after_base64'],validate=True)
  assert pin(current)['git_blob']==EXPECTED[path] and row['after']==a[path]
  assert all(pin(current)[k]==a[path][k] for k in ('bytes','sha256','git_blob'))
  if row['before_base64'] is None:
   raise AssertionError('F25 must not add a source path')
  else:
   original=base64.b64decode(row['before_base64'],validate=True)
   assert row['before']==b[path] and all(pin(original)[k]==b[path][k] for k in ('bytes','sha256','git_blob'))
 report=parse(files['report.json']);prepared=parse(files['preparation/report.json'])
 assert report['passed'] and report['authoring_only'] and prepared==report['preparation'] and prepared['passed']
 assert report['base_commit']==BASE and report['base_tree']==TREE
 assert report['reference_checkout_before']==report['reference_checkout_after']=={'head':'9bc700ad066756e89f02071f6796804fd7fb21d9','tree':'3bec677c931562458f2351f4bb98c9ef02bd0c32','status':''}
 assert all(report[k] is False for k in ('whole_cold_qualified','whole_native_delivery_qualified','installed_package_qualified','target_or_successor_compiler_used'))
 assert pin(files['inputs/native_source_author.py'])['git_blob']=='dff464bea3d66955b933e84541322ab252c9d770'
 assert pin(files['inputs/payload-carrier.json'])['git_blob']=='e50f98bee655a852f6591d1f6a89dd5ef7c74021'
 owners=[]
 for stage,label,seconds in zip(report['stages'],('policy-history-source-controls','native-preseed','native-source-prepare'),(60,180,180),strict=True):
  receipt_raw,request_raw=(files[label+suffix] for suffix in ('.owner.json','.owner.json.request.json'))
  receipt,request=parse(receipt_raw),parse(request_raw); result=stage['result']
  assert stage['label']==label and parse(files[label+'.stage.json'])==stage
  assert all(result[k]==v for k,v in receipt.items())
  assert result['receipt_sha256']==pin(receipt_raw)['sha256'] and result['request_sha256']==pin(request_raw)['sha256']
  assert result['status']=='OWNED_PROCESS_COMPLETED' and result['returncode']==result['supervisor_returncode']==0
  assert result['qualification_seconds']==request['qualification_seconds']==seconds
  assert result['cleanup_seconds']==request['cleanup_seconds']==3
  assert request['deadline_ns']-request['started_ns']==seconds*10**9
  assert result['exit_observed_before_deadline'] and not result['timed_out'] and not result['interrupted_signals']
  cleanup=result['cleanup'];assert cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped']
  assert not cleanup['deadline_exceeded'] and not cleanup['errors'] and not cleanup['remaining_direct_children']
  assert cleanup['elapsed_ns']<=3*10**9 and request['command']==stage['argv']
  assert result['implementation_sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
  owners.append({'label':label,'budget_seconds':seconds,'wrapper_elapsed_ns':stage['wrapper_elapsed_ns'],
                 'cleanup':cleanup,'request':pin(request_raw),'receipt':pin(receipt_raw),
                 'stdout':pin(files[label+'.stdout']),'stderr':pin(files[label+'.stderr'])})
 assert b'Ran 10 tests' in files['policy-history-source-controls.stderr'] and files['policy-history-source-controls.stderr'].rstrip().endswith(b'OK')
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
 contract='docs/HIA_SELFHOST_CORE_SUPPORT.json'
 for name,sha in native.items():assert sha==(b if name==contract else a)[name]['sha256']
 generated=files['preparation/native-contract-producer.stdout']
 assert pin(generated)==report['actual_generated_contract'] and pin(generated)['git_blob']==EXPECTED[contract]
 assert parse(generated)['source_identity']['files']=={k:v for k,v in native.items() if k!=contract}
 assert report['original_contract_preserved_until_native_prepare']
 remote=PurePosixPath('/home/qian-qi/HeptaRuntimeTasks/hia-f25-cold-policy-history-a0c846c577cc-v1/source-authoring-v1/evidence')
 def relative(path):return str(PurePosixPath(path).relative_to(remote))
 producer=files[relative(report['actual_native_contract_producer']['path'])]
 assert all(pin(producer)[k]==report['actual_native_contract_producer'][k] for k in ('bytes','sha256','git_blob'))
 preseed=parse(files['preseed/report.json'])
 assert preseed['passed'] and not preseed['target_or_successor_compiler_used']
 for n,call in enumerate(preseed['invocations']):
  assert call['returncode']==0
  for role in ('stdin','stdout','stderr'):
   body=files[f"preseed/calls/{n:03d}-{call['label']}.{role}.bin"];k='input' if role=='stdin' else role
   assert all(pin(body)[f]==call[k][f] for f in ('bytes','sha256'))
  assert all(pin(files[relative(call['executable'])])[f]==call['executable_pin'][f] for f in ('bytes','sha256'))
 assert len(report['development_metadata_relocations'])==2
 for row in report['development_metadata_relocations']:
  one,two=(files[relative(row[k])] for k in ('to','prepare_preserved_path'))
  assert one==two and all(pin(one)[k]==row[k] for k in ('bytes','sha256','git_blob'))
  assert row['from'] not in a
 # Independently bind the actual four source files to the previously reviewed request.
 request=parse((HERE.parent/'native-authoring-v1/REQUEST.json').read_bytes())
 review=parse((HERE.parent/'native-authoring-v1/root-request-review.json').read_bytes())
 assert request['projected_after_tree_comparison_only']==tree(after)
 assert report['actual_complete_source_tree']==tree(after)
 assert set(b)==set(a) and len(preseed['invocations'])==53
 for row in packet['changed']:
  value=base64.b64decode(row['after_base64'],validate=True)
  assert pin(value)==review['all_four_candidate_paths_full_bytes_bound'][row['path']]
 previous_changes=parse((WORK/'f24-root/changes.json').read_bytes())
 preserved={item['path'] for item in previous_changes if item['path']!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
 assert len(preserved)==8 and set(report['f24_nominal_source_pins_preserved'])==preserved
 assert request['all_original_root_bytes_and_current_F24_nominal_paths_preserved'] is True
 for path,value in report['f24_nominal_source_pins_preserved'].items():
  assert value==b[path]==a[path] and path not in EXPECTED
 assert report['contract_changed_leaves']==[['source_identity','files','examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases']]
 assert report['original_plan_preserved_until_native_prepare'] is True
 assert len(preseed['historical_bootstrap_inputs'])==len(preseed['initial_roots'])==7
 old_preseed=parse((WORK/'nominal-publication-f24-authoring-v1/complete-artifact/files/preseed/report.json').read_bytes())
 def roots(values):return {v['name']:{k:v[k] for k in ('bytes','sha256')} for v in values}
 assert roots(preseed['historical_bootstrap_inputs'])==roots(old_preseed['historical_bootstrap_inputs'])
 for item in preseed['historical_bootstrap_inputs']+preseed['initial_roots']:
  value=files[relative(item['path'])]
  assert all(pin(value)[k]==item[k] for k in ('bytes','sha256'))
 assert all(row['path'] not in EXPECTED for row in before if row['path'].startswith('.github/workflows/'))
 result={'schema':'hepta.f25.root-actual-native-authoring-review.v1','status':'PASS_SOURCE_AUTHORING_SCOPE',
         'elapsed_seconds':time.monotonic()-start,'archive':pin(raw),'members':members,
         'all289_complete_members_crc_sha_git_equal':True,'all131_version_pinned_read_responses_equal':True,
         'base_commit':BASE,'before_tree':TREE,'after_tree':AFTER,'before_files':8600,'after_files':8600,
         'before_bytes':563788399,'after_bytes':563857282,'exact_changed_paths':EXPECTED,
         'actual_author_report':pin(files['report.json']),'original_source_before':pin(files['source-before.json']),
         'original_source_after':pin(files['source-after.json']),'owners':owners,
         'prepare_call_count':9,'preseed_invocation_count':len(preseed['invocations']),
         'native_physical_inventory':1897,'phases':60,'qualification_nodes':479882,
         'original_contract_preserved_in_producer_input':True,'native_contract_output':pin(generated),
         'whole_cold_pass':False,'installed_pass':False,'original_rc74_closed':False,'artifact_code_executed':False}
 (HERE/'actual-authoring-root-review.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 (HERE/'source-after.json').write_bytes(files['source-after.json'])
 (HERE/'changes.json').write_text(json.dumps(packet['changed'],indent=2,sort_keys=True)+'\n')
 print(json.dumps({'status':result['status'],'seconds':result['elapsed_seconds'],
                   'report':pin((HERE/'actual-authoring-root-review.json').read_bytes()),'after_tree':AFTER,'members':289}))

if __name__=='__main__':main()
