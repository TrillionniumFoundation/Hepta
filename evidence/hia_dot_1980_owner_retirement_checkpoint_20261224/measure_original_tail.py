from pathlib import Path
import json,hashlib,os,time,statistics
from tools.qualify_hia_selfhost import source_manifest,checkout_identity,_merge_qualification_phases
d=Path('/tmp/hia1980-postphase-diagnostic');p=Path('/tmp/hia24d-current/1953-cold.cold/qualification.json')
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='3c82d5f233f12e45a5a5dc9a1fdd125b2e5a69f757b11fd3d670cf26d84f823f'
report=json.loads(raw);e=p.parent/'qualification.evidence';idx=json.loads((e/'phase-index.json').read_bytes());assert idx['completed']==38
results=[(json.loads(Path(x['report']).read_bytes()),json.loads(Path(x['process_receipt']).read_bytes())) for x in idx['phases']]
allphase={k for f,r in results for k in f['checks']};assert len(allphase)==5076
initial={k:v for k,v in report['checks'].items() if k not in allphase}
def timed(fn):
 w=time.monotonic_ns();c=time.process_time_ns();v=fn();return v,{'cpu_ns':time.process_time_ns()-c,'wall_ns':time.monotonic_ns()-w}
rows=[]
for i in range(4):
 checks=initial.copy();phases,t=timed(lambda:_merge_qualification_phases(results,checks))
 assert checks==report['checks'] and len(phases)==38
 m,mt=timed(source_manifest);assert m==report['source_manifest']
 cid,ct=timed(checkout_identity);assert cid==report['checkout']
 encoded,jt=timed(lambda:json.dumps(report,separators=(',',':'),sort_keys=True)+'\n')
 assert encoded.encode()==raw
 out=d/('duplicate-aggregate-%d.json'%i);_,wt=timed(lambda:out.write_text(encoded));assert hashlib.sha256(out.read_bytes()).digest()==hashlib.sha256(raw).digest()
 out.unlink() # generated exact duplicate, original prior report intact
 rows.append({'iteration':i,'phase_check_merge':t,'source_manifest':mt,'checkout_identity':ct,'exact_full_report_serialization':jt,'output_write':wt})
summary={k:{metric:statistics.median(x[k][metric] for x in rows) for metric in ('cpu_ns','wall_ns')} for k in rows[0] if k!='iteration'}
(d/'report.json').write_text(json.dumps({'schema':'hepta.hia.dot.original-postphase-exact-component-diagnostic.v1','source_commit':'ab331cc2189cd0e0a201eeab8cc0508f0ffe2586','original_nested_sha256':hashlib.sha256(raw).hexdigest(),'actual_report_bytes':len(raw),'original_component_outputs_exact':True,'phase_checks':5076,'total_checks':5157,'rows':rows,'median':summary,'scope':'actual original functions and exact prior full report; same original interpreter, concurrent other development, after original qualification; not an alternate gate or end-to-end estimate'},sort_keys=True,indent=2)+'\n')
print(json.dumps(summary,sort_keys=True))
