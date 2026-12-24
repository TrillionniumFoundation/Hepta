from pathlib import Path
import json,hashlib,tarfile,collections,zipfile
P=Path('/tmp/hia-keyword-1999-exact-1224');E=Path('/tmp/hia24d-current/1999-keyword.evidence');C=Path('/tmp/hia24d-current/1999-cold.cold');old=Path('/tmp/hia-keyword-missing-six-1953-1224/observed/candidate/preflight.json');A=Path('/workspace/scratch/686d2b155c4e/hia-1702-cold-raw/1953-keyword-complete.tar.gz')
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest();encode=lambda x:json.dumps(x,sort_keys=True,indent=2).encode()+b'\n'
x,y=read(old),read(P/'preflight.json')
def totals(v):
 r=v['old_phase_activity'];d=[z for z in r if z['state']=='completed'];return {'first_child_ns':min(z['events_from_outer_start_ns']['child_started'] for z in r if 'child_started'in z['events_from_outer_start_ns']),'last_archive_ns':max(z['events_from_outer_start_ns']['archive_complete'] for z in d),'worker_wall_sum_ns':sum(z['worker_wall_ns'] for z in d),'body_sum_ns':sum(z['phase_body_ns'] for z in d),'archive_wall_sum_ns':sum(z['events_from_outer_start_ns']['archive_complete']-z['events_from_outer_start_ns']['archive_started'] for z in d),'reference_worker_body_wall_sum_ns':sum(z['wall_elapsed_ns'] for z in v['reference_records'].values()),'generation_native_sum_ns':sum(c['native_elapsed_ns'] for g in v['generation_records'] for c in g['native_calls']),'generation_receipt_wall_sum_ns':sum(c['wall_elapsed_ns'] for g in v['generation_records'] for c in g['native_calls']),'missing':[z for z in r if z['state']=='pending']}
# Compare actual historic/current name reference bytes and classify exactly two timing fields.
name=None;old_mtime={};wanted=['process-owner.json.request.json','modified-selfhost.hepta','independent-core-reference.json','independent-keyword-names-reference.json','independent-native-observer-reference.json','B1.generation.json','B2.generation.json','B3.generation.json','M1.generation.json','M2.generation.json','M3.generation.json','native-observer-build.json','short-workspace.receipt.json','initialization/observer-request.json','initialization/observations.json','initialization/qualification.json']
with tarfile.open(A,'r|gz') as a:
 for m in a:
  if not m.isfile():continue
  rel=m.name.removeprefix('./')
  if rel.startswith('1953-keyword.evidence/'):rel=rel.split('/',1)[1]
  if rel in wanted or rel.startswith('reference-') and rel.endswith('.worker.json'):old_mtime[rel]=m.mtime
  if rel=='independent-keyword-names-oracle-reference.json':name=json.load(a.extractfile(m))
assert name is not None;current_name=read(E/'independent-keyword-names-oracle-reference.json');timing={}
for k in ('started_ns','completed_ns'):
 timing[k]=[name['component_reference'].pop(k),current_name['component_reference'].pop(k)]
assert name==current_name
assert all(a['bundle_sha256']==b['bundle_sha256'] and a['components']==b['components'] and [(i['input_sha256'],i['output_sha256']) for i in a['native_calls']]==[(i['input_sha256'],i['output_sha256']) for i in b['native_calls']] for a,b in zip(x['generation_records'],y['generation_records'],strict=True));assert all(a['payload_value_sha256']==y['reference_records'][k]['payload_value_sha256'] for k,a in x['reference_records'].items() if k!='names')
base=(E/'process-owner.json.request.json').stat().st_mtime_ns;mtimes={k:(E/k).stat().st_mtime_ns-base for k in wanted};mtimes.update({str(f.relative_to(E)):f.stat().st_mtime_ns-base for f in E.glob('reference-*.worker.json')});old_offsets={k:(v-old_mtime['process-owner.json.request.json'])*1_000_000_000 for k,v in old_mtime.items()}
# Per-worker actual builder wall excludes first validated snapshot/import/launch, includes after source snapshot. Output mtime only reconstructs approximate active body, not fresh process starts.
refs={k:{'prior_worker_wall_ns':x['reference_records'][k]['wall_elapsed_ns'],'current_worker_wall_ns':v['wall_elapsed_ns'],'current_builder_epilogue_file_mtime_from_owner_request_ns':mtimes['reference-'+k+'.worker.json'],'current_approx_builder_start_from_owner_request_ns':mtimes['reference-'+k+'.worker.json']-v['wall_elapsed_ns']} for k,v in y['reference_records'].items()}
start=read(C/'process-owner.json.request.json')['started_ns'];classic={}
for f in (C/'qualification.evidence').glob('phase-*.process.json'):
 r=read(f);rep=read(f.with_name(f.name.replace('.process.json','.json')));classic[r['family']+'-'+r['compiler_label']]={'worker_wall_ns':r['wall_elapsed_ns'],'body_ns':rep['elapsed_ns'],'start_ns':r['started_monotonic_ns']-start,'archive_completed_ns':r['archive_completed_monotonic_ns']-start}
