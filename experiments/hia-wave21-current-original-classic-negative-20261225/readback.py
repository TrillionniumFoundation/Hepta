"""Independent readback of terminal Wave21 actual original cold; accepts no late or missing report."""
import argparse,hashlib,json,pathlib,stat,zipfile
p=argparse.ArgumentParser()
for n in ('current','historical_outer','historical_nested','source','output'):p.add_argument('--'+n.replace('_','-'),type=pathlib.Path,required=True)
a=p.parse_args();sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();read=lambda p:json.loads(p.read_bytes())
j=read(a.current);old=read(a.historical_outer);prior=read(a.historical_nested)
assert old['status']=='COLD_SELFHOST_REPLAY_PASS' and sha(a.historical_outer)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert sha(a.historical_nested)=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010'
assert j['qualification_wall_limit_seconds']==180 and j['cleanup_wall_limit_seconds']==3
r=a.current.with_suffix('.cold');e=r/'qualification.evidence';pins=j['source_manifest'];assert len(pins)==5497
assert hashlib.sha256(json.dumps(pins,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90'
assert all(sha(r/'source'/n)==x==sha(a.source/n) for n,x in pins.items())
owner=j['process_owner'];actual_owner=read(r/'process-owner.json');cleanup=owner.get('cleanup',{})
assert sha(a.source/'docs/HIA_SELFHOST_CORE_SUPPORT.json')=='bea82e6831c3848170f0a03f6bb34b15e68e938859b5b05d16fb7f6edd2c2ddd'
idx=read(e/'phase-index.json') if (e/'phase-index.json').is_file() else None
completed={(x['family'],x['compiler_label']) for x in idx['phases'] if x['state']=='completed'} if idx else set()
rows=[];checks=0;zip_members=0;raw_bytes=0;nonmatches=[]
for path in sorted(e.glob('phase-*.process.json')):
 q=read(path);key=(q['family'],q['compiler_label'])
 if key not in completed:continue
 stem=path.name.removesuffix('.process.json');repfile=e/(stem+'.json');rep=read(repfile)
 assert sha(repfile)==q['report_sha256'] and rep['worker_pid']==q['worker_pid']
 differing={n:v for n,v in rep['checks'].items() if prior['checks'].get(n)!=v}
 if differing:nonmatches.append({'label':list(key),'checks':differing})
 checks+=len(rep['checks']);zmeta=q['raw_artifacts'];zpath=pathlib.Path(zmeta['archive']);assert sha(zpath)==zmeta['archive_sha256'] and zpath.stat().st_size==zmeta['packed_bytes']
 with zipfile.ZipFile(zpath) as z:
  zmanifest=z.read('HIA_ARCHIVE_MANIFEST.json');assert hashlib.sha256(zmanifest).hexdigest()==zmeta['manifest_sha256']
  declared=json.loads(zmanifest)['files'];assert set(z.namelist())==set(declared)|{'HIA_ARCHIVE_MANIFEST.json'} and len(declared)==zmeta['files']
  nbytes=0
  for n,v in declared.items():
   zi=z.getinfo(n);assert zi.file_size==v['bytes'] and stat.S_IMODE(zi.external_attr>>16)==v['mode']
   with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==v['sha256']
   nbytes+=zi.file_size
  assert nbytes==zmeta['unpacked_bytes']
 zip_members+=len(declared);raw_bytes+=nbytes
 rows.append({'family':q['family'],'label':q['compiler_label'],'report_status':rep['status'],'phase_checks':len(rep['checks']),'checks_true':sum(v is True for v in rep['checks'].values()),'phase_report_sha256':sha(repfile),'process_receipt_sha256':sha(path),'archive_sha256':zmeta['archive_sha256'],'archive_members':len(declared),'archive_raw_bytes':nbytes,'start_ns':q['started_monotonic_ns'],'worker_completed_ns':q['completed_monotonic_ns'],'archive_completed_ns':q['archive_completed_monotonic_ns']})
assert len(rows)==len(completed)
refs={}
for path in sorted(e.glob('independent-*.json')):
 name=path.stem.removeprefix('independent-').removesuffix('-reference');key={'cli':'independent_executable_cli_reference','exports':'independent_explicit_export_reference','explicit-traps':'independent_explicit_trap_reference','names':'independent_function_name_reference','native-observer':'native_observer_reference'}.get(name,'independent_'+name.replace('-','_')+'_reference')
 refs[name]={'sha256':sha(path),'matches_historical_payload':read(path)==prior.get(key)}
ims={}
for label,g in zip(['B1','B2','B3','M1','M2','M3'],prior['generations']+prior['modified_generations']):
 q=e/(label+'.image.bin')
 if q.is_file():ims[label]={'sha256':sha(q),'matches_historical_produced_bytes':sha(q)==g['produced_sha256']}
nested=r/'qualification.json';actual_nested=None
if j['status']=='COLD_SELFHOST_REPLAY_PASS':
 assert all(j['checks'].values()) and len(j['checks'])==11 and owner['exit_observed_before_deadline'] and not owner['timed_out'] and cleanup['complete'] and nested.is_file()
 assert sha(nested)==j['nested_report_sha256'];n=read(nested);assert n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(n['checks'].values()) and n['source_manifest']==pins
 assert len(rows)==38 and idx['exceptions']==0
 actual_nested={'sha256':sha(nested),'checks':len(n['checks']),'checks_passed':sum(n['checks'].values()),'exact_current_manifest':True}
else:assert j['status']=='FAIL'
result={'status':'ORIGINAL_MATCHING_CURRENT_CLASSIC_COLD_ACTUAL_PASS' if actual_nested else 'ORIGINAL_MATCHING_CURRENT_CLASSIC_COLD_ACTUAL_FAIL_NO_ADMISSION','source_tree':'bd681547c4ae5c22ce911c5cc77cce1fdb72931d','current_outer_sha256':sha(a.current),'current_actual_status':j['status'],'actual_outer_checks':j['checks'],'actual_owner_raw_sha256':sha(r/'process-owner.json'),'owner_returncode':j['returncode'],'owner_timed_out':owner.get('timed_out'),'owner_cleanup_complete':cleanup.get('complete'),'owner_observed_echild':cleanup.get('observed_echild'),'owner_limit_seconds':180,'cleanup_limit_seconds':3,'actual_outer_wall_seconds':j['wall_elapsed_ns']/1e9,'source_manifest_count':len(pins),'source_manifest_sha256':'7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90','actual_source_bytes_and_origin_reverified':True,'actual_phase_index_sha256':sha(e/'phase-index.json') if idx else None,'actual_phase_index_completed':idx['completed'] if idx else None,'actual_phase_exceptions':idx['exceptions'] if idx else None,'actual_completed_phase_count':len(rows),'actual_completed_phase_checks':checks,'completed_phase_archive_members_independently_rehashed':zip_members,'completed_phase_archive_raw_bytes_independently_rehashed':raw_bytes,'completed_phase_checks_nonmatching_historical':nonmatches,'actual_independent_reference_payloads':refs,'actual_generation_image_bytes':ims,'actual_nested_admitted':actual_nested,'nested_file_exists':nested.is_file(),'whole_native_delivery_qualified':False,'phase_rows':rows}
with a.output.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('phase_rows','actual_independent_reference_payloads','actual_generation_image_bytes')},sort_keys=True))
