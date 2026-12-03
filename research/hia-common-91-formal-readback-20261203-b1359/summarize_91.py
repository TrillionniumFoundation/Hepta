from pathlib import Path
from hashlib import sha256
import json,zipfile,struct
R=Path('/workspace/scratch/b1359c98bba6/root-91-formal-proof')
report=json.loads((R/'ANALYSIS.json').read_text());assert report['completed']
expected={x['id']:x for x in json.loads((R/'HIA_COLD_PLAN_CATALOG.json').read_text())}
pin=lambda b:{'bytes':len(b),'sha256':sha256(b).hexdigest()}
archives=[]
with zipfile.ZipFile(R/'artifact.zip') as z:
 for n in report['physical_archives']:
  raw=z.read(n);magic,count,nodes,plan_bytes=struct.unpack_from('<8s3Q',raw)
  phase=Path(n).stem
  assert magic==b'HIAQAR01' and 0<count<=4096 and nodes==expected[phase]['node_count']
  assert raw[32:64].hex()==expected[phase]['plan_sha256']
  at=64;entries=[];prior=None
  for i in range(count):
   assert at+176<=len(raw)
   name_bytes,size=struct.unpack_from('<2Q',raw,at);want=raw[at+16:at+48]
   assert 1<=name_bytes<=128 and raw[at+48+name_bytes:at+176]==bytes(128-name_bytes)
   name=raw[at+48:at+48+name_bytes].decode('ascii')
   assert name not in ('.','..') and '/' not in name and '\\' not in name and (prior is None or prior<name)
   prior=name;at+=176;assert at+size<=len(raw);data=raw[at:at+size];at+=size
   assert sha256(data).digest()==want
   member=str(Path(n).with_suffix(''))+'/'+name
   saved=z.read(member);assert saved==data
   entries.append(dict(name=name,**pin(data)))
  assert at==len(raw) and len([e for e in entries if e['name']=='evidence.hiaqj'])==1
  phase_row=next(p for p in report['phases'] if p['phase']==phase and p['scope']=='cold')
  assert phase_row['complete_expected_records']
  archives.append(dict(phase=phase,member=n,plan_sha256=raw[32:64].hex(),plan_bytes=plan_bytes,node_count=nodes,entries=entries,**pin(raw)))
proof={'schema':'hepta.hia.91-original-phase-archive-readback.v1','qualification':False,'all_archived_files_compared_to_retained_bytes':True,'archive_count':len(archives),'archives':archives}
(R/'ARCHIVE-READBACK.json').write_text(json.dumps(proof,sort_keys=True,indent=2)+'\n')
names={v['sha256']:k.split('/')[-1] for k,v in report['tools'].items()}
roles={};phase_rows=[];vmruns=[]
vm={'1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69','86bb8987049bc6a5b6b18deddbcaecfd41f56198fd5bda1559e7ccc1610f5d42'}
for p in report['phases']:
 if p['scope']!='cold':continue
 phase_rows.append({k:p[k] for k in ('phase','complete_records','expected_node_count','complete_run_records','complete_target_elapsed_ns','complete_native_inner_elapsed_ns','complete_expected_records')})
 runs_raw=(R/p['runs_file']['name']).read_bytes();assert pin(runs_raw)=={k:p['runs_file'][k] for k in ('bytes','sha256')}
 runs=json.loads(runs_raw)
 for digest,g in p['image_groups'].items():
  a=roles.setdefault(digest,{'name':names.get(digest),'sha256':digest,'calls':0,'elapsed_ns':0,'cleanup_ns':0,'phase_count':0,'max_elapsed_ns':0,'returncodes':{}})
  a['calls']+=g['count'];a['elapsed_ns']+=g['elapsed_ns'];a['cleanup_ns']+=g['cleanup_ns'];a['phase_count']+=1;a['max_elapsed_ns']=max(a['max_elapsed_ns'],g['max_elapsed_ns'])
  for code,num in g['returncodes'].items():a['returncodes'][code]=a['returncodes'].get(code,0)+num
 for run in runs:
  if (run.get('image_origin') or {}).get('sha256') in vm:vmruns.append(dict(phase=p['phase'],**run))
roles=sorted(roles.values(),key=lambda r:r['elapsed_ns'],reverse=True)
summary={'schema':'hepta.hia.91-original-cold-receipt-cost-summary.v1','qualification':False,'native_programs_executed':0,'source_identity':report['source_identity'],'artifact':report['artifact'],'owners':report['owners'],'complete_archives':len(archives),'physical_cold_journals':report['physical_cold_journals'],'completed_phase_count':sum(p['complete_expected_records'] for p in phase_rows),'unfinished_present_phases':[p for p in phase_rows if not p['complete_expected_records']],'missing_phase_ids':sorted(set(expected)-{p['phase'] for p in phase_rows}),'roles':roles,'phases':sorted(phase_rows,key=lambda p:p['complete_target_elapsed_ns'],reverse=True),'largest_vm_calls':sorted(vmruns,key=lambda r:r['elapsed_ns'],reverse=True)[:20],'elapsed_sums_are_not_wall_time':True,'source_analysis_sha256':sha256((R/'ANALYSIS.json').read_bytes()).hexdigest(),'archive_readback_sha256':sha256((R/'ARCHIVE-READBACK.json').read_bytes()).hexdigest()}
(R/'SUMMARY.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
print(json.dumps({'archives':len(archives),'phase_count':len(phase_rows),'completed_phase_count':summary['completed_phase_count'],'unfinished':summary['unfinished_present_phases'],'roles':roles[:12],'largest_vm_calls':[{'phase':r['phase'],'index':r['index'],'elapsed_ns':r['elapsed_ns'],'input_bytes':r['source_origin']['bytes'],'returncode':r['returncode']} for r in summary['largest_vm_calls']],'summary':pin((R/'SUMMARY.json').read_bytes())},sort_keys=True))

