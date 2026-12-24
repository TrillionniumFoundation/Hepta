from pathlib import Path
from hashlib import sha256
import json,runpy,time,statistics,sys,os
from unittest.mock import patch
from tools import hia_selfhost_contract as c
candidate=runpy.run_path(str(Path(__file__).with_name('1888-source-file-path-candidate.py')))['candidate']
original=c.file_digests
def observe(fn):
 with patch.object(c,'file_digests',fn):
  t=time.monotonic_ns();p=time.process_time_ns()
  result=c.validated_snapshot()
  cpu=time.process_time_ns()-p; wall=time.monotonic_ns()-t
 return result, {'cpu_ns':cpu,'wall_ns':wall}
ref,_=observe(original);assert observe(candidate)[0]==ref
rows=[]
for i in range(12):
 order=(original,candidate) if i%2==0 else (candidate,original)
 row={'pair':i,'order':['original' if f is original else 'candidate' for f in order]}
 for f in order:
  got,elapsed=observe(f);assert got==ref
  row['original' if f is original else 'candidate']=elapsed
 rows.append(row)
summary={}
for metric in ['cpu_ns','wall_ns']:
 ratios=[r['candidate'][metric]/r['original'][metric] for r in rows]
 summary[metric]={'median_ratio':statistics.median(ratios),'total_ratio':sum(r['candidate'][metric] for r in rows)/sum(r['original'][metric] for r in rows),'candidate_faster':sum(r<1 for r in ratios)}
out={'schema':'hepta.hia.dot.source-file-path-projection-paired.v1','source_commit':'93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede','actual_source_files':len(ref[1]),'contract_sha256':ref[1][c.CONTRACT_PATH],'paired_measurements':rows,'summary':summary,'all_snapshots_exact':True,'full_cold_qualified':False,'scope':'same interpreter, real exact source, unchanged scan and Path.read_bytes, concurrent unrelated development tasks; timing diagnostic not exclusive'}
Path(sys.argv[1]).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps(summary))
