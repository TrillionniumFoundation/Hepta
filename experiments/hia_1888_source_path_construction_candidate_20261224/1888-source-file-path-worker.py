from pathlib import Path
from hashlib import sha256
import json,runpy,sys,time,os,subprocess,statistics
from unittest.mock import patch
from tools import hia_selfhost_contract as c
from tools import hia_selfhost_references as r
family_names=['names','scalar-casts','keyword']
expected={'names':'9281867094737334c7b5d41e02cfcf90b4af2fcf9f9e9b6b253d31397ce82e33','scalar-casts':'46247c837dbf4925d0d0e5d3bda234079ee19766f82c1f5b25b4f8e7073d4a72','keyword':'3eee4fd7d718d6cb9cd057c578f0870ec49889812c5dc703bacd3d8bafb12fc4'}
identity='ad2a7b063069a85c9de85bbaa41775e38be98788515a24f95398063c2bf38643'
if len(sys.argv)>1 and sys.argv[1]=='--child':
 family,arm,out=sys.argv[2:]
 candidate=runpy.run_path(str(Path(__file__).with_name('1888-source-file-path-candidate.py')))['candidate']
 fn=c.file_digests if arm=='original' else candidate
 t=time.monotonic_ns();p=time.process_time_ns()
 with patch.object(c,'file_digests',fn):
  report=r.produce(family)
 cpu=time.process_time_ns()-p; wall=time.monotonic_ns()-t
 assert report['source_manifest_sha256']==identity and report['reference_sha256']==expected[family]
 assert r.validate_envelope(report,family,identity)==report['reference']
 Path(out).write_text(json.dumps({'report':report,'cpu_ns':cpu,'wall_ns':wall},sort_keys=True)+'\n')
else:
 out=Path(sys.argv[1]);out.mkdir()
 rows=[]
 for pair,family in enumerate(family_names+family_names):
  order=('original','candidate') if pair%2==0 else ('candidate','original')
  row={'family':family,'pair':pair,'order':list(order)}
  for arm in order:
   dest=out/f'{pair}-{family}-{arm}.json';t=time.monotonic_ns()
   result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--child',family,arm,str(dest)],check=True,capture_output=True)
   w=time.monotonic_ns()-t; raw=dest.read_bytes(); value=json.loads(raw)
   assert value['report']['reference_sha256']==expected[family]
   row[arm]={'worker_cpu_ns':value['cpu_ns'],'worker_wall_ns':value['wall_ns'],'subprocess_wall_ns':w,'reference_sha256':value['report']['reference_sha256'],'worker_pid':value['report']['worker_pid'],'raw_sha256':sha256(raw).hexdigest()}
  assert row['original']['worker_pid']!=row['candidate']['worker_pid']
  rows.append(row)
 summary={}
 for metric in ['worker_cpu_ns','worker_wall_ns','subprocess_wall_ns']:
  ratios=[x['candidate'][metric]/x['original'][metric] for x in rows]
  summary[metric]={'median_ratio':statistics.median(ratios),'total_ratio':sum(x['candidate'][metric] for x in rows)/sum(x['original'][metric] for x in rows),'candidate_faster':sum(v<1 for v in ratios)}
 (out/'summary.json').write_text(json.dumps({'schema':'hepta.hia.dot.source-path-fresh-original-reference-pairs.v1','source_commit':'93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede','original_identity':identity,'all_actual_payloads_match_original_cold2':True,'pairs':rows,'summary':summary,'scope':'actual original fresh produce, two independent source snapshots each; concurrent other development; not whole cold'},sort_keys=True,indent=2)+'\n')
 print(json.dumps(summary))
