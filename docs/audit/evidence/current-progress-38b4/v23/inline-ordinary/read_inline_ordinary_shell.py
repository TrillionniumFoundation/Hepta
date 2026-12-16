"""Read both complete ordinary-input shells and original data, no execution."""
from pathlib import Path
import ast,io,json,stat,time,zipfile
from read_inline_native_shell import read,pin,stamp,files,functions
G=Path('/tmp/hia-generic-budgeted-core-001');B=G/'inline-ordinary-v1'
OLD=Path('/tmp/hia-private-header-core128-001/ordinary-experiment-v2')
OUT=Path('/tmp/hia-root-active-38b4/inline-ordinary-peer-v1')
def main():
 start=time.monotonic_ns();OUT.mkdir(mode=0o700);reviews=[];capsules=set()
 for case,operation_count in [('original',8183),('candidate',8187)]:
  h=B/case; assert not (h/'attempt001').exists()
  raw=read(h/'INPUTS.json');c=json.loads(raw);old=json.loads(read(OLD/case/'INPUTS.json'));review=json.loads(read(h/'STATIC_REVIEW.json'))
  assert pin(raw)==review['inputs'];assert c['limits']==old['limits']
  assert c['limits']=={'compiled_output_executions':0,'expected_abi_status':0,'input_bytes':1048576,'kill_seconds':3,'output_bytes':1048576,'output_fill':165,'phase_seconds':{'compile':30,'inspect':60,'prepare':60},'result_fill':165,'result_slot_bytes':16,'result_write_bytes':8,'term_seconds':3,'workspace_bytes':1048576}
  assert c['reference']==old['reference'] and c['monolithic_originals']==old['monolithic_originals']
  assert c['actual_input']==old['actual_input'] and c['installed_entry_requested'] is False
  assert c['source_commit']=='b1efa2f2371e72e2c5a8c6ee8d525d70f1e3a573' and c['retained_monolithic_input_instruction_limit']==8192
  for label,name,editsfile in [('observer','observe_compiler.py','OBSERVER_REPLACEMENTS.json'),('phase','component_phase.py','PHASE_REPLACEMENTS.json')]:
   before=read(OLD/case/name);after=read(h/name);edits=json.loads(read(h/editsfile));cursor=before.decode()
   for e in edits:
    assert cursor.count(e['before'])==e['count'];cursor=cursor.replace(e['before'],e['after'])
   assert cursor.encode()==after
   for e in reversed(edits):
    assert cursor.count(e['after'])==e['count'];cursor=cursor.replace(e['after'],e['before'])
   assert cursor.encode()==before
   bf,af=functions(before),functions(after)
   assert sorted(n for n in bf if bf[n]==af.get(n))==review[label]['unchanged_functions']
   assert pin(before)==review[label]['before'] and pin(after)==review[label]['after']
   tailpin=review[label]['complete_original_except_and_finally_tail'];tail=before[-tailpin['bytes']:]
   assert after.endswith(tail) and pin(tail)==tailpin
  for name,expected in json.loads(read(h/'OBSERVER_FILES.json'))['files'].items():read(h/name,expected)
  assert len(c['source_files'])==172
  for name,row in old['source_files'].items():assert c['source_files'][name]==row,name
  for name,row in c['source_files'].items():read(Path(c['source_root'])/name,row,row['mode'])
  actual=read(Path(c['source_root'])/c['actual_input']['path'],c['actual_input']);assert actual.count(b'fn ')==(127 if case=='original' else 128)
  for row in c['monolithic_originals'].values():read(row['path'],row,row['mode'])
  reference=read(c['reference_path'],c['reference']['expected']);read(c['reference_workspace_path'],c['reference']['expected_workspace'])
  read(c['reference_readback_path'],c['reference']['prior_data_readback']['pin'])
  build=c['build'];rawzip=read(build['capsule_path'],build['capsule_pin']);reviewraw=read(c['build_readback_path'],build['independent_readback']['pin']);br=json.loads(reviewraw)
  assert br['status']=='COMPLETE_ORIGINAL_DATA_READBACK_PASS' and br['image']==c['expected_build_image']
  assert br['source_relation']['operations']==8724 and br['source_relation']['all_1017_external_relocations_in_exact_source_call_order'] is True
  if build['capsule_path'] not in capsules:
   members={r['path']:r for r in build['members']};assert len(members)==458
   with zipfile.ZipFile(io.BytesIO(rawzip)) as z:
    assert len(z.infolist())==458 and set(z.namelist())==set(members)
    for info in z.infolist():
     item=members[info.filename];body=z.read(info);assert pin(body)==item['pin']
     assert info.external_attr>>16==int(item['mode'],8)
    for name,row in build['selected_files'].items():
     body=read(Path(c['build_root'])/name,row,row['mode']);assert body==z.read(build['member_prefix']+name)
   capsules.add(build['capsule_path'])
  for name,row in build['selected_files'].items():read(Path(c['build_root'])/name,row,row['mode'])
  declared=json.loads(read(h/'DECLARED_INPUTS.json'));assert declared['actual_source_operations']==operation_count and declared['whole_8724_self_input_requested'] is False
  reviews.append({'case':case,'inputs':pin(raw),'source_operations':operation_count,'compiler_operations':8724,'reference':pin(reference),'observer':review['observer']['after'],'phase':review['phase']['after'],'source_files':172,'limits':c['limits'],'whole_forward_inverse_and_original_tails_equal':True})
 for path,row in files.items():assert stamp(Path(path).stat(follow_symlinks=False))==row['physical'] and pin(Path(path).read_bytes())==row['pin']
 assert all(not (B/c/'attempt001').exists() for c in ('original','candidate'))
 manifest=(json.dumps(files,sort_keys=True,indent=2)+'\n').encode();(OUT/'FILES.json').write_bytes(manifest)
 result={'schema':'hepta.audit.root-inline-ordinary-shell-peer.v1','status':'TWO_COMPLETE_INPUT_SHELLS_AND_ORIGINAL_DATA_PASS','cases':reviews,'complete_files_read':len(files),'complete_bytes_read':sum(v['pin']['bytes'] for v in files.values()),'all_fresh_physical_before_after_equal':True,'complete_build_zip_members_read':458,'files_manifest':pin(manifest),'native_calls_executed_by_peer':0,'project_imports':0,'old_observations_repeated':False,'once_each_ordinary_call_may_proceed_after_separate_selector_peer':True,'installed_entry_requested':False,'whole_8724_monolithic_self_input_accepted_claimed':False,'elapsed_ns':time.monotonic_ns()-start}
 (OUT/'REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
