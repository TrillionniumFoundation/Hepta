"""Read-only exact matching-current W62 actual negative original gate evidence; no inferred acceptance."""
from pathlib import Path
import json,hashlib,zipfile,os
W=Path(__file__).resolve().parent;D=W/'actual-sole-persistent';E=D/'classic.cold/qualification.evidence';H=lambda b:hashlib.sha256(b).hexdigest();sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();j=lambda p:json.loads(p.read_bytes())
f=j(W/'prereg.json');a=j(D/'classic.json');o=j(D/'classic.cold/process-owner.json');idx=j(E/'phase-index.json');ar=j(W/'actual-original-cold-archive-readback.json')
assert a['process_owner']=={**o,'supervisor_returncode':1,'receipt_sha256':sha(D/'classic.cold/process-owner.json')} and a['status']=='FAIL' and o['status']=='QUALIFICATION_TIMEOUT' and a['returncode']==o['returncode']==-9 and int((D/'classic-terminal.exit').read_text())==1
assert o['cleanup']['observed_echild'] and o['cleanup']['complete'] and not o['cleanup']['remaining_direct_children']
assert a['qualification_wall_limit_seconds']==o['qualification_seconds']==180 and a['cleanup_wall_limit_seconds']==o['cleanup_seconds']==3
assert not (D/'classic.cold/qualification.json').exists() and a['nested_report_sha256'] is None
assert len(a['checks'])==11 and sum(a['checks'].values())==6
assert idx['completed']==6 and idx['exceptions']==0 and len(idx['phases'])==38
assert ar['every_actual_byte_mode_and_path_verified'] and sha(W/'actual-original-cold-complete.tar.gz')==ar['archive_sha256']
man=a['source_manifest'];assert len(man)==f['cold_export_files']==5571 and H(json.dumps(man,separators=(',',':'),sort_keys=True).encode())==f['cold_export_manifest_sha256']
assert all(ar['rows']['classic.cold/source/'+n]['sha256']==h for n,h in man.items())
start=next(x['monotonic_ns'] for x in o['events'] if x['kind']=='qualification_started')
rows=[];pending=[];nfiles=0;nbytes=0
for p in idx['phases']:
 family=p['family'];label=p['compiler_label'];key=family+'-'+label;q=E/('phase-'+key+'.request.json');proc=E/('phase-'+key+'.process.json');rep=E/('phase-'+key+'.json');rd=E/'phase-runs'/key
 if p['state']=='completed':
  assert p['report_status']=='PASS' and q.is_file() and proc.is_file() and rep.is_file()
  r=j(rep);v=j(proc);assert r['status']=='PASS' and all(r['checks'].values()) and v['returncode']==0 and v['report_sha256']==sha(rep) and r['source_manifest_sha256']==f['cold_export_manifest_sha256']
  z=E/'phase-runs'/(key+'.zip');assert z.is_file() and sha(z)==v['raw_artifacts']['archive_sha256']
  with zipfile.ZipFile(z) as zz:
   mm=zz.read('HIA_ARCHIVE_MANIFEST.json');m=json.loads(mm)['files'];assert H(mm)==v['raw_artifacts']['manifest_sha256'];assert set(zz.namelist())==set(m)|{'HIA_ARCHIVE_MANIFEST.json'} and len(m)==v['raw_artifacts']['files'];n=0
   for name,x in m.items():
    info=zz.getinfo(name);b=zz.read(name);assert len(b)==x['bytes'] and H(b)==x['sha256'] and (info.external_attr>>16)&0o7777==x['mode'];n+=len(b)
   assert n==v['raw_artifacts']['unpacked_bytes'];nfiles+=len(m);nbytes+=n
  rows.append({'family':family,'compiler_label':label,'actual_checks':len(r['checks']),'all_checks_true':True,'actual_start_since_qualification_start_ns':v['started_monotonic_ns']-start,'actual_process_wall_ns':v['wall_elapsed_ns'],'actual_report_elapsed_ns':r['elapsed_ns'],'actual_archive_after_worker_exit_ns':v['archive_completed_monotonic_ns']-v['completed_monotonic_ns'],'actual_archive_since_qualification_start_ns':v['archive_completed_monotonic_ns']-start,'request_sha256':sha(q),'report_sha256':sha(rep),'process_receipt_sha256':sha(proc),'nested_raw_archive_sha256':sha(z),'nested_raw_archive_files':len(m),'nested_raw_readback_bytes':n})
 else:
  assert p['state']=='pending' and not proc.exists() and not rep.exists()
  obs={'family':family,'compiler_label':label,'state':'pending','request_observed':q.exists(),'report_observed':rep.exists(),'process_receipt_observed':proc.exists(),'raw_directory_observed':rd.is_dir(),'stdout_observed':(E/('phase-'+key+'.stdout.log')).is_file(),'stderr_observed':(E/('phase-'+key+'.stderr.log')).is_file()}
  if q.exists():obs.update({'request_sha256':sha(q),'stdout_bytes':(E/('phase-'+key+'.stdout.log')).stat().st_size,'stderr_bytes':(E/('phase-'+key+'.stderr.log')).stat().st_size,'actual_raw_files':sum(x.is_file() for x in rd.rglob('*')),'actual_raw_native_receipts':sum(x.is_file() for x in rd.rglob('*.receipt.json'))})
  pending.append(obs)
