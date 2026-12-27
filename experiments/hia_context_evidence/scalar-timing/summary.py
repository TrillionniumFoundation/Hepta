"""Recompute paired statistics and the Core checksums. Executes no captured body."""
import hashlib, importlib.util, json, statistics, sys
from pathlib import Path
from collections import Counter
from statistics import median

HERE = Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("experiment",HERE/"run.py")
exp=importlib.util.module_from_spec(spec)
spec.loader.exec_module(exp)
check=exp.check

def paired(ratios):
    ordered=sorted(ratios)
    return dict(median=round(median(ratios),5),q1=round(ordered[8],5),q3=round(ordered[27],5),
                wins=sum(t<1 for t in ratios))

def summary(path):
    raw=path.read_bytes()
    a=json.loads(raw)
    check(exp.sha(exp.REPORT.read_bytes())==a['report_sha256']==exp.PROOF)
    check(exp.sha(exp.SOURCE.read_bytes())==a['campaign_sha256']==exp.CAMPAIGN)
    check(a['run_sha256']==exp.sha((HERE/'run.py').read_bytes()) and a['measure_sha256']==exp.sha((HERE/'measure.c').read_bytes()))
    if a['schema'] in ('hia.u64.revised-timing.v1','hia.u64.resolved-timing.v1'):
        sys.path.insert(0,str(HERE))
        if a['schema']=='hia.u64.resolved-timing.v1':
            import resolved as revised
        else:
            import revised
        check(exp.sha(Path(revised.__file__).read_bytes())==a['revised_sha256'] and a['selected_sha256']==revised.PIN)
        proofs=revised.selected(a['mode'])
        exp.LANG=revised.TAGS[a['mode']]
    else:
        check(a['schema']=='hia.u64.body-timing.v1')
        exp.LANG=['hia','rust','cpp']
        proofs=json.loads(exp.REPORT.read_bytes())['proofs']
    source=[s for s in json.loads(exp.SOURCE.read_bytes())['cases'] if s['mode']=='automatic']
    check(a['case_names']==[x['name'] for x in proofs] and a['rounds_per_layout']==12)
    check(a['calls']==exp.COUNT and a['languages']==exp.LANG and len(a['layouts'])==3 and a['flags']==exp.FLAGS)
    pre,ys=exp.fixture(proofs,source)
    checks=[sum(y)*(exp.COUNT//256)&exp.MASK for y in ys]
    results={}
    for cpu in a['cpus']:
        trials=[[] for p in proofs]
        switches=0
        for l,layout in enumerate(a['layouts']):
            order=exp.plan(l)
            header='\n'.join(pre+['#define TRIALS '+str(len(order)),'static const unsigned schedule[][4]='+exp.matrix(order)+';',''])
            asm,_=exp.emit(proofs,l)
            check(l==layout['layout'] and layout['header_sha256']==exp.sha(header.encode()) and layout['assembly_sha256']==exp.sha(asm.encode()))
            check(len(layout['runs'])==2 and layout['image']['bodies']==141 and layout['image']['stride']==256)
            rows,=[x['rows'] for x in layout['runs'] if x['cpu']==cpu]
            check(len(rows)==3*len(order))
            for j,(i,*perm) in enumerate(order):
                entry={}
                for k,row in zip(perm,rows[j*3:j*3+3]):
                    t,ii,kk,ns,thread,cs,total=row
                    check([t,ii,kk]==[j,i,k] and total==checks[i] and ns>0 and thread>0 and cs>=0)
                    switches+=cs>0
                    entry[k]=(ns,thread)
                trials[i].append(entry)
        per={}
        for name,case in zip(a['case_names'],trials,strict=True):
            check(len(case)==36 and set(Counter(tuple(e) for e in case).values())=={6})
            per[name]={'median_ns':{lang:round(median(e[k][0]/exp.COUNT for e in case),4) for k,lang in enumerate(exp.LANG)}}
            for k in (1,2):
                ratio=[e[0][0]/e[k][0] for e in case]
                row=paired(ratio)
                row['thread_ratio']=round(median(e[0][1]/e[k][1] for e in case),5)
                row['by_layout']=[round(median(ratio[j:j+12]),5) for j in range(0,36,12)]
                per[name][exp.LANG[k]]=row
        totals={}
        for k in exp.LANG[1:]:
            ratios=[per[n][k]['median'] for n in per]
            totals[k]=dict(median_of_paired_medians=round(median(ratios),5),faster=sum(r<1 for r in ratios),
                           lower_by_over_5pct=sum(r<.95 for r in ratios),higher_by_over_5pct=sum(r>1.05 for r in ratios))
        results[str(cpu)]=dict(summary=totals,cases=per,batches_with_context_switch=switches)
    both={}
    for k in exp.LANG[1:]:
        vals={n:[v['cases'][n][k]['median'] for v in results.values()] for n in a['case_names']}
        both[k]=dict(lower_by_over_5pct=[n for n,x in vals.items() if max(x)<.95],
                     higher_by_over_5pct=[n for n,x in vals.items() if min(x)>1.05])
    return dict(schema='hia.u64.timing-summary.v1',timing_sha256=exp.sha(raw),cpu_model=a['cpu_model'],
                batch_calls=exp.COUNT,timed_batches=2*47*36*3,timed_calls=2*47*36*3*exp.COUNT,
                cpus=results,both=both)

if __name__=='__main__':
    print(json.dumps(summary(Path(sys.argv[1])),sort_keys=True,indent=2))
