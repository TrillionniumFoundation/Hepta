"""Recompute every reported comparison, including image and same-Core joins."""
import json
from hashlib import sha256
from pathlib import Path
from statistics import median

here = Path(__file__).resolve().parent

def read(name):
    return json.loads((here/name).read_bytes())

def check(value, label):
    if not value:
        raise ValueError(label)

primary, leaf = read('proof.json'), read('leaf-proof.json')
check(primary['head'] == leaf['head'], 'source mismatch')
for name in ['original', 'candidate']:
    a, b = [model['images'][name] for model in (primary,leaf)]
    check(a['source'] == b['source'], 'assembly mismatch')
    check(a['binding']['candidate_core_sha256'] == b['binding']['core_sha256'] ==
          b['machine_plan']['core_sha256'], 'Core mismatch')
    for row in [a,b]:
        outcomes = [x['result'] for x in row['obligations']]
        check(outcomes == ['sat']+['unsat']*4 and all(
              x['result']==x['expected'] for x in row['obligations']), 'unexpected proof result')

def check_trial(name, left, right):
    doc = read(name)
    files = doc['sha256']
    check(files['caller.cpp'] == sha256((here/'caller.cpp').read_bytes()).hexdigest(), 'caller')
    for role,source in [('original',left),('candidate',right)]:
        check(files[role+'.so'] == source['binding']['artifact_sha256'], role+' delivery')
    check(doc['inputs_per_library']==512 and doc['warmup_rounds']==4 and doc['paired_rounds']==24
          and doc['calls_per_sample']==1048576 and doc['routes']==['original','candidate','rust','cpp'],
          'comparison design')
    rows=doc['rows_distribution_round_route_ns']
    schedule=[[0,1,3,2],[1,2,0,3],[2,3,1,0],[3,0,2,1]]
    check([r[:3] for r in rows]==[[d,r,k] for d in range(2) for r in range(24) for k in schedule[r%4]]
          and all(type(x[3]) is int and x[3]>0 for x in rows), 'incomplete schedule')
    groups={(d,r,k):v for d,r,k,v in rows}
    for dist in range(2):
        times=[[groups[dist,r,k] for r in range(24)] for k in range(4)]
        expected={'ns_per_call':[median(x)/1048576 for x in times],
                  'candidate_over_each':[median(a/b for a,b in zip(times[1],other)) for other in times],
                  'candidate_faster_pairs':[sum(a<b for a,b in zip(times[1],other)) for other in times]}
        check(doc['summary'][dist]==expected,'recomputed statistics')
    return {k:files[k] for k in ('cpp.so','rust.so','caller','rust.rs','cpp.cpp')}

common=check_trial('measurement.json',primary['images']['original'],primary['images']['candidate'])
check(common==check_trial('leaf-measurement.json',leaf['images']['original'],leaf['images']['candidate']),
      'explicit plan controls')
check(common==check_trial('abi-measurement.json',primary['images']['candidate'],leaf['images']['candidate']),
      'same-Core controls')
modern = read('explicit-proof.json')
check(modern['input_sha256']==sha256((here/'leaf-proof.json').read_bytes()).hexdigest(), 'source trial')
v1, v2 = [modern['images'][k] for k in ('original', 'candidate')]
check(v1['binding']['artifact_sha256']==leaf['images']['candidate']['binding']['artifact_sha256'],
      'old and new v1 artifact')
for image in (v1,v2):
    check(image['binding']['candidate_core_sha256']==leaf['images']['candidate']['binding']['core_sha256']
          ==image['machine_plan']['core_sha256'], 'same Core across planned builds')
    check([x['result'] for x in image['obligations']]==['sat']+['unsat']*4 and all(
          x['result']==x['expected'] for x in image['obligations']), 'planned proof result')
check(v1['machine_plan']['value_registers']==v2['machine_plan']['value_registers'],
      'controlled register mapping')
check(common==check_trial('explicit-measurement.json',v1,v2), 'immediate controls')
print('4 comparisons, 768 timing samples. Exact controls, Core, image and summary checks passed.')

from fractions import Fraction
from runpy import run_path
economics = run_path(str(here/'payback.py'))
threshold = economics['threshold']
check(threshold(0,Fraction(1,2))==1 and threshold(7,Fraction(1,2))==15 and
      threshold(1,Fraction(3,4))==2 and threshold(0,0) is None and threshold(5,-1) is None,
      'strict threshold')
for surcharge,name in ((Fraction(0),'payback.json'),(Fraction(1,2),'payback-plus-half.json')):
    d=economics['project'](10**9,surcharge)
    check(d==read(name),'timing budget '+name)
    for trial in d['trials'].values():
        check(all(trial['comparisons'][route]['all_observed_pairs_calls'] is None
                  for route in ('rust','cpp')),'cross-language scope')
print('Paid-time sensitivity and positive-surplus boundary checks passed.')
