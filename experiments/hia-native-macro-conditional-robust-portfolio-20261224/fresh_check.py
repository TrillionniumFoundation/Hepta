from pathlib import Path
import sys,json,csv,hashlib,statistics
D,PRE,OLD,SIM=map(Path,sys.argv[1:5]);M=(1<<64)-1;sha=lambda b:hashlib.sha256(b).hexdigest()
groups=json.load(open(D/'GROUPS.json'))['groups'];old=json.load(open(OLD/'actual.json'))['actual_cases'];samples=list(csv.reader((D/'FRESH.csv').open()));assert len(samples)==302
pins=(D/'PREREGISTERED.sha256').read_text().splitlines();expected_pins=[sha((D/'PORTFOLIO.json').read_bytes()),sha((D/'SCREEN.json').read_bytes()),sha((PRE/'PORTFOLIO.json').read_bytes())];assert [x.split()[0] for x in pins]==expected_pins
# Independent exact integer oracle for actual correctness checksum and group sums.
mask=M;seed=202612242031
def mix():
 global seed
 seed=(seed+0x9e3779b97f4a7c15)&mask;z=seed;z=((z^(z>>30))*0xbf58476d1ce4e5b9)&mask;z=((z^(z>>27))*0x94d049bb133111eb)&mask;return z^(z>>31)
ins=[];boundary=[0,1,2,(1<<63)-1,1<<63,M]
for j in range(4096):
 a,b,c,d=[mix() for _ in range(4)]
 if j<36:a=boundary[j//6];b=boundary[j%6]
 ins.append((a,b,c,d))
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
 return v[r['result']]
digest=0;sums=[0]*6
for row,k in zip(old,groups):
 for inp in ins:
  v=expected(row,inp);digest=(((digest<<7)|(digest>>57))&M)^v;sums[k]=(sums[k]+v)&M
assert samples[1][0]=='correctness' and int(samples[1][1])==373*4096 and int(samples[1][2])==digest
actual={}
for row in samples[2:]:
 assert row[0]=='sample';run,g,a,order,count,cpu,wall,checksum=map(int,row[1:]);assert count==groups.count(g)*4096*12 and checksum==(sums[g]*12)&M
 assert (run,g,a) not in actual;actual[run,g,a]=(count,cpu,wall)
assert len(actual)==300

old_model=json.loads((PRE/'PORTFOLIO.json').read_bytes());rob=json.loads((D/'PORTFOLIO.json').read_bytes());screen=json.loads((D/'SCREEN.json').read_bytes());choices={
 'all_original':[0]*6,
 'all_combined':[4]*6,
 'median_train1500':next(x['chosen_arms'] for x in old_model['solutions'] if x['budget']==1500),
 'robust_train1500':next(x['chosen_arms'] for x in rob['solutions'] if x['budget']==1500),
 'screened_train1500':screen['selected_arms']}
results={}
for name,ch in choices.items():
 costs=[sum(actual[r,g,a][1] for g,a in enumerate(ch)) for r in range(10)];sizes=old_model['explicit_conservative_group_code_bytes'];results[name]={'choices':ch,'modeled_bytes':sum(sizes[g][a] for g,a in enumerate(ch)),'actual_group_sample_sum_cpu_ns':costs,'median_sum_cpu_ns':statistics.median(costs)}
baseline=results['all_combined']['actual_group_sample_sum_cpu_ns']
for name,r in results.items():
 r['fresh_wins_vs_combined']=sum(a<b for a,b in zip(r['actual_group_sample_sum_cpu_ns'],baseline));r['paired_ratio_vs_combined_median']=statistics.median(a/b for a,b in zip(r['actual_group_sample_sum_cpu_ns'],baseline))
out={'schema':'hepta.audit.native-robust-macro-fresh-holdout.v1','preregistered_model_hashes':expected_pins,'actual_independent_correctness_rows':373*4096,'actual_native_five_way_correctness_calls':373*4096*5,'actual_group_samples':len(actual),'actual_total_timed_calls':sum(x[0] for x in actual.values()),'fresh_seed':202612242031,'policies':results,'scope':'fresh independent input/time replay of fixed preregistered policies, group sum of measured sample CPU, not separately composed physical portfolio runtime or hard reservation'}
(D/'FRESH_REPORT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
