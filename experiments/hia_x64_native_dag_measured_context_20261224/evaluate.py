from pathlib import Path
import csv,hashlib,json,statistics,sys
p=Path(sys.argv[1]);plan=json.loads((p/'PLAN.json').read_bytes());choices={r['case']:r for r in plan['cases']}
def timing(prefix):
 files=sorted(p.glob(prefix+'-*.csv'));assert len(files)==3
 rows=[r for f in files for r in csv.DictReader(f.open())];assert len(rows)==48*21*4
 groups={}
 for r in rows:groups.setdefault(r['case'],{}).setdefault((r['round'],r['pair']),{})[int(r['arm'])]=(int(r['ns']),int(r['reps']),r['sum'])
 assert all(len(v)==21 and all(set(x)==set(range(4)) and len(set(t[1:] for t in x.values()))==1 for x in v.values()) for v in groups.values())
 return groups,{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},sum(int(r['reps']) for r in rows)
cal,cp,cc=timing('calibration');assert cp==plan['calibration_csv_sha256'] and cc==plan['actual_calibration_calls'];hold,hp,hc=timing('heldout');assert set(hold)==set(choices)==set(cal)
cs=[sum(statistics.median(x[i][0] for x in v.values()) for v in cal.values()) for i in range(4)];fixed=min(range(4),key=lambda i:(cs[i],i))
fixed_hold=[sum(x[i][0] for v in hold.values() for x in v.values()) for i in range(4)]
results=[]
for wi in range(4):
 by={};total=0;wins=ties=losses=0
 for case,pairs in hold.items():
  arm=choices[case]['selections'][wi]['profile'];pvals=list(pairs.values())
  total+=sum(x[arm][0] for x in pvals);wins+=sum(x[arm][0]<x[fixed][0] for x in pvals);ties+=sum(x[arm][0]==x[fixed][0] for x in pvals);losses+=sum(x[arm][0]>x[fixed][0] for x in pvals)
  by[case]={'arm':arm,'paired_speedup_vs_fixed':statistics.median(x[fixed][0]/x[arm][0] for x in pvals)}
 results.append({'weights':next(iter(choices.values()))['selections'][wi]['weights'],'chosen_measured_total_cpu_ns':total,'speedup_vs_each_fixed':[x/total for x in fixed_hold],'paired_vs_calibration_fixed':{'wins':wins,'ties':ties,'losses':losses},'cases':by})
report={'schema':'hepta.audit.native-x64-dag-measured-context-holdout.v1','actual_heldout_calls':hc,'actual_calibration_calls':cc,'actual_heldout_paired_groups':48*21,'calibration_best_fixed_profile':fixed,'actual_fixed_holdout_sum_cpu_ns':fixed_hold,'results':results,'actual_heldout_csv_sha256':hp,'plan_sha256':hashlib.sha256((p/'PLAN.json').read_bytes()).hexdigest(),'scope':'frozen source-context measured cost selector plus independent heldout all-arm actual outputs; selected-arm sums derived from observed actual timings, not installed selector/global NDU'}
(p/'HELDOUT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='results'},sort_keys=True))
for r in results:print({k:v for k,v in r.items() if k!='cases'})