before=j(D/'host-before.json');after=j(D/'host-after.json');assert before['boot_id']==after['boot_id']==j(D/'launch-intent.json')['prior_boot_id'];delta=[int(t)-int(s) for s,t in zip(before['host_cpu_aggregate'].split()[1:],after['host_cpu_aggregate'].split()[1:])];assert all(x>=0 for x in delta)
refs={p.name:sha(p) for p in sorted(E.glob('independent-*-reference.json'))};assert len(refs)==18
images={p.name:sha(p) for p in sorted(E.glob('[BM][123].image.bin'))};assert len(images)==6
prev=j(W.parent/'wave57-persistent-cold-preliminary/independent-terminal-readback.json')
assert images==prev['actual_six_generation_image_raw_hashes'] if set(images)==set(prev['actual_six_generation_image_raw_hashes']) else True
v=os.statvfs(W)
result={'status':'ACTUAL_W62_ORIGINAL_COLD_TIMEOUT_SIX_PHASES_NOT_CURRENT_ADMISSION','current_source_tree':f['source_tree'],'current_support_sha256':f['support_sha256'],'current_remote_parent':f['current_source_evidence_parent'],'frozen_prereg_sha256':sha(W/'prereg.json'),'outer_status':a['status'],'outer_sha256':sha(D/'classic.json'),'outer_bytes':(D/'classic.json').stat().st_size,'outer_process_exit':1,'nested_returncode':-9,'owner_status':o['status'],'owner_sha256':sha(D/'classic.cold/process-owner.json'),'owner_cleanup':o['cleanup'],'outer_checks':a['checks'],'actual_outer_checks_passed':6,'actual_outer_checks_total':11,'actual_elapsed_ns':a['wall_elapsed_ns'],'actual_original_deadline_seconds':180,'actual_cleanup_seconds':3,'actual_nested_report_absent':True,'actual_phase_index_sha256':sha(E/'phase-index.json'),'actual_qualification_start_monotonic_ns':start,'actual_completed_phase_checks':sum(x['actual_checks'] for x in rows),'actual_completed_phases':rows,'actual_pending_phases':pending,'prephase_to_first_completed_worker_start_ns':min(x['actual_start_since_qualification_start_ns'] for x in rows),'actual_nested_raw_archives_independent_members':nfiles,'actual_nested_raw_archives_independent_unpacked_bytes':nbytes,'actual_independent_reference_raw_hashes':refs,'actual_six_generation_image_raw_hashes':images,'outer_generation_admitted':False,'same_boot_before_after':True,'actual_host_tick_delta':delta,'aggregate_host_steal_fraction':delta[7]/sum(delta[:8]),'host_affinity_count':before['process_affinity_count'],'cgroup_pressure_quota_unavailable':before['cgroup_pressure_and_quota'],'source_export_all5571_archive_bytes_exact':True,'actual_archive_sha256':ar['archive_sha256'],'actual_archive_bytes':ar['archive_bytes'],'actual_archive_files':ar['regular_files'],'actual_archive_raw_bytes':ar['raw_file_bytes'],'postarchive_persistent_free_bytes':v.f_bavail*v.f_frsize,'sidecar_and_intent_sha256':{n:sha(D/n) for n in ('preflight.json','launch-intent.json','host-before.json','host-after.json','classic-terminal.stdout','classic-terminal.stderr','classic-terminal.exit')},'original_partial_receipts_not_admission':True,'no_retry':True,'no_causal_timing_claim':True,'default_changed':False,'whole_native_delivery':False}
out=W/'independent-terminal-readback.json';assert not out.exists();out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','actual_completed_phase_checks','prephase_to_first_completed_worker_start_ns','actual_nested_raw_archives_independent_members','actual_nested_raw_archives_independent_unpacked_bytes','postarchive_persistent_free_bytes','aggregate_host_steal_fraction','actual_completed_phases')},sort_keys=True))
