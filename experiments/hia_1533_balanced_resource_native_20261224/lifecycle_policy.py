"""Finite measured resource-strategy lifecycle decisions, not NDU deployment."""
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,math,statistics,sys
meas_path,model_path,proof_cost_path,out=map(Path,sys.argv[1:5])
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(meas_path)=='6d70c174ca230cde2a81097e2cd1d068f909e86d09a445b82246a1ac674b8c59'
assert sha(model_path)=='8b1c4aac044dff5ca299668cf8a0573b2f4b61f72492eca08351936e4ebd026c'
assert sha(proof_cost_path)=='0018345f7a5bc168365a8848f4e1793b78d4b46a51031e66651aba31af20e07c'
m=json.loads(meas_path.read_bytes());model=json.loads(model_path.read_bytes());pc=json.loads(proof_cost_path.read_bytes())
assert m['status']=='ACTUAL_NATIVE_BOUNDED_COMPARISON_COMPLETE'
assert model['measured_report_sha256']==m['report_sha256']
obs=m['observations'];assert model['actual_object_sha256']==obs['balanced16']['artifact']['obj_sha256']
assert model['actual_text_sha256']==obs['balanced16']['artifact']['text_sha256']
assert model['all_mutations_refused'] and model['existing_decoder_unmodified']
def encode(x):return {'num':x.numerator,'den':x.denominator,'approx':float(x)}
def delta(workload,candidate,baseline='incumbent',metric='cpu_ns'):
 t=m['timing'][workload];n=t['calls_per_round']
 a={s['round']:s[metric] for s in t['arm_samples'][baseline]};b={s['round']:s[metric] for s in t['arm_samples'][candidate]}
 assert set(a)==set(b)==set(range(9)) and n==32768
 return [F(a[i]-b[i],n) for i in range(9)]
def break_even(cost,saving):
 # strict improvement threshold, not weakly equal utility.
 return None if saving<=0 else int(F(cost)//saving)+1
def mean_mix(p,u,v):return p*u+(1-p)*v
results={}
for name in ('balanced16','balanced8','balanced4'):
 u=delta('uniform_valid',name);v=delta('quarter_invalid',name)
 uw=delta('uniform_valid',name,metric='wall_ns');vw=delta('quarter_invalid',name,metric='wall_ns')
 inc=obs['incumbent'];candidate=obs[name]
 cold=candidate['native_compile_elapsed_ns']-inc['native_compile_elapsed_ns']
 warm=candidate['native_compile_elapsed_ns']
 text=candidate['artifact']['text_bytes']-inc['artifact']['text_bytes']
 eligible=name=='balanced16'
 rows=[]
 for tenth in range(11):
  p=F(tenth,10)
  med=mean_mix(p,statistics.median(u),statistics.median(v))
  # No assumed correlation between separate workload campaigns: robust
  # empirical rectangle minimum covers every observed cross-combination.
  low=mean_mix(p,min(u),min(v))
  assert low==min(mean_mix(p,a,b) for a in u for b in v)
  wallmed=mean_mix(p,statistics.median(uw),statistics.median(vw))
  walllow=mean_mix(p,min(uw),min(vw))
  assert walllow==min(mean_mix(p,a,b) for a in uw for b in vw)
  rows.append({'uniform_fraction':encode(p),'paired_median_saving_ns':encode(med),'empirical_rectangle_floor_ns':encode(low),
       'cold_both_compile_median_threshold_calls':break_even(cold,med),'cold_both_compile_robust_threshold_calls':break_even(cold,low),
       'warm_incumbent_candidate_compile_median_threshold_calls':break_even(warm,med),'warm_incumbent_candidate_compile_robust_threshold_calls':break_even(warm,low),
       'wall_median_saving_ns':encode(wallmed),'wall_empirical_rectangle_floor_ns':encode(walllow),
       'wall_cold_threshold_calls':break_even(cold,walllow),'wall_warm_threshold_calls':break_even(warm,walllow)})
 threshold=None
 if min(u)>0 and min(v)<=0:threshold=encode(-min(v)/(min(u)-min(v)))
 results[name]={'finite_exact_object_model_available':eligible,'additional_text_bytes':text,'candidate_compile_elapsed_cost_ns':warm,
    'incremental_cold_compile_cost_ns':cold,'uniform_paired_savings_ns':[encode(x) for x in u],'mixed_paired_savings_ns':[encode(x) for x in v],
    'positive_empirical_saving_requires_uniform_fraction_strictly_above':threshold,'rows':rows}
# For any declared additional cost K>=0 and byte budget, a bounded
# empirical robust candidate is only eligible if the object itself has
# the relevant model and N*d > C+K. This is a deterministic finite rule,
# not an inference that unobserved hardware or programs obey these times.
scenarios=[]
for p in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
 u=delta('uniform_valid','balanced16',metric='wall_ns');v=delta('quarter_invalid','balanced16',metric='wall_ns')
 lower=mean_mix(p,min(u),min(v));c=obs['balanced16']['native_compile_elapsed_ns']
 for horizon in (10000,100000,1000000,10000000):
  for extra in (0,100_000_000,1_000_000_000):
   for budget in (0,7500,10000):
    choose=budget>=results['balanced16']['additional_text_bytes'] and horizon*lower>c+extra
    scenarios.append({'uniform_fraction':encode(p),'horizon_calls':horizon,'unpriced_cost_assumption_ns':extra,
       'additional_text_budget_bytes':budget,'empirical_worst_case_net_ns':encode(horizon*lower-c-extra),
       'finite_diagnostic_choice':'balanced16' if choose else 'incumbent','production_activation':False})
report={'schema':'hepta.audit.resource-lifecycle-selection.v1','measured_input_sha256':sha(meas_path),'exact_leaf16_model_sha256':sha(model_path),'separate_model_cost_sha256':sha(proof_cost_path),
 'definition':'strict empirical robust threshold N*min wall savings > actual elapsed compile cost + separately specified nonnegative costs; exact finite observations only',
 'cpu_comparison_scope':'paired CPU savings combined with compile elapsed at equal weights is an explicit proxy; wall fields and scenarios use consistent elapsed-time metric',
 'paired_rounds_per_workload':9,'cross_combination_floor':'min over all 81 independently paired workload outcomes for each mixture',
 'different_host_model_cost_not_netted':True,'results':results,'scenarios':scenarios,
 'no_production_adoption':True,'unseen_hardware_or_new_program_generalization':False}
out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
r=results['balanced16']
for row in r['rows'][::2]:
 print(row['uniform_fraction']['approx'],row['paired_median_saving_ns']['approx'],row['empirical_rectangle_floor_ns']['approx'],row['warm_incumbent_candidate_compile_median_threshold_calls'],row['warm_incumbent_candidate_compile_robust_threshold_calls'],row['wall_warm_threshold_calls'])
print('uniform fraction threshold',r['positive_empirical_saving_requires_uniform_fraction_strictly_above'])
