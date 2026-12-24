from pathlib import Path
import csv,json,statistics,hashlib,sys
D=Path(sys.argv[1]);M=(1<<64)-1;rows=json.load(open(D/'REPORT.json'))['cases']['1'];assert len(rows)==57
seed=202612242045
def mix():
 global seed
 seed=(seed+0x9e3779b97f4a7c15)&M;z=seed;z=((z^(z>>30))*0xbf58476d1ce4e5b9)&M;z=((z^(z>>27))*0x94d049bb133111eb)&M;return z^(z>>31)
inputs=[];boundary=[0,1,2,(1<<63)-1,1<<63,M]
for j in range(4096):
 a,b,c,d=[mix() for _ in range(4)]
 if j<36:a=boundary[j//6];b=boundary[j%6]
 inputs.append((a,b,c,d))
def expected(r,v):
 v=list(v)
 for op,a,b,c,d in r['ops']:
  a,b,c,d=v[a],v[b],v[c],v[d]
  if op==1:x=a+b
  elif op==2:x=a-b
  elif op==3:x=a*b
  elif op==4:x=a&b
  elif op==5:x=a|b
  elif op==6:x=a^b
  elif op==7:x=c if a<b else d
  else:x=c if (a^(1<<63))<(b^(1<<63)) else d
  v.append(x&M)
 return v[r['ret']]
digest=0;acc=0
for r in rows:
 for v in inputs:
  want=expected(r,v);digest=(((digest<<7)|(digest>>57))&M)^want;acc=(acc+want)&M
lines=list(csv.reader((D/'RUN.csv').open()));assert len(lines)==34 and int(lines[1][1])==57*4096 and int(lines[1][2])==digest
samples=[]
for rec in lines[2:]:
 assert rec[0]=='sample';run,arm,order,cpu,wall,sum_=map(int,rec[1:]);assert sum_==(acc*24)&M;samples.append({'run':run,'arm':arm,'order':order,'cpu_ns':cpu,'wall_ns':wall,'checksum':sum_})
per=57*4096*24;stats={};m={(s['run'],s['arm']):s['cpu_ns'] for s in samples}
for a,name in enumerate(['sysv_original_stack','sysv_dense_stack','ms_original_stack','ms_dense_stack']):
 v=[s for s in samples if s['arm']==a];stats[name]={'median_cpu_ns_per_call':statistics.median(s['cpu_ns']/per for s in v),'median_wall_ns_per_call':statistics.median(s['wall_ns']/per for s in v)}
pairs={}
for k,old,new in [('sysv',0,1),('ms',2,3)]:
 pairs[k]={'dense_wins':sum(m[r,new]<m[r,old] for r in range(8)),'median_old_over_new_ratio':statistics.median(m[r,old]/m[r,new] for r in range(8))}
out={'schema':'hepta.audit.native-x64-dense-home-stack-benchmark.v1','actual_correctness_calls':57*4096*4,'independent_oracle_rows':57*4096,'actual_timed_calls':per*32,'samples':samples,'stats':stats,'paired':pairs,'scope':'same57 raw descriptor graphs and each distinct ABI, original vs dense private stack on shared Linux CPU; no Windows execution/whole compiler claim','report_sha256':hashlib.sha256((D/'REPORT.json').read_bytes()).hexdigest()}
(D/'BENCH.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(stats,pairs)
