"""Read only already-archived actual Wave21/2053/2017 cold receipts."""
import argparse,json,pathlib,hashlib,zipfile,collections,re,gzip
p=argparse.ArgumentParser();p.add_argument('--wave21',type=pathlib.Path,required=True);p.add_argument('--old-nested',type=pathlib.Path,required=True);p.add_argument('--old-outer',type=pathlib.Path,required=True);p.add_argument('--prior2053',type=pathlib.Path,required=True);p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
h=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_bytes());current=read(a.wave21/'independent-readback.json')
outer_path=a.wave21/'publish/actual-outer.json.gz';outer_bytes=gzip.decompress(outer_path.read_bytes());assert h(outer_bytes)==current['current_outer_sha256'];outer=json.loads(outer_bytes)
old=read(a.old_nested);oldouter=read(a.old_outer);assert h(a.old_nested.read_bytes())=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010'
prior=read(a.prior2053/'negative-independent-readback.json')
start=lambda j:min(x['monotonic_ns'] for x in j['process_owner']['events'] if x['kind']=='qualification_started')
s0=start(outer);s1=start(oldouter)
oldrows={(x['family'],x['compiler_label']):x for x in old['qualification_scheduling']['phases']}
priorrows={}
with zipfile.ZipFile(a.prior2053/'compact-original-terminal-receipts.zip') as z:
 for row in prior['phases']:
  n='phase-'+row['family']+'-'+row['label']+'.process.json';b=z.read(n);assert h(b)==row['process_receipt_sha256'];x=json.loads(b);priorrows[(x['family'],x['compiler_label'])]=x
def walk(x):
 if type(x) is dict:
  if {'native_elapsed_ns','wall_elapsed_ns','format','case'}<=x.keys():yield x;return
  for v in x.values():yield from walk(v)
 elif type(x) is list:
  for v in x:yield from walk(v)
rows={};refs=[];gens=[]
with zipfile.ZipFile(a.wave21/'compact-original-receipts.zip') as z:
 for r in current['phase_rows']:
  k=(r['family'],r['label']);stem='classic.cold/qualification.evidence/phase-'+'-'.join(k);b=z.read(stem+'.process.json');assert h(b)==r['process_receipt_sha256'];x=json.loads(b);report=z.read(stem+'.json');assert h(report)==r['phase_report_sha256'];y=json.loads(report)
  native=list(walk(y['observations']));group={}
  for fmt in sorted({v['format'] for v in native}):
   rr=[v for v in native if v['format']==fmt];group[fmt]={'actual_receipt_occurrences':len(rr),'native_elapsed_sum_ns':sum(v['native_elapsed_ns'] for v in rr),'native_receipt_wall_sum_ns':sum(v['wall_elapsed_ns'] for v in rr)}
  def vals(p,start_ns=None):
   out={'worker_ns':p['completed_monotonic_ns']-p['started_monotonic_ns'],'post_exit_archive_lag_ns':p['archive_completed_monotonic_ns']-p['completed_monotonic_ns']}
   if start_ns is not None:out['start_after_qualification_ns']=p['started_monotonic_ns']-start_ns
   return out
  rows['-'.join(k)]={'wave21':{**vals(x,s0),'body_ns':y['elapsed_ns'],'actual_native_occurrences_by_format':group},'historical2017':vals(oldrows[k],s1),'prior2053':vals(priorrows[k])}
 for n in z.namelist():
  if '/reference-' in n and n.endswith('.worker.json'):
   x=json.loads(z.read(n));refs.append({'family':x['family'],'actual_reference_body_after_before_snapshot_ns':x['wall_elapsed_ns'],'raw_sha256':h(z.read(n))})
 for label in ('B1','B2','B3','M1','M2','M3'):
  x=json.loads(z.read('classic.cold/qualification.evidence/'+label+'.receipt.json'));gens.append({'label':label,'wall_ns':x['wall_elapsed_ns'],'native_ns':x['native_elapsed_ns'],'produced_sha256':x['produced_sha256'] if 'produced_sha256' in x else None})
source=a.source.read_text();assert h(source.encode())=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
calls=collections.Counter();offsets=collections.Counter();dynamic=0
for fn in re.findall(r'(?ms)^fn f\d+\(.*?^end$',source):
 name=fn.split('(',1)[0].split()[1];values={}
 for line in fn.splitlines():
  m=re.match(r'  (v\d+):u64 = const\(\) \{"value":(\d+)\}',line)
  if m:values[m.group(1)]=int(m.group(2))
  if '"function":"f39"' in line:
   m=re.search(r'call\((v\d+),(v\d+)\)',line);calls[name]+=1;arg=m.group(2)
   if arg in values:offsets[values[arg]]+=1
   else:dynamic+=1
summary={p:{k:sum(v[p][k] for v in rows.values()) for k in ('worker_ns','post_exit_archive_lag_ns')} for p in ('wave21','historical2017','prior2053')}
result={'status':'READ_ONLY_ACTUAL_TRACE_PARTITION_NO_CAUSAL_SOURCE_HOST_OR_PERFORMANCE_ADOPTION','wave21_outer_sha256':current['current_outer_sha256'],'wave21_source_tree':current['source_tree'],'completed_shared_labels':len(rows),'actual_first_worker_start_after_qualification_ns':{'wave21':min(v['wave21']['start_after_qualification_ns'] for v in rows.values()),'historical2017':min(v['historical2017']['start_after_qualification_ns'] for v in rows.values()),'prior2053':int(prior['first_worker_start_seconds']*1e9)},'same11_phase_sums':summary,'actual_per_label_phase_receipts':rows,'actual_wave21_reference_worker_body_rows':refs,'actual_wave21_reference_body_sum_ns':sum(x['actual_reference_body_after_before_snapshot_ns'] for x in refs),'actual_wave21_generation_receipts':gens,'actual_wave21_generation_wall_sum_ns':sum(x['wall_ns'] for x in gens),'actual_wave21_generation_native_sum_ns':sum(x['native_ns'] for x in gens),'f39_static_call_sites':sum(calls.values()),'f39_static_caller_functions':len(calls),'f39_static_literal_header_offsets':dict(offsets),'f39_static_nonliteral_call_sites':dynamic,'f39_static_counts_not_dynamic_or_native_timing':True}
with a.output.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(summary,result['f39_static_call_sites'],sum(offsets.values()),dynamic)
