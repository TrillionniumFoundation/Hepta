"""Read actual corrected-original failed cold and compare completed evidence to original admitted #2017."""
import argparse,json,pathlib,hashlib,zipfile,stat,os
p=argparse.ArgumentParser()
for n in ('current','historical_outer','historical_nested','source','output'):p.add_argument('--'+n.replace('_','-'),type=pathlib.Path,required=True)
a=p.parse_args()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
j=json.load(a.current.open());old=json.load(a.historical_outer.open());prior=json.load(a.historical_nested.open())
assert j['status']=='FAIL' and j['returncode']==-9 and j['process_owner']['timed_out'] is True and j['process_owner']['cleanup']['observed_echild'] is True
assert j['qualification_wall_limit_seconds']==180 and j['cleanup_wall_limit_seconds']==3
assert old['status']=='COLD_SELFHOST_REPLAY_PASS' and sha(a.historical_outer)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert sha(a.historical_nested)=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010'
r=a.current.with_suffix('.cold');e=r/'qualification.evidence';pins=j['source_manifest']
assert len(pins)==5454 and all(sha(r/'source'/n)==h==sha(a.source/n) for n,h in pins.items())
assert sha(a.source/'docs/HIA_SELFHOST_CORE_SUPPORT.json')=='1fa883a4d4c65a683ab4bece16c38b233f13afe09cca700f8ecc2f843a1d1c55'
idx=json.load((e/'phase-index.json').open());assert idx['completed']==12 and idx['exceptions']==0
rows=[];checks=0;zip_members=0;raw_bytes=0
for p in sorted(e.glob('phase-*.process.json')):
 q=json.load(p.open());k=p.name.removesuffix('.process.json');report=e/(k+'.json');rep=json.load(report.open())
 assert sha(report)==q['report_sha256'] and rep['status']=='PASS'
 assert all(prior['checks'].get(n)==v and v is True for n,v in rep['checks'].items())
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
 rows.append({'family':q['family'],'label':q['compiler_label'],'phase_checks':len(rep['checks']),'phase_report_sha256':sha(report),'process_receipt_sha256':sha(p),'archive_sha256':zmeta['archive_sha256'],'archive_members':len(declared),'archive_raw_bytes':nbytes,'start_ns':q['started_monotonic_ns'],'archive_completed_ns':q['archive_completed_monotonic_ns']})
assert len(rows)==12 and checks==2978
refs={}
for p in sorted(e.glob('independent-*.json')):
 x=p.stem.removeprefix('independent-').removesuffix('-reference');k={'cli':'independent_executable_cli_reference','exports':'independent_explicit_export_reference','explicit-traps':'independent_explicit_trap_reference','names':'independent_function_name_reference','native-observer':'native_observer_reference'}.get(x,'independent_'+x.replace('-','_')+'_reference')
 assert json.load(p.open())==prior[k],x;refs[x]=sha(p)
assert len(refs)==18
ims={}
for label,g in zip(['B1','B2','B3','M1','M2','M3'],prior['generations']+prior['modified_generations']):
 h=sha(e/(label+'.image.bin'));assert h==g['produced_sha256'];ims[label]=h
event=lambda z:min(x['monotonic_ns'] for x in z['process_owner']['events'] if x['kind']=='qualification_started')
st=event(j);pst=event(old)
op=prior['qualification_scheduling']['phases']
result={'status':'CORRECTED_ORIGINAL_COLD_TIMEOUT_NO_CURRENT_ADMISSION','source_tree':'a91e3045f3651eee6e3c2403e4f7f5e81ad521d4','actual_outer_sha256':sha(a.current),'prior_original_admitted_outer_sha256':sha(a.historical_outer),'all_exact_current_source_pins_before_after':len(pins),'actual_outer_wall_seconds':j['wall_elapsed_ns']/1e9,'historical_outer_wall_seconds':old['wall_elapsed_ns']/1e9,'qualification_limit_seconds':180,'cleanup_limit_seconds':3,'returncode':-9,'cleanup_observed_ECHILD':True,'completed_phases':12,'total_original_phases':38,'phase_exceptions':0,'completed_checks_exact_prior':checks,'completed_phase_zip_members_independently_rehashed':zip_members,'completed_phase_zip_raw_bytes_independently_rehashed':raw_bytes,'phase_index_sha256':sha(e/'phase-index.json'),'all18_independent_reference_payloads_exact_prior':refs,'six_actual_generation_hashes_exact_prior':ims,'first_worker_start_seconds':(min(x['start_ns'] for x in rows)-st)/1e9,'prior_first_worker_start_seconds':(min(x['started_monotonic_ns'] for x in op)-pst)/1e9,'last_completed_archive_seconds':(max(x['archive_completed_ns'] for x in rows)-st)/1e9,'prior_last_completed_archive_seconds':(max(x['archive_completed_monotonic_ns'] for x in op)-pst)/1e9,'complete_original_nested_report_exists':(r/'qualification.json').exists(),'keyword_original_current_admission_possible':False,'current_original_cold_qualified':False,'whole_native_delivery_qualified':False,'phases':rows}
a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('phases','all18_independent_reference_payloads_exact_prior','six_actual_generation_hashes_exact_prior')},sort_keys=True))
