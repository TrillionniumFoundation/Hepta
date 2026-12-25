"""Read existing exact raw original phase receipts; no new run or timing."""
import argparse,hashlib,json,zipfile,pathlib
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def records(z):
 out={}
 for f in z.namelist():
  if f.endswith('.process.json'):
   x=json.loads(z.read(f))
   out[x['family']+'-'+x['compiler_label']]=x
 return out
def nsvals(r):
 return {'child_wall_ns':r['completed_monotonic_ns']-r['started_monotonic_ns'],
 'post_child_to_archive_complete_ns':r['archive_completed_monotonic_ns']-r['completed_monotonic_ns'],
 'archive_raw_bytes':r['raw_artifacts']['unpacked_bytes']}
def summary(records):
 rows=sorted(records.values(),key=lambda r:r['archive_completed_monotonic_ns']);upper=0;previous=0
 for r in rows:
  # One archive lane; it could not have started before both the child
  # finished and preceding (included) archive completed. Other omitted
  # archives can only further lower the true available interval.
  upper+=r['archive_completed_monotonic_ns']-max(previous,r['completed_monotonic_ns']);previous=r['archive_completed_monotonic_ns']
 vals=[nsvals(r) for r in rows]
 return {'phase_count':len(rows),**{k:sum(row[k] for row in vals) for k in vals[0]},
 'archive_execution_wall_sum_upper_bound_ns':upper,'upper_bound_includes_validation_queue_and_other_residual':True}
def diff_table(current,old,keyword):
 return {name:{'current_2053':nsvals(current[name]),'old_2017':nsvals(old[name]),'keyword_1999':nsvals(keyword[name]) if name in keyword else None} for name in sorted(current)}
def run(a):
 root=read(a.current_readback)
 with zipfile.ZipFile(a.current_zip) as z:
  current={}
  for d in root['phases']:
   name=d['family']+'-'+d['label'];raw=z.read('phase-'+name+'.process.json')
   assert sha(raw)==d['process_receipt_sha256'];current[name]=json.loads(raw)
  counts={}
  for label in ('original','modified'):
   phase=json.loads(z.read('phase-chain-'+label+'.json'))['observations'];parts={}
   for side in ('chain','allocator'):
    cases=phase[side][0]['report']['cases'];source_ops=sum(sum(line.startswith('  ') and ' = ' in line for line in c['case']['source'].splitlines()) for c in cases)
    parts[side]={'cases':len(cases),'source_instruction_rows':source_ops,'actual_direct_build_receipts':sum('independent_direct_build' in c or 'independent_direct_object_build' in c for c in cases)}
   counts[label]=parts
 assert sha(a.old_nested.read_bytes())=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010'
 old={x['family']+'-'+x['compiler_label']:x for x in read(a.old_nested)['qualification_scheduling']['phases']}
 custody=read(a.keyword_custody);assert sha(a.keyword_zip.read_bytes())==custody['archive_sha256']
 with zipfile.ZipFile(a.keyword_zip) as z:
  assert set(z.namelist())==set(custody['files']) and len(z.namelist())==len(custody['files'])
  for name in z.namelist():
   b=z.read(name);assert len(b)==custody['files'][name]['bytes'] and sha(b)==custody['files'][name]['sha256']
  keyword=records(z);activity={}
  for p in z.namelist():
   if not p.endswith('.activity.json'):continue
   x=json.loads(z.read(p));e={r['stage']:r['monotonic_ns'] for r in x['events']}
   if 'archive_complete' not in e:continue
   activity[x['family']+'-'+x['compiler_label']]={'worker_prep_ns':e['child_started']-e['worker_started'],'child_interval_ns':e['native_finished']-e['child_started'],'post_exit_validation_ns':e['archive_wait']-e['native_finished'],'archive_queue_wait_ns':e['archive_started']-e['archive_wait'],'archive_execution_ns':e['archive_complete']-e['archive_started']}
 count=len(current);assert count==12 and len(old)==38 and len(keyword)==32 and len(activity)==32
 c10={n:current[n] for n in current if n in keyword};o10={n:old[n] for n in c10};k10={n:keyword[n] for n in c10}
 exports=read(a.exports_reference)['reference']['programs'];export_rows=[]
 for x in exports:
  source=x['source'];assert sha(source.encode())==x['source_sha256']
  funcs=sum(line.startswith('fn ') for line in source.splitlines());ops=sum(line.startswith('  ') and ' = ' in line for line in source.splitlines())
  export_rows.append({'program':x['name'],'source_sha256':x['source_sha256'],'actual_vm_calls':len(x['calls']),'source_function_rows':funcs,'source_instruction_rows':ops,'minimum_local_static_instruction_checks_per_fresh_full_verify':ops*len(x['calls'])})
 return {'scope':'read_only_existing_actual_receipts_no_new_qualification_or_timing','current_2053_source_tree':root['source_tree'],'current_2053_compact_zip_sha256':sha(a.current_zip.read_bytes()),'current_2053_readback_sha256':sha(a.current_readback.read_bytes()),'old_2017_nested_sha256':sha(a.old_nested.read_bytes()),'keyword_1999_compact_zip_sha256':sha(a.keyword_zip.read_bytes()),'keyword_1999_compact_verified_members':len(custody['files']),'phase_table':diff_table(current,old,keyword),'summaries':{'current_2053_12':summary(current),'old_2017_same12':summary({n:old[n] for n in current}),'current_2053_same10':summary(c10),'old_2017_same10':summary(o10),'keyword_1999_same10':summary(k10),'keyword_1999_all32':summary(keyword),'old_2017_all38':summary(old)},'keyword_1999_exact_activity':activity,'keyword_1999_activity_sums':{k:sum(r[k] for r in activity.values()) for k in next(iter(activity.values()))},'chain_actual_source_counts':counts,'export_actual_source_counts':export_rows,'export_reference_raw_sha256':sha(a.exports_reference.read_bytes()),'export_minimum_repeated_static_instruction_checks':sum(x['minimum_local_static_instruction_checks_per_fresh_full_verify'] for x in export_rows),'source_scope_correction':'Current phase before validated_snapshot with metadata; after source_manifest is fresh content read only. Current reference produce both before/after complete validated snapshots. No change or skip proposed.','no_causal_source_attribution_or_speed_claim':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--current-readback',type=pathlib.Path,required=True);p.add_argument('--current-zip',type=pathlib.Path,required=True);p.add_argument('--old-nested',type=pathlib.Path,required=True);p.add_argument('--keyword-zip',type=pathlib.Path,required=True);p.add_argument('--keyword-custody',type=pathlib.Path,required=True);p.add_argument('--exports-reference',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
 with a.output.open('x') as f:json.dump(run(a),f,sort_keys=True,indent=2);f.write('\n')