assert len(classic)==38
by_family={};groups=collections.defaultdict(lambda:{'calls':0,'native_ns':0,'wall_ns':0,'workspace_bytes_sum':0,'workspace_positive_calls':0,'workspace_1MiB_calls':0});archive_custody=[]
for r in y['old_phase_activity']:
 if r['state']!='completed':continue
 n=r['family']+'-'+r['label'];f=E/'phase-runs'/(n+'.zip');receipt=read(E/('phase-'+n+'.process.json'));assert sha(f.read_bytes())==r['archive_sha256']==receipt['raw_artifacts']['archive_sha256']
 with zipfile.ZipFile(f) as z:
  m=z.read('HIA_ARCHIVE_MANIFEST.json');assert sha(m)==receipt['raw_artifacts']['manifest_sha256'];manifest=json.loads(m);assert len(manifest['files'])==receipt['raw_artifacts']['files'] and manifest['unpacked_bytes']==receipt['raw_artifacts']['unpacked_bytes']
  for name in z.namelist():
   if not name.endswith('.receipt.json'):continue
   v=json.loads(z.read(name));
   if type(v.get('native_elapsed_ns')) is not int:continue
   fmt=v.get('format','unknown');g=groups[fmt];w=v.get('limits',{}).get('workspace_bytes',0);g['calls']+=1;g['native_ns']+=v['native_elapsed_ns'];g['wall_ns']+=v.get('wall_elapsed_ns',0);g['workspace_bytes_sum']+=w;g['workspace_positive_calls']+=int(w>0);g['workspace_1MiB_calls']+=int(w==1<<20)
 archive_custody.append({'phase':n,'sha256':r['archive_sha256'],'manifest_sha256':sha(m),'member_count':len(manifest['files']),'unpacked_bytes':manifest['unpacked_bytes']})
 by_family[n]={'keyword_worker_wall_ns':r['worker_wall_ns'],'keyword_body_ns':r['phase_body_ns'],'classic':classic[n]}
res={'old_keyword':totals(x),'current_keyword':totals(y),'current_classic':{'first_worker_ns':min(v['start_ns'] for v in classic.values()),'last_archive_ns':max(v['archive_completed_ns'] for v in classic.values()),'worker_wall_sum_ns':sum(v['worker_wall_ns'] for v in classic.values()),'all_38':classic},'reference_body_and_approx_file_timing':refs,'prior_file_mtime_offsets_ns_coarse_seconds':old_offsets,'current_file_mtime_offsets_ns':mtimes,'file_mtime_scope':'relative file writes, not exact process/CPU or owner monotonic. Prior tar times second resolution. Current builder start approximate from end mtime less reported worker interval includes final serialization uncertainty.','complete_phase_comparison':by_family,'archived_phase_exact_container_and_manifest_readback':archive_custody,'current_32_direct_receipt_groups':dict(groups),'all_generation_input_output_images_equal_old':True,'all_reference_payloads_equal_old_except_names_two_timing_fields':timing,'authority':'DENY_ALL','original_full_keyword_qualified':False}
(P/'timing-and-custody.json').write_bytes(encode(res));print(res['current_32_direct_receipt_groups']);print('archives',len(archive_custody),sum(a['member_count'] for a in archive_custody))
